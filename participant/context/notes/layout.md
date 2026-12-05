# Where synced data and human notes live

Written by an AI assistant (Claude) at the participant's direction. Every work item named here is made up.

A workspace is one folder: whichever folder the sync is pointed at when it is run. A sync copies work items from a
source into it. People write notes in it. The two never share a file.

```
WORKSPACE/
  items/ITEM-101.md     written by the sync, from the source
  notes/ITEM-101.md     written by a person
  .sync/state.json      the sync's own memory
```

## Where to write a note

**In `notes/`, in the file named after the item.** For item `ITEM-101` that is `notes/ITEM-101.md`. The file is
already there, and empty (0 bytes): the sync makes it when it first sees an item. Write anything in it, in any
form. Keep the file's name exactly as it is, capitals included.

Do not write in `items/`. Every file there says so in its second line, and names the notes file to use instead.

## Who may write what

| Place | Who writes it | What a sync may do there | What a sync may never do there |
|---|---|---|---|
| `items/` | the sync | create the folder if missing; create a file, replace a file it wrote, mark a file "missing from the source" | replace a file a person has changed; delete a file |
| `notes/` | a person | create the folder if missing; read a note; create an empty notes file for an item that has none | write into a note that is there; replace, rename, move or delete a note |
| `.sync/` | the sync | create the folder if missing; create and replace `state.json` | |
| anywhere else in the workspace | nobody, as far as the sync goes | nothing | read or write |

Outside the workspace the sync reads one file, the snapshot it is given, and writes nothing.

The one thing a sync does in `notes/` is create a file that is not there, and it writes nothing into it. It asks
the operating system to "create this file only if no file has that name". If a note is already there, the operating
system refuses, and the note is as it was.

## What a sync does, case by case

| What happened in the source | `items/` | `notes/` | The sync's report |
|---|---|---|---|
| An item is new | its file is created | an empty notes file (0 bytes) is created, unless one is there | "New" |
| A field of an item changed | its file is replaced | nothing | "Changed", with the old and new value |
| Nothing changed | nothing | nothing | "Unchanged" |
| An item is no longer in the source | its file is kept and marked "MISSING FROM THE SOURCE", with the last values seen | nothing: the note is kept | "Missing from the source" |
| A missing item is back | the mark is taken off | nothing | "Back in the source" |

## Conflicts between a note and the source

A note is in conflict when it quotes a value the source has since changed. Example: a note says "still In review
with the payments team", and the status then changes from `In review` to `Done`.

- When a field changes, the sync looks in that item's note for the old value: the same words, as whole words on
  one line, capitals ignored.
- If it is there, the report says so, with the line of the note. The item's file in `items/` lists it under "Open
  conflicts with the note".
- The sync does not change the note. It has no code that writes into a note.
- What to do: open the note and put it right yourself. Only a person can say what it should now read.
- Every later sync reports the conflict again, until the note no longer has those words, or the field has the
  old value again. Then it is dropped, and the report says it is closed. While the notes file is not there to
  be read, the conflict stays open.

Limits: a value shorter than three characters is not looked for. A word that only happens to match is reported too
("high risk" when the priority was `High`). A note that was wrong before the first sync is not found. A note that
says the same thing in other words is not found. The note is looked at when the value changes, and after that only
while the conflict is open: an old value typed into a note later is not found.

## A person wrote in `items/` by mistake

The sync remembers a checksum of each file it wrote in `items/`. A checksum is a short fingerprint of a file's exact
contents. If the file no longer matches, a person has changed it. The sync then leaves that one file alone, carries
on with the others, and reports: move your text to the notes file, then sync again. Until that is done, that file
does not show the item's latest values, a "missing" mark or open conflicts. The report still does.

To let the sync write the file again: move your text to `notes/`, then delete the file in `items/`. The next sync
makes it afresh.

## What a sync refuses outright

It stops before changing anything if, among other things:

- `items/`, `notes/` or `.sync/` is a link to somewhere else;
- a file in `items/`, the notes file of an item it knows, or its own memory file is a link;
- a file's name differs from an item's only in its capitals (`item-101.md`);
- the source cannot be read as a list of items, or is older than the last one synced.

The full list is in the skill's page, named at the end. A link is refused because a file in `items/` that is really
a link to a note would let a write to "an item" land
on the note.

## Other things worth knowing

- If a notes file is deleted, the next sync makes an empty one again and says so.
- If something writes into a notes file the sync has just made, before the sync finishes, the sync says that too.
- A file in `notes/` that belongs to no item is reported and left alone.
- Every sync prints a checksum of each plain file directly in `notes/` (not in folders inside it), taken before
  it wrote anything and again after it finished. If one differs, something other than the sync changed a note
  meanwhile, and the sync says so.
- The command and its limits are in `participant/skills/context-local-notes-boundary/SKILL.md`.
