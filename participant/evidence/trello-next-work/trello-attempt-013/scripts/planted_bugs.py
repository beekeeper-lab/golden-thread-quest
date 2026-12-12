#!/usr/bin/env python3
"""Plants one bug at a time in a COPY of participant/skills/trello-next-work (rank.py or sync.py) and runs the tests
against the copy. Records logs/planted-bugs.txt. The real tool is never changed: the copy is in a temporary folder.

A bug that is CAUGHT made at least one test fail. A bug that is MISSED left every test passing: the tests would not
notice that mistake. For each bug the record script is also run against the copy, writing nothing, and the line says
whether one of its checks failed too. That is extra: CAUGHT and MISSED are about the tests.

Run from anywhere:  python3 -B scripts/planted_bugs.py        Exit code 0 if every bug was caught, 1 if not.
While it runs, change nothing in the repository: it compares what Git reports before and after.
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)
PARTICIPANT = os.path.abspath(os.path.join(ATTEMPT, "..", "..", ".."))
REPO = os.path.dirname(PARTICIPANT)
SKILL = os.path.join(PARTICIPANT, "skills", "trello-next-work")
LIMIT = 180
R, S = "rank.py", "sync.py"

BUGS = [
    (R, 'an archived card is not excluded', '        if card["closed"]:\n            return "`closed` is true: the card is archived"', '        if False:\n            return "`closed` is true: the card is archived"'),
    (R, 'a card in an archived list is not excluded', '        if row["closed"]:\n            return "`idList` is an archived list"', '        if False:\n            return "`idList` is an archived list"'),
    (R, 'a card in the last stage is not excluded', '        if self.stage_of[card["list_id"]] == self.last:', '        if self.stage_of[card["list_id"]] == -1:'),
    (R, 'a card in the first stage is excluded as if it were the last', '        if self.stage_of[card["list_id"]] == self.last:', '        if self.stage_of[card["list_id"]] in (0, self.last):'),
    (R, 'a blocked card is ranked with the others', '            elif any(b["blocking"] for b in self.blockers(short)):', '            elif False:'),
    (R, "a card that is someone else's is ranked with the others", '            elif self.cards[short]["members"]["others"] and not self.cards[short]["members"]["me"]:', '            elif False:'),
    (R, "a card I share with someone is treated as someone else's", '            elif self.cards[short]["members"]["others"] and not self.cards[short]["members"]["me"]:', '            elif self.cards[short]["members"]["others"]:'),
    (R, "a card nobody is on is treated as someone else's", '            elif self.cards[short]["members"]["others"] and not self.cards[short]["members"]["me"]:', '            elif not self.cards[short]["members"]["me"]:'),
    (R, 'the groups are not sorted: the order is the order of the file', '            group.sort(key=self.sort_key)', '            pass'),
    (R, 'a blocker that is not in the local copy does not block', '            elif blocker is None:\n                found.append({"short": other, "blocking": True,', '            elif blocker is None:\n                found.append({"short": other, "blocking": False,'),
    (R, 'a card that names itself as its blocker is not blocked', '            if other == short:\n                found.append({"short": other, "blocking": True,', '            if other == short:\n                found.append({"short": other, "blocking": False,'),
    (R, 'an archived blocker still blocks', '"blocking": False, "words": "the description (`desc`) names it, and its `closed` is true: it is archived"', '"blocking": True, "words": "the description (`desc`) names it, and its `closed` is true: it is archived"'),
    (R, 'a blocker in the last stage still blocks', '"blocking": False, "words": "the description (`desc`) names it, and its `idList` is `%s`, the last stage"', '"blocking": True, "words": "the description (`desc`) names it, and its `idList` is `%s`, the last stage"'),
    (R, 'an open blocker does not block', '"blocking": True, "words": "the description (`desc`) names it, and its `idList` puts it %s, which is not the last stage"', '"blocking": False, "words": "the description (`desc`) names it, and its `idList` puts it %s, which is not the last stage"'),
    (R, 'a blocker in the FIRST stage counts as resolved', '            elif self.stage_of.get(blocker["list_id"]) == self.last and', '            elif self.stage_of.get(blocker["list_id"]) == 0 and'),
    (R, 'a blocker in any stage counts as resolved', '            elif self.stage_of.get(blocker["list_id"]) == self.last and', '            elif self.stage_of.get(blocker["list_id"]) is not None and'),
    (R, 'a "blocked by" line that cannot be read does not block', '        if card["blocked_by_unreadable"]:', '        if False:'),
    (R, 'the label that means blocked does not block', '        if label is not None and plain(label) in [plain(name) for name in card["labels"]]:', '        if False:'),
    (R, 'the label that means blocked is matched only in the same capitals', '        if label is not None and plain(label) in [plain(name) for name in card["labels"]]:', '        if label is not None and label in card["labels"]:'),
    (R, 'only the first blocker of a card is looked at', '        for other in card["blocked_by"]:', '        for other in card["blocked_by"][:1]:'),
    (R, 'a copy is stale after 23 hours', 'LIMIT_HOURS = 24', 'LIMIT_HOURS = 23'),
    (R, 'a copy is stale after 25 hours', 'LIMIT_HOURS = 24', 'LIMIT_HOURS = 25'),
    (R, 'a copy exactly 24 hours old is stale', '        self.stale = now - self.copied > datetime.timedelta(hours=LIMIT_HOURS)', '        self.stale = now - self.copied >= datetime.timedelta(hours=LIMIT_HOURS)'),
    (R, 'a copy is never stale', '        self.stale = now - self.copied > datetime.timedelta(hours=LIMIT_HOURS)', '        self.stale = False'),
    (R, 'a stale copy does not lower confidence', '        return self.missing(short) + (["the local copy is stale (`copied_at`)"] if self.stale else [])', '        return self.missing(short)'),
    (R, 'no warning at the top of a stale recommendation', '    if r.stale:\n        w("")\n        w("**WARNING: THE LOCAL COPY IS STALE.**', '    if False:\n        w("")\n        w("**WARNING: THE LOCAL COPY IS STALE.**'),
    (R, 'no warning on the recommended card itself', '        if r.stale:\n            w("")\n            w("WARNING: %s." % r.stale_words())', '        if False:\n            w("")\n            w("WARNING: %s." % r.stale_words())'),
    (R, 'no warning on the ranked cards', '        if r.stale:\n            w("- WARNING: %s." % r.stale_words())\n    w("")\n    w("## Ranked last', '        if False:\n            w("- WARNING: %s." % r.stale_words())\n    w("")\n    w("## Ranked last'),
    (R, 'no warning in the ranked table', '"STALE COPY" if r.stale else "-"))', '"-"))'),
    (R, 'no warning on the blocked cards', '        if r.stale:\n            w("- WARNING: %s." % r.stale_words())\n        w("")\n    w("### Someone else is on it")', '        if False:\n            w("- WARNING: %s." % r.stale_words())\n        w("")\n    w("### Someone else is on it")'),
    (R, "no warning on the cards that are someone else's", '        if r.stale:\n            w("- WARNING: %s." % r.stale_words())\n        w("")\n    w("## Excluded: never recommended")', '        if False:\n            w("- WARNING: %s." % r.stale_words())\n        w("")\n    w("## Excluded: never recommended")'),
    (R, 'no warning on the excluded cards', '" WARNING: " + r.stale_words() + "." if r.stale else ""))', '""))'),
    (R, 'no stale warning on screen', '    if ranking.stale:\n        say("WARNING: THE LOCAL COPY IS STALE.', '    if False:\n        say("WARNING: THE LOCAL COPY IS STALE.'),
    (R, 'a clock value earlier than the copy is accepted', '        if self.copied > now:', '        if False:'),
    (R, "with no --now, the computer's clock is read", '    except ValueError:\n        raise Stopped("--now is the clock value, as 2026-12-01T09:00:00Z. It is required: the computer\'s clock is never read")', '    except ValueError:\n        return datetime.datetime.utcnow()'),
    (R, 'stage: not started before started', '            return 1 if self.stage_of.get(card["list_id"]) == 0 else 0', '            return 0 if self.stage_of.get(card["list_id"]) == 0 else 1'),
    (R, 'stage: a later started stage before an earlier one, which the rules do not say', '            return 1 if self.stage_of.get(card["list_id"]) == 0 else 0', '            return -self.stage_of.get(card["list_id"], 0)'),
    (R, 'stage is ignored', '            return 1 if self.stage_of.get(card["list_id"]) == 0 else 0', '            return 0'),
    (R, 'a due date marked complete is still pending', '        return None if card["due_complete"] else card["due"]', '        return card["due"]'),
    (R, 'a card with no due date comes before every dated card', '            return self.pending_due(short) or NEVER', '            return self.pending_due(short) or ""'),
    (R, 'the due date is ignored', '            return self.pending_due(short) or NEVER', '            return NEVER'),
    (R, 'the label priority is ignored', '            return len(self.priority) if number is None else number', '            return 0'),
    (R, 'a card with no label on the list comes first', '            return len(self.priority) if number is None else number', '            return -1 if number is None else number'),
    (R, 'a label is matched only in the same capitals', '        have = [plain(name) for name in self.cards[short]["labels"]]', '        have = list(self.cards[short]["labels"])'),
    (R, "the worst of a card's labels is used, not the best", '        for number, name in enumerate(self.priority):', '        for number, name in reversed(list(enumerate(self.priority))):'),
    (R, 'members: a card nobody is on before mine', '            return 0 if card["members"]["me"] else 1', '            return 1 if card["members"]["me"] else 0'),
    (R, 'members is ignored', '            return 0 if card["members"]["me"] else 1', '            return 0'),
    (R, 'checklist: the number ticked, not the share', 'return (0, -fractions.Fraction(done["ticked"], done["items"])) if done and done["items"] else (1, 0)', 'return (0, -done["ticked"]) if done and done["items"] else (1, 0)'),
    (R, 'checklist: least finished first', 'return (0, -fractions.Fraction(done["ticked"], done["items"])) if done and done["items"] else (1, 0)', 'return (0, fractions.Fraction(done["ticked"], done["items"])) if done and done["items"] else (1, 0)'),
    (R, 'checklist: a card with no checklist comes first', 'if done and done["items"] else (1, 0)', 'if done and done["items"] else (-1, 0)'),
    (R, 'checklist is ignored', 'return (0, -fractions.Fraction(done["ticked"], done["items"])) if done and done["items"] else (1, 0)', 'return (1, 0)'),
    (R, 'position counts archived cards', 'if c["list_id"] == list_id and not c["closed"]), key=lambda c: (c["pos"], c["id"]))', 'if c["list_id"] == list_id), key=lambda c: (c["pos"], c["id"]))'),
    (R, 'position: the bottom of a list first', '            return self.place.get(short, (10 ** 9, 0))[0]', '            return -self.place.get(short, (10 ** 9, 0))[0]'),
    (R, 'position is ignored', '            return self.place.get(short, (10 ** 9, 0))[0]', '            return 0'),
    (R, 'the last tie-break is the newer card', '        return card["id"]\n', '        return tuple(-ord(ch) for ch in card["id"])\n'),
    (R, 'the order of the criteria in the rules file is ignored', '        self.order = tuple(rules["order"]) + ("id",)', '        self.order = CRITERIA + ("id",)'),
    (R, 'a missing due date does not lower confidence', '        elif card["due"] is None:\n            gone.append("`due` is not set")', '        elif False:\n            gone.append("`due` is not set")'),
    (R, 'a due date that could not be read is reported as not set', '        if "due" in card["unread"]:\n            gone.append(', '        if False:\n            gone.append('),
    (R, 'a due date marked complete is counted as missing', '        elif card["due"] is None:\n            gone.append("`due` is not set")', '        elif card["due"] is None or card["due_complete"]:\n            gone.append("`due` is not set")'),
    (R, 'no label on the list does not lower confidence', '        if self.best_label(short)[0] is None:\n            gone.append(', '        if False:\n            gone.append('),
    (R, 'no member does not lower confidence', '        if not card["members"]["me"] and not card["members"]["others"]:\n            gone.append(', '        if False:\n            gone.append('),
    (R, 'no checklist does not lower confidence', '        elif card["checklist"]["items"] == 0:\n            gone.append(', '        elif False:\n            gone.append('),
    (R, 'confidence never goes below medium', '        return LEVELS[min(len(self.because(short)), 2)]', '        return LEVELS[min(len(self.because(short)), 1)]'),
    (R, 'confidence is always high', '        return LEVELS[min(len(self.because(short)), 2)]', '        return LEVELS[0]'),
    (R, 'the missing fields are not listed', '    lacking = [(s, r.missing(s)) for s in r.ranked + r.blocked + r.theirs if r.missing(s)]', '    lacking = []'),
    (R, 'a rules file for another board is accepted', '        if rules["board"] != data["board"]["id"]:', '        if False:'),
    (R, 'a stage that matches two open lists is accepted', '            if len(found) != 1:', '            if len(found) == 0:'),
    (R, 'a stage may be an archived list', 'if row["name"] == stage and not row["closed"]]', 'if row["name"] == stage]'),
    (R, 'a rules file with a key nobody knows is accepted', 'isinstance(rules, dict) and set(rules) <= {"format", "board", "stages", "label_priority", "blocked_label", "order", "note"} and', 'isinstance(rules, dict) and'),
    (R, 'a rules file with one stage is accepted', '2 <= len(rules["stages"]) <= 10', '1 <= len(rules["stages"]) <= 10'),
    (R, 'a rules file with a stage twice is accepted', ' and len(set(rules["stages"])) == len(rules["stages"])', ''),
    (R, 'a rules file whose order leaves a criterion out is accepted', 'sorted(rules["order"]) == sorted(CRITERIA))', 'set(rules["order"]) <= set(CRITERIA))'),
    (R, 'a rules file that sets one name twice is accepted', '        return json.load(f, object_pairs_hook=no_repeats)', '        return json.load(f)'),
    (R, 'a name with characters that mean something to Markdown is accepted', 'NAME = re.compile(r"[A-Za-z0-9 ._/()\'-]{1,40}")', 'NAME = re.compile(r".{1,40}")'),
    (R, 'the blocked label may also be on the priority list', '              and (rules["blocked_label"] is None or rules["blocked_label"].casefold() not in [s.casefold() for s in rules["label_priority"]])\n', ''),
    (R, 'records with one card id twice are accepted', 'len(set(c["id"] for c in data["cards"])) == len(data["cards"]) and ', ''),
    (R, 'records with one short link twice are accepted', ' and len(set(c["short"] for c in data["cards"])) == len(data["cards"]))', ')'),
    (R, 'records with a checklist of more ticked than items are accepted', '\n                                                and 0 <= c["checklist"]["ticked"] <= c["checklist"]["items"]))', '))'),
    (R, 'titles are written into the recommendation', '        w("### %d. `%s`" % (place, short))', '        w("### %d. `%s` %s" % (place, short, r.cards[short]["title"]))'),
    (R, 'titles are saved in the log', 'json.dumps(shown_title(ranking.cards[short]["title"]), ensure_ascii=False)), saved=False)', 'json.dumps(shown_title(ranking.cards[short]["title"]), ensure_ascii=False)), saved=True)'),
    (R, 'titles are shown without being asked for', '    if args.show_titles:', '    if True:'),
    (R, 'the recommendation may be written over the local copy or the rules', '    if any(same_file(o, i) for o in outputs for i in inputs) or (len(outputs) == 2 and same_file(*outputs)):', '    if False:'),
    (R, 'only --out is kept away from the inputs, not --log', '    outputs = [p for p in (args.out, args.log) if p]', '    outputs = [p for p in (args.out,) if p]'),
    (R, 'the excluded cards are not listed', '    for short, why in r.excluded:\n        w("- `%s`: %s.%s"', '    for short, why in []:\n        w("- `%s`: %s.%s"'),
    (R, 'cards ranked last that would be first are not shown beside the recommendation', '        ahead = [s for s in r.blocked + r.theirs if r.sort_key(s) < r.sort_key(top)]', '        ahead = []'),
    (R, 'it does not say why the first card beat the second', '        if len(r.ranked) > 1:\n            second = r.ranked[1]', '        if False:\n            second = r.ranked[1]'),
    (R, 'an overdue date is not said to be overdue', 'if delta.total_seconds() < 0 else "%s after the clock value" % span(delta), unsure)', 'if False else "%s after the clock value" % span(delta), unsure)'),
    (R, 'the comparison looks at the card only, not at its blocker', '        related = [short] + sorted(set(b["short"] for r in (before, after) for b in r.blockers(short) if b["short"] and b["short"] != short))', '        related = [short]'),
    (R, 'the rules text leaves out what the rules file says', '    if rules is None:\n        return RULES_TEXT', '    if True:\n        return RULES_TEXT'),
    (S, 'a board that is not on the allowlist is read', '    if args.board not in load_allowlist(args.allowlist):', '    if False:'),
    (S, 'a closed board is copied', '    if body["closed"]:\n        raise Refused("the board is closed', '    if False:\n        raise Refused("the board is closed'),
    (S, 'archived cards are not copied', '{"filter": "all", "fields": CARD_FIELDS, "limit": str(READ_LIMIT)}', '{"filter": "open", "fields": CARD_FIELDS, "limit": str(READ_LIMIT)}'),
    (S, 'archived lists are not copied', '{"filter": "all", "fields": LIST_FIELDS}', '{"filter": "open", "fields": LIST_FIELDS}'),
    (S, 'a board with as many cards as one listing gives is copied as if whole', '    if len(cards) >= READ_LIMIT:', '    if False:'),
    (S, 'a board one card short of the limit is refused', '    if len(cards) >= READ_LIMIT:', '    if len(cards) >= READ_LIMIT - 1:'),
    (S, 'a board exactly at the limit is copied as if whole', '    if len(cards) >= READ_LIMIT:', '    if len(cards) > READ_LIMIT:'),
    (S, 'one card given twice is accepted', '    if len(set(row["id"] for row in cards)) != len(cards) or len(set(row["shortLink"] for row in cards)) != len(cards):', '    if False:'),
    (S, 'the second listing is not compared with the first', '    if first == second:\n        say("The two are the same', '    if True:\n        say("The two are the same'),
    (S, 'the board is listed once and the snapshot repeated', '    _, _, second = read_listing(conn, args.board)', '    second = first'),
    (S, 'the snapshot leaves out the cards', '[sorted(lists, key=lambda r: r["id"]), sorted(cards, key=lambda r: r["id"])]', '[sorted(lists, key=lambda r: r["id"]), []]'),
    (S, 'the snapshot leaves out the lists', '[sorted(lists, key=lambda r: r["id"]), sorted(cards, key=lambda r: r["id"])]', '[[], sorted(cards, key=lambda r: r["id"])]'),
    (S, 'descriptions are kept in the local copy', '"last_activity": in_utc(row.get("dateLastActivity")), "unread": sorted(unread)}', '"last_activity": in_utc(row.get("dateLastActivity")), "unread": sorted(unread), "desc": row["desc"]}'),
    (S, 'member ids are kept in the local copy', '"members": {"me": me in members, "others": len(set(members) - {me})}', '"members": {"me": me in members, "others": len(set(members) - {me}), "ids": members}'),
    (S, 'any card with a member is taken to be mine', '"members": {"me": me in members,', '"members": {"me": bool(members),'),
    (S, 'the count of others includes me', '"others": len(set(members) - {me})}', '"others": len(members)}'),
    (S, 'a "blocked by" line that cannot be read is not counted', '        else:\n            unreadable += 1', '        else:\n            unreadable += 0'),
    (S, 'a "Blocked by" line with a capital is not seen', 'NOT_A_LETTER.sub(" ", line.casefold())', 'NOT_A_LETTER.sub(" ", line)'),
    (S, 'a card address on another site is taken as a blocker', 'CARD_ADDRESS = re.compile(r"https://trello\\.com/c/([A-Za-z0-9]{8})(?:/[A-Za-z0-9%._~-]*)?")', 'CARD_ADDRESS = re.compile(r"https?://[^/]+/c/([A-Za-z0-9]{8})(?:/[A-Za-z0-9%._~-]*)?")'),
    (S, 'only the first blocker named is kept', '    named = sorted(set(found))\n', '    named = sorted(set(found))[:1]\n'),
    (S, 'blockers past the twentieth are dropped without being counted', '        named, unreadable = named[:MAX_BLOCKERS], unreadable + len(named) - MAX_BLOCKERS', '        named, unreadable = named[:MAX_BLOCKERS], unreadable'),
    (S, 'a due date that cannot be read is recorded as no due date', '        if due is None:\n            unread.append("due")', '        if False:\n            unread.append("due")'),
    (S, 'a time is kept in its own zone, not rewritten in UTC', 'datetime.datetime.strptime(value, shape).astimezone(datetime.timezone.utc).strftime(TIME_FORMAT)', 'datetime.datetime.strptime(value, shape).strftime(TIME_FORMAT)'),
    (S, 'checklist counts with more ticked than items are accepted', ' and badges["checkItemsChecked"] <= badges["checkItems"]:', ':'),
    (S, 'missing checklist counts are recorded as "no checklist"', '        checklist = None\n        unread.append("checklist")', '        checklist = {"items": 0, "ticked": 0}'),
    (S, 'label names are kept as Trello gives them', '    names = [word(label.get("name")) for label in labels]', '    names = [label.get("name") for label in labels]'),
    (S, 'labels with no name are not counted', '"labels_unnamed": sum(1 for n in names if not n)', '"labels_unnamed": 0'),
    (S, 'a title is kept as Trello gives it', '"title": clean_line(row.get("name"), 100)', '"title": row.get("name")'),
    (S, 'a title is printed in the output', '    say("Board:      %s" % args.board)', '    say("Board:      %s %s" % (args.board, records[0]["title"]))'),
    (S, 'a made-up time is accepted for a real copy', '            if args.source != "fake":\n                raise Refused("--pretend-now is for', '            if False:\n                raise Refused("--pretend-now is for'),
    (S, 'the output is not searched for the key and the token', '    if any(secret and secret in text for secret in secrets):', '    if False:'),
    (S, 'the key is put in the address', '        url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")', '        url = API + path + "?key=" + key + ("&" + urllib.parse.urlencode(params) if params else "")'),
    (S, 'a request is sent as a POST', '        request = urllib.request.Request(url, method="GET")', '        request = urllib.request.Request(url, method="POST")'),
    (S, 'the method reported is assumed, not read back from the request', '        return status, parsed, request.get_method(), request.data is not None', '        return status, parsed, "GET", False'),
    (S, 'what Trello says in refusing is read', '            status, raw = err.code, b""', '            status, raw = err.code, err.read()'),
    (S, '"every one was a GET" is said when nothing was sent', '        return bool(self.sent) and all(method', '        return all(method'),
    (S, 'a request with a body still counts as a plain read', 'all(method.startswith("GET") and body is False for method, _, body in self.sent)', 'all(method.startswith("GET") for method, _, body in self.sent)'),
    (S, 'a request that is not a GET still counts as a plain read', 'all(method.startswith("GET") and body is False for method, _, body in self.sent)', 'all(body is False for method, _, body in self.sent)'),
    (S, 'a run refused for its file names still writes its log', '            log = None                              # a run refused for its file names writes to none of them', '            pass'),
    (S, 'a rejected key or token is not said to be that', '    if status == 401:\n        raise Refused("Trello rejected the key or the token (401). Check', '    if False:\n        raise Refused("Trello rejected the key or the token (401). Check'),
    (R, 'the count of cards in the header is one short', '      % (total, len(r.ranked), len(r.blocked) + len(r.theirs)', '      % (total - 1, len(r.ranked), len(r.blocked) + len(r.theirs)'),
    (R, 'the count of excluded cards in the header is one over', 'len(r.blocked), len(r.theirs), len(r.excluded)))', 'len(r.blocked), len(r.theirs), len(r.excluded) + 1))'),
    (R, "the confidence shown on screen is the last card's, not the recommended card's", 'ranking.confidence(ranking.ranked[0]))', 'ranking.confidence(ranking.ranked[-1]))'),
    (R, 'the checksum printed for the recommendation is not its checksum', 'hashlib.sha256(text.encode("utf-8")).hexdigest())', 'hashlib.sha256(b"").hexdigest())'),
    (R, "the checksum printed for the records file is the rules file's", '    say("sha256 of the records file:   %s" % file_sha(args.records))', '    say("sha256 of the records file:   %s" % file_sha(args.rules))'),
    (R, "the clock value in the header is the copy's time", 'The computer\'s clock was not read." % r.now.strftime(TIME_FORMAT))', 'The computer\'s clock was not read." % r.copied.strftime(TIME_FORMAT))'),
    (R, 'the stale warning names twice the real limit', 'self.age(), LIMIT_HOURS))\n\n    def age', 'self.age(), LIMIT_HOURS * 2))\n\n    def age'),
    (R, 'a copy stale by a second is said to be exactly at the limit', '("just over " if self.stale and delta < datetime.timedelta(hours=LIMIT_HOURS + 1) else "")', '("")'),
    (R, 'the comparison counts each changed card twice', '        changed += 1\n        say("")\n        say("%s: was %s. Now %s."', '        changed += 2\n        say("")\n        say("%s: was %s. Now %s."'),
    (R, 'the comparison shows the earlier recommendation as the later one', 'after.ranked[0] if after.ranked else "nothing"))\n    for which', 'before.ranked[0] if after.ranked else "nothing"))\n    for which'),
    (R, 'the comparison does not give an archived or restored blocker as a reason', 'name in ("`idList`", "`closed`")', 'name in ("`idList`",)'),
    (R, 'the comparison does not see a changed due date', '("`due`", "`%s`" % c["due"] if c["due"] else "not set"),', '("`due`", "x"),'),
    (R, 'the comparison does not see a changed member', '"the token\'s member" if who["me"] else "not the token\'s member"', '"the token\'s member" if True else "not the token\'s member"'),
    (R, 'the comparison does not see a changed label', '"`%s` as the best on the priority list" % best if best else', '"a label" if best else'),
    (R, 'the comparison does not see a changed checklist', '"%d of %d checklist items ticked" % (done["ticked"], done["items"])), ("`pos`"', '"a checklist"), ("`pos`"'),
    (R, 'the comparison does not see a changed position', '("`pos`", "%r" % c["pos"]),', '("`pos`", "x"),'),
    (R, 'the comparison gives no stale warning', '        if r.stale:\n            say("WARNING: THE LOCAL COPY CALLED', '        if False:\n            say("WARNING: THE LOCAL COPY CALLED'),
    (R, 'the table for a second rules file says nothing moves', '            moved += was != n', '            moved += 0'),
    (R, 'a tie-break is not said to be one', '        return " The two are equal on %s, so this is the tie-break." % ", ".join(equal) if equal else ""', '        return ""'),
    (R, 'the two cards\' values are swapped in "It is below"', '            criterion, theirs, mine = r.decided(above, short)', '            criterion, mine, theirs = r.decided(above, short)'),
    (R, "a card listed beside the recommendation is given the recommended card's due date", '(s, r.where(s), r.shown(s, "due"),', '(s, r.where(s), r.shown(top, "due"),'),
    (R, 'a blocked card shows one would-be reason, not six', '        for criterion in r.order[:-1]:\n            w("- If it were not blocked, %s: %s."', '        for criterion in r.order[:1]:\n            w("- If it were not blocked, %s: %s."'),
    (R, '"Ranked last because" gives the stage, not the members', 'w("- Ranked last because %s." % r.shown(short, "members"))', 'w("- Ranked last because %s." % r.shown(short, "stage"))'),
    (R, 'missing fields are listed for ranked cards only', 'for s in r.ranked + r.blocked + r.theirs if r.missing(s)]', 'for s in r.ranked if r.missing(s)]'),
    (R, 'a due date that could not be read is shown as "not set" in its reason', '            if "due" in card["unread"]:\n                return "`due` could not be read when the copy was made"', '            if False:\n                return "`due` could not be read when the copy was made"'),
    (R, 'the checklist reason gives items and ticked the wrong way round', '"`badges` shows %d of %d checklist items ticked" % (done["ticked"], done["items"])', '"`badges` shows %d of %d checklist items ticked" % (done["items"], done["ticked"])'),
    (R, "the stage reason gives the stage's number one too low", '% (self.rules["stages"][number], number + 1, self.last + 1,', '% (self.rules["stages"][number], number, self.last + 1,'),
    (R, 'the first stage is called started', '"not started" if number == 0 else', '"started" if number == 0 else'),
    (R, 'a stopped run does not write its log', '    if log and not (args.command == "diff"', '    if log and code == 0 and not (args.command == "diff"'),
    (R, 'a blocker the board does not name is printed as BLOCKED BY `None`', '            if b["short"]:\n                w("- %s `%s`: %s." % ("BLOCKED BY"', '            if True:\n                w("- %s `%s`: %s." % ("BLOCKED BY"'),
    (R, 'cards with one `pos` are given different places, by id', '(1 + sum(1 for other in inside if other["pos"] < c["pos"]), len(inside))', '(1 + inside.index(c), len(inside))'),
    (R, 'a `dueComplete` that could not be read is not reported', '        elif "dueComplete" in card["unread"]:\n            gone.append(', '        elif False:\n            gone.append('),
    (R, 'a rules file with any name is written into the recommendation', '    if not FILE_NAME.fullmatch(name):', '    if False:'),
    (R, 'the recommendation may be written over a file this program did not write', '        if not ok:\n            raise Stopped("--out names a file that is there already', '        if False:\n            raise Stopped("--out names a file that is there already'),
    (R, 'the recommendation need not be a .md file', '    if out and not out.endswith(".md"):', '    if False:'),
    (R, 'the log need not be a .txt file', '    if log and not log.endswith(".txt"):', '    if False:'),
    (R, 'a time written without its zeros is accepted in the records', 'datetime.datetime.strptime(value, TIME_FORMAT).strftime(TIME_FORMAT) == value', 'bool(datetime.datetime.strptime(value, TIME_FORMAT))'),
    (R, 'a label with a symbol after it is not the same label', '    return " ".join(name.replace("?", " ").split()).casefold()', '    return name.casefold()'),
    (R, 'a title is shown on screen with its unseen characters', 'json.dumps(shown_title(ranking.cards[short]["title"]), ensure_ascii=False)', 'json.dumps(ranking.cards[short]["title"][:70], ensure_ascii=False)'),
    (R, 'a stage is matched whatever its capitals', 'row["name"] == stage and', 'row["name"].casefold() == stage.casefold() and'),
    (R, 'eleven stages are accepted', '2 <= len(rules["stages"]) <= 10', '2 <= len(rules["stages"]) <= 11'),
    (R, 'with no --out it still says the recommendation file was changed', '"Nothing was changed anywhere but the recommendation file." if args.out else', '"Nothing was changed anywhere but the recommendation file." if True else'),
    (R, 'a blocker in an archived list is said to be in a list that is not a stage', '        if row is not None and row["closed"]:\n            return "in an archived list"', '        if False:\n            return "in an archived list"'),
    (R, "a clock value equal to the copy's time is refused", '        if self.copied > now:', '        if self.copied >= now:'),
    (R, 'one file under two spellings is taken for two files (ranking)', 'unicodedata.normalize("NFC", os.path.realpath(p)).casefold()', 'os.path.realpath(p)'),
    (S, 'one file under two spellings is taken for two files (copy)', 'unicodedata.normalize("NFC", os.path.realpath(p)).casefold()', 'os.path.realpath(p)'),
    (S, 'the count of archived lists is the count of open ones', 'sum(1 for row in kept_lists if row["closed"])))', 'sum(1 for row in kept_lists if not row["closed"])))'),
    (S, 'every card is counted as open', '% (len(records), len(live), len(records) - len(live)))', '% (len(records), len(records), 0))'),
    (S, 'the count of cards with no due date includes archived cards', '        % (sum(1 for r in live if r["due"] is None),', '        % (sum(1 for r in records if r["due"] is None),'),
    (S, 'the count of cards that name a blocker is always 0', '        % (sum(1 for r in live if r["blocked_by"]),', '        % (0,'),
    (S, 'each kind of request is said to have been sent once', '        say("  %s  x%d" % (line, shown.count(line)))', '        say("  %s  x%d" % (line, 1))'),
    (S, "the snapshot kept in the records is the second listing's", '"copied_at": copied_at, "snapshot": first,', '"copied_at": copied_at, "snapshot": second,'),
    (S, 'a `dueComplete` that is not there is not recorded as unread', '    if not isinstance(row.get("dueComplete"), bool):\n        unread.append("dueComplete")', '    if False:\n        unread.append("dueComplete")'),
    (S, 'redirects are followed', '    return urllib.request.build_opener(NoRedirect)', '    return urllib.request.build_opener()'),
    (S, 'the listing of cards is asked for with no limit', '{"filter": "all", "fields": CARD_FIELDS, "limit": str(READ_LIMIT)}', '{"filter": "all", "fields": CARD_FIELDS}'),
    (S, 'a made-up time is not said to be made up', '" (a made-up time, set by --pretend-now)" if args.pretend_now else ""))', '""))'),
    (S, "the made-up Trello's output claims it was searched for credentials", '    if secrets:\n        text += ', '    if True:\n        text += '),
    (S, 'an answer about the member with an error status is accepted', '    if status != 200 or not isinstance(body, dict) or not isinstance(body.get("id"), str) or not TRELLO_ID.fullmatch(body["id"]):', '    if not isinstance(body, dict) or not isinstance(body.get("id"), str) or not TRELLO_ID.fullmatch(body["id"]):'),
    (S, 'an answer about another board is accepted', 'or body.get("id") != board_id or not isinstance(body.get("closed"), bool):', 'or not isinstance(body.get("closed"), bool):'),
    (S, 'a 401 for the board is not said to be a refusal of the board', '    if status in (401, 403, 404):', '    if status in (403, 404):'),
    (S, 'a key or token with a stray character is used as it is', '        if not CREDENTIAL.fullmatch(value):', '        if False:'),
    (S, 'the records need not be a .json file', '    if not args.out.endswith(".json"):', '    if False:'),
    (S, 'an existing file that is not a records file is written over', '        if not ok:\n            raise Refused("--out names a file that is there already', '        if False:\n            raise Refused("--out names a file that is there already'),
    (S, 'a refusal always says no request had been sent', '(len(conn.sent) if conn is not None else 0))', '(0))'),
    (S, '"Blocked-by" and "Blocked  by" are not seen', '        if "blocked by" not in letters and "blockedby" not in letters:', '        if "blocked by" not in line.casefold():'),
]

NOT_PLANTED = [
    "\"Position is the order of the ids, not `pos`\": a card's place is the number of cards of its list with a lower `pos`,",
    "    plus one, so the order in which the list is gone through changes nothing.",
    "\"The copy's --out may be the allowlist\" and \"its --log may be its --out\": each is refused twice over. --out is written",
    "    over only if it is already a records file, and --out must end in .json while --log must end in .txt. Taking",
    "    out the first check of either leaves the second, and no test can tell that from the outside.",
    "\"The error from a failed send keeps its own words\": the refusal a person sees is built from the error's kind only, so",
    "    dropping the words earlier is a second guard that no test can tell apart from the outside.",
    "\"A half-written records file is left behind\": the test makes the folder unwritable, and then no half-written file can be",
    "    made in it either. The clean-up is not held by a test.",
    "\"The numbers of no-label and no-member cards in the copy's output\": two of the five counts on those lines are held",
    "    by a whole-line test; a wrong count of one kind that happens to equal the right one for the fixture would pass.",
    "\"The real Trello's answers have another shape\": no test can show that. The made-up Trello is written from memory of the",
    "    real one. The real, read-only run is what shows it.",
    "\"A rule that is wrong but stated\": for example ranking started cards first. The tests hold the tool to the rules as",
    "    written; they cannot say the rules are good.",
]


def fresh_copy(work):
    shutil.copytree(SKILL, work, ignore=shutil.ignore_patterns("__pycache__"))


def run_tests(folder):
    try:
        done = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=folder, capture_output=True, text=True, timeout=LIMIT)
    except subprocess.TimeoutExpired:
        return False, "stopped after %d seconds" % LIMIT
    if "Ran " not in done.stderr:               # the tests did not finish: that is not a test failing
        return True, "THE TEST RUN DID NOT FINISH, WHICH IS NOT A TEST CATCHING THE BUG: %s" % (done.stderr.strip().split("\n") or [""])[-1][:80]
    last = (done.stderr.strip().split("\n") or [""])[-1]
    failed = sorted(set(line.split(" ")[1] for line in done.stderr.split("\n") if line.startswith(("FAIL: ", "ERROR: "))))
    return done.returncode == 0, "%s%s" % (last, (": " + ", ".join(failed[:2]) + (" ..." if len(failed) > 2 else "")) if failed else "")


def run_record(folder):
    """Whether the record script, run against the copy and writing nothing, has a failing check."""
    try:
        done = subprocess.run([sys.executable, "-B", os.path.join(HERE, "record_evidence.py"), "--skill", folder, "--dry"], capture_output=True, text=True, timeout=LIMIT, cwd=PARTICIPANT)
    except subprocess.TimeoutExpired:
        return "the record script did not finish"
    if "THIS RECORD: ALL" in done.stdout and done.returncode == 0:
        return "the record script's checks all still passed"
    failed = [line.split()[1] for line in done.stdout.splitlines() if line.strip().startswith("FAIL")]
    return "the record script noticed too%s" % (": check " + ", ".join(failed[:4]) + (" ..." if len(failed) > 4 else "") if failed else ": it stopped with an error")


def git_state():
    done = subprocess.run(["git", "-C", REPO, "status", "--porcelain", "--untracked-files=all"], capture_output=True, text=True)
    return done.stdout if done.returncode == 0 else None


def main():
    before = git_state()
    sources = {}
    for name in (R, S):
        with open(os.path.join(SKILL, name), encoding="utf-8") as f:
            sources[name] = f.read()
    lines = ["Planted bugs in a copy of participant/skills/trello-next-work (rank.py and sync.py). trello-next-work, attempt trello-attempt-013",
             "Recorded by scripts/planted_bugs.py. One bug at a time is planted in a fresh copy of the tool's folder, in a temporary folder, and the tests are run",
             "against the copy. CAUGHT means at least one test failed. The real tool is not changed.",
             "Each line also says whether the record script (scripts/record_evidence.py, run against the copy and writing nothing) had a failing check.", ""]
    temp = tempfile.mkdtemp(prefix="gtq-planted-")
    missed, problems, noticed = [], [], 0
    try:
        work = os.path.join(temp, "participant", "skills", "trello-next-work")
        fresh_copy(work)
        passed, said = run_tests(work)
        lines.append("First, with no bug planted, the tests against the copy: %s" % said)
        record = run_record(work)
        lines.append("First, with no bug planted, the record script against the copy: %s" % record)
        if not passed or "all still passed" not in record:
            lines.append("THE TESTS OR THE RECORD DO NOT PASS WITHOUT A BUG, so nothing below would mean anything. Stopped.")
            problems.append("the tests or the record fail with no bug planted")
        else:
            lines.append("")
            for number, (name, what, old, new) in enumerate(BUGS, 1):
                source = sources[name]
                if source.count(old) != 1 or old == new:
                    lines.append("%3d. NOT PLANTED  %s: the text to change was found %d times, not once" % (number, what, source.count(old)))
                    problems.append("bug %d could not be planted" % number)
                    continue
                shutil.rmtree(work)                 # a fresh copy for every bug
                fresh_copy(work)
                with open(os.path.join(work, name), "w", encoding="utf-8") as f:
                    f.write(source.replace(old, new))
                passed, said = run_tests(work)
                record = run_record(work)
                noticed += "noticed too" in record
                lines.append("%3d. %-7s %s (%s)" % (number, "MISSED" if passed else "CAUGHT", what, name))
                lines.append("             %s" % said)
                lines.append("             %s" % record)
                if passed:
                    missed.append(what)
            shutil.rmtree(work)
            fresh_copy(work)
            passed, said = run_tests(work)
            lines += ["", "Last, with the copy put back as it was: %s" % said]
            if not passed:
                problems.append("the tests fail after the copy was put back")
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    same = True
    for name in (R, S):
        with open(os.path.join(SKILL, name), encoding="utf-8") as f:
            same = same and f.read() == sources[name]
    unchanged = before is not None and git_state() == before
    lines.append("The real tool is byte for byte what it was before: %s" % ("yes" if same else "NO"))
    lines.append("Git reports the same state of the whole repository as before the run: %s" % ("yes" if unchanged else "NO"))
    if not same or not unchanged:
        problems.append("something in the repository changed")
    lines += ["", "NOT PLANTED, AND WHY"] + ["  " + line for line in NOT_PLANTED]
    planted = len(BUGS) - sum(1 for p in problems if "could not be planted" in p)
    lines += ["", "The record script had a failing check for %d of the %d planted bugs. It is a record of one run of the fixture, not a test of every rule." % (noticed, planted)]
    result = "RESULT: %d OF %d PLANTED BUGS CAUGHT BY THE TESTS." % (planted - len(missed), len(BUGS)) + ("" if not missed and not problems else " NOT ALL: " + "; ".join(missed + problems))
    lines += ["", result, "This is a list somebody chose. It is not a measure of what the tests would catch."]
    with open(os.path.join(ATTEMPT, "logs", "planted-bugs.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print(result)
    for line in lines:
        if "MISSED" in line or "NOT PLANTED " in line:
            print(line)
    return 0 if not missed and not problems else 1


if __name__ == "__main__":
    sys.exit(main())
