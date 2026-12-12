#!/usr/bin/env python3
"""Ranks the open issues of a GitHub repository from a LOCAL COPY, and writes a recommendation a person can argue with.

    rank.py rank  --records RECORDS.json --rules RULES.json --now TIME [--also-rules RULES.json] [--out FILE] [--log FILE] [--show-titles]
    rank.py rules [--rules RULES.json] [--out FILE]
    rank.py diff  --before RECORDS.json --now-before TIME --after RECORDS.json --now-after TIME --rules RULES.json [--log FILE]

IT GIVES ADVICE. It assigns nothing, labels nothing, closes nothing and changes nothing. It contacts nothing: this
file imports no network code. It reads one records file, written earlier by `sync.py copy`, and one rules file
written by a person.

THE CLOCK IS AN INPUT. --now is required, as 2026-12-01T09:00:00Z. The computer's clock is never read, so the same
records, the same rules file and the same --now always give the same recommendation, byte for byte.

THE RULES FILE is a person's. It names the repository (its name, without the owner), the labels that matter in
order of priority, the label that means "blocked", and the order of the criteria:

    {"format": "github-next-work-rules/1", "repository": "roadmap", "label_priority": ["bug", "enhancement"],
     "blocked_label": "blocked", "order": ["milestone", "labels", "assignees", "age"]}

`order` holds those four, each once, in the order wanted. It may also hold "reactions", anywhere. Left out,
reactions are shown and never used. A different rules file gives a different ranking.

EVERY ISSUE GOES IN EXACTLY ONE OF THREE GROUPS.

    Excluded       never recommended: the issue is closed (`state`), or it is a pull request (`pull_request`)
    Ranked last    never the recommendation: the issue is BLOCKED, or it has assignees and the token's account is
                   not one of them
    Ranked         everything else. The first ranked issue is the recommendation

BLOCKED means one of four things, and the reason says which.
    1. The issue's text (`body`) had a line beginning "Blocked by" that names issues: "Blocked by: #12". Each
       blocker is looked up IN THE LOCAL COPY. The issue is blocked while one of them has the `state` open. The
       blocker is named. A blocker that is not in the local copy cannot be checked, and the issue is treated as
       blocked. So is an issue that names itself.
    2. Such a line held something that could not be read as a number of this repository. Blocked.
    3. GitHub's own record counts an open blocker: `issue_dependencies_summary.blocked_by` is above 0. The copy
       holds the count, and not which issues they are.
    4. The issue has the label the rules file names as meaning blocked. The repository does not say by what.
A blocker that was closed WITHOUT BEING DONE (not planned, a duplicate, a pull request closed unmerged) no longer
blocks, and the reason says so in capitals and confidence falls a step.
A text can only move ITS OWN issue down this way, which moves the issues below it up one place. Nothing in a title
or a text can move its own issue up, switch off a warning or change a rule.

THE ORDER of the ranked issues. The first criterion on which two issues differ decides. No weights, no score.

    milestone  `milestone.due_on`, earliest first, so overdue first. No milestone, a milestone with no due date, or
               a milestone that is closed: after every issue that has a pending date
    labels     `labels`: the issue's best label on the rules file's priority list. None on the list: last
    assignees  `assignees`: an issue the token's account is assigned to comes before an issue assigned to nobody
    age        `created_at`: the older issue first
    then       `number`, lower first. Numbers are never equal, so this always decides
    reactions  only if the rules file's order names it: `reactions`, the larger count of +1 first

REACTIONS ARE SHOWN AND NOT USED, unless a rules file asks. An issue with many thumbs-up is popular. That does not
make it unblocked, unassigned or due. The recommendation says where the most-reacted open issue stands and why.

MISSING FIELDS are never filled in. No pending milestone date, no label on the priority list, no assignee and a
blocker closed without being done each lower confidence one step: high, medium, low. So does a stale copy. Confidence says how complete and how fresh the
data is. It does not say the advice is good.

STALE. The local copy is stale when its `copied_at` is more than 24 hours before --now. Then EVERY issue carries a
warning, the recommendation included. `copied_at` is a field of the local file, not of GitHub, and is said to be.

TITLES ARE NEVER READ BY THE RANKING. The local copy holds them so that a person can recognise an issue on screen:
--show-titles prints them at the end. They are never written to --out or to --log. Issues are named by number.

A label is matched with the priority list with capitals ignored and nothing else. The label that means blocked is
matched with the question marks that sync.py puts in place of other characters taken out as well.

--out must end in .md and --log in .txt, and --out is not written over unless this program wrote it.

Exit codes: 0 ranked, and written if --out was given; 2 nothing written (no clock value, files that cannot be read, rules that do not fit the copy).
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys
import unicodedata

FORMAT = "github-next-work/1"
RULES_FORMAT = "github-next-work-rules/1"
LIMIT_HOURS = 24
CRITERIA = ("milestone", "labels", "assignees", "age")
OPTIONAL = ("reactions",)
FIELD_OF = {"milestone": "milestone.due_on", "labels": "labels", "assignees": "assignees", "age": "created_at", "reactions": "reactions", "number": "number"}
LEVELS = ("high", "medium", "low")
REPO_NAME = re.compile(r"(?!\.\.?$)[A-Za-z0-9._-]{1,100}")
NAME = re.compile(r"[A-Za-z0-9 ._/()':-]{1,50}")       # a label's name as a rules file may give it
COPIED_NAME = re.compile(r"[A-Za-z0-9 ._/()':?-]{1,50}")      # a name as sync.py leaves it: a question mark stands for any other character
FILE_NAME = re.compile(r"[A-Za-z0-9._-]{1,80}")
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
UNREAD = ("milestone", "reactions", "dependencies")
REASONS = ("completed", "not_planned", "reopened", "duplicate")
NOT_DONE = ("not_planned", "duplicate")           # a blocker closed for one of these was closed without being done
OWN_LOGS = ("RANKED from the local copy", "STOPPED: ", "WHAT CHANGED between two rankings")

LINES = []      # each is (what is shown on screen, what is saved; None for "not saved")


class Stopped(Exception):
    """Nothing was written. The message is the reason."""


def say(text="", saved=True):
    LINES.append((text, text if saved else None))


def parse_now(text):
    try:
        if not a_time(text):
            raise ValueError
        return datetime.datetime.strptime(text, TIME_FORMAT)
    except ValueError:
        raise Stopped("--now is the clock value, as 2026-12-01T09:00:00Z. It is required: the computer's clock is never read")


def a_time(value):
    """A time exactly as sync.py writes it, so that two of them compare as text in time order."""
    try:
        return isinstance(value, str) and value.isascii() and datetime.datetime.strptime(value, TIME_FORMAT).strftime(TIME_FORMAT) == value
    except ValueError:
        return False


def a_count(value, least=0):
    return isinstance(value, int) and not isinstance(value, bool) and least <= value < 10 ** 9


def copied_name(value):
    return isinstance(value, str) and bool(COPIED_NAME.fullmatch(value)) and value == value.strip()


def plain(name):
    """The form in which THE LABEL THAT MEANS BLOCKED is looked for: capitals ignored, and the question marks that
    stand for characters sync.py replaced taken out. So a label "Blocked" followed by a symbol still reads as the
    label "blocked". That errs toward calling an issue blocked."""
    return " ".join(name.replace("?", " ").split()).casefold()


def exact(name):
    """The form in which a label is compared with the PRIORITY list: capitals ignored, and nothing else. A label
    with a symbol in it is not the label without it, so decorating a label cannot gain an issue a better place."""
    return " ".join(name.split()).casefold()


def shown_title(text):
    """A title for the screen: anything that cannot be seen, or changes how its neighbours are shown, as a question mark."""
    return "".join("?" if unicodedata.category(ch)[0] in "CZ" and ch != " " else ch for ch in text)[:70]


def file_name(path):
    name = os.path.basename(path)
    if not FILE_NAME.fullmatch(name):
        raise Stopped("the name of a rules file is written into the recommendation, so it must be plain: letters, digits, dots, hyphens and underscores, at most 80")
    return name


def no_repeats(pairs):
    found = {}
    for key, value in pairs:
        if key in found:
            raise ValueError("a name is there twice")
        found[key] = value
    return found


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f, object_pairs_hook=no_repeats)


def file_sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def a_name(value):
    return isinstance(value, str) and bool(NAME.fullmatch(value)) and value == value.strip()


def load_rules(path):
    try:
        rules = read_json(path)
        ok = (isinstance(rules, dict) and set(rules) <= {"format", "repository", "label_priority", "blocked_label", "order", "note"} and rules["format"] == RULES_FORMAT
              and isinstance(rules["repository"], str) and bool(REPO_NAME.fullmatch(rules["repository"]))
              and isinstance(rules["label_priority"], list) and len(rules["label_priority"]) <= 20 and all(a_name(s) for s in rules["label_priority"])
              and len(set(exact(s) for s in rules["label_priority"])) == len(rules["label_priority"])
              and (rules["blocked_label"] is None or a_name(rules["blocked_label"]))
              and (rules["blocked_label"] is None or plain(rules["blocked_label"]) not in [plain(s) for s in rules["label_priority"]])
              and isinstance(rules["order"], list) and all(isinstance(c, str) for c in rules["order"]) and len(set(rules["order"])) == len(rules["order"])
              and set(CRITERIA) <= set(rules["order"]) <= set(CRITERIA + OPTIONAL))
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        ok = False
    if not ok:
        raise Stopped("the rules file cannot be read as rules of format %s. It needs: repository (its name, without the owner), label_priority, blocked_label, and order, "
                      "which is these four in the order wanted: %s. It may also name reactions" % (RULES_FORMAT, ", ".join(CRITERIA)))
    return rules


def load(path):
    """The records, checked field by field, so that nothing later meets a value it cannot handle."""
    def issue(c):
        stone, likes, native = c["milestone"], c["reactions"], c["native_blocked"]
        return (isinstance(c, dict) and a_count(c["number"], 1) and isinstance(c["title"], str) and c["state"] in ("open", "closed")
                and (c["state_reason"] is None or c["state_reason"] in REASONS) and isinstance(c["pull"], bool) and a_time(c["created_at"])
                and ((c["pull_merged"] is None and not c["pull"]) or (isinstance(c["pull_merged"], bool) and c["pull"]))
                and (native is None or (a_count(native["open"]) and a_count(native["total"]) and native["open"] <= native["total"]))
                and not ("milestone" in c["unread"] and stone is not None) and not ("reactions" in c["unread"] and likes is not None) and not ("dependencies" in c["unread"] and native is not None)
                and isinstance(c["labels"], list) and all(copied_name(n) for n in c["labels"]) and a_count(c["labels_unnamed"])
                and isinstance(c["assignees"]["me"], bool) and a_count(c["assignees"]["others"])
                and (stone is None or (a_count(stone["number"], 1) and stone["state"] in ("open", "closed") and (stone["due_on"] is None or a_time(stone["due_on"]))))
                and (likes is None or (a_count(likes["plus_one"]) and a_count(likes["total"])))
                and isinstance(c["blocked_by"], list) and all(a_count(n, 1) for n in c["blocked_by"]) and a_count(c["blocked_by_unreadable"])
                and isinstance(c["unread"], list) and all(u in UNREAD for u in c["unread"]))

    try:
        data = read_json(path)
        ok = (data["format"] == FORMAT and isinstance(data["repository"]["name"], str) and bool(REPO_NAME.fullmatch(data["repository"]["name"])) and a_time(data["copied_at"])
              and isinstance(data["issues"], list) and all(issue(c) for c in data["issues"]) and len(set(c["number"] for c in data["issues"])) == len(data["issues"]))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        ok = False
    if not ok:
        raise Stopped("the records file cannot be read as records of format %s: a field is missing or is not of the shape sync.py writes, or one issue is there twice" % FORMAT)
    return data


def span(delta):
    seconds = int(abs(delta.total_seconds()))
    if seconds >= 172800:
        return "%d days" % (seconds // 86400)
    if seconds >= 7200:
        return "%d hours" % (seconds // 3600)
    return "%d minute%s" % (seconds // 60, "" if seconds // 60 == 1 else "s")


def tag(number):
    return "#%d" % number


class Ranking:
    """Everything worked out from one records file, one rules file and one clock value. Nothing here reads a clock,
    a network or an issue's title."""

    def __init__(self, data, rules, now):
        self.data, self.rules, self.now = data, rules, now
        if rules["repository"] != data["repository"]["name"]:
            raise Stopped("the rules file is for another repository than the local copy")
        self.copied = datetime.datetime.strptime(data["copied_at"], TIME_FORMAT)
        if self.copied > now:
            raise Stopped("the clock value is earlier than the local copy (`copied_at` %s), so ages cannot be worked out" % data["copied_at"])
        self.stale = now - self.copied > datetime.timedelta(hours=LIMIT_HOURS)
        self.issues = {c["number"]: c for c in data["issues"]}
        late = sorted(n for n, c in self.issues.items() if c["created_at"] > data["copied_at"])
        if late:
            raise Stopped("the local copy holds an issue made after the copy itself was taken (%s): the file is not one sync.py wrote, or a clock was wrong" % tag(late[0]))
        self.priority = [exact(name) for name in rules["label_priority"]]
        self.named_by = {}                               # number -> the open issues whose text names it as their blocker
        for c in data["issues"]:
            if c["state"] == "open" and not c["pull"]:
                for other in c["blocked_by"]:
                    if other != c["number"]:
                        self.named_by.setdefault(other, []).append(c["number"])
        self.order = tuple(rules["order"]) + ("number",)
        self.excluded, self.blocked, self.theirs, self.ranked = [], [], [], []
        for number in sorted(self.issues):
            why = self.excluded_why(number)
            if why:
                self.excluded.append((number, why))
            elif any(b["blocking"] for b in self.blockers(number)):
                self.blocked.append(number)
            elif self.issues[number]["assignees"]["others"] and not self.issues[number]["assignees"]["me"]:
                self.theirs.append(number)
            else:
                self.ranked.append(number)
        for group in (self.ranked, self.blocked, self.theirs):
            group.sort(key=self.sort_key)

    # ------------------------------------------------------------ facts about one issue

    def excluded_why(self, number):
        issue = self.issues[number]
        if issue["pull"]:
            return "`pull_request` is present: it is a pull request, not an issue"
        if issue["state"] == "closed":
            return "`state` is closed%s" % (" (`state_reason` is %s)" % issue["state_reason"] if issue["state_reason"] else "")
        return None

    def blockers(self, number):
        """Everything that says this issue is blocked: [{"number" or None, "blocking", "words"}]."""
        issue, found = self.issues[number], []
        for other in issue["blocked_by"]:
            blocker = self.issues.get(other)
            if other == number:
                found.append({"number": other, "blocking": True, "words": "the text (`body`) has a \"Blocked by\" line that names the issue itself, so it is treated as blocked"})
            elif blocker is None:
                found.append({"number": other, "blocking": True, "words": "CANNOT CHECK: the text (`body`) names it, and nothing with that number is in the local copy, so it is treated as still blocking"})
            elif blocker["state"] == "closed":
                undone = blocker["state_reason"] in NOT_DONE or (blocker["pull"] and blocker["pull_merged"] is False)
                found.append({"number": other, "blocking": False, "undone": undone, "words": "the text (`body`) names it, and its `state` is closed%s%s" % (
                    " (`state_reason` is %s)" % blocker["state_reason"] if blocker["state_reason"] else "",
                    ": a pull request, and `pull_request.merged_at` is %s" % ("set: it was merged" if blocker["pull_merged"] else "not set: IT WAS CLOSED WITHOUT MERGING") if blocker["pull"] else "")
                    + (". IT WAS CLOSED WITHOUT BEING DONE, so what this issue waited for was not delivered: check that the issue still makes sense" if undone else "")})
            else:
                found.append({"number": other, "blocking": True, "words": "the text (`body`) names it, and its `state` is open%s" % (": it is a pull request that is not merged or closed" if blocker["pull"] else "")})
        if issue["blocked_by_unreadable"]:
            found.append({"number": None, "blocking": True, "words": "%s \"blocked by\" in the text (`body`) and could not be read as a number of this repository, so the issue is treated "
                          "as blocked. The repository does not say by what in a form that can be checked" % ("1 line says" if issue["blocked_by_unreadable"] == 1 else "%d lines say" % issue["blocked_by_unreadable"])})
        native = issue["native_blocked"]
        if native and native["open"]:
            found.append({"number": None, "blocking": True, "words": "`issue_dependencies_summary.blocked_by` is %d: GitHub's own record of what blocks this issue counts %d still open, of %d. "
                          "The copy holds the count and not which they are" % (native["open"], native["open"], native["total"])})
        label = self.rules["blocked_label"]
        if label is not None and plain(label) in [plain(name) for name in issue["labels"]]:
            found.append({"number": None, "blocking": True, "words": "`labels` has the label `%s`, which the rules file takes to mean blocked. The repository does not say by what" % label})
        return found

    def blocker_names(self, number):
        return [tag(b["number"]) if b["number"] else "something the repository does not name" for b in self.blockers(number) if b["blocking"]]

    def pending_due(self, number):
        stone = self.issues[number]["milestone"]
        return stone["due_on"] if stone and stone["state"] == "open" else None

    def best_label(self, number):
        """The place on the priority list of the issue's best label, and its name as the rules file writes it; or (None, None)."""
        have = [exact(name) for name in self.issues[number]["labels"]]
        for place, name in enumerate(self.priority):
            if name in have:
                return place, self.rules["label_priority"][place]
        return None, None

    def missing(self, number):
        """Every field the ranking wanted and did not have, in words that name the field."""
        issue, gone = self.issues[number], []
        stone = issue["milestone"]
        if "milestone" in issue["unread"]:
            gone.append("`milestone` could not be read when the copy was made")
        elif stone is None:
            gone.append("`milestone` is not set")
        elif stone["state"] == "closed":
            gone.append("`milestone.state` is closed, so the milestone gives no pending date")
        elif stone["due_on"] is None:
            gone.append("`milestone.due_on` is not set: the milestone has no due date")
        if self.best_label(number)[0] is None:
            gone.append("`labels` has no label on the priority list")
        if not issue["assignees"]["me"] and not issue["assignees"]["others"]:
            gone.append("`assignees` is empty")
        if "reactions" in self.order and issue["reactions"] is None:
            gone.append("`reactions` could not be read when the copy was made")
        if "dependencies" in issue["unread"]:
            gone.append("`issue_dependencies_summary` could not be read when the copy was made, so GitHub's own record of what blocks it is not known")
        for b in self.blockers(number):
            if b.get("undone"):
                gone.append("its blocker %s was closed without being done (`state_reason`, `pull_request.merged_at`), so it may no longer make sense" % tag(b["number"]))
        return gone

    def because(self, number):
        return self.missing(number) + (["the local copy is stale (`copied_at`)"] if self.stale else [])

    def confidence(self, number):
        return LEVELS[min(len(self.because(number)), 2)]

    def confidence_words(self, number):
        why = self.because(number)
        return "%s%s" % (self.confidence(number), ", because " + "; ".join(why) if why else ": every field the ranking uses was recorded and the copy is fresh")

    def stale_words(self):
        return ("STALE COPY: `copied_at` is `%s`, %s before the clock value. The limit is %d hours. The issue's state, its milestone, its labels, its blockers and who it is "
                "assigned to may have changed since. `copied_at` is a field of the local file, not of GitHub" % (self.data["copied_at"], self.age(), LIMIT_HOURS))

    def age(self):
        """How old the copy is, never rounded down onto the limit itself."""
        delta = self.now - self.copied
        return ("just over " if self.stale and delta < datetime.timedelta(hours=LIMIT_HOURS + 1) else "") + span(delta)

    # ------------------------------------------------------------ the order

    def value(self, number, criterion):
        issue = self.issues[number]
        if criterion == "milestone":
            due = self.pending_due(number)
            return (0, due) if due else (1, "")
        if criterion == "labels":
            place = self.best_label(number)[0]
            return len(self.priority) if place is None else place
        if criterion == "assignees":
            return 0 if issue["assignees"]["me"] else 1
        if criterion == "age":
            return issue["created_at"]
        if criterion == "reactions":
            return -(issue["reactions"]["plus_one"] if issue["reactions"] else 0)
        return number

    def sort_key(self, number):
        return tuple(self.value(number, criterion) for criterion in self.order)

    def shown(self, number, criterion):
        """A criterion's value for an issue, in words that name the recorded field."""
        issue = self.issues[number]
        if criterion == "milestone":
            stone = issue["milestone"]
            if "milestone" in issue["unread"]:
                return "`milestone` could not be read when the copy was made"
            if stone is None:
                return "`milestone` is not set"
            if stone["state"] == "closed":
                return "`milestone` is milestone %d and `milestone.state` is closed, so its date is not pending and is not used" % stone["number"]
            if stone["due_on"] is None:
                return "`milestone` is milestone %d and `milestone.due_on` is not set: the milestone has no due date" % stone["number"]
            delta = datetime.datetime.strptime(stone["due_on"], TIME_FORMAT) - self.now
            if delta.total_seconds() >= 0:
                when = "%s after the clock value" % span(delta)
            elif delta > datetime.timedelta(hours=-24):          # GitHub's date for a milestone marks the start of its due day, so for a day after it the milestone is due, not late
                when = "DUE NOW: %s before the clock value, which is within the due day" % span(delta)
            else:
                when = "OVERDUE: %s BEFORE the clock value" % span(delta)
            return "`milestone.due_on` is `%s` (milestone %d), %s" % (stone["due_on"], stone["number"], when)
        if criterion == "labels":
            place, name = self.best_label(number)
            blocked = self.rules["blocked_label"]
            others = (len([n for n in issue["labels"] if blocked is None or plain(n) != plain(blocked)]) + issue["labels_unnamed"] - (0 if place is None else 1))
            extra = " (and %d other label%s, not used)" % (others, "" if others == 1 else "s") if others else ""
            if place is None:
                return "`labels` has no label on the priority list%s" % extra
            return "`labels` has `%s`, number %d of %d on the priority list%s" % (name, place + 1, len(self.priority), extra)
        if criterion == "assignees":
            who = issue["assignees"]
            if who["me"]:
                return "`assignees` has the token's account%s" % (" and %d other%s" % (who["others"], "" if who["others"] == 1 else "s") if who["others"] else "")
            return "`assignees` is empty: it is assigned to nobody" if not who["others"] else "`assignees` has %d account%s and not the token's account" % (who["others"], "" if who["others"] == 1 else "s")
        if criterion == "age":
            return "`created_at` is `%s`, %s before the clock value" % (issue["created_at"], span(self.now - datetime.datetime.strptime(issue["created_at"], TIME_FORMAT)))
        if criterion == "reactions":
            likes = issue["reactions"]
            return "`reactions` could not be read when the copy was made" if likes is None else "`reactions` counts %d +1 of %d reactions" % (likes["plus_one"], likes["total"])
        return "`number` is %d" % number

    def decided(self, first, second):
        """The criterion that puts `first` before `second`, and both values in words."""
        for criterion in self.order:
            if self.value(first, criterion) != self.value(second, criterion):
                return criterion, self.shown(first, criterion), self.shown(second, criterion)
        raise Stopped("two issues have the same number")

    def tie_words(self, criterion):
        """What to say when a criterion after the first decided: which ones were equal."""
        equal = self.order[:self.order.index(criterion)]
        return " The two are equal on %s, so this is the tie-break." % ", ".join(equal) if equal else ""

    def also_theirs(self, number):
        who = self.issues[number]["assignees"]
        return bool(who["others"]) and not who["me"]

    def short(self, number):
        """A few words for a table: the pending date and the best label."""
        due, label = self.pending_due(number), self.best_label(number)[1]
        return "%s; %s" % ("due `%s`" % due[:10] if due else "no pending date", "`%s`" % label if label else "no label on the list")

    def most_reacted(self):
        """The open issue with the most +1 reactions, or None if none has any. Ties: the lower number."""
        live = [n for n in sorted(self.issues) if not self.excluded_why(n) and self.issues[n]["reactions"] and self.issues[n]["reactions"]["plus_one"] > 0]
        return max(live, key=lambda n: (self.issues[n]["reactions"]["plus_one"], -n)) if live else None


def where_all(ranking, number):
    if number in ranking.ranked:
        return "ranked, place %d" % (ranking.ranked.index(number) + 1)
    if number in ranking.blocked:
        return "ranked last, blocked by %s" % ", ".join(ranking.blocker_names(number))
    if number in ranking.theirs:
        return "ranked last, assigned to someone else"
    return "excluded (%s)" % dict(ranking.excluded).get(number, "not in the local copy").replace("`", "")


# ---------------------------------------------------------------- the recommendation


def issue_lines(r, number, w):
    for criterion in r.order[:-1]:
        w("- Reason, %s: %s." % (criterion, r.shown(number, criterion)))
    if "reactions" not in r.order:
        w("- Shown, and not used: %s." % r.shown(number, "reactions"))
    waiting = sorted(r.named_by.get(number, []))
    if waiting:
        w("- Shown, and not used: %s wait%s for this one. The text (`body`) of each names it as its blocker." % (", ".join(tag(n) for n in waiting), "s" if len(waiting) == 1 else ""))


def write_recommendation(r, rules_name, other=None, other_name=None):
    out = []
    w = out.append
    rules, total = r.rules, len(r.issues)
    w("# Which issue to work on next, from the local copy of the GitHub repository `[owner]/%s`" % r.data["repository"]["name"])
    w("")
    w("Written by `participant/skills/github-next-work/rank.py rank` from a local records file and a rules file. Do not edit it: run it again.")
    w("")
    w("**This is advice.** Nothing here was assigned, labelled, closed or changed. GitHub was not contacted to write this.")
    w("")
    w("- Clock value: `%s`, given with `--now`. The computer's clock was not read. **If that is not the present time, the check for a stale copy below means nothing.**" % r.now.strftime(TIME_FORMAT))
    w("- The local copy was taken at `%s` (`copied_at`), %s before the clock value. A copy is stale when that is more than %d hours." % (r.data["copied_at"], r.age(), LIMIT_HOURS))
    w("- Rules file: `%s`. Label priority: %s. The label that means blocked: %s."
      % (rules_name, ", ".join("`%s`" % s for s in rules["label_priority"]) or "none", "`%s`" % rules["blocked_label"] if rules["blocked_label"] else "none"))
    w("- The criteria, in the rules file's order: %s, then `number`. The first one on which two issues differ decides between them." % ", ".join(r.order[:-1]))
    w("- In the local copy: %d. Ranked: %d. Ranked last: %d (%d blocked, %d assigned to someone else). Excluded: %d."
      % (total, len(r.ranked), len(r.blocked) + len(r.theirs), len(r.blocked), len(r.theirs), len(r.excluded)))
    w("- Issues are named by number. **No title is written here.** Titles are in the local copy, for a person to read on screen, and the ranking never reads them.")
    w("- **Confidence is about the data, not the advice.** High means every field the ranking uses was recorded and the copy is fresh. It does not mean the issue is the right one to do.")
    if r.stale:
        w("")
        w("**WARNING: THE LOCAL COPY IS STALE.** %s. Every issue below carries this warning. Copy the repository again before acting on any of it." % r.stale_words())
    w("")
    w("## Recommendation")
    w("")
    if not r.ranked:
        w("**Nothing.** No issue is ranked: every one is excluded, blocked or assigned to someone else.")
    else:
        top = r.ranked[0]
        w("**%s**. Confidence in the data: %s." % (tag(top), r.confidence_words(top)))
        w("")
        w("Why this one: %s." % "; ".join(r.shown(top, c) for c in r.order[:-1]))
        if len(r.ranked) > 1:
            second = r.ranked[1]
            criterion, mine, theirs = r.decided(top, second)
            w("")
            w("Why it beat the second issue, %s: they first differ on **%s**. For %s, %s. For %s, %s.%s" % (tag(second), criterion, tag(top), mine, tag(second), theirs, r.tie_words(criterion)))
        ahead = [n for n in r.blocked + r.theirs if r.sort_key(n) < r.sort_key(top)]
        if ahead:
            w("")
            w("Issues that would rank above it if they were not ranked last. Unblocking one, or asking about one, may matter more than starting this:")
            w("")
            for n in ahead:
                names = r.blocker_names(n)
                w("- %s: %s; %s." % (tag(n), r.shown(n, "milestone"), ("blocked by " + ", ".join(names) + (", AND assigned to someone else: unblocking it would not make it yours" if r.also_theirs(n) else ""))
                                     if names else "assigned to someone else"))
        if r.stale:
            w("")
            w("WARNING: %s." % r.stale_words())
    w("")
    w("## The issue with the most reactions")
    w("")
    loud = r.most_reacted()
    if loud is None:
        w("No open issue in the local copy has a +1 reaction (`reactions`).")
    else:
        used = "reactions" in r.order
        w("%s has the most: %s. %s" % (tag(loud), r.shown(loud, "reactions"), "This rules file uses reactions as a criterion." if used else "**These rules do not use reactions.** A count of thumbs-up says an issue is popular. It does not say it can be worked on."))
        w("")
        w("Where it stands: **%s**." % where_all(r, loud))
        if loud in r.blocked + r.theirs:
            who = r.issues[loud]["assignees"]
            also = " It is also assigned to someone else: %s." % r.shown(loud, "assignees") if loud in r.blocked and who["others"] and not who["me"] else ""
            w("")
            w("So picking the issue with the most reactions would pick one that cannot be started.%s" % also)
        if r.stale:
            w("")
            w("WARNING: %s." % r.stale_words())
    w("")
    w("## Ranked")
    w("")
    w("Open, an issue and not a pull request, not blocked, and assigned to nobody or to the token's account.")
    w("")
    if r.ranked:
        w("| Place | Issue | Pending date; best label | Confidence in the data | Warning |")
        w("|---|---|---|---|---|")
        for place, number in enumerate(r.ranked, 1):
            w("| %d | %s | %s | %s | %s |" % (place, tag(number), r.short(number), r.confidence(number), "STALE COPY" if r.stale else "-"))
    else:
        w("None.")
    for place, number in enumerate(r.ranked, 1):
        w("")
        w("### %d. %s" % (place, tag(number)))
        w("")
        issue_lines(r, number, w)
        if place == 1:
            w("- It is first because no other ranked issue comes before it on %s." % ", then ".join("`%s`" % FIELD_OF[c] for c in r.order))
        else:
            above = r.ranked[place - 2]
            criterion, theirs, mine = r.decided(above, number)
            w("- It is below %s on **%s**: for %s, %s; for this one, %s.%s" % (tag(above), criterion, tag(above), theirs, mine, r.tie_words(criterion)))
        for b in r.blockers(number):
            w("- No longer blocked by %s: %s." % (tag(b["number"]), b["words"]))
        w("- Confidence in the data: %s." % r.confidence_words(number))
        if r.stale:
            w("- WARNING: %s." % r.stale_words())
    w("")
    w("## Ranked last: never the recommendation")
    w("")
    w("### Blocked")
    w("")
    if not r.blocked:
        w("None.")
        w("")
    for number in r.blocked:
        w("#### %s" % tag(number))
        w("")
        for b in r.blockers(number):
            if b["number"]:
                w("- %s %s: %s." % ("BLOCKED BY" if b["blocking"] else "No longer blocked by", tag(b["number"]), b["words"]))
            else:
                w("- BLOCKED, and the blocker cannot be named: %s." % b["words"])
        if r.also_theirs(number):
            w("- ALSO ASSIGNED TO SOMEONE ELSE: %s. Unblocking it would not make it yours: it would still be ranked last." % r.shown(number, "assignees"))
        for criterion in r.order[:-1]:
            w("- If it were not blocked, %s: %s." % (criterion, r.shown(number, criterion)))
        if "reactions" not in r.order:
            w("- Shown, and not used: %s." % r.shown(number, "reactions"))
        w("- Confidence in the data: %s." % r.confidence_words(number))
        if r.stale:
            w("- WARNING: %s." % r.stale_words())
        w("")
    w("### Assigned to someone else")
    w("")
    if not r.theirs:
        w("None.")
        w("")
    for number in r.theirs:
        w("#### %s" % tag(number))
        w("")
        w("- Ranked last because %s." % r.shown(number, "assignees"))
        for criterion in r.order[:-1]:
            if criterion != "assignees":
                w("- If it were yours, %s: %s." % (criterion, r.shown(number, criterion)))
        if "reactions" not in r.order:
            w("- Shown, and not used: %s." % r.shown(number, "reactions"))
        w("- Confidence in the data: %s." % r.confidence_words(number))
        if r.stale:
            w("- WARNING: %s." % r.stale_words())
        w("")
    w("## Excluded: never recommended")
    w("")
    if not r.excluded:
        w("None.")
    for number, why in r.excluded:
        w("- %s: %s.%s" % (tag(number), why, " WARNING: " + r.stale_words() + "." if r.stale else ""))
    w("")
    w("## Missing fields")
    w("")
    lacking = [(n, r.missing(n)) for n in r.ranked + r.blocked + r.theirs if r.missing(n)]
    if not lacking:
        w("None among the ranked and ranked-last issues.")
    else:
        w("A missing field is never filled in. On the criterion that uses it, the issue goes after every issue that has a value. Each missing field lowers confidence one step.")
        w("")
    for number, gone in lacking:
        w("- %s: %s." % (tag(number), "; ".join(gone)))
    if other is not None:
        w("")
        w("## The same local copy under the rules file `%s`" % other_name)
        w("")
        w("Its criteria, in order: %s, then `number`. Its label priority: %s. Its label that means blocked: %s."
          % (", ".join(other.order[:-1]), ", ".join("`%s`" % s for s in other.rules["label_priority"]) or "none", "`%s`" % other.rules["blocked_label"] if other.rules["blocked_label"] else "none"))
        w("")
        w("| Issue | Place under `%s` | Place under `%s` | |" % (rules_name, other_name))
        w("|---|---|---|---|")
        places = {n: place for place, n in enumerate(r.ranked, 1)}
        moved = 0
        for place, n in enumerate(other.ranked, 1):
            was = places.get(n)
            moved += was != place
            w("| %s | %s | %d | %s |" % (tag(n), was if was else "not ranked", place, "-" if was == place else "moved" if was is None else "moved %s" % ("up" if place < was else "down")))
        w("")
        w("%s The recommendation under `%s` would be %s." % ("Nothing moves." if not moved else "%d issue%s in another place." % (moved, " is" if moved == 1 else "s are"), other_name,
                                                             tag(other.ranked[0]) if other.ranked else "nothing"))
        w("")
        w("This table is a comparison, not a second recommendation. A rules file with another label for blocked blocks other issues, so an issue ranked last above can have a place here.")
        if r.stale:
            w("")
            w("WARNING: %s. It applies to every issue of this table too." % r.stale_words())
    w("")
    w("## What this does not know")
    w("")
    w("- What an issue is about, how large it is, or who is asking. No title is read, and the text is read for one line only.")
    w("- Whether a milestone's date or a label is right.")
    w("- A blocker nobody wrote down as a \"Blocked by\" line or a label.")
    w("- Anything that changed on GitHub after `copied_at`. It does not refresh the copy. It says the copy is stale.")
    w("- Whether anyone has started. GitHub records who is assigned, not who is working.")
    w("- Whether the clock value it was given is the present time.")
    return "\n".join(out) + "\n"


RULES_TEXT = """# Rules for recommending the next GitHub issue

Written by `participant/skills/github-next-work/rank.py rules`. Do not edit it: run it again. These are the rules
the ranking follows, stated from the same file that does the ranking.

**The recommendation is advice.** It assigns nothing, labels nothing, closes nothing and changes nothing on GitHub.
It is worked out from a local copy of the repository's issues, made earlier by `sync.py copy`, which only reads.

## What goes in

- **One local records file.** For each issue and pull request: `number`, `state`, `state_reason`, whether it is a
  pull request (`pull_request`) and whether that pull request was merged (`pull_request.merged_at`), `created_at`,
  `updated_at`, the names of its `labels`, two facts from `assignees` (is the token's account one of them, how many
  others are), its `milestone` (number, `state`, `due_on`), the counts in `reactions`, how many `comments` it has,
  the issue numbers its text names in "Blocked by" lines and how many such lines could not be read whole, GitHub's
  own two counts of what blocks it (`issue_dependencies_summary`), which of these GitHub gave in a shape that could
  not be read, and its title. The title is kept for a person to read on screen. **The ranking never reads a
  title.** The text is not kept.
- **One rules file, written by a person.** The repository's name, the labels that matter in order, the label that
  means blocked, and the order of the criteria. A different rules file gives a different ranking.
- **One clock value,** given with `--now`. The computer's clock is never read. The same records, the same rules file
  and the same clock value always give the same recommendation, byte for byte.

## The three groups

Every issue goes in exactly one.

| Group | When | Field |
|---|---|---|
| **Excluded: never recommended** | It is closed, or it is a pull request | `state`, `pull_request` |
| **Ranked last: never the recommendation** | It is blocked, or it has assignees and the token's account is not one of them | the text's "Blocked by:" lines (`body`), `labels`, `assignees` |
| **Ranked** | Everything else | |

**A closed issue is never recommended.** It is listed under Excluded with the reason, so that it can be seen that it
was read and left out.

## Blocked

An issue is blocked when any of these holds. The reason says which.

1. **Its text has a line that begins `Blocked by`** and names issues of the same repository: `Blocked by: #12`,
   `Blocked by #3, #4 and #5`, or the address of an issue or pull request. Each blocker is looked up **in the local
   copy**. The issue is blocked while any of them has the `state` open. **The blocker is named.** A blocker may be a
   pull request: it blocks until it is merged or closed.
2. **A blocker it names is not in the local copy.** It cannot be checked, so the issue is treated as blocked, and
   the reason says CANNOT CHECK.
3. **A line that begins `Blocked by` holds something that is not a number of this repository.** Treated as blocked:
   `Blocked by: the vendor`, or an issue of another repository, written `owner/name#12`, which the local copy does
   not hold.
4. **It names itself.** Treated as blocked: it cannot wait for itself, so somebody made a mistake, and a person
   should look.
5. **GitHub's own record says so.** `issue_dependencies_summary.blocked_by` is above 0. The copy holds GitHub's
   count and not which issues they are, so the blocker cannot be named. GitHub's documentation does not say what the
   two counts mean. This tool takes `blocked_by` as those still open and `total_blocked_by` as all of them. If that
   is wrong, it is wrong on the side of calling an issue blocked.
6. **The issue has the label the rules file names as meaning blocked.** Blocked; the repository does not say by what.

**What counts as a "Blocked by" line.** The line must BEGIN with the two words, in any capitals, after any list
mark, quote mark, heading mark or emphasis. Characters that cannot be seen are taken out first, so a hidden
character cannot hide the words from the tool while a person still reads them. Then:

- `Blocked by: none`, `n/a`, `nothing` or `-` names no blocker and is not counted at all. An issue template that
  carries such a line blocks nothing.
- Anything inside an HTML comment (`<!-- ... -->`) is not read: a person does not see it either.
- **The words in the middle of a sentence are not seen:** "this is still blocked by the vendor" does not block, and
  neither does "unblocked by last week's fix". That is a choice: prose is not parsed, in either direction.
- A blocker written in other words ("waiting on", "depends on") is not seen.

**A blocker that was closed without being done.** A blocker closed as `not_planned` or `duplicate`, or a pull
request closed without merging, no longer blocks. But what the issue waited for was not delivered. The reason says
so in capitals, it counts as one missing field, and confidence falls a step.

**Blocked and also someone else's.** An issue that is both is listed under Blocked, and says in the same place
that it is also assigned to someone else, so that nobody takes "unblock it" to mean "then it is yours".

**The order inside "ranked last".** Blocked issues first, then issues assigned to someone else. Inside each, the
same order as the ranked issues. It is an order for reading: none of them is recommended.

A blocked issue is ranked last and is never the recommendation. If it would have ranked above the recommendation,
it is listed beside the recommendation, because unblocking it may matter more.

A text can only move **its own issue down**, which moves the issues below it up one place. Nothing written in a
title or a text can move its own issue up, switch off a warning or change a rule: titles are not read, and the only
thing read from a text is that one kind of line. Anyone who can edit an issue can make it look blocked.

**Labels.** The local copy keeps only plain characters of a label's name, and puts a question mark for any other.
A label is matched with the **priority list** with capitals ignored and nothing else: a label with a symbol in it
is not the label without it, so decorating a label gains an issue nothing. The **label that means blocked** is
matched more loosely, with the question marks taken out: "blocked" followed by a symbol still blocks. Both lean
the same way, toward not recommending.

**A ranked issue that others wait for says so.** If the text of a blocked issue names a ranked issue as its
blocker, the ranked issue's entry lists it: "#10 waits for this one". It is shown and not used. It changes no place.

## The order of the ranked issues

The first criterion on which two issues differ decides. There are no weights and no score. This is the order unless
the rules file gives another.

| # | Criterion | Field | Order |
|---|---|---|---|
| 1 | milestone | `milestone.due_on` | Earliest first, so overdue first. No milestone, no due date, or a closed milestone: after every pending date, and equal to each other |
| 2 | labels | `labels` | The issue's best label on the rules file's priority list. A label that is not on the list counts the same as no label |
| 3 | assignees | `assignees` | An issue assigned to the token's account, alone or with others, before an issue assigned to nobody |
| 4 | age | `created_at` | The older issue first |
| | then | `number` | Lower first |

**A milestone's date is the start of its due day.** GitHub keeps one moment for a milestone, and shows it as a
day. For 24 hours after that moment the reason says DUE NOW. After that it says OVERDUE. The order uses the moment
itself. "Overdue" is not a group of its own: it is only the earliest dates.

**Ages and distances are cut down, not rounded.** "3 days" means at least three whole days and less than four.

**Reactions are shown and not used.** The count of +1 in `reactions` is written beside every issue, and the
recommendation says where the most-reacted open issue stands. A rules file may put `reactions` in its order, larger
count first. The rules written here do not, because a popular issue can be blocked, stale or someone else's.

## Ties

**A tie on one criterion is broken by the next one.** The last is the issue's `number`, lower first. No two issues
of a repository have the same number, so there is never an undecided tie, and the order never depends on the order
of the issues in the file. Where a later criterion decided, the reason names the criteria on which the two issues
are equal and says "this is the tie-break".

## Missing fields

- A missing field is **never filled in** and never guessed.
- On that criterion the issue goes **after every issue that has a value**.
- **Confidence falls one step for each:** no pending milestone date, no label on the priority list, no assignee,
  a blocker that was closed without being done, and GitHub's own count of blockers given in a shape that could not
  be read. High, then medium, then low. The scale stops at low.
- Ranked issues and ranked-last issues each have a confidence. Excluded ones do not: nothing is advised about them.
- "No pending milestone date" is one of: no milestone; a milestone with no due date; a milestone that is closed. The
  reason says which.
- Every missing field is listed under "Missing fields" in the recommendation, and in the issue's own reasons.
- A field GitHub gave in a shape that could not be read when the copy was made is reported as "could not be read",
  and lowers confidence the same way.

Confidence says how complete and how fresh the data is. **It does not say the advice is good.**

## A stale local copy

- The local copy is **stale** when its `copied_at` is more than **24 hours** before the clock value. Exactly 24
  hours is not stale. One second more is.
- When it is stale, **every issue carries a warning**: the recommendation, every ranked issue, every issue ranked
  last and every excluded one. The warning says how old the copy is and what may have changed.
- A stale copy costs an issue one step of confidence, unless it is at low already.
- A recommendation is still written. It says to copy the repository again before acting on it.
- `copied_at` is a field of the local file, not of GitHub. Every other reason cites a GitHub field.

## What every reason must have

**Each reason names the recorded field it came from.** A reason with no field behind it is not written.

## What the rules do not do

- They do not weigh a date against a label. The order is strict, and another rules file gives another answer. An
  urgent bug with no milestone ranks below a small task whose milestone has a date.
- They do not know what an issue is about, how large it is, or who is asking.
- They do not know a blocker that nobody wrote down as a "Blocked by" line, a label, or one of GitHub's own
  "blocked by" relationships. For those relationships they know how many, and not which.
- They do not lift an issue because others wait for it. That is shown, and a person weighs it.
- They do not know whether anyone has started. GitHub records who is assigned, not who is working.
- They do not refresh a stale copy, and they cannot tell whether the clock value they were given is the real time.
"""


def rules_text(rules, name):
    if rules is None:
        return RULES_TEXT
    return RULES_TEXT + """
## What the rules file `%s` says

- Repository: `[owner]/%s`.
- Label priority: %s.
- The label that means blocked: %s.
- The order of the criteria: %s, then `number`.
""" % (name, rules["repository"], ", ".join("`%s`" % s for s in rules["label_priority"]) or "none", "`%s`" % rules["blocked_label"] if rules["blocked_label"] else "none", ", ".join(rules["order"]))


def same_file(a, b):
    """Whether two paths name one file, also when one is spelled with other capitals or another form of an accent."""
    try:
        if os.path.samefile(a, b):
            return True
    except OSError:
        pass
    a, b = (unicodedata.normalize("NFC", os.path.realpath(p)).casefold() for p in (a, b))
    return a == b


HEADS = ("# Which issue to work on next", "# Rules for recommending the next GitHub issue")


def check_places(out, log):
    """--out is a .md file that is new or was written by this program. --log is a .txt file. So neither can write
    over a records file, a rules file, an allowlist, a program or anything else that was there."""
    if out and not out.endswith(".md"):
        raise Stopped("--out names a file whose name must end in .md")
    if log and not log.endswith(".txt"):
        raise Stopped("--log names a file whose name must end in .txt")
    if log and os.path.lexists(log):
        try:
            with open(log, encoding="utf-8") as f:
                mine = f.read(60).startswith(OWN_LOGS)
        except (OSError, ValueError):
            mine = False
        if not mine:
            raise Stopped("--log names a file that is there already and is not a log of this program. It is not written over")
    if out and os.path.lexists(out):
        try:
            with open(out, encoding="utf-8") as f:
                ok = f.read(60).startswith(HEADS)
        except (OSError, ValueError):
            ok = False
        if not ok:
            raise Stopped("--out names a file that is there already and was not written by this program. It is not written over")


def write_text(path, text):
    try:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    except OSError as err:
        raise Stopped("a file could not be written where it was asked for (%s)" % type(err).__name__)


def cmd_rank(args):
    inputs = [args.records, args.rules] + ([args.also_rules] if args.also_rules else [])
    outputs = [p for p in (args.out, args.log) if p]
    if any(same_file(o, i) for o in outputs for i in inputs) or (len(outputs) == 2 and same_file(*outputs)):
        args.log = None
        raise Stopped("--out or --log names a file this run reads, or the two name one file. The records and the rules are never written over")
    check_places(args.out, args.log)
    data, rules = load(args.records), load_rules(args.rules)
    ranking = Ranking(data, rules, parse_now(args.now))
    other = Ranking(data, load_rules(args.also_rules), ranking.now) if args.also_rules else None
    text = write_recommendation(ranking, file_name(args.rules), other, file_name(args.also_rules) if other else None)
    if args.out:
        write_text(args.out, text)
    say("RANKED from the local copy, clock value %s. %s GitHub was not contacted."
        % (args.now, "Nothing was changed anywhere but the recommendation file." if args.out else "No recommendation file was asked for (--out), so nothing was written."))
    say("Recommendation: %s" % ("%s. Confidence in the data: %s" % (tag(ranking.ranked[0]), ranking.confidence(ranking.ranked[0])) if ranking.ranked else "nothing"))
    if ranking.stale:
        say("WARNING: THE LOCAL COPY IS STALE. It was taken %s before the clock value. Every issue carries this warning. Copy the repository again." % ranking.age())
    for place, number in enumerate(ranking.ranked, 1):
        say("  %2d. %-5s %-46s confidence in the data %-6s %s" % (place, tag(number), ranking.short(number).replace("`", ""), ranking.confidence(number), "STALE COPY" if ranking.stale else ""))
    for number in ranking.blocked:
        say("  last, blocked        %-5s by %s%s" % (tag(number), ", ".join(ranking.blocker_names(number)), "  STALE COPY" if ranking.stale else ""))
    for number in ranking.theirs:
        say("  last, someone else's %-5s%s" % (tag(number), "  STALE COPY" if ranking.stale else ""))
    for number, why in ranking.excluded:
        say("  excluded             %-5s %s%s" % (tag(number), why.replace("`", ""), "  STALE COPY" if ranking.stale else ""))
    loud = ranking.most_reacted()
    if loud is not None:
        say("Most +1 reactions among open issues: %s (%d). It is %s.%s" % (tag(loud), ranking.issues[loud]["reactions"]["plus_one"], where_all(ranking, loud),
                                                                         "" if "reactions" in ranking.order else " These rules do not use reactions."))
    say("sha256 of the recommendation: %s" % hashlib.sha256(text.encode("utf-8")).hexdigest())
    say("sha256 of the records file:   %s" % file_sha(args.records))
    say("sha256 of the rules file:     %s" % file_sha(args.rules))
    if args.show_titles:
        say("", saved=False)
        say("TITLES, shown on this screen only. They are not in the recommendation file or in any log, and the ranking did not read them.", saved=False)
        for number in ranking.ranked + ranking.blocked + ranking.theirs:
            say("  %-5s %s" % (tag(number), json.dumps(shown_title(ranking.issues[number]["title"]), ensure_ascii=False)), saved=False)
    return 0


def cmd_diff(args):
    rules = load_rules(args.rules)
    before = Ranking(load(args.before), rules, parse_now(args.now_before))
    after = Ranking(load(args.after), rules, parse_now(args.now_after))
    say("WHAT CHANGED between two rankings of two local copies, under one rules file. This reads files and changes nothing.")
    say("Recommendation before: %s. After: %s." % (tag(before.ranked[0]) if before.ranked else "nothing", tag(after.ranked[0]) if after.ranked else "nothing"))
    for which, r in (("BEFORE", before), ("AFTER", after)):
        if r.stale:
            say("WARNING: THE LOCAL COPY CALLED %s IS STALE at its clock value. %s." % (which, r.stale_words()))

    def facts(r, number):
        """Everything about an issue that the ranking uses, as (field, words). A change in any of these is a reason."""
        c = r.issues[number]
        who, stone, best = c["assignees"], c["milestone"], r.best_label(number)[1]
        return [("`state`", c["state"] + (" (`state_reason` %s)" % c["state_reason"] if c["state_reason"] else "")), ("`pull_request`", "present" if c["pull"] else "absent"),
                ("`milestone`", "not set" if stone is None else "milestone %d, %s, `due_on` %s" % (stone["number"], stone["state"], "`%s`" % stone["due_on"] if stone["due_on"] else "not set")),
                ("`labels`", "%s, of %d label%s%s" % ("`%s` as the best on the priority list" % best if best else "none on the priority list", len(c["labels"]) + c["labels_unnamed"],
                                                      "" if len(c["labels"]) + c["labels_unnamed"] == 1 else "s",
                                                      ", the label that means blocked among them" if r.rules["blocked_label"] and plain(r.rules["blocked_label"]) in [plain(n) for n in c["labels"]] else "")),
                ("`assignees`", "%s and %d other%s" % ("the token's account" if who["me"] else "not the token's account", who["others"], "" if who["others"] == 1 else "s")),
                ("`created_at`", "`%s`" % c["created_at"]), ("`reactions`", "not read" if c["reactions"] is None else "%d +1" % c["reactions"]["plus_one"]),
                ("the text's \"Blocked by\" lines (`body`), and GitHub's own count", "%s%s%s" % (", ".join(tag(n) for n in c["blocked_by"]) or "none", " and %d that cannot be read" % c["blocked_by_unreadable"] if c["blocked_by_unreadable"] else "",
                                                                                               "; `issue_dependencies_summary.blocked_by` %d" % c["native_blocked"]["open"] if c["native_blocked"] else ""))]

    def standing(r, number):
        """What decides where an issue is: its group, what blocks it, and its value on each criterion."""
        group = "ranked" if number in r.ranked else "blocked" if number in r.blocked else "theirs" if number in r.theirs else "excluded"
        return {"group": group, "blocking": sorted(str(b["number"]) + b["words"][:40] for b in r.blockers(number) if b["blocking"]), "values": {c: r.value(number, c) for c in r.order}}

    USES = {"`state`": (), "`pull_request`": (), "`milestone`": ("milestone",), "`labels`": ("labels",), "`assignees`": ("assignees",), "`created_at`": ("age",), "`reactions`": ("reactions",)}

    def is_why(name, was, now):
        """Whether a changed field is a reason the issue is somewhere else: it changed the group, what blocks it, or a value the order uses."""
        if name in ("`state`", "`pull_request`"):
            return True
        if name.startswith("the text"):
            return was["blocking"] != now["blocking"]
        moved = any(was["values"].get(c) != now["values"].get(c) for c in USES[name])
        if name == "`labels`":
            return moved or was["blocking"] != now["blocking"]
        if name == "`assignees`":
            return moved or (was["group"] == "theirs") != (now["group"] == "theirs")
        return moved

    changed = 0
    everything = sorted(set(before.issues) | set(after.issues))
    for number in everything:
        was, now = (where_all(before, number) if number in before.issues else "not in the local copy"), (where_all(after, number) if number in after.issues else "not in the local copy")
        if was == now:
            continue
        changed += 1
        say("")
        say("%s: was %s. Now %s." % (tag(number), was, now))
        if number not in before.issues or number not in after.issues:
            say("  why: the issue is in only one of the two local copies.")
            continue
        told, aside = False, []
        related = [number] + sorted(set(b["number"] for r in (before, after) for b in r.blockers(number) if b["number"] and b["number"] != number))
        for other in related:
            if other not in before.issues or other not in after.issues:
                if other != number:
                    told = True
                    say("  why: its blocker %s is in only one of the two local copies." % tag(other))
                continue
            for (name, x), (_, y) in zip(facts(before, other), facts(after, other)):
                if x == y:
                    continue
                if other != number:
                    if name == "`state`":
                        told = True
                        say("  why: for its blocker %s, %s was %s and is now %s." % (tag(other), name, x, y))
                elif is_why(name, standing(before, number), standing(after, number)):
                    told = True
                    say("  why: for the issue itself, %s was %s and is now %s." % (name, x, y))
                elif name != "`reactions`" or "reactions" in before.order:
                    aside.append("  also changed, and NOT why: for the issue itself, %s was %s and is now %s. That changes neither its group nor its value on any criterion." % (name, x, y))
        if not told:
            say("  why: nothing about the issue itself that decides its place changed. Its place changed because an issue around it moved.")
        for line in aside:
            say(line)
    say("")
    say("%d issue%s changed group or place. %d did not." % (changed, "" if changed == 1 else "s", len(everything) - changed))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Rank the open issues of a GitHub repository from a local copy. Advice only.")
    commands = parser.add_subparsers(dest="command", required=True)
    rank = commands.add_parser("rank")
    rank.add_argument("--records", required=True)
    rank.add_argument("--rules", required=True, help="the rules file: label priority, order of criteria")
    rank.add_argument("--now", help="the clock value, as 2026-12-01T09:00:00Z")
    rank.add_argument("--also-rules", help="also show the places under this other rules file")
    rank.add_argument("--out", help="write the recommendation here")
    rank.add_argument("--log", help="save the output here, without titles")
    rank.add_argument("--show-titles", action="store_true", help="print the issues' titles on screen. Never saved")
    rules = commands.add_parser("rules")
    rules.add_argument("--rules")
    rules.add_argument("--out")
    diff = commands.add_parser("diff")
    for name in ("--before", "--now-before", "--after", "--now-after", "--rules"):
        diff.add_argument(name, required=True)
    diff.add_argument("--log")
    args = parser.parse_args(argv)
    del LINES[:]
    try:
        if args.command == "rules":
            text = rules_text(load_rules(args.rules) if args.rules else None, file_name(args.rules) if args.rules else None)
            if args.out:
                check_places(args.out, None)
                write_text(args.out, text)
            else:
                sys.stdout.write(text)
            return 0
        code = cmd_rank(args) if args.command == "rank" else cmd_diff(args)
    except Stopped as reason:
        del LINES[:]
        say("STOPPED: %s." % reason)
        say("Nothing was written.")
        code = 2
    text = "\n".join(shown for shown, _ in LINES)
    try:
        print(text)
    except UnicodeEncodeError:                       # a terminal that cannot show a character of a title: the output is not lost to that
        encoding = getattr(sys.stdout, "encoding", None) or "ascii"
        print(text.encode(encoding, "backslashreplace").decode(encoding, "replace"))
    log = getattr(args, "log", None)
    if log:
        try:
            if args.command == "diff" and any(same_file(log, p) for p in (args.before, args.after, args.rules)):
                raise Stopped("--log names a file this run reads")
            check_places(None, log)
            write_text(log, "\n".join(saved for _, saved in LINES if saved is not None) + "\n")
        except Stopped:
            print("\nTHE OUTPUT ABOVE COULD NOT BE SAVED where --log said. What it says stands.")
    return code


if __name__ == "__main__":
    sys.exit(main())
