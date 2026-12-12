#!/usr/bin/env python3
"""Do the tests of the notes-boundary sync notice when a rule or a safeguard is taken out? For each line below, a
COPY of the skill (and of the example files under context/notes that some tests read) is made in a temporary
folder, one thing in the copy is broken, and the copy's tests are run. A bug the tests do not notice is reported as
NOT NOTICED. The real skill is never changed. Nothing is contacted.

Three of the tests read the tool's source instead of running it. A bug that only those three notice is marked, so
that it is plain which bugs are caught by what the tool does.

    python3 -B planted_bugs.py            prints the record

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
CONTEXT = os.path.join(PARTICIPANT, "context", "notes")
T = "sync.py"
READS_THE_SOURCE = ("test_the_source_changes_files_in_two_functions_only", "test_the_two_reading_opens_cannot_write",
                    "test_no_clock_and_nothing_outside_the_machine")

BUGS = [
    # ---- the boundary itself
    ("a notes file is created by emptying whatever is there (criteria 2, 3)",
     "os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)\n    except FileExistsError:",
     "os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o644)\n    except FileExistsError:"),
    ("a note that is there is handed a fresh heading whenever its item changes (criteria 2, 3)",
     '        wanted = item_text(item_id, values, missing_since, conflicts)\n',
     '        if changes and note is not None:\n            open(os.path.join(workspace, "notes", item_id + ".md"), "wb").write(b"# Notes\n" + note)\n'
     '        wanted = item_text(item_id, values, missing_since, conflicts)\n'),
    ("the function that writes in items/ also accepts notes/ (criterion 2)",
     'WRITABLE_FOLDERS = ("items", ".sync")',
     'WRITABLE_FOLDERS = ("items", ".sync", "notes")'),
    ("an items file is written in place, so a hard link carries the write elsewhere (criterion 2)",
     "    os.replace(temporary, target)",
     '    open(target, "wb").write(data)\n    os.remove(temporary)'),
    ("a conflict is settled silently: the note is rewritten with the new value (criterion 6)",
     "                conflicts.append(conflict)\n                again =",
     '                conflicts.append(conflict)\n                open(os.path.join(workspace, "notes", item_id + ".md"), "wb")'
     ".write(note.replace(old.encode(), values[field].encode()))\n                again ="),
    ("the note of a record that vanished is deleted (criterion 5)",
     '            missing_since = previous["missing_since"] or exported\n',
     '            missing_since = previous["missing_since"] or exported\n'
     '            if note is not None and not previous["missing_since"]:\n'
     '                os.remove(os.path.join(workspace, "notes", item_id + ".md"))\n'),
    ("a note that is a link is passed over instead of refused",
     '                raise Refused(f"notes/{name} is a link or not a plain file")',
     "                continue"),
    ("a folder that is a link is accepted",
     '        if kind not in ("none", "folder"):',
     "        if False:"),
    # ---- the checksums
    ("the 'after' checksum is not taken from the file: the 'before' one is printed again (criterion 3)",
     "        after = read_again(path)",
     '        after = notes_before.get(name, b"")'),
    ("a note that changed while the sync ran does not change the exit code",
     "        return 3, report",
     "        return 0, report"),
    ("a changed note is still called 'same'",
     "            same = after == notes_before[name]",
     "            same = True"),
    # ---- new records
    ("a new record gets no notes file (criterion 4)",
     "        if note is None:\n            to_create.append(item_id)",
     "        if note is None and previous is not None:\n            to_create.append(item_id)"),
    ("a new notes file is not empty: a heading is written into it (criterion 4)",
     "    os.close(handle)\n    return True",
     '    os.write(handle, b"# Notes\\n")\n    os.close(handle)\n    return True'),
    ("a new notes file that is no longer empty is still called empty",
     '            is_empty = after == b""',
     "            is_empty = True"),
    ("a new notes file that is no longer empty does not change the exit code",
     "            changed += 0 if is_empty else 1",
     "            changed += 0"),
    # ---- missing records
    ("a record that vanished is forgotten: no flag, no report (criterion 5)",
     "    ids = sorted(set(source) | set(known), key=sort_key)",
     "    ids = sorted(set(source), key=sort_key)"),
    ("a record that vanished is not marked in its items file (criterion 5)",
     "    if missing_since:\n        lines += [",
     "    if False:\n        lines += ["),
    ("the date a record went missing moves forward at every sync",
     '            missing_since = previous["missing_since"] or exported\n',
     "            missing_since = exported\n"),
    ("a record that comes back keeps its MISSING mark",
     "            values, missing_since = source[item_id], None\n            if previous",
     '            values, missing_since = source[item_id], previous["missing_since"]\n            if previous'),
    # ---- conflicts
    ("conflicts are never reported (criterion 6)",
     "            if found:\n                conflicts.append(conflict)",
     "            if False:\n                conflicts.append(conflict)"),
    ("a conflict is reported once, then forgotten (criterion 6)",
     '            candidates = list(previous["open_conflicts"])\n        else:',
     "            candidates = []\n        else:"),
    ("the old value is found inside longer words",
     'r"(?<![^\\W_])" + ',
     '"" + '),
    ("an underscore before the words hides them (markdown italics)",
     'r"(?<![^\\W_])" + ',
     'r"(?<!\\w)" + '),
    ("the old value is found at the start of longer words",
     ' + r"(?![^\\W_])", re.IGNORECASE)',
     ", re.IGNORECASE)"),
    ("capitals are not ignored",
     ' + r"(?![^\\W_])", re.IGNORECASE)',
     ' + r"(?![^\\W_])")'),
    ("the words of a value must be exactly one space apart",
     'r"\\s+".join(',
     'r" ".join('),
    ("a value of two characters is looked for",
     "            if len(old) < MIN_QUOTE:",
     "            if False:"),
    ("a value of three characters is not looked for",
     "            if len(old) < MIN_QUOTE:",
     "            if len(old) <= MIN_QUOTE:"),
    ("a conflict stays open after the field has the old value again",
     "            if old.casefold() == values[field].casefold():",
     "            if False:"),
    ("the line number of a conflict counts from 0",
     'errors="replace")), start=1):\n        if pattern.search(line):',
     'errors="replace")), start=0):\n        if pattern.search(line):'),
    ("a form feed in a note is counted as the end of a line",
     're.split(r"\\r\\n|\\n", note.decode("utf-8", errors="replace"))',
     'note.decode("utf-8", errors="replace").splitlines()'),
    ("the same conflict listed twice is reported twice",
     "            if key in seen:\n                continue",
     "            if False:\n                continue"),
    ("the note's line is shown as it came, not as code",
     "    return in_code(line)",
     "    return line"),
    ("a conflict closed because the value is back is said to be closed because the note changed",
     'events.append(f"Conflict closed: the {field} is {in_code(values[field])} again")',
     'events.append(f"Conflict closed: the note no longer says the {field} is {in_code(old)}")'),
    ("nothing is said when a conflict closes because the value is back",
     'if key in was_open:\n                    events.append(f"Conflict closed: the {field} is',
     'if False:\n                    events.append(f"Conflict closed: the {field} is'),
    ("a conflict is closed when the notes file is not there to be read",
     "            if note is None:\n                if key in was_open:",
     "            if note is None:\n                if False:"),
    ("a record that vanishes loses its open conflicts",
     'candidates = list(previous["open_conflicts"])\n\n        was_open',
     "candidates = []\n\n        was_open"),
    ("a record that comes back loses its open conflicts",
     '            candidates = list(previous["open_conflicts"])\n        else:',
     '            candidates = [] if previous["missing_since"] else list(previous["open_conflicts"])\n        else:'),
    ("a closed conflict is not said to be closed",
     "            elif key in was_open:",
     "            elif False:"),
    ("an open conflict is not listed in the items file",
     '    if conflicts:\n        lines += ["", "## Open conflicts with the note", ""]',
     '    if False:\n        lines += ["", "## Open conflicts with the note", ""]'),
    # ---- files in items/
    ("an items file a person changed is written over",
     '            elif previous is not None and previous["items_sha256"] == sha256(current):',
     "            elif previous is not None:"),
    ("an items file the sync never wrote is written over",
     '            elif previous is not None and previous["items_sha256"] == sha256(current):',
     "            elif True:"),
    ("a changed field is reported but the items file is not replaced (criterion 3's 'changes source data')",
     '                to_write.append((item_id, wanted))\n                written_sha = sha256(wanted)\n                events.append(f"items/{item_id}.md replaced")',
     '                written_sha = sha256(wanted)\n                events.append(f"items/{item_id}.md replaced")'),
    ("a value from the source is written into the items file as it came, not as code",
     'lines += [f"- {LABEL[field]}: {in_code(values[field])}" for field in FIELDS]',
     'lines += [f"- {LABEL[field]}: {values[field]}" for field in FIELDS]'),
    ("the items file does not name the notes file",
     '        f"Written by the sync. Do not write here. Put your notes in `notes/{item_id}.md`.",',
     '        "Written by the sync.",'),
    ("the same snapshot twice writes the state file again",
     "        if new_state_raw != state_raw:",
     "        if True:"),
    ("a vanished record's note is said to be kept when there is no note",
     '(", the note is kept" if note is not None else "")',
     '", the note is kept"'),
    # ---- what is refused
    ("an items file that is a link or a folder is refused without being named",
     '        elif kind != "file":\n            raise Refused(f"items/{item_id}.md is a link or not a plain file")',
     '        elif kind != "file":\n            raise Refused("something is wrong")'),
    ("a state file may list any number of open conflicts",
     'or len(entry["open_conflicts"]) > 100:',
     'or False:'),
    ("a state file may hold any number of items",
     '        if len(state["items"]) > 20 * MAX_ITEMS:',
     "        if False:"),
    ("a notes file whose name differs only in its capitals is not refused",
     "                if proper is not None and proper != name:",
     "                if False:"),
    ("a folder the sync may not read gives a crash, not a refusal",
     '        if not progress["writing"]:\n            raise Refused(',
     '        if not progress["writing"]:\n            raise\n            raise Refused('),
    ("a note that cannot be read again after the writes is called a refusal with nothing written",
     "    except (OSError, Refused):\n        return None",
     "    except ZeroDivisionError:\n        return None"),
    ("a failed swap leaves the half-written file behind",
     "            os.unlink(temporary)  # the",
     "            pass  # the"),
    ("a leftover temporary file in .sync/ is ignored",
     '    for folder in WRITABLE_FOLDERS:\n        if folders[folder] == "folder":',
     '    for folder in ("items",):\n        if folders[folder] == "folder":'),
    ("a character the terminal cannot show stops the report",
     'errors="backslashreplace"',
     'errors="strict"'),
    ("an identifier may be any text, a path included",
     'ID_RE = re.compile(r"[A-Z][A-Z0-9]{0,19}-[0-9]{1,9}\\Z")',
     'ID_RE = re.compile(r".+\\Z", re.S)'),
    ("the same identifier twice in a snapshot is accepted",
     "        if item_id in items:",
     "        if False:"),
    ("the same name twice in one object is accepted",
     "        if key in seen:\n            raise Refused",
     "        if False:\n            raise Refused"),
    ("a value with a line break in it is accepted",
     '        if unicodedata.category(char) in ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp"):',
     "        if False:"),
    ("a value of 201 characters is accepted",
     "    if len(value) > MAX_TEXT:",
     "    if len(value) > MAX_TEXT + 1:"),
    ("a field the tool does not know is accepted",
     "    if set(value) != set(keys):",
     "    if set(keys) - set(value):"),
    ("501 items are accepted",
     '    if len(data["items"]) > MAX_ITEMS:',
     '    if len(data["items"]) > MAX_ITEMS + 1:'),
    ("a snapshot older than the last one is accepted",
     "    if last is not None and exported < last:",
     "    if False:"),
    ("a snapshot of the same date as the last one is refused",
     "    if last is not None and exported < last:",
     "    if last is not None and exported <= last:"),
    ("a date that is no real date is accepted",
     "        datetime.date.fromisoformat(value)\n",
     "        pass\n"),
    ("a leftover temporary file is ignored",
     "                if name.endswith(TMP_SUFFIX):",
     "                if False:"),
    ("a checksum in the state file may be anything",
     '                if not isinstance(entry["items_sha256"], str) or not SHA_RE.match(entry["items_sha256"]):',
     "                if False:"),
    ("an open conflict in the state file may name any field",
     '                if conflict["field"] not in FIELDS:',
     "                if False:"),
    ("a state file of another format is used",
     '        if state["format"] != 1 or isinstance(state["format"], bool):',
     "        if False:"),
    ("an option the tool does not know is passed over",
     "        args = parser.parse_args(argv)",
     "        args, _ = parser.parse_known_args(argv)"),
    # ---- the report
    ("items are listed in the order of their text, not their numbers",
     "    return (prefix, int(number))",
     "    return (prefix, number)"),
    ("a write the operating system refuses is reported as done",
     "        return 4, [\n            f\"STOPPED part-way",
     "        return 0, [\n            f\"STOPPED part-way"),
    ("the report gives the workspace's full path",
     '    report += ["1. Items"]',
     '    report += [workspace, "1. Items"]'),
]


def main():
    with open(os.path.join(SKILL, T), encoding="utf-8") as f:
        source = f.read()
    with open(os.path.join(SKILL, "tests", "test_sync.py"), "rb") as f:
        tests_sha = hashlib.sha256(f.read()).hexdigest()
    print("Planted bugs: does the test set of the notes-boundary sync notice each one?")
    print("sync.py sha256 %s." % hashlib.sha256(source.encode("utf-8")).hexdigest())
    print("tests/test_sync.py sha256 %s." % tests_sha)
    print("Each bug is planted in a copy of the skill in a temporary folder. The real skill is not changed. Nothing is contacted.")
    print("'by what the tool does' counts the failing tests that run the tool. Three tests read its source instead.")
    print("")
    clean, said, _ = run(None)
    print("  With no bug planted: %s" % ("every test passes (%s)" % said if clean else "THE TESTS FAIL (%s): nothing below means anything" % said))
    missed = source_only = 0
    for number, (what, old, new) in enumerate(BUGS, 1):
        if source.count(old) != 1:
            print("  %2d. %s: COULD NOT BE PLANTED (the line to change is there %d times)" % (number, what, source.count(old)))
            missed += 1
            continue
        passed, said, failing = run(source.replace(old, new))
        missed += passed
        behaviour = [name for name in failing if name not in READS_THE_SOURCE]
        if passed:
            verdict = "NOT NOTICED: every test still passes"
        elif not behaviour:
            source_only += 1
            verdict = "noticed ONLY by a test that reads the source (%d)" % len(failing)
        else:
            verdict = "noticed by %d test(s), %d of them by what the tool does" % (len(failing), len(behaviour))
        print("  %2d. %s: %s" % (number, what, verdict))
    print("")
    print("%d bugs planted. Noticed: %d. Not noticed, or not planted: %d." % (len(BUGS), len(BUGS) - missed, missed))
    print("Noticed only by a test that reads the source: %d." % source_only)
    print("What this shows: for these %d ways of breaking the program, a test fails. It does not show that no other way exists." % len(BUGS))
    return 1 if missed or not clean else 0


def run(source):
    folder = tempfile.mkdtemp(prefix="gtq-planted-")
    try:
        copy = os.path.join(folder, "skills", "context-local-notes-boundary")
        shutil.copytree(SKILL, copy, ignore=shutil.ignore_patterns("__pycache__", ".claude"))
        shutil.copytree(os.path.join(CONTEXT, "example"), os.path.join(folder, "context", "notes", "example"))
        if source is not None:
            with open(os.path.join(copy, T), "w", encoding="utf-8") as f:
                f.write(source)
        done = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", os.path.join(copy, "tests")], capture_output=True, text=True, cwd=copy)
        lines = [line for line in done.stderr.strip().split("\n") if line.strip()]
        ran = [line for line in lines if line.startswith("Ran ")]
        failing = sorted(set(re.findall(r"^(?:FAIL|ERROR): (\w+)", done.stderr, re.M)))
        return done.returncode == 0, "%s: %s" % (ran[0].split(" in ")[0] if ran else "the tests did not run", lines[-1] if lines else ""), failing
    finally:
        for top, names, files in os.walk(folder):
            os.chmod(top, 0o755)
        shutil.rmtree(folder, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
