#!/usr/bin/env python3
"""Copy work items from a source snapshot into a workspace, without touching a person's notes.

Written by an AI assistant (Claude) at the participant's direction.

    python3 -B sync.py sync --source SNAPSHOT.json --workspace DIR

The workspace:

    items/ID.md        written by the sync, from the source
    notes/ID.md        written by a person
    .sync/state.json   the sync's own memory

The rules:

 1. The sync reads the snapshot and the workspace. It contacts nothing and reads no clock: the date is the
    snapshot's own "exported" date.
 2. In notes/ the sync does one thing: it creates the notes file of an item that has none, empty (0 bytes).
    It asks the operating system to create the file only if no file has that name, and writes nothing into it.
    It never opens a note that exists for writing, and never replaces, renames, moves or deletes one. Notes
    are read as bytes.
 3. File contents are written by one function. replace_file writes a file in items/ or .sync/ by writing a new
    file beside it and swapping it in, and refuses any other folder. create_note_if_missing creates an empty
    notes file. The only other change to the disk is that items/, notes/ and .sync/ are created if missing.
 4. A new item gets items/ID.md and an empty notes/ID.md. A changed item has items/ID.md replaced. An unchanged
    item has nothing written.
 5. An item that is no longer in the snapshot keeps its file in items/, marked MISSING FROM THE SOURCE with the
    last values seen. Its note is kept. If the item comes back, the mark is taken off.
 6. When a field changes, the old value is looked for in the item's note: the same words, as whole words, on one
    line (lines end at a line feed), capitals ignored, with any space between the words. A letter or a digit just before or after the words
    means no match; any other character does not. If it is there, that is a conflict. It is reported with the
    line, listed in items/ID.md, and reported again by every later sync until the note no longer has the words,
    or the field has that value again. While the notes file is not there to be read, an open conflict stays
    open. A value shorter than three characters is not looked for.
 7. The sync keeps a checksum of each file it wrote in items/. A file there that does not match, and is not what
    the sync would write now, was changed by a person: it is left alone and reported. So is a file the sync
    never wrote.
 8. Before it writes anything the sync takes a checksum of every file in notes/. After it has finished it takes
    them again and prints both. If one differs, or a notes file the sync made is no longer empty, it says so
    and exits with code 3.
 9. REFUSED, exit code 1, nothing written: a snapshot that cannot be read as a list of items; an item with a
    missing, unknown, empty, over-long or many-line field; an identifier there twice or not like ABC-123; a
    snapshot older than the last one synced; items/, notes/ or .sync/ that is a link or not a folder; an items
    file, a known item's notes file or the state file that is a link or not a plain file (the snapshot itself
    may be reached through a link: it is only read); a file in items/ or notes/ whose name differs
    from an item's only in its capitals; a state file that cannot be trusted; a leftover temporary file; a
    folder or file the operating system will not let the sync read.

Exit codes: 0 done. 1 refused, nothing written. 3 a note changed while the sync ran, or a notes file the sync
made is no longer empty. 4 stopped part-way by the operating system: run the same sync again.
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import stat
import sys
import unicodedata

FIELDS = ("title", "status", "priority")
LABEL = {"title": "Title", "status": "Status", "priority": "Priority"}
ID_RE = re.compile(r"[A-Z][A-Z0-9]{0,19}-[0-9]{1,9}\Z")
DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")
SHA_RE = re.compile(r"[0-9a-f]{64}\Z")
MAX_ITEMS = 500
MAX_TEXT = 200
MIN_QUOTE = 3
MAX_SOURCE_BYTES = 2_000_000
WRITABLE_FOLDERS = ("items", ".sync")
TMP_SUFFIX = ".sync-tmp"


class Refused(Exception):
    """The sync will not run. Nothing has been written."""


# ---------------------------------------------------------------- small helpers

def sha256(data):
    return hashlib.sha256(data).hexdigest()


def in_code(text):
    """Show somebody else's text as code, so that it cannot be read as part of the page."""
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    fence = "`" * (longest + 1)
    pad = " " if text.startswith("`") or text.endswith("`") else ""
    return f"{fence}{pad}{text}{pad}{fence}"


def sort_key(item_id):
    prefix, number = item_id.rsplit("-", 1)
    return (prefix, int(number))


def a_date(value, what):
    if not isinstance(value, str) or not DATE_RE.match(value):
        raise Refused(f"{what} is not a date written like 2026-11-02")
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        raise Refused(f"{what} is not a real date") from None
    return value


def a_text(value, what):
    if not isinstance(value, str):
        raise Refused(f"{what} is not text")
    if not value or value != value.strip():
        raise Refused(f"{what} is empty, or begins or ends with a space")
    if len(value) > MAX_TEXT:
        raise Refused(f"{what} is longer than {MAX_TEXT} characters")
    for char in value:
        if unicodedata.category(char) in ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp"):
            raise Refused(f"{what} holds a line break or a character that cannot be shown")
    return value


def an_id(value, what):
    if not isinstance(value, str) or not ID_RE.match(value):
        raise Refused(f"{what} is not an identifier like ABC-123")
    return value


def an_object(value, keys, what):
    if not isinstance(value, dict):
        raise Refused(f"{what} is not an object")
    if set(value) != set(keys):
        missing = sorted(set(keys) - set(value))
        extra = sorted(set(value) - set(keys))
        parts = []
        if missing:
            parts.append("lacks " + ", ".join(missing))
        if extra:
            parts.append("has an unknown part: " + ", ".join(in_code(str(key)[:40]) for key in extra))
        raise Refused(f"{what} " + " and ".join(parts))
    return value


def no_repeats(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise Refused(f"the same name is there twice in one object: {in_code(str(key)[:40])}")
        seen[key] = value
    return seen


def kind_of(path):
    """'none', 'file', 'folder', 'link' or 'other'. A link is never followed."""
    try:
        mode = os.lstat(path).st_mode
    except FileNotFoundError:
        return "none"
    if stat.S_ISLNK(mode):
        return "link"
    if stat.S_ISREG(mode):
        return "file"
    if stat.S_ISDIR(mode):
        return "folder"
    return "other"


def read_plain_file(path, shown):
    """The bytes of a plain file. Opened for reading only, and never through a link."""
    try:
        handle = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    except OSError as error:
        raise Refused(f"{shown} cannot be read ({error.strerror})") from None
    with os.fdopen(handle, "rb") as stream:
        return stream.read()


def read_again(path):
    """The bytes of a plain file, or None if it is no longer one or cannot be read. Never raises."""
    try:
        if kind_of(path) != "file":
            return None
        return read_plain_file(path, "the file")
    except (OSError, Refused):
        return None


def say(text):
    """Print, whatever the terminal can show: a character it cannot show is written as its number."""
    encoding = sys.stdout.encoding or "utf-8"
    print(text.encode(encoding, errors="backslashreplace").decode(encoding))


# ---------------------------------------------------------------- the two functions that write

def create_note_if_missing(workspace, item_id):
    """Create notes/ID.md, empty, only if no file has that name. Nothing is written into it. True if created."""
    path = os.path.join(workspace, "notes", item_id + ".md")
    try:
        handle = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
    except FileExistsError:
        return False
    os.close(handle)
    return True


def replace_file(workspace, folder, name, data):
    """Write a file in items/ or .sync/: a new file beside it, then swapped in. No other folder is accepted."""
    if folder not in WRITABLE_FOLDERS or os.sep in name or name in ("", ".", ".."):
        raise AssertionError(f"the sync does not write in {folder!r}")
    target = os.path.join(workspace, folder, name)
    temporary = target + TMP_SUFFIX
    handle = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(data)
        os.replace(temporary, target)
    except OSError:
        try:
            os.unlink(temporary)  # the sync's own half-written file, never a note
        except OSError:
            pass
        raise


# ---------------------------------------------------------------- what the sync writes

def item_text(item_id, values, missing_since, conflicts):
    lines = [
        f"# {item_id}",
        f"Written by the sync. Do not write here. Put your notes in `notes/{item_id}.md`.",
        "",
    ]
    if missing_since:
        lines += [
            f"**MISSING FROM THE SOURCE since the export of {missing_since}.** The values below are the last "
            "ones seen. This file and the note are kept.",
            "",
        ]
    lines += [f"- {LABEL[field]}: {in_code(values[field])}" for field in FIELDS]
    if conflicts:
        lines += ["", "## Open conflicts with the note", ""]
        for conflict in conflicts:
            lines.append(
                f"- {LABEL[conflict['field']]} was {in_code(conflict['old'])} until the export of "
                f"{conflict['since']}. Open until the note no longer says so."
            )
    return ("\n".join(lines) + "\n").encode()


def state_text(state):
    return (json.dumps(state, indent=2, sort_keys=True, ensure_ascii=True) + "\n").encode()


# ---------------------------------------------------------------- reading the snapshot and the state

def read_source(path):
    try:
        with open(path, "rb") as stream:
            raw = stream.read(MAX_SOURCE_BYTES + 1)
    except OSError as error:
        raise Refused(f"the snapshot cannot be read ({error.strerror})") from None
    if len(raw) > MAX_SOURCE_BYTES:
        raise Refused(f"the snapshot is larger than {MAX_SOURCE_BYTES} bytes")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=no_repeats)
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise Refused("the snapshot cannot be read as JSON") from None
    an_object(data, ("exported", "items"), "the snapshot")
    exported = a_date(data["exported"], "the snapshot's exported date")
    if not isinstance(data["items"], list):
        raise Refused("the snapshot's items are not a list")
    if len(data["items"]) > MAX_ITEMS:
        raise Refused(f"the snapshot has more than {MAX_ITEMS} items")
    items = {}
    for position, record in enumerate(data["items"], start=1):
        what = f"item {position} of the snapshot"
        an_object(record, ("id",) + FIELDS, what)
        item_id = an_id(record["id"], f"the id of {what}")
        if item_id in items:
            raise Refused(f"{item_id} is in the snapshot twice")
        items[item_id] = {field: a_text(record[field], f"the {field} of {item_id}") for field in FIELDS}
    return exported, items


def read_state(workspace):
    path = os.path.join(workspace, ".sync", "state.json")
    kind = kind_of(path)
    if kind == "none":
        return {"format": 1, "last_export": None, "items": {}}, None
    if kind != "file":
        raise Refused(".sync/state.json is a link or not a plain file")
    raw = read_plain_file(path, ".sync/state.json")
    try:
        state = json.loads(raw.decode("utf-8"), object_pairs_hook=no_repeats)
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise Refused(".sync/state.json cannot be read as JSON") from None
    try:
        an_object(state, ("format", "last_export", "items"), "the state")
        if state["format"] != 1 or isinstance(state["format"], bool):
            raise Refused("the state is of a format this tool does not know")
        a_date(state["last_export"], "the state's last export")
        if not isinstance(state["items"], dict):
            raise Refused("the state's items are not an object")
        if len(state["items"]) > 20 * MAX_ITEMS:
            raise Refused("the state holds too many items")
        for item_id, entry in state["items"].items():
            an_id(item_id, "an identifier in the state")
            an_object(entry, ("values", "missing_since", "items_sha256", "open_conflicts"), f"{item_id}")
            an_object(entry["values"], FIELDS, f"the values of {item_id}")
            for field in FIELDS:
                a_text(entry["values"][field], f"the {field} of {item_id}")
            if entry["missing_since"] is not None:
                a_date(entry["missing_since"], f"the missing date of {item_id}")
            if entry["items_sha256"] is not None:
                if not isinstance(entry["items_sha256"], str) or not SHA_RE.match(entry["items_sha256"]):
                    raise Refused(f"the checksum of {item_id} is not a checksum")
            if not isinstance(entry["open_conflicts"], list) or len(entry["open_conflicts"]) > 100:
                raise Refused(f"the open conflicts of {item_id} are not a short list")
            for conflict in entry["open_conflicts"]:
                an_object(conflict, ("field", "old", "since"), f"an open conflict of {item_id}")
                if conflict["field"] not in FIELDS:
                    raise Refused(f"an open conflict of {item_id} names an unknown field")
                a_text(conflict["old"], f"the old value in an open conflict of {item_id}")
                a_date(conflict["since"], f"the date of an open conflict of {item_id}")
    except Refused as error:
        raise Refused(f".sync/state.json cannot be trusted: {error}") from None
    return state, raw


# ---------------------------------------------------------------- looking in a note

def find_in_note(note, value):
    """The first line of the note that has the value as whole words, capitals ignored: (number, line) or None."""
    words = value.split()
    pattern = re.compile(r"(?<![^\W_])" + r"\s+".join(re.escape(word) for word in words) + r"(?![^\W_])", re.IGNORECASE)
    for number, line in enumerate(re.split(r"\r\n|\n", note.decode("utf-8", errors="replace")), start=1):
        if pattern.search(line):
            return number, line
    return None


def shown_line(line):
    line = "".join(char if unicodedata.category(char)[0] != "C" else " " for char in line).strip()
    if len(line) > MAX_TEXT:
        line = line[:MAX_TEXT] + " ..."
    return in_code(line)


# ---------------------------------------------------------------- the sync

def run_sync(source_path, workspace):
    """Returns (exit code, the lines of the report). Raises Refused before anything is written."""
    progress = {"writing": False}
    try:
        return sync_steps(source_path, workspace, progress)
    except OSError as error:
        if not progress["writing"]:
            raise Refused(f"the operating system would not allow it ({error.strerror})") from None
        return 4, [
            f"STOPPED after writing: the operating system refused a read ({error.strerror}).",
            "No note was opened for writing. Run the same sync again.",
        ]


def sync_steps(source_path, workspace, progress):
    exported, source = read_source(source_path)

    if kind_of(workspace) == "link":
        workspace = os.path.realpath(workspace)
    if kind_of(workspace) != "folder":
        raise Refused("the workspace is not a folder that exists")
    folders = {}
    for folder in ("items", "notes", ".sync"):
        kind = kind_of(os.path.join(workspace, folder))
        if kind not in ("none", "folder"):
            raise Refused(f"{folder}/ is a link or not a folder")
        folders[folder] = kind

    state, state_raw = read_state(workspace)
    last = state["last_export"]
    if last is not None and exported < last:
        raise Refused(f"the snapshot was exported on {exported}, before the last one synced ({last})")

    known = state["items"]
    ids = sorted(set(source) | set(known), key=sort_key)

    proper_names = {(item_id + ".md").casefold(): item_id + ".md" for item_id in ids}
    for folder in ("items", "notes"):
        if folders[folder] == "folder":
            for name in sorted(os.listdir(os.path.join(workspace, folder))):
                proper = proper_names.get(name.casefold())
                if proper is not None and proper != name:
                    raise Refused(f"{folder}/{name} differs from {folder}/{proper} only in its capitals: rename it")

    # Every file in notes/, read once, before anything is written.
    notes_before = {}
    notes_other = []
    if folders["notes"] == "folder":
        for name in sorted(os.listdir(os.path.join(workspace, "notes"))):
            path = os.path.join(workspace, "notes", name)
            kind = kind_of(path)
            if kind == "file":
                notes_before[name] = read_plain_file(path, f"notes/{name}")
            elif name[:-3] in ids and name.endswith(".md"):
                raise Refused(f"notes/{name} is a link or not a plain file")
            else:
                notes_other.append((name, kind))

    for folder in WRITABLE_FOLDERS:
        if folders[folder] == "folder":
            for name in sorted(os.listdir(os.path.join(workspace, folder))):
                if name.endswith(TMP_SUFFIX):
                    raise Refused(f"{folder}/{name} is left over from a sync that was stopped: delete it")

    item_lines, conflict_lines, alone_lines = [], [], []
    to_create, to_write = [], []
    new_items = {}

    for item_id in ids:
        previous = known.get(item_id)
        note = notes_before.get(item_id + ".md")
        events = []
        changes = []
        if previous is None:
            values, missing_since, candidates = source[item_id], None, []
            events.append("New")
        elif item_id in source:
            values, missing_since = source[item_id], None
            if previous["missing_since"]:
                events.append(f"Back in the source (it was missing since the export of {previous['missing_since']})")
            for field in FIELDS:
                old, new = previous["values"][field], values[field]
                if old != new:
                    changes.append((field, old))
                    events.append(f"Changed: {field} {in_code(old)} -> {in_code(new)}")
            if not events:
                events.append("Unchanged")
            candidates = list(previous["open_conflicts"])
        else:
            values = previous["values"]
            missing_since = previous["missing_since"] or exported
            if previous["missing_since"]:
                events.append(f"Still missing from the source, since the export of {missing_since}")
            else:
                events.append(
                    "Missing from the source: nothing is deleted" + (", the note is kept" if note is not None else "")
                )
            candidates = list(previous["open_conflicts"])

        was_open = {(c["field"], c["old"].casefold()) for c in candidates}
        for field, old in changes:
            if len(old) < MIN_QUOTE:
                events.append(f"(the old {field} is shorter than {MIN_QUOTE} characters: not looked for in the note)")
            else:
                candidates.append({"field": field, "old": old, "since": exported})

        conflicts, seen = [], set()
        for conflict in candidates:
            key = (conflict["field"], conflict["old"].casefold())
            if key in seen:
                continue
            seen.add(key)
            field, old = conflict["field"], conflict["old"]
            if old.casefold() == values[field].casefold():
                if key in was_open:
                    events.append(f"Conflict closed: the {field} is {in_code(values[field])} again")
                continue
            if note is None:
                if key in was_open:
                    conflicts.append(conflict)
                    conflict_lines.append(
                        f"{item_id}  {field} was {in_code(old)} until the export of {conflict['since']}, and is now "
                        f"{in_code(values[field])} (reported before)"
                    )
                    conflict_lines.append(
                        f"    notes/{item_id}.md is not there to be read. The conflict stays open until a sync can read it."
                    )
                continue
            found = find_in_note(note, old)
            if found:
                conflicts.append(conflict)
                again = "" if conflict["since"] == exported and key not in was_open else " (reported before)"
                conflict_lines.append(
                    f"{item_id}  {field} was {in_code(old)} until the export of {conflict['since']}, and is now "
                    f"{in_code(values[field])}{again}"
                )
                conflict_lines.append(f"    notes/{item_id}.md line {found[0]} still says it: {shown_line(found[1])}")
                conflict_lines.append("    The note was not changed. A person decides what it should say.")
            elif key in was_open:
                events.append(f"Conflict closed: the note no longer says the {field} is {in_code(old)}")

        if note is None:
            to_create.append(item_id)
            events.append(
                f"notes/{item_id}.md created empty" if previous is None
                else f"notes/{item_id}.md was not there: created empty"
            )

        wanted = item_text(item_id, values, missing_since, conflicts)
        target = os.path.join(workspace, "items", item_id + ".md")
        kind = kind_of(target) if folders["items"] == "folder" else "none"
        written_sha = previous["items_sha256"] if previous else None
        if kind == "none":
            to_write.append((item_id, wanted))
            written_sha = sha256(wanted)
            if previous is None:
                events.append(f"items/{item_id}.md written")
            elif previous["items_sha256"] is None:
                events.append(f"items/{item_id}.md written")
            else:
                events.append(f"items/{item_id}.md was not there: written afresh")
        elif kind != "file":
            raise Refused(f"items/{item_id}.md is a link or not a plain file")
        else:
            current = read_plain_file(target, f"items/{item_id}.md")
            if current == wanted:
                written_sha = sha256(wanted)
            elif previous is not None and previous["items_sha256"] == sha256(current):
                to_write.append((item_id, wanted))
                written_sha = sha256(wanted)
                events.append(f"items/{item_id}.md replaced")
            else:
                why = "is not as the sync last wrote it (changed by hand, or left by a sync that was stopped)" \
                    if previous is not None and previous["items_sha256"] else "was not written by the sync"
                alone_lines.append(f"items/{item_id}.md {why}.")
                alone_lines.append(
                    "    The sync did not write it, so it does not show the latest values, marks or conflicts."
                )
                alone_lines.append(
                    f"    Move your text to notes/{item_id}.md, delete items/{item_id}.md, then sync again."
                )
                events.append(f"items/{item_id}.md NOT written (see section 3)")

        new_items[item_id] = {
            "values": values,
            "missing_since": missing_since,
            "items_sha256": written_sha,
            "open_conflicts": conflicts,
        }
        item_lines.append(f"{item_id}  " + "; ".join(events))

    if folders["items"] == "folder":
        for name in sorted(os.listdir(os.path.join(workspace, "items"))):
            if not (name.endswith(".md") and name[:-3] in new_items):
                alone_lines.append(f"items/{name} is not a file of the sync. Left alone.")
    for name in sorted(notes_before):
        if not (name.endswith(".md") and name[:-3] in new_items):
            alone_lines.append(f"notes/{name} belongs to no item the sync knows. Left alone.")
    for name, kind in notes_other:
        alone_lines.append(f"notes/{name} is a {kind}, not a plain file. Not looked into.")

    new_state = {"format": 1, "last_export": exported, "items": new_items}
    new_state_raw = state_text(new_state)

    # ------------------------------------------------------------ writing starts here
    wrote = []
    progress["writing"] = True
    try:
        for folder in ("items", "notes", ".sync"):
            if folders[folder] == "none":
                os.mkdir(os.path.join(workspace, folder))
                wrote.append(f"{folder}/  folder created")
        for item_id in to_create:
            if create_note_if_missing(workspace, item_id):
                wrote.append(f"notes/{item_id}.md  created, 0 bytes")
            else:
                wrote.append(f"notes/{item_id}.md  appeared while the sync ran: left as it is")
        for item_id, data in to_write:
            replace_file(workspace, "items", item_id + ".md", data)
            wrote.append(f"items/{item_id}.md  written")
        if new_state_raw != state_raw:
            replace_file(workspace, ".sync", "state.json", new_state_raw)
            wrote.append(".sync/state.json  written")
    except OSError as error:
        return 4, [
            f"STOPPED part-way: the operating system refused a write ({error.strerror}).",
            "Written before that: " + (", ".join(line.split("  ")[0] for line in wrote) or "nothing"),
            "No note was opened for writing. Run the same sync again. If that sync is refused because of a leftover",
            "file, delete the file it names: it is the sync's own half-written file.",
        ]

    # ------------------------------------------------------------ every note, read again
    checksum_lines = []
    changed = 0
    created = {item_id + ".md" for item_id in to_create}
    for name in sorted(set(notes_before) | created):
        path = os.path.join(workspace, "notes", name)
        after = read_again(path)
        if name in notes_before:
            before_sha = sha256(notes_before[name])
            after_sha = sha256(after) if after is not None else "(no longer a plain file)"
            same = after == notes_before[name]
            changed += 0 if same else 1
            checksum_lines.append(f"notes/{name}")
            checksum_lines.append(f"    before {before_sha}")
            checksum_lines.append(f"    after  {after_sha}  {'same' if same else 'CHANGED'}")
        else:
            is_empty = after == b""
            changed += 0 if is_empty else 1
            checksum_lines.append(f"notes/{name}")
            checksum_lines.append("    before (not there)")
            checksum_lines.append(
                f"    after  {sha256(after) if after is not None else '(not a plain file)'}  "
                + ("new, and empty (0 bytes)" if is_empty else "new, but no longer empty: CHANGED")
            )

    report = [f"Sync of the export of {exported}" + (f" (the last one synced was {last})" if last else " (the first)"), ""]
    report += ["1. Items"] + [f"  {line}" for line in item_lines or ["none"]] + [""]
    report += ["2. Conflicts between a note and the source"]
    report += [f"  {line}" for line in conflict_lines or ["none"]] + [""]
    report += ["3. Files the sync left alone"] + [f"  {line}" for line in alone_lines or ["none"]] + [""]
    report += ["4. What the sync wrote"] + [f"  {line}" for line in wrote or ["nothing"]] + [""]
    report += ["5. Every file in notes/: checksum before the sync wrote anything, and after it finished"]
    report += [f"  {line}" for line in checksum_lines or ["no notes"]] + [""]
    if changed:
        report.append(f"{changed} NOTE(S) CHANGED WHILE THE SYNC RAN. The sync has no code that does this: look for")
        report.append("another program or person writing in notes/ at the same time.")
        return 3, report
    count = len(notes_before)
    report.append(f"Notes that were there before the sync: {count}. Changed: 0.")
    return 0, report


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Refused(message)


def main(argv=None):
    parser = Parser(prog="sync.py", add_help=True, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True, parser_class=Parser)
    sync = commands.add_parser("sync", allow_abbrev=False)
    sync.add_argument("--source", required=True)
    sync.add_argument("--workspace", required=True)
    try:
        args = parser.parse_args(argv)
        code, report = run_sync(args.source, args.workspace)
    except Refused as error:
        say(f"REFUSED: {error}. Nothing was written.")
        return 1
    say("\n".join(report))
    return code


if __name__ == "__main__":
    sys.exit(main())
