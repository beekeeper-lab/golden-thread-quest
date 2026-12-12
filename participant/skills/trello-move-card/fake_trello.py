#!/usr/bin/env python3
"""A made-up Trello that holds a board with lists in an order, cards in them, and checklists, for testing the
move of one card. No network. Everything here, every board, list, card and member, is made up.

It answers the requests `move.py` makes, in the shapes Trello's published API describes:

    GET /members/me?fields=id
    GET /tokens/{token}?fields=permissions,dateExpires,idMember
    GET /cards/{id or short link}?fields=name,idBoard,idList,closed,shortLink,pos
    GET /boards/{id}?fields=name,closed
    GET /boards/{id}/lists?filter=all&fields=name,closed,pos
    GET /boards/{id}/memberships?filter=all
    GET /boards/{id}/cards?filter=all&fields=name,idList,closed,pos&limit=1000
    GET /cards/{id}/checklists?checkItems=all&checkItem_fields=state&fields=idCard
    GET /cards/{id}/actions?filter=updateCard:idList&limit=50
    PUT /cards/{id}                      body {"idList", "pos"}

IT GIVES ONLY WHAT IS ASKED FOR: the fields named in `fields`, archived lists and cards only with `filter=all`,
every member of a board only with `filter=all`, a checklist's items only with `checkItems=all`, and no more cards
or actions than `limit`. A card's actions are filtered as asked: `updateCard:idList` gives its moves between lists
and nothing else; `updateCard` or `all` also gives a change of its title, which card 1 starts with one of. It keeps ONE LIST, IN ORDER, of every request it
receives, reads and writes together (`log`).

One member whose token this is, 81e0..01, an ordinary member of the sandbox board. Another, 81e0..02, an admin.

Two made-up boards:

    81b0..01  "Made-up sandbox board". Lists, in the board's order:
                 81a0..01 "To do"     cards 1 (one of three checklist items ticked) and 2
                 81a0..02 "Doing"     cards 3 and 4
                 81a0..03 "Review"    cards 5 (two of three items ticked), 6 (three of three), 7 (no checklist)
                 81a0..04 "Done"      card 8
                 81a0..05 "Ideas"     card 9. Not a stage of any workflow in the tests.
                 81a0..06 "Old"       ARCHIVED. Holds nothing.
              Card 10 is archived, in "To do".
    81b0..02  "Made-up team board". List 81a0..07 "To do", card 11. Stands for a board that must not be written to.

IT IS A MODEL, AND IT CAN BE WRONG ABOUT THE REAL TRELLO. What a real Trello does is shown by the real run.

IT HAS NO RULE AGAINST ANY MOVE. A card may be put in any list of its board, an archived one included, whatever its
checklists say, so that only the workflow under test stands in the way. A move to a list on another board, or to a
list that does not exist, is answered 400. "top" puts a card above every card of the list; "bottom" below.
A move between lists is written in the card's history as an action; a move within one list is not.

Things it can be made to do. From a test, set the attribute. From the command line, `set` keeps it in the state file.

    fail_puts     a list of [which PUT from now, counting from 1; what happens]. What happens is one of:
                    a status number   answered with it, and nothing is done
                    "timeout"         nothing is done, and no answer comes
                    "applied-timeout" THE MOVE IS DONE, and then no answer comes
                    "applied-403"     THE MOVE IS DONE, and it is answered 403 all the same (any status number)
                    "elsewhere"       answered 200, and the card is put in "Ideas" and not where it was sent
                    "second"          answered 200, the move is done, and then another card is put where it was put:
                                      on top of it, or below it
    lag           after the next move, this many reads of the card and of the board's cards still show the old place.
    read_only     the token may read boards and may not write to them.
    observer      the token's member is an observer of the sandbox board.
    no_history    the card's history of moves is answered 400, as if Trello did not give it.
    history_lag   this many reads of a card's history, counted from now, do not show moves made from now on.

    fake_trello.py show --state DIR
    fake_trello.py set  --state DIR [--fail-put N:WHAT ...] [--lag N] [--read-only] [--observer] [--no-history]
    fake_trello.py edit --state DIR WHAT [CARD] [TEXT]       someone else changes the board, as the admin:
        move CARD LIST | top CARD | archive CARD | tick CARD | untick CARD | add-card LIST | archive-list LIST |
        add-list NAME | rename-list LIST::NAME | copy CARD
"""
import argparse
import copy
import datetime
import json
import os
import re
import sys

TOKEN_PATH = "/tokens/made-up-token-for-the-fake"
SANDBOX, TEAM = "81b000000000000000000001", "81b000000000000000000002"
ME, ALICE = "81e000000000000000000001", "81e000000000000000000002"
GAP = 16384


def tid(kind, number):
    return "81%s%021d" % (kind, number)


TODO, DOING, REVIEW, DONE, IDEAS, OLD, TEAM_LIST = (tid("a", n) for n in range(1, 8))


def default_state():
    boards = {SANDBOX: {"name": "Made-up sandbox board", "closed": False}, TEAM: {"name": "Made-up team board", "closed": False}}
    names = [(TODO, "To do", SANDBOX), (DOING, "Doing", SANDBOX), (REVIEW, "Review", SANDBOX), (DONE, "Done", SANDBOX), (IDEAS, "Ideas", SANDBOX), (OLD, "Old", SANDBOX), (TEAM_LIST, "To do", TEAM)]
    lists = {list_id: {"name": name, "idBoard": board, "closed": list_id == OLD, "pos": GAP * (at + 1)} for at, (list_id, name, board) in enumerate(names)}
    where = [(1, TODO, 1), (2, TODO, 2), (3, DOING, 1), (4, DOING, 2), (5, REVIEW, 1), (6, REVIEW, 2), (7, REVIEW, 3), (8, DONE, 1), (9, IDEAS, 1), (10, TODO, 3), (11, TEAM_LIST, 1)]
    cards = {tid("c", n): {"name": "Made-up card %d" % n, "idList": list_id, "idBoard": lists[list_id]["idBoard"], "closed": n == 10, "pos": GAP * at, "shortLink": "fakeC%03d" % n}
             for n, list_id, at in where}
    ticks = {1: [True, False, False], 5: [True, True, False], 6: [True, True, True]}
    checklists = {tid("d", n): {"idCard": tid("c", n), "name": "Made-up checklist", "items": [{"id": tid("f", n * 10 + at), "name": "Made-up item %d" % (at + 1), "state": "complete" if done else "incomplete"}
                                                                                           for at, done in enumerate(states)]} for n, states in ticks.items()}
    return {"boards": boards, "lists": lists, "cards": cards, "checklists": checklists, "next": 900, "history_lag": 0, "actions_then": None,
            "actions": [{"id": tid("9", 1), "type": "updateCard", "date": "2026-10-01T00:00:00.000Z", "idMemberCreator": ALICE, "data": {"card": {"id": tid("c", 1)}, "old": {"name": "Made-up card"}}}], "puts": [], "log": [], "fail_puts": [], "lag": 0, "stale": {},
            "read_only": False, "observer": False, "no_history": False, "expires": "2027-01-01T00:00:00.000Z"}


class FakeTrello:
    def __init__(self, state=None):
        self.state = copy.deepcopy(state) if state else default_state()

    def __getattr__(self, name):
        if name != "state" and name in self.__dict__.get("state", {}):
            return self.state[name]
        raise AttributeError(name)

    def __setattr__(self, name, value):
        if name != "state" and name in self.__dict__.get("state", {}):
            self.state[name] = value
        else:
            object.__setattr__(self, name, value)

    @classmethod
    def open(cls, path):
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                fake = cls(json.load(f))
        else:
            fake = cls()
        fake.path = path
        return fake

    def save(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.state, f, indent=1, sort_keys=True)
            f.write("\n")

    def new_id(self, kind):
        self.state["next"] += 1
        return tid(kind, self.state["next"])

    def find_card(self, ref):
        """A card's id, from its id or its short link."""
        if ref in self.state["cards"]:
            return ref
        found = [card_id for card_id, card in self.state["cards"].items() if card["shortLink"] == ref]
        return found[0] if found else None

    def find_list(self, name, board=SANDBOX):
        return [list_id for list_id, row in sorted(self.state["lists"].items()) if row["name"] == name and row["idBoard"] == board][0]

    def order(self, list_id):
        """The ids of a list's open cards, top first."""
        return [card_id for card_id, card in sorted(self.state["cards"].items(), key=lambda pair: (pair[1]["pos"], pair[0])) if card["idList"] == list_id and not card["closed"]]

    def place(self, card_id, list_id, pos, by):
        """Puts a card in a list, at "top", "bottom" or a number, and writes a move between lists in its history."""
        card = self.state["cards"][card_id]
        others = [self.state["cards"][other]["pos"] for other in self.order(list_id) if other != card_id]
        before = card["idList"]
        card["pos"] = (min(others) / 2 if others else GAP) if pos == "top" else (max(others) + GAP if others else GAP) if pos == "bottom" else pos
        card["idList"] = list_id
        if before != list_id:
            count = len(self.state["actions"])
            when = (datetime.datetime(2026, 11, 1) + datetime.timedelta(seconds=count)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
            self.state["actions"].append({"id": self.new_id("9"), "type": "updateCard", "date": when, "idMemberCreator": by,
                                          "data": {"card": {"id": card_id}, "listBefore": {"id": before}, "listAfter": {"id": list_id}, "old": {"idList": before}}})

    def as_read(self, card_id, use=True):
        """A card as a read shows it: the old place, while the made-up lag lasts."""
        card = dict(self.state["cards"][card_id], id=card_id)
        stale = self.state["stale"].get(card_id)
        if stale and use:
            card.update(idList=stale[0], pos=stale[1])
        return card

    def one_read(self):
        """Counts one read against the lag."""
        for card_id in list(self.state["stale"]):
            self.state["stale"][card_id][2] -= 1
            if self.state["stale"][card_id][2] < 0:
                del self.state["stale"][card_id]

    # ------------------------------------------------------------ reads

    def get(self, path, params=None):
        params = params or {}
        self.state["log"].append(["GET", path if path != TOKEN_PATH else "/tokens/[the token]"])
        missing = (404, {}, {"message": "The requested resource was not found."})
        parts = path.strip("/").split("/")

        def only(row, default, name="fields"):
            wanted = [field for field in params.get(name, default).split(",") if field]
            return {field: copy.deepcopy(value) for field, value in row.items() if field == "id" or field in wanted}       # a copy: an answer does not change when what is held changes later

        if path == "/members/me":
            return 200, {}, only({"id": ME, "username": "maker_made_up", "fullName": "Made-up Maker"}, "id,username,fullName")
        if path == TOKEN_PATH:
            asked = [name for name in params.get("fields", "all").split(",") if name]
            whole = {"id": tid("8", 1), "idMember": ME, "dateExpires": self.state["expires"],
                     "permissions": [{"idModel": "*", "modelType": "Board", "read": True, "write": not self.state["read_only"]}, {"idModel": ME, "modelType": "Member", "read": True, "write": False}]}
            return 200, {}, whole if asked == ["all"] else {name: value for name, value in whole.items() if name == "id" or name in asked}
        if parts[0] == "boards" and len(parts) in (2, 3) and parts[1] in self.state["boards"]:
            board = self.state["boards"][parts[1]]
            if len(parts) == 2:
                return 200, {}, only({"id": parts[1], "name": board["name"], "closed": board["closed"], "desc": "Made-up description"}, "name,desc,closed")
            if parts[2] == "lists":
                rows = [dict(row, id=list_id) for list_id, row in sorted(self.state["lists"].items()) if row["idBoard"] == parts[1] and (params.get("filter") == "all" or not row["closed"])]
                return 200, {}, [only(row, "name,closed,idBoard,pos") for row in rows]
            if parts[2] == "memberships":
                rows = [{"id": tid("7", 1), "idMember": ME, "memberType": "observer" if self.state["observer"] and parts[1] == SANDBOX else "normal", "deactivated": False, "unconfirmed": False},
                        {"id": tid("7", 2), "idMember": ALICE, "memberType": "admin", "deactivated": False, "unconfirmed": False}]
                return 200, {}, [row for row in rows if params.get("filter") == "all" or row["memberType"] == "admin"]
            if parts[2] == "cards":
                rows = [self.as_read(card_id) for card_id in sorted(self.state["cards"])]
                self.one_read()
                rows = [row for row in rows if row["idBoard"] == parts[1] and (params.get("filter") == "all" or not row["closed"])]
                rows = rows[:int(params["limit"])] if "limit" in params else rows
                return 200, {}, [only(row, "name,idList,idBoard,closed,shortLink,pos") for row in rows]
        if parts[0] == "cards" and len(parts) in (2, 3):
            card_id = self.find_card(parts[1])
            if card_id is None:
                return missing
            if len(parts) == 2:
                row = self.as_read(card_id)
                self.one_read()
                return 200, {}, only(row, "name,idList,idBoard,closed,shortLink,pos")
            if parts[2] == "checklists":
                found = []
                for checklist_id, checklist in sorted(self.state["checklists"].items()):
                    if checklist["idCard"] != card_id:
                        continue
                    row = only({"id": checklist_id, "name": checklist["name"], "idCard": card_id, "idBoard": self.state["cards"][card_id]["idBoard"]}, "name,idCard,idBoard")
                    if params.get("checkItems") == "all":
                        row["checkItems"] = [only(dict(item, idChecklist=checklist_id), "name,state,idChecklist", "checkItem_fields") for item in checklist["items"]]
                    found.append(row)
                return 200, {}, found
            if parts[2] == "actions":
                if self.state["no_history"]:
                    return 400, {}, {"message": "invalid value for filter"}
                kinds = params.get("filter", "all").split(",")
                held = self.state["actions"]
                if self.state["history_lag"] > 0:
                    self.state["history_lag"] -= 1
                    held = held[:self.state["actions_then"]]
                rows = [row for row in reversed(held) if row["data"]["card"]["id"] == card_id
                        and ("all" in kinds or "updateCard" in kinds or ("updateCard:idList" in kinds and "listAfter" in row["data"]))]
                return 200, {}, [only(row, "type,date,data,idMemberCreator") for row in rows[:int(params.get("limit", 50))]]
        return missing

    # ------------------------------------------------------------ the write

    def apply(self, path, body, where=None):
        """Does one move. Returns (status, answer)."""
        body = body or {}
        found = re.fullmatch(r"/cards/([0-9a-f]{24})", path)
        card_id = found.group(1) if found else None
        if self.state["read_only"] or self.state["observer"]:
            return 401, {"message": "unauthorized permission requested"}
        if card_id not in self.state["cards"]:
            return 404, {"message": "The requested resource was not found."}
        card = self.state["cards"][card_id]
        target = self.state["lists"].get(where or body.get("idList", card["idList"]))
        pos = body.get("pos", card["pos"])
        if target is None or target["idBoard"] != card["idBoard"] or not (pos in ("top", "bottom") or isinstance(pos, (int, float))):
            return 400, {"message": "invalid value for idList"}
        old = [card["idList"], card["pos"]]
        self.place(card_id, where or body.get("idList", card["idList"]), pos, ME)
        if self.state["lag"]:
            self.state["stale"][card_id] = old + [self.state["lag"]]
            self.state["lag"] = 0
        return 200, dict(card, id=card_id)

    def put(self, path, params=None, body=None):
        self.state["puts"].append({"path": path, "body": copy.deepcopy(body)})
        self.state["log"].append(["PUT", path])
        how = None
        for row in list(self.state["fail_puts"]):
            row[0] -= 1
            if row[0] == 0:
                how = row[1]
                self.state["fail_puts"].remove(row)
        if how == "timeout":
            raise TimeoutError("made up")
        if isinstance(how, int):
            return how, {}, {"message": "Made-up refusal"}
        status, answer = self.apply(path, body, IDEAS if how == "elsewhere" else None)
        if how == "applied-timeout":
            raise TimeoutError("made up")
        if isinstance(how, str) and how.startswith("applied-"):
            return int(how[8:]), {}, {"message": "Made-up refusal"}
        if how == "second" and status == 200:
            self.add_card((body or {}).get("idList"), (body or {}).get("pos", "top"))
        return status, {}, copy.deepcopy(answer)

    # ------------------------------------------------------------ what someone else does

    def add_card(self, list_id, pos="top"):
        card_id = self.new_id("c")
        self.state["cards"][card_id] = {"name": "Made-up card added later", "idList": list_id, "idBoard": self.state["lists"][list_id]["idBoard"], "closed": False, "pos": 0, "shortLink": "fakeC%03d" % (self.state["next"] % 1000)}
        self.place(card_id, list_id, pos, ALICE)
        return card_id

    def edit(self, what, card=None, text=""):
        """Someone else, the admin, changes the board."""
        card_id = self.find_card(card) if card else None
        if what == "move":
            self.place(card_id, self.find_list(text), "bottom", ALICE)
        elif what == "top":
            self.place(card_id, self.state["cards"][card_id]["idList"], "top", ALICE)
        elif what == "archive":
            self.state["cards"][card_id]["closed"] = True
        elif what in ("tick", "untick"):
            for checklist in self.state["checklists"].values():
                if checklist["idCard"] == card_id:
                    wanted = "incomplete" if what == "tick" else "complete"
                    for item in checklist["items"]:
                        if item["state"] == wanted:
                            item["state"] = "complete" if what == "tick" else "incomplete"
                            break
        elif what == "copy":
            new = self.add_card(self.state["cards"][card_id]["idList"], "bottom")
            self.state["cards"][new]["name"] = self.state["cards"][card_id]["name"]
        elif what == "add-card":
            self.add_card(self.find_list(text), "top")
        elif what == "archive-list":
            self.state["lists"][self.find_list(text)]["closed"] = True
        elif what == "add-list":
            self.state["lists"][self.new_id("a")] = {"name": text, "idBoard": SANDBOX, "closed": False, "pos": GAP * 50 + self.state["next"]}
        elif what == "rename-list":
            old, _, new = text.partition("::")
            self.state["lists"][self.find_list(old)]["name"] = new
        else:
            raise ValueError(what)


def knob(text):
    which, _, what = text.partition(":")
    return [int(which), int(what) if what.isdigit() else what]


def main():
    parser = argparse.ArgumentParser(description="The made-up Trello's state, for records.")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("show", "set", "edit"):
        sub = commands.add_parser(command)
        sub.add_argument("--state", required=True)
        if command == "set":
            sub.add_argument("--fail-put", type=knob, action="append", default=[])
            sub.add_argument("--lag", type=int)
            sub.add_argument("--read-only", action="store_true")
            sub.add_argument("--observer", action="store_true")
            sub.add_argument("--no-history", action="store_true")
            sub.add_argument("--history-lag", type=int)
        if command == "edit":
            sub.add_argument("what", choices=("move", "top", "archive", "tick", "untick", "add-card", "archive-list", "add-list", "rename-list", "copy"))
            sub.add_argument("first", nargs="?", default="")
            sub.add_argument("second", nargs="?", default="")
    args = parser.parse_args()
    path = os.path.join(args.state, "fake-trello.json")
    fake = FakeTrello.open(path)
    if args.command == "set":
        fake.fail_puts = fake.fail_puts + args.fail_put
        if args.lag is not None:
            fake.lag = args.lag
        if args.history_lag is not None:
            fake.history_lag, fake.actions_then = args.history_lag, len(fake.actions)
        fake.read_only, fake.observer, fake.no_history = fake.read_only or args.read_only, fake.observer or args.observer, fake.no_history or args.no_history
        print("The made-up Trello was told: fail_puts=%s lag=%s read_only=%s observer=%s no_history=%s" % (json.dumps(fake.fail_puts), fake.lag, fake.read_only, fake.observer, fake.no_history))
    elif args.command == "edit":
        on_card = args.what in ("move", "top", "archive", "tick", "untick", "copy")
        fake.edit(args.what, args.first if on_card else None, args.second if on_card else args.first)
        print("Someone else, the admin, changed the made-up board: %s %s." % (args.what, " ".join(json.dumps(word) for word in (args.first, args.second) if word)))
    else:
        writes = [row for row in fake.log if row[0] != "GET"]
        print("The made-up Trello holds, at this moment. Writes (PUTs) it has received: %d. Reads (GETs): %d." % (len(writes), len(fake.log) - len(writes)))
        for row in fake.puts:
            print("  PUT %s %s" % (row["path"], json.dumps(row["body"], sort_keys=True)))
        for list_id, row in sorted(fake.lists.items(), key=lambda pair: pair[1]["pos"]):
            if row["idBoard"] != SANDBOX:
                continue
            print("  list %s %s%s:" % (list_id, json.dumps(row["name"]), "  ARCHIVED" if row["closed"] else ""))
            for at, card_id in enumerate(fake.order(list_id), 1):
                items = [item["state"] for checklist in fake.checklists.values() if checklist["idCard"] == card_id for item in checklist["items"]]
                print("      %d. card %s (%s)%s" % (at, card_id, fake.cards[card_id]["shortLink"], "  checklist %d of %d ticked" % (items.count("complete"), len(items)) if items else ""))
        archived = [card_id for card_id, card in sorted(fake.cards.items()) if card["closed"] and card["idBoard"] == SANDBOX]
        print("  archived cards: %s" % (", ".join("%s in list %s" % (card_id, fake.cards[card_id]["idList"]) for card_id in archived) or "none"))
        moves = [row for row in fake.actions if "listAfter" in row["data"]]
        print("  moves between lists in the cards' histories: %d" % len(moves))
        for row in moves:
            print("      action %s: card %s from list %s to list %s, by %s" % (row["id"], row["data"]["card"]["id"], row["data"]["listBefore"]["id"], row["data"]["listAfter"]["id"], "the token's member" if row["idMemberCreator"] == ME else "someone else"))
    fake.save(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
