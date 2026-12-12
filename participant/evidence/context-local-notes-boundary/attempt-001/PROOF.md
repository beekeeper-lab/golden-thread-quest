# Proof: human notes that survive a sync

Quest `context-local-notes-boundary`, attempt `context-attempt-011`. Written by an AI assistant (Claude) at my
direction. "I" below is the participant. The seven choices and the reflection are mine. The assistant wrote the
made-up source, the tool, the tests and the hand answers, and the proof says "the assistant" for those. "By hand"
always means: worked out without the tool.

Every work item, note and name used here is made up. The "source" is three small files. No project, tracker or
other system was read or contacted, and every sync ran on a copy in a temporary folder.

## What was built

A small tool, `participant/skills/context-local-notes-boundary/sync.py`. It copies work items from a snapshot of a
source into a folder, the workspace. A person keeps notes on those items in the same workspace. The tool is built
so that copying the items again never changes a note.

| Required file | Where |
|---|---|
| The layout | `participant/context/notes/layout.md` |
| A sync that changes a field and adds a record | `logs/sync-run.txt` in this folder |
| A sync where a record vanished, and a conflict | `logs/missing-record.txt` in this folder |
| This proof | `PROOF.md` in this folder |

Beside them: the made-up source and notes under `participant/context/notes/example/`, `logs/tests.txt` (94
tests), `logs/planted-bugs.txt` (74 planted, 74 noticed), `logs/independent-read.txt` and `logs/secret-scan.txt`.

A checksum (sha256) is a short fingerprint of a file's exact contents. Change one byte and the checksum is
different. The proof uses it to show a note is the same before and after.

## The choices I made

The assistant put each of these to me as a question with two options and their costs. I chose.

1. **Two files per item, in two folders.** `items/ITEM-101.md` belongs to the sync and `notes/ITEM-101.md` to a
   person. The other option was one file with a "notes" heading the sync skips. I wanted a boundary the operating
   system can see, not one that depends on the sync reading a heading correctly.
2. **The sync may create a notes file that is missing, and nothing else.** Criterion 4 asks for a new record to
   get an empty notes area, so something has to make the file. The sync makes it with "create only if no file
   has that name". It never opens a note that exists for writing.
3. **A record that vanishes keeps its file, marked.** `items/ITEM-102.md` stays where it is and says "MISSING
   FROM THE SOURCE since the export of" a date, with the last values seen. No archive folder, nothing moved.
4. **A stale note is found by its words.** When a value changes, the old value is looked for in the note as
   whole words, capitals ignored. I accepted false alarms as the price of a rule a person can check by eye.
5. **A conflict is reported at every sync until the note no longer says it.** One report is easy to miss.
6. **A file in `items/` that a person typed into is not written over.** The sync leaves it, carries on with the
   others, and says where the text should go.
7. **A new notes file is truly empty: 0 bytes.** At first it held one heading line. The first independent
   reader pointed out that "empty" was then not true. I chose 0 bytes.

## The made-up source, and the three syncs

| Item | Snapshot 1 (2 Nov) | Snapshot 2 (9 Nov) | Snapshot 3 (16 Nov) |
|---|---|---|---|
| ITEM-101 Fix the login timeout | In progress, High | same | priority Low |
| ITEM-102 Tidy the audit log | To do, Low | same | gone |
| ITEM-103 Refund rounding error | In review, Medium | status Done | same |
| ITEM-104 Add export to CSV | not there | new | same |

After the first sync a person writes three notes. The note on ITEM-103 says "Still In review with the payments
team". The note on ITEM-101 names no status or priority.

The assistant wrote down what each sync should find before the tool existed, and showed it to me: which item
is new, changed, unchanged or missing, and which note is in conflict. It did not predict the tool's wording. The
tool then found the same. The checks marked "by hand" in the logs compare those facts, not sentences. What the
logs show:

- **Second sync** (`logs/sync-run.txt`). ITEM-103's status changes, ITEM-104 is added with a notes file of 0
  bytes, and the three notes have the same checksums before and after. The checksums were taken by another
  program, `shasum`, and are the ones the tool printed.
- **Third sync** (`logs/missing-record.txt`). ITEM-102 is flagged and kept, with its note. ITEM-103's note still
  says "In review" though the source says "Done", and that is reported as a conflict, for the second time.
  ITEM-101's priority changes and no conflict is reported, because its note does not quote a priority.

## How the sync is prevented from touching notes

There are four layers. Each is tied to the criteria it serves, by number.

**1. Notes are in other files, in another folder (criteria 1 and 7).** The sync's own files are in `items/` and
`.sync/`. A person's are in `notes/`. No file is shared. `layout.md` says who writes where, and the second line of
every file in `items/` names the notes file to use instead.

**2. One function writes file contents and one creates an empty file. Neither can write into a note (criterion
2).** The only other change the tool makes to the disk is creating `items/`, `notes/` and `.sync/` if they are
missing.

- `replace_file` writes a file in `items/` or `.sync/`. It refuses any other folder by name. It never writes a
  file in place: it writes a new file beside the old one and swaps it in. So even if a file in `items/` were
  secretly the same file as a note (a hard link), the note would not receive the write.
- `create_note_if_missing` asks the operating system to create `notes/ID.md` only if no file has that name. If a
  note is there, the operating system refuses and the note is as it was. The function writes nothing into the
  file it creates.

To be exact about criterion 2: the sync does do one thing in `notes/`. It creates an empty file for an item that
has none, because criterion 4 requires it. It never writes to a note that exists, and it writes no content at all.

**3. Routes around the two functions are refused before anything is written (criterion 2).** If `items/`,
`notes/` or `.sync/` is a link to another folder, if a file in `items/`, a known item's notes file or the sync's
own memory file is a link, or if a file's name differs from an item's only in its capitals, the sync stops with
"REFUSED" and writes nothing. The snapshot may be reached through a link: it is only ever read.

**4. The sync checks its own work at every run (criterion 3).** Before it writes anything it takes a checksum of
every file in `notes/`. After it has finished it reads every one again from disk and prints both. If one differs,
it says so and exits with code 3. This would also show a note changed by something else during the sync.

What backs these up:

- **Read-only tests.** In one, every note is made read-only and the sync still works: writing into a note would
  have been stopped by the operating system. In another, the `notes/` folder is made read-only and a sync with
  no new item still works: renaming, replacing or deleting a note would have been stopped. Neither test alone
  blocks everything. A third checks that each note is the same file afterwards (same file number and time of
  last change), which is what would catch a note swapped for a copy of itself (criteria 2, 3).
- **A watch on the ways a program changes a file.** Three tests wrap sixteen such calls (open for writing,
  replace, rename, delete, change permissions and so on) and run syncs: new, changed, missing and returning
  records, a conflict opened and closed, a hand-changed items file. The only thing done in `notes/` is creating
  a file that was not there. Two more tests check the watch itself: it notices each kind of forbidden change
  done on purpose, and lets a plain read pass (criterion 2).
- **Three tests that read the tool's code instead of running it.** One fails if any part of the file other than
  the named functions holds a call that can change a file, or if a file is opened with any settings but the
  three expected. This is the quest's stretch goal: a check that fails the build if a sync step opens a notes
  file for writing. The other two count particular words in the source. All three look for known names, so
  they would miss a write hidden some other way, and they see only `sync.py`. The tests above cover what
  happens when the tool runs.
- **Planted bugs.** The assistant broke a copy of the tool in 74 ways, one at a time, and ran the tests. All 74
  were noticed, each by at least one test that runs the tool. Eight of them go straight at the boundary: for
  example "a notes file is created by emptying whatever is there" and "a conflict is settled silently: the note
  is rewritten".

## The acceptance criteria

| # | Criterion | Where it is shown |
|---|---|---|
| 1 | Synced data and notes are in different files, or under headings the sync never edits | `layout.md`: `items/` and `notes/`. `sync-run.txt` check 9: the only new files are one in each |
| 2 | A sync never writes to the notes | The four layers above. `sync-run.txt` checks 7, 8, 10. Tests: "the sync never writes an existing note" (14), "no code path writes a note" (8) |
| 3 | A sync that changes source data leaves notes byte-identical, shown by checksum | `sync-run.txt` checks 2, 5, 6, 7. `missing-record.txt` checks 5, 6 |
| 4 | A new source record gets an empty notes area | `sync-run.txt` checks 3, 4: `notes/ITEM-104.md` is there, 0 bytes |
| 5 | A record missing from the source is flagged, not deleted, and its notes are kept | `missing-record.txt` checks 1 to 7 |
| 6 | A conflict between source data and a note is reported, not resolved silently | `missing-record.txt` checks 8 to 14 |
| 7 | Another person can tell from the layout where to write a note | `layout.md`, section "Where to write a note". Two readers' judgements, below. No person other than me has tried it |

For criterion 6, the quest defines a conflict as a note quoting a source value that has since changed. Checks 8
and 9 of `missing-record.txt` show the two halves from the files themselves: the snapshots say "In review" and
then "Done", and line 3 of the note has the words "In review". The conflict is first reported in the second
sync, when the value changes (`sync-run.txt`), and again in the third. Check 13 shows it was not settled
silently: the note is byte for byte what the person wrote, and `items/ITEM-103.md` lists the conflict as open.
Check 14 shows it closing when a person rewrites the note. A conflict also closes if the source goes back to the
old value. That is in the tests, not in this log.

## What the independent readers found

Two further AI sessions read the work, one after the other. Neither is a person. `logs/independent-read.txt` is
the assistant's account of both, in full.

**The first** read the tool before this proof was written. It was given the quest, the layout page, the made-up
source and the tool, and none of the assistant's answers. It was asked to work out the three syncs by hand before
reading the tool, then to attack the tool: to make a sync change or delete a note, lose a record, miss a conflict
or print something false.

- **Its hand answers matched the tool's**, with one difference: it expected a new notes file of 0 bytes and found
  a heading line. That became choice 7.
- **It reported no route by which a sync changed, emptied, replaced, renamed, moved or deleted a note that
  exists.** It tried links of both kinds, 1,024 hostile state files, 436 bad snapshots, a 30 MB note and
  read-only folders.
- **It found 14 lesser faults**, none rated blocking or high. Most were sentences in the report that were false
  in an unusual case, or a crash where a refusal belonged. Eleven were fixed or removed. Two were fixed in part.
  One was left. What was left is stated as limits below.
- **It named four changes to the tool that no test noticed.** Each now has a test.
- **On criterion 7** it judged that a newcomer could tell where to write a note, and listed six things that
  would confuse one. The layout page was changed on each. It did not see the changed page.

**The second** read the finished hand-in, this proof included, and was asked to find where a claim is not
supported by the files. It ran the tests and both scripts again and broke copies of the tool to see whether the
checks would notice.

- **It reported that the saved logs came out the same again, byte for byte**, apart from the time the tests
  took, and that it could not make the tool change a note that exists either.
- **Two findings it rated high, both in the write-up.** A sentence in the README about `tests.txt` was false:
  the file has been made again to match it. And the checks marked "by hand" compared the tool's exact sentences,
  which had been reworded after the first reading, so they could not have been written beforehand as the
  script claimed. Those checks now compare facts (which item is new, changed or missing, which note is in
  conflict), and the script and this proof say that the wording was not predicted.
- **Seven it rated medium, twelve low.** Mostly places where this proof said more than the files support: "only
  two functions can write" (a third place creates the folders); what the read-only tests block; counts that
  did not add up; history stated as fact. The sentences were corrected. It also named three rules with no test
  and a weak spot in the code-reading test. Those were fixed.
- **On criterion 7** it read the present layout page and judged that "Where to write a note" is clear and
  answers the criterion.

Neither reader has seen the fixes made after its reading. One finding of the second reader was about the
reflection below: its third paragraph claimed more for the tests than is true. I changed that paragraph.

## What could not be done, and what cannot be checked from these files

**Limits of the tool:**

- **A stale note is found only by its words.** The same thing said in other words is missed. So is a note that
  was already wrong before the first sync, an old value typed into a note after the change, the value written
  as `In_review`, and a note saved in a text encoding other than the usual one (UTF-8).
- **A chance match is reported.** "High risk" is reported when the priority was `High`.
- **The sync answers only for itself.** A person, an editor or another program can change a note. The sync's
  second checksum shows it only if it happens while a sync is running.
- **Two syncs at once are not guarded against.** Nor is a program that swaps `notes/` for a link in the instant
  between the sync's check and its creating a file. The empty file could then be created in the other folder.
  Nothing that exists can be written over that way.
- **A sync is not all-or-nothing.** If it is stopped part-way, running the same snapshot again finishes it. If
  it was killed in the middle of writing one file, a half-written temporary file is left, and the next sync is
  refused until a person deletes the file it names.
- **If the sync's own memory, `.sync/state.json`, is deleted**, the next sync starts over. Every item is "new".
  Open conflicts are forgotten. A file in `items/` that does not already say what the sync would write is
  reported as not the sync's and is no longer updated. A record that then vanishes is not flagged.
- **It was run on one computer.** The readers could not try a file system that tells capitals apart, or
  another operating system.

**Not checkable from these files:**

- That the hand answers were worked out before the tool ran. I saw them first, in the conversation. The files
  cannot show the order.
- What the independent readers did. Their reports came to the assistant, and `independent-read.txt` is the
  assistant's account of them.
- The history told here: that a new notes file first held a heading line, that the first run of the planted
  bugs noticed 54 of 56, and that the tests grew from 77 to 94. Only the final state is in the files.
- That the workspace in the logs was a copy in a temporary folder. The script says so and removes it.
- That a person new to this can find where to write a note. Two AI readers judged so. No person other than me
  has tried.

On that first run of the planted bugs, one of the two not noticed was a real gap in the tests and the other was
a planted bug that changed nothing.

**Not done:** the second part of the stretch goal, archiving notes for deleted records. I chose to keep a
vanished record's note where it is (choice 3), so there is nothing to archive.

## Sensitive values

There are none. Every item, title, note and identifier is made up, and no system was contacted. The logs name no
folder outside the temporary copy: each log's last-but-one check tests that, and `logs/secret-scan.txt` records a
scan of every file handed in.

## Reflection

*What would a person have to do for the boundary to fail?*

The sync keeps its side. So the boundary fails when a person stops keeping theirs, and there are a few ways I can
see that happening.

The easy one is writing in the wrong place. If I type a note into `items/ITEM-101.md`, the sync will not destroy
it. But my note is now somewhere the next person will not look, and that item stops showing new values until I
move the text. The boundary did not break. I just stepped over it.

The second is pointing something else at `notes/`. Another script, a second sync tool, a cloud folder that
"resolves" two copies, a find-and-replace across the whole workspace. This sync promises not to write there. It
cannot promise that for anything else.

The third is changing the sync. Someone adds a helpful feature, say "tidy up the notes of closed items", and now
there is code that writes to notes. The tests would catch it if the code went into the sync's own file, and only
if that person runs them and does not simply change the test as well. Code added in a separate file the tests
would not see at all.

What I take from this: the boundary is a promise by one tool plus a habit of the people around it. The tool's half
can be tested. The habit cannot, which is why the layout page matters as much as the code.
