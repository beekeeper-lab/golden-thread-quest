#!/usr/bin/env python3
"""Plants one bug at a time in a COPY of participant/skills/trello-move-card/move.py and runs the tests against the
copy. Records logs/planted-bugs.txt. The real tool is never changed: the copy is in a temporary folder.

A bug that is CAUGHT made at least one test fail. A bug that is MISSED left every test passing: the tests would not
notice that mistake. Some mistakes are deliberately not planted, because a second check in the tool catches what the
first lets through, so no test can tell them apart from the outside. They are listed at the end of the record.

Run from anywhere:  python3 scripts/planted_bugs.py        Exit code 0 if every bug was caught, 1 if not.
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
SKILL = os.path.join(PARTICIPANT, "skills", "trello-move-card")
LIMIT = 180

BUGS = [
    # ---- the rules
    ("a card may go forward past one stage", r'''    if to > at + 1:''', r'''    if to > at + 2:'''),
    ("a card may go forward past any number of stages", r'''    if to > at + 1:''', r'''    if False:'''),
    ("a move back is called a move forward", r'''kind = "reorder" if to == at else "back" if to < at else "forward"''', r'''kind = "reorder" if to == at else "forward"'''),
    ("an open checklist item does not stop a move into the last stage", r'''    if open_items:
        raise Refused("THE RULES DO NOT ALLOW THIS MOVE: THE CARD HAS''', r'''    if False:
        raise Refused("THE RULES DO NOT ALLOW THIS MOVE: THE CARD HAS'''),
    ("one open checklist item is let through", r'''    open_items = checklist["items"] - checklist["ticked"]
    if open_items:''', r'''    open_items = checklist["items"] - checklist["ticked"] - 1
    if open_items > 0:'''),
    ("a move into the last stage needs no second person", r'''    if approver is None:
        raise Refused("THE RULES DO NOT ALLOW THIS MOVE AS ASKED''', r'''    if False:
        raise Refused("THE RULES DO NOT ALLOW THIS MOVE AS ASKED'''),
    ("the stage before the last is taken for the last", r'''    last = len(stages) - 1
    if to > at + 1:''', r'''    last = len(stages) - 2
    if to > at + 1:'''),
    ("an approver nobody needed is accepted", r'''        if approver is not None:
            raise Refused("'approved_by' is for a move''', r'''        if False:
            raise Refused("'approved_by' is for a move'''),
    ("a reorder within the last stage is treated as a move into it", r'''    into_last = kind == "forward" and to == last''', r'''    into_last = to == last'''),
    ("an archived list is taken for a list a card can go to", r'''    live = [row for row in named if not row["closed"]]''', r'''    live = list(named)'''),
    ("a list's name is matched without regard to capitals", r'''    named = [row for row in lists if row["name"] == name]''', r'''    named = [row for row in lists if row["name"].lower() == name.lower()]'''),
    ("of two open lists with one name, the first is taken", r'''    if len(live) > 1:''', r'''    if False:'''),
    ("a list that does not exist is not refused by name", r'''    if not named:
        raise Refused("THE %s LIST DOES NOT EXIST''', r'''    if False:
        raise Refused("THE %s LIST DOES NOT EXIST'''),
    # ---- what a request means
    ("the allowlist is not checked", r'''    if card["board_id"] not in allowed:''', r'''    if False:'''),
    ("a workflow file for another board is accepted", r'''    if flow["board"] != card["board_id"]:''', r'''    if False:'''),
    ("a destination that is not a stage is not refused as one", r'''    for key in ("to", "from"):
        if request[key] not in stages:''', r'''    for key in ("from",):
        if request[key] not in stages:'''),
    ("a source that is not a stage is not refused as one", r'''    for key in ("to", "from"):
        if request[key] not in stages:''', r'''    for key in ("to",):
        if request[key] not in stages:'''),
    ("an archived card is moved", r'''    if card["closed"]:
        raise Refused("the card %s is archived''', r'''    if False:
        raise Refused("the card %s is archived'''),
    ("a card on a closed board is moved", r'''    if board["closed"]:
        raise Refused("the card %s is on a closed board''', r'''    if False:
        raise Refused("the card %s is on a closed board'''),
    ("Trello's answers disagreeing about where the card is goes unnoticed", r'''    if len(mine) != 1 or (mine[0]["list_id"], mine[0]["closed"]) != (card["list_id"], card["closed"]):''', r'''    if len(mine) != 1:'''),
    ("a card that is not in the list the request says is moved all the same", r'''    elif card["list_id"] == source["id"]:
        action = "move"''', r'''    elif True:
        action = "move"'''),
    ("a card already in the destination is not found", r'''    if card["list_id"] == dest["id"] and (kind != "reorder" or dest_cards[wanted_at] == card["id"]):''', r'''    if False:'''),
    ("a reorder of a card already at its place is offered", r'''    if card["list_id"] == dest["id"] and (kind != "reorder" or dest_cards[wanted_at] == card["id"]):''', r'''    if card["list_id"] == dest["id"] and kind != "reorder":'''),
    ("the bottom is read as the top when looking for a card already at its place", r'''    wanted_at = 0 if request["position"] == "top" else -1''', r'''    wanted_at = 0'''),
    ("the member's role on the board is not checked", r'''    if role not in ("admin", "normal"):''', r'''    if False:'''),
    ("reasons the write may not go ahead are ignored", r'''    if reasons:
        raise Refused("; ".join(reasons))''', r'''    if False:
        raise Refused("; ".join(reasons))'''),
    ("an archived card with the same title is counted as a copy", r''' and not row["closed"] and tidy(row["title"]) == tidy(mine[0]["title"]))''', r''' and tidy(row["title"]) == tidy(mine[0]["title"]))'''),
    ("the order of the destination's cards is not part of what is confirmed", r'''"destination": {"others": len(others), "state": state_of(others)}''', r'''"destination": {"others": len(others), "state": state_of(sorted(others))}'''),
    ("which cards the destination holds is not part of what is confirmed", r'''"destination": {"others": len(others), "state": state_of(others)}''', r'''"destination": {"others": 0, "state": ""}'''),
    ("the card's checklists are not part of what is confirmed", r'''"approved_by": request["approved_by"], "checklist": checklist,''', r'''"approved_by": request["approved_by"], "checklist": {"lists": 0, "items": 0, "ticked": 0},'''),
    ("the board's lists are not part of what is confirmed", r'''"lists": state_of([row["id"], row["name"], row["closed"]] for row in lists),''', r'''"lists": "",'''),
    ("the card's history of moves is not part of what is confirmed", r'''"moves": None if moves is None else {"read": len(moves), "latest": moves[0]["id"] if moves else None},''', r'''"moves": None if moves is None else {"read": 0, "latest": None},'''),
    # ---- reading Trello
    ("archived cards are counted among a list's cards", r'''(row for row in cards if row["list_id"] == list_id and not row["closed"]), key=''', r'''(row for row in cards if row["list_id"] == list_id), key='''),
    ("a list's cards are not put in order of position", r'''not row["closed"]), key=lambda row: (row["pos"], row["id"]))]''', r'''not row["closed"]), key=lambda row: row["id"])]'''),
    ("archived cards are not read with the board's cards", r'''{"filter": "all", "fields": "name,idList,closed,pos", "limit": str(READ_LIMIT)}''', r'''{"fields": "name,idList,closed,pos", "limit": str(READ_LIMIT)}'''),
    ("archived lists are not read with the board's lists", r'''{"filter": "all", "fields": "name,closed,pos"}''', r'''{"fields": "name,closed,pos"}'''),
    ("a board with exactly as many cards as are read is not refused", r'''    if len(body) >= READ_LIMIT:''', r'''    if len(body) > READ_LIMIT:'''),
    ("a card other than the one asked for is used", r'''    if not ok or ref not in (body["id"], body["shortLink"]):''', r'''    if not ok:'''),
    ("a member switched off on the board is taken for an active one", r'''    if len(mine) != 1 or mine[0].get("deactivated") is not False or mine[0].get("memberType")''', r'''    if len(mine) != 1 or mine[0].get("memberType")'''),
    ("an expired token is used", r'''        if expires[:19] <= now_utc().strftime("%Y-%m-%dT%H:%M:%S"):''', r'''        if False:'''),
    ("a token without write scope is used", r'''    if not facts["token_write"]:''', r'''    if False:'''),
    ("a token that belongs to another member is trusted", r'''    if not isinstance(permissions, list) or body.get("idMember") != me:''', r'''    if not isinstance(permissions, list):'''),
    ("ticked items are counted as open and open as ticked", r'''"ticked": states.count("complete"),''', r'''"ticked": states.count("incomplete"),'''),
    ("another card's checklists are counted as this card's", r'''rows = row.get("checkItems") if isinstance(row, dict) and row.get("idCard") == card_id else None''', r'''rows = row.get("checkItems") if isinstance(row, dict) else None'''),
    ("a history Trello does not give is taken for an empty history", r'''    if status != 200 or not isinstance(body, list):
        return None
    found = []
    for raw in body:
        data = raw.get("data")''', r'''    if status != 200 or not isinstance(body, list):
        return []
    found = []
    for raw in body:
        data = raw.get("data")'''),
    ("the card's moves are not put newest first", r'''    found.sort(key=lambda row: (row["date"], row["id"]), reverse=True)''', r'''    found.sort(key=lambda row: (row["date"], row["id"]))'''),
    # ---- the preview
    ("the preview is not worked out twice and compared", r'''    if after != before or canonical(again) != canonical(proposal):''', r'''    if False:'''),
    ("a fingerprint is issued when there is nothing to move", r'''    if not moving:
        say("No fingerprint is issued''', r'''    if False:
        say("No fingerprint is issued'''),
    ("a preview lasts thirty minutes", r'''LIMIT_MINUTES = 15''', r'''LIMIT_MINUTES = 30'''),
    ("the card's title is saved", r'''        say("              | %s" % read["card"]["title"], "              | " + NOT_SAVED % len(read["card"]["title"]))''', r'''        say("              | %s" % read["card"]["title"])'''),
    ("the board's name is saved", r'''        say("              Its name: %s" % read["board"]["name"], "              Its name: " + NOT_SAVED % len(read["board"]["name"]))''', r'''        say("              Its name: %s" % read["board"]["name"])'''),
    ("the token's member id is saved", r'''    say(scope_line % ((proposal["member"],) + scope), scope_line % (("[an account's id: shown on screen and not saved]",) + scope))''', r'''    say(scope_line % ((proposal["member"],) + scope))'''),
    ("the name of the list a card was wrongly believed out of is saved", r'''        say(line, NOT_SAVED % len(line))''', r'''        say(line)'''),
    ("the bottom is shown as place 1", r'''1 if position == "top" else others + 1, others + 1)''', r'''1, others + 1)'''),
    ("the snapshot of the board leaves out the cards' places", r'''sorted([row["id"], row["list_id"], row["pos"], row["closed"]] for row in read["cards"])''', r'''sorted([row["id"], row["list_id"], row["closed"]] for row in read["cards"])'''),
    ("the snapshot of the board leaves out which list a card is in", r'''sorted([row["id"], row["list_id"], row["pos"], row["closed"]] for row in read["cards"])''', r'''sorted([row["id"], row["pos"], row["closed"]] for row in read["cards"])'''),
    # ---- the confirmation
    ("a missing fingerprint is not said to be a missing confirmation", r'''    if not code:
        raise Refused("no confirmation was given. A confirmation names''', r'''    if False:
        raise Refused("no confirmation was given. A confirmation names'''),
    ("a missing name is not said to be a missing confirmation", r'''    if not name:
        raise Refused("no confirmation was given. A confirmation gives''', r'''    if False:
        raise Refused("no confirmation was given. A confirmation gives'''),
    ("the approver may confirm, in other capitals", r'''    if request["approved_by"] is not None and tidy(request["approved_by"]) == tidy(name):''', r'''    if request["approved_by"] is not None and request["approved_by"] == name:'''),
    ("the approver may confirm", r'''    if request["approved_by"] is not None and tidy(request["approved_by"]) == tidy(name):''', r'''    if False:'''),
    ("a fingerprint can be used twice", r'''    if status != "open":''', r'''    if False:'''),
    ("a preview never expires", r'''    if age > datetime.timedelta(minutes=LIMIT_MINUTES):''', r'''    if False:'''),
    ("a preview dated in the future is accepted", r'''    if age < datetime.timedelta(0):''', r'''    if False:'''),
    ("a fingerprint made for another request file is not refused as such", r'''    if before.get("request") != request["name"]:''', r'''    if False:'''),
    ("a fourth move in ten minutes is let through", r'''    if burst >= BURST:''', r'''    if False:'''),
    ("four moves in ten minutes are let through, and the fifth refused", r'''    if burst >= BURST:''', r'''    if burst > BURST:'''),
    ("moves of the last twenty minutes are counted", r'''<= now - when <= datetime.timedelta(minutes=BURST_MINUTES):''', r'''<= now - when <= datetime.timedelta(minutes=BURST_MINUTES * 2):'''),
    ("moves dated in the future are counted", r'''if when is not None and datetime.timedelta(0) <= now - when <=''', r'''if when is not None and now - when <='''),
    ("a difference from the preview does not stop the write", r'''    if differs:
        raise Refused("the change is not the one that was previewed: %s. Make''', r'''    if False:
        raise Refused("the change is not the one that was previewed: %s. Make'''),
    ("the time a preview was made is not part of its fingerprint", r'''    return sha_of(canonical({"proposal": proposal, "made_at": made_at}))''', r'''    return sha_of(canonical({"proposal": proposal}))'''),
    ("an altered saved preview is accepted", r'''    if genuine != saved.get("fingerprint") or genuine[:12] != code:''', r'''    if False:'''),
    ("a claim made a moment ago by another run is taken over", r'''            if now_utc() - since <= datetime.timedelta(minutes=CLAIM_MINUTES):''', r'''            if False:'''),
    ("the card is not looked at once more just before the write", r'''    if (card["board_id"], card["list_id"], card["closed"]) != (proposal["board_id"], source_id, False):
        raise Refused("just before the write''', r'''    if False:
        raise Refused("just before the write'''),
    ("the destination list is not looked at once more just before the write", r'''    if others_in(cards, dest_id) != base_dest or checklist != proposal["checklist"] or (reorder''', r'''    if checklist != proposal["checklist"] or (reorder'''),
    ("the checklists are not looked at once more just before the write", r'''    if others_in(cards, dest_id) != base_dest or checklist != proposal["checklist"] or (reorder''', r'''    if others_in(cards, dest_id) != base_dest or (reorder'''),
    ("the write is not written down before it is sent", r'''    save_json(written_file, result)            # written down BEFORE the request goes''', r'''    pass'''),
    ("the preview is not marked as in use before the write is sent", r'''    saved["state"] = "writing"
    save_json(preview_file, saved)''', r'''    pass'''),
    ("the write is sent twice", r'''            answered, _ = conn.move_card(card_id, dest_id, position)''', r'''            conn.move_card(card_id, dest_id, position)
            answered, _ = conn.move_card(card_id, dest_id, position)'''),
    ("the card is always sent to the top", r'''        status, _, body = self._put(path, None, {"idList": list_id, "pos": position})''', r'''        status, _, body = self._put(path, None, {"idList": list_id, "pos": "top"})'''),
    ("a slow Trello is not read again", r'''        for _ in range(READ_AGAIN):
            if not accepted or moved(card, cards):''', r'''        for _ in range(0):
            if not accepted or moved(card, cards):'''),
    ("any answer but 200 is reported as not written, if the card has not moved", r'''            if answered in REFUSALS and unchanged:''', r'''            if unchanged:'''),
    ("a refusal is reported as not written without looking at the board", r'''            if answered in REFUSALS and unchanged:''', r'''            if answered in REFUSALS:'''),
    ("a card in the destination list, at any place, is taken to be at the place asked", r'''        return card["list_id"] == dest_id and bool(ordered) and ordered[0 if position == "top" else -1] == card_id''', r'''        return card["list_id"] == dest_id'''),
    ("the read-back does not look at the card's checklists", r'''checklist["items"]), checklist == proposal["checklist"]),''', r'''checklist["items"]), True),'''),
    ("the read-back does not look at the destination's other cards", r'''in the same order", others_in(cards, dest_id) == base_dest),''', r'''in the same order", True),'''),
    ("the read-back does not look at the source list", r'''card_id not in in_list(cards, source_id) and in_list(cards, source_id) == base_source))''', r'''True))'''),
    ("lines of the read-back marked NO do not stop the run", r'''        if not all(ok for _, ok in checks):
            raise NeedsLooking("the card was moved, and the board does not read back as asked''', r'''        if False:
            raise NeedsLooking("the card was moved, and the board does not read back as asked'''),
    ("a used preview is not marked as written", r'''    saved["state"] = "written"
    save_json(preview_file, saved)''', r'''    pass'''),
    # ---- what a difference is called
    ("a card moved since the preview is not named as that", r'''    if before["here"] != now["here"]:''', r'''    if False:'''),
    ("changed lists are not named as that", r'''    if (before["from"], before["to"]) != (now["from"], now["to"]) or before["lists"] != now["lists"]:''', r'''    if False:'''),
    ("a changed destination is not named as that", r'''    if before["destination"] != now["destination"]:''', r'''    if False:'''),
    ("changed checklists are not named as that", r'''    if before["checklist"] != now["checklist"]:''', r'''    if False:'''),
    ("a changed history is not named as that", r'''    if before["moves"] != now["moves"]:''', r'''    if False:'''),
    ("a changed token or role is not named as that", r'''    if before["permission"] != now["permission"] or before["member"] != now["member"]:''', r'''    if False:'''),
    ("a difference with no name of its own is not a difference", r'''    if not said and canonical(before) != canonical(now):''', r'''    if False:'''),
    ("a changed workflow file is not named as that", r'''    if before["workflow"] != now["workflow"] or before["stages"] != now["stages"]:''', r'''    if False:'''),
    # ---- the check command
    ("the check does not look at the card's place", r'''(position, place, len(ordered)), place > 0 and place == (1 if position == "top" else len(ordered))),''', r'''(position, place, len(ordered)), place > 0),'''),
    ("the check does not look at the source list", r'''does not hold it" % source_id, card_id not in in_list(cards, source_id)))''', r'''does not hold it" % source_id, True))'''),
    ("the check does not look at whether the card is archived", r'''("the card is not archived", card["closed"] is False),''', r'''("the card is not archived", True),'''),
    ("the check does not look at which list the card is in", r'''": it is in list id %s" % card["list_id"]), card["list_id"] == dest_id),''', r'''": it is in list id %s" % card["list_id"]), True),'''),
    ("a card found in place with no record of its writing is called found", r'''    if good and result["status"] != "written":''', r'''    if False:'''),
    ("a record of a write in another shape is read", r'''        if not good_record(result) or not isinstance(result["status"], str):''', r'''        if False:'''),
    # ---- requests, files and the connection
    ("a list of cards is not refused as a bulk move", r'''    if isinstance(data, list) or (isinstance(data, dict) and ("cards" in data or isinstance(data.get("card"), list))):''', r'''    if False:'''),
    ("a request may hold more than its five parts", r'''    if not isinstance(data, dict) or set(data) != {"card", "from", "to", "position", "approved_by"}:''', r'''    if not isinstance(data, dict) or not set(data) >= {"card", "from", "to", "position", "approved_by"}:'''),
    ("any position is accepted", r'''    if data["position"] not in POSITIONS or not isinstance(data["position"], str):''', r'''    if False:'''),
    ("a card may be named by any text", r'''    if not isinstance(data["card"], str) or not CARD_REF.fullmatch(data["card"]):''', r'''    if not isinstance(data["card"], str):'''),
    ("an approver may be any text", r'''    if approver is not None and not good_name(approver):''', r'''    if False:'''),
    ("a name may hold an @", r'''text == text.strip() and "@" not in text and "\n" not in text''', r'''text == text.strip() and "\n" not in text'''),
    ("a name may be any length", r'''isinstance(text, str) and 1 <= len(text) <= MAX_NAME and''', r'''isinstance(text, str) and 1 <= len(text) and'''),
    ("a name may hold characters that mean something to a Markdown page", r'''and not any(unseen(ch) for ch in text) and not MARKUP.search(text))''', r'''and not any(unseen(ch) for ch in text))'''),
    ("a workflow file may name one stage twice", r'''    if len(set(tidy(name) for name in stages)) != len(stages):''', r'''    if False:'''),
    ("a workflow file may hold one stage", r'''not 2 <= len(stages) <= MAX_STAGES or''', r'''not 1 <= len(stages) <= MAX_STAGES or'''),
    ("a workflow file may hold any number of stages", r'''not 2 <= len(stages) <= MAX_STAGES or''', r'''not 2 <= len(stages) or'''),
    ("a workflow file may hold more than its two parts", r'''    if not isinstance(data, dict) or set(data) != {"board", "stages"}:''', r'''    if not isinstance(data, dict):'''),
    ("a log may be saved inside the state folder", r'''        elif state and (full.casefold() == state.casefold() or full.casefold().startswith(state.casefold() + os.sep)):''', r'''        elif False:'''),
    ("a log may be saved inside the tool's own folder", r'''        elif full.casefold() == own.casefold() or full.casefold().startswith(own.casefold() + os.sep):''', r'''        elif False:'''),
    ("a log may be saved over a file that is not this tool's", r'''                if not OWN_FILES[kind].match(f.read(200)):''', r'''                if False:'''),
    ("a real write does not need a terminal", r'''            if writes and not person_present(sys.stdin):''', r'''            if False:'''),
    ("the live sender sends whatever it is given", r'''        if not ok:
            raise Refused("the only write this workflow sends''', r'''        if False:
            raise Refused("the only write this workflow sends'''),
    ("the live sender lets a write carry things in its address", r'''WRITE_PATH.fullmatch(path) is not None and not params and isinstance(body, dict)''', r'''WRITE_PATH.fullmatch(path) is not None and isinstance(body, dict)'''),
    ("the live sender lets a write go to any address", r'''        ok = (WRITE_PATH.fullmatch(path) is not None and not params''', r'''        ok = (not params'''),
    ("the key is put in the address", r'''url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")''', r'''url = API + path + "?" + urllib.parse.urlencode(dict(params or {}, key=key))'''),
    ("the address that holds the token is written down", r'''        self.sent.append(("GET", SHOWN_FOR_IT if path == self._token_path else path))''', r'''        self.sent.append(("GET", path))'''),
    ("a command with no way to write tries to", r'''        if self._put is None:
            raise Refused("this command has no way to write")''', r'''        if False:
            raise Refused("this command has no way to write")'''),
    ("a write may give any position", r'''TRELLO_ID.fullmatch(list_id) and position in POSITIONS):''', r'''TRELLO_ID.fullmatch(list_id)):'''),
    ("a write may name a card by its short link", r'''        if not (isinstance(card_id, str) and TRELLO_ID.fullmatch(card_id) and isinstance(list_id, str)''', r'''        if not (isinstance(card_id, str) and isinstance(list_id, str)'''),
    # ---- found by the two readers, or added with the changes made after them
    ("a preview never expires by the real clock, only by the test clock", r'''    age = now - made''', r'''    age = (now - made) if made > confirmed else (now - confirmed)'''),
    ("the preview states an expiry of fifteen hours", r'''made_at, expires_at = stamp(made), stamp(made + datetime.timedelta(minutes=LIMIT_MINUTES))''', r'''made_at, expires_at = stamp(made), stamp(made + datetime.timedelta(hours=LIMIT_MINUTES))'''),
    ("two previews made in one second share a fingerprint, and the second replaces the first", r'''    if os.path.exists(path):
        raise Refused("a preview with this fingerprint was made a moment ago''', r'''    if False:
        raise Refused("a preview with this fingerprint was made a moment ago'''),
    ("the output is not searched for the key and the token", r'''    if any(secret and secret in text + "".join(pending[1] for pending in PENDING.values()) for secret in secrets):''', r'''    if False:'''),
    ("an error from Trello is read as a success", r'''            status, raw = err.code, b""              # what Trello says in refusing is not read''', r'''            status, raw = 200, b""'''),
    ("what Trello says in refusing is read as if it were its answer", r'''            status, raw = err.code, b""              # what Trello says in refusing is not read''', r'''            status, raw = err.code, err.read()'''),
    ("the write is sent without saying it is JSON", r'''        if data is not None:
            request.add_header("Content-Type", "application/json")''', r'''        if False:
            request.add_header("Content-Type", "application/json")'''),
    ("redirects are followed", r'''    opener = opener or urllib.request.build_opener(NoRedirect)''', r'''    opener = opener or urllib.request.build_opener()'''),
    ("the key and the token are swapped in the header", r'''oauth_token="%s"' % (key, token))''', r'''oauth_token="%s"' % (token, key))'''),
    ("a run removes another run's claim", r'''    if holds(claim):            # never another run's''', r'''    if True:'''),
    ("a claim dated in the future is taken over", r'''            if since is None or since > now_utc():''', r'''            if since is None:'''),
    ("a move by someone else is recorded as this run's", r'''    ours = [row for row in new if row["by"] == me and row["to"] == dest_id]''', r'''    ours = [row for row in new if row["to"] == dest_id]'''),
    ("a move to another list is recorded as this run's", r'''    ours = [row for row in new if row["by"] == me and row["to"] == dest_id]''', r'''    ours = [row for row in new if row["by"] == me]'''),
    ("of two new moves, the first is recorded as this run's", r'''    return (ours[0]["id"] if len(ours) == 1 and len(new) == 1 else None), len(new) - len(ours)''', r'''    return (ours[0]["id"] if ours else None), len(new) - len(ours)'''),
    ("the result record gives the time confirmed as the time written", r'''            "Written at: %s" % (result["written_at"] or "not written by this run"),''', r'''            "Written at: %s" % (result["confirmed_at"] if result["written_at"] else "not written by this run"),'''),
    ("the result record gives the preview's time as the time confirmed", r'''            "Confirmed by: %s, at %s" % (result["confirmed_by"], result["confirmed_at"]),''', r'''            "Confirmed by: %s, at %s" % (result["confirmed_by"], result["preview_made_at"]),'''),
    ("every change to the card is asked for as if it were a move", r'''{"filter": "updateCard:idList", "limit": str(MOVES_READ),''', r'''{"filter": "updateCard", "limit": str(MOVES_READ),'''),
    ("write scope for something that is not a board is taken for write scope for boards", r'''row.get("modelType") == "Board" and row.get("idModel") in ("*", board_id)]''', r'''row.get("idModel") in ("*", board_id)]'''),
    ("a token is taken as good until the end of the day it expires on", r'''        if expires[:19] <= now_utc().strftime("%Y-%m-%dT%H:%M:%S"):''', r'''        if expires[:10] < now_utc().strftime("%Y-%m-%d"):'''),
    ("a card archived during the run is moved", r'''    if (card["board_id"], card["list_id"], card["closed"]) != (proposal["board_id"], source_id, False):''', r'''    if (card["board_id"], card["list_id"]) != (proposal["board_id"], source_id):'''),
    ("after a refusal only the card is looked at, not the two lists", r'''            return card["list_id"] == source_id and in_list(cards, dest_id) == read["dest_cards"] and in_list(cards, source_id) == read["source_cards"]''', r'''            return card["list_id"] == source_id'''),
    ("'too many requests' is taken for a plain refusal", r'''REFUSALS = (400, 401, 403, 404)''', r'''REFUSALS = (400, 401, 403, 404, 429)'''),
    ("a refusal is believed after one read of the board", r'''            for _ in range(READ_AGAIN):             # one read is not trusted to say that a refused write changed nothing''', r'''            for _ in range(0):'''),
    ("a log is saved through a link", r'''        elif os.path.islink(path) or os.path.isdir(path) or (os.path.exists(path)''', r'''        elif os.path.isdir(path) or (os.path.exists(path)'''),
    ("a log is saved over a file the run reads", r'''        elif any(same_file(path, other) for other in inputs) or any(same_file(path, other) for _, other, _ in places[:number]):''', r'''        elif False:'''),
    ("the change is always described as a move to the top", r'''proposal["position"] == "top" and "to the top" or "to the bottom"''', r'''"to the top"'''),
    ("the snapshot of the board leaves out whether a card is archived", r'''sorted([row["id"], row["list_id"], row["pos"], row["closed"]] for row in read["cards"])''', r'''sorted([row["id"], row["list_id"], row["pos"]] for row in read["cards"])'''),
    ("the snapshot of the board leaves out the lists", r'''canonical([sorted([row["id"], row["name"], row["closed"]] for row in read["lists"]), sorted(''', r'''canonical([[], sorted('''),
    ("a copy whose title differs in capitals or spacing is not counted", r'''not row["closed"] and tidy(row["title"]) == tidy(mine[0]["title"]))''', r'''not row["closed"] and row["title"] == mine[0]["title"])'''),
    ("an answer about another board is used", r'''not isinstance(body, dict) or body.get("id") != board_id or not isinstance(body.get("closed"), bool):
        raise Refused("Trello did not give the card's board''', r'''not isinstance(body, dict) or not isinstance(body.get("closed"), bool):
        raise Refused("Trello did not give the card's board'''),
    ("a write that was sent and not read back is not recorded as that", r'''            result.update(status="sent, and NOT READ BACK")''', r'''            pass'''),
    ("a write that stopped part way leaves its fingerprint usable", r'''        saved["state"] = "stopped part way"''', r'''        saved["state"] = "open"'''),
    ("a saved preview in another shape is used if its fingerprint matches", r'''    if not (isinstance(status, str) and good_record(saved["proposal"])):''', r'''    if not isinstance(status, str):'''),
    ("a card sent to the bottom is taken to be there wherever it is in the list", r'''        return card["list_id"] == dest_id and bool(ordered) and ordered[0 if position == "top" else -1] == card_id''', r'''        return card["list_id"] == dest_id and bool(ordered) and (ordered[0] == card_id if position == "top" else True)'''),
    ("the board's lists are not looked at once more just before the write", r'''    if look.lists != proposal["lists"]:''', r'''    if False:'''),
    ("the read-back does not look at the board's lists", r'''still open and still has its name", look.lists == proposal["lists"])]''', r'''still open and still has its name", True)]'''),
    ("the card's title and the board's name are not part of what is confirmed", r'''"names": state_of([card["title"], board["name"]]),''', r'''"names": "",'''),
    ("the board's name is not part of what is confirmed", r'''"names": state_of([card["title"], board["name"]]),''', r'''"names": state_of([card["title"]]),'''),
    ("which items are ticked is not part of what is confirmed, only how many", r'''"which": state_of(sorted(items))}''', r'''"which": ""}'''),
    ("a write that got no answer is called done though nothing says whose move it was", r'''        if not accepted and action_id is None:''', r'''        if False:'''),
    ("a write whose outcome is not known is not counted by the brake", r'''            when = None if refused_plainly else parse(record["written_at"] or record["confirmed_at"])''', r'''            when = None if refused_plainly or not record["written_at"] else parse(record["written_at"])'''),
    ("a write Trello plainly refused is counted by the brake", r'''            when = None if refused_plainly else parse(record["written_at"] or record["confirmed_at"])''', r'''            when = parse(record["written_at"] or record["confirmed_at"])'''),
    ("a history that does not show the move yet is not read again", r'''            if new is None or new or reorder or attempt == READ_AGAIN:''', r'''            if True:'''),
    ("the read-back does not look at the card's history", r'''foreign == 0 and len(new) <= 1))''', r'''True))'''),
    ("the check does not look at the destination list itself", r'''len(there) == 1 and not there[0]["closed"] and there[0]["name"] == result["to"]["stage"])]''', r'''True)]'''),
    ("the check takes an archived destination list for an open one", r'''len(there) == 1 and not there[0]["closed"] and there[0]["name"] == result["to"]["stage"])]''', r'''len(there) == 1 and there[0]["name"] == result["to"]["stage"])]'''),
    ("a preview of a card that is already there reads as a preview of a move", r'''    head(proposal, read, asked_only=not moving and proposal["kind"] != "reorder")''', r'''    head(proposal, read)'''),
    ("the number of cards read is not shown", r'''(len(read["cards"]), sum(1 for row in read["cards"] if row["closed"])))''', r'''(0, 0))'''),
]

NOT_PLANTED = [
    "Four lines of the read-back made to say yes always: that the card is in the destination list, at the place asked, found once among the board's cards, and not archived. The run gets to those lines only after the same reads have shown the card in the destination list at the place asked, so they cannot say NO there. They are kept so that the record shows what was read. The check command's own lines of the same kind are planted above.",
    "The preview command given a way to write: it never calls it, so nothing outside can tell. That a connection with no way to write refuses is tested on the connection itself.",
    "The destination looked up after the stages are checked, and not before: a text swap of several lines, not one change. The test that a missing list is refused as missing, with the usual order of stages, would fail.",
    "The early check that the request is the file the preview showed, taken away: the comparison of the whole request worked out again makes the same refusal, in the same words.",
    "The check of the claim just before the write, taken away: it matters only when another run takes the claim over in the middle of this one, and no test does that.",
    "The check command accepting a card found in two lists: Trello gives a card one list, and so does the made-up one, so no test can show a card in two.",
    "The burst counted from the test clock and not the real one: reachable only with the option that is for tests.",
    "A write's result searched for credentials apart from the output: every line of the result record is also in the output, so the one search covers both.",
    "A preview aged exactly 15 minutes accepted or refused: the test clock moves in whole minutes and the two commands are seconds apart, so a test at exactly the limit would pass or fail by the second.",
]


def run_tests(folder):
    try:
        done = subprocess.run([sys.executable, "-B", "-m", "unittest", "tests.test_move"], cwd=folder, capture_output=True, text=True, timeout=LIMIT)
    except subprocess.TimeoutExpired:
        return False, "stopped after %d seconds" % LIMIT
    if "Ran " not in done.stderr:               # the tests did not finish: that is not a test failing
        return True, "THE TEST RUN DID NOT FINISH, WHICH IS NOT A TEST CATCHING THE BUG: %s" % (done.stderr.strip().split("\n") or [""])[-1][:80]
    last = (done.stderr.strip().split("\n") or [""])[-1]
    failed = sorted(set(line.split(" ")[1] for line in done.stderr.split("\n") if line.startswith(("FAIL: ", "ERROR: "))))
    return done.returncode == 0, "%s%s" % (last, (": " + ", ".join(failed[:2]) + (" ..." if len(failed) > 2 else "")) if failed else "")


def git_state():
    return subprocess.run(["git", "-C", REPO, "status", "--porcelain", "--untracked-files=all"], capture_output=True, text=True).stdout


def main():
    before = git_state()
    with open(os.path.join(SKILL, "move.py"), encoding="utf-8") as f:
        source = f.read()
    lines = ["Planted bugs in a copy of participant/skills/trello-move-card/move.py. trello-move-card, attempt trello-attempt-012",
             "Recorded by scripts/planted_bugs.py. One bug at a time is planted in a fresh copy of the tool's folder, in a temporary folder, and the tests are run",
             "against the copy. CAUGHT means at least one test failed. The real tool is not changed.", ""]
    temp = tempfile.mkdtemp(prefix="gtq-planted-")
    missed, problems = [], []
    try:
        work = os.path.join(temp, "participant", "skills", "trello-move-card")
        shutil.copytree(SKILL, work, ignore=shutil.ignore_patterns("__pycache__"))
        copy = os.path.join(work, "move.py")
        passed, said = run_tests(work)
        lines.append("First, with no bug planted, the tests against the copy: %s" % said)
        if not passed:
            lines.append("THE TESTS DO NOT PASS WITHOUT A BUG, so nothing below would mean anything. Stopped.")
            problems.append("the tests fail with no bug planted")
        else:
            lines.append("")
            for number, (what, old, new) in enumerate(BUGS, 1):
                if source.count(old) != 1 or old == new:
                    lines.append("%2d. NOT PLANTED  %s: the text to change was found %d times, not once" % (number, what, source.count(old)))
                    problems.append("bug %d could not be planted" % number)
                    continue
                shutil.rmtree(work)                 # a fresh copy for every bug: a planted bug may let a test damage the copy's own files
                shutil.copytree(SKILL, work, ignore=shutil.ignore_patterns("__pycache__"))
                with open(copy, "w", encoding="utf-8") as f:
                    f.write(source.replace(old, new))
                passed, said = run_tests(work)
                lines.append("%2d. %-7s %s" % (number, "MISSED" if passed else "CAUGHT", what))
                lines.append("            %s" % said)
                if passed:
                    missed.append(what)
            shutil.rmtree(work)
            shutil.copytree(SKILL, work, ignore=shutil.ignore_patterns("__pycache__"))
            passed, said = run_tests(work)
            lines += ["", "Last, with the copy put back as it was: %s" % said]
            if not passed:
                problems.append("the tests fail after the copy was put back")
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    with open(os.path.join(SKILL, "move.py"), encoding="utf-8") as f:
        same = f.read() == source
    unchanged = git_state() == before
    lines.append("The real tool is byte for byte what it was before: %s" % ("yes" if same else "NO"))
    lines.append("Git reports the same state of the whole repository as before the run: %s" % ("yes" if unchanged else "NO"))
    if not same or not unchanged:
        problems.append("something in the repository changed")
    lines += ["", "NOT PLANTED, AND WHY"] + ["  " + line for line in NOT_PLANTED]
    planted = len(BUGS) - sum(1 for p in problems if "could not be planted" in p)
    result = "RESULT: %d OF %d PLANTED BUGS CAUGHT." % (planted - len(missed), len(BUGS)) + ("" if not missed and not problems else " NOT ALL: " + "; ".join(missed + problems))
    lines += ["", result]
    with open(os.path.join(ATTEMPT, "logs", "planted-bugs.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print(result)
    for line in lines:
        if "MISSED" in line or "NOT PLANTED " in line:
            print(line)
    return 0 if not missed and not problems else 1


if __name__ == "__main__":
    sys.exit(main())
