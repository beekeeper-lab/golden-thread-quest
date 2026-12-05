#!/usr/bin/env python3
"""A made-up Trello for testing the connection check. No network. Every member, board and token here is made up.

It answers the requests `verify.py` makes, in the shapes Trello's published API describes:

    GET /members/me?fields=username,fullName
    GET /tokens/{token}?fields=permissions,dateExpires,dateCreated,idMember
    GET /members/me/boards?fields=closed&filter=all
    GET /boards/{id}?fields=closed
    GET /boards/{id}/lists?fields=closed&filter=open
    GET /boards/{id}/cards?fields=closed&filter=open&limit=1000

IT GIVES ONLY WHAT IS ASKED FOR: the fields named in `fields`, and closed boards only with `filter=all`. It keeps ONE
LIST, IN ORDER, of every request it receives (`log`): how many, and for what. WHAT THAT LIST CAN AND CANNOT SHOW: the
tool is handed this made-up Trello's reading door (`get`) and nothing else, so everything in the list is written down
as a GET. The list shows which things were asked for, how many times and in what order. It cannot show that the tool
would send a GET to a real Trello: the test that reads every request built for the real connection shows that.

The member whose token this is: 82e0..01 "checker_made_up". Boards:

    82b0..01  "Made-up sandbox board"   the member's. Three open lists, four open cards. The board a check EXPECTS.
    82b0..02  "Made-up empty board"     the member's. No list and no card. It can be read, and there is nothing on it.
    82b0..03  "Made-up team board"      the member's too. Two lists, one card. NOT on the expected list.
    82b0..04  "Made-up old board"       the member's, CLOSED. Seen only with filter=all.
    82b0..05  "Somebody else's board"   PRIVATE, and not the member's. It exists. Every read of it is answered 401.
    any other id                        does not exist. Answered 404.

IT IS A MODEL, AND IT CAN BE WRONG ABOUT THE REAL TRELLO. What a real Trello does is shown by the real run.

Things it can be made to do. From a test, set the attribute. From the command line, `set` keeps it in the state file.

    expires        when the token expires: a time such as 2026-12-07T10:00:00.000Z, or "never". By default 2027-06-01.
    board_write    whether the token may write to boards (default: no. The made-up token is read-only unless told).
    board_read     whether it may read boards (default: yes).
    account_write  whether it may write to the member's account (default: no).
    org_write      whether it may write to organisations (default: no).
    record         fields to put in the token's own record as they are, whatever their shape; "(absent)" leaves one out.
    for_board    the board the token is for: "*" for every board (the default), or one board's id.
    names_member   the member the token's own record names (default: the member whose token it is).
    revoked        the token has been revoked or has expired at Trello: every request is answered 401.
    hidden         a list of board ids the member no longer sees: left out of the member's boards, and answered 401.
    fail           a list of [the start of a path, what happens]: a status number, or "timeout" for no answer.

    fake_trello.py show --state DIR
    fake_trello.py set  --state DIR [--expires WHEN] [--board-write] [--account-write] [--no-board-read]
                                    [--for-board ID] [--revoked] [--hide ID ...] [--fail PATH:WHAT ...]
"""
import argparse
import copy
import json
import os
import sys

TOKEN_PATH = "/tokens/made-up-token-for-the-fake"
ME, OTHER = "82e000000000000000000001", "82e000000000000000000002"
SANDBOX, EMPTY, TEAM, OLD, PRIVATE = ("82b00000000000000000000%d" % n for n in range(1, 6))
NOWHERE = "82b000000000000000000099"


def tid(kind, number):
    return "82%s%021d" % (kind, number)


def default_state():
    boards = {SANDBOX: {"name": "Made-up sandbox board", "closed": False, "owner": ME, "lists": 3, "cards": 4}, EMPTY: {"name": "Made-up empty board", "closed": False, "owner": ME, "lists": 0, "cards": 0},
              TEAM: {"name": "Made-up team board", "closed": False, "owner": ME, "lists": 2, "cards": 1}, OLD: {"name": "Made-up old board", "closed": True, "owner": ME, "lists": 1, "cards": 0},
              PRIVATE: {"name": "Somebody else's board", "closed": False, "owner": OTHER, "lists": 5, "cards": 20}}
    return {"boards": boards, "log": [], "expires": "2027-06-01T00:00:00.000Z", "created": "2026-06-01T00:00:00.000Z", "board_write": False, "board_read": True, "account_write": False,
            "for_board": "*", "names_member": ME, "revoked": False, "hidden": [], "fail": [], "org_write": False, "record": {}}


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

    def seen(self, board_id):
        """Whether the token's member, with this token, may read this board."""
        board = self.state["boards"].get(board_id)
        return (board is not None and board["owner"] == ME and board_id not in self.state["hidden"] and self.state["board_read"]
                and self.state["for_board"] in ("*", board_id))

    def write(self, method, path, body=None):
        """A write is never done here. It is recorded, so that one sent by mistake would be found, and answered 401."""
        self.state["log"].append([method, path])
        return 401, {}, {"message": "unauthorized permission requested"}

    def get(self, path, params=None):
        params = params or {}
        self.state["log"].append(["GET", path if path != TOKEN_PATH else "/tokens/[the token]"])
        missing = (404, {}, {"message": "The requested resource was not found."})
        denied = (401, {}, {"message": "unauthorized permission requested"})
        for start, what in self.state["fail"]:
            if path.startswith(start):
                if what == "timeout":
                    raise TimeoutError("made up")
                return int(what), {}, {"message": "Made-up failure"}
        if self.state["revoked"]:
            return 401, {}, {"message": "invalid token"}
        parts = path.strip("/").split("/")

        def only(row, default):
            wanted = [field for field in params.get("fields", default).split(",") if field]
            return {field: copy.deepcopy(value) for field, value in row.items() if field == "id" or field in wanted}

        if path == "/members/me":
            return 200, {}, only({"id": ME, "username": "checker_made_up", "fullName": "Made-up Checker"}, "username,fullName")
        if path == TOKEN_PATH:
            asked = [name for name in params.get("fields", "all").split(",") if name]
            expires = self.state["expires"]
            whole = {"id": tid("8", 1), "idMember": self.state["names_member"], "dateCreated": self.state["created"], "dateExpires": None if expires == "never" else expires, "identifier": "Made-up application",
                     "permissions": [{"idModel": self.state["for_board"], "modelType": "Board", "read": self.state["board_read"], "write": self.state["board_write"]},
                                     {"idModel": ME, "modelType": "Member", "read": True, "write": self.state["account_write"]},
                                     {"idModel": "*", "modelType": "Organization", "read": True, "write": self.state["org_write"]}]}
            for name, value in self.state["record"].items():          # what a test puts in the token's record, or takes out of it with "(absent)"
                if value == "(absent)":
                    whole.pop(name, None)
                else:
                    whole[name] = copy.deepcopy(value)
            return 200, {}, whole if asked == ["all"] else {name: value for name, value in whole.items() if name == "id" or name in asked}
        if path == "/members/me/boards":
            rows = [dict(row, id=board_id) for board_id, row in sorted(self.state["boards"].items()) if self.seen(board_id) and (params.get("filter") == "all" or not row["closed"])]
            return 200, {}, [only(row, "name,closed") for row in rows]
        if parts[0] == "boards" and len(parts) in (2, 3):
            if parts[1] not in self.state["boards"]:
                return missing
            if not self.seen(parts[1]):
                return denied
            board = self.state["boards"][parts[1]]
            if len(parts) == 2:
                return 200, {}, only({"id": parts[1], "name": board["name"], "closed": board["closed"], "desc": "Made-up description"}, "name,desc,closed")
            if parts[2] == "lists":
                return 200, {}, [only({"id": tid("a", n), "name": "Made-up list %d" % n, "closed": False}, "name,closed") for n in range(1, board["lists"] + 1)]
            if parts[2] == "cards":
                rows = [only({"id": tid("c", n), "name": "Made-up card %d" % n, "closed": False}, "name,closed") for n in range(1, board["cards"] + 1)]
                return 200, {}, rows[:int(params["limit"])] if "limit" in params else rows
        return missing


def a_failure(text):
    path, _, what = text.rpartition(":")
    return [path, what]


def main():
    parser = argparse.ArgumentParser(description="The made-up Trello's state, for records.")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("show", "set"):
        sub = commands.add_parser(command)
        sub.add_argument("--state", required=True)
        if command == "set":
            sub.add_argument("--expires")
            sub.add_argument("--board-write", action="store_true")
            sub.add_argument("--account-write", action="store_true")
            sub.add_argument("--no-board-read", action="store_true")
            sub.add_argument("--for-board")
            sub.add_argument("--revoked", action="store_true")
            sub.add_argument("--hide", action="append", default=[])
            sub.add_argument("--fail", type=a_failure, action="append", default=[])
    args = parser.parse_args()
    path = os.path.join(args.state, "fake-trello.json")
    fake = FakeTrello.open(path)
    if args.command == "set":
        if args.expires:
            fake.expires = args.expires
        if args.for_board:
            fake.for_board = args.for_board
        fake.board_write, fake.account_write = fake.board_write or args.board_write, fake.account_write or args.account_write
        fake.board_read, fake.revoked = fake.board_read and not args.no_board_read, fake.revoked or args.revoked
        fake.hidden, fake.fail = fake.hidden + args.hide, fake.fail + args.fail
        print("The made-up Trello was told: expires=%s board_read=%s board_write=%s account_write=%s for_board=%s revoked=%s hidden=%d fail=%s" % (
            fake.expires, fake.board_read, fake.board_write, fake.account_write, fake.for_board, fake.revoked, len(fake.hidden), json.dumps(fake.fail)))
    else:
        kinds = sorted(set(row[0] for row in fake.log))
        print("The made-up Trello's own list of the requests it has received: %d. Kinds: %s." % (len(fake.log), ", ".join(kinds) or "none"))
        for method, where in fake.log:
            print("  %s %s" % (method, where))
    fake.save(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
