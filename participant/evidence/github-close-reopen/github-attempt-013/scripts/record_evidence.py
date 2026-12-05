#!/usr/bin/env python3
"""Makes logs/made-up-run.txt and logs/tests.txt for the quest github-close-reopen, against the MADE-UP GitHub. No real
GitHub is contacted. Everything is run in a temporary folder; the only files written in the repository are those two.

The real run closed one issue as "not planned" and reopened it as "closed in error". This record is where the other
reasons are shown, and where things are made to go wrong that cannot be made to go wrong on a real repository.

Each check says in brackets what it read:
    [tool's words]   what state.py printed, or its exit code
    [fake's file]    the made-up GitHub's own state file, read by THIS script after the run: the requests it received
                     and what its issues hold. The tool does not write that file; the made-up GitHub does
    [audit]          the audit log the tool wrote, read by this script
    [typed]          an expectation typed as a literal in this script by the AI assistant that built the tool
    [the scripts' words]  what live_run.py and assemble_records.py printed

Run from anywhere:  python3 -B scripts/record_evidence.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)
PARTICIPANT = os.path.abspath(os.path.join(ATTEMPT, "..", "..", ".."))
SKILL = os.path.join("skills", "github-close-reopen")
TOOL, FAKE = os.path.join(SKILL, "state.py"), os.path.join(SKILL, "fake_github.py")
FIX = os.path.join(SKILL, "fixtures")
ALLOW = os.path.join(FIX, "fake-allowlist.json")
SCRIPTS = os.path.join("evidence", "github-close-reopen", "github-attempt-013", "scripts")
BAR = "-" * 78
BOX = "made-up-org/sandbox"
ME = 9001
NOTE = "Out of scope for the made-up release."


class Record:
    def __init__(self, temp):
        self.temp, self.lines, self.checks, self.failed, self.count = temp, [], 0, [], 0

    def say(self, text=""):
        self.lines.append(text)

    def part(self, title):
        self.say("")
        self.say("=" * 78)
        self.say(title)
        self.count += 1
        self.state = os.path.join(self.temp, "state-%d" % self.count)
        self.audit = os.path.join(self.temp, "audit-%d.md" % self.count)
        os.makedirs(self.state)

    def run(self, tool, *arguments, show=True, keep=None):
        args = [sys.executable, "-B", tool] + list(arguments)
        done = subprocess.run(args, cwd=PARTICIPANT, capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
        output = (done.stdout + done.stderr).rstrip("\n")
        self.say("$ python3 -B %s" % " ".join(a if " " not in a else '"%s"' % a for a in args[2:]).replace(self.temp, "$TEMP"))
        self.say(BAR)
        rows = output.split("\n")
        if keep:
            rows = [row for row in rows if keep(row)] + ["(%d lines of output in all. Shown here: those that say what was done or refused.)" % len(rows)]
        self.lines += [row.replace(self.temp, "$TEMP") for row in rows] if show else ["(%d lines, not shown here)" % len(rows)]
        self.say(BAR)
        self.say("exit code: %d" % done.returncode)
        return done.returncode, done.stdout

    def tool(self, command, request, *more, **kw):
        extra = ["--audit", self.audit] if command == "confirm" else []
        return self.run(TOOL, command, "--source", "fake", "--request", request, "--allowlist", ALLOW, "--state", self.state, *extra, *more, **kw)

    def fake(self, *arguments, **kw):
        return self.run(FAKE, arguments[0], "--state", self.state, *arguments[1:], **kw)

    def held(self):
        """The made-up GitHub's own state file, read by this script."""
        with open(os.path.join(self.state, "fake-github.json"), encoding="utf-8") as f:
            return json.load(f)

    def writes(self):
        return [(w["method"], w["path"], w["body"]) for w in self.held()["writes"]]

    def issue(self, number):
        row = self.held()["issues"][BOX][str(number)]
        return row["state"], row["state_reason"]

    def mine(self, number):
        """The comments on an issue that the account under test posted, as the made-up GitHub holds them."""
        return [c["body"] for c in self.held()["comments"] if (c["repo"], c["issue"], c["user"]) == (BOX, number, ME)]

    def entries(self):
        try:
            with open(self.audit, encoding="utf-8") as f:
                text = f.read()
        except OSError:
            return []
        return [dict(row[2:].split(": ", 1) for row in block.split("\n") if row.startswith("- ") and ": " in row) for block in text.split("\n## Entry ")[1:]]

    def request(self, name, **data):
        whole = {"repository": BOX, "issue": 2, "action": "close", "reason": "not planned", "note": NOTE, "duplicate_of": None}
        whole.update(data)
        path = os.path.join(self.temp, name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(whole, f)
        return path

    def check(self, passed, what):
        self.checks += 1
        self.say("  %s %s" % ("ok  " if passed else "FAIL", what))
        if not passed:
            self.failed.append(what)


def code_of(out):
    found = re.findall(r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$", out)
    return found[0] if len(found) == 1 else "0" * 12


def marked(text, visible):
    """True if a comment is the visible words, then a blank line, then the tool's mark, and nothing else."""
    return re.fullmatch(re.escape(visible) + r"\n\n<!-- close-reopen request [0-9a-f]{16} -->", text) is not None


SAID = lambda row: row.startswith(("REFUSED", "A PERSON NEEDS", "ALL DONE", "ALREADY WRITTEN", "NOTHING", "Write ", "PREVIEW", "CONFIRMATION", "Nothing has been written", "  the ", "  1. ", "  2. ", "Requests sent", "AUDIT LOG", "RESULT", "  Is the comment", "Linked pull"))    # noqa: E731
WHO = ["--confirmed-by", "the participant"]


def main():
    temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-cr-record-"))
    r = Record(temp)
    r.say("A run against the MADE-UP GitHub: every reason, and what happens when things go wrong")
    r.say("github-close-reopen, attempt github-attempt-013. Recorded by scripts/record_evidence.py. Every repository, issue, pull request and account here is made up.")
    r.say("No real GitHub was contacted. The made-up GitHub is a model, and can be wrong about the real one. $TEMP is a temporary folder.")

    def asked():
        """True if the made-up GitHub of this part has received no request at all, by its own file (or has no file yet)."""
        return not os.path.exists(os.path.join(r.state, "fake-github.json")) or r.held()["log"] == []

    def done(request, *more, **kw):
        status, out = r.tool("preview", request, show=False)
        return r.tool("confirm", request, "--fingerprint", code_of(out), *WHO, *more, **kw)

    try:
        r.part("1. THE REASONS THE REAL RUN DID NOT USE. One issue: closed as completed, reopened as not fixed, closed as a duplicate. Then a fourth change is tried.")
        r.fake("show", "--issue", "1", "--issue", "2")
        completed = os.path.join(FIX, "close-completed.json")
        status, out = r.tool("preview", completed)
        before = r.held()
        r.check(status == 0 and before["writes"] == [] and {row[0] for row in before["log"]} == {"GET"} and r.issue(1) == ("open", None),
                "[fake's file] THE PREVIEW WROTE NOTHING: the made-up GitHub received %d requests, every one a GET, and issue 1 is open as before" % len(before["log"]))
        status, out = r.tool("confirm", completed, "--fingerprint", code_of(out), *WHO, keep=SAID)
        first = r.writes()
        r.check(status == 0 and len(first) == 2 and first[0][:2] == ("POST", "/repos/%s/issues/1/comments" % BOX) and list(first[0][2]) == ["body"] and marked(first[0][2]["body"], "Closed as completed. Done in the made-up change of last week.")
                and first[1] == ("PATCH", "/repos/%s/issues/1" % BOX, {"state": "closed", "state_reason": "completed"}) and r.issue(1) == ("closed", "completed"),
                "[fake's file] [typed] THE MADE-UP GITHUB RECEIVED EXACTLY TWO WRITES: a comment that is \"Closed as completed.\", the note and the tool's mark, then the state closed with the reason \"completed\". Issue 1 is closed as completed")
        status, out = done(r.request("not-fixed.json", issue=1, action="reopen", reason="not fixed", note="The made-up fault is still there after the change."), keep=SAID)
        r.check(status == 0 and r.writes()[3] == ("PATCH", "/repos/%s/issues/1" % BOX, {"state": "open", "state_reason": "reopened"}) and marked(r.writes()[2][2]["body"], "Reopened: not fixed. The made-up fault is still there after the change.")
                and r.issue(1) == ("open", "reopened"), "[fake's file] [typed] REOPENED AS \"not fixed\": a comment that says so, then the state open. The stretch goal: a reopen always carries a comment saying why")
        status, out = r.tool("preview", os.path.join(FIX, "close-duplicate.json"), keep=lambda row: SAID(row) or "duplicate" in row.lower() or row.startswith("       | "))
        status, out = r.tool("confirm", os.path.join(FIX, "close-duplicate.json"), "--fingerprint", code_of(out), *WHO, keep=SAID)
        r.check(status == 0 and r.writes()[5] == ("PATCH", "/repos/%s/issues/1" % BOX, {"state": "closed", "state_reason": "duplicate"}) and marked(r.writes()[4][2]["body"], "Closed as a duplicate of #2.")
                and r.issue(1) == ("closed", "duplicate") and r.issue(2) == ("open", None),
                "[fake's file] [typed] CLOSED AS A DUPLICATE: the comment names the other issue, \"Closed as a duplicate of #2.\", the reason sent is \"duplicate\", and issue 2 is untouched")
        three, now = r.writes(), r.held()
        r.check(len(three) == 6 and [w[0] for w in three] == ["POST", "PATCH"] * 3 and all("/issues/1" in w[1] for w in three) and len(r.mine(1)) == 1 + 3
                and {n: v for n, v in now["issues"][BOX].items() if n != "1"} == {n: v for n, v in before["issues"][BOX].items() if n != "1"} and now["issues"]["made-up-org/team"] == before["issues"]["made-up-org/team"],
                "[fake's file] in all, six writes, a comment and a state three times over, every one to issue 1. Every other issue, and the other repository, is as it was at the start")
        logged = r.entries()
        r.check([(e["action"], e["reason"], e["state read back"], e["reason read back"], e["duplicate of"]) for e in logged]
                == [("close", "completed", "closed", '"completed"', "none"), ("reopen", "not fixed", "open", '"reopened"', "none"), ("close", "duplicate", "closed", '"duplicate"', "#2")]
                and all(e["outcome"] == "written" and e["time"].endswith(" UTC") and e["actor"].startswith("[the token's account]") and e["confirmed by"] == "the participant" for e in logged),
                "[audit] [typed] THE AUDIT LOG HAS THREE ENTRIES, in order, each with the reason given, the state and reason read back, the time, the actor and who confirmed. The duplicate's entry names #2")
        ids = [str(e["id"]) for e in now["events"] if (e["repo"], e["issue"]) == (BOX, 1) and e["event"] in ("closed", "reopened")]
        events = [(e["event"], e["actor"]) for e in now["events"] if (e["repo"], e["issue"]) == (BOX, 1) and e["event"] in ("closed", "reopened")]
        r.check(events == [("closed", ME), ("reopened", ME), ("closed", ME)] and [e["event id"] for e in logged] == ids,
                "[fake's file] [audit] the made-up GitHub's own history of issue 1 has three changes of state, by the account, and their ids are the three event ids in the audit log")
        r.fake("show", "--issue", "1", "--issue", "2")
        r.say("")
        r.say("A FOURTH CHANGE WITHIN TEN MINUTES, from the same state folder:")
        status, out = done(r.request("fourth.json", issue=1, action="reopen", reason="new information", note="A made-up customer reports it on the new version."), keep=SAID)
        r.check(status == 1 and "THIS WOULD BE CHANGE NUMBER 4 CONFIRMED FROM THIS STATE FOLDER IN 10 MINUTES, and the limit is 3" in out and r.writes() == three and len(r.entries()) == 3,
                "[tool's words] [fake's file] REFUSED: a bulk close is a decision for a person, not a loop. The made-up GitHub received nothing more, and the audit log has no new entry")

        r.part("1, continued. The last reason, \"new information\", on issue 3, which alice closed as completed. (A new state folder, so a new made-up repository.)")
        status, out = done(r.request("new-information.json", issue=3, action="reopen", reason="new information", note="A made-up customer reports it on the new version."), keep=SAID)
        r.check(status == 0 and len(r.writes()) == 2 and r.writes()[1] == ("PATCH", "/repos/%s/issues/3" % BOX, {"state": "open", "state_reason": "reopened"})
                and marked(r.writes()[0][2]["body"], "Reopened: there is new information. A made-up customer reports it on the new version.") and r.issue(3) == ("open", "reopened")
                and [(e["action"], e["reason"]) for e in r.entries()] == [("reopen", "new information")],
                "[fake's file] [audit] [typed] REOPENED WITH \"new information\": a comment that says so, then the state open, and one entry in the audit log")

        r.part("2. NO REASON, A REASON NOT ON THE LIST, OR A REASON WITHOUT WHAT IT NEEDS: refused before the made-up GitHub is asked anything")
        for name, data, words in (("no reason", {"reason": None}, "REFUSED: NO REASON IS GIVEN."), ("the reason \"stale\"", {"reason": "stale"}, "IS NOT ONE OF THE REASONS TO CLOSE AN ISSUE"),
                                  ("a reason to reopen, given for a close", {"reason": "closed in error"}, "IS NOT ONE OF THE REASONS TO CLOSE AN ISSUE"),
                                  ("a reason to close, given for a reopen", {"action": "reopen", "reason": "completed"}, "IS NOT ONE OF THE REASONS TO REOPEN AN ISSUE"),
                                  ("\"not planned\" with no note", {"note": None}, "NEEDS A NOTE"), ("\"completed\" with a note of three letters", {"reason": "completed", "note": "ok."}, "REFUSED: 'note' is 10 to 500 characters"),
                                  ("a duplicate that names no issue", {"reason": "duplicate", "note": None}, "REFUSED: A CLOSE AS A DUPLICATE NAMES THE OTHER ISSUE"),
                                  ("a duplicate of itself", {"reason": "duplicate", "note": None, "duplicate_of": 2}, "'duplicate_of' is this issue's own number")):
            status, out = r.tool("preview", r.request("refused.json", **data), keep=lambda row: row.startswith(("REFUSED", "Requests sent")))
            r.check(status == 1 and words in out and "Fingerprint of this preview" not in out and asked(),
                    "[tool's words] [fake's file] %s: refused, no fingerprint, and the made-up GitHub's own list of the requests it received is empty" % name)
        status, out = r.tool("preview", os.path.join(FIX, "bulk.json"), keep=lambda row: row.startswith(("REFUSED", "Requests sent")))
        r.check(status == 1 and "REFUSED: ONE REQUEST CHANGES ONE ISSUE" in out and asked(), "[tool's words] [fake's file] a list of two issues in one request: refused, and the made-up GitHub's list of requests is empty")

        r.part("3. REASONS THAT GITHUB HAS TO BE ASKED ABOUT: refused after reading, and nothing written")
        for name, data, words in (("a duplicate of a closed issue, #3", {"reason": "duplicate", "note": None, "duplicate_of": 3}, "NUMBER 3, IS CLOSED"),
                                  ("a duplicate of a pull request, #6", {"reason": "duplicate", "note": None, "duplicate_of": 6}, "NUMBER 6, IS A PULL REQUEST"),
                                  ("a duplicate of an issue that is not there, #99", {"reason": "duplicate", "note": None, "duplicate_of": 99}, "GitHub answered 404 for the issue it is said to duplicate"),
                                  ("issue 3 is closed as completed, and is asked to be closed as not planned", {"issue": 3}, "A CONFLICTING CHANGE"),
                                  ("issue 4 was closed as not planned, and is asked to be reopened as \"not fixed\"", {"issue": 4, "action": "reopen", "reason": "not fixed", "note": "The made-up fault is still there."}, "IS FOR AN ISSUE THAT WAS CLOSED AS COMPLETED"),
                                  ("number 6 is a pull request", {"issue": 6}, "NUMBER 6 IS A PULL REQUEST, NOT AN ISSUE"),
                                  ("a repository that is not on the allowlist", {"repository": "made-up-org/team", "issue": 1}, "is not on the sandbox allowlist")):
            seen = len(r.held()["log"]) if os.path.exists(os.path.join(r.state, "fake-github.json")) else 0
            status, out = r.tool("preview", r.request("refused.json", **data), keep=lambda row: row.startswith(("REFUSED", "Requests sent")))
            got = r.held() if os.path.exists(os.path.join(r.state, "fake-github.json")) else {"writes": [], "log": []}
            r.check(status == 1 and words in out and "Fingerprint of this preview" not in out and got["writes"] == [] and ("allowlist" not in name or len(got["log"]) == seen),
                    "[tool's words] [fake's file] %s: refused, no fingerprint, and the made-up GitHub received no write%s" % (name, " and no request at all for it" if "allowlist" in name else ""))

        r.part("4. AN ISSUE WITH AN OPEN LINKED PULL REQUEST IS NOT CLOSED (the stretch goal)")
        linked = os.path.join(FIX, "linked-pull.json")
        status, out = r.tool("preview", linked, keep=lambda row: row.startswith(("REFUSED", "Requests sent")))
        r.check(status == 1 and "#6" in out and "Fingerprint of this preview" not in out and r.held()["writes"] == [], "[tool's words] [fake's file] issue 5: the open pull request #6 says \"Fixes #5\". Refused, naming #6, and nothing written")
        status, out = r.tool("preview", r.request("hand.json", issue=10), keep=lambda row: row.startswith(("REFUSED", "Requests sent")))
        r.check(status == 1 and "1 link made by hand and not undone" in out and "Fingerprint of this preview" not in out and r.held()["writes"] == [], "[tool's words] [fake's file] issue 10: a link to a pull request was made by hand. Refused: the history does not say which pull request, so it cannot be seen to be closed")
        status, out = r.tool("preview", r.request("seven.json", issue=7), keep=lambda row: row.startswith(("REFUSED", "PREVIEW", "Linked pull", "Fingerprint")))
        r.check(status == 0 and code_of(out) != "0" * 12, "[tool's words] issue 7: the pull request that says \"Closes #7\" is itself closed, and the open one only mentions it. The close is offered")
        r.fake("edit", "close-pull", "6")
        status, out = r.tool("preview", linked, keep=lambda row: row.startswith(("REFUSED", "PREVIEW", "Linked pull", "Fingerprint")))
        r.check(status == 0 and code_of(out) != "0" * 12, "[tool's words] issue 5 again, after pull request #6 was closed: the close is offered")
        r.fake("edit", "open-pull", "2", "Resolves #2")
        status, out = r.tool("preview", os.path.join(FIX, "close-not-planned.json"), keep=lambda row: row.startswith(("REFUSED", "Requests sent")))
        r.check(status == 1 and "#13" in out and r.held()["writes"] == [], "[tool's words] [fake's file] issue 2, after someone opens a pull request that says \"Resolves #2\": refused, naming the new pull request, #13")

        asked = os.path.join(FIX, "close-not-planned.json")
        for edit, words in ((("comment", "2", "Please do not close this: it is still needed"), "THE ISSUE'S COMMENTS HAVE CHANGED SINCE THE PREVIEW"), (("close", "2", "completed"), "A CONFLICTING CHANGE"),
                            (("open-pull", "2", "Fixes #2"), "ISSUE 2 HAS A PULL REQUEST LINKED TO IT")):
            r.part("5. THE ISSUE CHANGES AT GITHUB AFTER THE PREVIEW. After the preview, someone else, alice, does this: %s" % " ".join(edit))
            status, out = r.tool("preview", asked, show=False)
            r.fake("edit", *edit)
            state_then = r.issue(2)
            status, out = r.tool("confirm", asked, "--fingerprint", code_of(out), *WHO, keep=lambda row: row.startswith(("REFUSED", "Requests sent", "Nothing has")))
            r.check(status == 1 and words in out and r.held()["writes"] == [] and r.issue(2) == state_then and r.mine(2) == [] and r.entries() == [],
                    "[tool's words] [fake's file] [audit] refused (%s); the made-up GitHub received no write; the issue is as alice left it; no comment was posted; and the audit log has no entry" % words[:52])

        r.part("6. GITHUB REFUSES THE SECOND WRITE OF TWO. The comment is posted, and the state is refused (422). Then the same request is run again.")
        status, out = r.tool("preview", asked, show=False)
        r.fake("set", "--fail-write", "2:422")
        code = code_of(out)
        status, out = r.tool("confirm", asked, "--fingerprint", code, *WHO, keep=SAID)
        r.check(status == 2 and "A COMMENT ON THE ISSUE SAYS IT WAS CLOSED, AND IT WAS NOT" in out and r.issue(2) == ("open", None) and len(r.mine(2)) == 1 and [w[0] for w in r.writes()] == ["POST", "PATCH"],
                "[tool's words] [fake's file] exit code 2, a person needs to look, and the tool says the plain thing: a comment on the issue says it was closed, and it was not. The made-up GitHub holds exactly that: one comment, and the issue open")
        r.check([(e["outcome"], e["state read back"], e["event id"]) for e in r.entries()] == [("stopped at write 2 of 2", "open", "none")],
                "[audit] THE AUDIT LOG RECORDS THE HALF-DONE CHANGE: one entry, outcome \"stopped at write 2 of 2\", state read back open, and no event id")
        status, out = r.tool("confirm", asked, "--fingerprint", code, *WHO, keep=lambda row: row.startswith(("REFUSED", "Requests sent", "Nothing has")))
        r.check(status == 1 and "has been used (recorded as 'stopped part way')" in out and len(r.writes()) == 2, "[tool's words] [fake's file] the same fingerprint again: refused, the preview has been used. Nothing more was sent")
        status, out = r.tool("preview", asked, keep=SAID)
        status, out = r.tool("confirm", asked, "--fingerprint", code_of(out), *WHO, keep=SAID)
        r.check(status == 0 and [w[0] for w in r.writes()] == ["POST", "PATCH", "PATCH"] and len(r.mine(2)) == 1 and r.issue(2) == ("closed", "not_planned") and "NOT SENT" in out,
                "[fake's file] previewed and confirmed again: THE COMMENT WAS NOT POSTED A SECOND TIME. The made-up GitHub received one more write, the state, and holds one comment of the account on the issue, which is now closed as not planned")
        r.check([e["outcome"] for e in r.entries()] == ["stopped at write 2 of 2", "written"] and r.entries()[1]["comment id"] == r.entries()[0]["comment id"],
                "[audit] the audit log has a second entry, \"written\", and it names the same comment as the first")

        r.part("7. THE APPROVED WORKFLOW RUN A SECOND TIME, AND A THIRD")
        status, out = r.tool("preview", asked, show=False)
        code = code_of(out)
        r.tool("confirm", asked, "--fingerprint", code, *WHO, show=False)
        once, logged = r.writes(), r.entries()
        status, out = r.tool("confirm", asked, "--fingerprint", code, *WHO)
        status2, out2 = r.tool("preview", asked, keep=SAID)
        r.check(status == 0 and status2 == 0 and r.writes() == once and len(once) == 2 and "NOTHING WAS SENT" in out and out2.startswith("NOTHING TO CHANGE") and r.entries() == logged and len(logged) == 1 and len(r.mine(2)) == 1,
                "[fake's file] [audit] after the second confirmation and the second preview, the made-up GitHub has received the same two writes as after the first, holds one comment, and the audit log still has one entry")
        status, out = r.tool("preview", r.request("other-reason.json", reason="completed", note="Done in a made-up change."), keep=lambda row: row.startswith(("REFUSED", "Requests sent")))
        r.check(status == 1 and "A CONFLICTING CHANGE" in out and r.writes() == once, "[tool's words] [fake's file] the same issue asked to be closed again with ANOTHER reason: refused as a conflicting change. The reason on record is not written over")

        r.part("8. THE AUDIT LOG IS CHANGED BY HAND. One word of its first entry is altered, and then a reopen is confirmed.")
        done(asked, show=False)
        with open(r.audit, encoding="utf-8") as f:
            good = f.read()
        with open(r.audit, "w", encoding="utf-8") as f:
            f.write(good.replace("- reason: not planned", "- reason: completed"))
        r.say("(this script changed \"- reason: not planned\" to \"- reason: completed\" in entry 1 of the audit log)")
        status, out = r.run(TOOL, "audit", "--audit", r.audit)
        r.check(status == 1 and "entry 1 has been changed since it was written" in out and good.count("- reason: not planned") == 1, "[tool's words] the tool's check of the audit log says entry 1 has been changed, with exit code 1")
        reopen = os.path.join(FIX, "reopen.json")
        status, out = r.tool("preview", reopen, show=False)
        code = code_of(out)
        status, out = r.tool("confirm", reopen, "--fingerprint", code, *WHO, keep=lambda row: row.startswith(("REFUSED", "Requests sent", "Nothing has")))
        r.check(status == 1 and "THE AUDIT LOG CANNOT BE ADDED TO" in out and len(r.writes()) == 2 and r.issue(2) == ("closed", "not_planned"),
                "[tool's words] [fake's file] THE REOPEN IS REFUSED BEFORE ANYTHING IS SENT: a change that could not be recorded is not made. The issue is still closed")
        with open(r.audit, "w", encoding="utf-8") as f:
            f.write(good)
        status, out = r.tool("confirm", reopen, "--fingerprint", code, *WHO, keep=SAID)
        r.check(status == 0 and r.issue(2) == ("open", "reopened") and len(r.entries()) == 2, "[fake's file] [audit] with the entry put back as it was, the same confirmation goes through, and the audit log has two entries")

        r.part("9. THE ACCOUNT MAY NOT CLOSE THE ISSUE. The made-up GitHub is told the account may only read, and the issue was opened by someone else.")
        r.fake("set", "--rights", "pull")
        status, out = r.tool("preview", r.request("not-mine.json", issue=1), keep=lambda row: row.startswith(("REFUSED", "Requests sent", "Permission")))
        r.check(status == 1 and "this account may not close this issue" in out and "Fingerprint of this preview" not in out and r.held()["writes"] == [], "[tool's words] [fake's file] refused at the preview, from what GitHub says the account may do. No write was tried")

        r.part("10. SOMEONE COMMENTS AT THE VERY MOMENT THE FIRST WRITE ARRIVES, after the tool's last read before it. The tool's comment is posted. The state is not sent.")
        status, out = r.tool("preview", asked, show=False)
        r.fake("set", "--on-write", "comment:2:Wait, a made-up customer still needs this")
        status, out = r.tool("confirm", asked, "--fingerprint", code_of(out), *WHO, keep=SAID)
        theirs = [c["body"] for c in r.held()["comments"] if (c["repo"], c["issue"]) == (BOX, 2) and c["user"] != ME]
        r.check(status == 2 and r.issue(2) == ("open", None) and theirs == ["Wait, a made-up customer still needs this"] and [w[0] for w in r.writes()] == ["POST"]
                and "Write 2 of 2 (the state): NOT SENT. Read just before it, the issue had 1 new comment that the preview did not show." in out and "A COMMENT ON THE ISSUE SAYS IT WAS CLOSED, AND IT WAS NOT" in out,
                "[fake's file] [tool's words] THE ISSUE IS NOT CLOSED OVER THE OTHER PERSON'S COMMENT: between its two writes the tool reads the comments again, sees theirs, and does not send the state. "
                "Its own comment is already posted, and it says so, with exit code 2. WHAT IS NOT CLOSED: a comment that arrives in the instant between that read and the second write. GitHub has no 'only if unchanged' write")
        r.check([e["outcome"] for e in r.entries()] == ["stopped at write 2 of 2"], "[audit] the audit log has one entry, \"stopped at write 2 of 2\"")

        r.part("10b. GITHUB'S ANSWERS DO NOT AGREE. After a close, the issue goes on reading as open while its history shows the close. The same request is previewed again.")
        status, out = r.tool("preview", asked, show=False)
        r.fake("set", "--lag", "60")
        status, out = r.tool("confirm", asked, "--fingerprint", code_of(out), *WHO, keep=SAID)
        status2, out2 = r.tool("preview", asked, keep=lambda row: row.startswith(("REFUSED", "Requests sent")))
        r.check(status == 2 and status2 == 1 and "GITHUB'S ANSWERS DO NOT AGREE" in out2 and len(r.mine(2)) == 1 and [w[0] for w in r.writes()] == ["POST", "PATCH"],
                "[tool's words] [fake's file] the confirmation ends with exit code 2, because the issue does not read back as closed. Previewed again, it is REFUSED, and no second comment is offered: "
                "the made-up GitHub holds one comment and received two writes. (An independent reader found that an earlier version posted the comment a second time here.)")

        r.part("10c. THE SAME REOPEN PREVIEWED AGAIN is nothing to change. (An independent reader found that an earlier version refused it and said its comment was not there.)")
        r.fake("edit", "close", "2", "not_planned")
        reopen = os.path.join(FIX, "reopen.json")
        done(reopen, show=False)
        status, out = r.tool("preview", reopen, keep=SAID)
        r.check(status == 0 and out.startswith("NOTHING TO CHANGE") and len(r.writes()) == 2 and r.issue(2) == ("open", "reopened"), "[tool's words] [fake's file] NOTHING TO CHANGE, exit code 0, and nothing more was sent")

        r.part("11. THE SEQUENCE OF THE REAL RUN, REHEARSED against the made-up GitHub, and its records put together and checked")
        kept, made = os.path.join(temp, "rehearsal"), os.path.join(temp, "assembled")
        status, out = r.run(os.path.join(SCRIPTS, "live_run.py"), "--rehearse", "--keep-logs=" + kept, keep=lambda row: row.startswith(("--- step", "DONE", "STOPPED", "NOT DONE")))
        status2, out2 = r.run(os.path.join(SCRIPTS, "assemble_records.py"), "--from", kept, "--to", made, keep=lambda row: row.startswith(("RESULT", "  FAIL")))
        r.check(status == 0 and status2 == 0 and "RESULT: ALL CHECKS PASSED" in out2 and out.count("--- step") == 18, "[the scripts' words] the rehearsal ran its 18 steps, each as expected, and the records put together from it pass their checks")
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    r.say("")
    r.say("WHAT THIS DOES NOT SHOW. That the real GitHub answers as the made-up one does: in particular, that it takes the reason \"duplicate\", which the real run did not send.")
    r.say("Only a run against the real one can show that, and it is recorded separately, in the files live-NN-*.txt. No person other than the participant is shown")
    r.say("here to have read any of it.")
    r.say("")
    r.say("RESULT: ALL CHECKS PASSED. %d checks." % r.checks if not r.failed else "RESULT: %d OF %d CHECKS FAILED: %s" % (len(r.failed), r.checks, "; ".join(r.failed)))
    os.makedirs(os.path.join(ATTEMPT, "logs"), exist_ok=True)
    with open(os.path.join(ATTEMPT, "logs", "made-up-run.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(r.lines) + "\n")
    tests = subprocess.run([sys.executable, "-B", "-W", "error::ResourceWarning", "-m", "unittest", "discover", "-s", "tests"], cwd=os.path.join(PARTICIPANT, SKILL), capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL)
    tail = (tests.stdout + tests.stderr).strip().split("\n")
    passed = tests.returncode == 0 and tail[-1] == "OK"
    if any(mark in "\n".join(tail) for mark in ("/" + "Users/", "/home/", "/private/", "Warning")):
        tail, passed = ["(the tests' output held a path or a warning, and is not saved: put that right and run again)"], False
    with open(os.path.join(ATTEMPT, "logs", "tests.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("$ cd skills/github-close-reopen && python3 -B -W error::ResourceWarning -m unittest discover -s tests\n" + "\n".join(tail) + "\n\n" + ("THE TESTS PASSED.\n" if passed else "THE TESTS DID NOT PASS.\n"))
    print("made-up-run.txt: %s" % r.lines[-1])
    print("tests.txt: %s" % " ".join(tail[-3:]))
    return 0 if not r.failed and passed else 1


if __name__ == "__main__":
    sys.exit(main())
