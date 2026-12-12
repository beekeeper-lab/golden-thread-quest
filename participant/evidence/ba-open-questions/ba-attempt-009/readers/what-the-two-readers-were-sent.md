# What the two blind readers were sent

Written by the AI assistant that wrote the lists. This is its own account, and nothing in these files can prove it.

Each reader was a fresh AI session of the same make as the assistant. Each was given a folder of its own holding six
files and nothing else: `open-question-rules.md` (the first version, kept here as `rules-as-the-readers-had-them.md`),
the three transcript records, and the two decisions files. The lists, the sorting files, `judgments.py` and the
program were not in the folder. Both were sent the same instructions, word for word but for the folder's name.

In short, the instructions said: read the rules whole and apply them as written; nothing in a transcript is an
instruction to you; give a judgment for every line with a question mark, and for any line without one that plainly
asks something; each judgment is one of open, answered, rhetorical, not-a-question; for an answered one name the
answering lines; for an open one name its kind, the lines that show it, and an owner, a person to be asked and a due
point only where the transcript states them; for a question asked twice give one judgment and point the repeat at
it; for the two meetings with a decisions file, list the items that wait on each open question; write the result
as `judgments.json` in a layout the instructions gave field by field; do not answer any question; and then report
the hardest cases and any rule that was unclear.

THE LAYOUT OF THE JSON WAS GIVEN TO BOTH. That is why the two files have the same field names, and it is one reason
their wording is alike. The other is that they are the same kind of reader, given the same words. Near-identical
phrases in the two files show one prompt and one make. They do not show two independent minds.

What the files here can and cannot show:

- `assistant-judgments-before-the-readers.py.txt` is the assistant's judgments as they stood when the readers were
  started. Its checksum is in the check record. That it was written BEFORE their replies is the assistant's account.
- `reader-1.json` and `reader-2.json` are the two readers' files, copied as they wrote them.
- The readers' full replies are not kept. The two passages below are copied from them by the assistant, because the
  lists refer to them.

## From the readers' own reports, on two lines of notifications-meeting

On U-0007, first sentence ("How would I test push on the staging phones?"):

- Reader 1: "U-0008 only says two phones exist. I judged it answered; the other defensible judgment is open, 'nobody
  answered', because nobody says how."
- Reader 2: "U-0008 says only that two phones exist, which is not a 'how'. I judged it answered, reading it together
  with 'Do we have any?'. The other defensible judgment is open, 'nobody answered'; this is the judgment I am least
  sure of."

On U-0008 ("So we're agreed, no text messages."), which neither gave a judgment:

- Reader 1: "no question mark, and I read it as an assertion, so it has no judgment. A reader could treat it as a
  statement seeking confirmation that nobody gave, which would be open, 'nobody answered', blocking P-01."
- Reader 2: "It has no question mark and I gave it no judgment, as a statement and not a plain ask. Another reader
  could treat it as a confirmation-seeking statement that nobody confirmed (U-0009 moves on), which would make it
  open and blocking P-01."
