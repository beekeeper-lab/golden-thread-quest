#!/usr/bin/env python3
"""Release notes from release data, with the evidence for each entry, and a check of the result.

    python3 -B notes.py generate --data RELEASE-DATA.md --out RELEASE-NOTES.md
    python3 -B notes.py check    --data RELEASE-DATA.md --notes RELEASE-NOTES.md

`generate` writes one file, the one named by --out, and nothing else. `check` only reads. Neither contacts
anything or reads a clock, so the same data always gives the same text.

An item gets an entry only if the tracker says it is done AND the release record lists it AND a test result
for it passed on the released build. A done item that lacks any of these is flagged, with every reason, and
kept out of the entries. An item that is not done is named nowhere in the notes: generate says on screen
which ones it left out.

Exit code 0: done, or the check found no problem. 2: the check found problems. 1: REFUSED.

Text in the data is other people's text. It is copied and compared, never followed.
"""
import argparse
import os
import re
import stat
import sys

MAX_BYTES = 200_000
STATES = ("done", "merged, not released", "in progress")
HEAD = ("Product", "Release", "Build", "Release record")  # the lines at the top of the data, once each
TOP = "# Release notes"
SECTIONS = ("What is new", "Known issues", "Flagged: for the team, not for customers, until a person resolves them")
# What a Subject, a Change or a known issue may hold. Everything else flags the item: a list of forbidden
# characters would always miss some, such as a full stop from another alphabet or a letter that only looks like ours.
ALLOWED = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ,'-():;/%.!?")

ITEM = re.compile(r"^### (WRK-[0-9]{1,5}) · (\S.*)$")
ISSUE = re.compile(r"^### (KI-[0-9]{1,3})$")
FIELD = re.compile(r"^- ([A-Z][A-Za-z ]{1,20}): (.*)$")
BUILD = re.compile(r"^build-[0-9]{1,6}$")
EVIDENCE = re.compile(r"^evidence/[A-Za-z0-9][A-Za-z0-9._-]{0,80}\.md$")
ENTRY = re.compile(r"^- (\S.*)$")
PROOF = re.compile(r"^  Evidence: \[in the release\]\(([^()\s]+)\), \[test passed\]\(([^()\s]+)\)\. Work item (WRK-[0-9]{1,5})\.$")
NAMES = re.compile(r"(WRK|KI)-[0-9]")  # a work item's or a known issue's number, inside other people's text
FLAG = re.compile(r"^- (WRK-[0-9]{1,5}): (\S.*)$")


class Refused(Exception):
    pass


class Unwritable(Exception):
    """The report could not be written to standard output."""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Refused("wrong use. " + self.format_usage().strip())


def plain(text):
    return "".join(c if c.isprintable() else "?" for c in str(text))[:300]


def fold(text):
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", text.lower()).split())


def read(path, what):
    name = os.path.basename(path) or "the file"
    try:
        info = os.lstat(path)
    except OSError:
        raise Refused("there is no %s file %s" % (what, plain(name)))
    if not stat.S_ISREG(info.st_mode):
        raise Refused("the %s file %s is not an ordinary file" % (what, plain(name)))
    if info.st_size > MAX_BYTES:
        raise Refused("the %s file is larger than %d bytes" % (what, MAX_BYTES))
    try:
        with open(path, "rb") as handle:
            data = handle.read(MAX_BYTES + 1)
    except OSError:
        raise Refused("the %s file %s could not be read" % (what, plain(name)))
    if len(data) > MAX_BYTES:
        raise Refused("the %s file is larger than %d bytes" % (what, MAX_BYTES))
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise Refused("the %s file is not UTF-8 text" % what)
    if "\r" in text or "\x00" in text:
        raise Refused("the %s file holds a Windows line ending or a zero byte" % what)
    return text


def fields_of(lines, what):
    """The '- Name: value' lines, as a dict. A name twice, or a line of another shape, is refused."""
    found = {}
    for line in lines:
        if not line.strip():
            continue
        match = FIELD.match(line)
        if not match:
            raise Refused("%s has a line that does not read '- Name: value'" % what)
        if match.group(1) in found:
            raise Refused("%s has the line '%s' twice" % (what, match.group(1)))
        found[match.group(1)] = match.group(2).strip()
    return found


def read_data(text):
    """Give the release, the build, the release record's path, the items in order and the known issues."""
    head, items, issues = {}, [], []
    part, current = "head", None
    for line in text.split("\n"):
        if hidden(line):
            raise Refused("the data holds a comment or a code fence, and what is in one cannot be told from what shows")
        if line.startswith("## "):
            part, current = {"## Work items": "items", "## Known issues": "issues"}.get(line, "other"), None
            if part == "other":
                raise Refused("the data has a section that is neither 'Work items' nor 'Known issues': %s" % line[3:])
        elif line.startswith("### "):
            if part == "items" and ITEM.match(line):
                current = {"id": ITEM.match(line).group(1), "title": ITEM.match(line).group(2).strip(), "lines": []}
                items.append(current)
            elif part == "issues" and ISSUE.match(line):
                current = {"id": ISSUE.match(line).group(1), "lines": []}
                issues.append(current)
            else:
                raise Refused("the data has a heading that cannot be read: %s" % line)
        elif current is not None:
            if line.strip() and not line.startswith("- "):
                raise Refused("%s has text that is not one of its lines" % current["id"])
            current["lines"].append(line)
        elif part == "head" and line.startswith("- "):
            for name, value in fields_of([line], "the top of the data").items():
                if name not in HEAD:
                    raise Refused("the top of the data has a line the tool does not know: %s" % name)
                if name in head:
                    raise Refused("the top of the data has the line '%s' twice" % name)
                head[name] = value
        elif part != "head" and line.startswith(("-", "#")):
            # Plain words may introduce a section. A list line or a heading there belongs to nothing.
            raise Refused("the data has a line that belongs to no work item or known issue: %s" % line)
    for name in HEAD:
        if not head.get(name):
            raise Refused("the top of the data has no '- %s: ' line" % name)
    product = head["Product"]
    if len(product) > 60 or stranger(product) or re.search(r"[.!?]", product) or NAMES.search(product):
        raise Refused("the Product at the top of the data is not a plain name of at most 60 characters")
    if not BUILD.match(head["Build"]):
        raise Refused("the Build at the top of the data does not read like build-412")
    if not re.match(r"^[0-9]{4}\.[0-9]{1,2}$", head["Release"]):
        raise Refused("the Release at the top of the data does not read like 2026.12")
    if not EVIDENCE.match(head["Release record"]):
        raise Refused("the release record must be a file in the evidence folder, named like evidence/release-record.md")
    for kind, group in (("work item", items), ("known issue", issues)):
        ids = [one["id"] for one in group]
        for one in ids:
            if ids.count(one) > 1:
                raise Refused("the data has the %s %s twice" % (kind, one))
    if not items:
        raise Refused("the data has no work item, written as '### WRK-310 · title' under '## Work items'")
    for item in items:
        item["fields"] = fields_of(item.pop("lines"), item["id"])
        for name in item["fields"]:
            if name not in ("State", "Subject", "Change", "Test result"):
                raise Refused("%s has a line the tool does not know: %s" % (item["id"], name))
        if item["fields"].get("State") not in STATES:
            raise Refused("%s has no State that is one of: %s" % (item["id"], "; ".join(STATES)))
    for issue in issues:
        issue["fields"] = fields_of(issue.pop("lines"), issue["id"])
        for name in issue["fields"]:
            if name not in ("Issue", "Relates to"):
                raise Refused("%s has a line the tool does not know: %s" % (issue["id"], name))
        text_of = issue["fields"].get("Issue", "")
        if not one_sentence(text_of) or stranger(text_of):
            raise Refused("%s has no Issue line that is one plain sentence" % issue["id"])
        if NAMES.search(text_of):
            raise Refused("%s names a work item or a known issue, and the notes name those only in lines of their own"
                          % issue["id"])
    return head, items, issues


def stranger(text):
    """The first character the notes do not take, written so that it can be seen, or '' when there is none."""
    for char in text:
        if char not in ALLOWED:
            return char if 32 < ord(char) < 127 else "U+%04X" % ord(char)
    return ""


def is_title(text, title):
    """True when the sentence is the title, or one holds the other whole and the shorter is three words or more."""
    one, two = fold(text).split(), fold(title).split()
    if not one or not two:
        return False  # nothing to compare: a title in another script cannot be held against the sentence
    if one == two:
        return True
    short, long = sorted((one, two), key=len)
    return len(short) >= 3 and any(long[i:i + len(short)] == short for i in range(len(long) - len(short) + 1))


def one_sentence(text):
    """True when the text ends with its only full stop and holds no other sentence mark."""
    return bool(text) and text.endswith(".") and not re.search(r"[.!?]", text[:-1]) and text == text.strip()


def hidden(line):
    """True for a line that opens or closes a comment or a code fence: what is in one cannot be told from what shows."""
    return "<!--" in line or "-->" in line or line.lstrip().startswith(("```", "~~~"))


RECORD_ITEMS = "Items in this build"


def read_record(folder, head, items):
    """The items the release record lists. A record that holds anything else is refused, never read around."""
    if os.path.islink(os.path.join(folder, "evidence")):
        raise Refused("the evidence folder is a link to somewhere else, and it is not followed")
    text = read(os.path.join(folder, head["Release record"]), "release record")
    top, listed, inside = {}, [], False
    for line in text.split("\n"):
        if hidden(line):
            raise Refused("the release record holds a comment or a code fence, and what is in one cannot be told "
                          "from what shows")
        if line.startswith("## "):
            if line[3:] != RECORD_ITEMS or inside:
                raise Refused("the release record has a section the tool does not know: %s" % line[3:])
            inside = True
        elif inside:
            if not line.strip():
                continue
            match = re.match(r"^- (WRK-[0-9]{1,5})$", line)
            if not match:
                raise Refused("the release record has a line that is not an item: %s" % line)
            if match.group(1) in listed:
                raise Refused("the release record lists %s twice" % match.group(1))
            listed.append(match.group(1))
        elif line.startswith("- "):
            name = fields_of([line], "the top of the release record")
            for key in name:
                if key not in ("Release", "Build") or key in top:
                    raise Refused("the top of the release record has a line the tool does not know, or has one twice: %s" % key)
            top.update(name)
        elif line.startswith("#") and not re.match(r"^# \S", line):
            raise Refused("the release record has a heading that cannot be read: %s" % line)
    if not inside:
        raise Refused("the release record has no section '%s'" % RECORD_ITEMS)
    if top.get("Build") != head["Build"] or top.get("Release") != head["Release"]:
        raise Refused("the release record is not for release %s, %s" % (head["Release"], head["Build"]))
    # The record and the data must agree. Where they do not, one of the two files is wrong, and a person finds out which.
    states = {item["id"]: item["fields"]["State"] for item in items}
    for one in sorted(listed):
        if one not in states:
            raise Refused("the release record lists %s, which is not a work item of the data" % one)
        if states[one] != "done":
            raise Refused("the release record lists %s, and the data says it is %s" % (one, states[one]))
    return set(listed)


def read_result(text):
    """The item, build and result a test result states, or what is wrong with the file. Nothing in it is read around."""
    found = {}
    if any(hidden(line) for line in text.split("\n")):  # looked for first: one anywhere puts the whole file in doubt
        return None, "holds a comment or a code fence"
    for number, line in enumerate(text.split("\n")):
        if not line.strip() or (number == 0 and re.match(r"^# \S", line)):
            continue
        match = FIELD.match(line)
        if match and match.group(1) not in ("Item", "Build", "Result"):
            return None, "has a line the tool does not know: %s" % plain(match.group(1))
        if match and match.group(1) in found:
            return None, "has the line '%s' twice" % match.group(1)
        if match:
            found[match.group(1)] = match.group(2).strip()
        elif line.startswith(("-", "#")) or ":" in line or line != line.strip() or stranger(line):
            return None, "has a line the tool cannot read: line %d" % (number + 1)  # never quoted: it would go into the notes
    return found, None


def reasons(item, folder, head, released):
    """Why a done item cannot have an entry. An empty list means it can. Every reason is given, in a fixed order."""
    why = []
    fields = item["fields"]
    subject, change = fields.get("Subject", ""), fields.get("Change", "")
    if not subject or not change:
        why.append("no Subject and Change to make a sentence from")
    else:
        if stranger(subject + change):
            why.append("its Subject or Change holds a character the notes do not take: %s" % stranger(subject + change))
        if NAMES.search(subject + " " + change):
            why.append("its Subject or Change names a work item or a known issue")
        if not one_sentence(sentence(item)):
            why.append("its Subject and Change do not make one sentence")
        if is_title(sentence(item), item["title"]):
            why.append("its sentence is the work item's title")
    if item["id"] not in released:
        why.append("not in the release record")
    path = fields.get("Test result", "")
    if not path:
        why.append("no test result")
    elif not EVIDENCE.match(path):
        why.append("the test result it names is not a file in the evidence folder")
    else:
        try:
            text = read(os.path.join(folder, path), "test result")
        except Refused:
            text = None
            why.append("the test result file it names does not exist or cannot be read")
        result, fault = read_result(text) if text is not None else (None, None)
        if fault:
            why.append("its test result " + fault)
        elif result is not None:
            if result.get("Item") != item["id"]:
                why.append("its test result is for another item")
            if result.get("Build") != head["Build"]:
                other = result.get("Build", "")
                why.append("its test ran on %s, not %s" % (other if BUILD.match(other) else "no build it names", head["Build"]))
            if result.get("Result") != "passed":
                why.append("its test did not pass")
    return why


def sentence(item):
    subject = item["fields"]["Subject"]
    if subject.split(" ")[0].islower():  # 'you' becomes 'You'; 'iPhone users' has capitals of its own and is left alone
        subject = subject[0].upper() + subject[1:]
    return "%s %s." % (subject, item["fields"]["Change"])


def build(data_path):
    """The text of the notes, from the data and its evidence folder."""
    folder = os.path.dirname(os.path.abspath(data_path))
    head, items, issues = read_data(read(data_path, "data"))
    released = read_record(folder, head, items)
    entries, flagged, left = [], [], []
    for item in items:
        if item["fields"]["State"] != "done":
            left.append("%s (%s)" % (item["id"], item["fields"]["State"]))
            continue
        why = reasons(item, folder, head, released)
        if why:
            flagged.append("- %s: %s" % (item["id"], "; ".join(why)))
        else:
            entries.append("- %s\n  Evidence: [in the release](%s), [test passed](%s). Work item %s."
                           % (sentence(item), head["Release record"], item["fields"]["Test result"], item["id"]))
    out = ["%s: %s, release %s" % (TOP, head["Product"], head["Release"]), "",
           "Made up. Generated by notes.py from the release data for %s. Do not edit this file by hand:" % head["Build"],
           "change the data and generate again.", "",
           "Entries: %d. Known issues: %d. Flagged: %d." % (len(entries), len(issues), len(flagged)), ""]
    # An item that is not done is named nowhere in the notes. Merged is not shipped.
    for title, body in zip(SECTIONS, (entries, ["- %s (%s)" % (i["fields"]["Issue"], i["id"]) for i in issues], flagged)):
        out += ["## " + title, ""] + (body or ["None."]) + [""]
    return "\n".join(out), head, items, issues


def generate(args):
    text, head, items, issues = build(args.data)
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise Refused("the notes would be larger than %d bytes, which the tool itself could not read back" % MAX_BYTES)
    out = os.path.abspath(args.out)
    if os.path.dirname(out) != os.path.dirname(os.path.abspath(args.data)):
        raise Refused("the notes are written beside the data, so that their evidence links hold; --out names another folder")
    if os.path.lexists(out):
        if os.path.islink(out) or not os.path.isfile(out):
            raise Refused("--out names something that is not an ordinary file")
        if os.path.samefile(out, args.data):
            raise Refused("--out names the data file itself, and it is not written over")
        if read(out, "notes").split("\n")[0] != text.split("\n")[0]:
            # Only notes that begin with this release's own first line are replaced.
            raise Refused("--out names a file that is not release notes for this release, and it is not written over")
    try:
        with open(out, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
    except OSError:
        raise Refused("the notes could not be written")
    left = ["%s (%s)" % (item["id"], item["fields"]["State"]) for item in items if item["fields"]["State"] != "done"]
    say("Wrote %s: %s\nLeft out of the notes, because not done: %s." % (
        plain(os.path.basename(out)), text.split("\n")[5], "; ".join(left) if left else "none"))
    return 0


def split_notes(text):
    """The lines under each '## ' heading of the notes."""
    parts, current = {}, None
    for line in text.split("\n"):
        if line.startswith("## "):
            current = line[3:]
            if current in parts:
                raise Refused("the notes have the section '%s' twice" % plain(current))
            parts[current] = []
        elif current is not None and line.strip() and line != "None.":
            parts[current].append(line)
    return parts


def check(args):
    """Read the notes line by line and hold them to the data.

    Shared with the generator, so a fault there is a fault here too: the reading of the data,
    of the release record and of the test results; reasons(), which decides whether an item
    has both proofs; and build(), which makes the notes again to compare.
    """
    folder = os.path.dirname(os.path.abspath(args.notes))
    if folder != os.path.dirname(os.path.abspath(args.data)):
        raise Refused("the notes and the data must be in one folder, so that the evidence links can be followed")
    notes = read(args.notes, "notes")
    head, items, issues = read_data(read(args.data, "data"))
    by_id = {item["id"]: item for item in items}
    released = read_record(folder, head, items)
    parts = split_notes(notes)
    problems = []
    for name in SECTIONS:
        if name not in parts:
            problems.append("the notes have no section '%s'" % name)
    for name in parts:
        if name not in SECTIONS:
            problems.append("the notes have a section the check does not know: %s" % name)
    new = parts.get(SECTIONS[0], [])
    entered, links = [], 0
    pairs, at = [], 0
    while at < len(new):  # one line at a time, so that a damaged entry does not throw the ones after it out of step
        first, second = new[at], new[at + 1] if at + 1 < len(new) else ""
        if PROOF.match(first):
            problems.append("an Evidence line has no entry before it: %s" % first.strip())
        elif not ENTRY.match(first):
            problems.append("a line under '%s' is neither an entry nor its Evidence line: %s" % (SECTIONS[0], first))
        elif not PROOF.match(second):
            problems.append("an entry has no Evidence line after it: %s" % first)
        else:
            pairs.append((first, second))
            at += 1
        at += 1
    for first, second in pairs:
        proof = PROOF.match(second)
        if not ENTRY.match(first) or not proof:
            problems.append("an entry is not a sentence followed by its Evidence line: %s" % first)
            continue
        text, item_id = ENTRY.match(first).group(1), proof.group(3)
        entered.append(item_id)
        item = by_id.get(item_id)
        if item is None:
            problems.append("%s has an entry and is not a work item of the data" % item_id)
            continue
        if item["fields"]["State"] != "done":
            problems.append("%s has an entry and its state is '%s', not done" % (item_id, item["fields"]["State"]))
        if not one_sentence(text):
            problems.append("the entry of %s is not one sentence" % item_id)
        if is_title(text, item["title"]):
            problems.append("the entry of %s is the work item's title" % item_id)
        if stranger(text):
            problems.append("the entry of %s holds a character the notes do not take: %s" % (item_id, stranger(text)))
        found = 0
        for path in proof.group(1), proof.group(2):
            target = os.path.join(folder, path)
            if not EVIDENCE.match(path) or os.path.islink(target) or not os.path.isfile(target):
                problems.append("the entry of %s links evidence that is not a file in the evidence folder: %s" % (item_id, path))
            else:
                found += 1
        links += found
        if found == 2 and item["fields"]["State"] == "done":
            # The files exist. Now open them: an entry needs both proofs, as the generator holds it to.
            if (proof.group(1), proof.group(2)) != (head["Release record"], item["fields"].get("Test result")):
                problems.append("the entry of %s links evidence other than the files the data names for it" % item_id)
            for why in reasons(item, folder, head, released):
                problems.append("the entry of %s lacks a proof and belongs on the flagged list: %s" % (item_id, why))
    flagged = []
    for line in parts.get(SECTIONS[2], []):
        if not FLAG.match(line):
            problems.append("a line of the flagged list cannot be read: %s" % line)
        else:
            flagged.append(FLAG.match(line).group(1))
    for item_id in sorted(set(entered) | set(flagged)):
        if (entered + flagged).count(item_id) > 1:
            problems.append("%s is in the notes more than once: an item is an entry or is flagged" % item_id)
    absent = 0
    for item in items:
        done = item["fields"]["State"] == "done"
        if done and item["id"] not in entered + flagged:
            problems.append("%s is done and is neither an entry nor flagged" % item["id"])
        if not done and item["id"] in flagged:
            problems.append("%s is flagged and its state is '%s': an item that is not done is not named in the notes"
                            % (item["id"], item["fields"]["State"]))
        elif not done and item["id"] not in entered and re.search(r"(?<![A-Za-z0-9-])%s(?![0-9])" % item["id"], notes):
            problems.append("%s is not done and is named in the notes" % item["id"])
        elif not done and item["id"] not in entered:
            absent += 1
    for item_id in flagged:
        if item_id not in by_id:
            problems.append("%s is listed and is not a work item of the data" % item_id)
    shown = parts.get(SECTIONS[1], [])
    spare, matched = list(shown), 0
    for issue in issues:
        line = "- %s (%s)" % (issue["fields"]["Issue"], issue["id"])
        if line in spare:
            spare.remove(line)
            matched += 1
        else:
            problems.append("the known issue %s is not in the notes, in the data's words" % issue["id"])
    for line in spare:  # a line that matches no issue of the data, or one given a second time
        problems.append("a line under 'Known issues' is not a known issue of the data: %s" % line)
    once, twice = build(args.data)[0], build(args.data)[0]
    if once != twice:
        problems.append("generating the notes twice gave two different texts")
    if once != notes:
        problems.append("the notes are not the text the data gives: they were edited by hand, or the data or its "
                        "evidence has changed since they were generated")
    out = ["Check of %s against %s" % (plain(os.path.basename(args.notes)), plain(os.path.basename(args.data))), "",
           "Work items in the data: %d. Done: %d. Not done: %d." % (
               len(items), sum(1 for i in items if i["fields"]["State"] == "done"),
               sum(1 for i in items if i["fields"]["State"] != "done")),
           "Entries in the notes: %d. Evidence links followed to a file: %d." % (len(entered), links),
           "Flagged, apart from the entries: %d. Known issues: %d of %d." % (len(flagged), matched, len(issues)),
           "Not done, and named nowhere in the notes: %d of %d." % (
               absent, sum(1 for i in items if i["fields"]["State"] != "done")),
           "Generated twice from the same data: %s." % ("the same text" if once == twice else "NOT the same text"), ""]
    out += ["PROBLEM: " + plain(text) for text in problems]
    out += ([""] if problems else []) + [
        "What this check cannot tell:",
        "  - whether a sentence is true of the change, or clear to a customer;",
        "  - whether an evidence file tells the truth: it reads the build and the result the file states;",
        "  - whether the release record lists what customers really received;",
        "  - whether the tracker's 'done' was right;",
        "  - whether a known issue is missing from the data.",
        "Those are for a person.", "",
        "CHECK PASSED. 0 problems." if not problems else
        "CHECK FAILED. %d problem%s." % (len(problems), "" if len(problems) == 1 else "s")]
    say("\n".join(out))
    return 2 if problems else 0


def say(text):
    if sys.stdout is None:
        raise Unwritable
    try:
        sys.stdout.write(text + "\n")
        sys.stdout.flush()
    except (OSError, ValueError):
        try:
            sys.stdout = open(os.devnull, "w")
        except OSError:
            pass
        raise Unwritable


HELP = """notes.py: release notes from release data, with the evidence for each entry, and a check of the result.

    python3 -B notes.py generate --data RELEASE-DATA.md --out RELEASE-NOTES.md
    python3 -B notes.py check    --data RELEASE-DATA.md --notes RELEASE-NOTES.md

generate writes one file, the one named by --out, and nothing else. check only reads.
Both files must be in one folder, beside the evidence folder the data names.

Exit code 0: done, or the check found no problem. 2: the check found problems. 1: REFUSED."""


def run(argv):
    if "--help" in argv or "-h" in argv:
        say(HELP)
        return 0
    parser = Parser(prog="notes.py", add_help=False, allow_abbrev=False)
    parser.add_argument("command", choices=["generate", "check"])
    parser.add_argument("--data", required=True)
    parser.add_argument("--out")
    parser.add_argument("--notes")
    args = parser.parse_args(argv)
    if args.command == "generate":
        if not args.out or args.notes:
            raise Refused("wrong use. generate takes --data and --out")
        return generate(args)
    if not args.notes or args.out:
        raise Refused("wrong use. check takes --data and --notes")
    return check(args)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(errors="backslashreplace")
        try:
            return run(argv)
        except Refused as refusal:
            say("REFUSED: %s. Nothing was written." % plain(str(refusal)))
            return 1
        except Unwritable:
            raise
        except Exception as fault:  # the last net: one line, never a Python error
            say("REFUSED: the tool met something its author did not foresee (%s). This is a fault in the tool."
                % type(fault).__name__)
            return 1
    except Unwritable:
        return 1


if __name__ == "__main__":
    sys.exit(main())
