#!/usr/bin/env python3
"""A made-up GitHub that holds one sandbox repository with issues, comments, pull requests and each issue's history,
for testing the closing and reopening of one issue. No network. Every account, repository and issue is made up.

It answers the requests `state.py` makes, in the shapes GitHub's published API describes:

    GET   /user
    GET   /repos/{owner}/{name}
    GET   /repos/{owner}/{name}/issues/{n}
    GET   /repos/{owner}/{name}/issues/{n}/comments?per_page=&page=
    GET   /repos/{owner}/{name}/issues/{n}/timeline?per_page=&page=
    GET   /repos/{owner}/{name}/issues?state=all&per_page=&page=
    POST  /repos/{owner}/{name}/issues/{n}/comments          body {"body"}
    PATCH /repos/{owner}/{name}/issues/{n}                   body {"state", "state_reason"}

It keeps ONE LIST, IN ORDER, of every request it receives, reads and writes together (`log`), and every write with its
body (`writes`).

The account whose token this is: id 9001, "maker-made-up". Another: id 9002, "alice-made-up".

    made-up-org/sandbox   PRIVATE. On the allowlist of the tests. The account may push to it.
        1  open    "Made-up issue 1", opened by alice. Two comments.
        2  open    "Made-up issue 2", opened by the account. No comment.
        3  closed  as completed. Closed once, by alice.
        4  closed  as not planned.
        5  open    AN OPEN PULL REQUEST, #6, SAYS "Fixes #5".
        6  open    a PULL REQUEST.
        7  open    a closed pull request, #8, says "Closes #7". Another open one, #9, only mentions it.
        8, 9       pull requests: 8 closed, 9 open.
        10 open    a link to a pull request was made BY HAND (the history says "connected").
        11 closed  as a duplicate.
        12 open    its conversation is LOCKED.
    made-up-org/team      Stands for a repository that must not be written to. Issue 1, open.

IT IS A MODEL, AND IT CAN BE WRONG ABOUT THE REAL GITHUB. What a real GitHub does is shown by the real run.

IT HAS NO RULE OF ITS OWN ABOUT REASONS: it closes or reopens whatever it is told to, so that only the workflow under
test stands in the way. It answers 422 to a state or a reason it does not know, and to "reopened" for a close. A
change of state is written in the issue's history as an event, by the account.

Things it can be made to do. From a test, set the attribute. From the command line, `set` keeps it in the state file.

    fail_writes   a list of [which write from now, counting from 1; what happens]: a status number (answered with it,
                  nothing done), "timeout" (nothing done, no answer), "applied-timeout" (DONE, then no answer),
                  "applied-500" (DONE, and answered 500 all the same).
    lag           after the next write, this many reads of that issue still show it as it was before.
    on_read       a list of [which read of one issue from now; an edit]: after that read is answered, someone else makes
                  the edit. An edit is [what, number, text], as for `edit` below.
    on_write      an edit someone else makes at the moment the next write arrives, just before it is done.
    rights        what the account may do in the sandbox: a list such as ["pull"], ["pull", "triage"]. Default: push.
    no_duplicate  the made-up GitHub does not know the reason "duplicate" and answers 422 to it, as an older one would.
    no_event      a change of state is done and leaves nothing in the issue's history.

    fake_github.py show --state DIR
    fake_github.py set  --state DIR [--fail-write N:WHAT ...] [--lag N] [--on-read N:WHAT:NUMBER:TEXT ...]
                                    [--on-write WHAT:NUMBER:TEXT] [--rights A,B] [--no-duplicate] [--no-event]
    fake_github.py edit --state DIR WHAT NUMBER [TEXT]       someone else, alice, changes the repository:
        close NUMBER REASON | reopen NUMBER | comment NUMBER TEXT | title NUMBER TEXT | delete-comment NUMBER TEXT |
        link NUMBER (by hand) | unlink NUMBER | open-pull NUMBER TEXT (a new open pull request with that text) |
        close-pull NUMBER | lock NUMBER
"""
import argparse
import copy
import datetime
import json
import os
import re
import sys

SANDBOX, TEAM = "made-up-org/sandbox", "made-up-org/team"
ME, ALICE = 9001, 9002
LOGINS = {ME: "maker-made-up", ALICE: "alice-made-up"}
REASONS = ("completed", "not_planned", "duplicate")


def default_state():
    def issue(number, state="open", reason=None, by=ALICE, pull=False, text="", locked=False):
        return {"id": 700000 + number, "title": "Made-up %s %d" % ("pull request" if pull else "issue", number), "state": state, "state_reason": reason, "user": by, "pull": pull, "body": text, "locked": locked}
    issues = {SANDBOX: {str(n): row for n, row in ((1, issue(1)), (2, issue(2, by=ME)), (3, issue(3, "closed", "completed")), (4, issue(4, "closed", "not_planned")), (5, issue(5)),
                                                    (6, issue(6, pull=True, text="Made-up change.\n\nFixes #5")), (7, issue(7)), (8, issue(8, "closed", pull=True, text="Closes #7")),
                                                    (9, issue(9, pull=True, text="See #7 for the background.")), (10, issue(10)), (11, issue(11, "closed", "duplicate")), (12, issue(12, locked=True)))},
              TEAM: {"1": issue(1)}}
    comments = [{"id": 800001, "repo": SANDBOX, "issue": 1, "user": ALICE, "body": "Made-up first comment.", "created_at": "2026-10-01T10:00:00Z"},
                {"id": 800002, "repo": SANDBOX, "issue": 1, "user": ME, "body": "Made-up second comment.", "created_at": "2026-10-02T10:00:00Z"}]
    events = [{"id": 900001, "repo": SANDBOX, "issue": 3, "event": "closed", "actor": ALICE, "created_at": "2026-10-03T10:00:00Z"},
              {"id": 900002, "repo": SANDBOX, "issue": 4, "event": "closed", "actor": ALICE, "created_at": "2026-10-04T10:00:00Z"},
              {"id": 900003, "repo": SANDBOX, "issue": 11, "event": "closed", "actor": ALICE, "created_at": "2026-10-05T10:00:00Z"},
              {"id": 900004, "repo": SANDBOX, "issue": 5, "event": "cross-referenced", "actor": ALICE, "created_at": "2026-10-06T10:00:00Z", "source": 6},
              {"id": 900005, "repo": SANDBOX, "issue": 7, "event": "cross-referenced", "actor": ALICE, "created_at": "2026-10-06T11:00:00Z", "source": 8},
              {"id": 900006, "repo": SANDBOX, "issue": 7, "event": "cross-referenced", "actor": ALICE, "created_at": "2026-10-06T12:00:00Z", "source": 9},
              {"id": 900007, "repo": SANDBOX, "issue": 10, "event": "connected", "actor": ALICE, "created_at": "2026-10-07T10:00:00Z"}]
    return {"issues": issues, "comments": comments, "events": events, "next": 100, "clock": 0, "writes": [], "log": [], "fail_writes": [], "lag": 0, "stale": {}, "on_read": [], "on_write": None,
            "rights": ["pull", "triage", "push"], "no_duplicate": False, "no_event": False, "repos": {SANDBOX: {"id": 600001, "private": True, "archived": False}, TEAM: {"id": 600002, "private": True, "archived": False}}}


class FakeGitHub:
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

    def now(self):
        """A made-up clock: each thing that happens is one second after the last, from a date after everything it starts with."""
        self.state["clock"] += 1
        return (datetime.datetime(2026, 11, 1) + datetime.timedelta(seconds=self.state["clock"])).strftime("%Y-%m-%dT%H:%M:%SZ")

    def new_id(self, base):
        self.state["next"] += 1
        return base + self.state["next"]

    def person(self, who):
        return {"login": LOGINS[who], "id": who}

    def shown(self, repo, number):
        """An issue as a read shows it: as it was, while the made-up lag lasts."""
        stale = self.state["stale"].get("%s#%s" % (repo, number))
        row = stale[0] if stale else self.state["issues"][repo][str(number)]
        out = {"id": row["id"], "number": int(number), "title": row["title"], "state": row["state"], "state_reason": row["state_reason"], "locked": row["locked"], "user": self.person(row["user"]),
               "body": row["body"], "comments": sum(1 for c in self.state["comments"] if (c["repo"], c["issue"]) == (repo, int(number))), "assignees": [], "labels": []}
        if row["pull"]:
            out["pull_request"] = {"url": "made-up"}
        return out

    def one_read(self, repo, number):
        key = "%s#%s" % (repo, number)
        stale = self.state["stale"].get(key)
        if stale:
            stale[1] -= 1
            if stale[1] <= 0:
                del self.state["stale"][key]
        for row in list(self.state["on_read"]):
            row[0] -= 1
            if row[0] == 0:
                self.state["on_read"].remove(row)
                self.edit(*row[1])

    # ------------------------------------------------------------ reads

    def get(self, path, params=None):
        params = params or {}
        self.state["log"].append(["GET", path])
        missing = (404, {}, {"message": "Not Found"})
        if path == "/user":
            return 200, {}, self.person(ME)
        found = re.fullmatch(r"/repos/([^/]+/[^/]+)(?:/issues(?:/([0-9]+)(?:/(comments|timeline))?)?)?", path)
        repo = found and [name for name in self.state["repos"] if name.lower() == found.group(1).lower()]
        if not found or not repo:
            return missing
        repo, number, part = repo[0], found.group(2), found.group(3)
        if not path.rstrip("/").endswith(("issues", "comments", "timeline")) and number is None and "/issues" not in path:
            held = self.state["repos"][repo]
            rights = self.state["rights"] if repo == SANDBOX else ["pull"]
            return 200, {}, {"id": held["id"], "full_name": repo, "private": held["private"], "visibility": "private" if held["private"] else "public", "archived": held["archived"], "disabled": False,
                             "permissions": {key: key in rights for key in ("admin", "maintain", "push", "triage", "pull")}, "subscribers_count": 2}

        def paged(rows):
            size, page = int(params.get("per_page", 30)), int(params.get("page", 1))
            return 200, {}, rows[(page - 1) * size:page * size]

        if number is None:
            rows = [self.shown(repo, n) for n in sorted(self.state["issues"][repo], key=int)]
            return paged([row for row in rows if params.get("state") == "all" or row["state"] == params.get("state", "open")])
        if number not in self.state["issues"][repo]:
            return missing
        if part is None:
            answer = self.shown(repo, number)
            self.one_read(repo, number)
            return 200, {}, answer
        if part == "comments":
            return paged([{"id": c["id"], "body": c["body"], "user": self.person(c["user"]), "created_at": c["created_at"]} for c in self.state["comments"] if (c["repo"], c["issue"]) == (repo, int(number))])
        rows = []
        for event in self.state["events"]:
            if (event["repo"], event["issue"]) != (repo, int(number)):
                continue
            row = {"id": event["id"], "event": event["event"], "actor": self.person(event["actor"]), "created_at": event["created_at"]}
            if event["event"] == "cross-referenced":
                source = self.shown(repo, event["source"])
                source["repository"] = {"full_name": repo}
                row = {"event": "cross-referenced", "actor": self.person(event["actor"]), "created_at": event["created_at"], "source": {"type": "issue", "issue": source}}
            rows.append(row)
        return paged(rows)

    # ------------------------------------------------------------ the writes

    def change(self, repo, number, state, reason, by):
        row = self.state["issues"][repo][str(number)]
        before = row["state"]
        row["state"], row["state_reason"] = state, reason
        if before != state and not self.state["no_event"]:
            self.state["events"].append({"id": self.new_id(900000), "repo": repo, "issue": int(number), "event": "closed" if state == "closed" else "reopened", "actor": by, "created_at": self.now()})

    def apply(self, method, path, body):
        body = body if isinstance(body, dict) else {}
        found = re.fullmatch(r"/repos/([^/]+/[^/]+)/issues/([0-9]+)(/comments)?", path)
        repo = found and [name for name in self.state["repos"] if name.lower() == found.group(1).lower()]
        if not found or not repo or found.group(2) not in self.state["issues"][repo[0]]:
            return 404, {"message": "Not Found"}
        repo, number = repo[0], found.group(2)
        rights = self.state["rights"] if repo == SANDBOX else ["pull"]
        writer = any(key in rights for key in ("admin", "maintain", "push", "triage"))
        row = self.state["issues"][repo][number]
        if method == "POST" and found.group(3):
            if not isinstance(body.get("body"), str) or not body["body"].strip() or set(body) != {"body"}:
                return 422, {"message": "Validation Failed"}
            if row["locked"] and not writer:
                return 403, {"message": "Unable to create comment because issue is locked."}
            comment = {"id": self.new_id(800000), "repo": repo, "issue": int(number), "user": ME, "body": body["body"], "created_at": self.now()}
            self.state["comments"].append(comment)
            return 201, {"id": comment["id"], "body": comment["body"], "user": self.person(ME), "created_at": comment["created_at"]}
        if method == "PATCH" and not found.group(3):
            if not (writer or row["user"] == ME):
                return 403, {"message": "Must have admin rights to Repository."}
            state, reason = body.get("state"), body.get("state_reason")
            good = (state == "closed" and reason in REASONS and not (reason == "duplicate" and self.state["no_duplicate"])) or (state == "open" and reason == "reopened")
            if not good or set(body) != {"state", "state_reason"}:
                return 422, {"message": "Validation Failed"}
            self.change(repo, number, state, reason, ME)
            return 200, self.shown(repo, number)
        return 404, {"message": "Not Found"}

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
        found = re.fullmatch(r"/repos/([^/]+/[^/]+)/issues/([0-9]+)(/comments)?", path)
        key = "%s#%s" % (found.group(1), found.group(2)) if found else None
        before = copy.deepcopy(self.state["issues"].get(found.group(1), {}).get(found.group(2))) if found else None
        status, answer = self.apply(method, path, body)
        if self.state["lag"] and status in (200, 201) and before is not None:
            self.state["stale"][key] = [before, self.state["lag"]]
            self.state["lag"] = 0
        if how == "applied-timeout":
            raise TimeoutError("made up")
        if isinstance(how, str) and how.startswith("applied-"):
            return int(how[8:]), {}, {"message": "Made-up refusal"}
        return status, {}, copy.deepcopy(answer)

    # ------------------------------------------------------------ what someone else does

    def edit(self, what, number, text="", repo=SANDBOX):
        """Someone else, alice, changes the repository."""
        number = int(number)
        row = self.state["issues"][repo].get(str(number))
        if what == "close":
            self.change(repo, number, "closed", text or "completed", ALICE)
        elif what == "reopen":
            self.change(repo, number, "open", "reopened", ALICE)
        elif what == "comment":
            self.state["comments"].append({"id": self.new_id(800000), "repo": repo, "issue": number, "user": ALICE, "body": text, "created_at": self.now()})
        elif what == "delete-comment":
            self.state["comments"] = [c for c in self.state["comments"] if not ((c["repo"], c["issue"]) == (repo, number) and text in c["body"])]
        elif what == "title":
            row["title"] = text
        elif what == "lock":
            row["locked"] = True
        elif what in ("link", "unlink"):
            self.state["events"].append({"id": self.new_id(900000), "repo": repo, "issue": number, "event": "connected" if what == "link" else "disconnected", "actor": ALICE, "created_at": self.now()})
        elif what == "open-pull":
            new = max(int(n) for n in self.state["issues"][repo]) + 1
            self.state["issues"][repo][str(new)] = {"id": 700000 + new, "title": "Made-up pull request %d" % new, "state": "open", "state_reason": None, "user": ALICE, "pull": True, "body": text, "locked": False}
            self.state["events"].append({"id": self.new_id(900000), "repo": repo, "issue": number, "event": "cross-referenced", "actor": ALICE, "created_at": self.now(), "source": new})
        elif what == "close-pull":
            row["state"] = "closed"
        else:
            raise ValueError(what)


EDITS = ("close", "reopen", "comment", "delete-comment", "title", "lock", "link", "unlink", "open-pull", "close-pull")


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
    parser = argparse.ArgumentParser(description="The made-up GitHub's state, for records.")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("show", "set", "edit"):
        sub = commands.add_parser(command)
        sub.add_argument("--state", required=True)
        if command == "set":
            sub.add_argument("--fail-write", type=knob, action="append", default=[])
            sub.add_argument("--lag", type=int)
            sub.add_argument("--on-read", type=timed_edit, action="append", default=[])
            sub.add_argument("--on-write", type=an_edit)
            sub.add_argument("--rights")
            sub.add_argument("--no-duplicate", action="store_true")
            sub.add_argument("--no-event", action="store_true")
        if command == "edit":
            sub.add_argument("what", choices=EDITS)
            sub.add_argument("number")
            sub.add_argument("text", nargs="?", default="")
        if command == "show":
            sub.add_argument("--issue", type=int, action="append", default=[])
    args = parser.parse_args()
    path = os.path.join(args.state, "fake-github.json")
    fake = FakeGitHub.open(path)
    if args.command == "set":
        fake.fail_writes, fake.on_read = fake.fail_writes + args.fail_write, fake.on_read + args.on_read
        if args.on_write:
            fake.on_write = args.on_write
        if args.lag is not None:
            fake.lag = args.lag
        if args.rights is not None:
            fake.rights = [word for word in args.rights.split(",") if word]
        fake.no_duplicate, fake.no_event = fake.no_duplicate or args.no_duplicate, fake.no_event or args.no_event
        print("The made-up GitHub was told: fail_writes=%s lag=%s rights=%s no_duplicate=%s no_event=%s, edits waiting for a read: %d, an edit waiting for the next write: %s" % (
            json.dumps(fake.fail_writes), fake.lag, ",".join(fake.rights), fake.no_duplicate, fake.no_event, len(fake.on_read), "yes" if fake.on_write else "no"))
    elif args.command == "edit":
        fake.edit(args.what, args.number, args.text)
        print("Someone else, alice, changed the made-up repository: %s %s%s." % (args.what, args.number, " " + json.dumps(args.text) if args.text else ""))
    else:
        writes = [row for row in fake.log if row[0] != "GET"]
        print("The made-up GitHub holds, at this moment. Writes it has received: %d. Reads (GETs): %d." % (len(writes), len(fake.log) - len(writes)))
        for row in fake.writes:
            print("  %s %s %s" % (row["method"], row["path"], json.dumps(row["body"], sort_keys=True, ensure_ascii=False)))
        for number in (args.issue or sorted(int(n) for n in fake.issues[SANDBOX])):
            row = fake.issues[SANDBOX][str(number)]
            print("  %s %d: %s, reason %s%s" % ("pull request" if row["pull"] else "issue", number, row["state"], json.dumps(row["state_reason"]), "  LOCKED" if row["locked"] else ""))
            for c in fake.comments:
                if (c["repo"], c["issue"]) == (SANDBOX, number):
                    print("      comment %d by %s: %s" % (c["id"], LOGINS[c["user"]], json.dumps(c["body"], ensure_ascii=False)))
            for e in fake.events:
                if (e["repo"], e["issue"]) == (SANDBOX, number) and e["event"] in ("closed", "reopened", "connected", "disconnected"):
                    print("      history: %s, event %d, by %s" % (e["event"], e["id"], LOGINS[e["actor"]]))
    fake.save(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
