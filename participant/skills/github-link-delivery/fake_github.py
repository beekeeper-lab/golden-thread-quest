#!/usr/bin/env python3
"""A made-up GitHub for the tests and records of link.py. It is kept as one JSON file in the state folder.

EVERYTHING IN IT IS MADE UP: the organisation, the repositories, the accounts, the issues, the commits, the runs.

    made-up-org/sandbox   PRIVATE. Main branch: main. On the allowlist of the tests.
        1   issue, open, opened by alice. One comment, by alice.
        6   issue, open, opened by the account: "Discount is not applied to the order total".
        7   PULL REQUEST, CLOSED WITHOUT MERGING. Mentions #6. GitHub still gives it a "merge commit" (c7...),
            as the real one can for a closed pull request. That commit is NOT on main.
        8   PULL REQUEST, MERGED. Mentions #6. Its merge commit (c8...) is on main.
        9   PULL REQUEST, MERGED. Mentions no issue. Its merge commit (c9...) is on main.
        10  PULL REQUEST, OPEN. Mentions #60, which is not #6.
        CI runs: 5001 for pull request 8's own branch (b8..., event pull_request), green.
                 5002 for the merge commit c8... (event push), green, with one job: 9002 "unittest", green.
                 5003 for the merge commit c9... (event push), green, with one job: 9003 "unittest", green.
        Files at c8...: evidence/issue-6-test-output.txt (made-up test output), total.py, test_total.py.
    made-up-org/team      Stands for a repository that must not be written to. Issue 6 there too.

IT IS A MODEL, AND IT CAN BE WRONG ABOUT THE REAL GITHUB. What a real GitHub does is shown by the real run.

It answers the reads link.py uses, and its one write, and no other:
    GET  /user
    GET  /repos/{owner}/{name}
    GET  /repos/{owner}/{name}/issues?state=all&per_page=&page=
    GET  /repos/{owner}/{name}/issues/{n}
    GET  /repos/{owner}/{name}/issues/{n}/comments?per_page=&page=
    GET  /repos/{owner}/{name}/pulls?state=all&per_page=&page=
    GET  /repos/{owner}/{name}/pulls/{n}                 an issue's number: 404
    GET  /repos/{owner}/{name}/pulls/{n}/merge           204 merged, 404 not
    GET  /repos/{owner}/{name}/commits/{sha}
    GET  /repos/{owner}/{name}/compare/{sha}...{branch}  "ahead" and behind_by 0 if the branch holds the commit
    GET  /repos/{owner}/{name}/actions/runs?head_sha=
    GET  /repos/{owner}/{name}/actions/runs/{id}
    GET  /repos/{owner}/{name}/actions/runs/{id}/jobs
    GET  /repos/{owner}/{name}/contents?ref=              the files at the top, which shows that files can be read
    GET  /repos/{owner}/{name}/contents/{path}?ref={sha}
    POST /repos/{owner}/{name}/issues/{n}/comments       {body}
IT HAS NO RULE AGAINST A SECOND COMMENT WITH THE SAME TEXT OR MARK: it posts whatever it is told to, as the real one
does, so that only the workflow under test stands in the way.

A test can set state["comment_lag"] to N: the next N readings of an issue's comments after a write leave out the
newest comment, as a list that is behind does. A job with "old_attempt": true is one from before a re-run.
A test can set state["on_write"] to an edit (see below) that someone else makes at the moment the next write
arrives, and state["ignores_head_sha"] so that the list of CI runs is not narrowed to one commit.
A test can set state["cannot_read"] to a list of "pulls", "actions", "contents": a token without that right. The
list is then refused with 403, and one thing is answered 404, as the real one does.

Things it can be made to do. From a test, change `state`. From the command line:

    fake_github.py show --state DIR
    fake_github.py set  --state DIR [--fail-write N:WHAT ...] [--rights A,B]
        WHAT: a status number (answered with it, nothing done), "timeout" (nothing done, no answer),
              "applied-timeout" (DONE, then no answer), "applied-500" (DONE, and answered 500 all the same).
    fake_github.py edit --state DIR WHAT NUMBER [TEXT]     someone else, or a person by hand, changes the repository:
        comment NUMBER TEXT (alice comments on an issue) | comment-mine NUMBER TEXT (the account does, by hand) |
        edit-comment ID TEXT (TEXT replaces OLD=>NEW inside a comment) | delete-comment ID |
        delete-run ID | fail-job ID | new-pull NUMBER TEXT (alice opens a pull request whose text is TEXT) |
        lock NUMBER | retitle NUMBER TEXT
"""
import argparse
import base64
import copy
import json
import os
import re
import sys

SANDBOX, TEAM = "made-up-org/sandbox", "made-up-org/team"
ME, ALICE = 9001, 9002
LOGINS = {ME: "maker-made-up", ALICE: "alice-made-up"}
C7, C8, C9, B8 = "c7" * 20, "c8" * 20, "c9" * 20, "b8" * 20
EVIDENCE = "evidence/issue-6-test-output.txt"
EVIDENCE_TEXT = "Made-up test run for issue 6.\n\ntest_ten_percent_off_200_is_180 ... ok\n\nRan 1 test\n\nOK\n"
T = "2026-01-0%dT10:00:00Z"


def default_state():
    def issue(number, title, by=ALICE, pull=False, state="open", body=None):
        return {"title": title, "state": state, "user": by, "pull": pull, "body": body if body is not None else "Made-up text of number %d." % number, "labels": [], "locked": False}

    def run(sha, event, number):
        return {"head_sha": sha, "event": event, "name": "tests", "run_number": number, "status": "completed", "conclusion": "success", "head_branch": "main" if event == "push" else "real-fix"}
    return {"issues": {SANDBOX: {"1": issue(1, "Made-up issue 1"), "6": issue(6, "Discount is not applied to the order total", ME),
                                 "7": issue(7, "First try", ME, True, "closed", "For #6. First try."), "8": issue(8, "Real fix", ME, True, "closed", "For #6. Real fix, with a test."),
                                 "9": issue(9, "Another change", ALICE, True, "closed", "Tidy up."), "10": issue(10, "Unrelated", ALICE, True, "open", "For #60.")},
                       TEAM: {"6": issue(6, "Made-up issue of the team", ALICE)}},
            "pulls": {SANDBOX: {"7": {"merged": False, "merge_sha": C7, "merged_at": None, "closed_at": T % 2}, "8": {"merged": True, "merge_sha": C8, "merged_at": T % 3, "closed_at": T % 3},
                                "9": {"merged": True, "merge_sha": C9, "merged_at": T % 4, "closed_at": T % 4}, "10": {"merged": False, "merge_sha": None, "merged_at": None, "closed_at": None}}, TEAM: {}},
            "commits": {SANDBOX: {C7: False, C8: True, C9: True, B8: False}, TEAM: {}},          # sha: whether main holds it
            "runs": {SANDBOX: {"5001": run(B8, "pull_request", 1), "5002": run(C8, "push", 2), "5003": run(C9, "push", 3)}, TEAM: {}},
            "jobs": {"5001": [{"id": 9001, "name": "unittest", "status": "completed", "conclusion": "success"}], "5002": [{"id": 9002, "name": "unittest", "status": "completed", "conclusion": "success"}],
                     "5003": [{"id": 9003, "name": "unittest", "status": "completed", "conclusion": "success"}]},
            "files": {C8: {EVIDENCE: EVIDENCE_TEXT, "total.py": "def total(amount, discount_percent=0):\n    return amount * (100 - discount_percent) / 100\n", "test_total.py": "import unittest\n", "empty.txt": ""},
                      C9: {"total.py": "made up\n"}},
            "comments": [{"id": 800001, "repo": SANDBOX, "issue": 1, "user": ALICE, "body": "Made-up first comment.", "created_at": T % 1}],
            "next": 100, "writes": [], "log": [], "fail_writes": [], "rights": ["pull", "triage", "push"],
            "repos": {SANDBOX: {"id": 600001, "private": True, "archived": False, "has_issues": True}, TEAM: {"id": 600002, "private": True, "archived": False, "has_issues": True}}}


class FakeGitHub:
    def __init__(self, state=None):
        self.state = copy.deepcopy(state) if state else default_state()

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
        out = {"number": int(number), "id": 700000 + int(number), "title": row["title"], "state": row["state"], "body": row["body"] or None, "user": {"id": row["user"], "login": LOGINS[row["user"]]},
               "labels": [{"name": name} for name in row["labels"]], "comments": sum(1 for c in self.state["comments"] if (c["repo"], c["issue"]) == (repo, int(number))), "locked": row["locked"]}
        if row["pull"]:
            out["pull_request"] = {"url": "made-up"}
        return out

    def pull_shown(self, repo, number, whole):
        row, pull = self.state["issues"][repo][number], self.state["pulls"][repo][number]
        out = {"number": int(number), "state": row["state"], "title": row["title"], "body": row["body"] or None, "merged_at": pull["merged_at"], "closed_at": pull["closed_at"],
               "merge_commit_sha": pull["merge_sha"], "user": {"id": row["user"], "login": LOGINS[row["user"]]}, "base": {"ref": pull.get("base", "main")}}
        if whole:
            out["merged"] = pull["merged"]
        return out

    def run_shown(self, number, row):
        return dict(row, id=int(number), path=".github/workflows/tests.yml")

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
        held, missing = self.state["repos"][repo], (404, {}, {"message": "Not Found"})

        def paged(rows):
            size, page = int(params.get("per_page", 30)), int(params.get("page", 1))
            return 200, {}, rows[(page - 1) * size:page * size]

        if rest == "":
            rights = self.state["rights"] if repo == SANDBOX else ["pull"]
            return 200, {}, {"id": held["id"], "full_name": repo, "private": held["private"], "archived": held["archived"], "has_issues": held["has_issues"], "default_branch": "main",
                             "permissions": {key: key in rights for key in ("admin", "maintain", "push", "triage", "pull")}}
        issues, pulls = self.state["issues"][repo], self.state["pulls"][repo]
        if rest == "/issues":
            return paged([self.shown(repo, number, row) for number, row in sorted(issues.items(), key=lambda pair: int(pair[0]))])
        one = re.fullmatch(r"/issues/([0-9]+)(/comments)?", rest)
        if one:
            if one.group(1) not in issues:
                return missing
            if one.group(2):
                rows = [{"id": c["id"], "body": c["body"], "created_at": c["created_at"], "user": {"id": c["user"], "login": LOGINS[c["user"]]} if c["user"] else None} for c in self.state["comments"] if (c["repo"], c["issue"]) == (repo, int(one.group(1)))]
                if self.state.get("comment_lag", 0) > 0 and self.state["writes"]:          # a list that is behind: it leaves out the newest comment for this many readings after a write
                    self.state["comment_lag"] -= 1
                    rows = rows[:-1]
                return paged(rows)
            return 200, {}, self.shown(repo, one.group(1), issues[one.group(1)])
        if rest.startswith("/pulls") and "pulls" in self.state.get("cannot_read", []):
            return (403, {}, {"message": "Made-up refusal"}) if rest == "/pulls" else missing
        if rest == "/pulls":
            return paged([self.pull_shown(repo, number, False) for number in sorted(pulls, key=int)])
        one = re.fullmatch(r"/pulls/([0-9]+)(/merge)?", rest)
        if one:
            if one.group(1) not in pulls:
                return missing
            if one.group(2):
                return (204, {}, {}) if pulls[one.group(1)].get("merge_check", pulls[one.group(1)]["merged"]) else missing
            return 200, {}, self.pull_shown(repo, one.group(1), True)
        commits = self.state["commits"][repo]
        one = re.fullmatch(r"/commits/([0-9a-f]{40})", rest)
        if one:
            return (200, {}, {"sha": one.group(1)}) if one.group(1) in commits else (422, {}, {"message": "Made-up refusal"})
        one = re.fullmatch(r"/compare/([0-9a-f]{40})\.\.\.main", rest)
        if one:
            if one.group(1) not in commits:
                return missing
            return 200, {}, ({"status": "ahead", "ahead_by": 2, "behind_by": 0} if commits[one.group(1)] else {"status": "diverged", "ahead_by": 2, "behind_by": 1})
        runs = self.state["runs"][repo]
        if rest.startswith("/actions") and "actions" in self.state.get("cannot_read", []):
            return (403, {}, {"message": "Made-up refusal"}) if rest == "/actions/runs" else missing
        if rest == "/actions/runs":
            rows = [self.run_shown(number, row) for number, row in sorted(runs.items()) if self.state.get("ignores_head_sha") or params.get("head_sha") in (None, row["head_sha"])]
            return 200, {}, {"total_count": len(rows), "workflow_runs": rows[:int(params.get("per_page", 30))]}
        one = re.fullmatch(r"/actions/runs/([0-9]+)(/jobs)?", rest)
        if one:
            if one.group(1) not in runs:
                return missing
            if one.group(2):
                jobs = [job for job in self.state["jobs"].get(one.group(1), []) if params.get("filter") == "all" or not job.get("old_attempt")]          # a job of an attempt before a re-run is given only when all are asked for
                size, page = int(params.get("per_page", 30)), int(params.get("page", 1))
                return 200, {}, {"total_count": len(jobs), "jobs": copy.deepcopy(jobs[(page - 1) * size:page * size])}
            return 200, {}, self.run_shown(one.group(1), runs[one.group(1)])
        if rest == "/contents":
            if "contents" in self.state.get("cannot_read", []):
                return 403, {}, {"message": "Made-up refusal"}
            return 200, {}, [{"type": "file", "path": name} for name in sorted(self.state["files"].get(C8, {})) if "/" not in name]
        one = re.fullmatch(r"/contents/(.+)", rest)
        if one:
            files = self.state["files"].get(params.get("ref"), {})
            if one.group(1) not in files:
                return missing
            data = files[one.group(1)].encode("utf-8")
            return 200, {}, {"type": "file", "encoding": "base64", "size": len(data), "path": one.group(1), "content": base64.encodebytes(data).decode("ascii")}
        return missing

    def write(self, method, path, body=None):
        self.state["log"].append([method, path])
        self.state["writes"].append({"method": method, "path": path, "body": body})
        if self.state.get("on_write"):
            edit, self.state["on_write"] = self.state["on_write"], None
            self.edit(*edit)
        how = None
        for row in list(self.state["fail_writes"]):
            row[0] -= 1
            if row[0] == 0:
                how = row[1]
                self.state["fail_writes"].remove(row)
        found = re.fullmatch(r"/repos/([^/]+/[^/]+)/issues/([0-9]+)/comments", path)
        names = {name.lower(): name for name in self.state["repos"]}
        if method != "POST" or not found or found.group(1).lower() not in names:
            return 404, {}, {"message": "Not Found"}
        if isinstance(how, int):
            return how, {}, {"message": "Made-up refusal"}
        if how == "timeout":
            raise TimeoutError("made up")
        repo, number = names[found.group(1).lower()], found.group(2)
        if repo != SANDBOX or self.state["repos"][repo]["archived"]:
            return 403, {}, {"message": "Made-up refusal"}
        if number not in self.state["issues"][repo]:
            return 404, {}, {"message": "Not Found"}
        comment = {"id": self.new_id(800000), "repo": repo, "issue": int(number), "user": ME, "body": body["body"], "created_at": T % 5}
        self.state["comments"].append(comment)
        if how == "applied-timeout":
            raise TimeoutError("made up")
        if isinstance(how, str) and how.startswith("applied-"):
            return int(how[8:]), {}, {"message": "Made-up refusal"}
        return 201, {}, {"id": comment["id"], "body": comment["body"]}

    # ------------------------------------------------------------ what someone else does

    def edit(self, what, number, text="", repo=SANDBOX):
        number, state = int(number), self.state
        if what in ("comment", "comment-mine"):
            state["comments"].append({"id": self.new_id(800000), "repo": repo, "issue": number, "user": ME if what.endswith("mine") else ALICE, "body": text, "created_at": T % 6})
        elif what == "edit-comment":
            old, _, new = text.partition("=>")
            for c in state["comments"]:
                if c["id"] == number:
                    c["body"] = c["body"].replace(old, new)
        elif what == "delete-comment":
            state["comments"] = [c for c in state["comments"] if c["id"] != number]
        elif what == "delete-run":
            del state["runs"][repo][str(number)]
        elif what == "fail-job":
            for jobs in state["jobs"].values():
                for job in jobs:
                    if job["id"] == number:
                        job["conclusion"] = "failure"
        elif what == "new-pull":
            new = max(int(n) for n in state["issues"][repo]) + 1
            state["issues"][repo][str(new)] = {"title": "Made-up pull request %d" % new, "state": "open", "user": ALICE, "pull": True, "body": text, "labels": [], "locked": False}
            state["pulls"][repo][str(new)] = {"merged": False, "merge_sha": None, "merged_at": None, "closed_at": None}
        elif what == "lock":
            state["issues"][repo][str(number)]["locked"] = True
        elif what == "retitle":
            state["issues"][repo][str(number)]["title"] = text
        else:
            raise ValueError(what)


EDITS = ("comment", "comment-mine", "edit-comment", "delete-comment", "delete-run", "fail-job", "new-pull", "lock", "retitle")


def knob(text):
    which, _, what = text.partition(":")
    return [int(which), int(what) if what.isdigit() else what]


def main():
    parser = argparse.ArgumentParser(description="The made-up GitHub's state, for records.")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("show", "set", "edit"):
        sub = commands.add_parser(command)
        sub.add_argument("--state", required=True)
        if command == "set":
            sub.add_argument("--fail-write", type=knob, action="append", default=[])
            sub.add_argument("--rights")
        if command == "edit":
            sub.add_argument("what", choices=EDITS)
            sub.add_argument("number")
            sub.add_argument("text", nargs="?", default="")
    args = parser.parse_args()
    path = os.path.join(args.state, "fake-github.json")
    fake = FakeGitHub.open(path)
    if args.command == "set":
        fake.state["fail_writes"] += args.fail_write
        if args.rights is not None:
            fake.state["rights"] = [word for word in args.rights.split(",") if word]
        print("The made-up GitHub was told: fail_writes=%s rights=%s" % (json.dumps(fake.state["fail_writes"]), ",".join(fake.state["rights"])))
    elif args.command == "edit":
        fake.edit(args.what, args.number, args.text)
        print("Someone else, or a person by hand, changed the made-up repository: %s %s%s." % (args.what, args.number, " " + json.dumps(args.text) if args.text else ""))
    else:
        writes = [row for row in fake.state["log"] if row[0] != "GET"]
        print("The made-up GitHub holds, at this moment. Writes it has received: %d. Reads (GETs): %d." % (len(writes), len(fake.state["log"]) - len(writes)))
        for row in fake.state["writes"]:
            print("  %s %s %s" % (row["method"], row["path"], json.dumps(row["body"], sort_keys=True, ensure_ascii=False)))
        for number, row in sorted(fake.state["issues"][SANDBOX].items(), key=lambda pair: int(pair[0])):
            pull = fake.state["pulls"][SANDBOX].get(number)
            print("  %s %s: %s%s, by %s, title %s" % ("pull request" if row["pull"] else "issue", number, row["state"], (", MERGED" if pull["merged"] else ", not merged") if pull else "", LOGINS[row["user"]], json.dumps(row["title"])))
            for c in fake.state["comments"]:
                if (c["repo"], c["issue"]) == (SANDBOX, int(number)):
                    print("      comment %d by %s: %s" % (c["id"], LOGINS[c["user"]], json.dumps(c["body"], ensure_ascii=False)))
    fake.save(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
