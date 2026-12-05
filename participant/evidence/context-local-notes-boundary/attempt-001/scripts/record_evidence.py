#!/usr/bin/env python3
"""Record the two sync logs of the notes-boundary quest.

    python3 -B record_evidence.py          writes logs/sync-run.txt and logs/missing-record.txt
    python3 -B record_evidence.py --dry    prints them and writes nothing

Everything happens on copies in a temporary folder, which is removed at the end. The example files and the tool
are copied there read-only. Nothing is contacted. No time of day is recorded.

The made-up source is context/notes/example/source-1.json, -2 and -3. The notes a person "writes" after the first
sync are the three files under context/notes/example/person-notes: this script copies them into the workspace,
which stands in for a person typing them.

Each numbered check says where its answer comes from:
  [by hand]        an answer worked out without the tool and written here as plain facts: which item is new,
                   changed (which field, from what, to what), unchanged or missing, and which note is in
                   conflict over which value on which line. The tool's wording was not predicted. The check reads
                   what kind of line the tool printed for each item, not its exact words.
  [inputs file]    read from the made-up snapshots or the person's notes under example/. Such a check tests the
                   inputs, not the tool: it shows that what the other checks rely on is so.
  [the folder]     read from the workspace after the sync, by this script
  [second sum]     a checksum taken by another program, /usr/bin/shasum, not by the tool
  [tool's words]   what the tool printed, compared with something else (named in the check)
  [another run]    a further run of the tool, on the workspace or on a second copy of it
  [this log]       read from the text of the log itself
  [kept files]     checksums, taken by this script, of the tool and the example files in the repository. A guard
                   on this script, not a test of the tool.

If a check cannot be made at all (a file it needs is not there), that is recorded as a FAILED line.

Written by an AI assistant (Claude) at the participant's direction.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PARTICIPANT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
SKILL = os.path.join(PARTICIPANT, "skills", "context-local-notes-boundary")
EXAMPLE = os.path.join(PARTICIPANT, "context", "notes", "example")
LOGS = os.path.join(HERE, "..", "logs")
KEPT = [os.path.join(SKILL, "sync.py")] + [os.path.join(EXAMPLE, name) for name in (
    "source-1.json", "source-2.json", "source-3.json",
    os.path.join("person-notes", "ITEM-101.md"), os.path.join("person-notes", "ITEM-102.md"),
    os.path.join("person-notes", "ITEM-103.md"))]
PERSON = ("ITEM-101.md", "ITEM-102.md", "ITEM-103.md")


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def read(path):
    with open(path, "rb") as f:
        return f.read()


def shasum(folder, names):
    """Checksums by another program. {name: sum}"""
    done = subprocess.run(["/usr/bin/shasum", "-a", "256"] + list(names), capture_output=True, text=True, cwd=folder)
    if done.returncode != 0:
        raise RuntimeError("shasum could not be run: " + done.stderr.strip().replace(folder, "(the copy)"))
    return {line.split()[1]: line.split()[0] for line in done.stdout.strip().split("\n")}


def listing(top):
    found = set()
    for folder, names, files in os.walk(top):
        for name in names + files:
            found.add(os.path.relpath(os.path.join(folder, name), top))
    return found


def section(out, number):
    lines = out.split("\n")
    start = next(i for i, line in enumerate(lines) if line.startswith("%d. " % number))
    rest = lines[start + 1:]
    end = next((i for i, line in enumerate(rest) if line == ""), len(rest))
    return [line.strip() for line in rest[:end]]


def kinds(out):
    """What kind of line the tool printed for each item in its section 1: {id: kind}"""
    found = {}
    for line in section(out, 1):
        item_id, _, rest = line.partition("  ")
        first = rest.split(";")[0]
        changed = re.match(r"Changed: (\w+) `(.*)` -> `(.*)`$", first)
        if changed:
            found[item_id] = ("changed",) + changed.groups()
        elif first == "New":
            found[item_id] = ("new",)
        elif first == "Unchanged":
            found[item_id] = ("unchanged",)
        elif first.startswith("Missing from the source"):
            found[item_id] = ("missing",)
        else:
            found[item_id] = ("something else", first)
    return found


def conflicts_reported(out):
    """The conflicts in the tool's section 2: [(id, field, old value, line number or None)]"""
    found = []
    lines = section(out, 2)
    for at, line in enumerate(lines):
        head = re.match(r"(\S+)  (\w+) was `(.*?)` until", line)
        if head:
            number = re.search(r"\.md line (\d+) still says it", lines[at + 1]) if at + 1 < len(lines) else None
            found.append(head.groups() + (int(number.group(1)) if number else None,))
    return found


def listed(facts):
    return "\n".join("%s  %s" % (key, " ".join(value)) for key, value in sorted(facts.items()))


def printed_sums(out):
    """What the tool printed in its section 5: {name: (before, after, word)}"""
    found, name, before = {}, None, None
    for line in section(out, 5):
        if line.startswith("notes/"):
            name = line[len("notes/"):]
        elif line.startswith("before "):
            before = line.split()[1]
        elif line.startswith("after "):
            parts = line.split(None, 2)
            found[name] = (before, parts[1], parts[2] if len(parts) > 2 else "")
    return found


class Log:
    def __init__(self, title):
        self.lines = [title, ""]
        self.number = 0
        self.failed = 0

    def say(self, text=""):
        self.lines.append(text)

    def block(self, text):
        self.lines += ["    | " + line for line in text.rstrip("\n").split("\n")]

    def check(self, tag, what, ok, detail=""):
        self.number += 1
        self.failed += 0 if ok else 1
        self.lines.append("%2d. [%s] %s: %s" % (self.number, tag, what, "ok" if ok else "FAILED"))
        if detail:
            self.lines += ["      " + line for line in detail.split("\n")]

    def text(self):
        return "\n".join(self.lines) + "\n"


class Scene:
    """The temporary folder: read-only copies of the tool and the example, and a workspace."""

    def __init__(self):
        self.top = os.path.realpath(tempfile.mkdtemp(prefix="gtq-notes-"))
        shutil.copy(os.path.join(SKILL, "sync.py"), os.path.join(self.top, "sync.py"))
        shutil.copytree(EXAMPLE, os.path.join(self.top, "example"))
        for folder, names, files in os.walk(self.top):
            for name in files:
                os.chmod(os.path.join(folder, name), 0o444)
        os.mkdir(os.path.join(self.top, "workspace"))
        self.ws = os.path.join(self.top, "workspace")

    def sync(self, snapshot, workspace="workspace"):
        command = [sys.executable, "-B", "sync.py", "sync", "--source", "example/" + snapshot, "--workspace", workspace]
        done = subprocess.run(command, capture_output=True, text=True, cwd=self.top)
        shown = "python3 -B sync.py sync --source example/%s --workspace %s" % (snapshot, workspace)
        return done.returncode, done.stdout + done.stderr, shown

    def person_writes_notes(self):
        for name in PERSON:
            target = os.path.join(self.ws, "notes", name)
            with open(os.path.join(self.top, "example", "person-notes", name), "rb") as f:
                data = f.read()
            with open(target, "wb") as f:
                f.write(data)

    def copy_of_workspace(self, name):
        shutil.copytree(self.ws, os.path.join(self.top, name))
        return os.path.join(self.top, name)

    def identity(self, names):
        found = {}
        for name in names:
            info = os.stat(os.path.join(self.ws, "notes", name))
            found[name] = (info.st_ino, info.st_mtime_ns, info.st_size, info.st_mode)
        return found

    def close(self):
        for folder, names, files in os.walk(self.top):
            os.chmod(folder, 0o755)
        shutil.rmtree(self.top, ignore_errors=True)


def header(log, scene):
    log.say("Made by scripts/record_evidence.py. Every item, note and name in it is made up. Nothing was contacted.")
    log.say("The sync ran on a copy in a temporary folder. \"By hand\" means worked out without the tool: the facts, not")
    log.say("the tool's wording. The header of scripts/record_evidence.py says what each [label] means.")
    log.say("A checksum (sha256) is a short fingerprint of a file's exact contents: one changed byte gives another.")
    log.say("")
    log.say("The tool: sync.py sha256 %s" % sha(os.path.join(SKILL, "sync.py")))
    for name in ("source-1.json", "source-2.json", "source-3.json"):
        log.say("The made-up source: example/%s sha256 %s" % (name, sha(os.path.join(EXAMPLE, name))))
    log.say("")


def footer(log, scene, kept_before, name):
    text_so_far = log.text()
    home = os.path.expanduser("~")
    clean = scene.top not in text_so_far and home not in text_so_far and tempfile.gettempdir() not in text_so_far
    log.check("this log", "this log names no folder outside the copy (no home folder, no temporary folder)", clean)
    same = kept_before == {path: sha(path) for path in KEPT}
    log.check("kept files", "the tool and the example files kept in the repository are as they were before this ran", same)
    log.say("")
    about_inputs = sum(1 for line in log.lines if re.match(r" *\d+\. \[(inputs file|kept files)\]", line))
    log.say("%d checks. Failed: %d. Of the %d, %d test the inputs or guard this script, not the tool."
            % (log.number, log.failed, log.number, about_inputs))


def sync_run(scene, log):
    header(log, scene)
    log.say("STEP 1. The first sync, of the export of 2026-11-02 (three items). Its last line:")
    code1, out1, shown = scene.sync("source-1.json")
    log.say("    $ " + shown)
    log.block(out1.strip().split("\n")[-1])
    log.say("")
    log.say("STEP 2. A person writes three notes (the files under example/person-notes are copied in).")
    scene.person_writes_notes()
    readonly = scene.copy_of_workspace("workspace-readonly")
    sums_before = shasum(os.path.join(scene.ws, "notes"), PERSON)
    for name in PERSON:
        log.say("    notes/%s  %s  (by shasum)" % (name, sums_before[name]))
    files_before = listing(scene.ws)
    same_before = scene.identity(PERSON)
    item_before = read(os.path.join(scene.ws, "items", "ITEM-103.md")).decode()
    log.say("")
    log.say("STEP 3. The second sync, of the export of 2026-11-09. In the source, ITEM-103's status has gone from")
    log.say("\"In review\" to \"Done\", and ITEM-104 is new. Everything the tool printed:")
    code, out, shown = scene.sync("source-2.json")
    log.say("    $ " + shown)
    log.block(out)
    log.say("    exit code %d" % code)
    log.say("")
    log.say("CHECKS")
    expected = {
        "ITEM-101": ("unchanged",),
        "ITEM-102": ("unchanged",),
        "ITEM-103": ("changed", "status", "In review", "Done"),
        "ITEM-104": ("new",),
    }
    log.check("by hand", "what the tool says of each item is what was worked out without it, and it reports one "
              "conflict, on ITEM-103's status, line 3 of the note", kinds(out) == expected and code == 0
              and conflicts_reported(out) == [("ITEM-103", "status", "In review", 3)], listed(expected))
    item_after = read(os.path.join(scene.ws, "items", "ITEM-103.md")).decode()
    log.check("the folder", "a source field changed: items/ITEM-103.md said Status `In review` before and says `Done` now",
              "- Status: `In review`" in item_before and "- Status: `Done`" in item_after and "- Status: `In review`" not in item_after)
    log.check("the folder", "a record was added: items/ITEM-104.md was not there before and is there now",
              os.path.join("items", "ITEM-104.md") not in files_before and os.path.isfile(os.path.join(scene.ws, "items", "ITEM-104.md")))
    new_note = read(os.path.join(scene.ws, "notes", "ITEM-104.md"))
    log.check("the folder", "the new record's notes area is empty: notes/ITEM-104.md is there and holds nothing, 0 bytes",
              new_note == b"" and os.path.getsize(os.path.join(scene.ws, "notes", "ITEM-104.md")) == 0 and os.path.join("notes", "ITEM-104.md") not in files_before,
              "its size, as the file system gives it: %d bytes" % os.path.getsize(os.path.join(scene.ws, "notes", "ITEM-104.md")))
    sums_after = shasum(os.path.join(scene.ws, "notes"), PERSON)
    log.check("second sum", "every note has the same checksum after the sync as before it, by shasum", sums_after == sums_before,
              "\n".join("notes/%s  before %s\n%s  after  %s" % (n, sums_before[n], " " * (len(n) + 6), sums_after[n]) for n in PERSON))
    printed = printed_sums(out)
    log.check("tool's words", "the before and after checksums the tool printed are the ones shasum gives",
              all(printed.get(n, ("", "", ""))[:2] == (sums_before[n], sums_after[n]) and printed[n][2] == "same" for n in PERSON))
    originals = all(read(os.path.join(scene.ws, "notes", n)) == read(os.path.join(EXAMPLE, "person-notes", n)) for n in PERSON)
    log.check("the folder", "every note is byte for byte the file the person wrote (compared with example/person-notes)", originals)
    log.check("the folder", "every note is the same file as before, not a copy put in its place (same file number, same "
              "time of last change, same size, same permissions)", scene.identity(PERSON) == same_before)
    files_after = listing(scene.ws)
    log.check("the folder", "nothing was removed, and the only new files are items/ITEM-104.md and notes/ITEM-104.md",
              files_after - files_before == {os.path.join("items", "ITEM-104.md"), os.path.join("notes", "ITEM-104.md")}
              and not files_before - files_after)

    for name in PERSON:
        os.chmod(os.path.join(readonly, "notes", name), 0o444)
    try:
        with open(os.path.join(readonly, "notes", PERSON[0]), "ab") as f:
            f.write(b"x")
        blocked = False
    except PermissionError:
        blocked = True
    code_ro, out_ro, _ = scene.sync("source-2.json", "workspace-readonly")
    log.check("another run", "the same sync on a second copy whose notes were first made read-only gives the same report. "
              "(This script's own try at writing one of those notes was refused by the operating system.)",
              blocked and code_ro == 0 and out_ro == out)
    return out


def missing_record(scene, log, out2):
    header(log, scene)
    log.say("Before this log starts, the workspace has had two syncs (see logs/sync-run.txt): three items, three notes")
    log.say("written by a person, then ITEM-103's status changed to \"Done\" and ITEM-104 was added.")
    log.say("")
    names = PERSON + ("ITEM-104.md",)
    sums_before = shasum(os.path.join(scene.ws, "notes"), names)
    files_before = listing(scene.ws)
    note_102 = read(os.path.join(scene.ws, "notes", "ITEM-102.md"))
    log.say("STEP 1. The third sync, of the export of 2026-11-16. In the source, ITEM-102 is no longer there, and")
    log.say("ITEM-101's priority has gone from \"High\" to \"Low\". Everything the tool printed:")
    code, out, shown = scene.sync("source-3.json")
    log.say("    $ " + shown)
    log.block(out)
    log.say("    exit code %d" % code)
    log.say("")
    log.say("CHECKS: the record that vanished")
    expected = {
        "ITEM-101": ("changed", "priority", "High", "Low"),
        "ITEM-102": ("missing",),
        "ITEM-103": ("unchanged",),
        "ITEM-104": ("unchanged",),
    }
    log.check("by hand", "what the tool says of each item is what was worked out without it",
              kinds(out) == expected and code == 0, listed(expected))
    with open(os.path.join(EXAMPLE, "source-3.json"), encoding="utf-8") as f:
        source3 = f.read()
    with open(os.path.join(EXAMPLE, "source-2.json"), encoding="utf-8") as f:
        source2 = f.read()
    log.check("inputs file", "ITEM-102 is in example/source-2.json and is not in example/source-3.json",
              '"ITEM-102"' in source2 and "ITEM-102" not in source3)
    marked = read(os.path.join(scene.ws, "items", "ITEM-102.md")).decode()
    log.check("the folder", "it is flagged, not deleted: items/ITEM-102.md is still there, says MISSING FROM THE SOURCE "
              "since the export of 2026-11-16, and keeps the last values seen",
              "**MISSING FROM THE SOURCE since the export of 2026-11-16.**" in marked and "- Title: `Tidy the audit log`" in marked
              and "- Status: `To do`" in marked and "- Priority: `Low`" in marked)
    log.say("      items/ITEM-102.md, whole:")
    log.block(marked)
    log.check("the folder", "its note is kept: notes/ITEM-102.md is there and is byte for byte what it was",
              read(os.path.join(scene.ws, "notes", "ITEM-102.md")) == note_102
              and note_102 == read(os.path.join(EXAMPLE, "person-notes", "ITEM-102.md")))
    sums_after = shasum(os.path.join(scene.ws, "notes"), names)
    log.check("second sum", "all four notes have the same checksum after the sync as before it, by shasum", sums_after == sums_before,
              "\n".join("notes/%s  before %s\n%s  after  %s" % (n, sums_before[n], " " * (len(n) + 6), sums_after[n]) for n in names))
    printed = printed_sums(out)
    log.check("tool's words", "the before and after checksums the tool printed are the ones shasum gives",
              all(printed.get(n, ("", "", ""))[:2] == (sums_before[n], sums_after[n]) and printed[n][2] == "same" for n in names))
    log.check("the folder", "no file was removed from the workspace and none was added", listing(scene.ws) == files_before)

    log.say("")
    log.say("CHECKS: the conflict. A conflict is a note that quotes a source value that has since changed.")
    with open(os.path.join(EXAMPLE, "source-1.json"), encoding="utf-8") as f:
        source1 = f.read()
    line_103 = [line for line in source1.split("\n") if '"ITEM-103"' in line] + \
               [line for line in source2.split("\n") if '"ITEM-103"' in line] + \
               [line for line in source3.split("\n") if '"ITEM-103"' in line]
    log.check("inputs file", "ITEM-103's status is \"In review\" in the first snapshot and \"Done\" in the second and third",
              len(line_103) == 3 and '"status": "In review"' in line_103[0] and '"status": "Done"' in line_103[1]
              and '"status": "Done"' in line_103[2])
    note_103 = read(os.path.join(scene.ws, "notes", "ITEM-103.md")).decode()
    note_lines = read(os.path.join(EXAMPLE, "person-notes", "ITEM-103.md")).decode().split("\n")
    log.check("inputs file", "the person's note on ITEM-103 (example/person-notes) quotes the old value: its line 3 has "
              "the words \"In review\"", "in review" in note_lines[2].lower(), "line 3: " + note_lines[2])
    log.check("by hand", "the third sync reports that conflict and no other: ITEM-103, status, old value \"In review\", "
              "line 3 of the note", conflicts_reported(out) == [("ITEM-103", "status", "In review", 3)])
    again, first = section(out, 2), section(out2, 2)
    log.check("tool's words", "the second sync (logs/sync-run.txt) reported it first, when the value changed; the third "
              "sync's report of it is the same but for the words \"(reported before)\"",
              len(first) == 3 and "(reported before)" not in first[0] and again[0] == first[0] + " (reported before)"
              and again[1:] == first[1:] and "still says it: `Still In review with the payments team." in again[1])
    log.check("tool's words + the folder", "ITEM-101's priority changed too, and no conflict is reported for it: its note has neither "
              "\"High\" nor \"Low\" in it",
              not any("ITEM-101" in line for line in section(out, 2))
              and "high" not in read(os.path.join(scene.ws, "notes", "ITEM-101.md")).decode().lower()
              and "low" not in read(os.path.join(scene.ws, "notes", "ITEM-101.md")).decode().lower())
    item_103 = read(os.path.join(scene.ws, "items", "ITEM-103.md")).decode()
    log.check("the folder", "the conflict is not settled silently: the note still says \"In review\", byte for byte as "
              "the person wrote it, and items/ITEM-103.md lists the conflict as open",
              note_103.encode() == read(os.path.join(EXAMPLE, "person-notes", "ITEM-103.md"))
              and "## Open conflicts with the note" in item_103
              and "- Status was `In review` until the export of 2026-11-09. Open until the note no longer says so." in item_103)

    log.say("")
    log.say("STEP 2. A person settles the conflict: this script rewrites notes/ITEM-103.md, as a person would, to say")
    log.say("\"Done on 9 November. Nothing left to chase.\" Then the same export is synced again. Sections 1 and 2:")
    fixed = b"# Notes on ITEM-103\n\nDone on 9 November. Nothing left to chase.\n"
    with open(os.path.join(scene.ws, "notes", "ITEM-103.md"), "wb") as f:
        f.write(fixed)
    code4, out4, shown = scene.sync("source-3.json")
    log.say("    $ " + shown)
    log.block("\n".join(out4.split("\n")[2:11]))
    log.check("another run", "once the note no longer has the words, the conflict is closed and said to be closed, and "
              "the note is what the person wrote",
              code4 == 0 and section(out4, 2) == ["none"]
              and any("ITEM-103  Unchanged; Conflict closed: the note no longer says the status is `In review`" in line
                      for line in section(out4, 1))
              and read(os.path.join(scene.ws, "notes", "ITEM-103.md")) == fixed
              and "Open conflicts" not in read(os.path.join(scene.ws, "items", "ITEM-103.md")).decode())

    log.say("")
    log.say("STEP 3. A person types a line into items/ITEM-101.md by mistake. The same export is synced again. Section 3:")
    with open(os.path.join(scene.ws, "items", "ITEM-101.md"), "ab") as f:
        f.write(b"Tried restarting the session store, no luck.\n")
    typed = read(os.path.join(scene.ws, "items", "ITEM-101.md"))
    code5, out5, shown = scene.sync("source-3.json")
    log.say("    $ " + shown)
    log.block("\n".join(section(out5, 3)))
    log.check("another run", "the sync does not write over what the person typed: the file is left as it is, and the "
              "report says where to move the text",
              code5 == 0 and read(os.path.join(scene.ws, "items", "ITEM-101.md")) == typed
              and section(out5, 3) == [
                  "items/ITEM-101.md is not as the sync last wrote it (changed by hand, or left by a sync that was stopped).",
                  "The sync did not write it, so it does not show the latest values, marks or conflicts.",
                  "Move your text to notes/ITEM-101.md, delete items/ITEM-101.md, then sync again."]
              and section(out5, 4) == ["nothing"])


NOT_SHOWN = {
    "sync-run.txt": [
        "What this does not show:",
        "- That no other input could make the tool write a note. The tests, the planted bugs and the tool's source are",
        "  the evidence for that, and they have limits of their own (see PROOF.md).",
        "- Anything about a real source. The \"source\" is three files of made-up items. No system was contacted.",
        "- That a person, or another program, cannot change a note. The sync only answers for itself.",
        "- That the sync writes nothing in notes/ at all. It creates an empty file for a new item: here, ITEM-104's.",
        "- The time of last change is as the file system records it. A program can set it back; the tool has no code",
        "  that does.",
    ],
    "missing-record.txt": [
        "What this does not show:",
        "- That every stale note is found. Only a note with the old value in it, as whole words on one line, is",
        "  found. A note that says the same thing in other words is not, and nor is a note that was wrong before",
        "  the first sync.",
        "- That every reported conflict is a real one. A word that only happens to match is reported too.",
        "- Why ITEM-102 left the source. The sync cannot know: deleted, moved and filtered out look the same to it.",
        "- Anything about a real source. No system was contacted.",
    ],
}


def main(argv):
    if argv not in ([], ["--dry"]):
        print("REFUSED: the only option is --dry")
        return 1
    kept_before = {path: sha(path) for path in KEPT}
    scene = Scene()
    try:
        run_log = Log("SYNC RUN: a sync that changes a source field, adds a record and leaves every note byte-identical")
        out2 = ""
        try:
            out2 = sync_run(scene, run_log)
        except Exception as error:  # a check that could not be made is a failed check, and is recorded
            run_log.check("this script", "every check could be made", False, "stopped by %s: %s" % (type(error).__name__, str(error).replace(scene.top, "(the copy)")))
        footer(run_log, scene, kept_before, "sync-run.txt")
        missing_log = Log("MISSING RECORD: a record that vanished from the source is flagged with its notes kept, and a "
                          "note that contradicts an updated field is reported as a conflict")
        try:
            missing_record(scene, missing_log, out2)
        except Exception as error:
            missing_log.check("this script", "every check could be made", False, "stopped by %s: %s" % (type(error).__name__, str(error).replace(scene.top, "(the copy)")))
        footer(missing_log, scene, kept_before, "missing-record.txt")
    finally:
        scene.close()
    failed = 0
    for name, log in (("sync-run.txt", run_log), ("missing-record.txt", missing_log)):
        text = log.text() + "\n" + "\n".join(NOT_SHOWN[name]) + "\n"
        failed += log.failed
        if argv:
            print(text)
        else:
            with open(os.path.join(LOGS, name), "w", encoding="utf-8") as f:
                f.write(text)
            print("%s: %d checks, %d failed" % (name, log.number, log.failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
