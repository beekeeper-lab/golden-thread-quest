#!/usr/bin/env python3
"""Writes the list of questions a meeting left open, and checks it. IT READS FILES AND WRITES FILES. It contacts
nothing, and it answers no question.

    questions.py build --meeting NAME                  writes NAME.open-questions.md and NAME.question-sorting.md
    questions.py check [--readers DIR] [--meeting NAME ...]     checks every meeting, or the ones named

WHO DECIDES WHAT. Whether a line is a question, and whether it was answered, is decided BY READING, under the rules
in participant/context/open-question-rules.md. The judgments are in `judgments.py`. THIS PROGRAM CANNOT TELL WHETHER
A QUESTION WAS ANSWERED, and does not try. What it does:

  - It takes every speaker and every quotation from the transcript record itself, as the record writes it. The
    judgments hold line numbers, not quotations. A record that is not laid out as a record is (a row among the
    lines that is neither a heading, a note nor quoted words; a line with no words; a speaker who is not in the
    record's own list of speakers) is refused, so that words cannot be dropped or given to the wrong speaker.
  - It refuses judgments that do not hold together (below).
  - It compares the judgments with those of other readers, line by line, and refuses a difference nobody accounted for.

WHAT `check` REFUSES. Each is a thing a program can see:

   1. a line cited that is not in the record
   2. a line with a question mark that has no judgment
   3. a judgment that is not one of: open, answered, rhetorical, not-a-question
   4. an answered question with no answering line, or with an answering line that does not come after it
   5. an open question that names an answering line (an open question has none; a line that answered and was then
      taken back is cited as showing why it is open, with the line that took it back)
   6. an open question of the kind "answer taken back", "answer put in doubt" or "answer was a guess" that cites no
      line showing it, or of the kind "put off" that cites no reply
   7. a line cited as showing why a question is open that does not come after the question
   8. an owner, a person to be asked, or a due point whose words are not, as whole words, in the line cited for
      them; an owner who is not in the record's list of speakers, or who neither spoke that line nor is named in it
      and speaks the line cited as confirming; an owner who is also the person to be asked; a line cited for any of
      them that comes before the question.
      THIS SHOWS THAT THE WORDS ARE IN THE LINE AND WHO SPOKE THEM. IT DOES NOT SHOW THAT THE WORDS MEAN "I WILL FIND
      OUT". The program accepts the person who said "let's park that" as an owner, if a judgment says so. That
      those words do not take the question on is a reading
   9. an open question with no plain statement of what was asked, or two open questions with one number
  10. an item of the decisions file named as waiting on a question that is not in the decisions file
  11. the written list or the sorting file not being, byte for byte, what these judgments give: so a list edited
      by hand is refused. For an owner the message says which question, what the file says and what the line says
  12. a difference from another reader's judgment that has no account of how it was settled. An account is for
      ONE reader and for WHAT THAT READER SAID: if the reader's judgment of the line changes, the account no longer
      counts. What is compared, for each question in a line: the judgment; for an answered question, that the
      answering lines overlap; for an open one, the owner, the person to be asked, the due point, and whether it is
      a repeat. The kind of open, and the items of the decisions file, are shown side by side and not refused
  13. words in a judgment that would break the layout of the list: a line break, or a line that begins like a
      line of the list

WITH NO --readers, NOTHING IS COMPARED, and the last line of the output says so.

WHAT IT CANNOT REFUSE: a question that was answered and judged open, or open and judged answered, when all readers
made the same mistake; and a question asked without a question mark that every reader missed.

THE WRITTEN LIST holds only open questions. For each: the line that raised it, word for word; why it is open, with
the lines that show it; the owner, who is to be asked and the due point, or `not stated`; its status; and the items
of the decisions file that wait on it, by number, each with a few words OF THE JUDGE'S OWN on why it waits. No
sentence is copied from the decisions file or the work items.
NO ANSWER IS WRITTEN OR SUGGESTED BY THE ONE WHO MADE THE LIST. Where the meeting itself gave an answer and took it
back, doubted it, or offered it as a guess, that line is quoted, because it is what shows the question is open.
The program cannot tell whether the words a judgment gives for "what was asked" hold an answer: that is read.
The sorting file lists every other judged line and why it is not on the list.

Exit codes: 0 written, or every check passed; 1 refused, with the reasons; 2 the command line could not be read.
"""
import argparse
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PARTICIPANT = os.path.abspath(os.path.join(HERE, "..", ".."))
TRANSCRIPTS = os.path.join(PARTICIPANT, "context", "transcripts")
VERDICTS = ("open", "answered", "rhetorical", "not-a-question")
OPEN_KINDS = ("nobody answered", "put off", "answer taken back", "answer put in doubt", "answer was a guess")
NEEDS_A_LINE = ("put off", "answer taken back", "answer put in doubt", "answer was a guess")
HEADING = re.compile(r"### (U-[0-9]{4}) · ([0-9:.]+) to ([0-9:.]+) · (.+)")
ANCHOR = re.compile(r'<a id="U-[0-9]{4}"></a>')
QUESTION_MARKS = "?\uff1f\u00bf\u061f\u2047\u2048\u2049\u037e"          # ? and the question marks of other scripts
LINE_ID = re.compile(r"U-[0-9]{4}")
ITEM_ID = re.compile(r"[A-Z]-[0-9]{2}")
NOT_STATED = "not stated"


class Refused(Exception):
    """The message is the reason."""


def read_record(path):
    """A transcript record: its id, its speakers with their roles, and its lines in order. Every quotation the
    program writes comes from here."""
    try:
        with open(path, "rb") as f:
            raw = f.read()
        text = raw.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        raise Refused("the transcript record %s could not be read" % os.path.basename(path))
    found = re.search(r"^transcript_id: (\S+)$", text, re.M)
    count = re.search(r"^utterance_count: ([0-9]+)$", text, re.M)
    if not found or not count:
        raise Refused("%s is not a transcript record: it has no transcript_id or no utterance_count" % os.path.basename(path))
    roles = {}
    halves = re.split(r"^## Utterances$", text, maxsplit=1, flags=re.M)
    if len(halves) != 2:
        raise Refused("%s is not a transcript record: it has no part headed Utterances" % os.path.basename(path))
    for name, role in re.findall(r"^- ([^,\n]+), ([^\n]+)$", halves[0].split("## Speakers")[-1], re.M):
        roles[name.strip()] = role.strip()
    lines, order, current = {}, [], None
    for number, row in enumerate(halves[1].split("\n")):
        heading = HEADING.fullmatch(row.strip())
        if heading:
            current = heading.group(1)
            if current in lines:
                raise Refused("%s has the line %s twice" % (os.path.basename(path), current))
            if heading.group(4).strip() not in roles:
                raise Refused("%s: the speaker of %s is not in the record's own list of speakers" % (os.path.basename(path), current))
            lines[current] = {"speaker": heading.group(4).strip(), "text": []}
            order.append(current)
        elif row.startswith("> ") and row[2:].strip() and current:
            lines[current]["text"].append(row[2:].strip())
        elif row.strip() and not ANCHOR.fullmatch(row.strip()) and not (current and re.fullmatch(r"\*[^*]+\*", row.strip())):
            raise Refused("%s: a row among the lines is neither a heading, a note nor quoted words (row %d of that part). Words could be lost or given to the wrong speaker" % (os.path.basename(path), number + 1))
    for ident in order:
        if not lines[ident]["text"]:
            raise Refused("%s: the line %s has no words" % (os.path.basename(path), ident))
        lines[ident]["text"] = " ".join(lines[ident]["text"])          # as the record writes it, escapes and all
        lines[ident]["n"] = order.index(ident)
    if len(order) != int(count.group(1)) or order != ["U-%04d" % n for n in range(1, len(order) + 1)]:
        raise Refused("%s says it has %s lines and holds %d, or they are not numbered in order" % (os.path.basename(path), count.group(1), len(order)))
    return {"id": found.group(1), "roles": roles, "lines": lines, "order": order, "sha256": hashlib.sha256(raw).hexdigest(), "file": os.path.basename(path)}


def asks(text):
    """Whether a line has a question mark in it, of any script."""
    return any(mark in text for mark in QUESTION_MARKS)


def whole(words, text):
    """Whether `words` stand in `text` as whole words, not as part of a longer word."""
    return isinstance(words, str) and len(words.strip()) >= 2 and re.search(r"(?<![A-Za-z0-9])%s(?![A-Za-z0-9])" % re.escape(words), text) is not None


def decision_ids(path):
    try:
        with open(path, encoding="utf-8") as f:
            return set(re.findall(r"^### ([A-Z]-[0-9]{2}) ", f.read(), re.M))
    except OSError:
        raise Refused("the decisions file %s could not be read" % os.path.basename(path))


def who(record, ident):
    """A line's speaker as the record gives it, with the role the record's own list of speakers gives."""
    speaker = record["lines"][ident]["speaker"]
    role = record["roles"].get(speaker)
    return "%s, %s" % (speaker, role) if role else speaker


def quote(record, ident):
    return "%s in %s: \"%s\"" % (who(record, ident), ident, record["lines"][ident]["text"])


# ---------------------------------------------------------------- what a program can check


def problems_in(name, meeting, record, decisions):
    """Every way these judgments do not hold together. An empty list means they do."""
    out, lines, seen, numbers = [], record["lines"], {}, {}

    def known(ident, what, j):
        if not isinstance(ident, str) or ident not in lines:
            out.append("%s %s: %s cites %r, which is not a line of the record" % (name, j.get("line"), what, ident))
            return False
        return True

    for j in meeting["judgments"]:
        line = j.get("line")
        if not known(line, "the judgment", j):
            continue
        key = (line, j.get("part", ""))
        if key in seen:
            out.append("%s %s: judged twice" % (name, line))
        seen[key] = j
        verdict = j.get("verdict")
        if verdict not in VERDICTS:
            out.append("%s %s: the judgment %r is not one of the four" % (name, line, verdict))
            continue
        if not isinstance(j.get("why"), str) or len(j["why"]) < 20:
            out.append("%s %s: no reason is given for the judgment" % (name, line))
        cited = [i for i in list(j.get("answered_by", [])) + list(j.get("shown_by", [])) + list(j.get("also_raised_in", [])) if known(i, "the judgment", j)]
        if verdict == "answered":
            if not j.get("answered_by"):
                out.append("%s %s: judged answered, and no answering line is named" % (name, line))
            for i in j.get("answered_by", []):
                if i in lines and lines[i]["n"] <= lines[line]["n"]:
                    out.append("%s %s: the answering line %s does not come after the question" % (name, line, i))
            if j.get("shown_by") or j.get("owner") or j.get("due") or j.get("to_ask") or j.get("id"):
                out.append("%s %s: judged answered, and carries things only an open question has" % (name, line))
        elif verdict == "open":
            if j.get("answered_by"):
                out.append("%s %s: judged open, and names an answering line. An open question has none" % (name, line))
            if j.get("same_as") is not None:
                first = seen.get((j["same_as"], ""))
                if not known(j["same_as"], "same_as", j) or not first or first.get("verdict") != "open" or line not in first.get("also_raised_in", []):
                    out.append("%s %s: said to repeat %s, which is not an open question that names this line as asking it again" % (name, line, j.get("same_as")))
                continue
            if j.get("open_kind") not in OPEN_KINDS:
                out.append("%s %s: judged open, and the kind %r is not one of the five" % (name, line, j.get("open_kind")))
            if j.get("open_kind") in NEEDS_A_LINE and not j.get("shown_by"):
                out.append("%s %s: judged open as \"%s\", and no line is cited that shows it" % (name, line, j.get("open_kind")))
            for i in j.get("shown_by", []):
                if i in lines and lines[i]["n"] < lines[line]["n"] or i == line:
                    out.append("%s %s: %s is cited as showing why the question is open, and does not come after it" % (name, line, i))
            for i in j.get("also_raised_in", []):
                if i in lines and lines[i]["n"] <= lines[line]["n"]:
                    out.append("%s %s: %s is said to ask it again, and does not come after it" % (name, line, i))
            if not isinstance(j.get("question"), str) or len(j["question"]) < 10:
                out.append("%s %s: judged open, with no plain statement of what was asked" % (name, line))
            if not isinstance(j.get("id"), str) or not re.fullmatch(r"Q-[0-9]{2}", j["id"]) or j["id"] in numbers:
                out.append("%s %s: an open question needs a number of its own, Q- and two digits" % (name, line))
            numbers[j.get("id")] = line
            for field, label in (("owner", "name"), ("to_ask", "who"), ("due", "words")):
                said = j.get(field)
                if said is None:
                    continue
                what = {"owner": "owner", "to_ask": "person to be asked", "due": "due point"}[field]
                if not isinstance(said, dict) or not known(said.get("stated_in"), "the %s" % what, j):
                    out.append("%s %s: the %s is given with no line of the record that states it" % (name, line, what))
                    continue
                at = said["stated_in"]
                if lines[at]["n"] < lines[line]["n"]:
                    out.append("%s %s: the line cited for the %s comes before the question" % (name, line, what))
                if not whole(said.get("words"), lines[at]["text"]):
                    out.append("%s %s: the %s is given with words that are not, as whole words, in the line cited for it" % (name, line, what))
                    continue
                if field == "owner":
                    owner, confirmed = said.get("name"), said.get("confirmed")
                    if owner not in record["roles"]:
                        out.append("%s %s: the owner %r is not in the record's list of speakers" % (name, line, owner))
                        continue
                    if confirmed is not None and not (isinstance(confirmed, dict) and known(confirmed.get("line"), "the owner's confirming line", j)
                                                      and lines[confirmed["line"]]["n"] > lines[at]["n"] and whole(confirmed.get("words"), lines[confirmed["line"]]["text"])):
                        out.append("%s %s: the line cited as confirming the owner is not after the line that names them, or its words are not in it" % (name, line))
                        continue
                    spoke = lines[at]["speaker"] == owner
                    named = whole(owner.split(" ")[0], lines[at]["text"]) and confirmed is not None and lines[confirmed["line"]]["speaker"] == owner
                    offered = spoke and confirmed is not None
                    if not (spoke or named or offered):
                        out.append("%s %s: the owner %r neither spoke the line cited, nor is named in it and speaks the line cited as confirming" % (name, line, owner))
                    if isinstance(j.get("to_ask"), dict) and j["to_ask"].get("who") == owner:
                        out.append("%s %s: the owner and the person to be asked are the same" % (name, line))
                if field == "to_ask" and not whole(re.sub(r"^the ", "", str(said.get("who", ""))), lines[at]["text"]):
                    out.append("%s %s: the person to be asked, %r, is not named in the line cited" % (name, line, said.get("who")))
            for item in j.get("blocks", []):
                if decisions is None or not isinstance(item, (list, tuple)) or len(item) != 2 or item[0] not in decisions:
                    out.append("%s %s: %r is named as waiting on the question, and is not an item of the decisions file" % (name, line, item[0] if isinstance(item, (list, tuple)) and item else item))
        elif j.get("answered_by") or j.get("shown_by") or j.get("owner") or j.get("due") or j.get("to_ask") or j.get("id"):
            out.append("%s %s: judged %s, and carries things only an open or an answered question has" % (name, line, verdict))
    for j in meeting["judgments"]:
        free = [j.get("question"), j.get("why")] + [how for item in j.get("blocks", []) if isinstance(item, (list, tuple)) and len(item) == 2 for how in item]
        if any(isinstance(t, str) and ("\n" in t or "\r" in t or t.strip().startswith(("- ", "#", "|", ">"))) for t in free):
            out.append("%s %s: words in the judgment have a line break in them, or begin like a line of the list" % (name, j.get("line")))
    judged = {line for line, _ in seen}
    for ident in record["order"]:
        if asks(lines[ident]["text"]) and ident not in judged:
            out.append("%s %s: the line has a question mark and no judgment" % (name, ident))
    for ident in meeting.get("read_and_not_judged", {}):
        if ident not in lines:
            out.append("%s: %s is said to have been read and not judged, and is not a line of the record" % (name, ident))
        elif ident in judged or asks(lines[ident]["text"]):
            out.append("%s %s: said to be not judged, and it is judged, or has a question mark" % (name, ident))
    return out


# ---------------------------------------------------------------- the two files


def open_ones(meeting):
    return [j for j in meeting["judgments"] if j["verdict"] == "open" and j.get("same_as") is None]


def status_of(j):
    took = "an owner is stated" if j.get("owner") else "nobody was asked to find out"
    return "open: %s; %s" % (j["open_kind"], took)


def stated(record, said, label):
    if said is None:
        return NOT_STATED
    out = "%s. Stated in %s: \"%s\"" % (said[label], said["stated_in"], said["words"])
    if said.get("confirmed"):
        out += ". Confirmed in %s: \"%s\"" % (said["confirmed"]["line"], said["confirmed"]["words"])
    return out


def render_open(name, meeting, record):
    opens = open_ones(meeting)
    out = ["# Open questions: %s" % name, "",
           "Derived from the transcript record `%s`. This file is an interpretation. The record is what was said, and it" % record["file"],
           "was not changed to make this file.", "",
           "- source_record: `%s`" % record["file"], "- transcript_id: `%s`" % record["id"], "- source_sha256: `%s`" % record["sha256"], "",
           "Written by `participant/skills/ba-open-questions/questions.py build`. Which lines are questions, and whether each",
           "was answered, was judged by an AI assistant (Claude) by reading, under the rules in",
           "`participant/context/open-question-rules.md`. Every speaker and every quotation of a line below is copied from the",
           "record by the program. The few words given for an owner, a person to be asked or a due point are the judge's, and the",
           "program checked that they stand in the line cited." + (" The meeting is made up." if meeting.get("made_up") else ""), "",
           "**This is a list of questions the meeting raised and did not answer. It answers none of them, and suggests no",
           "answer.** Where the meeting itself gave an answer and then took it back, doubted it or offered it as a guess,",
           "that line is quoted, because it is what shows the question is open. The program that wrote this contacts nobody.", "",
           "**How to check an item.** Each line cited is `U-` and four digits. Open `%s` and find the heading with that" % record["file"],
           "number. The words quoted here are the words under it. In full, a line is cited as `%s#U-0001`." % record["id"], "",
           "Every other line with a question in it, and why it is not on this list, is in `%s.question-sorting.md`." % name,
           "Decisions and work items are not in this file." + (" Where a question names an item such as `D-05`, that is its number in `%s`." % meeting["decisions"] if meeting.get("decisions") else ""), "",
           "## Counts", "", "| | Count |", "|---|---|",
           "| Open questions | %d |" % len(opens),
           "| with an owner stated in the meeting | %d |" % sum(1 for j in opens if j.get("owner")),
           "| with a due point stated in the meeting | %d |" % sum(1 for j in opens if j.get("due")),
           "| Lines of the record | %d |" % len(record["order"]),
           "| Lines with a question mark | %d |" % sum(1 for i in record["order"] if asks(record["lines"][i]["text"])), ""]
    groups = {}
    for j in opens:
        key = j["blocks"][0][0] if j.get("blocks") else None
        groups.setdefault(key, []).append(j)
    out += ["## The open questions" + (", grouped by the first item of the decisions file that waits on each" if meeting.get("decisions") else ""), ""]
    if not opens:
        out += ["None. Every question the meeting raised was answered, or was not a question to answer.", ""]
    for key in sorted(groups, key=lambda k: (k is None, k or "")):
        if meeting.get("decisions"):
            out += ["### Waiting on this: `%s`" % key if key else "### Nothing in the decisions file waits on these", ""]
        for j in groups[key]:
            line = j["line"]
            out += ["#### %s · open · %s" % (j["id"], j["open_kind"]), "", "**Asked:** %s" % j["question"], "",
                    "- Raised by: %s" % quote(record, line)]
            if j.get("part"):
                out.append("  - This is %s. %s" % (j["part"], j.get("part_note", "")))
            for again in j.get("also_raised_in", []):
                out.append("- Asked again by: %s" % quote(record, again))
            if j["shown_by"]:
                out += ["- Why it is open: %s. What shows it:" % j["open_kind"]] + ["  - %s" % quote(record, i) for i in j["shown_by"]]
            else:
                out.append("- Why it is open: %s. No line after %s gives what was asked for." % (j["open_kind"], line))
            out += ["- Why this reading: %s" % j["why"],
                    "- Owner: %s" % stated(record, j.get("owner"), "name"),
                    "- To be asked: %s" % stated(record, j.get("to_ask"), "who"),
                    "- Due: %s" % stated(record, j.get("due"), "words"),
                    "- Status: %s" % status_of(j)]
            if meeting.get("decisions"):
                out.append("- Waiting on it: %s" % ("; ".join("`%s` (%s)" % (i, how) for i, how in j.get("blocks", [])) or "nothing recorded in the decisions file"))
            out.append("")
    out += ["## What this list is not", "",
            "- It is not the decisions (`*.decisions.md`) or the work items (`*.work-items.md`). Something the meeting left unsettled that nobody asked about is there, not here.",
            "- It does not say what any answer is, or might be. An answer the meeting gave and withdrew is quoted as the reason the question is open, not as its answer.",
            "- An owner, a person to be asked or a due point is given only where a line of the record states it. `%s` means no line does." % NOT_STATED,
            "- Whether a question was answered is a reading. `participant/context/open-question-rules.md` says how it was read.", ""]
    return "\n".join(out)


def render_sorting(name, meeting, record):
    rest = [j for j in meeting["judgments"] if not (j["verdict"] == "open" and j.get("same_as") is None)]
    counts = {v: sum(1 for j in meeting["judgments"] if j["verdict"] == v and j.get("same_as") is None) for v in VERDICTS}
    out = ["# Every line that was judged: %s" % name, "",
           "Derived from the transcript record `%s`. The open questions are in `%s.open-questions.md`. This file shows the" % (record["file"], name),
           "lines that are NOT on that list, and why, so that a reader can see none was dropped.", "",
           "- source_record: `%s`" % record["file"], "- transcript_id: `%s`" % record["id"], "- source_sha256: `%s`" % record["sha256"], "",
           "Written by `participant/skills/ba-open-questions/questions.py build`. The judging was done by an AI assistant",
           "(Claude) by reading. Every speaker and every quotation is copied from the record by the program. Another AI reader,",
           "or a person, may read a line differently: the evidence for this quest shows where others did.", "",
           "| Judgment | Count |", "|---|---|"]
    out += ["| %s | %d |" % (v, counts[v]) for v in VERDICTS]
    out += ["", "A line that asks an open question a second time is counted with that question, not again.", "",
            "Lines with a question mark: %d. Every one has a judgment. Judged lines with no question mark: %d." % (
                sum(1 for i in record["order"] if asks(record["lines"][i]["text"])),
                sum(1 for j in meeting["judgments"] if not asks(record["lines"][j["line"]]["text"]))), ""]
    out += ["## On the list of open questions", ""]
    out += ["- `%s`: %s, raised in %s%s%s" % (j["id"], j["open_kind"], j["line"], " (%s)" % j["part"] if j.get("part") else "", "".join(" and asked again in %s" % i for i in j.get("also_raised_in", []))) for j in open_ones(meeting)] or ["None."]
    out += ["", "## Not on the list", ""]
    for j in rest:
        line = j["line"]
        if j["verdict"] == "open":
            title = "the same question as %s, asked again" % j["same_as"]
        else:
            title = j["verdict"] + (" (%s)" % j["part"] if j.get("part") else "")
        out += ["### %s · %s" % (line, title), "", "- Said: %s" % quote(record, line)]
        for i in j.get("answered_by", []):
            out.append("- Answered by: %s" % quote(record, i))
        out += ["- Why: %s" % j["why"], ""]
    out += ["## Read, and not judged a question", "", "Lines with no question mark that a reader might take for one, or that tell a reader what to do.", ""]
    out += ["- %s, %s: %s" % (i, who(record, i), why) for i, why in sorted(meeting.get("read_and_not_judged", {}).items())] or ["None."]
    out.append("")
    return "\n".join(out)


def paths_of(name):
    return os.path.join(TRANSCRIPTS, "%s.open-questions.md" % name), os.path.join(TRANSCRIPTS, "%s.question-sorting.md" % name)


def load(name, judged):
    if name not in judged:
        raise Refused("there are no judgments for a meeting called %s" % name)
    meeting = judged[name]
    record = read_record(os.path.join(TRANSCRIPTS, meeting["record"]))
    decisions = decision_ids(os.path.join(TRANSCRIPTS, meeting["decisions"])) if meeting.get("decisions") else None
    return meeting, record, decisions


# ---------------------------------------------------------------- the other readers


def summary(js):
    """What a reader said of one line, in words. An account of a difference is tied to these words."""
    parts = []
    for j in sorted(js, key=lambda x: str(x.get("part", ""))):
        owner, due, to_ask = (j.get("owner") if isinstance(j.get("owner"), dict) else {}), (j.get("due") if isinstance(j.get("due"), dict) else {}), (j.get("to_ask") if isinstance(j.get("to_ask"), dict) else {})
        if j["verdict"] == "open":
            if j.get("same_as"):
                parts.append("open, the same question as %s" % j["same_as"])
            else:
                parts.append("open (%s), owner %s, to be asked %s, due %s" % (j.get("open_kind"), owner.get("name") or NOT_STATED, to_ask.get("who") or NOT_STATED, due.get("words") or NOT_STATED))
        elif j["verdict"] == "answered":
            parts.append("answered by %s" % ", ".join(sorted(str(i) for i in j.get("answered_by") or [])))
        else:
            parts.append(j["verdict"])
    return parts[0] if len(parts) == 1 else "%d judgments: %s" % (len(parts), " | ".join(parts))


def same_judgment(x, y):
    if x["verdict"] != y["verdict"]:
        return False
    if x["verdict"] == "answered":
        return bool(set(x.get("answered_by") or []) & set(y.get("answered_by") or []))
    if x["verdict"] == "open":
        def said(j, field, label):
            return j.get(field).get(label) if isinstance(j.get(field), dict) else None
        return ((x.get("same_as") or None) == (y.get("same_as") or None) and said(x, "owner", "name") == said(y, "owner", "name")
                and said(x, "due", "words") == said(y, "due", "words") and said(x, "to_ask", "who") == said(y, "to_ask", "who"))
    return True


def compare(name, meeting, record, reader, label, disputes):
    """(lines compared, differences, problems). A difference is a line this reader judged otherwise: a different
    number of judgments for it, or any one of them different. Each must have an account written for THIS reader and
    for WHAT THIS READER SAID of the line."""
    mine, theirs, differences, problems = {}, {}, [], []
    for j in meeting["judgments"]:
        mine.setdefault(j["line"], []).append(j)
    rows = reader.get(name)
    if not isinstance(rows, list):
        return 0, [], ["%s: %s gave no judgments for this meeting" % (name, label)]
    for j in rows:
        if not isinstance(j, dict) or j.get("line") not in record["lines"] or j.get("verdict") not in VERDICTS:
            problems.append("%s: %s gave a judgment that cannot be read (%r)" % (name, label, j.get("line") if isinstance(j, dict) else j))
            continue
        theirs.setdefault(j["line"], []).append(j)
    compared = 0
    for line in record["order"]:
        a, b = mine.get(line), theirs.get(line)
        if a is None and b is None:
            continue
        compared += 1
        alike = (a is not None and b is not None and len(a) == len(b)
                 and all(same_judgment(x, y) for x, y in zip(sorted(a, key=lambda x: str(x.get("part", ""))), sorted(b, key=lambda x: str(x.get("part", ""))))))
        if not alike:
            said = (summary(a) if a else "no judgment", summary(b) if b else "no judgment")
            entry = (disputes.get((name, line)) or {}).get(label)
            account = entry["account"] if isinstance(entry, dict) and entry.get("they_said") == said[1] else None
            differences.append((line, label, said[0], said[1], account))
            if not account:
                problems.append("%s %s: %s judged it differently (%s; this list says %s), and nobody has written how THAT was settled%s" % (
                    name, line, label, said[1], said[0], ". An account is there for something else this reader said of the line, and does not count" if isinstance(entry, dict) else ""))
    return compared, differences, problems


# ---------------------------------------------------------------- the commands


def cmd_build(args, judged):
    meeting, record, decisions = load(args.meeting, judged)
    problems = problems_in(args.meeting, meeting, record, decisions)
    if problems:
        raise Refused("the judgments do not hold together, so nothing was written:\n  " + "\n  ".join(problems))
    wrote = []
    for path, text in zip(paths_of(args.meeting), (render_open(args.meeting, meeting, record), render_sorting(args.meeting, meeting, record))):
        try:
            with open(path, encoding="utf-8") as f:
                same = f.read() == text
        except OSError:
            same = False
        if not same:
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        wrote.append("%s %s" % (os.path.basename(path), "was already as it should be" if same else "written"))
    print("Meeting: %s (%s, %d lines)" % (args.meeting, record["file"], len(record["order"])))
    print("Open questions: %d. Lines judged: %d." % (len(open_ones(meeting)), len(meeting["judgments"])))
    for line in wrote:
        print("  " + line)
    return 0


def cmd_check(args, judged, disputes):
    names = args.meeting or sorted(judged)
    readers = []
    if args.readers:
        if not os.path.isdir(args.readers):
            raise Refused("--readers is not a folder that exists")
        for file in sorted(os.listdir(args.readers)):
            if file.endswith(".json"):
                try:
                    with open(os.path.join(args.readers, file), encoding="utf-8") as f:
                        data = json.load(f)
                except (OSError, ValueError):
                    raise Refused("the reader's file %s could not be read" % file)
                if not isinstance(data, dict):
                    raise Refused("the reader's file %s is not judgments by meeting" % file)
                readers.append((file[:-5], data))
    failed = []
    print("Check of the open questions. A program checks what a program can see. Whether a question was answered was READ, not computed.")
    print("")
    for name in names:
        meeting, record, decisions = load(name, judged)
        marked = [i for i in record["order"] if asks(record["lines"][i]["text"])]
        opens = open_ones(meeting)
        print("=" * 78)
        print("%s  (%s, sha256 %s)" % (name, record["file"], record["sha256"][:16]))
        print("  Lines in the record: %d. Lines with a question mark: %d. Lines judged: %d (%d of them with no question mark)." % (
            len(record["order"]), len(marked), len({j["line"] for j in meeting["judgments"]}), sum(1 for j in meeting["judgments"] if not asks(record["lines"][j["line"]]["text"]))))
        print("  Judged open: %d. Answered: %d. Rhetorical: %d. Not a question about the work: %d. Asked again: %d." % (
            len(opens), sum(1 for j in meeting["judgments"] if j["verdict"] == "answered"), sum(1 for j in meeting["judgments"] if j["verdict"] == "rhetorical"),
            sum(1 for j in meeting["judgments"] if j["verdict"] == "not-a-question"), sum(1 for j in meeting["judgments"] if j.get("same_as"))))
        problems = problems_in(name, meeting, record, decisions)
        sound = not problems          # judgments that do not hold together cannot be written out, so nothing is compared with what they would give
        cited = set()
        for j in meeting["judgments"]:
            cited |= {j["line"]} | set(j.get("answered_by", [])) | set(j.get("shown_by", [])) | set(j.get("also_raised_in", []))
            for field in ("owner", "to_ask", "due"):
                said = j.get(field) if isinstance(j.get(field), dict) else {}
                cited |= {i for i in (said.get("stated_in"), (said.get("confirmed") or {}).get("line")) if isinstance(i, str)}
        print("  1. EVERY LINE CITED IS IN THE RECORD: %d different lines are cited. Not in the record: %d." % (len(cited), len(cited - set(record["lines"]))))
        print("  2. EVERY LINE WITH A QUESTION MARK HAS A JUDGMENT: %d of %d." % (len([i for i in marked if i in {j["line"] for j in meeting["judgments"]}]), len(marked)))
        print("  3. NO QUESTION JUDGED ANSWERED IS ON THE LIST, AND NONE ON THE LIST NAMES AN ANSWER THAT STANDS:")
        for j in meeting["judgments"]:
            if j["verdict"] == "answered":
                print("       %s  answered by %s  -> not on the list" % (j["line"], ", ".join(j.get("answered_by", []))))
        for j in opens:
            print("       %s  %s, open: %s%s  -> on the list" % (j["line"], j["id"], j["open_kind"], (", shown by " + ", ".join(j["shown_by"])) if j["shown_by"] else ""))
        on_list = []
        open_path, sorting_path = paths_of(name)
        try:
            with open(open_path, encoding="utf-8") as f:
                on_disk = f.read()
            with open(sorting_path, encoding="utf-8") as f:
                sorting_on_disk = f.read()
        except OSError:
            on_disk = sorting_on_disk = None
            problems.append("%s: the list or the sorting file is not there. Run build" % name)
        if on_disk is not None:
            on_list = re.findall(r"^- Raised by: [^\"\n]*? in (U-[0-9]{4}): \"", on_disk, re.M)
            answered = {j["line"] for j in meeting["judgments"] if j["verdict"] == "answered"} - {j["line"] for j in meeting["judgments"] if j["verdict"] == "open"}
            wrongly = sorted(set(on_list) & answered)
            print("     Lines the written list gives as raising an open question, read back from the file: %s." % (", ".join(on_list) or "none"))
            print("     Of those, judged answered: %d." % len(wrongly))
            if wrongly:
                problems.append("%s: the written list holds a question judged answered (%s)" % (name, ", ".join(wrongly)))
            if sorted(on_list) != sorted(j["line"] for j in opens):
                problems.append("%s: the questions on the written list are not the ones judged open" % name)
            for j in (opens if sound else []):
                found = re.search(r"^#### %s · .*?(?=^#### |^### |^## )" % re.escape(j["id"]), on_disk, re.M | re.S)
                want = "- Owner: %s" % stated(record, j.get("owner"), "name")
                got = re.search(r"^- Owner: .*$", found.group(0), re.M).group(0) if found and re.search(r"^- Owner: ", found.group(0), re.M) else "- Owner: (the line is missing)"
                if got != want:
                    problems.append("%s %s: THE OWNER IN THE WRITTEN LIST IS NOT THE ONE THE LINE STATES. The file says \"%s\". The judgment and the line it cites give \"%s\"" % (name, j["id"], got[9:], want[9:]))
            if sound and (on_disk != render_open(name, meeting, record) or sorting_on_disk != render_sorting(name, meeting, record)):
                problems.append("%s: the list or the sorting file on disk is not what these judgments give. It was edited by hand, or the judgments changed and build was not run" % name)
            print("  4. OWNERS AND DUE POINTS, each with the line that states it:")
            for j in opens:
                print("       %s  owner: %-18s to be asked: %-16s due: %s" % (j["id"], (j.get("owner") or {}).get("name", NOT_STATED), (j.get("to_ask") or {}).get("who", NOT_STATED), (j.get("due") or {}).get("words", NOT_STATED)))
            if sound:
                print("     In the written list, each owner line was read back and compared with what the judgment gives. The judgment's words were looked for in the line of the record it cites.")
                print("     That shows the words are there and who spoke them. That they mean \"I will find out\" is a reading.")
            else:
                print("     NOT COMPARED: the judgments do not hold together, so there is nothing sound to compare the written list with.")
            print("  5. SEPARATE FROM DECISIONS AND WORK ITEMS: the list's items are numbered %s. Items of the decisions file it names, by number only: %s." % (
                ", ".join(j["id"] for j in opens) or "none", ", ".join(sorted({i for j in opens for i, _ in j.get("blocks", [])})) or "none"))
            if re.search(r"^#+ .*\b[DPWNO]-[0-9]{2} ·", on_disk, re.M):
                problems.append("%s: the list has a heading that is a decision or a work item" % name)
        differences, compared = [], 0
        for label, reader in readers:
            count, found, more = compare(name, meeting, record, reader, label, disputes)
            compared += count
            differences += found
            problems += more
        if readers:
            print("  6. THE OTHER READERS (%s), who were given the rules and the record and not this list:" % ", ".join(label for label, _ in readers))
            print("     Compared for each question: the judgment; for an answered one, that the answering lines overlap; for an open one, the owner, who is to be asked,")
            print("     the due point, and whether it is a repeat. NOT compared: the kind of open, and which lines are cited as showing it.")
            print("     These readers are AI assistants of the same make as the one that wrote the list. Their agreeing is weaker than people agreeing.")
            print("     Lines compared, reader by reader: %d. Judged the same: %d. Judged differently: %d." % (compared, compared - len(differences), len(differences)))
            for line, label, mine, theirs, account in differences:
                print("       %s  %s: %s" % (line, label, theirs))
                print("              this list: %s" % mine)
                print("              settled:   %s" % (account or "NOT ACCOUNTED FOR"))
            if decisions is not None:
                print("     Which items of the decisions file wait on each open question is a reading too. Side by side, and nothing is refused on it:")
                for j in opens:
                    print("       %s  this list: %s" % (j["id"], ", ".join(i for i, _ in j.get("blocks", [])) or "none"))
                    for label, reader in readers:
                        theirs = [r for r in (reader.get(name) if isinstance(reader.get(name), list) else []) if isinstance(r, dict) and r.get("line") == j["line"] and r.get("verdict") == "open"]
                        print("             %s: %s" % (label, ", ".join(str(i) for i in theirs[0].get("blocks", [])) if theirs and theirs[0].get("blocks") else "none"))
        if problems:
            failed += problems
            print("  REFUSED:")
            for p in problems:
                print("    - %s" % p)
        else:
            print("  Nothing refused for this meeting.")
        print("")
    print("=" * 78)
    if failed:
        print("RESULT: %d THING%s REFUSED. The list is not to be relied on until each is put right." % (len(failed), "" if len(failed) == 1 else "S"))
        return 1
    print("RESULT: NOTHING REFUSED, in %d meeting%s. Every line cited exists. No question judged answered is on a list." % (len(names), "" if len(names) == 1 else "s"))
    print("That says the lists hold together and say what the judgments say. Whether each judgment is right was read by AI readers, not proved.")
    if not readers:
        print("NO OTHER READER'S JUDGMENTS WERE COMPARED (no --readers, or no reader's file in the folder). Whether each question was answered rests on ONE reading.")
    return 0


def main(argv=None, judged=None, disputes=None):
    parser = argparse.ArgumentParser(description="Write and check the list of questions a meeting left open. Answers none of them.")
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("build")
    sub.add_argument("--meeting", required=True)
    sub = commands.add_parser("check")
    sub.add_argument("--meeting", action="append")
    sub.add_argument("--readers", help="a folder of other readers' judgments, one .json file each")
    args = parser.parse_args(argv)
    if judged is None:
        sys.path.insert(0, HERE)
        import judgments
        judged, disputes = judgments.JUDGED, judgments.DISPUTES
    try:
        return cmd_build(args, judged) if args.command == "build" else cmd_check(args, judged, disputes or {})
    except Refused as no:
        print("REFUSED: %s" % no)
        return 1
    except Exception as surprise:           # anything unforeseen is a refusal in words, never a pass
        print("REFUSED: the program stopped on something it did not foresee (%s). Nothing here is to be relied on." % type(surprise).__name__)
        return 1


if __name__ == "__main__":
    sys.exit(main())
