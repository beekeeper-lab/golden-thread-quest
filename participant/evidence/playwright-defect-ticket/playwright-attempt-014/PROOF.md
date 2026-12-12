# Proof: a traceable, deduplicated defect, filed after approval

Quest: playwright-defect-ticket. Attempt 001.

The work was done in `attempt-001`. The app's own folder for this attempt is `playwright-attempt-014`, and
holds a copy of the same `PROOF.md`, `README.md` and `logs`. "This folder" means either.

## 1. What this is

The quest asks for one defect written up so that a stranger could reproduce it, searched for in a tracker
before it is filed, shown as a preview, and filed only after a person approves that preview. Running the
whole thing again must not create a second report.

Everything here is made up. The application is a small demo order desk that runs on this computer only. The
tracker is simulated: one file of invented reports, connected to nothing. No real tracker was written to.

The defect is one found in an earlier quest: order ord-2001 has two lines, of 100.00 and 20.00, and the
order desk gives its total as 100.00.

### The five pieces of evidence

| What | Where |
|---|---|
| The draft, and the scan of it | `participant/context/playwright/defect-draft.md`; `logs/draft-scan.txt` |
| The search, finding one and finding none | `logs/duplicate-search.txt` |
| The stop at the preview, and refusals | `logs/preview.txt` |
| The approved write, and no duplicate | `logs/approved-run.txt` |
| This file | `PROOF.md`, in this folder |

Also in this folder's `logs`: `fresh-run.txt`, the defect seen again on the day; `workflow-checks.txt` and
`planted-faults.txt`, the checks of the workflow and proof that they fail when they should;
`independent-read.txt`, an account of an independent read of the work and what was done about it; and
`secret-scan.txt`. `README.md` says how to run everything again.

### Words used here

- **By hand** means worked out without the tool, by reading and adding up, before the tool was run.
- **A fingerprint** is the first 16 characters of a file's sha256. If one character of the file changes,
  the fingerprint changes. It is how a record shows which version of a file it is talking about.
- **The key** of a defect is 16 characters worked out from three facts: the name of the test that failed,
  what it expected, and what it saw. Two reports with the same key are treated as the same defect.
- **The code** is 16 characters worked out from the exact report that would be filed and the exact state
  of the tracker. The preview shows it. Filing needs it typed back.
- **The assistant** is the AI assistant that worked with the participant. "I" in this file is the
  participant.

## 2. Approach

I slowed this quest down to understand how each piece is built. The assistant proposed each decision with a
small worked example, and I chose. For each run, what should happen was worked out by hand first and then
compared with what did happen.

**The defect first.** Before writing anything, I ran the failing test again on the day, and had the order
desk asked for all six of its orders. The draft could not be written until it was known what was true now.
`logs/fresh-run.txt` is that run: the test fails as it did before, and ord-2001 is the only order whose
total disagrees with its own lines.

**Then the draft.** It was written from that run and from the evidence bundle kept when the test first
failed. What was observed and what is suspected are kept in separate sections, and the suspicion is
labelled as coming from reading the code.

**Then the workflow.** Its checks were written before its logic and seen to fail. It does four things, in
this order:

1. It scans the draft, and refuses to go on if it finds the shape of a credential or of personal data, or
   a character that does not show on a screen.
2. It searches the tracker for a report with the same key. If there is one, it names it and stops. There
   is nothing to approve and nothing is written.
3. If there is none, it shows a preview of the exact report it would create, with a code, and stops.
4. A second, separate command files the report, and only if it is given the code of the preview as it is
   at that moment. It searches again first.

**Then the recorded run.** One script runs the whole story in order and records it. Part-way through it
shows the preview and waits. I read the preview and typed the code myself. The assistant did not approve
any write: when it tried the script, with no terminal, the script stopped at that point.

**Then an independent read.** A second AI reader, which had no part in the work, was asked to break it. It
found real faults: a wrong piece of reasoning in the draft, ways to get a duplicate, and checks that still
passed when the logic was broken. I decided each one in turn. The draft and the workflow were corrected,
and every run was made again. `logs/independent-read.txt` is the account.

## 3. Choices made, and why

### Before building

| # | Choice | Why |
|---|---|---|
| 1 | Write up the ord-2001 total, which fails every time | A defect that always happens can be shown again on demand |
| 2 | The simulated tracker is a file | Its fingerprint before and after shows whether anything was written |
| 3 | "The same defect" means the same three facts: the test, what it expected, what it saw | The wording of a summary, a date or a run number changes from one rerun to the next. Those three do not |
| 4 | An existing report is pointed to, and nothing is written | The only thing filing ever adds is a new report, and only when the search found none |
| 5 | Approval is a code worked out from the preview, given to a separate command | An approval then belongs to one preview. If the draft or the tracker changes, the code no longer fits |
| 6 | A fresh run on the day, beside the earlier bundle | The bundle shows it failed then. Only a new run shows it fails now |
| 7 | Observed facts and the suspected cause in separate, labelled sections | A developer should know which lines were seen and which were inferred |
| 8 | The tracker starts with three made-up reports, one of them closed | So the search can be shown finding one. A closed match is still pointed to, and flagged |
| 9 | No stretch goals | See part 6 |

### After the independent read

| Choice | Why |
|---|---|
| The key ignores capital letters and extra spaces, and nothing else | A capital letter in the test's name was enough to file a duplicate. Forgiving more would mean guessing |
| A draft may hold only characters that show | Otherwise what is read in the preview can differ from what is filed |
| The code is 16 characters, not 8 | Two different drafts sharing an 8-character code could be made in seconds |
| The tracker file must be exactly in the form the workflow writes | A damaged file that still read as valid lost three reports |
| A check for every way the logic was broken, and a saved record of planting them | 13 of 14 deliberate faults had passed every check |
| A wider scan, and the repository's own scanner beside it | The scan caught 1 of 25 planted credentials |
| "Does not" in place of "cannot", and "entered at a terminal" in place of "a person typed" | The files show the first of each pair, and not the second |

## 4. The seven criteria

Each quoted line is copied exactly from the file named. Files beginning `logs/` are in this folder.

**1. The draft has enough steps and evidence for another tester to reproduce the defect.**
Section 3 of the draft gives five numbered steps from nothing, the command that runs the test, what must
be installed, the two ports, and what a failing run looks like. From `defect-draft.md`:

> 1. Start the order desk: `node demo-app/triage-server.mjs`. It listens on `http://127.0.0.1:4797`.

The steps were followed, by the script and not by a stranger, in `logs/fresh-run.txt`. See the limit in
part 6: no second person has tried them.

**2. The draft links the evidence bundle and names the test and commit.**
From `defect-draft.md`, sections 6 and 7:

> | Test | "order ord-2001 shows its total" |

> | Commit | `e150b4d92492db01557fd59d5f0f97d05a78fc14`, with no uncommitted change to either file |

> `participant/evidence/playwright-failure-triage/playwright-attempt-004/failures/failure-05/`

**3. An existing report is searched for before writing.**
The search is the first thing after the scan, in the preview and again in the approval. From
`logs/duplicate-search.txt`, and then from `logs/approved-run.txt`:

> Searched the tracker's 3 report(s) for the key 0f7c48dd45a16834

> Searched again before writing: none found.

**4. An existing report is linked, not recreated.**
A second, short draft describes a failure the tracker already holds, in different words. From
`logs/duplicate-search.txt`:

> ALREADY FILED. Nothing has been written, and there is nothing to approve. The existing report: DEF-0002

"Linked" here means the existing report's number is given. Nothing is added to that report. See part 6.

**5. Nothing is written before a person approves the preview.**
The preview stops with the tracker unchanged, and three approvals that do not fit it are refused: a wrong
code, an old code, and no code. From `logs/preview.txt`:

> PREVIEW. Nothing has been written.

> REFUSED. The code 0000-0000-0000-0000 is not the code of the preview as it is now. Nothing has been written.

> After steps 2 to 4 the tracker file is, character for character, the starting file: yes

The record can show that a code was entered at a terminal. It cannot show who entered it. I did.

**6. Running the approved workflow again creates no duplicate.**
The approval was given a second time with the same code, and the preview was run again. From
`logs/approved-run.txt`:

> NOT WRITTEN AGAIN. The defect is in the tracker already, so the approval had nothing to do.

> Reports whose key is that of this defect (0f7c48dd45a16834): 1. That is exactly 1: yes

**7. No credential or personal data appears in the draft.**
Two scanners were run on the draft, and both found nothing. From `logs/draft-scan.txt`:

> participant/context/playwright/defect-draft.md   161 lines   findings: 0

> secret-scan: 2 files scanned, 0 finding(s)

Neither scanner can recognise a person's name. I also read the draft in full in the preview.

## 5. What a developer would do with the draft, and what I could not state

My own answer to what a developer would do first:

> Depending on the volume of work being managed by the developer, I would assume they would first assess how
> severe the issue is, check whether anyone is already handling it, then go to reproduce it.

Taking those three in order, and then what follows.

**First, how severe is it?** The draft cannot answer this, and says so. It gives no severity or priority,
because no rule for either was agreed. What it does give a developer to judge by: the total is wrong every
time, by a whole line; it is one order of the six in the demo; and the order desk reports success while it
happens, so nothing would alert anyone. What it cannot give: how many real orders would be hit, or whether
anyone was ever charged a wrong amount. The demo has six fixed orders and takes no payment.

**Second, is anyone already handling it?** The workflow answers half of this. It searched the tracker
before filing and found no report of the same defect, so this is the only one. The other half it cannot
answer: the simulated tracker records whether a report is open or closed, and not who has taken it up.

**Third, reproduce it.** This is what the draft is built for. Section 3 gives five steps from nothing, the
one command that runs the test, what must be installed, the two ports, and that the test will fail twice.
A developer should see "Order total: 100.00" above two lines of 100.00 and 20.00.

**Then, find the cause.** Section 8 points at the function and lines, and says what the code does. It is
labelled as read from the code and not confirmed by a test.

**Then, fix it and check the fix.** The named test, "order ord-2001 shows its total", fails now and should
pass after. The fresh run's table shows what the other five orders give today, so a developer can see that
the fix has not disturbed them.

### What I could not state

- **How serious it is,** for the reason above.
- **That the cause is the cause.** Nobody changed the line and ran the test again. The order desk belongs
  to an earlier quest and was not modified.
- **Whether it is the quantity or the item, from outside.** The line left out is the only line with a
  quantity of 1 and also the only toolkit line. Only the code separates them.
- **That a stranger can follow the steps.** The script followed them. No second person has.
- **That it happens anywhere but here.** One browser, one computer, one day.
- **Which requirement it breaks.** No written requirement for the order desk exists. "Expected" rests on
  the order desk's own lines adding up to 120.00.
- **That the test's helper files and settings match the commit.** Only the test and the application were
  checked.

## 6. What could not be done, and limits

### Not attempted

- **Severity and priority** (a stretch goal). No rule for either exists for this demo. A severity given
  without one would be my guess wearing a label.
- **A link to a requirement** (a stretch goal). There is no written requirement for the order desk. The
  requirements file in this repository belongs to a different demo application. Linking one of those would
  be matching on similar words.
- **Adding new evidence to an existing report.** When a report exists, the workflow points to it and stops.

### Limits of "the same defect"

- A fact with a full stop added, or with its label left off, gives a different key and is not found.
  Capital letters and extra spaces are the only differences forgiven.
- The same fault reached through a different test is not found.
- Two different faults that happen to show the same three facts are taken for one. The second would be
  reported as already filed.

### Limits of the approval

- The record shows a code was entered at a terminal. It cannot show who entered it, or that the preview
  was read. That rests on my word in parts 2 and 4.
- The code is not a lock. It ties an approval to one preview against accident and ordinary change.
  Whoever writes the draft could, with enough computing, make two different drafts that share a code.
- "Does not write" is not "cannot write". The check behind it reads the preview command's three files for
  known forms. The independent reader got past an earlier version four ways.

### Limits of the simulated tracker

- A file has no lock. Two approvals at the same moment could still overwrite one another.
- The reset command puts the tracker back to its starting reports with no approval. So "no duplicate" is
  shown for giving the approval again and for previewing again. Running the whole recorded story again
  resets first, and so files DEF-0004 afresh.
- "Linked" means the existing report's number is given. Nothing is recorded in the tracker.
- The tracker records open or closed. It does not record who is handling a report.

### Limits of the scans

- Both scanners know shapes. Neither can recognise a person's name, or an address written in words.
- The workflow's scan was widened after it caught 1 of 25 planted credentials. It now has a check for each
  shape it knows. It still knows only those shapes.

### Limits of the checks

- 75 faults were planted in a copy of the workflow and all were caught. That covers the faults thought of.
  The independent reader found 13 that had not been thought of, and the planting itself found 2 more.

### Not checkable from these files

- That the steps in the draft work for someone else, on another computer.
- That the bundle's screenshot and trace show what the draft's table says. They were not opened in this
  quest. They were made and checked in the earlier one.
- That the earlier bundle is still in place. Its own record gives a date, now passed, after which it may
  be deleted.

## 7. Sensitive values

**Nothing real was used.** The order desk is a demo. Its sign-in accepts any name and any password. The
tracker is a file of invented reports. No real tracker, account, login or token was involved at any point.

**The made-up sign-in.** The fresh run signs in to the demo with a made-up name and a password invented at
that moment. The session cookie and the page's token that the demo then issues stay inside the browser.
The script never reads either, so it cannot print them. As a second guard it refuses to save a record that
holds the cookie's name or the shape of a token.

**What the records are checked for.** Each script refuses to save a record that holds a home-folder path
or this computer's user name. No time or date is written into any record made by a script.

**The draft.** Its sign-in step reads "Type any name and any made-up password", and gives none. It was
scanned twice, by two different scanners, and both found nothing: `logs/draft-scan.txt`.

**The approval code** is not a secret and is in the records in full. Anyone who can run the preview can
read it. It is described in part 6 for what it is.

**The whole folder** was scanned with the repository's own secret scanner, twice, the second time with
the scan's own output included: `logs/secret-scan.txt`.

**What none of this can show.** A scanner knows shapes. It cannot recognise a person's name. The files
here were also read for names, and none was found.

## 8. Mistakes made and corrected

Found by the independent reader:

- **Wrong reasoning in the draft.** It said the observations could not tell "a quantity of 1" from "the
  last line". They could: two other orders have a last line that is counted. Corrected in the draft and in
  the fresh-run record.
- **A duplicate from one capital letter.** The search matched the three facts character for character.
  The key now ignores capitals and extra spaces.
- **A preview that could differ from what was filed.** Characters that do not show were let through.
  They are now refused.
- **Two drafts sharing one code.** The code was 8 characters. It is 16, and described as what it is.
- **A damaged tracker file accepted, and three reports lost.** The file must now be exactly in the form
  the workflow writes.
- **Checks that passed with the logic broken.** 13 of 14 deliberate faults passed. There is now a check for
  each, and `logs/planted-faults.txt` shows 75 planted faults caught.
- **A scan that caught 1 of 25.** Widened, and a second scanner run beside it.
- **A filed report that said it had not been filed.** Reworded so it is true before and after.
- **Words that claimed more than was shown:** "cannot write", "a person typed", and "by hand" for two
  things nobody could work out by hand.

Found while correcting those:

- **Two checks passing for the wrong reason.** Planting faults caught 72 of 75 the first time. Two got
  through, and two checks were added.
- **Two headings left claiming who typed the code,** after the text under them had been corrected. Found
  on reading the saved record. Corrected, and the run was made again.

The assistant's own, each told to me when found:

- Said a 12-character code would take "thousands of years" to defeat. About an hour. I had decided on that
  figure, and decided again: 16.
- Put quotation marks round words that were not in the source, in text I had approved. Reworded.
- Reported a count of checks passing before seeing it, and two other counts before counting.
- Wrote the invisible characters themselves into the rule that refuses them. The file would not load.
- The last secret scan flagged four lines in the scripts. Each was a variable with "secret" in its name,
  not a secret. The three names were changed, and the scanner was not. The assistant had also written
  the scan's record as "0 findings" before reading the result, and wrote it again from the real one.

Each of these changed a file, and every run was made again afterwards. The evidence in this folder is from
the corrected draft and workflow only.

## 9. Reflection

The quest asks: what detail would a developer ask you for first?

My answer:

> Is it currently in production?

And why that one first:

> It would have a great effect on the level of urgency.

Looking back at the draft with that question in mind: it does answer it, but not where a developer would
look and not in those words. Its second line says the order desk is a demo that "runs on this computer
only". The sections a developer reads to judge urgency, the summary and the environment, say which commit
and which browser, and nothing about where the code is running. In a real report I would put that in the
environment section, in plain words: where this version is running, and whether customers can reach it.
