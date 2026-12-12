#!/usr/bin/env python3
"""A made-up Trello that holds a board with lists, labels, members and cards, for testing changes to a card's
name, description, due date, labels and members. No network. Everything here, every board, list, card, label and
member, is made up.

It answers the requests `update.py` makes, in the shapes Trello's published API describes:

    GET /members/me?fields=id
    GET /tokens/{token}?fields=permissions,dateExpires,idMember
    GET /cards/{id or short link}?fields=name,desc,due,idBoard,idList,closed,shortLink,idLabels,idMembers
    GET /boards/{id}?fields=name,closed
    GET /boards/{id}/lists?filter=all&fields=name,closed,pos
    GET /boards/{id}/memberships?filter=all
    GET /boards/{id}/labels?fields=name,color&limit=1000
    GET /boards/{id}/members?fields=username
    GET /boards/{id}/cards?filter=all&fields=name,desc,due,idList,closed,idLabels,idMembers&limit=1000
    PUT    /cards/{id}                         body: any of {"name", "desc", "due"}
    POST   /cards/{id}/idLabels                body {"value": label id}
    DELETE /cards/{id}/idLabels/{label id}
    POST   /cards/{id}/idMembers               body {"value": member id}
    DELETE /cards/{id}/idMembers/{member id}

IT GIVES ONLY WHAT IS ASKED FOR: the fields named in `fields`, archived lists and cards only with `filter=all`, and
no more cards or labels than `limit`. It keeps ONE LIST, IN ORDER, of every request it receives, reads and writes
together (`log`), and every write with its body (`writes`).

Members: 81e0..01 "maker_made_up", whose token this is, an ordinary member of the sandbox board; 81e0..02
"alice_made_up", an admin; 81e0..03 "bob_made_up", an ordinary member. 81e0..04 "carol_made_up" is on the team
board only.

Two made-up boards:

    81b0..01  "Made-up sandbox board". Lists: 81a0..01 "To do", 81a0..02 "Doing", 81a0..03 "Old" (ARCHIVED).
              Labels: 81d0..01 "bug", 81d0..02 "feature", 81d0..03 "urgent", 81d0..04 "" (a colour with no name),
              81d0..05 and 81d0..06, both named "twin".
              Cards: 1 "Made-up card 1" in To do: a description, due 2026-12-01 09:00, label bug, member maker
                     2 "Made-up card 2" in To do: no description, no due date, no label, no member
                     3 "Made-up card 3" in Doing: a description of three lines, due 2026-12-20 12:30, labels bug
                       and feature, member alice
                     4 and 5, both "Made-up shared title", in Doing
                     6 "Made-up archived card", archived, in To do
                     7 "Made-up card in an archived list", in Old
    81b0..02  "Made-up team board". List 81a0..07 "To do", card 8, label 81d0..07 "bug". Stands for a board that must
              not be written to.

IT IS A MODEL, AND IT CAN BE WRONG ABOUT THE REAL TRELLO. What a real Trello does is shown by the real run.

IT HAS NO RULE OF ITS OWN ABOUT WHAT A CARD MAY BE CALLED OR WHEN IT MAY BE DUE, so that only the workflow under test
stands in the way. It answers 400 to: a label or member that is already on the card being added, one that is not on
it being removed, a label of another board, a member who is not on the board, a body with a field it does not know,
and a due date it cannot read.

Things it can be made to do. From a test, set the attribute. From the command line, `set` keeps it in the state file.

    fail_writes   a list of [which write from now, counting from 1; what happens]. What happens is one of:
                    a status number    answered with it, and nothing is done
                    "timeout"          nothing is done, and no answer comes
                    "applied-timeout"  THE WRITE IS DONE, and then no answer comes
                    "applied-403"      THE WRITE IS DONE, and it is answered 403 all the same (any status number)
    lag           after the next write, this many reads of the card still show it as it was before.
    on_read       a list of [which read of a single card from now, counting from 1; an edit]. AFTER that read is
                  answered, someone else makes the edit. An edit is [what, card, text], as for `edit` below.
    on_write      an edit that someone else makes at the moment the next write arrives, just BEFORE it is done.
    on_cards_read an edit that someone else makes just AFTER the next read of a board's list of all its cards is answered.
    token_board   the token's permission is for this board only (by default it is for every board).
    token_member  the token's own record names this member (by default, the member whose token it is).
    deactivated   the token's member is deactivated on the sandbox board.
    read_only     the token may read boards and may not write to them.
    observer      the token's member is an observer of the sandbox board.

    fake_trello.py show --state DIR
    fake_trello.py set  --state DIR [--fail-write N:WHAT ...] [--lag N] [--read-only] [--observer]
                                    [--on-read N:WHAT:CARD:TEXT ...] [--on-write WHAT:CARD:TEXT]
    fake_trello.py edit --state DIR WHAT CARD [TEXT]       someone else changes the board, as the admin:
        name CARD TEXT | desc CARD TEXT | due CARD VALUE-or-none | add-label CARD NAME | remove-label CARD NAME |
        add-member CARD USERNAME | remove-member CARD USERNAME | move CARD LIST | archive CARD | unarchive CARD |
        delete-label - NAME | rename-label - OLD::NEW | recreate-label - NAME | rename-list - OLD::NEW
"""
import argparse
import copy
import json
import os
import re
import sys

TOKEN_PATH = "/tokens/made-up-token-for-the-fake"
SANDBOX, TEAM = "81b000000000000000000001", "81b000000000000000000002"
ME, ALICE, BOB, CAROL = ("81e00000000000000000000%d" % n for n in (1, 2, 3, 4))
USERNAMES = {ME: "maker_made_up", ALICE: "alice_made_up", BOB: "bob_made_up", CAROL: "carol_made_up"}
GAP = 16384
DUE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,6})?Z")


def tid(kind, number):
    return "81%s%021d" % (kind, number)


TODO, DOING, OLD = (tid("a", n) for n in (1, 2, 3))
TEAM_LIST = tid("a", 7)
BUG, FEATURE, URGENT, NAMELESS, TWIN_1, TWIN_2, TEAM_BUG = (tid("d", n) for n in range(1, 8))


def default_state():
    boards = {SANDBOX: {"name": "Made-up sandbox board", "closed": False, "members": [ME, ALICE, BOB]}, TEAM: {"name": "Made-up team board", "closed": False, "members": [ME, CAROL]}}
    lists = {TODO: {"name": "To do", "idBoard": SANDBOX, "closed": False, "pos": GAP}, DOING: {"name": "Doing", "idBoard": SANDBOX, "closed": False, "pos": GAP * 2},
             OLD: {"name": "Old", "idBoard": SANDBOX, "closed": True, "pos": GAP * 3}, TEAM_LIST: {"name": "To do", "idBoard": TEAM, "closed": False, "pos": GAP}}
    labels = {BUG: {"name": "bug", "color": "red", "idBoard": SANDBOX}, FEATURE: {"name": "feature", "color": "green", "idBoard": SANDBOX}, URGENT: {"name": "urgent", "color": "orange", "idBoard": SANDBOX},
              NAMELESS: {"name": "", "color": "blue", "idBoard": SANDBOX}, TWIN_1: {"name": "twin", "color": "sky", "idBoard": SANDBOX}, TWIN_2: {"name": "twin", "color": "lime", "idBoard": SANDBOX},
              TEAM_BUG: {"name": "bug", "color": "red", "idBoard": TEAM}}
    rows = [(1, "Made-up card 1", TODO, "Made-up description of card 1.", "2026-12-01T09:00:00.000Z", [BUG], [ME], False),
            (2, "Made-up card 2", TODO, "", None, [], [], False),
            (3, "Made-up card 3", DOING, "Made-up description of card 3.\nIt has a second line.\nAnd a third.", "2026-12-20T12:30:00.000Z", [BUG, FEATURE], [ALICE], False),
            (4, "Made-up shared title", DOING, "", None, [], [], False), (5, "Made-up shared title", DOING, "", None, [], [], False),
            (6, "Made-up archived card", TODO, "", None, [], [], True), (7, "Made-up card in an archived list", OLD, "", None, [], [], False),
            (8, "Made-up card on the team board", TEAM_LIST, "", None, [TEAM_BUG], [CAROL], False)]
    cards = {tid("c", n): {"name": name, "idList": list_id, "idBoard": lists[list_id]["idBoard"], "closed": closed, "pos": GAP * n, "shortLink": "fakeC%03d" % n, "desc": desc, "due": due,
                           "dueComplete": False, "idLabels": list(label_ids), "idMembers": list(member_ids)} for n, name, list_id, desc, due, label_ids, member_ids, closed in rows}
    return {"boards": boards, "lists": lists, "labels": labels, "cards": cards, "writes": [], "log": [], "fail_writes": [], "lag": 0, "stale": {}, "on_read": [], "on_write": None, "on_cards_read": None, "token_board": "*", "token_member": ME, "deactivated": False, "next": 900,
            "read_only": False, "observer": False, "expires": "2027-01-01T00:00:00.000Z"}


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

    def find_card(self, ref):
        """A card's id, from its id or its short link."""
        if ref in self.state["cards"]:
            return ref
        found = [card_id for card_id, card in self.state["cards"].items() if card["shortLink"] == ref]
        return found[0] if found else None

    def find_label(self, name, board=SANDBOX):
        return [label_id for label_id, row in sorted(self.state["labels"].items()) if row["name"] == name and row["idBoard"] == board][0]

    def find_member(self, username):
        return [member_id for member_id, name in sorted(USERNAMES.items()) if name == username][0]

    def find_list(self, name, board=SANDBOX):
        return [list_id for list_id, row in sorted(self.state["lists"].items()) if row["name"] == name and row["idBoard"] == board][0]

    def as_read(self, card_id):
        """A card as a read shows it: as it was, while the made-up lag lasts."""
        stale = self.state["stale"].get(card_id)
        return dict(copy.deepcopy(stale[0] if stale else self.state["cards"][card_id]), id=card_id)

    def one_read(self, card_id):
        """Counts one read of a card against the lag, and against the edits waiting for a read."""
        stale = self.state["stale"].get(card_id)
        if stale:
            stale[1] -= 1
            if stale[1] <= 0:
                del self.state["stale"][card_id]
        for row in list(self.state["on_read"]):
            row[0] -= 1
            if row[0] == 0:
                self.state["on_read"].remove(row)
                self.edit(*row[1])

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
            return 200, {}, only({"id": ME, "username": USERNAMES[ME], "fullName": "Made-up Maker"}, "id,username,fullName")
        if path == TOKEN_PATH:
            asked = [name for name in params.get("fields", "all").split(",") if name]
            whole = {"id": tid("8", 1), "idMember": self.state["token_member"], "dateExpires": self.state["expires"],
                     "permissions": [{"idModel": self.state["token_board"], "modelType": "Board", "read": True, "write": not self.state["read_only"]}, {"idModel": ME, "modelType": "Member", "read": True, "write": False}]}
            return 200, {}, whole if asked == ["all"] else {name: value for name, value in whole.items() if name == "id" or name in asked}
        if parts[0] == "boards" and len(parts) in (2, 3) and parts[1] in self.state["boards"]:
            board = self.state["boards"][parts[1]]
            if len(parts) == 2:
                return 200, {}, only({"id": parts[1], "name": board["name"], "closed": board["closed"], "desc": "Made-up description"}, "name,desc,closed")
            if parts[2] == "lists":
                rows = [dict(row, id=list_id) for list_id, row in sorted(self.state["lists"].items()) if row["idBoard"] == parts[1] and (params.get("filter") == "all" or not row["closed"])]
                return 200, {}, [only(row, "name,closed,idBoard,pos") for row in rows]
            if parts[2] == "memberships":
                kinds = {ME: "observer" if self.state["observer"] and parts[1] == SANDBOX else "normal", ALICE: "admin"}
                rows = [{"id": tid("7", at), "idMember": member, "memberType": kinds.get(member, "normal"), "deactivated": member == ME and self.state["deactivated"] and parts[1] == SANDBOX, "unconfirmed": False} for at, member in enumerate(board["members"], 1)]
                return 200, {}, [row for row in rows if params.get("filter") == "all" or row["memberType"] == "admin"]
            if parts[2] == "labels":
                rows = [dict(row, id=label_id) for label_id, row in sorted(self.state["labels"].items()) if row["idBoard"] == parts[1]]
                return 200, {}, [only(row, "name,color,idBoard") for row in rows[:int(params.get("limit", 50))]]
            if parts[2] == "members":
                return 200, {}, [only({"id": member, "username": USERNAMES[member], "fullName": "Made-up person"}, "fullName,username") for member in board["members"]]
            if parts[2] == "cards":
                rows = [self.as_read(card_id) for card_id in sorted(self.state["cards"])]
                rows = [row for row in rows if row["idBoard"] == parts[1] and (params.get("filter") == "all" or not row["closed"])]
                rows = rows[:int(params["limit"])] if "limit" in params else rows
                answer = [only(row, "name,desc,due,idList,idBoard,closed,shortLink,pos,idLabels,idMembers") for row in rows]
                if self.state["on_cards_read"]:
                    edit, self.state["on_cards_read"] = self.state["on_cards_read"], None
                    self.edit(*edit)
                return 200, {}, answer
        if parts[0] == "cards" and len(parts) == 2:
            card_id = self.find_card(parts[1])
            if card_id is None:
                return missing
            row = self.as_read(card_id)
            self.one_read(card_id)
            return 200, {}, only(row, "name,desc,due,dueComplete,idList,idBoard,closed,shortLink,pos,idLabels,idMembers")
        return missing

    # ------------------------------------------------------------ the writes

    def apply(self, method, path, body):
        """Does one write. Returns (status, answer)."""
        found = re.fullmatch(r"/cards/([0-9a-f]{24})(?:/(idLabels|idMembers)(?:/([0-9a-f]{24}))?)?", path)
        if self.state["read_only"] or self.state["observer"]:
            return 401, {"message": "unauthorized permission requested"}
        if not found or found.group(1) not in self.state["cards"]:
            return 404, {"message": "The requested resource was not found."}
        card_id, part, other = found.groups()
        card = self.state["cards"][card_id]
        bad = 400, {"message": "invalid value"}
        if method == "PUT" and part is None:
            body = body or {}
            if not body or not set(body) <= {"name", "desc", "due"} or ("due" in body and body["due"] is not None and not (isinstance(body["due"], str) and DUE.fullmatch(body["due"]))):
                return bad
            if not all(isinstance(body[key], str) for key in ("name", "desc") if key in body):
                return bad
            card.update(body)
            return 200, dict(card, id=card_id)
        if part is None:
            return bad
        held = card[part]
        if method == "POST" and other is None:
            value = (body or {}).get("value")
            known = (value in self.state["labels"] and self.state["labels"][value]["idBoard"] == card["idBoard"]) if part == "idLabels" else value in self.state["boards"][card["idBoard"]]["members"]
            if not known or value in held:
                return bad
            held.append(value)
            return 200, list(held)
        if method == "DELETE" and other is not None:
            if other not in held:
                return bad
            held.remove(other)
            return 200, {"_value": None}
        return bad

    def write(self, method, path, body=None):
        self.state["writes"].append({"method": method, "path": path, "body": copy.deepcopy(body)})
        self.state["log"].append([method, path])
        if self.state["on_write"]:
            edit, self.state["on_write"] = self.state["on_write"], None
            self.edit(*edit)
        how = None
        for row in list(self.state["fail_writes"]):
            row[0] -= 1
            if row[0] == 0:
                how = row[1]
                self.state["fail_writes"].remove(row)
        if how == "timeout":
            raise TimeoutError("made up")
        if isinstance(how, int):
            return how, {}, {"message": "Made-up refusal"}
        found = re.match(r"/cards/([0-9a-f]{24})", path)
        before = copy.deepcopy(self.state["cards"].get(found.group(1))) if found else None
        status, answer = self.apply(method, path, body)
        if self.state["lag"] and status == 200 and before is not None:
            self.state["stale"][found.group(1)] = [before, self.state["lag"]]
            self.state["lag"] = 0
        if how == "applied-timeout":
            raise TimeoutError("made up")
        if isinstance(how, str) and how.startswith("applied-"):
            return int(how[8:]), {}, {"message": "Made-up refusal"}
        return status, {}, copy.deepcopy(answer)

    # ------------------------------------------------------------ what someone else does

    def edit(self, what, card=None, text=""):
        """Someone else, the admin, changes the board."""
        card_id = self.find_card(card) if card and card != "-" else None
        held = self.state["cards"][card_id] if card_id else None
        if what == "name":
            held["name"] = text
        elif what == "desc":
            held["desc"] = text
        elif what == "due":
            held["due"] = None if text == "none" else text
        elif what in ("add-label", "remove-label"):
            label = self.find_label(text)
            (held["idLabels"].append if what == "add-label" else held["idLabels"].remove)(label)
        elif what in ("add-member", "remove-member"):
            member = self.find_member(text)
            (held["idMembers"].append if what == "add-member" else held["idMembers"].remove)(member)
        elif what == "move":
            held["idList"] = self.find_list(text)
        elif what == "archive":
            held["closed"] = True
        elif what == "delete-label":
            label = self.find_label(text)
            del self.state["labels"][label]
            for row in self.state["cards"].values():
                if label in row["idLabels"]:
                    row["idLabels"].remove(label)
        elif what == "rename-label":
            old, _, new = text.partition("::")
            self.state["labels"][self.find_label(old)]["name"] = new
        elif what == "recreate-label":          # deleted, and a new label made with the same name: another id, and on no card
            row = self.state["labels"][self.find_label(text)]
            self.edit("delete-label", "-", text)
            self.state["next"] += 1
            self.state["labels"][tid("d", self.state["next"])] = dict(row)
        elif what == "rename-list":
            old, _, new = text.partition("::")
            self.state["lists"][self.find_list(old)]["name"] = new
        elif what == "unarchive":
            held["closed"] = False
        else:
            raise ValueError(what)


EDITS = ("name", "desc", "due", "add-label", "remove-label", "add-member", "remove-member", "move", "archive", "unarchive", "delete-label", "rename-label", "recreate-label", "rename-list")


def knob(text):
    which, _, what = text.partition(":")
    return [int(which), int(what) if what.isdigit() else what]


def an_edit(text):
    parts = text.split(":", 2)
    if parts[0] not in EDITS:
        raise argparse.ArgumentTypeError("not an edit")
    return parts + [""] * (3 - len(parts))


def timed_edit(text):
    which, _, rest = text.partition(":")
    return [int(which), an_edit(rest)]


def main():
    parser = argparse.ArgumentParser(description="The made-up Trello's state, for records.")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("show", "set", "edit"):
        sub = commands.add_parser(command)
        sub.add_argument("--state", required=True)
        if command == "set":
            sub.add_argument("--fail-write", type=knob, action="append", default=[])
            sub.add_argument("--lag", type=int)
            sub.add_argument("--read-only", action="store_true")
            sub.add_argument("--observer", action="store_true")
            sub.add_argument("--on-read", type=timed_edit, action="append", default=[])
            sub.add_argument("--on-write", type=an_edit)
        if command == "edit":
            sub.add_argument("what", choices=EDITS)
            sub.add_argument("card")
            sub.add_argument("text", nargs="?", default="")
    args = parser.parse_args()
    path = os.path.join(args.state, "fake-trello.json")
    fake = FakeTrello.open(path)
    if args.command == "set":
        fake.fail_writes = fake.fail_writes + args.fail_write
        fake.on_read = fake.on_read + args.on_read
        if args.on_write:
            fake.on_write = args.on_write
        if args.lag is not None:
            fake.lag = args.lag
        fake.read_only, fake.observer = fake.read_only or args.read_only, fake.observer or args.observer
        print("The made-up Trello was told: fail_writes=%s lag=%s read_only=%s observer=%s, edits waiting for a read: %d, an edit waiting for the next write: %s" % (
            json.dumps(fake.fail_writes), fake.lag, fake.read_only, fake.observer, len(fake.on_read), "yes" if fake.on_write else "no"))
    elif args.command == "edit":
        fake.edit(args.what, args.card, args.text)
        print("Someone else, the admin, changed the made-up board: %s %s." % (args.what, " ".join(json.dumps(word) for word in (args.card, args.text) if word and word != "-")))
    else:
        writes = [row for row in fake.log if row[0] != "GET"]
        print("The made-up Trello holds, at this moment. Writes it has received: %d. Reads (GETs): %d." % (len(writes), len(fake.log) - len(writes)))
        for row in fake.writes:
            print("  %s %s %s" % (row["method"], row["path"], json.dumps(row["body"], sort_keys=True, ensure_ascii=False) if row["body"] is not None else ""))
        names = {label_id: row["name"] for label_id, row in fake.labels.items()}
        for card_id, card in sorted(fake.cards.items()):
            if card["idBoard"] != SANDBOX:
                continue
            print("  card %s (%s) in list %s%s" % (card_id, card["shortLink"], card["idList"], "  ARCHIVED" if card["closed"] else ""))
            print("      name:        %s" % json.dumps(card["name"], ensure_ascii=False))
            print("      description: %s" % json.dumps(card["desc"], ensure_ascii=False))
            print("      due:         %s" % (card["due"] or "none"))
            print("      labels:      %s" % (", ".join(sorted(json.dumps(names.get(label, "?")) for label in card["idLabels"])) or "none"))
            print("      members:     %s" % (", ".join(sorted(USERNAMES[member] for member in card["idMembers"])) or "none"))
    fake.save(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
