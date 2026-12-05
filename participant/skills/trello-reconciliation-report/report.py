#!/usr/bin/env python3
"""Makes the reconciliation report: what became of every local record's card. IT CONTACTS NOTHING.

    report.py report --records RECORDS.json --answers ANSWERS.json --rules RULES.json --now TIME --out REPORT.md
                     [--fetch-log LOG.txt] [--history HISTORY.json] [--log FILE.txt]
    report.py rules  --rules RULES.json

This program has no code that reaches a network, and it reads no clock: the time is given with --now. So the same
records, answers, rules, time, fetch log and history give the same report, byte for byte. (The fetch log and the
history are inputs too: lines of the log are quoted, and the history is shown as the trend.)

EVERY RECORD IS PUT IN EXACTLY ONE STATE. The first of these that is true is the state:

    1. failed     Trello could not be asked about the card, or about the list it is in, or the answers file has no
                  answer for it. Nothing else can then be known
    2. missing    Trello says there is no card with that identifier (404). Whether a real Trello also says that for a
                  card on a board the token's member cannot see is not known here
    3. archived   the card is archived, or the list it is in is archived
    4. moved      the card is in another list than the record says, or on another board
    5. stale      the card is where the record says, and the record was last refreshed MORE than the limit ago
    6. mapped     none of the above: the card is on the board and in the list the record says

A CARD IS MATCHED BY ITS IDENTIFIER AND BY NOTHING ELSE. The answers were asked for by identifier. A list is compared
by its identifier, never by its name: a card in a new list with the old list's name is MOVED, and a card whose list
was renamed is not.

WHAT ELSE IS TRUE of a record is written beside it as "also": a moved card whose record is also old is "moved,
also stale". So the count of a state is the number of records whose FIRST true state it is. The count of stale
is therefore not the number of old records. The report gives that number too.

THE COUNTS OF THE SIX STATES ARE ADDED UP AND COMPARED WITH THE NUMBER OF RECORDS. If they differ, no report is
written.

THE LIMIT for stale is in the rules file, in hours. A record's age is --now minus the time it was last refreshed. A
record exactly at the limit is not stale.

EACH EXCEPTION (every state but mapped) has a reason, the kind of error if Trello gave no usable answer, and a next
action. The reason is written by this program from identifiers and times. Nothing that Trello or a card said in
words is in it, WITH ONE EXCEPTION: the name of a list, and only when a person wrote that same name in the rules
file. The records and the answers hold no title and no message, and this program does not read any.

A LIST'S NAME is shown only if a person wrote exactly that name in the rules file (`list_names_to_show`). Any other
list is named by its identifier alone.

THE ANSWERS ARE CHECKED AGAINST THEMSELVES AND AGAINST THE RECORDS before anything is made from them: they must name
this records file by its checksum, be of the same board and the same Trello, answer no card twice and no card that
is in no record, and each answer's status must go with its outcome. This catches a file put together wrongly. IT
DOES NOT MAKE A HAND-EDITED ANSWERS FILE TRUE: whoever can write that file can write any state into the report.

--fetch-log names the log the fetch wrote. It must be the log of the same fetch as the answers (it names the records
and the time Trello was asked). Each exception that came from a request then quotes its numbered line, and the line
for its list, ONLY IF THE LINE IS EXACTLY WHAT THE ANSWER SAYS HAPPENED: the same card or list, the same status, the
same outcome. Any other line is not quoted. The log is named in the report by its checksum, not by its file name.

--history names a small file of earlier runs' counts. This run's counts are added to it, once: making the same
report again adds nothing. If the history already has this run and its counts differ, or holds a line whose counts
do not sum to its total, no report is written. The report shows the last few runs, in the order they were added.

NOTHING IS WRITTEN UNLESS EVERYTHING CAN BE. The report is written first and the history after it; if the history
cannot be written, the report is put back as it was.

--out must end in .md and is written over only if it begins as a report of this program begins. --history must end
in .json. --log must end in .txt and is written over only if it begins as an output of this program begins. None
may be a link, or one of the files that are read. A file a person wrote that begins exactly as one of this
program's files begins would be taken for one.

Exit codes: 0 the report was written, or was already as it should be; 2 stopped, nothing written.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys

RECORDS_FORMAT = "trello-reconciliation-records/1"
ANSWERS_FORMAT = "trello-reconciliation-answers/1"
RULES_FORMAT = "trello-reconciliation-rules/1"
HISTORY_FORMAT = "trello-reconciliation-history/1"
HEADING = "# Reconciliation · "
STATES = ("mapped", "moved", "archived", "missing", "stale", "failed")
TRELLO_ID = re.compile(r"[0-9a-f]{24}")
SHORT = re.compile(r"[A-Za-z0-9]{8}")
A_TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
A_NAME = re.compile(r"[A-Za-z0-9._/()'-]([A-Za-z0-9 ._/()'-]{0,38}[A-Za-z0-9._/()'-])?")
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
MAX_FILE = 20 * 1024 * 1024
OUTCOMES = ("answered", "no such card", "failed")
ERROR_CLASSES = ("not permitted", "asked too often", "Trello's own error", "could not be reached", "answer cannot be read", "unexpected status",
                 "not asked: the fetch had stopped after repeated failures")
LOG_LINE = re.compile(r"([0-9]{4})  GET /(cards|lists)/([0-9a-f]{24}) +([0-9]{3}|none) +(answered|no such card|failed: (?:%s))" % "|".join(re.escape(k) for k in ERROR_CLASSES))
REPORT_MARK = "**Written by a tool (`report.py`). Do not edit: it is made again from the records, the answers and the rules.**"
OUTPUT_STARTS = re.compile(rb"Reconciliation of [0-9]+ local records of the board [0-9a-f]{24}, as of |STOPPED: |The rules in ")
NEXT_FOR = {
    "not permitted": "check that the token is valid and that its member can see the card's board, then fetch again",
    "asked too often": "wait, then fetch again",
    "Trello's own error": "fetch again later",
    "could not be reached": "check the connection, then fetch again",
    "answer cannot be read": "fetch again; if it repeats, look at the card in Trello by its short link",
    "unexpected status": "fetch again; if it repeats, look at the status in the fetch log",
    "not asked: the fetch had stopped after repeated failures": "find out why the earlier requests failed (the fetch log shows them), then fetch again",
    "no answer in the answers file": "fetch again for these records",
}

LINES = []
ACCEPTED = []          # set once the places to be written have all been accepted


class Stopped(Exception):
    """Nothing was written. The message is the reason."""


def say(text=""):
    LINES.append(text)


def an_id(value):
    return isinstance(value, str) and TRELLO_ID.fullmatch(value) is not None


def a_time(value):
    if not isinstance(value, str) or not A_TIME.fullmatch(value):
        return None
    try:
        return datetime.datetime.strptime(value, TIME_FORMAT)
    except ValueError:
        return None


def read_json(path, what):
    try:
        with open(path, "rb") as f:
            raw = f.read(MAX_FILE + 1)
        if len(raw) > MAX_FILE:
            raise ValueError
        return json.loads(raw.decode("utf-8")), hashlib.sha256(raw).hexdigest()
    except (OSError, ValueError, RecursionError):
        raise Stopped("%s could not be read" % what)


def age_text(seconds):
    return "%dh %02dm %02ds" % (seconds // 3600, seconds % 3600 // 60, seconds % 60)


# ---------------------------------------------------------------- the inputs, each checked whole


def load_records(path):
    data, sha = read_json(path, "the records file")
    keys = {"card", "short", "board", "list", "archived", "synced_at"}
    ok = (isinstance(data, dict) and data.get("format") == RECORDS_FORMAT and an_id(data.get("board")) and data.get("source") in ("fake", "live") and isinstance(data.get("records"), list)
          and all(isinstance(r, dict) and set(r) == keys and an_id(r["card"]) and an_id(r["board"]) and an_id(r["list"]) and isinstance(r["short"], str) and SHORT.fullmatch(r["short"]) is not None
                  and isinstance(r["archived"], bool) and a_time(r["synced_at"]) is not None for r in data["records"]))
    if not ok:
        raise Stopped("the records file is not local records of this tool's format")
    cards = [r["card"] for r in data["records"]]
    if len(set(cards)) != len(cards):
        raise Stopped("the records file has one card twice. A card counted twice would make the counts wrong")
    if any(r["board"] != data["board"] for r in data["records"]):
        raise Stopped("the records file has a record of another board than the one the file is of")
    return data, sha


def load_answers(path, records, records_sha):
    data, sha = read_json(path, "the answers file")
    keys = {"card", "log_line", "outcome", "error_class", "status", "board", "list", "board_allowed", "card_archived", "list_archived", "list_name", "list_log_line"}

    def good(a):
        if not (isinstance(a, dict) and set(a) == keys and an_id(a["card"]) and a["outcome"] in OUTCOMES):
            return False
        if not all(a[k] is None or (type(a[k]) is int and 0 < a[k] < 100000) for k in ("log_line", "list_log_line", "status")):
            return False
        if a["list_name"] is not None and not (isinstance(a["list_name"], str) and len(a["list_name"]) <= 40):
            return False
        if a["list_name"] is not None and A_NAME.fullmatch(a["list_name"]) is None:
            return False
        if a["outcome"] == "answered":
            return (an_id(a["board"]) and an_id(a["list"]) and isinstance(a["card_archived"], bool) and isinstance(a["board_allowed"], bool) and a["error_class"] is None
                    and a["status"] == 200 and a["log_line"] is not None and (a["board_allowed"] or a["board"] != records["board"])
                    and (isinstance(a["list_archived"], bool) and a["list_log_line"] is not None if a["board_allowed"] else a["list_archived"] is None and a["list_name"] is None))
        if a["outcome"] == "failed":
            return (a["error_class"] in ERROR_CLASSES and (a["board"] is None or an_id(a["board"])) and (a["list"] is None or an_id(a["list"])) and a["status"] not in (404,) + (() if a["list"] else (200,))
                    or a["error_class"] == "answer cannot be read" and a["status"] in (200, 404) and (a["status"] == 200 or a["list"] is not None)
                    and (a["board"] is None or an_id(a["board"])) and (a["list"] is None or an_id(a["list"])))
        return a["error_class"] is None and a["status"] == 404 and a["board"] is None and a["list"] is None

    if not (isinstance(data, dict) and data.get("format") == ANSWERS_FORMAT and a_time(data.get("fetched_at")) is not None and isinstance(data.get("answers"), list)
            and all(good(a) for a in data["answers"])):
        raise Stopped("the answers file is not answers of this tool's format")
    if data.get("records_sha256") != records_sha:
        raise Stopped("the answers were made for other records than these (the checksum they name is not this records file's). Fetch again for these records")
    cards = [a["card"] for a in data["answers"]]
    if len(set(cards)) != len(cards):
        raise Stopped("the answers file answers one card twice")
    if data.get("board") != records["board"] or data.get("source") != records.get("source"):
        raise Stopped("the answers file is of another board, or of another Trello, than the records")
    if set(cards) - {r["card"] for r in records["records"]}:
        raise Stopped("the answers file has an answer for a card that is in no record")
    return data, sha


def load_rules(path):
    data, sha = read_json(path, "the rules file")
    ok = (isinstance(data, dict) and data.get("format") == RULES_FORMAT and type(data.get("stale_after_hours")) is int and 1 <= data["stale_after_hours"] <= 24 * 365
          and isinstance(data.get("list_names_to_show"), list) and all(isinstance(n, str) and A_NAME.fullmatch(n) for n in data["list_names_to_show"])
          and type(data.get("trend_rows", 5)) is int and 1 <= data.get("trend_rows", 5) <= 50)
    if not ok:
        raise Stopped("the rules file could not be used. It has `stale_after_hours` (a whole number of hours, 1 or more) and `list_names_to_show` (plain names of at most 40 characters)")
    return {"stale_after_hours": data["stale_after_hours"], "names": sorted(set(data["list_names_to_show"])), "trend_rows": data.get("trend_rows", 5)}, sha


def load_fetch_log(path, records_sha, fetched_at):
    """({line number: the line, with single spaces} for every line shaped as a log line, the file's SHA-256)."""
    try:
        with open(path, "rb") as f:
            raw = f.read(MAX_FILE + 1)
        text = raw.decode("utf-8")
    except (OSError, ValueError):
        raise Stopped("the fetch log could not be read")
    lines = text.split("\n")
    if (len(raw) > MAX_FILE or not lines[0].startswith("Fetch log.") or len(lines) < 2 or ("SHA-256 %s." % records_sha) not in lines[1]
            or ("beginning at %s," % fetched_at) not in lines[1]):
        raise Stopped("the fetch log is not the log of the fetch these answers came from (it must name these records and the time Trello was asked)")
    out = {}
    for line in lines[2:]:
        found = LOG_LINE.fullmatch(line.rstrip())
        if found:
            out[int(found.group(1))] = " ".join(line.split())
    return out, hashlib.sha256(raw).hexdigest()


def expected_lines(row, ans):
    """The two lines of the fetch log an answer points at, as they must read if the log is that fetch's: the request
    for the card, and the request for its list. Built from the answer alone."""
    out = []
    if ans is None or ans["log_line"] is None:
        return out
    card_answered = ans["list"] is not None
    result = ("200 answered" if card_answered else "404 no such card" if ans["outcome"] == "no such card" else
              "%s failed: %s" % (ans["status"] if ans["status"] is not None else "none", ans["error_class"]))
    out.append((ans["log_line"], "%04d GET /cards/%s %s" % (ans["log_line"], ans["card"], result)))
    if ans["list_log_line"] is not None:
        result = "200 answered" if ans["outcome"] == "answered" else "%s failed: %s" % (ans["status"] if ans["status"] is not None else "none", ans["error_class"])
        out.append((ans["list_log_line"], "%04d GET /lists/%s %s" % (ans["list_log_line"], ans["list"], result)))
    return out


# ---------------------------------------------------------------- one record, one state


def classify(rec, ans, now, limit_seconds):
    """The state of one record, with its reason. Nothing here looks at a name."""
    age = int((now - a_time(rec["synced_at"])).total_seconds())
    old = age > limit_seconds
    out = {"card": rec["card"], "short": rec["short"], "age": age, "old": old, "also": [], "error_class": None, "log_line": None, "list_log_line": None, "now_board": None, "now_list": None, "list_name": None, "asked_list": None}
    if ans is not None:
        out.update(log_line=ans["log_line"], list_log_line=ans["list_log_line"])
    out["log_refs"] = expected_lines(out, ans)
    if ans is None or ans["outcome"] == "failed":
        kind = "no answer in the answers file" if ans is None else ans["error_class"]
        about_list = ans is not None and ans["list"] is not None
        out.update(state="failed", error_class=kind, next=NEXT_FOR[kind], asked_list=ans["list"] if about_list else None,
                   reason=("the answers file has no answer for this card" if ans is None else
                           "Trello described the card and gave no usable answer about the list it is in (`%s`), so whether it is archived is not known" % ans["list"] if about_list else
                           "Trello could not be reached, so nothing is known about the card" if kind == "could not be reached" else
                           "Trello was not asked about the card: the fetch had stopped after five requests in a row failed in the same way" if kind == "not asked: the fetch had stopped after repeated failures" else
                           "Trello gave no usable answer about the card"))
    elif ans["outcome"] == "no such card":
        out.update(state="missing", next="look for it in Trello by its short link; if it is gone, retire the record",
                   reason="Trello says there is no card with this identifier (404). It was deleted; or, if Trello answers 404 for that too, it is on a board this token's member cannot see. From here the two cannot be told apart")
    else:
        out.update(now_board=ans["board"], now_list=ans["list"], list_name=ans["list_name"], asked_list=ans["list"])
        moved_board, moved_list = ans["board"] != rec["board"], ans["list"] != rec["list"]
        where = ("on another board: board `%s` → `%s`, list `%s` → `%s`" % (rec["board"], ans["board"], rec["list"], ans["list"]) if moved_board else
                 "in another list: `%s` → `%s`" % (rec["list"], ans["list"]))
        if ans["card_archived"] or ans["list_archived"]:
            what = ("the card is archived, and so is the list it is in (`%s`)" % ans["list"] if ans["card_archived"] and ans["list_archived"] else
                    "the card is archived" if ans["card_archived"] else "the list the card is in (`%s`) is archived" % ans["list"])
            out.update(state="archived", reason=what + (", as the record already says" if rec["archived"] else ". The record does not say so"),
                       next="nothing to do: the record already says so" if rec["archived"] and not (moved_board or moved_list) else "refresh the record, or retire it if archived cards are not kept")
            if moved_board or moved_list:
                out["also"].append("moved (%s)" % where)
        elif moved_board or moved_list:
            out.update(state="moved", reason="the same card, found by its identifier, is now %s" % where + (
                ". That board is not on the allowlist, so nothing more was asked about it" if not ans["board_allowed"] else ""),
                next="refresh the record" if ans["board_allowed"] else "decide whether that board belongs on the allowlist; until then this record cannot be kept up to date")
        elif old:
            out.update(state="stale", reason="the card is where the record says, and the record was last refreshed %s before the time of this report. The limit is %dh" % (age_text(age), limit_seconds // 3600),
                       next="refresh the record: sync again")
        else:
            out.update(state="mapped", reason="", next="")
        if rec["archived"] and out["state"] != "archived":
            out["also"].append("the record says archived, and Trello now says it is not: refresh the record")
    if old and out["state"] != "stale":
        out["also"].append("stale")
    return out


# ---------------------------------------------------------------- the report


def cell(text):
    return str(text).replace("|", "/").replace("\n", " ")


def render(inputs, rows, counts, trend, log_lines, log_name):
    records, answers, rules = inputs["records"], inputs["answers"], inputs["rules"]
    limit, total = rules["stale_after_hours"], len(rows)
    now, fetched = inputs["now"], a_time(answers["fetched_at"])
    answers_age = int((now - fetched).total_seconds())

    def name_of(row):
        return " (%s)" % row["list_name"] if row["list_name"] in rules["names"] else ""

    out = [HEADING + records["board"], "",
           REPORT_MARK, "",
           "- Local records: %d, of the board `%s`. Records file SHA-256 `%s`." % (total, records["board"], inputs["records_sha"][:16]),
           "- Trello was asked at %s, by each card's identifier. Answers file SHA-256 `%s`." % (answers["fetched_at"], inputs["answers_sha"][:16]),
           "- This report is as of %s, which is %s after Trello was asked." % (now.strftime(TIME_FORMAT), age_text(answers_age)),
           "- A record is stale when it was last refreshed more than %d hours before that time." % limit,
           "- Source: %s." % ("the made-up Trello; every card, list and board here is made up" if records.get("source") == "fake" else "a real Trello"), ""]
    if answers_age > limit * 3600:
        out += ["**WARNING: THE ANSWERS THEMSELVES ARE OLDER THAN THE LIMIT.** Trello was asked %s before the time of this report. Every state below is what was true then. Fetch again." % age_text(answers_age), ""]
    out += ["## Counts", "", "Each record is in exactly one state: the first of failed, missing, archived, moved, stale, mapped that is true of it.", "",
            "| State | Records |", "|---|---|"]
    out += ["| %s | %d |" % (state, counts[state]) for state in STATES]
    out += ["| **total considered** | **%d** |" % total, "",
            "%s = %d, and the records file holds %d records. **The counts sum to the total.**" % (" + ".join(str(counts[s]) for s in STATES), sum(counts.values()), total), "",
            "Records last refreshed more than %d hours ago, whatever their state: %d. Of those, %d are counted as stale; the others are in an earlier state and say \"also stale\"." % (
                limit, sum(1 for r in rows if r["old"]), counts["stale"]), ""]
    out += ["## Mapped", "", "The card is on the board and in the list the record says. Found by its identifier.", ""]
    mapped = [r for r in rows if r["state"] == "mapped"]
    if mapped:
        out += ["| # | Card | Short link | Board | List | Record last refreshed | Also |", "|---|---|---|---|---|---|---|"]
        out += ["| %d | `%s` | `%s` | `%s` | `%s`%s | %s before | %s |" % (r["n"], r["card"], r["short"], r["now_board"], r["now_list"], name_of(r), age_text(r["age"]), cell("; ".join(r["also"])))
                for r in mapped]
    else:
        out.append("None.")
    out += ["", "## Exceptions", "", "Every record that is not mapped: %d." % (total - counts["mapped"]), ""]
    for state in ("moved", "archived", "missing", "stale", "failed"):
        these = [r for r in rows if r["state"] == state]
        out += ["### %s: %d" % (state, len(these)), ""]
        if not these:
            out += ["None.", ""]
            continue
        out += ["| # | Card | Short link | Reason | Error class | Next action | Also | Record's age and the limit | Fetch log |", "|---|---|---|---|---|---|---|---|---|"]
        for r in these:
            reason = r["reason"]
            if state in ("moved", "archived") and name_of(r):
                reason += ". The list it is in now is named `%s`" % r["list_name"]
            age = "%s; the limit is %dh" % (age_text(r["age"]), limit) if r["old"] else ""
            refs = []
            for number, wanted in r["log_refs"]:
                if log_lines is None:
                    refs.append("line %04d" % number)
                elif log_lines.get(number) == wanted:
                    refs.append("line %04d: `%s`" % (number, wanted))
                else:
                    refs.append("line %04d, which is NOT IN THE LOG GIVEN, or does not say what the answer says" % number)
            if r["log_line"] is None:
                refs.append("no request was made for this card")
            out.append("| %d | `%s` | `%s` | %s | %s | %s | %s | %s | %s |" % (r["n"], r["card"], r["short"], cell(reason), r["error_class"] or ("none: Trello answered 404" if state == "missing" else "none: Trello answered"), cell(r["next"]), cell("; ".join(r["also"])), age, "; ".join(refs)))
        out.append("")
    if log_name:
        out += ["The fetch log given has SHA-256 `%s`. A line is quoted above only if it reads exactly as the answer says the request went: that card or that list, that status, that outcome." % log_name, ""]
    out += ["## Trend", ""]
    if trend is None:
        out += ["No history file was given, so no trend is shown.", ""]
    else:
        out += ["The counts of the last %d run%s kept in the history, this one last. Each line is one report." % (len(trend), "" if len(trend) == 1 else "s"), "",
                "| Report as of | Trello asked at | Total | " + " | ".join(STATES) + " |", "|---|---|---|" + "---|" * len(STATES)]
        out += ["| %s | %s | %d | %s |" % (run["now"], run["fetched_at"], run["total"], " | ".join(str(run[s]) for s in STATES)) for run in trend]
        out.append("")
    out += ["## What this report cannot tell", "",
            "- A card Trello answers 404 for is **missing** here. It may be deleted. Whether Trello also answers 404 for a card on a board this token's member cannot see has not been checked; if it answers \"not permitted\" instead, that card is **failed**.",
            "- A closed board is not noticed: Trello is asked about cards and lists, never about the board itself.",
            "- A record's state is what was true when Trello was asked. A card can have moved since.",
            "- **mapped** means the board, the list and the card's identifier agree with the record. It says nothing about the card's title, text, labels or members: the records do not hold them.",
            "- An archived card that was also moved is counted as archived; a moved card with an old record is counted as moved. The \"also\" column says so.",
            "- A list is named here only if a person wrote its name in the rules file.", ""]
    return "\n".join(out)


def write_whole(path, data):
    """Writes a whole file or none of it."""
    tmp = "%s.%d.tmp" % (path, os.getpid())
    try:
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    except OSError:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def begins_as(path, start, pattern=None):
    """Whether a file that is there is a plain file (no link) that begins as one of this program's begins."""
    try:
        if os.path.islink(path) or not os.path.isfile(path):
            return False
        with open(path, "rb") as f:
            head = f.read(400)
    except OSError:
        return False
    return pattern.match(head) is not None if pattern is not None else head.startswith(start)


def cmd_report(args):
    now = a_time(args.now)
    if now is None:
        raise Stopped("--now is a time such as 2026-12-01T08:00:00Z. This program reads no clock")
    if not args.out.endswith(".md"):
        raise Stopped("--out must end in .md")
    if args.history and not args.history.endswith(".json"):
        raise Stopped("--history must end in .json")
    inputs_paths = [p for p in (args.records, args.answers, args.rules, args.fetch_log) if p]
    writes = [p for p in (args.out, args.history, args.log) if p]
    real = lambda p: os.path.realpath(p).casefold()  # noqa: E731
    if len({real(p) for p in writes}) != len(writes) or {real(p) for p in writes} & {real(p) for p in inputs_paths}:
        raise Stopped("two of the files named are one file, or a file to be written is one that is read")
    if os.path.lexists(args.out) and not begins_as(args.out, None, re.compile(re.escape(HEADING.encode("utf-8")) + rb"[0-9a-f]{24}\n\n" + re.escape(REPORT_MARK.encode("utf-8")) + rb"\n")):
        raise Stopped("--out names a file that is there already and is not a report this program wrote. It is not written over")
    if args.log and os.path.lexists(args.log) and not begins_as(args.log, None, OUTPUT_STARTS):
        raise Stopped("--log names a file that is there already and is not an output of this program. It is not written over")
    ACCEPTED.append(True)
    records, records_sha = load_records(args.records)
    answers, answers_sha = load_answers(args.answers, records, records_sha)
    rules, rules_sha = load_rules(args.rules)
    fetched = a_time(answers["fetched_at"])
    if now < fetched:
        raise Stopped("--now is earlier than the time Trello was asked. A report cannot be as of a time before its answers")
    if any(a_time(r["synced_at"]) > fetched for r in records["records"]):
        raise Stopped("a record was refreshed after Trello was asked. The answers say nothing about what it was refreshed to. Fetch again")
    if any(a_time(r["synced_at"]) > now for r in records["records"]):
        raise Stopped("a record was last refreshed later than --now. Its age would be less than nothing")
    log_lines, log_sha = load_fetch_log(args.fetch_log, records_sha, answers["fetched_at"]) if args.fetch_log else (None, "none")
    limit_seconds = rules["stale_after_hours"] * 3600
    by_card = {a["card"]: a for a in answers["answers"]}
    rows = []
    for n, rec in enumerate(records["records"], 1):
        row = classify(rec, by_card.get(rec["card"]), now, limit_seconds)
        row["n"] = n
        rows.append(row)
    counts = {state: sum(1 for r in rows if r["state"] == state) for state in STATES}
    if sum(counts.values()) != len(records["records"]) or any(r["state"] not in STATES for r in rows) or len({r["card"] for r in rows}) != len(rows):
        raise Stopped("THE COUNTS DO NOT SUM TO THE TOTAL: %d states for %d records. No report was written" % (sum(counts.values()), len(records["records"])))

    trend, history, key = None, None, hashlib.sha256(("%s %s %s %s %s" % (records_sha, answers_sha, rules_sha, log_sha, args.now)).encode("ascii")).hexdigest()[:16]
    added = False
    if args.history:
        if os.path.lexists(args.history):
            history, _ = read_json(args.history, "the history file")
            ok = (isinstance(history, dict) and history.get("format") == HISTORY_FORMAT and isinstance(history.get("runs"), list)
                  and all(isinstance(run, dict) and isinstance(run.get("key"), str) and a_time(run.get("now")) is not None and a_time(run.get("fetched_at")) is not None
                          and type(run.get("total")) is int and all(type(run.get(s)) is int and run[s] >= 0 for s in STATES)
                          and sum(run[s] for s in STATES) == run["total"] for run in history["runs"])
                  and len({run["key"] for run in history["runs"]}) == len(history["runs"]))
            if not ok or os.path.islink(args.history):
                raise Stopped("--history names a file that is not a history this program wrote, or holds a line whose counts do not sum to its total. It is not written over")
        else:
            history = {"format": HISTORY_FORMAT, "runs": []}
        keys = [run["key"] for run in history["runs"]]
        mine = dict(counts, key=key, now=args.now, fetched_at=answers["fetched_at"], total=len(rows))
        if key not in keys:
            history["runs"].append(mine)
            keys.append(key)
            added = True
        elif history["runs"][keys.index(key)] != mine:
            raise Stopped("the history already holds this run, with other counts than these. The history was changed by hand, or is another report's. No report was written")
        trend = history["runs"][:keys.index(key) + 1][-rules["trend_rows"]:]

    inputs = {"records": records, "answers": answers, "rules": rules, "now": now, "records_sha": records_sha, "answers_sha": answers_sha}
    text = render(inputs, rows, counts, trend, log_lines, log_sha[:16] if args.fetch_log else None)
    try:
        with open(args.out, "rb") as f:
            before = f.read()
    except OSError:
        before = None
    same = before == text.encode("utf-8")
    try:
        if not same:
            write_whole(args.out, text.encode("utf-8"))
    except OSError as err:
        raise Stopped("the report could not be written (%s). The history was not touched" % type(err).__name__)
    try:
        if added:
            write_whole(args.history, (json.dumps(history, indent=1, sort_keys=True) + "\n").encode("utf-8"))
    except OSError as err:
        try:          # the report is put back as it was, so that no report stands whose run is not in the history
            if before is None:
                os.remove(args.out)
            elif not same:
                write_whole(args.out, before)
        except OSError:
            raise Stopped("the history could not be written, and the report could not then be put back. LOOK AT BOTH FILES")
        raise Stopped("the history could not be written (%s). The report was put back as it was" % type(err).__name__)

    say("Reconciliation of %d local records of the board %s, as of %s." % (len(rows), records["board"], args.now))
    say("Trello was asked at %s. This program contacted nothing and read no clock." % answers["fetched_at"])
    say("")
    say("EVERY RECORD IS IN EXACTLY ONE STATE:")
    for state in STATES:
        say("  %-9s %d" % (state, counts[state]))
    say("  %-9s %d" % ("total", len(rows)))
    say("THE COUNTS SUM TO THE TOTAL: %s = %d, and there are %d records." % (" + ".join(str(counts[s]) for s in STATES), sum(counts.values()), len(rows)))
    say("")
    say("Exceptions (not mapped): %d. Each has a reason and a next action in the report." % (len(rows) - counts["mapped"]))
    say("Records older than the limit of %dh, whatever their state: %d." % (rules["stale_after_hours"], sum(1 for r in rows if r["old"])))
    if args.history:
        say("History: %s. It holds %d run%s." % ("this run's counts were added" if added else "this run was already in it, and nothing was added", len(history["runs"]), "" if len(history["runs"]) == 1 else "s"))
    say("")
    say("RESULT: REPORT %s. SHA-256 of the report: %s" % ("UNCHANGED: it was already byte for byte what these inputs give" if same else "WRITTEN", hashlib.sha256(text.encode("utf-8")).hexdigest()))
    return 0


def cmd_rules(args):
    rules, _ = load_rules(args.rules)
    say("The rules in %s:" % os.path.basename(args.rules))
    say("  A record is stale when it was last refreshed MORE than %d hours before the time of the report." % rules["stale_after_hours"])
    say("  Lists whose names may be shown: %s. Any other list is named by its identifier alone." % (", ".join(rules["names"]) or "none"))
    say("  Runs shown in the trend: the last %d." % rules["trend_rows"])
    say("The order of the states is not in the rules file. It is fixed: failed, missing, archived, moved, stale, mapped.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Make the reconciliation report from local records and saved answers. Contacts nothing.")
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("report")
    sub.add_argument("--records", required=True)
    sub.add_argument("--answers", required=True)
    sub.add_argument("--rules", required=True)
    sub.add_argument("--now", required=True, help="the time the report is as of, as 2026-12-01T08:00:00Z")
    sub.add_argument("--out", required=True)
    sub.add_argument("--fetch-log")
    sub.add_argument("--history")
    sub.add_argument("--log", help="also save the output here")
    sub = commands.add_parser("rules")
    sub.add_argument("--rules", required=True)
    args = parser.parse_args(argv)
    del LINES[:]
    log = None
    try:
        if getattr(args, "log", None) and not args.log.endswith(".txt"):
            raise Stopped("--log must end in .txt")
        ACCEPTED[:] = []
        code = cmd_report(args) if args.command == "report" else cmd_rules(args)
        log = getattr(args, "log", None)
    except Stopped as stop:
        del LINES[:]
        say("STOPPED: %s." % stop)
        say("No report was written.")
        code = 2
        log = args.log if ACCEPTED and getattr(args, "log", None) else None          # a refusal is saved there only once the place itself has been accepted
    except Exception as surprise:           # anything unforeseen
        del LINES[:]
        say("STOPPED: the program stopped on something it did not foresee (%s)." % type(surprise).__name__)
        say("No report should be trusted from this run.")
        code = 2
    text = "\n".join(LINES)
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode("ascii", "backslashreplace").decode("ascii"))
    if log:
        try:
            with open(log, "w", encoding="utf-8") as f:
                f.write(text + "\n")
        except OSError:
            print("\nTHE OUTPUT ABOVE COULD NOT BE SAVED where --log said. What it says stands.")
    return code


if __name__ == "__main__":
    sys.exit(main())
