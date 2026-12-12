#!/usr/bin/env python3
"""A made-up GitHub for the tests and records of write.py. It is kept as one JSON file in the state folder.

EVERYTHING IN IT IS MADE UP: the organisation, the repositories, the accounts, the issues.

    made-up-org/sandbox   PRIVATE. On the allowlist of the tests. The account may push to it.
        labels: bug, documentation, enhancement, question
        1  open    "Made-up issue 1", opened by alice. One comment, by alice.
        2  closed  "Made-up issue 2", opened by the account.
        3  open    a PULL REQUEST, opened by alice.
    made-up-org/team      Stands for a repository that must not be written to. No issues.

IT IS A MODEL, AND IT CAN BE WRONG ABOUT THE REAL GITHUB. What a real GitHub does is shown by the real run.

It answers the reads and the three writes write.py uses, and no other:
    GET  /user
    GET  /repos/{owner}/{name}
    GET  /repos/{owner}/{name}/labels?per_page=&page=
    GET  /repos/{owner}/{name}/issues?state=all&per_page=&page=
    GET  /repos/{owner}/{name}/issues/{n}
    GET  /repos/{owner}/{name}/issues/{n}/comments?per_page=&page=
    POST /repos/{owner}/{name}/issues                      {title, body}
    POST /repos/{owner}/{name}/issues/{n}/labels           {labels: [...]}     a label not in the repository: 422
    POST /repos/{owner}/{name}/issues/{n}/comments         {body}
IT HAS NO RULE AGAINST A SECOND ISSUE WITH THE SAME TITLE OR KEY: it makes whatever it is told to, as the real one
does, so that only the workflow under test stands in the way.

Things it can be made to do. From a test, set the attribute. From the command line, `set` keeps it in the state file.

    fail_writes   a list of [which write from now, counting from 1; what happens]: a status number (answered with it,
                  nothing done), "timeout" (nothing done, no answer), "applied-timeout" (DONE, then no answer),
                  "applied-500" (DONE, and answered 500 all the same).
    list_lag      this many readings of the list of issues, from now, leave out any issue made since this was set.
    on_write      an edit someone else makes at the moment the next write arrives, just before it is done.
    rights        what the account may do in the sandbox: a list such as ["pull"]. Default: pull, triage, push.

    fake_github.py show --state DIR
    fake_github.py set  --state DIR [--fail-write N:WHAT ...] [--list-lag N] [--on-write WHAT:NUMBER:TEXT] [--rights A,B]
    fake_github.py edit --state DIR WHAT NUMBER [TEXT]       someone else, alice, or a person by hand, changes the repository:
        new-issue 0 TITLE (alice opens an issue with that title) | new-issue-mine 0 TITLE (the account does, by hand, with no key) |
        retitle NUMBER TITLE | retext NUMBER TEXT (the text is replaced whole) | add-text NUMBER TEXT (put before the text, the mark kept) |
        unmark NUMBER (the last line of the text is taken off) | close NUMBER | delete NUMBER | label NUMBER NAME | unlabel NUMBER NAME |
        comment NUMBER TEXT (by alice) | edit-comment ID TEXT (put before a comment's text, its mark kept) | delete-comment ID |
        copy NUMBER (the account makes a second issue with the same title and text, as a retry would) | drop-label 0 NAME (from the repository)
"""
import argparse
import copy
import json
import os
import re
import sys

SANDBOX, TEAM = "made-up-org/sandbox", "made-up-org/team"
ME, ALICE = 9001, 9002
LOGINS = {ME: "maker-made-up", ALICE: "alice-made-up"}


def default_state():
    def issue(number, state="open", by=ALICE, pull=False):
        return {"id": 700000 + number, "title": "Made-up %s %d" % ("pull request" if pull else "issue", number), "state": state, "user": by, "pull": pull, "body": "Made-up text of number %d." % number, "labels": []}
    return {"issues": {SANDBOX: {"1": issue(1), "2": issue(2, "closed", ME), "3": issue(3, pull=True)}, TEAM: {}},
            "labels": {SANDBOX: ["bug", "documentation", "enhancement", "question"], TEAM: ["bug"]},
            "comments": [{"id": 800001, "repo": SANDBOX, "issue": 1, "user": ALICE, "body": "Made-up first comment."}],
            "next": 100, "writes": [], "log": [], "fail_writes": [], "list_lag": 0, "hidden": [], "on_write": None, "rights": ["pull", "triage", "push"],
            "repos": {SANDBOX: {"id": 600001, "private": True, "archived": False, "has_issues": True}, TEAM: {"id": 600002, "private": True, "archived": False, "has_issues": True}}}


class FakeGitHub:
    def __init__(self, state=None):
        self.state = copy.deepcopy(state) if state else default_state()

    def __getattr__(self, name):
        if name != "state" and name in self.__dict__.get("state", {}):
            return self.state[name]
        raise AttributeError(name)

    def __setattr__(self, name, value):
        if name != "state" and name in self.__dict__.get("state", {}):
            if name == "list_lag":
                self.state["hidden"] = []
            self.state[name] = value
        else:
            object.__setattr__(self, name, value)

    @classmethod
    def open(cls, path):
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                return cls(json.load(f))
        return cls()

    def save(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.state, f, indent=1, sort_keys=True)
            f.write("\n")

    def new_id(self, base):
        self.state["next"] += 1
        return base + self.state["next"]

    def shown(self, repo, number, row):
        out = {"number": int(number), "id": row["id"], "title": row["title"], "state": row["state"], "body": row["body"] or None, "user": {"id": row["user"], "login": LOGINS[row["user"]]},
               "labels": [{"name": name} for name in row["labels"]], "comments": sum(1 for c in self.state["comments"] if (c["repo"], c["issue"]) == (repo, int(number))), "locked": False}
        if row["pull"]:
            out["pull_request"] = {"url": "made-up"}
        return out

    def get(self, path, params=None):
        self.state["log"].append(["GET", path])
        params = params or {}
        if path == "/user":
            return 200, {}, {"login": LOGINS[ME], "id": ME}
        found = re.fullmatch(r"/repos/([^/]+/[^/]+)(/.*)?", path)
        names = {name.lower(): name for name in self.state["repos"]}          # a repository's name is found whatever its capitals, as at GitHub
        if not found or found.group(1).lower() not in names:
            return 404, {}, {"message": "Not Found"}
        repo, rest = names[found.group(1).lower()], found.group(2) or ""
        held = self.state["repos"][repo]

        def paged(rows):
            size, page = int(params.get("per_page", 30)), int(params.get("page", 1))
            return 200, {}, rows[(page - 1) * size:page * size]

        if rest == "":
            rights = self.state["rights"] if repo == SANDBOX else ["pull"]
            return 200, {}, {"id": held["id"], "full_name": repo, "private": held["private"], "archived": held["archived"], "has_issues": held["has_issues"],
                             "permissions": {key: key in rights for key in ("admin", "maintain", "push", "triage", "pull")}}
        if rest == "/labels":
            return paged([{"name": name} for name in self.state["labels"][repo]])
        if rest == "/issues":
            rows = [self.shown(repo, number, row) for number, row in sorted(self.state["issues"][repo].items(), key=lambda pair: int(pair[0]))]
            if self.state["list_lag"] > 0:
                if int(params.get("page", 1)) == 1:
                    self.state["list_lag"] -= 1
                rows = [row for row in rows if row["number"] not in self.state["hidden"]]
            return paged(rows)
        one = re.fullmatch(r"/issues/([0-9]+)(/comments)?", rest)
        if one and one.group(1) in self.state["issues"][repo]:
            if one.group(2):
                return paged([{"id": c["id"], "body": c["body"], "user": {"id": c["user"], "login": LOGINS[c["user"]]}} for c in self.state["comments"] if (c["repo"], c["issue"]) == (repo, int(one.group(1)))])
            return 200, {}, self.shown(repo, one.group(1), self.state["issues"][repo][one.group(1)])
        return 404, {}, {"message": "Not Found"}

    def apply(self, path, body):
        found = re.fullmatch(r"/repos/([^/]+/[^/]+)/issues(?:/([0-9]+)/(labels|comments))?", path)
        names = {name.lower(): name for name in self.state["repos"]}
        if not found or found.group(1).lower() not in names:
            return 404, {"message": "Not Found"}
        repo, number, what = names[found.group(1).lower()], found.group(2), found.group(3)
        issues = self.state["issues"][repo]
        if repo != SANDBOX or self.state["repos"][repo]["archived"]:
            return 403, {"message": "Made-up refusal"}
        if number is None:
            new = max([int(n) for n in issues] or [0]) + 1
            issues[str(new)] = {"id": self.new_id(700000), "title": body["title"], "state": "open", "user": ME, "pull": False, "body": body["body"], "labels": []}
            if self.state["list_lag"] > 0:
                self.state["hidden"].append(new)
            return 201, self.shown(repo, new, issues[str(new)])
        if number not in issues:
            return 404, {"message": "Not Found"}
        if what == "labels":
            if not any(key in self.state["rights"] for key in ("triage", "push", "maintain", "admin")):
                return 403, {"message": "Made-up refusal"}
            if any(name not in self.state["labels"][repo] for name in body["labels"]):
                return 422, {"message": "Made-up refusal"}
            issues[number]["labels"] = sorted(set(issues[number]["labels"]) | set(body["labels"]))
            return 200, [{"name": name} for name in issues[number]["labels"]]
        comment = {"id": self.new_id(800000), "repo": repo, "issue": int(number), "user": ME, "body": body["body"]}
        self.state["comments"].append(comment)
        return 201, {"id": comment["id"], "body": comment["body"]}

    def write(self, method, path, body=None):
        self.state["log"].append([method, path])
        self.state["writes"].append({"method": method, "path": path, "body": body})
        if self.state["on_write"]:
            edit, self.state["on_write"] = self.state["on_write"], None
            self.edit(*edit)
        how = None
        for row in list(self.state["fail_writes"]):
            row[0] -= 1
            if row[0] == 0:
                how = row[1]
                self.state["fail_writes"].remove(row)
        if method != "POST":
            return 404, {}, {"message": "Not Found"}
        if isinstance(how, int):
            return how, {}, {"message": "Made-up refusal"}
        if how == "timeout":
            raise TimeoutError("made up")
        status, answer = self.apply(path, body)
        if how == "applied-timeout":
            raise TimeoutError("made up")
        if isinstance(how, str) and how.startswith("applied-"):
            return int(how[8:]), {}, {"message": "Made-up refusal"}
        return status, {}, copy.deepcopy(answer)

    # ------------------------------------------------------------ what someone else does

    def edit(self, what, number, text="", repo=SANDBOX):
        number, issues = int(number), self.state["issues"][repo]
        row = issues.get(str(number))
        if what in ("new-issue", "new-issue-mine"):
            new = max([int(n) for n in issues] or [0]) + 1
            issues[str(new)] = {"id": self.new_id(700000), "title": text, "state": "open", "user": ME if what.endswith("mine") else ALICE, "pull": False, "body": "Made-up text, written by hand.", "labels": []}
        elif what == "copy":
            new = max(int(n) for n in issues) + 1
            issues[str(new)] = dict(copy.deepcopy(row), id=self.new_id(700000), labels=[])
        elif what == "retitle":
            row["title"] = text
        elif what == "retext":
            row["body"] = text
        elif what == "add-text":
            row["body"] = text + "\n\n" + row["body"]
        elif what == "unmark":
            row["body"] = "\n".join(row["body"].split("\n")[:-1]).rstrip("\n")
        elif what == "close":
            row["state"] = "closed"
        elif what == "delete":
            del issues[str(number)]
        elif what == "label":
            row["labels"] = sorted(set(row["labels"]) | {text})
        elif what == "unlabel":
            row["labels"] = [name for name in row["labels"] if name != text]
        elif what == "comment":
            self.state["comments"].append({"id": self.new_id(800000), "repo": repo, "issue": number, "user": ALICE, "body": text})
        elif what == "edit-comment":
            for c in self.state["comments"]:
                if c["id"] == number:
                    c["body"] = text + "\n\n" + c["body"]
        elif what == "delete-comment":
            self.state["comments"] = [c for c in self.state["comments"] if c["id"] != number]
        elif what == "drop-label":
            self.state["labels"][repo] = [name for name in self.state["labels"][repo] if name != text]
        else:
            raise ValueError(what)


EDITS = ("new-issue", "new-issue-mine", "copy", "retitle", "retext", "add-text", "unmark", "close", "delete", "label", "unlabel", "comment", "edit-comment", "delete-comment", "drop-label")


def knob(text):
    which, _, what = text.partition(":")
    return [int(which), int(what) if what.isdigit() else what]


def an_edit(text):
    parts = text.split(":", 2)
    if parts[0] not in EDITS:
        raise argparse.ArgumentTypeError("not an edit")
    return parts + [""] * (3 - len(parts))


def main():
    parser = argparse.ArgumentParser(description="The made-up GitHub's state, for records.")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("show", "set", "edit"):
        sub = commands.add_parser(command)
        sub.add_argument("--state", required=True)
        if command == "set":
            sub.add_argument("--fail-write", type=knob, action="append", default=[])
            sub.add_argument("--list-lag", type=int)
            sub.add_argument("--on-write", type=an_edit)
            sub.add_argument("--rights")
        if command == "edit":
            sub.add_argument("what", choices=EDITS)
            sub.add_argument("number")
            sub.add_argument("text", nargs="?", default="")
    args = parser.parse_args()
    path = os.path.join(args.state, "fake-github.json")
    fake = FakeGitHub.open(path)
    if args.command == "set":
        fake.fail_writes = fake.fail_writes + args.fail_write
        if args.on_write:
            fake.on_write = args.on_write
        if args.list_lag is not None:
            fake.list_lag = args.list_lag
        if args.rights is not None:
            fake.rights = [word for word in args.rights.split(",") if word]
        print("The made-up GitHub was told: fail_writes=%s list_lag=%s rights=%s, an edit waiting for the next write: %s" % (json.dumps(fake.fail_writes), fake.list_lag, ",".join(fake.rights), "yes" if fake.on_write else "no"))
    elif args.command == "edit":
        fake.edit(args.what, args.number, args.text)
        print("Someone else, or a person by hand, changed the made-up repository: %s %s%s." % (args.what, args.number, " " + json.dumps(args.text) if args.text else ""))
    else:
        writes = [row for row in fake.log if row[0] != "GET"]
        print("The made-up GitHub holds, at this moment. Writes it has received: %d. Reads (GETs): %d." % (len(writes), len(fake.log) - len(writes)))
        for row in fake.writes:
            print("  %s %s %s" % (row["method"], row["path"], json.dumps(row["body"], sort_keys=True, ensure_ascii=False)))
        for number, row in sorted(fake.issues[SANDBOX].items(), key=lambda pair: int(pair[0])):
            print("  %s %s: %s, by %s, labels %s, title %s" % ("pull request" if row["pull"] else "issue", number, row["state"], LOGINS[row["user"]], json.dumps(row["labels"]), json.dumps(row["title"])))
            print("      text: %s" % json.dumps(row["body"], ensure_ascii=False))
            for c in fake.comments:
                if (c["repo"], c["issue"]) == (SANDBOX, int(number)):
                    print("      comment %d by %s: %s" % (c["id"], LOGINS[c["user"]], json.dumps(c["body"], ensure_ascii=False)))
    fake.save(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
