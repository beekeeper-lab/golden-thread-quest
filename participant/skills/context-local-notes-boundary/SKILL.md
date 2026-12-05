---
name: context-local-notes-boundary
description: Copy work items from a source snapshot into a workspace without touching the notes a person keeps beside them. New items get an empty notes file, vanished items are flagged and kept, and a note that quotes a value the source has since changed is reported as a conflict.
---

# Synced items and human notes, kept apart

Use this when work items are copied in from somewhere else again and again, and a person keeps notes on them
that must survive every copy.

**The sync never opens a note that exists for writing.** In `notes/` it does one thing: it creates the notes
file of an item that has none, empty, and writes nothing into it. It deletes nothing anywhere, except its own
half-written temporary file when a write fails. It contacts nothing and reads no clock.

## The command

```
python3 -B sync.py sync --source SNAPSHOT.json --workspace DIR
```

The workspace is a folder that exists. The sync makes `items/`, `notes/` and `.sync/` in it if they are missing.

```
DIR/items/ITEM-101.md     written by the sync, from the source
DIR/notes/ITEM-101.md     written by a person
DIR/.sync/state.json      the sync's own memory
```

## The snapshot

One JSON file. The date is the snapshot's own; a snapshot older than the last one synced is refused.

```
{"exported": "2026-11-02",
 "items": [{"id": "ITEM-101", "title": "Fix the login timeout", "status": "In progress", "priority": "High"}]}
```

Every item has exactly `id`, `title`, `status` and `priority`. An `id` is like `ABC-123`: a capital letter, up
to 19 more capitals or digits, a hyphen, and one to nine digits. A value is one line of 1 to 200 characters that
does not begin or end with a space and holds no character that cannot be shown. At most 500 items, and at
most 2,000,000 bytes. The snapshot may be anywhere, and may be reached through a link: it is only read.

## What a sync does

| In the source | `items/` | `notes/` |
|---|---|---|
| a new item | file created | empty file created (0 bytes), unless one is there |
| a changed field | file replaced | nothing |
| nothing changed | nothing | nothing |
| an item no longer there | file kept, marked MISSING FROM THE SOURCE, last values kept | nothing: the note is kept |
| a missing item back | the mark is taken off | nothing |

**Conflicts.** When a field changes, the old value is looked for in the item's note: the same words, as whole
words on one line, capitals ignored. A letter or digit touching the words means no match; any other character
does not. If it is there, the report gives the line, the items file lists it under "Open conflicts with the
note", and every later sync reports it again until the note no longer has the words or the field has that value
again. While the notes file is not there to be read, the conflict stays open. The note is not changed.

**A file in `items/` that a person changed** is left alone and reported, with what to do: move the text to the
notes file, delete the items file, sync again. The sync knows by a checksum of what it last wrote.

**The report** has five sections: items, conflicts, files left alone, what was written, and a checksum of every
file in `notes/` taken before the sync wrote anything and again after it finished.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Done. Conflicts and files left alone are in the report, not in the code. |
| 1 | `REFUSED: ...` Nothing was written. |
| 3 | A note changed while the sync ran, or a notes file the sync made is no longer empty. |
| 4 | The operating system refused a write part-way. Run the same sync again. |

Refused: a snapshot that cannot be read as a list of items; a field that is missing, unknown, empty, over-long
or of more than one line; an identifier there twice or not like `ABC-123`; a snapshot older than the last one;
`items/`, `notes/` or `.sync/` that is a link or not a folder; an items file, a notes file of a known item or
the state file that is a link or not a plain file; a file in `items/` or `notes/` whose name differs from an
item's only in its capitals; a state file that cannot be trusted; a leftover temporary file; a folder or file
the operating system will not let the sync read; an option the tool does not know.

## Limits

- A stale note is found only if it has the old value in it. The same thing said in other words is missed. So
  is a note that was already wrong before the first sync, and a value split over two lines.
- The note is looked at when a value changes, and after that only while the conflict is open. An old value
  typed into a note later is not found.
- A word that only happens to match is reported ("high risk" when the priority was `High`, "pre-In review").
  `In_review` and `In review2` are not matched. A note that is not UTF-8 text is searched as best it can be.
- A value shorter than three characters is not looked for. The report says so when it happens.
- The sync answers for itself only. A person, an editor or another program can change a note. If that happens
  while a sync runs, the sync's second checksum shows it.
- The sync cannot tell why an item left the source: deleted, moved and filtered out look the same.
- Two syncs of one workspace at the same time are not guarded against. Nor is a program that swaps the
  `notes/` folder for a link in the instant between the sync's check and its creating a file: the empty file
  could then be created in the other folder. Nothing that exists can be written over that way.
- A sync is not all-or-nothing. If it is stopped part-way, some files are written and the state is not. The
  next sync of the same snapshot finishes the work; a later snapshot may report the files already written as
  "not as the sync last wrote it". If it was killed in the middle of writing one file, a half-written
  `*.sync-tmp` file is left, and the next sync is refused until a person deletes the file it names.
- A link in `notes/` that is named for no known item is not followed and not refused: it is reported as "not
  looked into". Files in folders inside `notes/` are not looked at or checksummed.
- If `.sync/state.json` is deleted, the next sync starts over. Every item is "New". A file in `items/` is
  taken as the sync's own only if it already says what the sync would write; otherwise it is reported as "not
  written by the sync" and no longer updated. Open conflicts are forgotten, an older snapshot is accepted, and
  an item that then leaves the source is not flagged: its file is only listed as "not a file of the sync".
- The three fields are fixed. Another field in the snapshot is refused, not carried.

## Files

`sync.py` the tool. `tests/test_sync.py` the tests: `python3 -B -m unittest discover -s tests` (the first group
reads the example under `participant/context/notes/example`). The layout, written for a person who has to
find where to put a note, is `participant/context/notes/layout.md`.
