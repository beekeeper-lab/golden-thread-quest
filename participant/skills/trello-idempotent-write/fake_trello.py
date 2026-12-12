#!/usr/bin/env python3
"""A made-up Trello that holds cards with checklists and labels, for testing the resumable write. No network.
Everything here, every board, list, card, label and member, is made up.

It answers the requests `write.py` makes, in the shapes Trello's published API describes:

    GET  /members/me?fields=id
    GET  /tokens/{token}?fields=permissions,dateExpires,idMember
    GET  /lists/{id}?fields=name,closed,idBoard
    GET  /boards/{id}?fields=name,closed,prefs
    GET  /boards/{id}/memberships?filter=all
    GET  /boards/{id}/labels?fields=name,color&limit=1000
    GET  /boards/{id}/cards?filter=all&fields=name,desc,idList,idBoard,closed,idLabels,shortLink&limit=1000
    GET  /cards/{id}?fields=name,desc,idList,idBoard,closed,idLabels,shortLink
    GET  /cards/{id}/checklists?checkItems=all&checkItem_fields=name,state,pos&fields=name,pos,idCard
    POST /cards                          body {"idList", "name", "desc", "pos"}
    POST /checklists                     body {"idCard", "name", "pos"}
    POST /checklists/{id}/checkItems     body {"name", "pos"}
    POST /cards/{id}/idLabels            body {"value"}

IT GIVES ONLY WHAT IS ASKED FOR: the fields named in `fields`, archived cards only with `filter=all`, every member
of a board only with `filter=all`, a checklist's items only with `checkItems=all`, and no more cards than `limit`.
It keeps ONE LIST, IN ORDER, of every request it receives, reads and writes together (`log`), beside the two lists
of its reads and of its writes.

One member whose token this is, 80e0..01, an ordinary member of the sandbox board. The token may read and write
boards and expires on 1 January 2027.

Three made-up boards:

    80b0..01  "Made-up sandbox board"   private. Lists 80a0..01 "To do" and 80a0..04 "Doing". Labels: one green,
              one yellow, one red, and TWO blue ones.
    80b0..02  "Made-up team board"      private. List 80a0..02. Stands for a board that must not be written to.
    80b0..03  "Made-up public board"    PUBLIC. List 80a0..03.

The sandbox board starts with two cards that are nothing to do with any write: "Made-up older card" in "To do", and
"Made-up archived card", archived.

IT IS A MODEL, AND IT CAN BE WRONG ABOUT THE REAL TRELLO. What a real Trello does is shown by the real run.

IT HAS NO RULE AGAINST A SECOND CARD, CHECKLIST OR ITEM WITH THE SAME NAME. It stores each, as the real Trello does,
so that only the workflow under test stands in the way of a duplicate. Attaching a label a card already has is
answered 400 and changes nothing.

Things it can be made to do. From a test, set the attribute. From the command line, `set` keeps it in the state file.

    fail_posts    a list of [which POST from now, counting from 1; what happens]. What happens is one of:
                    a status number   answered with it, and nothing is done
                    "timeout"         nothing is done, and no answer comes
                    "applied-timeout" THE CALL IS DONE, and then no answer comes
                    "killed"          THE CALL IS DONE, and then the program is interrupted (as Ctrl-C would): it still
                                      gets to run its own tidying-up
                    "dead"            THE CALL IS DONE, this made-up Trello saves what it holds, and THE PROGRAM IS
                                      ENDED AT ONCE (os._exit), as if the computer had killed it: it gets to do nothing more
    lag           after the next card is created, this many reads of the board's cards do not show it yet.
    read_only     the token may read boards and may not write to them.
    observer      the token's member is an observer of the sandbox board.

    fake_trello.py show   --state DIR
    fake_trello.py set    --state DIR [--fail-post N:WHAT ...] [--lag N] [--read-only] [--observer]
    fake_trello.py edit   --state DIR --key KEY WHAT [TEXT]        a person edits the card that carries the key:
        title TEXT | describe TEXT (a line is put above the key line) | drop-key-line | spoil-key-line | move |
        archive | delete | tick TEXT | add-item TEXT | add-checklist TEXT | add-label COLOUR | copy | to-team-board
"""
import argparse
import copy
import json
import os
import re
import sys

TOKEN_PATH = "/tokens/made-up-token-for-the-fake"
SANDBOX, TEAM, PUBLIC = "80b000000000000000000001", "80b000000000000000000002", "80b000000000000000000003"
ME, ALICE = "80e000000000000000000001", "80e000000000000000000002"
TODO, TEAM_LIST, PUBLIC_LIST, DOING = "80a000000000000000000001", "80a000000000000000000002", "80a000000000000000000003", "80a000000000000000000004"
KEY_WORD = "gtq-write-key:"


def tid(kind, number):
    return "80%s%021d" % (kind, number)


LABELS = {tid("d", 1): "green", tid("d", 2): "yellow", tid("d", 3): "red", tid("d", 4): "blue", tid("d", 5): "blue"}


def default_state():
    boards = {SANDBOX: {"name": "Made-up sandbox board", "closed": False, "permissionLevel": "private"}, TEAM: {"name": "Made-up team board", "closed": False, "permissionLevel": "private"},
              PUBLIC: {"name": "Made-up public board", "closed": False, "permissionLevel": "public"}}
    lists = {TODO: {"name": "To do", "idBoard": SANDBOX, "closed": False}, DOING: {"name": "Doing", "idBoard": SANDBOX, "closed": False},
             TEAM_LIST: {"name": "Team list", "idBoard": TEAM, "closed": False}, PUBLIC_LIST: {"name": "Public list", "idBoard": PUBLIC, "closed": False}}
    cards = {tid("c", 1): {"name": "Made-up older card", "desc": "Nothing to do with any write.", "idList": TODO, "idBoard": SANDBOX, "closed": False, "idLabels": [tid("d", 3)], "shortLink": "fakeC001"},
             tid("c", 2): {"name": "Made-up archived card", "desc": "", "idList": TODO, "idBoard": SANDBOX, "closed": True, "idLabels": [], "shortLink": "fakeC002"}}
    return {"boards": boards, "lists": lists, "cards": cards, "checklists": {}, "next": 900, "posts": [], "gets": [], "log": [], "fail_posts": [], "post_count": 0, "lag": 0, "hidden": [],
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

    def new_id(self, kind):
        self.state["next"] += 1
        return tid(kind, self.state["next"])

    def with_key(self, key):
        """The ids of the cards whose description has the key line, on any board."""
        line = "%s %s" % (KEY_WORD, key)
        return [card_id for card_id, card in sorted(self.state["cards"].items()) if line in [row.strip() for row in card["desc"].split("\n")]]

    # ------------------------------------------------------------ reads

    def get(self, path, params=None):
        params = params or {}
        self.state["gets"].append(path if path != TOKEN_PATH else "/tokens/[the token]")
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
            whole = {"id": tid("9", 1), "idMember": ME, "dateExpires": self.state["expires"],
                     "permissions": [{"idModel": "*", "modelType": "Board", "read": True, "write": not self.state["read_only"]}, {"idModel": ME, "modelType": "Member", "read": True, "write": False}]}
            return 200, {}, whole if asked == ["all"] else {name: value for name, value in whole.items() if name == "id" or name in asked}
        if parts[0] == "lists" and len(parts) == 2 and parts[1] in self.state["lists"]:
            return 200, {}, only(dict(self.state["lists"][parts[1]], id=parts[1]), "name,closed,idBoard,pos")
        if parts[0] == "boards" and len(parts) in (2, 3) and parts[1] in self.state["boards"]:
            board = self.state["boards"][parts[1]]
            if len(parts) == 2:
                return 200, {}, only({"id": parts[1], "name": board["name"], "closed": board["closed"], "desc": "Made-up description", "prefs": {"permissionLevel": board["permissionLevel"], "comments": "members"}}, "name,desc,closed")
            if parts[2] == "memberships":
                rows = [{"id": tid("7", 1), "idMember": ME, "memberType": "observer" if self.state["observer"] and parts[1] == SANDBOX else "normal", "deactivated": False, "unconfirmed": False},
                        {"id": tid("7", 2), "idMember": ALICE, "memberType": "admin", "deactivated": False, "unconfirmed": False}]
                return 200, {}, [row for row in rows if params.get("filter") == "all" or row["memberType"] == "admin"]
            if parts[2] == "labels":
                rows = [{"id": label_id, "idBoard": SANDBOX, "name": "", "color": colour} for label_id, colour in sorted(LABELS.items())] if parts[1] == SANDBOX else []
                return 200, {}, [only(row, "name,color") for row in rows][:int(params.get("limit", 50))]
            if parts[2] == "cards":
                hidden = self.state["hidden"]
                if hidden:
                    hidden[1] -= 1
                    if hidden[1] < 0:
                        self.state["hidden"] = hidden = []
                rows = [dict(card, id=card_id) for card_id, card in sorted(self.state["cards"].items())
                        if card["idBoard"] == parts[1] and (params.get("filter") == "all" or not card["closed"]) and not (hidden and card_id == hidden[0])]
                rows = rows[:int(params["limit"])] if "limit" in params else rows
                return 200, {}, [only(row, "name,desc,idList,idBoard,closed,idLabels,shortLink,pos") for row in rows]
        if parts[0] == "cards" and len(parts) in (2, 3):
            card_id = parts[1] if parts[1] in self.state["cards"] else None
            if card_id is None:
                return missing
            if len(parts) == 2:
                return 200, {}, only(dict(self.state["cards"][card_id], id=card_id), "name,desc,idList,idBoard,closed,idLabels,shortLink")
            if parts[2] == "checklists":
                found = []
                for checklist_id, checklist in sorted(self.state["checklists"].items()):
                    if checklist["idCard"] != card_id:
                        continue
                    row = only({"id": checklist_id, "name": checklist["name"], "idCard": card_id, "idBoard": self.state["cards"][card_id]["idBoard"], "pos": checklist["pos"]}, "name,pos,idCard,idBoard")
                    if params.get("checkItems") == "all":
                        row["checkItems"] = [only(dict(item, idChecklist=checklist_id), "name,nameData,pos,state,due,idMember,idChecklist", "checkItem_fields") for item in checklist["items"]]
                    found.append(row)
                return 200, {}, found
        return missing

    # ------------------------------------------------------------ writes

    def apply(self, path, body):
        """Does one call. Returns (status, answer)."""
        body = body or {}
        if self.state["read_only"] or self.state["observer"]:
            return 401, {"message": "unauthorized permission requested"}
        item = re.fullmatch(r"/checklists/([0-9a-f]{24})/checkItems", path)
        label = re.fullmatch(r"/cards/([0-9a-f]{24})/idLabels", path)
        if path == "/cards":
            column = self.state["lists"].get(body.get("idList"))
            if column is None or not isinstance(body.get("name"), str) or not body["name"]:
                return 400, {"message": "invalid value for idList"}
            card_id = self.new_id("c")
            self.state["cards"][card_id] = {"name": body["name"], "desc": body.get("desc", ""), "idList": body["idList"], "idBoard": column["idBoard"], "closed": False, "idLabels": [],
                                            "shortLink": "fakeC%03d" % (self.state["next"] % 1000)}
            if self.state["lag"]:
                self.state["hidden"] = [card_id, self.state["lag"]]
                self.state["lag"] = 0
            return 200, dict(self.state["cards"][card_id], id=card_id)
        if path == "/checklists":
            if body.get("idCard") not in self.state["cards"] or not isinstance(body.get("name"), str) or not body["name"]:
                return 400, {"message": "invalid value for idCard"}
            checklist_id = self.new_id("b")
            self.state["checklists"][checklist_id] = {"idCard": body["idCard"], "name": body["name"], "pos": 16384 * (1 + len(self.state["checklists"])), "items": []}
            return 200, {"id": checklist_id, "name": body["name"], "idCard": body["idCard"], "checkItems": []}
        if item:
            checklist = self.state["checklists"].get(item.group(1))
            if checklist is None or not isinstance(body.get("name"), str) or not body["name"]:
                return 404 if checklist is None else 400, {"message": "invalid value"}
            row = {"id": self.new_id("f"), "name": body["name"], "state": "incomplete", "pos": 16384 * (1 + len(checklist["items"]))}
            checklist["items"].append(row)
            return 200, dict(row, idChecklist=item.group(1))
        if label:
            card = self.state["cards"].get(label.group(1))
            if card is None or body.get("value") not in LABELS:
                return 404 if card is None else 400, {"message": "invalid value"}
            if body["value"] in card["idLabels"]:
                return 400, {"message": "that label is already on the card"}
            card["idLabels"].append(body["value"])
            return 200, list(card["idLabels"])
        return 404, {"message": "The requested resource was not found."}

    def post(self, path, params=None, body=None):
        self.state["posts"].append({"path": path, "body": copy.deepcopy(body)})
        self.state["log"].append(["POST", path])
        self.state["post_count"] += 1
        how = None
        for row in list(self.state["fail_posts"]):
            row[0] -= 1
            if row[0] == 0:
                how = row[1]
                self.state["fail_posts"].remove(row)
        if how == "timeout":
            raise TimeoutError("made up")
        if isinstance(how, int):
            return how, {}, {"message": "Made-up refusal"}
        status, answer = self.apply(path, body)
        if how == "applied-timeout":
            raise TimeoutError("made up")
        if how == "killed":
            raise KeyboardInterrupt()
        if how == "dead":
            self.save(self.path)
            os._exit(137)
        return status, {}, answer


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
            sub.add_argument("--fail-post", type=knob, action="append", default=[])
            sub.add_argument("--lag", type=int)
            sub.add_argument("--read-only", action="store_true")
            sub.add_argument("--observer", action="store_true")
        if command == "edit":
            sub.add_argument("--key", required=True)
            sub.add_argument("what", choices=("title", "describe", "drop-key-line", "spoil-key-line", "move", "archive", "delete", "tick", "add-item", "add-checklist", "add-label", "copy", "to-team-board"))
            sub.add_argument("text", nargs="?", default="")
    args = parser.parse_args()
    path = os.path.join(args.state, "fake-trello.json")
    fake = FakeTrello.open(path)
    if args.command == "set":
        fake.fail_posts = fake.fail_posts + args.fail_post
        if args.lag is not None:
            fake.lag = args.lag
        fake.read_only, fake.observer = fake.read_only or args.read_only, fake.observer or args.observer
        print("The made-up Trello was told: fail_posts=%s lag=%s read_only=%s observer=%s" % (json.dumps(fake.fail_posts), fake.lag, fake.read_only, fake.observer))
    elif args.command == "edit":
        found = fake.with_key(args.key)
        if len(found) != 1:
            print("The made-up Trello has %d cards with that key line, so there is not one to edit." % len(found))
            return 1
        card_id, line = found[0], "%s %s" % (KEY_WORD, args.key)
        card = fake.cards[card_id]
        lists = [c for c in fake.checklists.values() if c["idCard"] == card_id]
        if args.what == "title":
            card["name"] = args.text
        elif args.what == "describe":
            card["desc"] = card["desc"].replace(line, args.text + "\n\n" + line)
        elif args.what == "drop-key-line":
            card["desc"] = "\n".join(row for row in card["desc"].split("\n") if row.strip() != line).strip()
        elif args.what == "spoil-key-line":
            card["desc"] = card["desc"].replace(line, line + " (old)")
        elif args.what == "move":
            card["idList"] = DOING
        elif args.what == "archive":
            card["closed"] = True
        elif args.what == "delete":
            del fake.cards[card_id]
            fake.checklists = {k: v for k, v in fake.checklists.items() if v["idCard"] != card_id}
        elif args.what == "to-team-board":
            card.update(idBoard=TEAM, idList=TEAM_LIST)
        elif args.what == "copy":
            fake.cards[fake.new_id("c")] = dict(copy.deepcopy(card), shortLink="fakeC%03d" % (fake.state["next"] % 1000))
        elif args.what == "add-label":
            card["idLabels"].append([label_id for label_id, colour in sorted(LABELS.items()) if colour == args.text][0])
        elif args.what == "add-checklist":
            fake.checklists[fake.new_id("b")] = {"idCard": card_id, "name": args.text, "pos": 16384 * (1 + len(fake.checklists)), "items": []}
        elif not lists:
            print("The card has no checklist to change.")
            return 1
        elif args.what == "add-item":
            lists[0]["items"].append({"id": fake.new_id("f"), "name": args.text, "state": "incomplete", "pos": 16384 * (1 + len(lists[0]["items"]))})
        elif args.what == "tick":
            for item in lists[0]["items"]:
                if item["name"] == args.text:
                    item["state"] = "complete"
        print("A person edited the card with the key %s in the made-up Trello: %s%s." % (args.key, args.what, " " + json.dumps(args.text) if args.text else ""))
    else:
        print("The made-up Trello holds, at this moment. Writes (POSTs) it has received: %d. Reads (GETs): %d." % (len(fake.posts), len(fake.gets)))
        for card_id, card in sorted(fake.cards.items()):
            keys = [row.strip() for row in card["desc"].split("\n") if row.strip().startswith(KEY_WORD)]
            print("  card %s (%s) on board %s, list %s%s: %s. Labels: %s. %s" % (card_id, card["shortLink"], card["idBoard"], card["idList"], "  ARCHIVED" if card["closed"] else "", json.dumps(card["name"]),
                                                                              ", ".join(LABELS[i] for i in card["idLabels"]) or "none", "Key line: %s" % keys[0] if keys else "No key line."))
            for checklist_id, checklist in sorted(fake.checklists.items()):
                if checklist["idCard"] == card_id:
                    print("      checklist %s %s: %s" % (checklist_id, json.dumps(checklist["name"]), ", ".join("%s%s" % (json.dumps(i["name"]), " (ticked)" if i["state"] == "complete" else "") for i in checklist["items"]) or "no items"))
    fake.save(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
