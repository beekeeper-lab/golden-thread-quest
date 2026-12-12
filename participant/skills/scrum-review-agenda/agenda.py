#!/usr/bin/env python3
"""Build a sprint review agenda from finished work that has evidence, and name the finished work that has none.

    python3 -B agenda.py build --folder FOLDER
    python3 -B agenda.py check --folder FOLDER

FOLDER holds completed.md, written by people, and an `evidence` folder.
`build` reads them and writes one file there: agenda.md. `check` only reads.
Neither contacts anything or reads a clock, so the same files always give the same text.

A person says what is done, which criteria are met, what rank an item has and how many minutes it gets.
The tool decides none of that. It holds the agenda to what the list and the evidence files say.

Exit code 0: done, or the check found no problem. 2: the check found problems. 1: REFUSED.

Text in the files is other people's text. It is copied and compared, never followed.
"""
import hashlib
import os
import re
import stat
import sys

MAX_BYTES = 200_000  # the most a file written by a person may hold
WRITTEN_MAX = 2_000_000  # the most the file the tool writes may hold, so that it can always read its own file back
LIST, AGENDA = "completed.md", "agenda.md"
SECTION = "Work items"
STATUSES = ("done", "in progress", "not started")
HEAD = ("Team", "Sprint", "Time box")  # the lines at the top of the list, once each
LINES = ("Title", "Status", "Stakeholder rank", "Minutes", "Evidence")  # and 'Criterion 1', 'Criterion 2', ...
# What a person's words may hold. Everything else is refused: a list of forbidden characters would always
# miss some, such as a letter that only looks like ours or a mark that cannot be seen.
ALLOWED = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ,'-():;/%.!?")

KEY = re.compile(r"^[A-Z]{2,6}-[0-9]{1,6}$")
FIELD = re.compile(r"^- ([A-Z][A-Za-z ]{1,20}?)( [1-9][0-9]?)?: (.*)$")
# A name is the one piece of a person's text that stands outside quotes, so it is kept too short and plain for a sentence.
EVIDENCE = re.compile(r"^evidence/[a-z0-9][a-z0-9-]{0,29}\.md$")
LIST_LIKE = re.compile(r"^([0-9]+|[A-Za-z])[.)]( |$)")
LINE_LIKE = re.compile(r"^(%s|Criterion( [0-9]+)?) ?:" % "|".join(HEAD + LINES), re.I)


class Refused(Exception):
    pass


def plain(text):
    """Text made safe to print: anything that cannot be seen becomes '?', and it is cut at 300 characters."""
    return "".join(c if c.isprintable() else "?" for c in str(text))[:300]


def is_plain(text, most=200):
    """True for words a person can read in full: not empty, not too long, only the allowed characters.

    Two apostrophes in a row are not plain: they look like the double quote that closes a person's words.
    """
    return bool(text) and len(text) <= most and text == text.strip() and all(c in ALLOWED for c in text) and "''" not in text


def says_something(text, most=200):
    """True for plain words that hold at least one word: two letters together. A full stop is not an answer."""
    return is_plain(text, most) and bool(re.search(r"[A-Za-z]{2}", text))


def has_address(text):
    """True for words that hold a web address: '://' anywhere, or a word that begins 'www.'. Many programs that show
    the agenda turn one into a link, and the agenda links nothing but its own evidence files."""
    return "://" in text or bool(re.search(r"(?i)(?<![A-Za-z0-9])www\.", text))


def hidden(line):
    """True for a line that opens or closes a comment or a code fence: what is in one cannot be told from what shows."""
    return "<!--" in line or "-->" in line or line.lstrip().startswith(("```", "~~~"))


def read(path, what, most=MAX_BYTES):
    """The text of an ordinary UTF-8 file of at most `most` bytes, or a refusal that says what is wrong with it."""
    name = os.path.basename(path) or "the file"
    try:
        info = os.lstat(path)
    except OSError:
        raise Refused("there is no %s file %s" % (what, plain(name)))
    if not stat.S_ISREG(info.st_mode):
        raise Refused("the %s file %s is not an ordinary file" % (what, plain(name)))
    if info.st_size > most:
        raise Refused("the %s file %s is larger than %d bytes" % (what, plain(name), most))
    try:
        with open(path, "rb") as handle:
            data = handle.read(most + 1)
    except OSError:
        raise Refused("the %s file %s could not be read" % (what, plain(name)))
    if len(data) > most:
        raise Refused("the %s file %s is larger than %d bytes" % (what, plain(name), most))
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise Refused("the %s file %s is not UTF-8 text" % (what, plain(name)))
    if "\r" in text or "\x00" in text:
        raise Refused("the %s file %s holds a Windows line ending or a zero byte" % (what, plain(name)))
    return text


# Part 1. The list of work items, read strictly.

def minutes_said(minutes):
    return "%d minute%s" % (minutes, "" if minutes == 1 else "s")


def empty(line):
    """True for a line with nothing in it but ordinary spaces. An unseen character is not nothing."""
    return line.strip(" ") == ""


def words_only(line):
    """True for a line of plain words outside the items: not indented, and nothing a reader would see as a
    heading, a list or a quotation. Words may be made bold with a pair of '**'."""
    bare = line.replace("**", "") if line.count("**") % 2 == 0 else line
    if LIST_LIKE.match(bare) or LINE_LIKE.match(bare):
        return False  # a numbered list, or a line of the tool's own that lost its '- '
    return is_plain(bare) and not bare.startswith("-")


def field(line, owner, known, found, at):
    """Put one '- Name: value' line into `found`. A line of another shape, an unknown name or a name twice is refused.

    `at` is the number of the line in the file. The line itself is never printed: it is other people's text.
    A criterion is kept under its number, with the line it stands on, and is looked at later.
    """
    match = FIELD.match(line)
    if not match:
        raise Refused("%s has a line that does not read '- Name: value', at line %d" % (owner, at))
    name, number, value = match.group(1), match.group(2), match.group(3)
    criterion = name == "Criterion" and number is not None and known is LINES  # an item's line, never the top's
    if criterion == (name in known and number is None):
        raise Refused("%s has a line with a name the tool does not know, at line %d" % (owner, at))
    if value != value.strip():
        raise Refused("%s has a space or an unseen character at the start or end of its value, at line %d" % (owner, at))
    if criterion:
        found.setdefault("criteria", []).append((int(number), value, at))
    elif name in found:
        raise Refused("%s has the line '%s' twice, at line %d" % (owner, name, at))
    else:
        found[name] = value


def number_in(found, name, most):
    """The whole number a person wrote on this line, from 1 to `most`, or None when it is not one."""
    value = found.get(name, "")
    return int(value) if re.match(r"^[1-9][0-9]{0,2}$", value) and int(value) <= most else None


def one_item(key, found):
    """One work item as a person wrote it, held to the shape of an item. Nothing is filled in for them."""
    who = "%s: %s" % (LIST, key)
    for name in ("Title", "Status"):
        if name not in found:
            raise Refused("%s has no '- %s: ' line" % (who, name))
    if not says_something(found["Title"], 120):
        raise Refused("%s has a Title that is not plain words, of at most 120 characters and with at least one word" % who)
    if has_address(found["Title"]):
        raise Refused("%s has a Title that holds a web address" % who)
    if found["Status"] not in STATUSES:
        raise Refused("%s has a Status that is not one of: %s" % (who, ", ".join(STATUSES)))
    criteria = []
    for number, value, at in found.get("criteria", []):
        if number != len(criteria) + 1:
            raise Refused("%s has criterion %d where criterion %d belongs, at line %d" % (who, number, len(criteria) + 1, at))
        words, bar, verdict = value.rpartition(" | ")
        if not bar or verdict not in ("met", "not met"):
            raise Refused("%s has a criterion that does not end in ' | met' or ' | not met', at line %d" % (who, at))
        if not says_something(words):
            raise Refused("%s has a criterion that is not plain words, at line %d" % (who, at))
        criteria.append((number, words, verdict == "met"))
    if not criteria:
        raise Refused("%s has no criterion, so nobody can say whether it is finished" % who)
    # A person gives the rank and the minutes. An item marked done cannot be placed without them.
    for name in ("Stakeholder rank", "Minutes"):
        if found["Status"] == "done" and name not in found:
            raise Refused("%s is marked done and has no '- %s: ' line" % (who, name))
    rank, minutes = number_in(found, "Stakeholder rank", 999), number_in(found, "Minutes", 480)
    if "Stakeholder rank" in found and rank is None:
        raise Refused("%s has a Stakeholder rank that is not a number from 1 to 999" % who)
    if "Minutes" in found and minutes is None:
        raise Refused("%s has Minutes that are not a number from 1 to 480" % who)
    if "Evidence" in found and not EVIDENCE.match(found["Evidence"]):
        raise Refused("%s has an Evidence line that is not a file in the evidence folder, such as "
                      "evidence/wrk-401-demo.md" % who)
    return {"key": key, "title": found["Title"], "status": found["Status"], "criteria": criteria, "rank": rank,
            "minutes": minutes, "evidence": found.get("Evidence", "")}


def read_list(text):
    """What the list says: the team, the sprint, the time box and every work item in order.

    Nothing in the file is read around: a line the tool cannot place refuses the whole file.
    """
    top, items, current, part = {}, [], None, "top"
    for count, line in enumerate(text.split("\n")):
        at = count + 1
        if hidden(line):
            raise Refused("%s holds a comment or a code fence at line %d, and what is in one cannot be told from what "
                          "shows" % (LIST, at))
        if line.startswith("## "):
            if line[3:] != SECTION or part == "items":
                raise Refused("%s has a section that is not '%s', at line %d" % (LIST, SECTION, at))
            part, current = "items", None
        elif count == 0 and line.startswith("# "):
            if not is_plain(line[2:]):
                raise Refused("%s has a title that is not plain words, at line 1" % LIST)
        elif line.startswith("#"):
            if part == "top" and line.startswith("### "):
                raise Refused("%s has no section '%s' before its first item" % (LIST, SECTION))
            if not line.startswith("### ") or not KEY.match(line[4:]):
                raise Refused("%s has a heading that is not a key, such as '### WRK-401', at line %d" % (LIST, at))
            if any(item["key"] == line[4:] for item in items):
                raise Refused("%s has the item %s twice, at line %d" % (LIST, line[4:], at))
            current = {"key": line[4:], "found": {}}
            items.append(current)
        elif current is not None:
            if empty(line):
                continue
            if not line.startswith("- "):
                raise Refused("%s: %s has text that is not one of its lines, at line %d" % (LIST, current["key"], at))
            field(line, "%s: %s" % (LIST, current["key"]), LINES, current["found"], at)
        elif part == "top" and line.startswith("- "):
            field(line, "%s: the top" % LIST, HEAD, top, at)
        elif not empty(line) and not words_only(line):
            # Plain words may stand outside the items. Anything else there would be read around, so it is refused.
            raise Refused("%s has a line %s that is not plain words, at line %d" % (
                LIST, "at its top" if part == "top" else "above its first item", at))
    for wanted in HEAD:
        if wanted not in top:
            raise Refused("%s: the top has no '- %s: ' line" % (LIST, wanted))
    if part != "items":
        raise Refused("%s has no section '%s'" % (LIST, SECTION))
    if not says_something(top["Team"], 60):
        raise Refused("%s: the Team at the top is not plain characters, of at most 60 and with at least one word" % LIST)
    if has_address(top["Team"]):
        raise Refused("%s: the Team at the top holds a web address" % LIST)
    if not re.match(r"^[0-9]{1,4}$", top["Sprint"]):
        raise Refused("%s: the Sprint at the top is not a number of at most 4 digits" % LIST)
    time_box = number_in(top, "Time box", 480)
    if time_box is None:
        raise Refused("%s: the Time box at the top is not a number of minutes from 1 to 480" % LIST)
    items = [one_item(item["key"], item["found"]) for item in items]
    ranked = {}
    for item in items:
        if item["rank"] is not None and item["rank"] in ranked:
            # The order is a person's to give. Two items with one rank would leave it to the tool.
            raise Refused("%s: %s and %s share the Stakeholder rank %d. A person decides which comes first"
                          % (LIST, ranked[item["rank"]], item["key"], item["rank"]))
        ranked[item["rank"]] = item["key"]
    return {"team": top["Team"], "sprint": top["Sprint"], "time_box": time_box, "items": items}


# Part 2. Each item sorted into exactly one of four groups.

def read_evidence(folder, path, key):
    """What is wrong with the evidence file for this item, and what it says can be shown.

    One of the two is empty. A file that falls short is a finding about the item and not a refusal of the run,
    and nothing from such a file is given back except the key of another item it names.
    """
    full = os.path.join(folder, path)
    if not os.path.lexists(full):
        return "Its evidence file %s is not there." % path, ""
    try:
        text = read(full, "evidence")
    except Refused:
        return "Its evidence file %s is not an ordinary text file that can be read." % path, ""
    shape, found = "Its evidence file %s is not in the shape of an evidence file." % path, {}
    for count, line in enumerate(text.split("\n")):
        if hidden(line):
            return shape, ""
        if line.startswith("- "):
            match = re.match(r"^- (Item|Can be shown): (.*)$", line)
            if not match or match.group(1) in found:
                return shape, ""
            found[match.group(1)] = match.group(2)
        elif not empty(line) and not (count == 0 and line.startswith("# ") and is_plain(line[2:])) and not words_only(line):
            return shape, ""
    if not KEY.match(found.get("Item", "")):
        return shape, ""
    if found["Item"] != key:
        return "Its evidence file names %s, not this item." % found["Item"], ""
    if not says_something(found.get("Can be shown", "")):
        return "Its evidence file %s does not say what can be shown." % path, ""
    if has_address(found["Can be shown"]):
        return "Its evidence file %s holds a web address." % path, ""
    return "", found["Can be shown"]


count = minutes_said  # the name used below; read_list has a 'count' of its own


def listed(numbers):
    """Numbers in words: '3', '2 and 3', '1, 2 and 3'."""
    words = [str(number) for number in numbers]
    return words[0] if len(words) == 1 else "%s and %s" % (", ".join(words[:-1]), words[-1])


def sort_items(folder):
    """The list read, and every item in exactly one group: agenda, left_out, gaps or not_finished.

    Criteria 1 to 4. Only an item that is marked done, has every criterion met and has evidence that names it
    can reach the agenda. The agenda follows the rank a person gave, and stops at the first item that does not
    fit the time box: a smaller item further down does not jump ahead.
    """
    got = read_list(read(os.path.join(folder, LIST), "list"))
    if os.path.islink(os.path.join(folder, "evidence")):
        raise Refused("the evidence folder is a link to somewhere else, and it is not followed")
    if os.path.lexists(os.path.join(folder, "evidence")) and not os.path.isdir(os.path.join(folder, "evidence")):
        raise Refused("evidence is there and is not a folder, so nothing can be said about the evidence in it")
    if os.path.isdir(os.path.join(folder, "evidence")) and not os.access(os.path.join(folder, "evidence"), os.X_OK):
        # Its files would all seem to be missing, and that would be a guess and not a finding.
        raise Refused("the evidence folder cannot be opened, so nothing can be said about the evidence in it")
    agenda, left_out, gaps, not_finished, shown = [], [], [], [], []
    for item in got["items"]:
        unmet = [number for number, _, met in item["criteria"] if not met]
        some = "criterion %s is" % unmet[0] if len(unmet) == 1 else "criteria %s are" % listed(unmet or [0])
        if item["status"] != "done":
            why = "In progress." if item["status"] == "in progress" else "Not started."
            if unmet and item["status"] == "in progress":
                why += " %s not met." % (some[0].upper() + some[1:])
            not_finished.append({"item": item, "why": why})
        elif unmet:
            # Partly finished. What the tracker calls done is not finished while a criterion is not met.
            not_finished.append({"item": item, "why": "Marked done, and %s not met." % some})
        elif not item["evidence"]:
            gaps.append({"item": item, "why": "It links no evidence."})
        else:
            fault, can = read_evidence(folder, item["evidence"], item["key"])
            if fault:
                gaps.append({"item": item, "why": fault})
            else:
                shown.append({"item": item, "why": "", "shown": can})
    planned, stopped = 0, ""
    for entry in sorted(shown, key=lambda entry: entry["item"]["rank"]):
        minutes = entry["item"]["minutes"]
        if minutes > got["time_box"]:
            # Finished, with evidence, and it could never fit: the agenda would stop there for every item after it.
            raise Refused("%s: %s needs %s and the time box is %s. Give it fewer minutes, or the review more"
                          % (LIST, entry["item"]["key"], count(minutes), count(got["time_box"])))
        if stopped:
            entry["why"] = "It stands after %s, where the agenda stopped." % stopped
        elif planned + minutes > got["time_box"]:
            left = got["time_box"] - planned
            entry["why"] = "It needs %s and %d %s left." % (count(minutes), left, "was" if left == 1 else "were")
            stopped = entry["item"]["key"]
        else:
            planned += minutes
            agenda.append(entry)
            continue
        left_out.append(entry)
    return {"team": got["team"], "sprint": got["sprint"], "items": len(got["items"]), "time_box": got["time_box"], "planned": planned,
            "unused": got["time_box"] - planned, "agenda": agenda, "left_out": left_out, "gaps": gaps,
            "not_finished": not_finished}


# Part 3. The one file the tool writes.

TITLE = "# Sprint review agenda: "
MARK = "**Written by agenda.py from completed.md. Made-up data. Do not edit: run build again.**"
USAGE = """Use it like this:

    python3 -B agenda.py build --folder FOLDER
    python3 -B agenda.py check --folder FOLDER

build reads completed.md and the evidence folder in FOLDER and writes agenda.md there.
check only reads, and says whether agenda.md is what the list and the evidence give.
Exit code 0: done, or no problem found. 2: the check found problems. 1: REFUSED."""


def quoted(words):
    """A person's words, marked as theirs. A person cannot write a double quote, so nothing inside can end it."""
    return '"%s"' % words


def named(entry):
    return "%s %s" % (entry["item"]["key"], quoted(entry["item"]["title"]))


def render(got):
    """The agenda as text. The same list and evidence always give the same text."""
    on = got["agenda"]
    if on:
        # Criterion 7. One line that says what the review covers.
        summary = "%d finished outcome%s to demonstrate in %d of %s: %s." % (
            len(on), "" if len(on) == 1 else "s", got["planned"], count(got["time_box"]),
            "; ".join(quoted(entry["item"]["title"]) for entry in on))
    else:
        # No item is longer than the time box, so an empty agenda means that nothing finished has evidence.
        summary = "no finished outcome with evidence to demonstrate."
    lines = ["%s%s, sprint %s" % (TITLE, quoted(got["team"]), got["sprint"]), "", MARK, "", "Summary: " + summary, "",
             "- Time box: %s" % count(got["time_box"]),
             "- Planned: %s" % count(got["planned"]),
             "- Unused: %s" % count(got["unused"]),
             # Criteria 5 and 6. The time box and the rule of order are said, not left to be worked out.
             "- Order: by the stakeholder rank a person gave each item, lowest first",
             "- When time runs out: the agenda stops at the first item that does not fit",
             "", "## Agenda", ""]
    for place, entry in enumerate(on, 1):
        item = entry["item"]
        lines += ["%d. %s. %s. Rank %d." % (place, named(entry), count(item["minutes"]), item["rank"]),
                  "   Evidence: [%s](%s)" % (item["evidence"], item["evidence"]),
                  "   Can be shown: %s" % quoted(entry["shown"])]
    lines += [] if on else ["None."]
    lines += ["", "## Left out for time", "", "Finished, with evidence. Nothing is wrong with these.", ""]
    lines += ["- %s. Rank %d, %s. %s" % (named(entry), entry["item"]["rank"], count(entry["item"]["minutes"]), entry["why"])
              for entry in got["left_out"]] or ["None."]
    # Criterion 3. Done with no evidence is a finding with a section of its own.
    lines += ["", "## Done, with no evidence to show", "",
              "Finished by the list, and nobody can show it yet. Each is a gap to fix, not a failure to hide.", ""]
    lines += ["- %s. %s" % (named(entry), entry["why"]) for entry in got["gaps"]] or ["None."]
    lines += ["", "## Not finished, so not on the agenda", ""]
    lines += ["- %s. %s" % (named(entry), entry["why"]) for entry in got["not_finished"]] or ["None."]
    return "\n".join(lines) + "\n"


def on_disk(folder):
    """The text of an agenda the tool wrote earlier, or None when there is none. Anything else there is refused."""
    path = os.path.join(folder, AGENDA)
    if not os.path.lexists(path):
        return None
    if os.path.islink(path) or not os.path.isfile(path):
        raise Refused("%s is not an ordinary file, and it is not written over" % AGENDA)
    text = read(path, "written", WRITTEN_MAX)
    top = text.split("\n")[:3]
    # The tool's own file starts with its title, an empty line and the mark. Someone who copies those three
    # lines above their own notes would still lose the notes: the tool cannot tell that file from its own.
    if len(top) != 3 or not top[0].startswith(TITLE) or top[1] != "" or top[2] != MARK:
        raise Refused("%s exists and was not written by this tool, and it is not written over" % AGENDA)
    return text


def write(folder, text):
    """Put the agenda in place whole, or leave the folder as it was.

    It is first written beside its target, under a name the tool refuses to share with anyone, and then moved
    into place in one step. A file the tool did not make is never removed.
    """
    beside, made = os.path.join(folder, "." + AGENDA + ".part"), False
    try:
        with open(beside, "x", encoding="utf-8", newline="\n") as handle:
            made = True
            handle.write(text)
        os.replace(beside, os.path.join(folder, AGENDA))
    except OSError:
        raise Refused("%s could not be written, and nothing was changed" % AGENDA)
    finally:
        try:
            if made and os.path.lexists(beside):
                os.remove(beside)
        except OSError:
            pass


def build(folder):
    got = sort_items(folder)
    text = render(got)
    # Everything is looked at before anything is written, so a refusal leaves the folder as it was.
    old = on_disk(folder)
    if len(text.encode("utf-8")) > WRITTEN_MAX:
        raise Refused("%s would be larger than %d bytes, which the tool could not read back" % (AGENDA, WRITTEN_MAX))
    if os.path.lexists(os.path.join(folder, "." + AGENDA + ".part")):
        raise Refused(".%s.part is in the way. The tool did not make it and leaves it alone. Move it away" % AGENDA)
    if old != text:
        write(folder, text)
    # The file is written before anything is said, so a run that is refused says only that.
    print("Read %d work item%s of %s, sprint %s." % (got["items"], "" if got["items"] == 1 else "s", quoted(got["team"]),
                                                    got["sprint"]))
    print("On the agenda: %d, in %d of %s. Left out for time: %d. Done with no evidence to show: %d. Not finished: %d."
          % (len(got["agenda"]), got["planned"], count(got["time_box"]), len(got["left_out"]), len(got["gaps"]),
             len(got["not_finished"])))
    print("%s: %s" % (AGENDA, "unchanged" if old == text else "written for the first time" if old is None else "changed"))
    print("%s: sha256 %s" % (AGENDA, hashlib.sha256(text.encode("utf-8")).hexdigest()))
    return 0


# Part 4. The check: the agenda file read as it stands, item by item. It writes nothing.

ITEM_LINE = re.compile(r'^[1-9][0-9]*\. ([A-Z]{2,6}-[0-9]{1,6}) "[^"]*"\. ([1-9][0-9]{0,2}) minutes?\. Rank ([1-9][0-9]{0,2})\.$')
# The numbers are at most three digits, as in the list. A longer one is a line the check cannot read.
LINK_LINE = re.compile(r"^   Evidence: \[([^\]]*)\]\(([^)]*)\)$")
SHOWN_LINE = re.compile(r'^   Can be shown: "[^"]*"$')


def read_agenda(text):
    """The items in the Agenda section of the file, as they stand there, and the lines there that cannot be read.

    This does not go through the code that wrote the file. An item added, moved or changed by hand is read as
    it is, so that it can be held against the list and the evidence.
    """
    entries, unread, inside = [], [], False
    for count, line in enumerate(text.split("\n")):
        if line.startswith("## "):
            inside = line == "## Agenda"
        elif inside and line not in ("", "None."):
            item, link = ITEM_LINE.match(line), LINK_LINE.match(line)
            if item:
                entries.append({"key": item.group(1), "minutes": int(item.group(2)), "rank": int(item.group(3)), "links": []})
            elif link and entries:
                entries[-1]["links"].append((link.group(1), link.group(2)))
            elif not (SHOWN_LINE.match(line) and entries):
                unread.append(count + 1)
    return entries, unread


def names_it(folder, path, key):
    """'' when the evidence file is there, names this item and says what can be shown, or what is wrong.

    The first two are a reading of its own, kept simple. The third is the build's own rule, asked of the file as it is now.
    """
    full = os.path.join(folder, path)
    if os.path.islink(full) or not os.path.isfile(full):
        return "that is not there"
    try:
        lines = read(full, "evidence").split("\n")
    except Refused:
        return "that cannot be read"
    if "- Item: %s" % key not in lines:
        return "that does not name it"
    # There and naming it. Now the rest of the rule the build holds evidence to.
    fault = read_evidence(folder, path, key)[0]
    if not fault:
        return ""
    for words in ("does not say what can be shown", "is not in the shape of an evidence file", "holds a web address"):
        if fault.endswith(words + "."):
            return "that " + words
    return "that the build does not take as evidence"


def check(folder):
    """Hold agenda.md against the list and the evidence. Reads only.

    Criteria 1, 2 and 4 are looked at in the file itself, for each item on it. Only then is the whole file
    compared with what the tool would write, which finds every other change made by hand.
    """
    got = sort_items(folder)
    by_key = dict((item["key"], item) for item in read_list(read(os.path.join(folder, LIST), "list"))["items"])
    path = os.path.join(folder, AGENDA)
    if not os.path.lexists(path):
        print("PROBLEM: there is no %s. Run build" % AGENDA)
        return 2
    if os.path.islink(path) or not os.path.isfile(path):
        print("PROBLEM: %s is not an ordinary file" % AGENDA)
        return 2
    found = read(path, "written", WRITTEN_MAX)
    entries, unread = read_agenda(found)
    said, problems, seen = [], [], []
    for entry in entries:
        key, wrong = entry["key"], []
        if key in seen:
            wrong.append("%s is on the agenda twice" % key)
        elif key not in by_key:
            wrong.append("%s is on the agenda and is not in %s" % (key, LIST))
        else:
            item = by_key[key]
            unmet = [number for number, _, met in item["criteria"] if not met]
            # Criteria 1 and 4. Finished means marked done with every criterion met.
            if item["status"] != "done":
                wrong.append("%s is on the agenda and is not finished: its status is %s" % (key, item["status"]))
            elif unmet:
                wrong.append("%s is on the agenda and is not finished: marked done, and %s not met" % (
                    key, "criterion %s is" % unmet[0] if len(unmet) == 1 else "criteria %s are" % listed(unmet)))
            # Criterion 2. The link on the agenda leads to a file that is there and names this item.
            links = entry["links"]
            if not links:
                wrong.append("%s is on the agenda with no evidence link" % key)
            elif len(links) != 1 or links[0][0] != links[0][1] or not EVIDENCE.match(links[0][0]):
                wrong.append("%s has an evidence link that is not one file in the evidence folder, shown and linked alike" % key)
            else:
                fault = names_it(folder, links[0][0], key)
                if fault:
                    wrong.append("%s links evidence %s %s" % (key, links[0][0], fault))
            for what, here, there in (("rank", "rank %d" % entry["rank"], "rank %s" % item["rank"]),
                                      ("minutes", count(entry["minutes"]), count(item["minutes"] or 0))):
                if here != there and item["status"] == "done":
                    wrong.append("%s has %s on the agenda and %s in %s" % (key, here, there, LIST))
            if not wrong:
                said.append("%s: finished (done, %d of %d criteria met). Evidence %s is there and names it."
                            % (key, len(item["criteria"]), len(item["criteria"]), links[0][0]))
        seen.append(key)
        said += ["PROBLEM: %s" % problem for problem in wrong]
        problems += wrong
    for line in said:
        print(line)
    more = ["the Agenda section has a line the check cannot read, at line %d" % at for at in unread]
    lines = found.split("\n")
    if len(lines) < 6 or not lines[4].startswith("Summary: ") or lines[3] != "" or lines[5] != "":
        more.append("%s does not open with a one-line summary" % AGENDA)  # criterion 7
    planned = sum(entry["minutes"] for entry in entries)
    if planned > got["time_box"]:
        more.append("the agenda plans %s and the time box is %s" % (count(planned), count(got["time_box"])))  # criterion 5
    known = [by_key[key] for key in seen if key in by_key and by_key[key]["rank"] is not None]
    for before, after in zip(known, known[1:]):
        if after["rank"] < before["rank"]:
            more.append("the agenda is not in the order of the stakeholder rank a person gave: %s (rank %d) stands after "
                        "%s (rank %d)" % (after["key"], after["rank"], before["key"], before["rank"]))  # criterion 6
            break
    showable = sorted((entry["item"] for entry in got["agenda"] + got["left_out"]), key=lambda item: item["rank"])
    for place, item in enumerate(showable):
        skipped = [other for other in showable[:place] if other["key"] not in seen]
        if item["key"] in seen and skipped:
            more.append("%s (rank %d) is on the agenda, and %s (rank %d) is finished with evidence and is not. The agenda "
                        "stops at the first item that does not fit" % (item["key"], item["rank"], skipped[0]["key"],
                                                                      skipped[0]["rank"]))
            break
    unfinished = [key for key, item in by_key.items() if item["status"] != "done" or not all(met for _, _, met in item["criteria"])]
    text = render(got)
    # Criterion 4 again, outside the Agenda section: an unfinished item named on a line the tool does not write.
    own = set(text.split("\n"))
    # The key in capitals or small letters, also after a hyphen. Not a longer key that only holds this one.
    spelled = [(key, re.compile("(?i)(?<![A-Za-z0-9])%s(?![0-9])" % re.escape(key))) for key in unfinished if key not in seen]
    for at, line in enumerate(lines):
        if line not in own:
            for key, pattern in spelled:
                if pattern.search(line):
                    more.append("line %d names %s, which is not finished, and is not a line the tool writes" % (at + 1, key))
    if found == text and not any(key in seen for key in unfinished):
        # Criterion 4, said in so many words, and only of a file that is as the tool writes it.
        print("No unfinished item is on the agenda: %s %s not on it." % (listed(unfinished), "is" if len(unfinished) == 1 else "are")
              if unfinished else "No unfinished item is on the agenda: the list has none.")
    if found != text:
        mine, theirs = text.split("\n"), lines
        at = next((i for i, pair in enumerate(zip(mine, theirs)) if pair[0] != pair[1]), min(len(mine), len(theirs)))
        more.append("%s is not what %s and the evidence give. First difference at line %d. Run build, or undo the change "
                    "made by hand" % (AGENDA, LIST, at + 1))
    for problem in more:
        print("PROBLEM: %s" % problem)
    if problems or more:
        return 2
    each = ", each finished and each with evidence that is there" if entries else ""
    print("No problem found: %d agenda item%s%s, in %d of %s, and %s is what the list and the evidence give."
          % (len(entries), "" if len(entries) == 1 else "s", each, planned, count(got["time_box"]), AGENDA))
    return 0


def main(argv):
    if argv in (["--help"], ["-h"]):
        print(USAGE)
        return 0
    if len(argv) != 3 or argv[0] not in ("build", "check") or argv[1] != "--folder" or not argv[2].strip():
        print("REFUSED: wrong use.\n\n" + USAGE)
        return 1
    try:
        folder = os.path.abspath(argv[2])  # so that 'link/.' is seen as the link it is
        if os.path.islink(folder) or not os.path.isdir(folder):
            raise Refused("the folder is a link or is not a folder")
        return build(folder) if argv[0] == "build" else check(folder)
    except Refused as refusal:
        print("REFUSED: %s" % plain(refusal))
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
