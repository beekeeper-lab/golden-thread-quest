#!/usr/bin/env python3
"""Ranks the open cards of a Trello board from a LOCAL COPY, and writes a recommendation a person can argue with.

    rank.py rank  --records RECORDS.json --rules RULES.json --now TIME [--also-rules RULES.json] [--out FILE] [--log FILE] [--show-titles]
    rank.py rules [--rules RULES.json] [--out FILE]
    rank.py diff  --before RECORDS.json --now-before TIME --after RECORDS.json --now-after TIME --rules RULES.json

IT GIVES ADVICE. It moves nothing, assigns nothing and changes nothing. It contacts nothing: this file imports no
network code. It reads one records file, written earlier by `sync.py copy`, and one rules file written by a person.

THE CLOCK IS AN INPUT. --now is required, as 2026-12-01T09:00:00Z. The computer's clock is never read, so the same
records, the same rules file and the same --now always give the same recommendation, byte for byte.

THE RULES FILE is a person's. It names the board, the board's stages in order (each the exact name of one open list),
the labels that matter in order of priority, the label that means "blocked", and the order of the criteria:

    {"format": "trello-next-work-rules/1", "board": "<board id>", "stages": ["To do", "Doing", "Review", "Done"],
     "label_priority": ["bug", "feature"], "blocked_label": "blocked",
     "order": ["stage", "due", "labels", "members", "checklist", "position"]}

A different rules file gives a different ranking. Nothing about a board is written in this program.

EVERY CARD GOES IN EXACTLY ONE OF THREE GROUPS.

    Excluded       never recommended: the card is archived (`closed`), its list is archived, its list is not one of
                   the stages, or it is in the LAST stage
    Ranked last    never the recommendation: the card is BLOCKED, or it has members and the token's member is not one
    Ranked         everything else. The first ranked card is the recommendation

BLOCKED means one of three things, and the reason says which.
    1. The description had a line "Blocked by: <short link>". The blocker is looked up IN THE LOCAL COPY. The card is
       blocked unless the blocker is archived or in the last stage. The blocker is named. A blocker that is not in
       the local copy cannot be checked, and the card is treated as blocked.
    2. The description had a line that says "blocked by" and could not be read as a short link. Treated as blocked.
    3. The card has the label the rules file names as meaning blocked. The board does not say by what.
A description can only move ITS OWN card down this way, which moves the cards below it up one place. Nothing in a
title or a description can move its own card up, switch off a warning or change a rule.

THE ORDER of the ranked cards. The first criterion on which two cards differ decides. No weights, no score.

    stage      `idList`: a card in a stage after the first (started) comes before a card in the first stage
    due        `due`, earliest first, so overdue first. No due date: after every card that has one. A due date
               marked complete (`dueComplete`) is not pending and is treated the same as none
    labels     `labels`: the card's best label on the rules file's priority list. None on the list: last
    members    `idMembers`: a card the token's member is on comes before a card with no member
    checklist  `badges`: the larger share of checklist items ticked comes first. No checklist item: last
    position   `pos`: the card's place in its own list, counted from the top. A signal, not an order: it is the
               last criterion because the top of one list is not comparable with the top of another
    then `id`  Trello's id, lower first. Its first eight characters are the time the card was made, so this is
               "older card first". Ids are never equal, so this always decides

MISSING FIELDS are never filled in. No due date, no label on the priority list, no member and no checklist each
lower confidence one step: high, medium, low. So does a stale copy. Confidence says how complete and how fresh the
data is. It does not say the advice is good.

STALE. The local copy is stale when its `copied_at` is more than 24 hours before --now. Then EVERY card carries a
warning, the recommendation included. `copied_at` is a field of the local file, not of Trello, and is said to be.

TITLES ARE NEVER READ BY THE RANKING. The local copy holds them so that a person can recognise a card on screen:
--show-titles prints them at the end. They are never written to --out or to --log. Cards are named by short link,
the eight characters in the card's address: https://trello.com/c/<short link>.

A label on a card is matched with a label in the rules file with capitals ignored and with the question marks that
sync.py puts in place of other characters taken out.

--out must end in .md and --log in .txt, and --out is not written over unless this program wrote it.

Exit codes: 0 ranked, and written if --out was given; 2 nothing written (no clock value, files that cannot be read, rules that do not fit the copy).
"""
import argparse
import datetime
import fractions
import hashlib
import json
import os
import re
import sys
import unicodedata

FORMAT = "trello-next-work/1"
RULES_FORMAT = "trello-next-work-rules/1"
LIMIT_HOURS = 24
CRITERIA = ("stage", "due", "labels", "members", "checklist", "position")
FIELD_OF = {"stage": "idList", "due": "due", "labels": "labels", "members": "idMembers", "checklist": "badges", "position": "pos", "id": "id"}
LEVELS = ("high", "medium", "low")
TRELLO_ID = re.compile(r"[0-9a-f]{24}")
SHORT = re.compile(r"[A-Za-z0-9]{8}")
NAME = re.compile(r"[A-Za-z0-9 ._/()'-]{1,40}")       # a name as a rules file may give it
COPIED_NAME = re.compile(r"[A-Za-z0-9 ._/()'?-]{1,40}")      # a name as sync.py leaves it: a question mark stands for any other character
FILE_NAME = re.compile(r"[A-Za-z0-9._-]{1,80}")
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
NEVER = "9999"

LINES = []      # each is (what is shown on screen, what is saved; None for "not saved")


class Stopped(Exception):
    """Nothing was written. The message is the reason."""


def say(text="", saved=True):
    LINES.append((text, text if saved else None))


def parse_now(text):
    try:
        return datetime.datetime.strptime(text or "", TIME_FORMAT)
    except ValueError:
        raise Stopped("--now is the clock value, as 2026-12-01T09:00:00Z. It is required: the computer's clock is never read")


def a_time(value):
    """A time exactly as sync.py writes it, so that two of them compare as text in time order."""
    try:
        return isinstance(value, str) and value.isascii() and datetime.datetime.strptime(value, TIME_FORMAT).strftime(TIME_FORMAT) == value
    except ValueError:
        return False


def copied_name(value):
    return isinstance(value, str) and bool(COPIED_NAME.fullmatch(value)) and value == value.strip()


def plain(name):
    """The form in which a label on a card is compared with a label in the rules file: capitals ignored, and the
    question marks that stand for characters sync.py replaced taken out. So a label "Blocked" followed by a symbol
    still reads as the label "blocked"."""
    return " ".join(name.replace("?", " ").split()).casefold()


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
        ok = (isinstance(rules, dict) and set(rules) <= {"format", "board", "stages", "label_priority", "blocked_label", "order", "note"} and rules["format"] == RULES_FORMAT
              and isinstance(rules["board"], str) and bool(TRELLO_ID.fullmatch(rules["board"]))
              and isinstance(rules["stages"], list) and 2 <= len(rules["stages"]) <= 10 and all(a_name(s) for s in rules["stages"]) and len(set(rules["stages"])) == len(rules["stages"])
              and isinstance(rules["label_priority"], list) and len(rules["label_priority"]) <= 20 and all(a_name(s) for s in rules["label_priority"])
              and len(set(s.casefold() for s in rules["label_priority"])) == len(rules["label_priority"])
              and (rules["blocked_label"] is None or a_name(rules["blocked_label"]))
              and (rules["blocked_label"] is None or rules["blocked_label"].casefold() not in [s.casefold() for s in rules["label_priority"]])
              and isinstance(rules["order"], list) and sorted(rules["order"]) == sorted(CRITERIA))
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        ok = False
    if not ok:
        raise Stopped("the rules file cannot be read as rules of format %s. It needs: board, stages (2 to 10 plain names, each once), label_priority, blocked_label, and order, "
                      "which is these six in the order wanted: %s" % (RULES_FORMAT, ", ".join(CRITERIA)))
    return rules


def load(path):
    """The records, checked field by field, so that nothing later meets a value it cannot handle."""
    def card(c):
        return (isinstance(c, dict) and isinstance(c["id"], str) and bool(TRELLO_ID.fullmatch(c["id"])) and isinstance(c["short"], str) and bool(SHORT.fullmatch(c["short"]))
                and isinstance(c["title"], str) and isinstance(c["list_id"], str) and bool(TRELLO_ID.fullmatch(c["list_id"])) and isinstance(c["closed"], bool)
                and isinstance(c["pos"], (int, float)) and not isinstance(c["pos"], bool) and c["pos"] == c["pos"] and abs(c["pos"]) != float("inf")
                and (c["due"] is None or a_time(c["due"])) and isinstance(c["due_complete"], bool)
                and isinstance(c["labels"], list) and all(copied_name(n) for n in c["labels"]) and isinstance(c["labels_unnamed"], int) and c["labels_unnamed"] >= 0
                and isinstance(c["members"]["me"], bool) and isinstance(c["members"]["others"], int) and not isinstance(c["members"]["others"], bool) and c["members"]["others"] >= 0
                and (c["checklist"] is None or (all(isinstance(c["checklist"][k], int) and not isinstance(c["checklist"][k], bool) for k in ("items", "ticked"))
                                                and 0 <= c["checklist"]["ticked"] <= c["checklist"]["items"]))
                and isinstance(c["blocked_by"], list) and all(isinstance(s, str) and SHORT.fullmatch(s) for s in c["blocked_by"])
                and isinstance(c["blocked_by_unreadable"], int) and not isinstance(c["blocked_by_unreadable"], bool) and c["blocked_by_unreadable"] >= 0
                and isinstance(c["unread"], list) and all(u in ("due", "checklist", "dueComplete") for u in c["unread"]))

    try:
        data = read_json(path)
        ok = (data["format"] == FORMAT and bool(TRELLO_ID.fullmatch(data["board"]["id"])) and a_time(data["copied_at"])
              and isinstance(data["lists"], list) and bool(data["lists"])
              and all(isinstance(row, dict) and bool(TRELLO_ID.fullmatch(row["id"])) and copied_name(row["name"]) and isinstance(row["closed"], bool) for row in data["lists"])
              and len(set(row["id"] for row in data["lists"])) == len(data["lists"])
              and isinstance(data["cards"], list) and all(card(c) for c in data["cards"])
              and len(set(c["id"] for c in data["cards"])) == len(data["cards"]) and len(set(c["short"] for c in data["cards"])) == len(data["cards"]))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        ok = False
    if not ok:
        raise Stopped("the records file cannot be read as records of format %s: a field is missing or is not of the shape sync.py writes, or one card is there twice" % FORMAT)
    return data


def span(delta):
    seconds = int(abs(delta.total_seconds()))
    if seconds >= 172800:
        return "%d days" % (seconds // 86400)
    if seconds >= 7200:
        return "%d hours" % (seconds // 3600)
    return "%d minute%s" % (seconds // 60, "" if seconds // 60 == 1 else "s")


def nth(number):
    return "%d%s" % (number, "th" if 10 <= number % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th"))


class Ranking:
    """Everything worked out from one records file, one rules file and one clock value. Nothing here reads a clock,
    a network or a card's title."""

    def __init__(self, data, rules, now):
        self.data, self.rules, self.now = data, rules, now
        if rules["board"] != data["board"]["id"]:
            raise Stopped("the rules file is for another board than the local copy")
        self.copied = datetime.datetime.strptime(data["copied_at"], TIME_FORMAT)
        if self.copied > now:
            raise Stopped("the clock value is earlier than the local copy (`copied_at` %s), so ages cannot be worked out" % data["copied_at"])
        self.stale = now - self.copied > datetime.timedelta(hours=LIMIT_HOURS)
        self.lists = {row["id"]: row for row in data["lists"]}
        self.stage_of = {}                               # list id -> the stage's number, 0 first
        for number, stage in enumerate(rules["stages"]):
            found = [row["id"] for row in data["lists"] if row["name"] == stage and not row["closed"]]
            if len(found) != 1:
                raise Stopped("the rules file names the stage \"%s\", and the local copy has %d open lists of exactly that name. Each stage must be one open list" % (stage, len(found)))
            self.stage_of[found[0]] = number
        self.last = len(rules["stages"]) - 1
        self.cards = {c["short"]: c for c in data["cards"]}
        self.priority = [plain(name) for name in rules["label_priority"]]
        self.order = tuple(rules["order"]) + ("id",)
        self.place = {}                                  # short -> (place from the top among the open cards of its list, how many)
        for list_id in self.lists:
            inside = sorted((c for c in data["cards"] if c["list_id"] == list_id and not c["closed"]), key=lambda c: (c["pos"], c["id"]))
            for c in inside:                             # cards with one `pos` share a place: `pos` cannot tell them apart
                self.place[c["short"]] = (1 + sum(1 for other in inside if other["pos"] < c["pos"]), len(inside))
        self.excluded, self.blocked, self.theirs, self.ranked = [], [], [], []
        for short in sorted(self.cards, key=lambda s: self.cards[s]["id"]):
            why = self.excluded_why(short)
            if why:
                self.excluded.append((short, why))
            elif any(b["blocking"] for b in self.blockers(short)):
                self.blocked.append(short)
            elif self.cards[short]["members"]["others"] and not self.cards[short]["members"]["me"]:
                self.theirs.append(short)
            else:
                self.ranked.append(short)
        for group in (self.ranked, self.blocked, self.theirs):
            group.sort(key=self.sort_key)

    # ------------------------------------------------------------ facts about one card

    def excluded_why(self, short):
        card = self.cards[short]
        row = self.lists.get(card["list_id"])
        if card["closed"]:
            return "`closed` is true: the card is archived"
        if row is None:
            return "`idList` is a list that is not in the local copy"
        if row["closed"]:
            return "`idList` is an archived list"
        if card["list_id"] not in self.stage_of:
            return "`idList` is a list that is not one of the stages in the rules file"
        if self.stage_of[card["list_id"]] == self.last:
            return "`idList` is `%s`, the last stage" % self.rules["stages"][self.last]
        return None

    def where(self, short):
        """A card's place in words: its stage, and its place in that list."""
        card = self.cards[short]
        if card["closed"]:
            return "archived"
        row = self.lists.get(card["list_id"])
        if row is not None and row["closed"]:
            return "in an archived list"
        if row is None or card["list_id"] not in self.stage_of:
            return "in a list that is not a stage"
        number, of = self.place[short]
        return "in `%s`, %s of %d from the top" % (self.rules["stages"][self.stage_of[card["list_id"]]], nth(number), of)

    def blockers(self, short):
        """Everything that says this card is blocked: [{"short" or None, "blocking", "words"}]."""
        card, found = self.cards[short], []
        for other in card["blocked_by"]:
            blocker = self.cards.get(other)
            if other == short:
                found.append({"short": other, "blocking": True, "words": "the description (`desc`) has a \"Blocked by\" line that names the card itself, so it is treated as blocked"})
            elif blocker is None:
                found.append({"short": other, "blocking": True, "words": "CANNOT CHECK: the description (`desc`) names it, and no card with that short link is in the local copy, so it is treated as still blocking"})
            elif blocker["closed"]:
                found.append({"short": other, "blocking": False, "words": "the description (`desc`) names it, and its `closed` is true: it is archived"})
            elif self.stage_of.get(blocker["list_id"]) == self.last and not self.lists[blocker["list_id"]]["closed"]:
                found.append({"short": other, "blocking": False, "words": "the description (`desc`) names it, and its `idList` is `%s`, the last stage" % self.rules["stages"][self.last]})
            else:
                found.append({"short": other, "blocking": True, "words": "the description (`desc`) names it, and its `idList` puts it %s, which is not the last stage" % self.where(other)})
        if card["blocked_by_unreadable"]:
            found.append({"short": None, "blocking": True, "words": "%s \"blocked by\" in the description (`desc`) and could not be read as a short link, so the card is treated "
                          "as blocked. The board does not say by what in a form that can be checked" % ("1 line says" if card["blocked_by_unreadable"] == 1 else "%d lines say" % card["blocked_by_unreadable"])})
        label = self.rules["blocked_label"]
        if label is not None and plain(label) in [plain(name) for name in card["labels"]]:
            found.append({"short": None, "blocking": True, "words": "`labels` has the label `%s`, which the rules file takes to mean blocked. The board does not say by what" % label})
        return found

    def pending_due(self, short):
        card = self.cards[short]
        return None if card["due_complete"] else card["due"]

    def best_label(self, short):
        """The place on the priority list of the card's best label, and its name as the rules file writes it; or (None, None)."""
        have = [plain(name) for name in self.cards[short]["labels"]]
        for number, name in enumerate(self.priority):
            if name in have:
                return number, self.rules["label_priority"][number]
        return None, None

    def missing(self, short):
        """Every field the ranking wanted and did not have, in words that name the field."""
        card, gone = self.cards[short], []
        if "due" in card["unread"]:
            gone.append("`due` could not be read when the copy was made")
        elif card["due"] is None:
            gone.append("`due` is not set")
        elif "dueComplete" in card["unread"]:
            gone.append("`dueComplete` could not be read when the copy was made, so the due date is taken as pending")
        if self.best_label(short)[0] is None:
            gone.append("`labels` has no label on the priority list")
        if not card["members"]["me"] and not card["members"]["others"]:
            gone.append("`idMembers` is empty")
        if card["checklist"] is None:
            gone.append("`badges` did not give the checklist counts when the copy was made")
        elif card["checklist"]["items"] == 0:
            gone.append("`badges.checkItems` is 0: no checklist item")
        return gone

    def because(self, short):
        return self.missing(short) + (["the local copy is stale (`copied_at`)"] if self.stale else [])

    def confidence(self, short):
        return LEVELS[min(len(self.because(short)), 2)]

    def confidence_words(self, short):
        why = self.because(short)
        return "%s%s" % (self.confidence(short), ", because " + "; ".join(why) if why else ": every field the ranking uses was recorded and the copy is fresh")

    def stale_words(self):
        return ("STALE COPY: `copied_at` is `%s`, %s before the clock value. The limit is %d hours. The card's list, its due date, its blockers and who is on it "
                "may have changed since. `copied_at` is a field of the local file, not of Trello" % (self.data["copied_at"], self.age(), LIMIT_HOURS))

    def age(self):
        """How old the copy is, never rounded down onto the limit itself."""
        delta = self.now - self.copied
        return ("just over " if self.stale and delta < datetime.timedelta(hours=LIMIT_HOURS + 1) else "") + span(delta)

    # ------------------------------------------------------------ the order

    def value(self, short, criterion):
        card = self.cards[short]
        if criterion == "stage":
            return 1 if self.stage_of.get(card["list_id"]) == 0 else 0
        if criterion == "due":
            return self.pending_due(short) or NEVER
        if criterion == "labels":
            number = self.best_label(short)[0]
            return len(self.priority) if number is None else number
        if criterion == "members":
            return 0 if card["members"]["me"] else 1
        if criterion == "checklist":
            done = card["checklist"]
            return (0, -fractions.Fraction(done["ticked"], done["items"])) if done and done["items"] else (1, 0)
        if criterion == "position":
            return self.place.get(short, (10 ** 9, 0))[0]
        return card["id"]

    def sort_key(self, short):
        return tuple(self.value(short, criterion) for criterion in self.order)

    def shown(self, short, criterion):
        """A criterion's value for a card, in words that name the recorded field."""
        card = self.cards[short]
        if criterion == "stage":
            number = self.stage_of.get(card["list_id"])
            if number is None:
                return "`idList` is a list that is not a stage"
            return "`idList` is the list `%s`, stage %d of %d: %s" % (self.rules["stages"][number], number + 1, self.last + 1,
                                                                       "not started" if number == 0 else "the last stage" if number == self.last else "started")
        if criterion == "due":
            if "due" in card["unread"]:
                return "`due` could not be read when the copy was made"
            if card["due"] is None:
                return "`due` is not set"
            if card["due_complete"]:
                return "`due` is `%s` and `dueComplete` is true, so the date is not pending and is not used" % card["due"]
            delta = datetime.datetime.strptime(card["due"], TIME_FORMAT) - self.now
            unsure = " (`dueComplete` could not be read when the copy was made, so the date is taken as pending)" if "dueComplete" in card["unread"] else ""
            return "`due` is `%s`, %s%s" % (card["due"], "OVERDUE: %s BEFORE the clock value" % span(delta) if delta.total_seconds() < 0 else "%s after the clock value" % span(delta), unsure)
        if criterion == "labels":
            number, name = self.best_label(short)
            blocked = self.rules["blocked_label"]
            others = (len([n for n in card["labels"] if blocked is None or plain(n) != plain(blocked)]) + card["labels_unnamed"] - (0 if number is None else 1))
            extra = " (and %d other label%s, not used)" % (others, "" if others == 1 else "s") if others else ""
            if number is None:
                return "`labels` has no label on the priority list%s" % extra
            return "`labels` has `%s`, number %d of %d on the priority list%s" % (name, number + 1, len(self.priority), extra)
        if criterion == "members":
            who = card["members"]
            if who["me"]:
                return "`idMembers` has the token's member%s" % (" and %d other%s" % (who["others"], "" if who["others"] == 1 else "s") if who["others"] else "")
            return "`idMembers` is empty: nobody is on the card" if not who["others"] else "`idMembers` has %d member%s and not the token's member" % (who["others"], "" if who["others"] == 1 else "s")
        if criterion == "checklist":
            done = card["checklist"]
            if done is None:
                return "`badges` did not give the checklist counts when the copy was made"
            if not done["items"]:
                return "`badges.checkItems` is 0: no checklist item"
            return "`badges` shows %d of %d checklist items ticked" % (done["ticked"], done["items"])
        if criterion == "position":
            number, of = self.place.get(short, (0, 0))
            shared = sum(1 for other, place in self.place.items() if place[0] == number and self.cards[other]["list_id"] == card["list_id"]) > 1
            return ("`pos` puts it %s of %d from the top of its list%s" % (nth(number), of, ", a place it shares with another card of the same `pos`" if shared else "")
                    if number else "`pos` gives it no place among open cards")
        return "`id` is `%s`" % card["id"]

    def decided(self, first, second):
        """The criterion that puts `first` before `second`, and both values in words."""
        for criterion in self.order:
            if self.value(first, criterion) != self.value(second, criterion):
                return criterion, self.shown(first, criterion), self.shown(second, criterion)
        raise Stopped("two cards have the same id")

    def tie_words(self, criterion):
        """What to say when a criterion after the first decided: which ones were equal."""
        equal = self.order[:self.order.index(criterion)]
        return " The two are equal on %s, so this is the tie-break." % ", ".join(equal) if equal else ""


# ---------------------------------------------------------------- the recommendation


def card_lines(r, short, w):
    for criterion in r.order[:-1]:
        w("- Reason, %s: %s." % (criterion, r.shown(short, criterion)))


def write_recommendation(r, rules_name, other=None, other_name=None):
    out = []
    w = out.append
    rules, total = r.rules, len(r.cards)
    w("# Which card to work on next, from the local copy of Trello board %s" % r.data["board"]["id"])
    w("")
    w("Written by `participant/skills/trello-next-work/rank.py rank` from a local records file and a rules file. Do not edit it: run it again.")
    w("")
    w("**This is advice.** Nothing here was moved, assigned or changed. Trello was not contacted to write this.")
    w("")
    w("- Clock value: `%s`, given with `--now`. The computer's clock was not read." % r.now.strftime(TIME_FORMAT))
    w("- The local copy was taken at `%s` (`copied_at`), %s before the clock value. A copy is stale when that is more than %d hours." % (r.data["copied_at"], r.age(), LIMIT_HOURS))
    w("- Rules file: `%s`. Stages, in order: %s. The first is \"not started\", the last is finished, and those between are \"started\"."
      % (rules_name, ", ".join("`%s`" % s for s in rules["stages"])))
    w("- Label priority, from the rules file: %s. The label that means blocked: %s."
      % (", ".join("`%s`" % s for s in rules["label_priority"]) or "none", "`%s`" % rules["blocked_label"] if rules["blocked_label"] else "none"))
    w("- The criteria, in the rules file's order: %s, then `id`. The first one on which two cards differ decides between them." % ", ".join(r.order[:-1]))
    w("- Cards in the local copy: %d. Ranked: %d. Ranked last: %d (%d blocked, %d someone else's). Excluded: %d."
      % (total, len(r.ranked), len(r.blocked) + len(r.theirs), len(r.blocked), len(r.theirs), len(r.excluded)))
    w("- Cards are named by short link, the eight characters in a card's address. **No title is written here.** Titles are in the local copy, for a person to read on screen, and the ranking never reads them.")
    w("- **Confidence is about the data, not the advice.** High means every field the ranking uses was recorded and the copy is fresh. It does not mean the card is the right one to do.")
    if r.stale:
        w("")
        w("**WARNING: THE LOCAL COPY IS STALE.** %s. Every card below carries this warning. Copy the board again before acting on any of it." % r.stale_words())
    w("")
    w("## Recommendation")
    w("")
    if not r.ranked:
        w("**Nothing.** No card is ranked: every card is excluded, blocked or someone else's.")
    else:
        top = r.ranked[0]
        w("**`%s`**, %s. Confidence in the data: %s." % (top, r.where(top), r.confidence_words(top)))
        w("")
        w("Why this one: %s." % "; ".join(r.shown(top, c) for c in r.order[:-1]))
        if len(r.ranked) > 1:
            second = r.ranked[1]
            criterion, mine, theirs = r.decided(top, second)
            w("")
            w("Why it beat the second card, `%s`: they first differ on **%s**. For `%s`, %s. For `%s`, %s.%s" % (second, criterion, top, mine, second, theirs, r.tie_words(criterion)))
        ahead = [s for s in r.blocked + r.theirs if r.sort_key(s) < r.sort_key(top)]
        if ahead:
            w("")
            w("Cards that would rank above it if they were not ranked last. Unblocking one, or asking about one, may matter more than starting this:")
            w("")
            for s in ahead:
                names = [b["short"] or "something the board does not name" for b in r.blockers(s) if b["blocking"]]
                w("- `%s`, %s: %s; %s." % (s, r.where(s), r.shown(s, "due"), "blocked by " + ", ".join("`%s`" % n if SHORT.fullmatch(n) else n for n in names) if names else "someone else is on it"))
        if r.stale:
            w("")
            w("WARNING: %s." % r.stale_words())
    w("")
    w("## Ranked")
    w("")
    w("Open, in a stage before the last, not blocked, and with no member or with the token's member on it.")
    w("")
    if r.ranked:
        w("| Place | Card | Where | Confidence in the data | Warning |")
        w("|---|---|---|---|---|")
        for place, short in enumerate(r.ranked, 1):
            w("| %d | `%s` | %s | %s | %s |" % (place, short, r.where(short), r.confidence(short), "STALE COPY" if r.stale else "-"))
    else:
        w("None.")
    for place, short in enumerate(r.ranked, 1):
        w("")
        w("### %d. `%s`" % (place, short))
        w("")
        card_lines(r, short, w)
        if place == 1:
            w("- It is first because no other ranked card comes before it on %s." % ", then ".join("`%s`" % FIELD_OF[c] for c in r.order))
        else:
            above = r.ranked[place - 2]
            criterion, theirs, mine = r.decided(above, short)
            w("- It is below `%s` on **%s**: for `%s`, %s; for this one, %s.%s" % (above, criterion, above, theirs, mine, r.tie_words(criterion)))
        for b in r.blockers(short):
            w("- No longer blocked by `%s`: %s." % (b["short"], b["words"]))
        w("- Confidence in the data: %s." % r.confidence_words(short))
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
    for short in r.blocked:
        w("#### `%s`, %s" % (short, r.where(short)))
        w("")
        for b in r.blockers(short):
            if b["short"]:
                w("- %s `%s`: %s." % ("BLOCKED BY" if b["blocking"] else "No longer blocked by", b["short"], b["words"]))
            else:
                w("- BLOCKED, and the blocker cannot be named: %s." % b["words"])
        for criterion in r.order[:-1]:
            w("- If it were not blocked, %s: %s." % (criterion, r.shown(short, criterion)))
        w("- Confidence in the data: %s." % r.confidence_words(short))
        if r.stale:
            w("- WARNING: %s." % r.stale_words())
        w("")
    w("### Someone else is on it")
    w("")
    if not r.theirs:
        w("None.")
        w("")
    for short in r.theirs:
        w("#### `%s`, %s" % (short, r.where(short)))
        w("")
        w("- Ranked last because %s." % r.shown(short, "members"))
        for criterion in r.order[:-1]:
            if criterion != "members":
                w("- If it were yours, %s: %s." % (criterion, r.shown(short, criterion)))
        w("- Confidence in the data: %s." % r.confidence_words(short))
        if r.stale:
            w("- WARNING: %s." % r.stale_words())
        w("")
    w("## Excluded: never recommended")
    w("")
    if not r.excluded:
        w("None.")
    for short, why in r.excluded:
        w("- `%s`: %s.%s" % (short, why, " WARNING: " + r.stale_words() + "." if r.stale else ""))
    w("")
    w("## Missing fields")
    w("")
    lacking = [(s, r.missing(s)) for s in r.ranked + r.blocked + r.theirs if r.missing(s)]
    if not lacking:
        w("None among the ranked and ranked-last cards.")
    else:
        w("A missing field is never filled in. On the criterion that uses it, the card goes after every card that has a value. Each missing field lowers confidence one step.")
        w("")
    for short, gone in lacking:
        w("- `%s`: %s." % (short, "; ".join(gone)))
    if other is not None:
        w("")
        w("## The same local copy under the rules file `%s`" % other_name)
        w("")
        w("Its criteria, in order: %s, then `id`. Its label priority: %s. Its stages: %s."
          % (", ".join(other.order[:-1]), ", ".join("`%s`" % s for s in other.rules["label_priority"]) or "none", ", ".join("`%s`" % s for s in other.rules["stages"])))
        w("")
        w("| Card | Place under `%s` | Place under `%s` | |" % (rules_name, other_name))
        w("|---|---|---|---|")
        places = {s: n for n, s in enumerate(r.ranked, 1)}
        moved = 0
        for n, s in enumerate(other.ranked, 1):
            was = places.get(s)
            moved += was != n
            w("| `%s` | %s | %d | %s |" % (s, was if was else "not ranked", n, "-" if was == n else "moved" if was is None else "moved %s" % ("up" if n < was else "down")))
        w("")
        w("%s The recommendation under `%s` would be %s." % ("Nothing moves." if not moved else "%d card%s in another place." % (moved, " is" if moved == 1 else "s are"), other_name,
                                                             "`%s`" % other.ranked[0] if other.ranked else "nothing"))
        w("")
        w("This table is a comparison, not a second recommendation. A rules file with other stages or another label for blocked excludes and blocks other cards, so a card ranked last above can have a place here.")
        if r.stale:
            w("")
            w("WARNING: %s. It applies to every card of this table too." % r.stale_words())
    w("")
    w("## What this does not know")
    w("")
    w("- What a card is about, how large it is, or who is asking. No title or description is read.")
    w("- Whether a due date or a label is right, or whether the person who ticked a checklist item was done.")
    w("- A blocker the board does not record as a \"Blocked by\" line or a label.")
    w("- Anything that changed in Trello after `copied_at`. It does not refresh the copy. It says the copy is stale.")
    w("- Whether the first card of one list matters more than the first card of another. Position is used last.")
    return "\n".join(out) + "\n"


RULES_TEXT = """# Rules for recommending the next Trello card

Written by `participant/skills/trello-next-work/rank.py rules`. Do not edit it: run it again. These are the rules
the ranking follows, stated from the same file that does the ranking.

**The recommendation is advice.** It moves nothing, assigns nothing and changes nothing in Trello. It is worked out
from a local copy of the board, made earlier by `sync.py copy`, which only reads.

## What goes in

- **One local records file.** For each card: `id`, its short link, `idList`, `closed`, `pos`, `due`, `dueComplete`,
  the names of its `labels` and how many have no name, two facts from `idMembers` (is the token's member on it, how
  many others are), the checklist counts from `badges`, the short links its description names in "Blocked by:"
  lines and how many such lines could not be read, which of these Trello gave in a shape that could not be read,
  `dateLastActivity` (kept and not used), and its title. The title is kept for a person to read on screen. **The
  ranking never reads a title.** Descriptions are not kept.
- **One rules file, written by a person.** The board, its stages in order, the labels that matter in order, the
  label that means blocked, and the order of the criteria. A different rules file gives a different ranking.
- **One clock value,** given with `--now`. The computer's clock is never read. The same records, the same rules file
  and the same clock value always give the same recommendation, byte for byte.

## The three groups

Every card goes in exactly one.

| Group | When | Field |
|---|---|---|
| **Excluded: never recommended** | The card is archived, its list is archived, its list is not a stage, or it is in the last stage | `closed`, `idList` |
| **Ranked last: never the recommendation** | The card is blocked, or it has members and the token's member is not one of them | the description's "Blocked by:" lines, `labels`, `idMembers` |
| **Ranked** | Everything else | |

**An archived card is never recommended.** It is listed under Excluded with the reason, so that it can be seen that
it was read and left out.

## Blocked

A card is blocked when any of these holds. The reason says which.

1. **Its description has a line `Blocked by: <short link>`** (or the card's address, `https://trello.com/c/<short link>`).
   The blocker is looked up **in the local copy**. The card is blocked unless the blocker is archived or in the last
   stage. **The blocker is named**, with where it is.
2. **The blocker is not in the local copy.** It cannot be checked, so the card is treated as blocked, and the reason
   says CANNOT CHECK.
3. **A line of the description says "blocked by" and cannot be read as a short link.** Treated as blocked. The
   reason says the board does not name the blocker in a form that can be checked.
4. **The card has the label the rules file names as meaning blocked.** Blocked; the board does not say by what.

A blocked card is ranked last and is never the recommendation. If it would have ranked above the recommendation, it
is listed beside the recommendation, because unblocking it may matter more.

A description can only move **its own card down**, which moves the cards below it up one place. Nothing written in
a title or a description can move its own card up, switch off a warning or change a rule: titles are not read, and
the only thing read from a description is that one line. Anyone who can edit a card can make it look blocked.

A line counts as saying "blocked by" when it has those two words, in any capitals, with anything that is not a
letter between or around them. A blocker written in other words is not seen.

A label on a card is matched with a label in the rules file with capitals ignored. The local copy keeps only plain
characters of a label's name, so a label "blocked" followed by a symbol still counts as the label `blocked`.

## The order of the ranked cards

The first criterion on which two cards differ decides. There are no weights and no score. This is the order unless
the rules file gives another.

| # | Criterion | Field | Order |
|---|---|---|---|
| 1 | stage | `idList` | A card in a stage after the first (started) before a card in the first stage (not started) |
| 2 | due | `due`, `dueComplete` | Earliest first, so overdue first. A date marked complete is not pending and counts as none |
| 3 | labels | `labels` | The card's best label on the rules file's priority list |
| 4 | members | `idMembers` | A card the token's member is on before a card nobody is on |
| 5 | checklist | `badges` | The larger share of checklist items ticked first |
| 6 | position | `pos` | Nearer the top of its own list first |
| | then | `id` | Lower first: the older card |

**Position is a signal, not an order.** The top of one list is not comparable with the top of another, and a card is
often at the top because it was added last. So it is the last criterion. Two cards of one list with the same `pos`
share a place, and the `id` decides between them.

## Ties

**A tie on one criterion is broken by the next one.** The last is the card's `id`, lower first, which is the older
card: the first eight characters of a Trello id are the time the card was made. No two cards have the same id, so
there is never an undecided tie, and the order never depends on the order of the cards in the file. Where a later
criterion decided, the reason names the criteria on which the two cards are equal and says "this is the tie-break".

## Missing fields

- A missing field is **never filled in** and never guessed.
- On that criterion the card goes **after every card that has a value**.
- **Confidence falls one step for each:** no due date, no label on the priority list, no member, no checklist item.
  High, then medium, then low. The scale stops at low.
- Every missing field is listed under "Missing fields" in the recommendation, and in the card's own reasons.
- A due date marked complete is not missing. It is not pending, and the reason says so.
- A field Trello gave in a shape that could not be read when the copy was made is reported as "could not be read",
  and lowers confidence the same way.

Confidence says how complete and how fresh the data is. **It does not say the advice is good.**

## A stale local copy

- The local copy is **stale** when its `copied_at` is more than **24 hours** before the clock value. Exactly 24
  hours is not stale. One second more is.
- When it is stale, **every card carries a warning**: the recommendation, every ranked card, every card ranked last
  and every excluded card. The warning says how old the copy is and what may have changed.
- A stale copy costs every card one step of confidence.
- A recommendation is still written. It says to copy the board again before acting on it.
- `copied_at` is a field of the local file, not of Trello. Every other reason cites a Trello field.

## What every reason must have

**Each reason names the recorded field it came from.** A reason with no field behind it is not written.

## What the rules do not do

- They do not weigh a due date against a label. The order is strict, and another rules file gives another answer.
- They do not know what a card is about, how large it is, or who is asking.
- They do not know a blocker that nobody wrote down as a "Blocked by:" line or a label.
- They do not tell a card that was just started from one that has sat in a started stage for a month.
- They do not refresh a stale copy.
"""


def rules_text(rules, name):
    if rules is None:
        return RULES_TEXT
    return RULES_TEXT + """
## What the rules file `%s` says

- Board: `%s`.
- Stages, in order: %s. `%s` is "not started". `%s` is the last stage: its cards are excluded.
- Label priority: %s.
- The label that means blocked: %s.
- The order of the criteria: %s, then `id`.
""" % (name, rules["board"], ", ".join("`%s`" % s for s in rules["stages"]), rules["stages"][0], rules["stages"][-1],
       ", ".join("`%s`" % s for s in rules["label_priority"]) or "none", "`%s`" % rules["blocked_label"] if rules["blocked_label"] else "none", ", ".join(rules["order"]))


def same_file(a, b):
    """Whether two paths name one file, also when one is spelled with other capitals or another form of an accent."""
    try:
        if os.path.samefile(a, b):
            return True
    except OSError:
        pass
    a, b = (unicodedata.normalize("NFC", os.path.realpath(p)).casefold() for p in (a, b))
    return a == b


HEADS = ("# Which card to work on next", "# Rules for recommending the next Trello card")


def check_places(out, log):
    """--out is a .md file that is new or was written by this program. --log is a .txt file. So neither can write
    over a records file, a rules file, an allowlist, a program or anything else that was there."""
    if out and not out.endswith(".md"):
        raise Stopped("--out names a file whose name must end in .md")
    if log and not log.endswith(".txt"):
        raise Stopped("--log names a file whose name must end in .txt")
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
    say("RANKED from the local copy, clock value %s. %s Trello was not contacted."
        % (args.now, "Nothing was changed anywhere but the recommendation file." if args.out else "No recommendation file was asked for (--out), so nothing was written."))
    say("Recommendation: %s" % ("`%s`, %s. Confidence in the data: %s" % (ranking.ranked[0], ranking.where(ranking.ranked[0]).replace("`", ""), ranking.confidence(ranking.ranked[0]))
                                if ranking.ranked else "nothing"))
    if ranking.stale:
        say("WARNING: THE LOCAL COPY IS STALE. It was taken %s before the clock value. Every card carries this warning. Copy the board again." % ranking.age())
    for place, short in enumerate(ranking.ranked, 1):
        say("  %2d. %s  %-38s confidence in the data %-6s %s" % (place, short, ranking.where(short).replace("`", ""), ranking.confidence(short), "STALE COPY" if ranking.stale else ""))
    for short in ranking.blocked:
        names = [b["short"] or "(the board does not name it)" for b in ranking.blockers(short) if b["blocking"]]
        say("  last, blocked        %s  by %s%s" % (short, ", ".join(names), "  STALE COPY" if ranking.stale else ""))
    for short in ranking.theirs:
        say("  last, someone else's %s%s" % (short, "  STALE COPY" if ranking.stale else ""))
    for short, why in ranking.excluded:
        say("  excluded             %s  %s%s" % (short, why.replace("`", ""), "  STALE COPY" if ranking.stale else ""))
    say("sha256 of the recommendation: %s" % hashlib.sha256(text.encode("utf-8")).hexdigest())
    say("sha256 of the records file:   %s" % file_sha(args.records))
    say("sha256 of the rules file:     %s" % file_sha(args.rules))
    if args.show_titles:
        say("", saved=False)
        say("TITLES, shown on this screen only. They are not in the recommendation file or in any log, and the ranking did not read them.", saved=False)
        for short in ranking.ranked + ranking.blocked + ranking.theirs:
            say("  %s  %s" % (short, json.dumps(shown_title(ranking.cards[short]["title"]), ensure_ascii=False)), saved=False)
    return 0


def where_all(ranking, short):
    if short in ranking.ranked:
        return "ranked, place %d" % (ranking.ranked.index(short) + 1)
    if short in ranking.blocked:
        return "ranked last, blocked by %s" % ", ".join(b["short"] or "something the board does not name" for b in ranking.blockers(short) if b["blocking"])
    if short in ranking.theirs:
        return "ranked last, someone else is on it"
    return "excluded (%s)" % dict(ranking.excluded).get(short, "not in the local copy").replace("`", "")


def cmd_diff(args):
    rules = load_rules(args.rules)
    before = Ranking(load(args.before), rules, parse_now(args.now_before))
    after = Ranking(load(args.after), rules, parse_now(args.now_after))
    say("WHAT CHANGED between two rankings of two local copies, under one rules file. This reads files and changes nothing.")
    say("Recommendation before: %s. After: %s." % (before.ranked[0] if before.ranked else "nothing", after.ranked[0] if after.ranked else "nothing"))
    for which, r in (("BEFORE", before), ("AFTER", after)):
        if r.stale:
            say("WARNING: THE LOCAL COPY CALLED %s IS STALE at its clock value. %s." % (which, r.stale_words()))
    def facts(r, short):
        """Everything about a card that the ranking uses, as (field, words). A change in any of these is a reason."""
        c = r.cards[short]
        row = r.lists.get(c["list_id"])
        place = "an archived list" if row is not None and row["closed"] else "`%s`" % r.rules["stages"][r.stage_of[c["list_id"]]] if c["list_id"] in r.stage_of else "a list that is not a stage"
        who, done, best = c["members"], c["checklist"], r.best_label(short)[1]
        return [("`closed`", "true (archived)" if c["closed"] else "false"), ("`idList`", place), ("`due`", "`%s`" % c["due"] if c["due"] else "not set"),
                ("`dueComplete`", "true" if c["due_complete"] else "false"),
                ("`labels`", "%s, of %d label%s" % ("`%s` as the best on the priority list" % best if best else "none on the priority list", len(c["labels"]) + c["labels_unnamed"],
                                                    "" if len(c["labels"]) + c["labels_unnamed"] == 1 else "s")),
                ("`idMembers`", "%s and %d other%s" % ("the token's member" if who["me"] else "not the token's member", who["others"], "" if who["others"] == 1 else "s")),
                ("`badges`", "not read" if done is None else "%d of %d checklist items ticked" % (done["ticked"], done["items"])), ("`pos`", "%r" % c["pos"]),
                ("the description's \"Blocked by\" lines", "%s%s" % (", ".join(c["blocked_by"]) or "none", " and %d that cannot be read" % c["blocked_by_unreadable"] if c["blocked_by_unreadable"] else ""))]

    changed = 0
    everything = sorted(set(before.cards) | set(after.cards), key=lambda s: (before.cards.get(s) or after.cards[s])["id"])
    for short in everything:
        was, now = (where_all(before, short) if short in before.cards else "not in the local copy"), (where_all(after, short) if short in after.cards else "not in the local copy")
        if was == now:
            continue
        changed += 1
        say("")
        say("%s: was %s. Now %s." % (short, was, now))
        if short not in before.cards or short not in after.cards:
            say("  why: the card is in only one of the two local copies.")
            continue
        told = False
        related = [short] + sorted(set(b["short"] for r in (before, after) for b in r.blockers(short) if b["short"] and b["short"] != short))
        for other in related:
            if other not in before.cards or other not in after.cards:
                if other != short:
                    told = True
                    say("  why: its blocker %s is in only one of the two local copies." % other)
                continue
            for (name, x), (_, y) in zip(facts(before, other), facts(after, other)):
                if x != y and (other == short or name in ("`idList`", "`closed`")):
                    told = True
                    say("  why: for %s, %s was %s and is now %s." % ("the card itself" if other == short else "its blocker %s" % other, name, x, y))
        if not told:
            say("  why: none of its own fields changed. Its place changed because a card around it moved.")
    say("")
    say("%d card%s changed group or place. %d did not." % (changed, "" if changed == 1 else "s", len(everything) - changed))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Rank the open cards of a Trello board from a local copy. Advice only.")
    commands = parser.add_subparsers(dest="command", required=True)
    rank = commands.add_parser("rank")
    rank.add_argument("--records", required=True)
    rank.add_argument("--rules", required=True, help="the rules file: stages, label priority, order of criteria")
    rank.add_argument("--now", help="the clock value, as 2026-12-01T09:00:00Z")
    rank.add_argument("--also-rules", help="also show the places under this other rules file")
    rank.add_argument("--out", help="write the recommendation here")
    rank.add_argument("--log", help="save the output here, without titles")
    rank.add_argument("--show-titles", action="store_true", help="print the cards' titles on screen. Never saved")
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
    print("\n".join(shown for shown, _ in LINES))
    log = getattr(args, "log", None)
    if log and not (args.command == "diff" and any(same_file(log, p) for p in (args.before, args.after, args.rules))):
        try:
            check_places(None, log)
            write_text(log, "\n".join(saved for _, saved in LINES if saved is not None) + "\n")
        except Stopped:
            print("\nTHE OUTPUT ABOVE COULD NOT BE SAVED where --log said. What it says stands.")
    return code


if __name__ == "__main__":
    sys.exit(main())
