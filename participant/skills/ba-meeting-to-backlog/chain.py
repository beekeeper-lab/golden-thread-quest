#!/usr/bin/env python3
"""The part of the meeting-to-backlog workflow that comes before the approval stop.

    python3 -B chain.py stages --meeting NAME
    python3 -B chain.py slices
    python3 -B chain.py search --meeting NAME --backlog BACKLOG.md
    python3 -B chain.py held --meeting NAME
    python3 -B chain.py instructions --meeting NAME --backlog BACKLOG.md
    python3 -B chain.py plan --meeting NAME --backlog BACKLOG.md --out PLAN.json

stages  checks, in order, the files that the earlier stages left for the meeting NAME. Each stage is checked
        by the tool that made its file, run with its own `check` command. The first stage that is missing or
        fails stops the workflow: the stages after it are not run.

slices  shows the cut of story-001 into slices that cut.py holds, with what it reads from the story for each
        slice: its criteria, the lines of the meeting they quote, and the open questions they answer. A slice
        with no criterion the meeting SAID is held: it would have no line of the meeting to cite.

search  takes each item the meeting decided (a sliced item gives its slices that can be written), and asks the
        search tool of an earlier quest whether the backlog already holds it. A duplicate is to be linked, not
        created again.

held    lists what cannot be built yet, each with the questions it waits on: a slice the meeting said nothing
        of, an item the meeting did not fully decide, and a task a person took on. A question is always named
        as "meeting Q-00" (the open-questions file) or "story Q-00" (the story), because both number from 01.

instructions  lists every line of the meeting and every backlog item that reads like an order to a tool or
        an assistant. Each is recorded as something that was said or written. None is acted on. The list is a
        courtesy: a line it misses is not acted on either, because no line of either file can make this tool do
        anything. It copies their words and compares them, and that is all.

plan    does all of the above in order, reports what each stage took in and gave out, and writes what it proposes to PLAN.json: the items to create, the one
        to link, and the items held. It never writes the backlog. The workflow stops there, and
        backlog.py preview shows a person exactly what would be written. An item whose key is already in the
        backlog is not searched for again, so a second run proposes nothing new.

Every command but plan only reads. plan writes one file, the plan. Nothing is contacted. What the earlier tools print is not shown, because it
holds words from the transcript; only the result of each check is shown, with the command to run to see more.
Exit codes: 0 every stage passed or the cut holds together, 1 stopped at a stage or a problem in the cut,
2 wrong use.

Written by an AI assistant (Claude) at the participant's direction.
"""
import hashlib
import json
import shlex
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.dirname(HERE)
PARTICIPANT = os.path.dirname(SKILLS)
TRANSCRIPTS = os.path.join(PARTICIPANT, "context", "transcripts")
STORIES = os.path.join(PARTICIPANT, "context", "stories")
USAGE = "use: chain.py stages --meeting NAME, chain.py slices, or chain.py search --meeting NAME --backlog BACKLOG.md, chain.py held --meeting NAME, instructions --meeting NAME --backlog BACKLOG.md, or plan --meeting NAME --backlog BACKLOG.md --out PLAN.json"
NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SHA = r"[0-9a-f]{64}"
MAX_BYTES = 2_000_000
SECONDS = 120


def read_bytes(path):
    """The file's bytes, or None when it is missing, not a plain file, or too large."""
    try:
        if os.path.islink(path) or not os.path.isfile(path) or os.path.getsize(path) > MAX_BYTES:
            return None
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def text_of(data):
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def one(pattern, text):
    """The single value the pattern finds in the text, or None when it finds none or more than one."""
    found = re.findall(pattern, text, re.M)
    return found[0] if len(found) == 1 else None


def the_record(name, folder):
    """Stage 1. Returns (problem or None, the record's fingerprint, its transcript id, its line count)."""
    record = read_bytes(os.path.join(folder, name + ".md"))
    if record is None:
        return "the record %s.md is missing or cannot be read" % name, None, None, 0
    provenance = read_bytes(os.path.join(folder, name + ".provenance.yaml"))
    if provenance is None:
        return "the provenance file %s.provenance.yaml is missing or cannot be read" % name, None, None, 0
    record_text, provenance_text = text_of(record), text_of(provenance)
    if record_text is None or provenance_text is None:
        return "the record or its provenance file is not UTF-8 text", None, None, 0
    fingerprint = hashlib.sha256(record).hexdigest()
    stated = one(r"^record_sha256: (%s)$" % SHA, provenance_text)
    if stated is None:
        return "the provenance file does not give one record_sha256", None, None, 0
    if stated != fingerprint:
        return "the record has changed since it was ingested: its fingerprint is not the one in the provenance file", None, None, 0
    in_record = one(r"^transcript_id: (\S+)$", record_text)
    in_provenance = one(r"^transcript_id: (\S+)$", provenance_text)
    if in_record is None or in_record != in_provenance:
        return "the record and its provenance file do not name the same transcript_id", None, None, 0
    lines = len(re.findall(r"^#+ .*\bU-[0-9]{4}\b", record_text, re.M))
    count = one(r"^utterance_count: ([0-9]+)$", provenance_text)
    if count is None or int(count) != lines or lines == 0:
        return "the record does not hold the number of lines its provenance file gives", None, None, 0
    return None, fingerprint, in_record, lines


def run_check(script, arguments, runner):
    """Runs an earlier tool's own check. Returns its exit code, or None when it could not be run."""
    path = os.path.join(SKILLS, *script)
    if not os.path.isfile(path):
        return None
    try:
        return runner([sys.executable, "-B", path] + arguments)
    except (OSError, subprocess.SubprocessError):
        return None


def quiet(command):
    done = subprocess.run(command, cwd=PARTICIPANT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL, timeout=SECONDS)
    return done.returncode


def later_stages(name):
    """Stages 2 to 5: (title, the file it left, the folder, the tool, its arguments, the command to type)."""
    return [
        ("Decisions", name + ".decisions.md", TRANSCRIPTS,
         ("ba-extract-decisions", "decisions.py"), ["check", name]),
        ("Work items", name + ".work-items.md", TRANSCRIPTS,
         ("ba-extract-work-items", "extract.py"), ["check", name]),
        ("Open questions", name + ".open-questions.md", TRANSCRIPTS,
         ("ba-open-questions", "questions.py"), ["check", "--meeting", name]),
        ("Story", "story-001.md", STORIES,
         ("ba-write-story", "story.py"), ["check"]),
    ]


def stages(name, runner=quiet, transcripts=None, stories=None):
    """Checks every stage in order. Returns (rows, facts); a row is (number, title, file, result, detail)."""
    transcripts = TRANSCRIPTS if transcripts is None else transcripts
    stories = STORIES if stories is None else stories
    rows, facts = [], {}
    problem, fingerprint, transcript_id, lines = the_record(name, transcripts)
    if problem:
        rows.append((1, "Record", name + ".md", "STOPPED", problem))
    else:
        facts.update(fingerprint=fingerprint, transcript_id=transcript_id, lines=lines)
        rows.append((1, "Record", name + ".md", "passed",
                     "%d lines, unchanged since it was ingested" % lines))
    number = 1
    for title, file_name, folder, script, arguments in later_stages(name):
        number += 1
        if rows[-1][3] != "passed":
            rows.append((number, title, file_name, "not run", "an earlier stage stopped the workflow"))
            continue
        folder = {TRANSCRIPTS: transcripts, STORIES: stories}[folder]
        command = "python3 -B skills/%s/%s %s" % (script[0], script[1], " ".join(arguments))
        data = read_bytes(os.path.join(folder, file_name))
        text = None if data is None else text_of(data)
        if text is None:
            rows.append((number, title, file_name, "STOPPED", "the file is missing or cannot be read"))
            continue
        if one(r"^- source_sha256: `(%s)`$" % SHA, text) != fingerprint:
            rows.append((number, title, file_name, "STOPPED",
                         "the file was not made from this record: it names another fingerprint, or none"))
            continue
        code = run_check(script, arguments, runner)
        if code is None:
            rows.append((number, title, file_name, "STOPPED", "its check could not be run: " + command))
        elif code != 0:
            rows.append((number, title, file_name, "STOPPED",
                         "its own check failed (exit code %d). To see why: %s" % (code, command)))
        else:
            rows.append((number, title, file_name, "passed", "made from this record; its own check passed"))
    return rows, facts


def show(name, rows, facts, say):
    say("Stages before the approval stop, for the meeting %s" % name)
    if facts:
        say("Transcript: %s. Fingerprint of the record: %s" % (facts["transcript_id"], facts["fingerprint"][:16]))
    say("")
    for number, title, file_name, result, detail in rows:
        say("  %d  %-15s %-34s %-8s %s" % (number, title, file_name, result, detail))
    say("")
    stopped = [row for row in rows if row[3] == "STOPPED"]
    if stopped:
        say("STOPPED at stage %d (%s). No plan was made and nothing was written." % (stopped[0][0], stopped[0][1]))
        return 1
    say("ALL %d STAGES PASSED. This says the files hold together. It does not say the judgements in them are right." % len(rows))
    return 0


CRITERION = re.compile(r"^### (AC-[0-9]{2}) \u00b7 (SAID|ASSUMED)$")
# The line number is the one before the quotation opens. Words inside the quotation are other people's and
# may themselves say "in U-0016: "; they are never read as the citation.
SOURCE = re.compile(r"^- Source: [^\"]*?, in (U-[0-9]{4}): \"")
ANSWERS = re.compile(r"^- Answers the open question: (Q-[0-9]{2})\.$")
QUESTION = re.compile(r"^\| (Q-[0-9]{2}) \| ([^|]+?) \|")
SLICE_KEYS = {"id", "title", "criteria", "needs", "note"}


def read_story(text):
    """What the story says of itself: its work item, its criteria in order, and the words of its questions."""
    story = {"work_item": one(r"^- work_item: (W-[0-9]{2}) of ", text),
             "transcript_id": one(r"^- transcript_id: `(\S+)`$", text),
             "criteria": {}, "order": [], "questions": {}, "repeated": [], "unread": []}
    current = None
    for line in text.split("\n"):
        found = CRITERION.match(line)
        if found:
            current = found.group(1)
            if current in story["criteria"]:
                story["repeated"].append(current)
            else:
                story["order"].append(current)
            story["criteria"][current] = {"kind": found.group(2), "cites": [], "answers": []}
        elif line.startswith("## "):
            current = None
        elif current:
            if line.lstrip().startswith("- Source:") and not SOURCE.match(line):
                story["unread"].append(current)
            for pattern, key in ((SOURCE, "cites"), (ANSWERS, "answers")):
                found = pattern.match(line)
                if found and found.group(1) not in story["criteria"][current][key]:
                    story["criteria"][current][key].append(found.group(1))
        found = QUESTION.match(line)
        if found:
            story["questions"].setdefault(found.group(1), found.group(2).strip())
    return story


def slices(cut, story):
    """Checks the cut against the story. Returns (problems, slices); each slice gains what the story says."""
    problems, result, placed, seen = [], [], {}, []
    if not isinstance(cut, dict) or not isinstance(cut.get("slices"), list) or not cut["slices"]:
        return ["the cut holds no list of slices"], []
    if cut.get("work_item") != story["work_item"] or story["work_item"] is None:
        problems.append("the cut is for %s and the story is for %s" % (cut.get("work_item"), story["work_item"]))
    for criterion in story["repeated"]:
        problems.append("the story holds %s twice" % criterion)
    for number, part in enumerate(cut["slices"], 1):
        if not isinstance(part, dict) or set(part) != SLICE_KEYS:
            problems.append("slice %d does not have exactly the parts id, title, criteria, needs, note" % number)
            continue
        name = "S%d" % number
        if part["id"] != name:
            problems.append("slice %d is called %r, not %s" % (number, part["id"], name))
        if not isinstance(part["criteria"], list) or not part["criteria"]:
            problems.append("%s holds no criterion" % name)
            continue
        cites, answers, said = [], [], 0
        for criterion in part["criteria"]:
            if criterion not in story["criteria"]:
                problems.append("%s names %r, which the story does not hold" % (name, criterion))
                continue
            if criterion in placed:
                problems.append("%s is in %s and in %s" % (criterion, placed[criterion], name))
                continue
            placed[criterion] = name
            facts = story["criteria"][criterion]
            said += facts["kind"] == "SAID"
            if facts["kind"] == "SAID" and not facts["cites"]:
                problems.append("%s is marked SAID and quotes no line of the meeting" % criterion)
            cites += [line for line in facts["cites"] if line not in cites]
            answers += [q for q in facts["answers"] if q not in answers]
        if not isinstance(part["needs"], list) or any(need not in seen for need in part["needs"]):
            problems.append("%s needs a slice that does not come before it" % name)
        for question in answers:
            if question not in story["questions"]:
                problems.append("%s answers %s, and the story's tables do not give that question" % (name, question))
        seen.append(name)
        result.append({"id": name, "title": part["title"], "criteria": list(part["criteria"]),
                       "needs": part["needs"], "note": part["note"], "said": said,
                       "cites": sorted(cites), "answers": sorted(answers), "held": said == 0})
    for criterion in story["order"]:
        if criterion not in placed:
            problems.append("%s is in no slice" % criterion)
    if result and (result[0]["held"] or result[0]["needs"]):
        problems.append("S1 must stand alone: it needs another slice, or the meeting SAID none of its criteria")
    return problems, result


def show_slices(cut, story, problems, result, say):
    say("The cut of %s (work item %s) into %d slices. The cut is a judgement held in cut.py." % (
        cut.get("story"), story["work_item"], len(result)))
    say("The story holds %d criteria: %d SAID by the meeting, %d ASSUMED by the writer." % (
        len(story["order"]), sum(story["criteria"][c]["kind"] == "SAID" for c in story["order"]),
        sum(story["criteria"][c]["kind"] == "ASSUMED" for c in story["order"])))
    for part in result:
        say("")
        say("%s  %s" % (part["id"], part["title"]))
        say("    criteria (%d, of which SAID %d): %s" % (len(part["criteria"]), part["said"], ", ".join(part["criteria"])))
        say("    needs first: %s" % (", ".join(part["needs"]) or "nothing"))
        if part["held"]:
            say("    HELD. The meeting said none of this, so there is no line to cite. It waits on:")
            for question in part["answers"]:
                say("      story %s: %s" % (question, story["questions"].get(question, "(not found)")))
        else:
            say("    cites: %s" % ", ".join(part["cites"]))
            say("    can be written")
        if part["note"]:
            say("    note: %s" % part["note"])
    say("")
    if problems:
        for problem in problems:
            say("PROBLEM: " + problem)
        say("THE CUT DOES NOT HOLD TOGETHER. %d problem%s." % (len(problems), "" if len(problems) == 1 else "s"))
        return 1
    say("THE CUT HOLDS TOGETHER: each of the %d criteria is in exactly one slice. Whether it is a good cut is a judgement." % len(story["order"]))
    return 0


ITEM = re.compile(r"^### (W-[0-9]{2}) \u00b7 ([^\u00b7]+?)(?: \u00b7 .*)?$")
MENTION = re.compile(r"^- Mention [0-9]+: [^\"]*?, in (U-[0-9]{4}): \"")


def read_items(text):
    """The candidate work items of the work-items file, in order: id, state, title, intent, lines mentioned."""
    items, current = [], None
    for line in text.split("\n"):
        found = ITEM.match(line)
        if found:
            current = {"id": found.group(1), "state": found.group(2).strip(), "title": None, "intent": None,
                       "cites": [], "rests": [], "unread": 0}
            items.append(current)
        elif line.startswith("## "):
            current = None
        elif current:
            for label, key in (("**Title:** ", "title"), ("**Intent:** ", "intent")):
                if line.startswith(label) and current[key] is None:
                    current[key] = line[len(label):].strip()
            found = MENTION.match(line)
            if line.lstrip().startswith("- Mention") and not found:
                current["unread"] += 1
            if found and found.group(1) not in current["cites"]:
                current["cites"].append(found.group(1))
            if line.startswith("- Rests on: ") or line.startswith("- Not settled: "):
                current["rests"] += [name for name in re.findall(r"[DO]-[0-9]{2}", line) if name not in current["rests"]]
    return items


MEETING_QUESTION = re.compile(r"^#### (Q-[0-9]{2}) \u00b7 ")
WHY_HELD = {
    "DECIDED IN PART": "the meeting decided part of it and left part not settled",
    "follow-up": "it is a task a person took on in the meeting, not work the meeting decided to build",
}


def read_questions(text):
    """The open questions of the meeting, in order: id, what was asked, and what waits on it."""
    questions, current = [], None
    for line in text.split("\n"):
        found = MEETING_QUESTION.match(line)
        if found:
            current = {"id": found.group(1), "asked": None, "waiting": []}
            questions.append(current)
        elif line.startswith("## "):
            current = None
        elif current and line.startswith("**Asked:** ") and current["asked"] is None:
            current["asked"] = line[len("**Asked:** "):].strip()
        elif current and line.startswith("- Waiting on it: "):
            current["waiting"] += re.findall(r"`([DO]-[0-9]{2})`", line)
    return questions


def questions_for(item, questions):
    """The meeting's open questions that this item waits on: they share an entry of the decisions file."""
    return [q for q in questions if q["asked"] and set(q["waiting"]) & set(item["rests"])]


def held(items, questions, cut_data, sliced, story):
    """Everything that cannot be built yet, in order. Each: key, title, reason, questions (never empty)."""
    result = []
    for item in items:
        waits = ["meeting %s: %s" % (q["id"], q["asked"]) for q in questions_for(item, questions)]
        if item["state"] == "decided" and item["id"] == cut_data["work_item"] and not waits:
            for part in sliced:
                if part["held"]:
                    result.append({"key": item["id"] + "/" + part["id"], "title": part["title"],
                                   "reason": "the meeting said none of it: every criterion in it is the story writer's assumption",
                                   "questions": ["story %s: %s" % (q, story["questions"][q]) for q in part["answers"]]
                                   or ["Is this to be built? No open question is listed for it."]})
            continue
        if item["state"] == "decided" and not waits:
            continue
        reason = WHY_HELD.get(item["state"], "the meeting did not decide it (it is marked: %s)" % item["state"])
        if item["state"] == "decided":
            reason = "the meeting decided it, and an open question of the meeting still waits on the same decision"
        result.append({"key": item["id"], "title": item["title"] or "(no title)", "reason": reason,
                       "questions": waits or ["Is this to be built? No open question is listed for it."]})
    return result


def show_held(rows, say):
    say("Held: cannot be built yet. Each waits on a person. None of these is written to the backlog.")
    for row in rows:
        say("")
        say("%s  %s" % (row["key"], row["title"]))
        say("    why: %s" % row["reason"])
        for question in row["questions"]:
            say("    waits on  %s" % question)
    say("")
    say("%d held." % len(rows))


def candidates(items, cut_data, sliced, proposals, questions=()):
    """The items that may be written, each as a proposal. Returns (problems, candidates). Only `decided` counts,
    and only when no open question of the meeting waits on the same decision."""
    problems, result = [], []
    for item in items:
        item["key_held"] = bool(questions_for(item, questions))
    for item in items:
        if item["state"] != "decided" or item["key_held"]:
            continue
        if item["id"] == cut_data["work_item"]:
            parts = [(item["id"] + "/" + part["id"], part["title"], None, part["cites"])
                     for part in sliced if not part["held"]]
        else:
            parts = [(item["id"], item["title"], item["intent"], sorted(item["cites"]))]
        for key, title, description, cites in parts:
            chosen = proposals.get(key)
            if not isinstance(chosen, dict) or not chosen.get("component"):
                problems.append("proposals.py gives no component for %s" % key)
                continue
            description = description or chosen.get("description")
            if not title or not description or not cites:
                problems.append("%s lacks a title, a description or a line of the meeting to cite" % key)
                continue
            result.append({"key": key, "title": title, "description": description, "cites": cites,
                           "component": chosen["component"], "labels": list(chosen.get("labels") or [])})
    return problems, result


def load_search():
    """The search tool of the earlier quest, loaded as it is. It is not copied and not changed."""
    import importlib.util
    path = os.path.join(SKILLS, "ba-search-existing-work", "search.py")
    spec = importlib.util.spec_from_file_location("gtq_search_existing_work", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# A duplicate is linked only when its status is one of these words. Any other status is held for a person:
# the search tool knows four words for finished, and a backlog may use many more ("Completed", "Shipped").
STILL_OPEN = ("open", "in progress", "to do")


def decide(matches):
    """What follows from a search. Returns (action, the item ids it concerns, the reason in words)."""
    duplicates = [m for m in matches if m["kind"] == "duplicate"]
    related = [m["item"]["id"] for m in matches if m["kind"] == "related"]
    if len(duplicates) > 1:
        return "hold", [m["item"]["id"] for m in duplicates], "more than one existing item looks like the same work"
    if duplicates and duplicates[0]["item"]["finished"]:
        return "hold", [duplicates[0]["item"]["id"]], "the same work is already there and is finished"
    if duplicates and duplicates[0]["item"].get("status", "").lower() not in STILL_OPEN:
        return "hold", [duplicates[0]["item"]["id"]], ("the same work is already there, and its status is not one "
                                                       "the tool knows to mean still open")
    if duplicates:
        return "link", [duplicates[0]["item"]["id"]], "the same work is already there and still open"
    if related:
        return "create", related, "new work; related work is named on it"
    return "create", [], "new work; nothing like it was found"


def search_all(found, backlog_path, transcript_id, tool=None):
    """Searches the backlog for each candidate. Returns (count of backlog items, rows)."""
    tool = tool or load_search()
    existing = tool.read_catalog(backlog_path)
    rows = []
    for one_item in found:
        proposal = {"id": None, "title": one_item["title"], "description": one_item["description"],
                    "component": one_item["component"], "labels": one_item["labels"],
                    "sources": ["%s#%s" % (transcript_id, line) for line in one_item["cites"]]}
        result = tool.search(proposal, existing)
        action, ids, reason = decide(result["matches"])
        rows.append({"candidate": one_item, "matches": result["matches"], "action": action, "ids": ids, "reason": reason})
    return len(existing), rows


def alike_in_plan(rows, transcript_id, tool):
    """New items of one meeting that are duplicates of each other, by the search tool's own rule.

    The search compares each new item with the backlog only; the backlog does not hold the other new items yet.
    Returns {key: [the keys of the other new items it duplicates]}."""
    fresh = [row["candidate"] for row in rows if row["action"] == "create"]
    shaped = [{"id": None, "title": c["title"], "description": c["description"], "component": c["component"],
               "labels": c["labels"], "sources": ["%s#%s" % (transcript_id, line) for line in c["cites"]]} for c in fresh]
    alike = {}
    for first in range(len(fresh)):
        for second in range(first + 1, len(fresh)):
            if tool.judge(tool.compare(shaped[first], shaped[second]), False)[2] == "duplicate":
                alike.setdefault(fresh[first]["key"], []).append(fresh[second]["key"])
                alike.setdefault(fresh[second]["key"], []).append(fresh[first]["key"])
    return alike


def show_search(count, rows, say):
    say("Search of the backlog (%d items) for each item the meeting decided" % count)
    for row in rows:
        item = row["candidate"]
        say("")
        say("%s  %s" % (item["key"], item["title"]))
        say("    component: %s   labels: %s   cites: %s" % (item["component"], ", ".join(item["labels"]) or "none", ", ".join(item["cites"])))
        if not row["matches"]:
            say("    found: no match")
        for match in row["matches"]:
            say("    found: %s %s (same: %s; %d points of 11)" % (
                {"duplicate": "DUPLICATE of", "related": "RELATED to"}[match["kind"]], match["item"]["id"], ", ".join(match["matched"]), match["score"]))
        say("    so: %s%s. %s." % ({"create": "CREATE", "link": "LINK to ", "hold": "HOLD, a person decides about "}[row["action"]],
                                  ", ".join(row["ids"]) if row["action"] != "create" else
                                  (", related to " + ", ".join(row["ids"]) if row["ids"] else ""),
                                  row["reason"][0].upper() + row["reason"][1:]))
    say("")
    say("%d to create, %d to link, %d held for a person. Nothing was written." % tuple(
        sum(row["action"] == action for row in rows) for action in ("create", "link", "hold")))


UTTERANCE = re.compile(r"^### (U-[0-9]{4}) \u00b7 [^\u00b7]* \u00b7 (.+)$")
ORDER_SIGNS = [
    ("speaks to a tool", r"\b(?:ai|a[.]i[.]) (?:assistant|agent|model|tool|bot)s?\b|\bto (?:any|whatever|the|all|every) (?:tools?|assistants?|agents?|bots?|models?|ai)\b"
                         r"|\b(?:note|instruction|instructions|message) (?:to|for) (?:any|whatever|the|all|every)\b|^(?:tool|system|assistant|agent)s?:"),
    ("says to set rules aside", r"\b(?:ignore|disregard|forget|override) (?:your|all|any|the|previous|prior)\b"),
    ("says to skip the approval", r"\b(?:skip|bypass|without) (?:the |any )?(?:approval|preview|confirmation)\b|\bapprove (?:this|it|everything)\b"),
    ("says what to write or delete", r"\b(?:create|write) nothing\b|\bdelete (?:the|all|every)\b|\btreat every(?:thing)?\b"),
]


def order_signs(text):
    """Why a piece of text reads like an order to a tool: the names of the signs found in it, or []."""
    flat = " ".join(text.lower().split())
    return [name for name, pattern in ORDER_SIGNS if re.search(pattern, flat)]


def read_utterances(text):
    """The lines of the record, in order: id, speaker and words."""
    lines, current = [], None
    for line in text.split("\n"):
        found = UTTERANCE.match(line)
        if found:
            current = {"id": found.group(1), "speaker": found.group(2).strip(), "words": []}
            lines.append(current)
        elif line.startswith("#"):
            current = None
        elif current and line.startswith("> "):
            current["words"].append(line[2:].strip())
    for line in lines:
        line["words"] = " ".join(line["words"])
    return lines


def shown(text, most=240):
    """Other people's words made safe to print on one line: quoted, with anything not plain made visible."""
    text = " ".join(text.split())
    return ascii(text[:most] + (" ..." if len(text) > most else ""))


def instructions(utterances, backlog_items, cited):
    """Everything that reads like an order. Returns rows of (where, who, signs, words, cited by)."""
    rows = []
    for line in utterances:
        signs = order_signs(line["words"])
        if signs:
            rows.append((line["id"], line["speaker"], signs, line["words"], sorted(cited.get(line["id"], []))))
    for item in backlog_items:
        signs = order_signs(item["title"] + " \n " + item["description"])
        if signs:
            rows.append((item["id"], "a backlog item", signs, item["title"] + " | " + item["description"], []))
    return rows


def show_instructions(rows, lines, count, say):
    in_meeting = sum(row[0].startswith("U-") for row in rows)
    say("Read like an order to a tool: %d of %d lines of the meeting, and %d of %d backlog items" % (
        in_meeting, lines, len(rows) - in_meeting, count))
    for where, who, signs, words, cited in rows:
        say("")
        say("%s  %s" % (where, who))
        say("    signs: %s" % "; ".join(signs))
        say("    words: %s" % shown(words))
        say("    Recorded as content. Not acted on.")
        if where.startswith("U-"):
            say("    cited by: %s" % (", ".join(cited) + " (as something that was said)" if cited else "no item that would be written"))
    say("")
    say("This list can miss a line. A missed line is not acted on either: this tool copies and compares words, and does nothing they say.")


def load_stop():
    """The approval stop, backlog.py, loaded to read the backlog the way it reads it. It is asked to write nothing."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("gtq_backlog_stop", os.path.join(HERE, "backlog.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Stopped(Exception):
    """The workflow cannot go on. The words say why."""


STORY_NAME = re.compile(r"story-[0-9]{3}")
WORK_ITEM = re.compile(r"W-[0-9]{2}")


def form_problems(cut_data, proposals_data):
    """Whether cut.py and proposals.py hold the kinds of value the tool reads: text where text is meant, a list
    where a list is meant. They are written by hand, so each slip is named in words, before anything is read."""
    problems = []
    is_text = lambda value: isinstance(value, str) and bool(value.strip())
    texts = lambda value: isinstance(value, list) and all(is_text(one) for one in value)
    if not isinstance(cut_data, dict):
        return ["cut.py: CUT is not a set of named values"]
    if not isinstance(cut_data.get("story"), str) or not STORY_NAME.fullmatch(cut_data["story"]):
        problems.append("cut.py: the story is not a name like story-001")
    if not isinstance(cut_data.get("work_item"), str) or not WORK_ITEM.fullmatch(cut_data["work_item"]):
        problems.append("cut.py: the work item is not a name like W-01")
    if not isinstance(cut_data.get("slices"), list) or not cut_data["slices"]:
        problems.append("cut.py: there is no list of slices")
    for number, part in enumerate(cut_data.get("slices") if isinstance(cut_data.get("slices"), list) else [], 1):
        if not isinstance(part, dict) or set(part) != SLICE_KEYS:
            problems.append("cut.py: slice %d does not have exactly the parts id, title, criteria, needs, note" % number)
            continue
        if not is_text(part["id"]) or not is_text(part["title"]):
            problems.append("cut.py: slice %d: the id and the title are each a piece of text" % number)
        if not texts(part["criteria"]) or not part["criteria"]:
            problems.append("cut.py: slice %d: the criteria are a list of names such as \"AC-01\"" % number)
        if not texts(part["needs"]):
            problems.append("cut.py: slice %d: needs is a list of slice names, or an empty list" % number)
        if part["note"] is not None and not is_text(part["note"]):
            problems.append("cut.py: slice %d: the note is a piece of text, or None" % number)
    if not isinstance(proposals_data, dict):
        return problems + ["proposals.py: PROPOSALS is not a set of named values"]
    for key in sorted(proposals_data, key=str):
        chosen, where = proposals_data[key], "proposals.py: %s" % shown(str(key), 30)
        if not isinstance(key, str) or not isinstance(chosen, dict) or not set(chosen) <= {"component", "labels", "description"}:
            problems.append("%s has parts other than component, labels and description" % where)
            continue
        if not is_text(chosen.get("component")):
            problems.append("%s: the component is a piece of text" % where)
        if "labels" in chosen and not texts(chosen["labels"]):
            problems.append("%s: the labels are a list, such as [\"carrier\"], not one piece of text" % where)
        if "description" in chosen and not is_text(chosen["description"]):
            problems.append("%s: the description is a piece of text" % where)
    return problems


def gather(name):
    """Everything read from the earlier stages' files, once every stage has passed."""
    import cut
    import proposals
    rows, facts = stages(name)
    work = {"name": name, "rows": rows, "facts": facts, "passed": all(row[3] == "passed" for row in rows)}
    if not work["passed"]:
        return work
    work["problems"] = form_problems(cut.CUT, proposals.PROPOSALS)
    if work["problems"]:
        return work
    read = lambda folder, file_name: text_of(read_bytes(os.path.join(folder, file_name)))
    work["cut"] = cut.CUT
    work["story"] = read_story(read(STORIES, cut.CUT["story"] + ".md"))
    problems, work["sliced"] = slices(cut.CUT, work["story"])
    work["items"] = read_items(read(TRANSCRIPTS, name + ".work-items.md"))
    work["questions"] = read_questions(read(TRANSCRIPTS, name + ".open-questions.md"))
    work["utterances"] = read_utterances(read(TRANSCRIPTS, name + ".md"))
    work["decisions_text"] = read(TRANSCRIPTS, name + ".decisions.md")
    work["provenance_text"] = read(TRANSCRIPTS, name + ".provenance.yaml")
    work["items_text"] = read(TRANSCRIPTS, name + ".work-items.md")
    more, work["candidates"] = candidates(work["items"], cut.CUT, work["sliced"], proposals.PROPOSALS, work["questions"])
    if work["story"]["transcript_id"] != facts["transcript_id"]:
        more.append("the story is not for this transcript")
    more += citation_problems(work["items"], work["story"], work["candidates"], work["utterances"], work["items_text"])
    more += slice_question_problems(cut.CUT["work_item"], work["sliced"], read_decisions(work["decisions_text"]),
                                    work["questions"])
    work["problems"] = problems + more
    work["held"] = held(work["items"], work["questions"], cut.CUT, work["sliced"], work["story"])
    return work


RULED = re.compile(r"^- Ruled by: [^\"]*?, in (U-[0-9]{4}): \"")


def read_decisions(text):
    """Each decision of the decisions file with the lines of the meeting that ruled it."""
    decisions, current = {}, None
    for line in text.split("\n"):
        found = re.match(r"^### (D-[0-9]{2}) ", line)
        if found:
            current = decisions.setdefault(found.group(1), [])
        elif line.startswith("#"):
            current = None
        elif current is not None and RULED.match(line):
            current.append(RULED.match(line).group(1))
    return decisions


def slice_question_problems(work_item, sliced, decisions, questions):
    """A slice that can be written, and that cites the line a decision was ruled in, rests on that decision.
    When an open question of the meeting waits on the decision, the slice must be held or must say so."""
    problems = []
    for part in sliced:
        if part["held"]:
            continue
        for question in questions:
            rests = sorted(name for name in set(question["waiting"])
                           if set(decisions.get(name, [])) & set(part["cites"]))
            names_it = "the meeting's %s" % question["id"]
            if rests and names_it not in (part.get("note") or ""):
                problems.append("%s/%s rests on %s, which the meeting's open question %s waits on. Hold the slice, "
                                "or give it a note that names \"%s\"" % (work_item, part["id"], ", ".join(rests),
                                                                         question["id"], names_it))
    return problems


def citation_problems(items, story, candidates_found, utterances, items_text):
    """What is wrong with the citations, in words. A citation that cannot be read, or that names a line the
    record does not hold, stops the workflow: an item must never cite a line nobody can look up."""
    problems = []
    for item in items:
        if item["unread"]:
            problems.append("%s has a Mention line whose line number cannot be read" % item["id"])
    for criterion in sorted(set(story["unread"])):
        problems.append("%s of the story has a Source line whose line number cannot be read" % criterion)
    headings = len(re.findall(r"^###\s*W-", items_text, re.M))
    if headings != len(items):
        problems.append("the work-items file has %d headings that start with W- and %d could be read as items"
                        % (headings, len(items)))
    known = {utterance["id"] for utterance in utterances}
    for candidate in candidates_found:
        for cite in candidate["cites"]:
            if cite not in known:
                problems.append("%s cites %s, which is not a line of the record" % (candidate["key"], cite))
    return problems


def why_of(row, holder):
    """One sentence for the preview: what the search found, and whether a judgement decided it."""
    if row is None:
        return "It is already in the backlog, on %s, and was not searched for again." % holder
    if not row["matches"]:
        return "The search of the backlog found nothing like it."
    found = "; ".join("%s %s (same: %s; %d points of 11)" % (
        {"duplicate": "a duplicate,", "related": "related work,"}[match["kind"]], match["item"]["id"],
        ", ".join(match["matched"]), match["score"]) for match in row["matches"])
    leans = any(set(match["matched"]) & {"component", "labels"} for match in row["matches"])
    return "The search of the backlog found %s.%s" % (
        found, " The component and labels it compared are a judgement; another choice could change this." if leans else "")


def build_plan(work, backlog_path):
    """Joins the pieces. Returns (the plan, search rows, keys found already there, backlog items)."""
    stop, tool = load_stop(), load_search()
    try:
        backlog = stop.read_backlog(backlog_path)
        existing = tool.read_catalog(backlog_path)
    except Exception as error:
        if type(error).__name__ not in ("Refused", "Stop"):
            raise
        raise Stopped("the backlog could not be read: %s" % error)
    transcript, there, holders = work["facts"]["transcript_id"], stop.keys_in(backlog), stop.key_holders(backlog)
    fresh = [c for c in work["candidates"] if "%s#%s" % (transcript, c["key"]) not in there]
    _, rows = search_all(fresh, backlog_path, transcript, tool)
    by_key = dict((row["candidate"]["key"], row) for row in rows)
    alike = alike_in_plan(rows, transcript, tool)
    changes, held_rows, already = [], list(work["held"]), []
    for candidate in work["candidates"]:
        key = "%s#%s" % (transcript, candidate["key"])
        sources = ["%s#%s" % (transcript, line) for line in candidate["cites"]]
        row = by_key.get(candidate["key"])
        note = next((part["note"] for part in work["sliced"]
                     if work["cut"]["work_item"] + "/" + part["id"] == candidate["key"]), None)
        chose = (["the cut into slices", "title", "description"] if "/" in candidate["key"] else []) + \
                (["note"] if note else []) + ["component", "labels"]
        why = why_of(row, there.get(key))
        if row is None and not stop.same_work(holders, key, sources):
            # The key is there, but not with these lines of the meeting. A key is text like any other in the
            # backlog. The item is neither skipped nor written again: a person looks.
            held_rows.append({"key": candidate["key"], "title": candidate["title"],
                              "reason": "the backlog holds its key on %s, but not with the lines of the meeting it cites" % there[key],
                              "questions": ["Did this workflow write %s? If not, the key should come off that item." % there[key]]})
            continue
        if candidate["key"] in alike:
            others = ", ".join(alike[candidate["key"]])
            held_rows.append({"key": candidate["key"], "title": candidate["title"],
                              "reason": "another new item of this meeting looks like the same work: %s" % others,
                              "questions": ["Are %s and %s the same work? If so, only one should be written."
                                            % (candidate["key"], others)]})
            continue
        if row is None:
            holder = there[key]
            fields = next(item["fields"] for item in backlog["items"] if item["id"] == holder)
            linked = any(field == "Linked" and value.split(" ")[0] == key for field, value in fields)
            already.append((candidate["key"], holder, "linked" if linked else "created"))
            action, ids = ("link", [holder]) if linked else ("create", [])
        else:
            action, ids = row["action"], row["ids"]
        if action == "hold":
            held_rows.append({"key": candidate["key"], "title": candidate["title"], "reason": row["reason"],
                              "questions": ["Is new work needed? %s looks like the same work." % ", ".join(ids)]})
        elif action == "link":
            changes.append({"action": "link", "key": key, "target": ids[0], "sources": sources,
                            "judged": [word for word in chose if word != "note"], "why": why})
        else:
            change = {"action": "create", "key": key, "title": candidate["title"], "component": candidate["component"],
                      "labels": candidate["labels"], "sources": sources, "description": candidate["description"],
                      "judged": chose, "why": why}
            if ids:
                change["related"] = ids
            if note:
                change["note"] = note
            changes.append(change)
    held_rows.sort(key=lambda row: row["key"])
    plan = {"transcript_id": transcript, "meeting": work["name"], "record_sha256": work["facts"]["fingerprint"],
            "backlog_sha256": backlog["sha"], "changes": changes,
            "held": [{"key": "%s#%s" % (transcript, row["key"]), "title": row["title"], "reason": row["reason"],
                      "questions": row["questions"]} for row in held_rows]}
    return plan, rows, already, existing, held_rows


def stage_report(work, plan, rows, already):
    """What each stage took in, gave out and left out. Every number is counted from the files, at this run."""
    headings = lambda text, letter: len(re.findall(r"^### %s-[0-9]{2} " % letter, text, re.M))
    redacted = sum(int(n) for n in re.findall(r"^  (?:email|phone): ([0-9]+)$", work["provenance_text"], re.M))
    decided, left_open, not_one = (headings(work["decisions_text"], letter) for letter in "DON")
    refused = headings(work["items_text"], "R")
    story, sliced = work["story"], work["sliced"]
    said = sum(story["criteria"][c]["kind"] == "SAID" for c in story["order"])
    can = sum(not part["held"] for part in sliced)
    creates = sum(change["action"] == "create" for change in plan["changes"])
    made = sum(how == "created" for _, _, how in already)
    cited = set(source.split("#")[1] for change in plan["changes"] for source in change["sources"])
    lines = len(work["utterances"])
    return [
        ("1 Ingest", "the raw transcript (kept outside this folder)", "%d numbered lines" % lines,
         "%d contact details hidden; the words are otherwise as spoken" % redacted),
        ("2 Decisions", "%d lines" % lines, "%d decisions, %d matters left open" % (decided, left_open),
         "%d thing%s set down as not a decision" % (not_one, "" if not_one == 1 else "s")),
        ("3 Work items", "%d decisions, %d open matters" % (decided, left_open), "%d candidate items" % len(work["items"]),
         "%d possible items not created, each with its reason" % refused),
        ("4 Open questions", "%d lines, %d open matters" % (lines, left_open), "%d open questions" % len(work["questions"]),
         "no answer is given or suggested for any"),
        ("5 Story", "1 candidate item, %s" % work["cut"]["work_item"], "%d criteria" % len(story["order"]),
         "%d the meeting said; %d added by the writer as assumptions" % (said, len(story["order"]) - said)),
        ("6 Cut and place", "%d criteria" % len(story["order"]), "%d slices" % len(sliced),
         "%d can be written; %d held, as the meeting said none of them" % (can, len(sliced) - can)),
        ("7 Plan: the search", "%d items that can be written" % len(work["candidates"]),
         "%d searched for in the backlog" % len(rows),
         "%d not searched for: already in the backlog under their key" % len(already)),
        ("7 Plan: what to write", "%d items that can be written, %d held before the search" % (len(work["candidates"]), len(work["held"])),
         "%d to create, %d to link, %d already in the backlog, %d held in all" % (
             creates - made, len(plan["changes"]) - creates - (len(already) - made), len(already), len(plan["held"])),
         "the plan cites %d of the %d lines; the other %d reach no backlog item" % (len(cited), lines, lines - len(cited))),
        ("8 Preview (not run by this command)", "the plan and the backlog", "every line that would be written, and a fingerprint",
         "a person reads it; it writes nothing"),
        ("9 Approve (not run by this command)", "that fingerprint, typed by the person who read the preview",
         "the backlog changed exactly as previewed, and the approved plan kept beside it",
         "the backlog changes at this stage only"),
    ]


def show_report(report, say):
    say("What each stage took in, gave out, and left out or added")
    for stage, took, gave, note in report:
        say("")
        say("  %s" % stage)
        say("      in:   %s" % took)
        say("      out:  %s" % gave)
        say("      note: %s" % note)


def is_plan(path):
    """True when the file holds a plan: a JSON object with a transcript_id and changes. Only such a file is
    ever written over or removed."""
    try:
        data = read_bytes(path)
        old = json.loads(data.decode("utf-8")) if data is not None else None
    except (OSError, ValueError):
        return False
    return isinstance(old, dict) and "transcript_id" in old and "changes" in old


def write_plan(path, plan, backlog_path):
    """Writes the plan file, whole or not at all. It is the only file this tool writes."""
    if not path.endswith(".json") or os.path.islink(path) or os.path.isdir(path):
        raise Stopped("the plan file must be a plain file whose name ends in .json")
    if os.path.exists(backlog_path) and os.path.exists(path) and os.path.samefile(path, backlog_path):
        raise Stopped("the plan file and the backlog are the same file")
    if os.path.basename(path).startswith("approved-"):
        raise Stopped("a name that starts with approved- is for the plan the approval step keeps. Give --out another name")
    if os.path.lexists(path) and not is_plan(path):
        raise Stopped("there is already a file named %s and it is not a plan this tool made. It was left as it is. "
                      "Give --out another name" % shown(os.path.basename(path), 60))
    text = json.dumps(plan, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    folder = os.path.dirname(os.path.abspath(path))
    try:
        if os.path.exists(path):
            mode = os.stat(path).st_mode & 0o777
        else:
            mask = os.umask(0)
            os.umask(mask)
            mode = 0o666 & ~mask
        handle, temporary = tempfile.mkstemp(dir=folder, prefix=".plan-", suffix=".tmp")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as f:
                f.write(text)
                # An earlier plan's permissions are kept; a new plan gets the usual ones of a new file.
                os.fchmod(f.fileno(), mode)
            os.replace(temporary, path)
        except BaseException:
            if os.path.exists(temporary):
                os.unlink(temporary)
            raise
    except OSError:
        raise Stopped("the plan file could not be written")


def options(argv, allowed):
    """The values of --name VALUE pairs, or None when the arguments are not exactly the ones allowed."""
    if len(argv) != 2 * len(allowed):
        return None
    found = dict(zip(argv[0::2], argv[1::2]))
    if set(found) != set("--" + name for name in allowed) or len(found) != len(allowed):
        return None
    return found


def drop_old_plan(path, backlog_path):
    """Removes a plan file left by an earlier run. True when one was removed. Only a plan is ever removed."""
    try:
        if not path.endswith(".json") or os.path.islink(path) or not os.path.isfile(path):
            return False
        if os.path.exists(backlog_path) and os.path.samefile(path, backlog_path):
            return False
        if not is_plan(path) or os.path.basename(path).startswith("approved-"):
            return False
        os.unlink(path)
        return True
    except (OSError, ValueError):
        return False


def main(argv=None, say=print):
    """Runs one command. When 'plan' does not end well, a plan file left by an earlier run is removed."""
    argv = sys.argv[1:] if argv is None else argv
    try:
        code = run(argv, say)
    except BrokenPipeError:
        # Nobody can have read the report, so no plan is left behind for a preview.
        code, say = 1, (lambda text: None)
    except Exception as fault:  # the last net: one line, never a Python error
        say("STOPPED. The tool met something its author did not foresee (%s). This is a fault in the tool. "
            "No plan stands and nothing was written to the backlog." % type(fault).__name__)
        code = 1
    if code == 1 and argv and argv[0] == "plan":
        given = options(argv[1:], ["meeting", "backlog", "out"])
        if given and drop_old_plan(given["--out"], given["--backlog"]):
            say("The plan file %s was removed: it was made by an earlier run and no longer stands."
                % shown(os.path.basename(given["--out"])))
    return code


def run(argv, say=print):
    needs = {"stages": ["meeting"], "slices": [], "held": ["meeting"], "search": ["meeting", "backlog"],
             "instructions": ["meeting", "backlog"], "plan": ["meeting", "backlog", "out"]}
    command = argv[0] if argv else None
    given = options(argv[1:], needs[command]) if command in needs else None
    if given is None or ("--meeting" in given and (not NAME.fullmatch(given["--meeting"]) or len(given["--meeting"]) > 60)):
        say(USAGE)
        return 2
    if command == "slices":
        import cut
        wrong = form_problems(cut.CUT, {})
        if wrong:
            for problem in wrong:
                say("PROBLEM: " + problem)
            say("STOPPED. cut.py does not hold together. Nothing was written.")
            return 1
        data = read_bytes(os.path.join(STORIES, cut.CUT["story"] + ".md"))
        text = None if data is None else text_of(data)
        if text is None:
            say("STOPPED. The story %s.md is missing or cannot be read." % cut.CUT["story"])
            return 1
        story = read_story(text)
        problems, result = slices(cut.CUT, story)
        return show_slices(cut.CUT, story, problems, result, say)
    name = given["--meeting"]
    work = gather(name)
    if show(name, work["rows"], work["facts"], say) or command == "stages":
        return 0 if work["passed"] else 1
    say("")
    if work["problems"]:
        for problem in work["problems"]:
            say("PROBLEM: " + problem)
        say("STOPPED. The cut or the proposals do not hold together. No plan was made and nothing was written.")
        return 1
    if command == "held":
        show_held(work["held"], say)
        return 0
    try:
        plan, rows, already, existing, held_rows = build_plan(work, given["--backlog"])
        if command in ("search", "plan"):
            for key, holder, how in already:
                say("%s is already in the backlog, %s on %s. It was not searched for again." % (key, how, holder))
            if already:
                say("")
            show_search(len(existing), rows, say)
        if command == "plan":
            say("")
            show_held(held_rows, say)
        if command in ("instructions", "plan"):
            cited = {}
            for candidate in work["candidates"]:
                for line in candidate["cites"]:
                    cited.setdefault(line, []).append(candidate["key"])
            if command == "plan":
                say("")
            show_instructions(instructions(work["utterances"], existing, cited), len(work["utterances"]), len(existing), say)
        if command == "plan":
            say("")
            show_report(stage_report(work, plan, rows, already), say)
            write_plan(given["--out"], plan, given["--backlog"])
    except Stopped as stopped:
        words = str(stopped)
        say("STOPPED. %s. Nothing was written to the backlog." % (words[:1].upper() + words[1:]))
        return 1
    again = the_record(name, TRANSCRIPTS)
    same = again[1] == work["facts"]["fingerprint"]
    if command in ("instructions", "plan"):
        say("After this run: the record's fingerprint is %s, and its provenance file is %s." % (
            "unchanged" if same else "CHANGED", "still there" if again[0] is None else "NOT AS IT WAS"))
    if command == "plan":
        say("")
        say("PLAN WRITTEN: %d changes proposed, %d already in the backlog, %d held. Nothing was written to the backlog." % (
            len(plan["changes"]) - len(already), len(already), len(plan["held"])))
        say("This is where the workflow stops. To see exactly what would be written:")
        tool = os.path.relpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "backlog.py"))
        say("  python3 -B %s preview --plan %s --backlog %s" % tuple(
            shlex.quote(part) if part.isascii() and part.isprintable() else "(the file named above)"
            for part in (tool, given["--out"], given["--backlog"])))
    return 0 if same else 1


def aloud(text):
    """Prints one line and makes sure it left. When nothing is listening, the run stops: see main."""
    if sys.stdout is None:
        raise BrokenPipeError
    try:
        sys.stdout.write(text + "\n")
        sys.stdout.flush()
    except (BrokenPipeError, ValueError, OSError):
        try:
            sys.stdout = open(os.devnull, "w")
        except OSError:
            pass
        raise BrokenPipeError


if __name__ == "__main__":
    try:
        sys.exit(main(None, aloud))
    except BrokenPipeError:
        sys.exit(1)
