#!/usr/bin/env python3
"""The approval stop in front of a SIMULATED backlog, which is one local Markdown file.

    python3 -B backlog.py preview --plan PLAN.json --backlog BACKLOG.md
    python3 -B backlog.py approve --plan PLAN.json --backlog BACKLOG.md --fingerprint CODE

preview  shows every change the plan would make, whole, and a fingerprint. It writes nothing.
approve  works the same preview out again. Only if its fingerprint is the one given does it write, and it
         writes exactly what the preview showed. Anything else is refused and nothing is written.

The fingerprint is worked out from the plan and from the backlog file as it is. Change either and an earlier
approval no longer fits. A change whose key is already in the backlog is not made again.

The tool contacts nothing. Text in a plan or a backlog is other people's text: it is shown and stored, never
acted on. Exit codes: 0 done, 1 refused (one line that starts with REFUSED:).

Written by an AI assistant (Claude) at the participant's direction.
"""
import argparse
import hashlib
import hmac
import json
import os
import re
import stat
import sys
import tempfile

MAX_BYTES = 500_000
MAX_CHANGES = 50
MAX_TEXT = 2_000
USAGE = ("use: backlog.py preview --plan PLAN.json --backlog BACKLOG.md, or "
         "backlog.py approve --plan PLAN.json --backlog BACKLOG.md --fingerprint CODE")
LINE_BREAKS = "\n\r" + chr(0x2028) + chr(0x2029) + chr(0x85) + chr(0x0b) + chr(0x0c)

NUM = r"[1-9][0-9]{0,5}"
ITEM_ID = re.compile(r"^WRK-" + NUM + r"$")
HEAD = re.compile(r"^## (WRK-" + NUM + r"): (\S.*)$")
FIELD = re.compile(r"^- ([A-Z][a-z]{1,20}): (.*)$")
TRANSCRIPT = r"tr-[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(?:-[a-z0-9]+)*"
CITE = re.compile(r"^(" + TRANSCRIPT + r")#(U-[0-9]{4})$")
KEY = re.compile(r"^(" + TRANSCRIPT + r")#W-[0-9]{2}(?:/S[1-9])?$")
LABEL = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
KEY_LIKE = re.compile(r"^\s*[-*+]\s*[*_`]*(?:key|linked)[*_`]*\s*:", re.I)
LINKED = re.compile(r"(" + TRANSCRIPT + r"#W-[0-9]{2}(?:/S[1-9])?) \((U-[0-9]{4}(?:, U-[0-9]{4})*)\)")
FINGERPRINT = re.compile(r"^[0-9a-f]{12}$")
CREATE_NAMES = {"action", "key", "title", "component", "labels", "sources", "description", "related", "note",
                "judged", "why"}
LINK_NAMES = {"action", "key", "target", "sources", "judged", "why"}
# What a person or an assistant chose, as against what a program copied from the meeting's files.
JUDGED = ("the cut into slices", "title", "description", "note", "component", "labels")
HELD_NAMES = {"key", "title", "reason", "questions"}
PLAN_NAMES = {"transcript_id", "meeting", "record_sha256", "backlog_sha256", "changes", "held"}
MEETING = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
RECORD_LINE = re.compile(r"^### (U-[0-9]{4}) ·", re.M)
# Where the meeting records are kept: participant/context/transcripts. This file is in participant/skills/<skill>.
TRANSCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                           "context", "transcripts")
SHA256 = re.compile(r"[0-9a-f]{64}")


class Refused(Exception):
    pass


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Refused("the arguments are not ones the tool has; " + USAGE)


class Once(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            parser.error("twice")
        setattr(namespace, self.dest, values)


def plain(text):
    """Text that is safe to show: nothing that moves the cursor or starts a new line."""
    return "".join(ch if ch.isprintable() else "?" for ch in text)


def read_file(path, what):
    name = os.path.basename(path.rstrip("/")) if path else ""
    if not name or plain(name) != name or len(name) > 100:
        raise Refused(f"the name of {what} is empty, too long or holds a character that cannot be shown")
    try:
        info = os.lstat(path)
    except OSError:
        raise Refused(f"there is no file {name}")
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
        raise Refused(f"{name} is a link or is not a file")
    try:
        with open(path, "rb") as handle:
            data = handle.read(MAX_BYTES + 1)
    except OSError:
        raise Refused(f"{name} could not be read")
    if len(data) > MAX_BYTES:
        raise Refused(f"{name} is larger than {MAX_BYTES} bytes")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise Refused(f"{name} is not text in UTF-8")
    if "\x00" in text or "\r" in text or any(mark in text for mark in LINE_BREAKS[2:]):
        raise Refused(f"{name} holds a line break that is not a new line, or a zero byte")
    return name, data, text


# ---- the backlog file


def read_backlog(path):
    """The items of the backlog, in order. Refuses a file that cannot be read whole: an item that cannot be
    read could hide the key of work already written."""
    return parse_backlog(*read_file(path, "the backlog"))


def parse_backlog(name, data, text):
    if not text.endswith("\n"):
        raise Refused(f"{name} does not end with a new line")
    lines = text.split("\n")[:-1]
    items, current = [], None
    for number, line in enumerate(lines, 1):
        if KEY_LIKE.match(line):
            field = FIELD.fullmatch(line)
            good = field is not None and current is not None and current["in_fields"] and (
                (field.group(1) == "Key" and KEY.fullmatch(field.group(2))) or
                (field.group(1) == "Linked" and LINKED.fullmatch(field.group(2))))
            if not good:
                raise Refused(f"{name} line {number}: a line that looks like a key but is not written as one. A key "
                              "that cannot be read could hide work already written")
        if line.startswith("## "):
            match = HEAD.match(line)
            if match is None:
                raise Refused(f"{name} line {number}: a heading that is not '## WRK-number: title'")
            if any(item["id"] == match.group(1) for item in items):
                raise Refused(f"{name} line {number}: {match.group(1)} is there twice")
            current = {"id": match.group(1), "title": match.group(2), "fields": [], "last_field": None,
                       "head": number, "in_fields": True}
            items.append(current)
        elif line.startswith("#"):
            if current is not None:
                raise Refused(f"{name} line {number}: a heading inside the items that is not an item")
        elif current is not None and current["in_fields"]:
            match = FIELD.match(line)
            if match:
                current["fields"].append((match.group(1), match.group(2)))
                current["last_field"] = number
            elif line.strip() and current["fields"]:
                current["in_fields"] = False
            elif line.strip():
                raise Refused(f"{name} line {number}: {current['id']} has text before its fields")
        elif current is not None and FIELD.match(line):
            raise Refused(f"{name} line {number}: a field of {current['id']} below its description")
    if not items:
        raise Refused(f"{name} holds no item")
    for item in items:
        if not any(field == "Status" for field, _ in item["fields"]):
            raise Refused(f"{name}: {item['id']} has no Status")
    return {"name": name, "sha": hashlib.sha256(data).hexdigest(), "lines": lines, "items": items}


def keys_in(backlog):
    """Every key the backlog already holds, with the item that holds it: a Key line, or a Linked line."""
    return {key: holder for key, (holder, _) in key_holders(backlog).items()}


def key_holders(backlog):
    """Each key with the item that holds it and the lines of the meeting that item gives for it: for a Key line,
    the item's Source line; for a Linked line, the lines in its brackets."""
    found = {}
    for item in backlog["items"]:
        source = [value for field, value in item["fields"] if field == "Source"]
        for field, value in item["fields"]:
            if field == "Key":
                found.setdefault(value, (item["id"], source[0].split("; ") if len(source) == 1 else None))
            elif field == "Linked":
                key, cites = LINKED.fullmatch(value).groups()
                found.setdefault(key, (item["id"], [key.split("#")[0] + "#" + cite for cite in cites.split(", ")]))
    return found


def same_work(holders, key, sources):
    """True when the item that holds the key gives the same lines of the meeting for it as the plan does. A key
    is other people's text like the rest of the backlog: alone, it does not show the work was written."""
    return holders[key][1] == list(sources)


# ---- the plan


def text_of(value, what, limit=MAX_TEXT, empty=False):
    if not isinstance(value, str):
        raise Refused(f"{what} is not text")
    if any(mark in value for mark in LINE_BREAKS) or plain(value) != value:
        raise Refused(f"{what} holds a line break or a character that cannot be shown")
    if value != value.strip() or (not value and not empty) or len(value) > limit:
        raise Refused(f"{what} is empty, has a space at an end, or is longer than {limit} characters")
    return value


def body_text(value, what):
    """Text that goes into the backlog as a paragraph of an item. It must not be readable as a heading, a
    field or a table: text from a meeting could otherwise forge an item or a key."""
    value = no_markup(text_of(value, what), what)
    if value.startswith(("#", "- ", "* ", "+ ", "|", ">", "```", "~~~")) or re.match(r"[0-9]+[.)] ", value):
        raise Refused(f"{what} starts like a heading, a list, a table or a block, which the backlog would misread")
    return value


HIDDEN = re.compile(r"<[A-Za-z/!?]|\]\(|\]\[|\]:")


def no_markup(value, what):
    """Text that a page showing the backlog as Markdown would not show as it is written: an HTML tag or
    comment (which can hide words), or a link or picture (which can show one thing and lead to another).
    The preview shows the plain characters, so a person approving would not see what such a page shows."""
    if HIDDEN.search(value):
        raise Refused(f"{what} holds an HTML tag or comment, a link or a picture. A page that shows the backlog "
                      "could hide or change those words, so they are not written")
    return value


def sources_of(value, what, transcript):
    if not isinstance(value, list) or not value:
        raise Refused(f"{what} cites no line of the transcript; every item must cite at least one")
    for cite in value:
        match = CITE.fullmatch(cite) if isinstance(cite, str) else None
        if match is None:
            raise Refused(f"{what} holds a citation that is not transcript#U-0000")
        if match.group(1) != transcript:
            raise Refused(f"{what} cites another transcript than the plan's")
    if len(set(value)) != len(value) or value != sorted(value):
        raise Refused(f"{what} cites a line twice, or not in order")
    return value


def key_of(value, what, transcript):
    match = KEY.fullmatch(value) if isinstance(value, str) else None
    if match is None or match.group(1) != transcript:
        raise Refused(f"{what} is not a key of the plan's transcript (transcript#W-00 or transcript#W-00/S1)")
    return value


def names_of(thing, allowed, needed, what):
    if not isinstance(thing, dict):
        raise Refused(f"{what} is not a set of named values")
    lacking = sorted(needed - set(thing))
    if lacking:
        raise Refused(f"{what} lacks {', '.join(lacking)}. If an earlier version of the tool made this plan, make "
                      "the plan again (chain.py plan)")
    unknown = sorted(set(thing) - allowed)
    if unknown:
        # A name in a plan is somebody's text. It is shown only when it is short and plain.
        plain_names = [name for name in unknown if re.fullmatch(r"[a-z_0-9]{1,30}", name)]
        raise Refused(f"{what} has a name the tool does not know: "
                      + (", ".join(plain_names) if len(plain_names) == len(unknown) else "one that cannot be shown here"))


def read_plan(path):
    name, data, text = read_file(path, "the plan")
    try:
        plan = json.loads(text)
    except ValueError:
        raise Refused(f"{name} is not JSON")
    names_of(plan, PLAN_NAMES, PLAN_NAMES, "the plan")
    transcript = plan["transcript_id"]
    if not isinstance(transcript, str) or re.fullmatch(TRANSCRIPT, transcript) is None:
        raise Refused("the plan's transcript_id is not one")
    made_from = plan["backlog_sha256"]
    if not isinstance(made_from, str) or SHA256.fullmatch(made_from) is None:
        raise Refused("the plan's backlog_sha256 is not a sha256: 64 characters of 0-9 and a-f")
    meeting, record = plan["meeting"], plan["record_sha256"]
    if not isinstance(meeting, str) or MEETING.fullmatch(meeting) is None or len(meeting) > 60:
        raise Refused("the plan's meeting is not a meeting's file name, such as sample-meeting")
    if not isinstance(record, str) or SHA256.fullmatch(record) is None:
        raise Refused("the plan's record_sha256 is not a sha256: 64 characters of 0-9 and a-f")
    if not isinstance(plan["changes"], list) or not isinstance(plan["held"], list):
        raise Refused("the plan's changes or held items are not a list")
    if len(plan["changes"]) > MAX_CHANGES or len(plan["held"]) > MAX_CHANGES:
        raise Refused(f"the plan holds more than {MAX_CHANGES} changes or held items")
    keys = []
    for place, change in enumerate(plan["changes"], 1):
        what = f"change {place}"
        action = change.get("action") if isinstance(change, dict) else None
        if action == "create":
            names_of(change, CREATE_NAMES, CREATE_NAMES - {"related", "note"}, what)
            no_markup(text_of(change["title"], f"the title of {what}", 120), f"the title of {what}")
            if change["title"].startswith("#"):
                raise Refused(f"the title of {what} starts like a heading")
            no_markup(text_of(change["component"], f"the component of {what}", 60), f"the component of {what}")
            if not isinstance(change["labels"], list) or not all(
                    isinstance(label, str) and LABEL.fullmatch(label) for label in change["labels"]):
                raise Refused(f"the labels of {what} are not a list of small-letter words")
            body_text(change["description"], f"the description of {what}")
            if "note" in change:
                body_text(change["note"], f"the note of {what}")
            related = change.get("related", [])
            if not isinstance(related, list) or not all(isinstance(r, str) and ITEM_ID.fullmatch(r) for r in related):
                raise Refused(f"the related items of {what} are not a list of item numbers")
        elif action == "link":
            names_of(change, LINK_NAMES, LINK_NAMES, what)
            if not isinstance(change["target"], str) or ITEM_ID.fullmatch(change["target"]) is None:
                raise Refused(f"the target of {what} is not an item number")
        else:
            raise Refused(f"{what} is neither 'create' nor 'link'")
        sources_of(change["sources"], what, transcript)
        keys.append(key_of(change["key"], f"the key of {what}", transcript))
        judged = change["judged"]
        if not isinstance(judged, list) or not all(isinstance(j, str) for j in judged) or \
                judged != [j for j in JUDGED if j in judged]:
            raise Refused(f"what was judged in {what} is not a list, in order, of: " + ", ".join(JUDGED))
        text_of(change["why"], f"the reason of {what}", 400)
    for place, held in enumerate(plan["held"], 1):
        what = f"held item {place}"
        names_of(held, HELD_NAMES, HELD_NAMES, what)
        keys.append(key_of(held["key"], f"the key of {what}", transcript))
        text_of(held["title"], f"the title of {what}", 120)
        text_of(held["reason"], f"the reason of {what}")
        if not isinstance(held["questions"], list) or not held["questions"]:
            raise Refused(f"{what} lists no question; an item that is held must say what it waits for")
        for question in held["questions"]:
            text_of(question, f"a question of {what}")
    if len(set(keys)) != len(keys):
        raise Refused("the plan holds the same key twice")
    return data, plan


# ---- what would be written


def work_out(plan, backlog):
    """Each change with what it would do to the backlog as it is now, and the new file's lines."""
    there, holders = keys_in(backlog), key_holders(backlog)
    ids = {item["id"]: item for item in backlog["items"]}
    next_number = max(int(item["id"][4:]) for item in backlog["items"]) + 1
    steps, added, inserts = [], [], {}
    for change in plan["changes"]:
        if change["key"] in there and not same_work(holders, change["key"], change["sources"]):
            raise Refused(f"{there[change['key']]} holds the key {change['key']} but not the lines of the meeting "
                          "the plan cites for it. A person must look: the workflow may not have written that item")
        if change["key"] in there:
            steps.append({"change": change, "does": "nothing", "item": there[change["key"]]})
            continue
        for other in change.get("related", []) + ([change["target"]] if change["action"] == "link" else []):
            if other not in ids:
                raise Refused(f"the plan names {other}, which is not in the backlog")
        cites = [cite.split("#")[1] for cite in change["sources"]]
        if change["action"] == "link":
            line = f"- Linked: {change['key']} ({', '.join(cites)})"
            inserts.setdefault(change["target"], []).append(line)
            steps.append({"change": change, "does": "link", "item": change["target"], "line": line})
        else:
            new_id = f"WRK-{next_number}"
            next_number += 1
            section = [f"## {new_id}: {change['title']}", "", "- Status: open",
                       f"- Component: {change['component']}"]
            if change["labels"]:
                section.append("- Labels: " + ", ".join(change["labels"]))
            section.append("- Source: " + "; ".join(change["sources"]))
            section.append(f"- Key: {change['key']}")
            if change.get("related"):
                section.append("- Related: " + ", ".join(change["related"]))
            section += ["", change["description"]]
            if "note" in change:
                section += ["", change["note"]]
            added.append(section)
            steps.append({"change": change, "does": "create", "item": new_id, "section": section})
    lines = []
    for number, line in enumerate(backlog["lines"], 1):
        lines.append(line)
        for item in backlog["items"]:
            if item["last_field"] == number and item["id"] in inserts:
                lines.extend(inserts[item["id"]])
    for section in added:
        if lines and lines[-1] != "":
            lines.append("")
        lines.extend(section)
    new_text = "\n".join(lines) + "\n"
    # What would be written must itself be a backlog this tool can read, with each key where the plan puts it.
    # Checked here, before any preview is shown or any byte is written.
    data = new_text.encode("utf-8")
    try:
        if len(data) > MAX_BYTES:
            raise Refused("too large")
        after = keys_in(parse_backlog(backlog["name"], data, new_text))
    except Refused:
        raise Refused("what this plan would write is not a backlog the tool could read again. Nothing can be "
                      "previewed or approved from it")
    for step in steps:
        if after.get(step["change"]["key"]) != step["item"]:
            raise Refused(f"what this plan would write would not hold {plain(step['change']['key'])} on "
                          f"{step['item']}. Nothing can be previewed or approved from it")
    return steps, new_text


def check_against_the_record(plan):
    """Every line a change cites must be a line of the meeting record the plan was made from.

    The plan is an ordinary file between the plan step and this one. Only the record's line numbers are read
    here, never its words. This says a cited line exists; whether it supports the item, a person judges."""
    name, data, text = read_file(os.path.join(TRANSCRIPTS, plan["meeting"] + ".md"), "the meeting record")
    if not hmac.compare_digest(hashlib.sha256(data).hexdigest(), plan["record_sha256"]):
        raise Refused(f"the meeting record {name} is not the one the plan was made from: it has changed since, "
                      "or the plan names another meeting. Make the plan again (chain.py plan), then preview")
    if re.findall(r"^transcript_id: (\S+)$", text, re.M) != [plan["transcript_id"]]:
        raise Refused(f"the meeting record {name} is not the record of the plan's transcript")
    lines = set(RECORD_LINE.findall(text))
    for place, change in enumerate(plan["changes"], 1):
        for cite in change["sources"]:
            if cite.split("#")[1] not in lines:
                raise Refused(f"change {place} cites {cite.split('#')[1]}, and the meeting record {name} holds "
                              "no such line")


def fingerprint_of(plan, backlog):
    canonical = json.dumps(plan, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256((canonical + "\n" + backlog["sha"]).encode("utf-8")).hexdigest()[:12]


def count(number, one, many=None):
    return f"{number} {one if number == 1 else (many or one + 's')}"


def summary(steps):
    creates = len([s for s in steps if s["does"] == "create"])
    links = len([s for s in steps if s["does"] == "link"])
    nothing = len([s for s in steps if s["does"] == "nothing"])
    return creates, links, nothing


def show_preview(plan, backlog, steps, code, out):
    creates, links, nothing = summary(steps)
    touched = {s["item"] for s in steps if s["does"] == "link"}
    out.append(f"PREVIEW of what would be written to the simulated backlog {backlog['name']}")
    out.append("Nothing has been written.")
    out.append("")
    out.append(f"{count(creates + links, 'change')}: {count(creates, 'new item')}, "
               f"{count(links, 'existing item')} linked. {nothing} already there. {len(plan['held'])} held.")
    out.append(f"The backlog now holds {count(len(backlog['items']), 'item')}. "
               f"{len(backlog['items']) - len(touched)} of them would not be touched.")
    out.append(f"Meeting: {plan['transcript_id']}")
    for place, step in enumerate(steps, 1):
        change = step["change"]
        out.append("")
        if step["does"] == "nothing":
            out.append(f"Change {place} of {len(steps)}: NOTHING TO WRITE. {change['key']} is already in the "
                       f"backlog, on {step['item']}.")
        elif step["does"] == "link":
            title = next(item["title"] for item in backlog["items"] if item["id"] == step["item"])
            out.append(f"Change {place} of {len(steps)}: LINK to the existing item {step['item']}, "
                       f"\"{plain(title)}\". No new item.")
            out.append("  One line is added under its fields. Nothing else in it changes:")
            out.append(f"    + {step['line']}")
            show_basis(change, out)
        else:
            out.append(f"Change {place} of {len(steps)}: CREATE a new item, {step['item']}. "
                       "Every line that would be written:")
            out.extend("    + " + line if line else "    +" for line in step["section"])
            show_basis(change, out)
    out.append("")
    out.append(f"HELD, not written: {len(plan['held'])}. Each waits for an answer.")
    for held in plan["held"]:
        out.append(f"  {held['key']}: {held['title']}")
        out.append(f"    why held: {held['reason']}")
        out.extend(f"    question: {question}" for question in held["questions"])
    out.append("")
    out.append(f"Fingerprint of this preview: {code}")
    out.append("It is worked out from the plan and from the backlog file as it is now. If either changes, it changes.")


def show_basis(change, out):
    """Two lines that are shown and never written: why this change, and what in it a person or assistant chose."""
    out.append(f"  Why, not written to the backlog: {change['why']}")
    out.append("  Chosen at stage 6 by an analyst or an AI assistant: "
               + (", ".join(change["judged"]) if change["judged"] else "nothing")
               + ". The rest is copied from the files of stages 2 to 5.")


def write_whole(path, text):
    """All of the new file or none of it: written beside the old one, then put in its place."""
    folder = os.path.dirname(os.path.abspath(path))
    mode = stat.S_IMODE(os.stat(path).st_mode)
    handle, temporary = tempfile.mkstemp(dir=folder, prefix=".backlog-", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as out:
            out.write(text)
            out.flush()
            # The new file is a new file to the system. It is given the old one's permissions, so that an
            # approval does not change who may read the backlog.
            os.fchmod(out.fileno(), mode)
            os.fsync(out.fileno())
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def keep_plan(backlog_path, code, data):
    """Keeps the bytes of the plan being approved, beside the backlog, before the backlog is written.

    The next 'plan' run writes a new plan file, so without this nobody could later compare what was approved
    with what was written. The file is new each time: one that is already there is never written over."""
    path = os.path.join(os.path.dirname(os.path.abspath(backlog_path)), f"approved-{code}.json")
    try:
        handle = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644)
    except FileExistsError:
        raise Refused(f"there is already a file named approved-{code}.json beside the backlog, so the approved "
                      "plan could not be kept. Move that file away, then approve again")
    except OSError:
        raise Refused("the approved plan could not be kept beside the backlog, so the backlog was not written")
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
    except BaseException as error:
        try:
            os.unlink(path)
        except OSError:
            pass
        if isinstance(error, OSError):
            raise Refused("the approved plan could not be kept beside the backlog, so the backlog was not written")
        raise
    return path


def run(argv):
    parser = Parser(add_help=False, allow_abbrev=False)
    parser.add_argument("command", choices=("preview", "approve"))
    parser.add_argument("--plan", action=Once)
    parser.add_argument("--backlog", action=Once)
    parser.add_argument("--fingerprint", action=Once)
    args = parser.parse_args(argv)
    if not args.plan or not args.backlog:
        raise Refused("--plan and --backlog are both needed; " + USAGE)
    if (args.command == "approve") != (args.fingerprint is not None):
        raise Refused("--fingerprint goes with approve, and only with approve; " + USAGE)
    plan_bytes, plan = read_plan(args.plan)
    check_against_the_record(plan)
    backlog = read_backlog(args.backlog)
    if not hmac.compare_digest(plan["backlog_sha256"], backlog["sha"]):
        raise Refused("the plan was not made from this backlog as it is now: the backlog has changed since the "
                      "plan was made, or it is another file. Make the plan again (chain.py plan), then preview")
    steps, new_text = work_out(plan, backlog)
    code = fingerprint_of(plan, backlog)
    creates, links, nothing = summary(steps)
    out = []
    if args.command == "preview":
        show_preview(plan, backlog, steps, code, out)
        if creates + links:
            out.append("To approve exactly this, a person runs the same command with: approve --fingerprint " + code)
        else:
            out.append("There is nothing to approve: no change would be made.")
        out.append("Nothing has been written.")
        say("\n".join(out))
        return 0
    if FINGERPRINT.fullmatch(args.fingerprint) is None:
        raise Refused("the fingerprint given is not 12 characters of 0-9 and a-f")
    if not hmac.compare_digest(args.fingerprint, code):
        raise Refused("the fingerprint given is not the fingerprint of the preview as it stands now: the plan or "
                      "the backlog has changed since that preview, or it was another preview. Run preview again "
                      "and read it")
    out.append(f"APPROVED by fingerprint {code}, given on the command line.")
    if not creates + links:
        out.append("No change to make: every key of the plan is already in the backlog.")
        out.extend(f"  {s['change']['key']} is on {s['item']}" for s in steps)
        out.append("Nothing was written.")
        say("\n".join(out))
        return 0
    kept = keep_plan(args.backlog, code, plan_bytes)
    try:
        write_whole(args.backlog, new_text)
    except BaseException as error:
        try:
            os.unlink(kept)
        except OSError:
            pass
        if isinstance(error, OSError):
            raise Refused("the backlog could not be written. It is as it was")
        raise
    after = read_backlog(args.backlog)
    there = keys_in(after)
    for step in steps:
        change = step["change"]
        cites = ", ".join(cite.split("#")[1] for cite in change["sources"])
        if there.get(change["key"]) != step["item"]:
            raise Refused(f"after writing, {change['key']} is not on {step['item']}. The backlog file was "
                          "written; read it before doing anything else")
        if step["does"] == "create":
            out.append(f"WRITTEN  {step['item']}  new item {json.dumps(change['title'], ensure_ascii=False)}  cites {cites}")
        elif step["does"] == "link":
            out.append(f"LINKED   {step['item']}  existing item, one line added, no new item  cites {cites}")
        else:
            out.append(f"SKIPPED  {step['item']}  already held {change['key']}")
    out.append(f"The backlog held {count(len(backlog['items']), 'item')} and now holds "
               f"{count(len(after['items']), 'item')}: {count(creates, 'new item')}, "
               f"{count(links, 'existing item')} linked.")
    out.append(f"sha256 of the backlog before: {backlog['sha']}")
    out.append(f"sha256 of the backlog after:  {after['sha']}")
    out.append(f"HELD, not written: {len(plan['held'])}.")
    out.append(f"The plan that was approved is kept as {os.path.basename(kept)}, beside the backlog.")
    say("\n".join(out))
    return 0


def say(text):
    if sys.stdout is None:
        raise BrokenPipeError
    try:
        sys.stdout.write(text + "\n")
        sys.stdout.flush()
    except BrokenPipeError:
        try:
            sys.stdout = open(os.devnull, "w")
        except OSError:
            pass
        raise


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(errors="backslashreplace")
        try:
            return run(argv)
        except Refused as refusal:
            say(f"REFUSED: {plain(str(refusal))}. Nothing more was written.")
            return 1
        except BrokenPipeError:
            raise
        except Exception as fault:  # the last net: one line, never a Python error
            say(f"REFUSED: the tool met something its author did not foresee ({type(fault).__name__}). "
                "This is a fault in the tool. Read the backlog file before doing anything else.")
            return 1
    except BrokenPipeError:
        return 1


if __name__ == "__main__":
    sys.exit(main())
