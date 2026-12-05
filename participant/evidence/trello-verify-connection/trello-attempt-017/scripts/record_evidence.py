#!/usr/bin/env python3
"""Makes logs/made-up-run.txt and logs/tests.txt for the quest trello-verify-connection, against the MADE-UP Trello.
No real Trello is contacted. Everything is run in a temporary folder; the only files written in the repository are
those two.

This is where the things are shown that the real token cannot show: a token that expires next week, one that has
expired, one that was revoked, a board that exists and is somebody else's, and a board that is really empty.

Each check says in brackets what it read:
    [tool's words]   what verify.py printed, or its exit code
    [fake's file]    the made-up Trello's own list of the requests it received, read by THIS script from its file after
                     the run. The tool does not write that file; the made-up Trello does. It shows WHICH things were
                     asked for, how many and in what order. It cannot show the method: the tool is handed only the
                     made-up Trello's reading door, so everything arriving there is written down as a GET. That the
                     tool builds only GETs for a real connection is shown by a test, not here
    [typed]          an expectation typed as a literal in this script by the AI assistant that built the tool

Run from anywhere:  python3 -B scripts/record_evidence.py
"""
import datetime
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
SKILL = os.path.join("skills", "trello-verify-connection")
TOOL, FAKE = os.path.join(SKILL, "verify.py"), os.path.join(SKILL, "fake_trello.py")
EXPECTED = os.path.join(SKILL, "fixtures", "expected.json")
BAR = "-" * 78
SANDBOX, EMPTY, PRIVATE, NOWHERE = "82b000000000000000000001", "82b000000000000000000002", "82b000000000000000000005", "82b000000000000000000099"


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

    def run(self, tool, *arguments, keep=None):
        args = [sys.executable, "-B", tool] + list(arguments)
        done = subprocess.run(args, cwd=PARTICIPANT, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
        rows = (done.stdout + done.stderr).rstrip("\n").split("\n")
        self.say("$ python3 -B %s" % " ".join(args[2:]).replace(self.temp, "$TEMP"))
        self.say(BAR)
        if keep:
            rows = [row for row in rows if keep(row)] + ["(%d lines of output in all. Shown here: those that give the result.)" % len(rows)]
        self.lines += [row.replace(self.temp, "$TEMP") for row in rows]
        self.say(BAR)
        self.say("exit code: %d" % done.returncode)
        return done.returncode, done.stdout

    def tool(self, *arguments, **kw):
        return self.run(TOOL, arguments[0], "--source", "fake", "--state", self.state, *arguments[1:], **kw)

    def fake(self, *arguments):
        return self.run(FAKE, arguments[0], "--state", self.state, *arguments[1:])

    def received(self):
        """The made-up Trello's own list of the requests it received."""
        with open(os.path.join(self.state, "fake-trello.json"), encoding="utf-8") as f:
            return [tuple(row) for row in json.load(f)["log"]]

    def check(self, passed, what):
        self.checks += 1
        self.say("  %s %s" % ("ok  " if passed else "FAIL", what))
        if not passed:
            self.failed.append(what)


RESULT = lambda row: row.startswith(("RESULT", "EXIT CODE", "  1.", "  2.", "  3.", "  4.", "  Expires", "  THIS IS NOT", "  IT WAS READ", "  board id", "ONLY READ", "TEST CLOCK", "The made-up Trello was told"))          # noqa: E731


def main():
    temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-vc-record-"))
    r = Record(temp)
    r.say("A run against the MADE-UP Trello: what the real token cannot show")
    r.say("trello-verify-connection, attempt trello-attempt-017. Recorded by scripts/record_evidence.py. Every member, board and token here is made up.")
    r.say("No real Trello was contacted. The made-up Trello is a model, and can be wrong about the real one. $TEMP is a temporary folder.")
    in_six = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=6, hours=1)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    in_twenty = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=20, hours=1)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    try:
        r.part("1. A CONNECTION AS IT SHOULD BE: a read-only token for one board, far from expiring. The whole output is shown.")
        r.fake("set", "--for-board", SANDBOX)
        status, out = r.tool("check", "--expected", EXPECTED)
        listed = re.findall(r"(?m)^  (GET|PUT|POST|DELETE|PATCH) (.+)$", out)
        got = r.received()
        r.check(status == 0 and "RESULT: USABLE. " in out and "WARNING" not in out, "[tool's words] exit code 0, USABLE, and no warning")
        r.check(got == listed == [("GET", "/members/me"), ("GET", "/tokens/[the token]"), ("GET", "/members/me/boards"), ("GET", "/boards/%s/lists" % SANDBOX)],
                "[fake's file] [typed] THE MADE-UP TRELLO'S OWN LIST of what it was asked for is four requests, the four typed here, in that order, and it is the list the tool printed")
        r.fake("show")

        r.part("2. THE TOKEN THAT EXPIRES NEXT WEEK. The made-up token is set to expire six days and an hour from now.")
        r.fake("set", "--for-board", SANDBOX, "--expires", in_six)
        status, out = r.tool("check", "--expected", EXPECTED, keep=RESULT)
        r.check(status == 4 and "DAYS UNTIL IT EXPIRES: 6 " in out and "RESULT: USABLE, WITH 1 WARNING." in out and "  1. THE TOKEN EXPIRES IN 6 DAYS, at %s." % in_six in out,
                "[tool's words] [typed] EXIT CODE 4, not 0 and not 3: usable today, with one warning that names the date and the six days left. A job that goes on at 0, or at 0 and 3, stops here, a week early")
        r.fake("set", "--board-write")
        status, out = r.tool("check", "--expected", EXPECTED, keep=RESULT)
        r.check(status == 4 and "RESULT: USABLE, WITH 2 WARNINGS." in out, "[tool's words] with another warning beside it (the token may write), the exit code is still 4")
        r.fake("set", "--expires", in_twenty)
        status, out = r.tool("check", "--expected", EXPECTED, keep=RESULT)
        r.check(status == 3 and "RESULT: USABLE, WITH 1 WARNING." in out and "DAYS UNTIL IT EXPIRES: 20 " in out,
                "[tool's words] THE CONTRAST: the same connection with twenty days left ends with 3. So 4 says the expiry, and nothing else does")
        r.fake("set", "--expires", in_six)
        status, out = r.tool("check", "--expected", EXPECTED, "--pretend-days-later", "7", keep=RESULT)
        r.check(status == 1 and "RESULT: NOT USABLE. THE TOKEN EXPIRED at %s" % in_six in out and "Open lists" not in out,
                "[tool's words] the same token a week on (the test clock): exit code 1, NOT USABLE, expired. No board is read and none is called empty")

        r.part("3. A TOKEN THAT WAS REVOKED. Trello answers 401 to everything.")
        r.fake("set", "--revoked")
        status, out = r.tool("check", "--expected", EXPECTED, keep=RESULT)
        r.check(status == 1 and "RESULT: NOT USABLE. TRELLO REJECTED THE KEY OR THE TOKEN (401)" in out and r.received() == [("GET", "/members/me")],
                "[tool's words] [fake's file] exit code 1, NOT USABLE, rejected. The made-up Trello received one request and no more: the check stopped at the first refusal")
        status, out = r.tool("probe", "--board", SANDBOX, keep=RESULT)
        r.check(status == 1 and "RESULT: INACCESSIBLE. Trello answered 401. NOTHING WAS READ." in out and "Open lists" not in out,
                "[tool's words] THE QUEST'S STORY: with that token, a read of the sandbox board is reported INACCESSIBLE, exit code 1. It is not reported as a board with nothing on it")

        r.part("4. INACCESSIBLE IS NOT EMPTY. Three boards: somebody else's private board, which exists; an id that is nobody's; and a board that is really empty.")
        status_a, out_a = r.tool("probe", "--board", PRIVATE)
        status_b, out_b = r.tool("probe", "--board", NOWHERE, keep=RESULT)
        status_c, out_c = r.tool("probe", "--board", EMPTY)
        r.check(status_a == 1 and "RESULT: INACCESSIBLE. Trello answered 401. NOTHING WAS READ." in out_a and status_b == 1 and "RESULT: INACCESSIBLE. Trello answered 404." in out_b
                and "Open lists" not in out_a + out_b and "THIS IS NOT AN EMPTY BOARD." in out_a,
                "[tool's words] [typed] the board that exists and is somebody else's (401) and the id that is nobody's (404) are both INACCESSIBLE, exit code 1, with no count of lists or cards")
        r.check(status_c == 0 and "RESULT: REACHABLE, AND EMPTY. Trello answered 200. The board is open. Open lists: 0. Open cards: 0." in out_c,
                "[tool's words] [typed] the board that is really empty is REACHABLE, AND EMPTY, exit code 0, with its counts: 0 and 0. The two cannot be taken for each other")
        got = r.received()
        r.check([path for _, path in got] == ["/boards/" + PRIVATE, "/boards/" + NOWHERE, "/boards/" + EMPTY, "/boards/%s/lists" % EMPTY, "/boards/%s/cards" % EMPTY],
                "[fake's file] [typed] for the two inaccessible boards the made-up Trello was asked one thing each and no more: after the refusal, no list and no card was asked for. For the empty board, three things")

        r.part("5. SCOPE BROADER THAN NEEDED, AND A TOKEN THAT NEVER EXPIRES. The made-up token is told to be like the real one: write scope, every board, no expiry.")
        r.fake("set", "--board-write", "--expires", "never")
        status, out = r.tool("check", "--expected", EXPECTED, keep=RESULT)
        r.check(status == 3 and "RESULT: USABLE, WITH 3 WARNINGS." in out and "THE TOKEN NEVER EXPIRES" in out and "it has write on boards" in out
                and "THE CONNECTION REACHES 3 BOARDS THE EXPECTED FILE DOES NOT LIST" in out,
                "[tool's words] exit code 3, with three warnings: it never expires, it may write, and it reaches three boards that were not listed. That it is for every board is noted and is not a warning")

        r.part("6. TRELLO CANNOT BE REACHED, OR ANSWERS WITH AN ERROR. That is not the same as a bad token, or an empty board.")
        r.fake("set", "--fail", "/members/me:timeout")
        status, out = r.tool("check", "--expected", EXPECTED, keep=RESULT)
        r.check(status == 1 and "Trello could not be reached (TimeoutError), so nothing could be checked. This says nothing about the token" in out, "[tool's words] no answer: NOT USABLE, and it says that nothing could be checked")
        r.part("   The same, for a probe of one board that Trello answers 500 to.")
        r.fake("set", "--fail", "/boards/%s:500" % SANDBOX)
        status, out = r.tool("probe", "--board", SANDBOX, keep=RESULT)
        r.check(status == 2 and "RESULT: COULD NOT BE CHECKED. Trello answered 500" in out and "INACCESSIBLE" not in out and "REACHABLE" not in out,
                "[tool's words] exit code 2, COULD NOT BE CHECKED: neither reachable nor inaccessible is claimed")

        r.part("7. THE SEQUENCE OF THE REAL RUN, REHEARSED against the made-up Trello, and its records put together and checked")
        kept, made = os.path.join(temp, "rehearsal"), os.path.join(temp, "assembled")
        scripts = os.path.join("evidence", "trello-verify-connection", "trello-attempt-017", "scripts")
        status, out = r.run(os.path.join(scripts, "live_run.py"), "--rehearse", "--keep-logs=" + kept, keep=lambda row: row.startswith(("--- step", "DONE", "STOPPED")))
        status2, out2 = r.run(os.path.join(scripts, "assemble_records.py"), "--from", kept, "--to", made, keep=lambda row: row.startswith(("RESULT", "  FAIL")))
        r.check(status == 0 and status2 == 0 and "RESULT: ALL CHECKS PASSED" in out2 and out.count("--- step") == 3, "[the scripts' words] the rehearsal ran its 3 steps, each as expected, and the records put together from it pass their checks")
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    r.say("")
    r.say("WHAT THIS DOES NOT SHOW. That the real Trello answers as the made-up one does. Only a run against the real one can show that, and it is recorded")
    r.say("separately, in the files live-NN-*.txt. No person other than the participant is shown here to have read any of it.")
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
        f.write("$ cd skills/trello-verify-connection && python3 -B -W error::ResourceWarning -m unittest discover -s tests\n" + "\n".join(tail) + "\n\n" + ("THE TESTS PASSED.\n" if passed else "THE TESTS DID NOT PASS.\n"))
    print("made-up-run.txt: %s" % r.lines[-1])
    print("tests.txt: %s" % " ".join(tail[-3:]))
    return 0 if not r.failed and passed else 1


if __name__ == "__main__":
    sys.exit(main())
