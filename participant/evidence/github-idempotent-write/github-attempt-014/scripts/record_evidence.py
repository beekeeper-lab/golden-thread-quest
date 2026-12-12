#!/usr/bin/env python3
"""Makes logs/made-up-run.txt and logs/tests.txt for the quest github-idempotent-write, against the MADE-UP GitHub. No
real GitHub is contacted. Everything is run in a temporary folder; the only files written in the repository are those two.

The real run was interrupted once, on purpose, after the issue was made. This record is where every other interruption
is shown, and the cases where the tool cannot tell: a lost answer, a list that is behind, a key on two issues, a
mark taken off by hand. None of those can be arranged on a real GitHub.

Each check says in brackets what it read:
    [tool's words]   what write.py printed, or its exit code
    [fake's file]    the made-up GitHub's own state file, read by THIS script after the run: the requests it received
                     and what its issues hold. The tool does not write that file; the made-up GitHub does
    [typed]          an expectation typed as a literal in this script by the AI assistant that built the tool
    [the scripts' words]  what live_run.py and assemble_records.py printed

Run from anywhere:  python3 -B scripts/record_evidence.py
"""
import time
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
SKILL = os.path.join("skills", "github-idempotent-write")
TOOL, FAKE = os.path.join(SKILL, "write.py"), os.path.join(SKILL, "fake_github.py")
FIX = os.path.join(SKILL, "fixtures")
ALLOW, REQUEST = os.path.join(FIX, "fake-allowlist.json"), os.path.join(FIX, "request.json")
SCRIPTS = os.path.join("evidence", "github-idempotent-write", "github-attempt-014", "scripts")
BAR = "-" * 78
BOX, ME = "made-up-org/sandbox", 9001
KEY = "pdf-export-test-1"
MARK = "<!-- gtq-write-key: %s -->" % KEY
TITLE, TEXT = "Export the made-up report as PDF", "A made-up request.\nIt has two lines.\n\n" + MARK
NOTE = "A made-up first note on this issue.\n\n<!-- gtq-write-key: %s comment -->" % KEY
ISSUES = "/repos/%s/issues" % BOX
THREE = [("POST", ISSUES, {"title": TITLE, "body": TEXT}), ("POST", ISSUES + "/4/labels", {"labels": ["documentation", "enhancement"]}), ("POST", ISSUES + "/4/comments", {"body": NOTE})]
WHO = ["--confirmed-by", "the participant"]
SAID = lambda row: row.startswith(("REFUSED", "A PERSON NEEDS", "IT IS NOT KNOWN", "ALL DONE", "ALREADY WRITTEN", "NOTHING", "STOPPED ON PURPOSE", "Step ", "     Read", "PREVIEW", "CONFIRMATION", "  1. ", "  2. ", "  3. ", "Requests sent", "AN EARLIER RUN",   # noqa: E731
                                  "  It is offered", "  Done and read back", "  Issues that carry", "  What this state folder"))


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
        os.makedirs(self.state)

    def run(self, tool, *arguments, show=True, keep=None):
        args = [sys.executable, "-B", tool] + list(arguments)
        done = subprocess.run(args, cwd=PARTICIPANT, capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
        rows = (done.stdout + done.stderr).rstrip("\n").split("\n")
        if show:
            self.say("$ python3 -B %s" % " ".join(a if " " not in a and "\n" not in a else json.dumps(a) for a in args[2:]).replace(self.temp, "$TEMP"))
            self.say(BAR)
            if keep:
                rows = [row for row in rows if keep(row)] + ["(%d lines of output in all. Shown here: those that say what was done or refused.)" % len(rows)]
            self.lines += [row.replace(self.temp, "$TEMP") for row in rows]
            self.say(BAR)
            self.say("exit code: %d" % done.returncode)
        return done.returncode, done.stdout

    def tool(self, command, *more, request=REQUEST, **kw):
        return self.run(TOOL, command, "--source", "fake", "--request", request, "--allowlist", ALLOW, "--state", self.state, *more, **kw)

    def fake(self, *arguments, **kw):
        return self.run(FAKE, arguments[0], "--state", self.state, *arguments[1:], **kw)

    def held(self):
        """The made-up GitHub's own state file, read by this script."""
        with open(os.path.join(self.state, "fake-github.json"), encoding="utf-8") as f:
            return json.load(f)

    def writes(self):
        return [(w["method"], w["path"], w["body"]) for w in self.held()["writes"]]

    def with_key(self):
        return sorted(int(n) for n, row in self.held()["issues"][BOX].items() if MARK in (row["body"] or ""))

    def whole(self, number=4):
        """True if the made-up GitHub holds the finished write, once: one issue with the key, its two labels, and one comment of the account's with the key; it was asked to make an
        issue once; every write it received was to that issue or was the request to make it; and no other issue has a new comment or a label."""
        held = self.held()
        issue = held["issues"][BOX].get(str(number), {})
        notes = [c for c in held["comments"] if (c["repo"], c["issue"], c["user"]) == (BOX, number, ME) and "gtq-write-key: %s comment" % KEY in c["body"]]
        places = {ISSUES, "%s/%d/labels" % (ISSUES, number), "%s/%d/comments" % (ISSUES, number)}
        elsewhere = [c for c in held["comments"] if (c["repo"], c["issue"]) != (BOX, number) and c["id"] != 800001]          # 800001 is the one comment the made-up repository starts with
        return (self.with_key() == [number] and issue.get("labels") == ["documentation", "enhancement"] and len(notes) == 1 and sum(1 for w in held["writes"] if w["path"] == ISSUES) == 1
                and all(w["method"] == "POST" and w["path"] in places for w in held["writes"]) and not elsewhere and all(not row["labels"] for n, row in held["issues"][BOX].items() if n != str(number)))

    def check(self, passed, what):
        self.checks += 1
        self.say("  %s %s" % ("ok  " if passed else "FAIL", what))
        if not passed:
            self.failed.append(what)


def code_of(out):
    found = re.findall(r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$", out)
    return found[0] if len(found) == 1 else "0" * 12


def main():
    temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-iw-record-"))
    r = Record(temp)
    r.say("A run against the MADE-UP GitHub: every interruption, and what happens when the tool cannot tell")
    r.say("github-idempotent-write, attempt github-attempt-014. Recorded by scripts/record_evidence.py. Every repository, issue and account here is made up.")
    r.say("No real GitHub was contacted. The made-up GitHub is a model, and can be wrong about the real one. $TEMP is a temporary folder.")

    def go(*more, show=True, keep=SAID, request=REQUEST):
        status, out = r.tool("preview", show=False, request=request)
        return r.tool("confirm", "--fingerprint", code_of(out), *WHO, *more, show=show, keep=keep, request=request)

    try:
        r.part("1. THE WHOLE WRITE, with no interruption. Preview, then confirm.")
        status, out = r.tool("preview", keep=SAID)
        before = r.held()
        r.check(status == 0 and before["writes"] == [] and {row[0] for row in before["log"]} == {"GET"} and len(before["issues"][BOX]) == 3,
                "[fake's file] THE PREVIEW WROTE NOTHING: the made-up GitHub received %d requests, every one a GET, and still has its three issues" % len(before["log"]))
        status, out = r.tool("confirm", "--fingerprint", code_of(out), *WHO, keep=SAID)
        r.check(status == 0 and r.writes() == THREE and r.whole(), "[fake's file] [typed] THE MADE-UP GITHUB RECEIVED EXACTLY THREE WRITES, in order, with exactly these bodies: the issue with its mark as the last line, "
                "the two labels in one request, the comment with its mark. It holds one issue with the key, its two labels and one comment")
        r.fake("show")

        r.part("2. INTERRUPTED AT EVERY STEP (the stretch goal). Each way a run can stop, and the same request run again. After each: is there one issue, with its labels and one comment, and was the issue asked for once?")
        r.say("--stop-after is a stop made on purpose. The others are made by telling the made-up GitHub to fail one write: with a refusal, with no answer and nothing done (\"timeout\"),")
        r.say("or with the write DONE and no answer (\"applied-timeout\").")
        for label, more, fail, first in (("stopped on purpose after the issue", ["--stop-after", "issue"], None, 4), ("stopped on purpose after the labels", ["--stop-after", "labels"], None, 4),
                                         ("the labels are refused (403)", [], "2:403", 2), ("no answer to the labels, and they were not put on", [], "2:timeout", 3),
                                         ("no answer to the labels, and they WERE put on", [], "2:applied-timeout", 0), ("the comment is refused (403)", [], "3:403", 2),
                                         ("no answer to the comment, and it was not posted", [], "3:timeout", 3), ("no answer to the comment, and it WAS posted", [], "3:applied-timeout", 0),
                                         ("no answer to the request to make the issue, and it WAS made", [], "1:applied-timeout", 0)):
            r.part("2. %s" % label.upper())
            status, out = r.tool("preview", show=False)
            if fail:
                r.fake("set", "--fail-write", fail, show=False)
            status, out = r.tool("confirm", "--fingerprint", code_of(out), *WHO, *more, keep=SAID)
            after_first = (len(r.writes()), r.with_key())
            again = None
            if first:
                again, out2 = go()
            r.check(status == first and after_first[1] == [4] and r.whole() and again in (None, 0),
                    "[tool's words] [fake's file] the first run ended with exit code %d, having sent %d write%s, with one issue carrying the key. %s. The made-up GitHub holds the whole write once, and was asked to make the issue once"
                    % (status, after_first[0], "" if after_first[0] == 1 else "s", "The same request, run again, finished it" if first else "It read GitHub, found the step done, did not send it again, and went on"))

        r.part("3. IT CANNOT TELL: the request to make the issue is sent, NO ANSWER comes, and no issue appears")
        status, out = r.tool("preview", show=False)
        code = code_of(out)
        r.fake("set", "--fail-write", "1:timeout", show=False)
        status, out = r.tool("confirm", "--fingerprint", code, *WHO, keep=SAID)
        r.check(status == 3 and len(r.writes()) == 1 and r.with_key() == [] and "IT IS NOT KNOWN WHETHER A WRITE HAPPENED" in out and "DO NOT RUN THIS AGAIN YET" in out,
                "[tool's words] [fake's file] exit code 3. The request was sent ONCE and not again. The tool does not say the issue was made, and does not say it was not: it says it does not know")
        status, out = r.tool("confirm", "--fingerprint", code, *WHO, keep=SAID)
        r.check(status == 1 and len(r.writes()) == 1, "[tool's words] [fake's file] the same fingerprint again: refused, the preview has been used. Nothing more was sent")
        status, out = r.tool("preview", keep=SAID)
        r.check(status == 0 and "AN EARLIER RUN SENT THE REQUEST TO MAKE THIS ISSUE, AND IT IS NOT KNOWN WHAT BECAME OF IT" in out and "CONFIRMING THIS WOULD MAKE A SECOND ISSUE" in out and len(r.writes()) == 1,
                "[tool's words] a new preview reads the whole list again, finds no issue with the key, and offers the issue again WITH A WARNING IN CAPITALS. A person decides. Nothing was sent")

        r.part("3. IT CANNOT TELL, AND THE ISSUE IS THERE: the issue is made, no answer comes, and GitHub's list is behind for longer than the tool waits")
        status, out = r.tool("preview", show=False)
        r.fake("set", "--fail-write", "1:applied-timeout", "--list-lag", "9")
        status, out = r.tool("confirm", "--fingerprint", code_of(out), *WHO, keep=SAID)
        r.check(status == 3 and r.with_key() == [4] and len(r.writes()) == 1,
                "[tool's words] [fake's file] exit code 3: NOT KNOWN. The made-up GitHub's own file shows the issue IS there. The tool could not see it in the list, said so, and sent nothing more. "
                "Had it retried, there would be two")
        r.fake("set", "--list-lag", "0", show=False)
        status, out = go()
        r.check(status == 0 and r.whole() and len(r.held()["issues"][BOX]) == 4,
                "[fake's file] later, when the list has caught up, the same request finds the issue by its key and finishes it. One issue carries the key, and the repository has four issues, not five")

        r.part("3. THE RUN IS KILLED AS ITS REQUEST TO MAKE THE ISSUE LEAVES. (An independent reader showed that an earlier version left no word of this, and the next run made a second issue with no warning.)")
        status, out = r.tool("preview", show=False)
        code = code_of(out)
        time.sleep(1.1)          # the tool refuses a second preview of the same thing in the same second
        status, unused = r.tool("preview", show=False)
        r.say("(two previews of the same request were made. The first is confirmed below; the second is kept, unused.)")
        r.fake("set", "--fail-write", "1:applied-timeout", "--list-lag", "9", show=False)
        status, out = r.tool("confirm", "--fingerprint", code, *WHO, keep=SAID)
        with open(os.path.join(r.state, "keys", os.listdir(os.path.join(r.state, "keys"))[0]), encoding="utf-8") as f:
            memory = json.load(f)
        r.check(status == 3 and r.with_key() == [4] and memory["pending"] == "issue" and memory["status"] == "not known",
                "[tool's words] [fake's file] the issue IS made and the tool cannot see it. THE STATE FOLDER'S RECORD OF THE KEY SAYS: a request to make the issue was sent, and it is not known what became of it. "
                "That record is written before the request leaves, so a run stopped at any moment after leaves it")
        status, out = r.tool("confirm", "--fingerprint", code_of(unused), *WHO, keep=SAID)
        r.check(status == 1 and "THIS STATE FOLDER'S RECORD OF THE KEY HAS CHANGED SINCE THE PREVIEW" in out and len(r.writes()) == 1 and r.with_key() == [4],
                "[tool's words] [fake's file] THE UNUSED PREVIEW, made before that, IS REFUSED: it did not show that a write had since been sent. Nothing more was sent, and there is one issue")

        r.part("3. A COMMENT WHOSE ANSWER NEVER CAME. (The same reader showed that an earlier version offered the comment again with no warning.)")
        status, out = r.tool("preview", show=False)
        r.fake("set", "--fail-write", "3:timeout", show=False)
        r.tool("confirm", "--fingerprint", code_of(out), *WHO, show=False)
        status, out = r.tool("preview", keep=lambda row: SAID(row) or row.startswith(("AN EARLIER RUN SENT THE COMMENT", "  IF THAT EARLIER COMMENT")))
        r.check(status == 0 and "AN EARLIER RUN SENT THE COMMENT, AND IT IS NOT KNOWN WHAT BECAME OF IT" in out and "CONFIRMING THIS WOULD POST A SECOND COMMENT" in out,
                "[tool's words] the next preview offers the comment again WITH A WARNING IN CAPITALS that a second comment could result")

        r.part("3. EVERY STEP IS DONE, AND THE RUN IS STOPPED BEFORE ITS LAST READ-BACK. (The same reader showed that such a write could then never get its result record.)")
        status, out = r.tool("preview", show=False)
        r.tool("confirm", "--fingerprint", code_of(out), *WHO, "--stop-after", "labels", show=False)
        status, out = r.tool("preview", show=False)
        r.fake("edit", "comment", "1", "A made-up comment on another issue", show=False)          # so that the confirmation below is refused after nothing, and the comment is then put on by hand
        held = r.held()
        held["comments"].append({"id": 800555, "repo": BOX, "issue": 4, "user": ME, "body": NOTE})
        with open(os.path.join(r.state, "fake-github.json"), "w", encoding="utf-8") as f:
            json.dump(held, f)
        r.say("(the run was stopped on purpose after the labels. This script then put the comment into the made-up GitHub's file directly, as if a run had posted it and been killed before reading anything back.)")
        status, out = r.tool("preview", keep=lambda row: SAID(row) or row.startswith(("EVERY STEP IS ALREADY THERE", "  CONFIRMING THIS PREVIEW")))
        before = len(r.writes())
        result = os.path.join(temp, "result.md")
        status2, out2 = r.tool("confirm", "--fingerprint", code_of(out), *WHO, "--result", result, keep=SAID)
        r.check(status == 0 and "CONFIRMING THIS PREVIEW SENDS NOTHING" in out and status2 == 0 and len(r.writes()) == before == 2 and os.path.exists(result),
                "[tool's words] [fake's file] the preview offers a confirmation that SENDS NOTHING. Confirmed, it reads everything back and writes the result record. The made-up GitHub received no write from it")

        r.part("4. THE KEY SURVIVES A MANUAL EDIT OF THE ISSUE (the stretch goal). After the issue is made, someone adds a line to its text and changes its title by hand.")
        go("--stop-after", "issue", show=False)
        r.fake("edit", "add-text", "4", "A line somebody added by hand.")
        r.fake("edit", "retitle", "4", "Export the made-up report as PDF, please")
        status, out = r.tool("preview", keep=SAID)
        r.check(status == 1 and "THE KEY %s IS ON ISSUE #4, AND ITS TITLE AND ITS TEXT ARE NOT WHAT THE REQUEST ASKS" % KEY in out and len(r.held()["issues"][BOX]) == 4 and len(r.writes()) == 1,
                "[tool's words] [fake's file] THE KEY WAS FOUND on the edited issue, so no second issue is made. The tool stops: the issue is not what the request asks, and it does not write over a person's edit")
        edited = os.path.join(temp, "request.json")
        with open(os.path.join(PARTICIPANT, REQUEST), encoding="utf-8") as f:
            data = json.load(f)
        with open(edited, "w", encoding="utf-8") as f:
            json.dump(dict(data, title="Export the made-up report as PDF, please", body="A line somebody added by hand.\n\n" + data["body"]), f)
        status, out = go(request=edited)
        held = r.held()
        r.check(status == 0 and r.with_key() == [4] and len(held["issues"][BOX]) == 4 and held["issues"][BOX]["4"]["body"].startswith("A line somebody added by hand.") and held["issues"][BOX]["4"]["labels"] == ["documentation", "enhancement"],
                "[fake's file] with the request made to agree with the edited issue, the labels and the comment are put on THAT issue. Its edited text is as the person left it")

        r.part("4. AN EDIT THAT CHANGES NOTHING A READER SEES: spaces at the ends of lines, a blank line more, another kind of line end. (An independent reader showed that an earlier version stopped for ever on these.)")
        go("--stop-after", "issue", show=False)
        held = r.held()
        held["issues"][BOX]["4"]["body"] = TEXT.replace("\n", "\r\n").replace("request.", "request.   ") + "\r\n\r\n"
        with open(os.path.join(r.state, "fake-github.json"), "w", encoding="utf-8") as f:
            json.dump(held, f)
        r.say("(this script rewrote the issue's text in the made-up GitHub's file with Windows line ends, three spaces at the end of a line, and blank lines after the mark)")
        status, out = go()
        r.check(status == 0 and r.with_key() == [4] and len(r.held()["issues"][BOX]) == 4, "[tool's words] [fake's file] the issue is taken as the same issue, and the write is finished on it")

        r.part("4. THE MARK ITSELF IS TAKEN OFF BY HAND. Then only this state folder remembers the issue.")
        go("--stop-after", "issue", show=False)
        r.fake("edit", "unmark", "4")
        status, out = r.tool("preview", keep=SAID)
        r.check(status == 1 and "BECAME ISSUE #4, AND THAT ISSUE NO LONGER CARRIES THE MARK. No second issue is made" in out and len(r.held()["issues"][BOX]) == 4,
                "[tool's words] [fake's file] refused: the local record names issue 4, and it has no mark now. No second issue is made")
        shutil.rmtree(os.path.join(r.state, "keys"))
        r.say("(this script then deleted the state folder's record of the key, as if the write were resumed from another machine)")
        status, out = r.tool("preview", keep=SAID)
        r.check(status == 1 and "AN OPEN ISSUE WITH THIS TITLE AND NO KEY IS ALREADY THERE: #4" in out and len(r.held()["issues"][BOX]) == 4,
                "[tool's words] [fake's file] WITH NO MARK AND NO LOCAL RECORD, WHAT STOPS A SECOND ISSUE IS THE TITLE: an open issue with the same title and no key is there, and the tool will not make another. "
                "If the title had been changed too, nothing would stop it: that is the limit")

        r.part("5. OTHER CASES WHERE IT CANNOT TELL: each is refused, and nothing is written")
        for label, edits, words in (("two issues carry the key (a retry by something else made a copy)", [("copy", "4")], "2 ISSUES CARRY THE KEY"),
                                    ("the issue that carries the key was closed", [("close", "4")], "WHICH IS CLOSED"),
                                    ("the issue that carries the key was deleted", [("delete", "4")], "THAT ISSUE IS NOT THERE NOW")):
            r.part("5. %s" % label.upper())
            go("--stop-after", "issue", show=False)
            for edit in edits:
                r.fake("edit", *edit, show=False)
            status, out = r.tool("preview", keep=lambda row: row.startswith(("REFUSED", "Requests sent")))
            r.check(status == 1 and words in out and len(r.writes()) == 1 and "Fingerprint of this preview" not in out, "[tool's words] [fake's file] refused (%s). No fingerprint is issued, and the made-up GitHub received nothing more" % words)
        for label, edit, words in (("an open issue with the same title and no key, opened by someone else", ("new-issue", "0", TITLE), "AN OPEN ISSUE WITH THIS TITLE AND NO KEY IS ALREADY THERE"),
                                   ("the key typed into an issue that someone else opened", ("retext", "1", "Typed in by someone else.\n\n" + MARK), "WHICH THIS ACCOUNT DID NOT OPEN")):
            r.part("5. %s" % label.upper())
            r.fake("edit", *edit, show=False)
            status, out = r.tool("preview", keep=lambda row: row.startswith(("REFUSED", "Requests sent")))
            r.check(status == 1 and words in out and r.held()["writes"] == [], "[tool's words] [fake's file] refused (%s). Nothing was written" % words)

        r.part("6. RUN AGAIN after it is complete: the same fingerprint, the same request, and a state folder that remembers nothing")
        status, out = r.tool("preview", show=False)
        code = code_of(out)
        r.tool("confirm", "--fingerprint", code, *WHO, show=False)
        once = r.writes()
        status, out = r.tool("confirm", "--fingerprint", code, *WHO)
        status2, out2 = r.tool("preview", keep=SAID)
        r.check(status == 0 and status2 == 0 and r.writes() == once == THREE and "NOTHING WAS SENT" in out and out2.startswith("NOTHING TO DO") and "Fingerprint of this preview" not in out2,
                "[fake's file] after the second confirmation and the second preview, the made-up GitHub has received the same three writes as before")
        for folder in ("keys", "previews", "runs", "claims"):
            shutil.rmtree(os.path.join(r.state, folder), ignore_errors=True)
        r.say("(this script then deleted every local record in the state folder: only the made-up GitHub's own file is left)")
        status, out = r.tool("preview", keep=SAID)
        r.check(status == 0 and out.startswith("NOTHING TO DO") and "  What this state folder remembers of the key: nothing." in out and r.writes() == once,
                "[tool's words] [fake's file] WITH NO LOCAL RECORD AT ALL, the write is still found complete, by the key on the issue and on the comment. Nothing is sent")

        r.part("7. REFUSED BEFORE ANYTHING IS WRITTEN: a repository off the allowlist, a list of issues, a label the repository lacks")
        for name, words, asked in (("other-repository.json", "is not on the sandbox allowlist", False), ("bulk.json", "ONE REQUEST MAKES ONE ISSUE", False), ("no-such-label.json", "THE LABEL \"urgent\" IS NOT IN THE REPOSITORY", True)):
            status, out = r.tool("preview", request=os.path.join(FIX, name), keep=lambda row: row.startswith(("REFUSED", "Requests sent")))
            held = r.held() if os.path.exists(os.path.join(r.state, "fake-github.json")) else {"writes": [], "log": []}
            seen = len(held["log"])
            r.check(status == 1 and words in out and held["writes"] == [] and (asked or not any(row[1].startswith("/repos/made-up-org/team") for row in held["log"])),
                    "[tool's words] [fake's file] %s: refused (%s), and the made-up GitHub received no write%s" % (name, words, "" if asked else ". It was asked nothing about that repository"))

        r.part("8. THE SEQUENCE OF THE REAL RUN, REHEARSED against the made-up GitHub, and its records put together and checked")
        kept, made = os.path.join(temp, "rehearsal"), os.path.join(temp, "assembled")
        status, out = r.run(os.path.join(SCRIPTS, "live_run.py"), "--rehearse", "--keep-logs=" + kept, keep=lambda row: row.startswith(("--- step", "DONE", "STOPPED", "NOT DONE")))
        status2, out2 = r.run(os.path.join(SCRIPTS, "assemble_records.py"), "--from", kept, "--to", made, keep=lambda row: row.startswith(("RESULT", "  FAIL")))
        r.check(status == 0 and status2 == 0 and "RESULT: ALL CHECKS PASSED" in out2 and out.count("--- step") == 16, "[the scripts' words] the rehearsal ran its 16 steps, each as expected, and the records put together from it pass their checks")
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    r.say("")
    r.say("WHAT THIS DOES NOT SHOW. That the real GitHub answers as the made-up one does: how long its list can be behind after a create, or what it does when a request is")
    r.say("cut off. Only the real one can show that, and the real run made no such failure. No person other than the participant is shown here to have read any of it.")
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
        f.write("$ cd skills/github-idempotent-write && python3 -B -W error::ResourceWarning -m unittest discover -s tests\n" + "\n".join(tail) + "\n\n" + ("THE TESTS PASSED.\n" if passed else "THE TESTS DID NOT PASS.\n"))
    print("made-up-run.txt: %s" % r.lines[-1][:600])
    print("tests.txt: %s" % " ".join(tail[-3:]))
    return 0 if not r.failed and passed else 1


if __name__ == "__main__":
    sys.exit(main())
