#!/usr/bin/env python3
"""Makes logs/made-up-run.txt and logs/tests.txt for the quest trello-update-card, against the MADE-UP Trello. No real
Trello is contacted. Everything is run in a temporary folder; the only files written in the repository are those two.

The real run changed a name, a due date and a label. This record is where the other two fields, the description and
members, are shown, and where things are made to go wrong that cannot be made to go wrong on a real board.

Each check says in brackets what it read:
    [tool's words]   what update.py printed, or its exit code
    [fake's file]    the made-up Trello's own state file, read by THIS script after the run: the requests it received
                     and what its cards hold. The tool does not write that file; the made-up Trello does
    [saved log]      the file update.py saved with --log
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
SKILL = os.path.join("skills", "trello-update-card")
TOOL, FAKE = os.path.join(SKILL, "update.py"), os.path.join(SKILL, "fake_trello.py")
FIX = os.path.join(SKILL, "fixtures")
ALLOW = os.path.join(FIX, "fake-allowlist.json")
BAR = "-" * 78
C1, C2 = "81c000000000000000000001", "81c000000000000000000002"
BUG, FEATURE, URGENT = ("81d00000000000000000000%d" % n for n in (1, 2, 3))
ME, ALICE, BOB = ("81e00000000000000000000%d" % n for n in (1, 2, 3))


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
        done = subprocess.run(args, cwd=PARTICIPANT, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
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
        return self.run(TOOL, command, "--source", "fake", "--request", request, "--allowlist", ALLOW, "--state", self.state, *more, **kw)

    def fake(self, *arguments, **kw):
        return self.run(FAKE, arguments[0], "--state", self.state, *arguments[1:], **kw)

    def held(self):
        """The made-up Trello's own state file, read by this script."""
        with open(os.path.join(self.state, "fake-trello.json"), encoding="utf-8") as f:
            return json.load(f)

    def request(self, name, data):
        path = os.path.join(self.temp, name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        return path

    def check(self, passed, what):
        self.checks += 1
        self.say("  %s %s" % ("ok  " if passed else "FAIL", what))
        if not passed:
            self.failed.append(what)


def code_of(out):
    found = re.findall(r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$", out)
    return found[0] if len(found) == 1 else "0" * 12


SAID = lambda row: row.startswith(("REFUSED", "A PERSON NEEDS", "ALL DONE", "ALREADY WRITTEN", "NOTHING", "Write ", "PREVIEW", "CONFIRMATION", "Nothing has been written", "Do not confirm", "  the ", "  a member", "  of the ", "Requests sent"))    # noqa: E731


def main():
    temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-uc-record-"))
    r = Record(temp)
    r.say("A run against the MADE-UP Trello: all five fields, and what happens when things go wrong")
    r.say("trello-update-card, attempt trello-attempt-016. Recorded by scripts/record_evidence.py. Every board, list, card, label and member here is made up.")
    r.say("No real Trello was contacted. The made-up Trello is a model, and can be wrong about the real one. $TEMP is a temporary folder.")
    who = ["--confirmed-by", "the participant"]
    try:
        five = os.path.join(FIX, "all-five.json")
        r.part("1. ALL FIVE FIELDS of one card: name, description, due date, labels, members. Preview, then confirm.")
        r.fake("show")
        log = os.path.join(temp, "preview.txt")
        status, out = r.tool("preview", five, "--log", log)
        after_preview = r.held()
        r.check(status == 0 and after_preview["writes"] == [] and {row[0] for row in after_preview["log"]} == {"GET"},
                "[fake's file] THE PREVIEW WROTE NOTHING: the made-up Trello received %d requests, every one a GET, and no write" % len(after_preview["log"]))
        r.check(all(w in out for w in ("CHANGE 1. THE NAME", "       | Made-up card 1\n  NEW  | Made-up card 1, renamed", "CHANGE 2. THE DESCRIPTION", "       | Made-up description of card 1.",
                                       "CHANGE 3. THE DUE DATE.\n  OLD  2026-12-01T09:00:00Z\n  NEW  none", "is ADDED.\n  OLD  not on the card\n  NEW  on the card", "is REMOVED.\n  OLD  on the card\n  NEW  not on the card",
                                       "       | A new made-up description.\n       | With a second line.",
                                       "CHANGE 6. A MEMBER is ADDED: bob_made_up (member id %s).\n  OLD  not on the card\n  NEW  on the card" % BOB, "CHANGE 7. A MEMBER is REMOVED: maker_made_up (member id %s).\n  OLD  on the card\n  NEW  not on the card" % ME)),
                "[tool's words] [typed] the preview shows the OLD and the NEW value of each of the seven changes, the old ones as the made-up Trello holds them")
        with open(log, encoding="utf-8") as f:
            saved = f.read()
        r.check(not any(w in saved for w in ("Made-up card 1\n", "Made-up description", "A new made-up description", "bob_made_up", "maker_made_up", ME, BOB, "Made-up sandbox board")) and "code " in saved,
                "[saved log] the saved copy of the preview holds none of: the old title, the old or new description, a username, a member's id, the board's name")
        status, out = r.tool("confirm", five, "--fingerprint", code_of(out), *who)
        held = r.held()
        writes = [(w["method"], w["path"], w["body"]) for w in held["writes"]]
        r.check(status == 0 and writes == [("PUT", "/cards/" + C1, {"name": "Made-up card 1, renamed", "desc": "A new made-up description.\nWith a second line.", "due": None}),
                                           ("POST", "/cards/%s/idLabels" % C1, {"value": URGENT}), ("DELETE", "/cards/%s/idLabels/%s" % (C1, BUG), None),
                                           ("POST", "/cards/%s/idMembers" % C1, {"value": BOB}), ("DELETE", "/cards/%s/idMembers/%s" % (C1, ME), None)],
                "[fake's file] [typed] THE MADE-UP TRELLO RECEIVED EXACTLY FIVE WRITES, in order, with exactly these bodies: one PUT of the name, description and due date; one POST and one DELETE for the labels; one POST and one DELETE for the members")
        card = held["cards"][C1]
        r.check((card["name"], card["desc"], card["due"], card["idLabels"], card["idMembers"]) == ("Made-up card 1, renamed", "A new made-up description.\nWith a second line.", None, [URGENT], [BOB])
                and (card["idList"], card["closed"]) == (after_preview["cards"][C1]["idList"], False),
                "[fake's file] [typed] the card holds the seven new values, and is in the same list, not archived")
        r.check({k: v for k, v in held["cards"].items() if k != C1} == {k: v for k, v in after_preview["cards"].items() if k != C1} and held["labels"] == after_preview["labels"] and held["lists"] == after_preview["lists"],
                "[fake's file] every other card, every label and every list of the made-up Trello is as it was before the confirmation")
        r.fake("show")

        r.part("2. A FIELD CHANGED AFTER THE PREVIEW, for the two fields the real run does not touch: the description, and a member")
        asked = r.request("description.json", {"card": "fakeC001", "set": {"description": "A new made-up description."}})
        status, out = r.tool("preview", asked, show=False)
        r.fake("edit", "desc", "fakeC001", "Rewritten by a teammate after the preview")
        status, out = r.tool("confirm", asked, "--fingerprint", code_of(out), *who)
        held = r.held()
        r.check(status == 1 and "THE DESCRIPTION HAS CHANGED IN TRELLO SINCE THE PREVIEW" in out and "NOTHING WAS SENT" in out and held["writes"] == [] and held["cards"][C1]["desc"] == "Rewritten by a teammate after the preview",
                "[tool's words] [fake's file] refused, naming the description; the made-up Trello received no write; and the teammate's text is still on the card")
        asked = r.request("member.json", {"card": "fakeC002", "add_members": ["bob_made_up"]})
        status, out = r.tool("preview", asked, show=False)
        r.fake("edit", "add-member", "fakeC002", "bob_made_up")
        status, out = r.tool("confirm", asked, "--fingerprint", code_of(out), *who)
        r.check(status == 1 and "WHETHER A MEMBER IS ON THE CARD (the member is to be ADDED) HAS CHANGED IN TRELLO SINCE THE PREVIEW" in out and "IT NOW HAS THE VALUE ASKED FOR, and somebody else gave it that" in out and r.held()["writes"] == [],
                "[tool's words] [fake's file] refused: somebody else added that member after the preview. No write was received, so the member was not added a second time")

        r.part("3. A CHANGE TO A FIELD THE REQUEST DOES NOT TOUCH does not stop it. Only the due date is asked for; a teammate rewrites the description meanwhile.")
        asked = os.path.join(FIX, "due-only.json")
        status, out = r.tool("preview", asked, show=False)
        r.fake("edit", "desc", "fakeC003", "Rewritten by a teammate after the preview")
        status, out = r.tool("confirm", asked, "--fingerprint", code_of(out), *who, keep=SAID)
        held = r.held()
        r.check(status == 0 and [(w["method"], w["body"]) for w in held["writes"]] == [("PUT", {"due": "2027-01-10T09:00:00.000Z"})] and held["cards"]["81c000000000000000000003"]["desc"] == "Rewritten by a teammate after the preview",
                "[fake's file] the one write holds the due date and nothing else, and the teammate's description is still on the card afterwards")

        r.part("4. TRELLO REFUSES THE SECOND WRITE OF TWO. The made-up Trello is told to answer 403 to the second write it receives.")
        asked = os.path.join(FIX, "three-fields.json")
        status, out = r.tool("preview", asked, show=False)
        r.fake("set", "--fail-write", "2:403")
        status, out = r.tool("confirm", asked, "--fingerprint", code_of(out), *who, keep=SAID)
        held = r.held()
        card = held["cards"][C2]
        r.check(status == 2 and len(held["writes"]) == 2 and (card["name"], card["due"], card["idLabels"]) == ("Made-up card 2, renamed", "2026-12-15T17:00:00.000Z", [])
                and "the name is ON THE CARD; the due date is ON THE CARD; the label \"feature\", added is not on the card" in out,
                "[tool's words] [fake's file] exit code 2, a person needs to look. What the tool says is on the card and what is not is what the made-up Trello holds: the name and the due date, and not the label")
        status, out = r.tool("preview", asked, keep=SAID)
        r.check(status == 1 and "THE CARD ALREADY HAS 2 OF THE 3 VALUES ASKED FOR" in out and len(r.held()["writes"]) == 2, "[tool's words] [fake's file] previewed again, the request is refused and says which two values the card already has. Nothing more was sent")

        r.part("5. THE LIMIT THIS TOOL STATES AND DOES NOT CLOSE. Someone changes the due date at the very moment the write arrives, after the tool's last read.")
        asked = r.request("due.json", {"card": "fakeC001", "set": {"due": "2026-12-15T17:00:00Z"}})
        status, out = r.tool("preview", asked, show=False)
        r.fake("set", "--on-write", "due:fakeC001:2026-12-09T09:00:00.000Z")
        waiting = r.held()["on_write"]
        code = code_of(out)
        status, out = r.tool("confirm", asked, "--fingerprint", code, *who, keep=SAID)
        with open(os.path.join(r.state, "written", code + ".json"), encoding="utf-8") as f:
            kept_old = json.load(f)["changes"][0]["old"]
        r.check(status == 0 and r.held()["cards"][C1]["due"] == "2026-12-15T17:00:00.000Z" and waiting == ["due", "fakeC001", "2026-12-09T09:00:00.000Z"] and r.held()["on_write"] is None and kept_old == "2026-12-01T09:00:00Z",
                "[fake's file] [tool's words] THE TOOL SAYS ALL DONE, AND THE OTHER PERSON'S DATE IS GONE. The made-up Trello's file shows their edit was waiting and was made when the write arrived. Trello has no 'only if unchanged' write, so a change in that instant is replaced and nothing says so. "
                "The old value kept in the tool's record of the write, read by this script, is the one the preview saw (2026-12-01), not theirs (2026-12-09)")

        r.part("6. THE APPROVED WORKFLOW RUN A SECOND TIME")
        asked = os.path.join(FIX, "three-fields.json")
        status, out = r.tool("preview", asked, show=False)
        code = code_of(out)
        r.tool("confirm", asked, "--fingerprint", code, *who, show=False)
        once = r.held()["writes"]
        status, out = r.tool("confirm", asked, "--fingerprint", code, *who)
        status2, out2 = r.tool("preview", asked, keep=SAID)
        r.check(status == 0 and status2 == 0 and r.held()["writes"] == once and len(once) == 2 and "NOTHING WAS SENT" in out and out2.startswith("NOTHING TO CHANGE"),
                "[fake's file] after the second confirmation and the second preview, the made-up Trello has received the same two writes as after the first: no duplicate, repeated or conflicting change")

        r.part("7. UNSUPPORTED CHANGES are refused before the made-up Trello is asked anything")
        for name in ("unsupported-list.json", "unsupported-field.json", "bulk.json"):
            status, out = r.tool("preview", os.path.join(FIX, name))
            r.check(status == 1 and ("REFUSED: UNSUPPORTED" in out or "REFUSED: ONE REQUEST CHANGES ONE CARD" in out) and r.held()["log"] == [],
                    "[tool's words] [fake's file] %s: refused as unsupported, and the made-up Trello received no request at all" % name)
        for name, words in (("other-board.json", "is not on the sandbox allowlist"), ("new-label.json", "IS NOT ON THE BOARD"), ("stranger.json", "IS NOT ON THE BOARD'S OWN LIST OF MEMBERS")):
            status, out = r.tool("preview", os.path.join(FIX, name), keep=SAID)
            r.check(status == 1 and words in out and r.held()["writes"] == [], "[tool's words] [fake's file] %s: refused (%s), and no write was received" % (name, words))

        r.part("8. THE SEQUENCE OF THE REAL RUN, REHEARSED against the made-up Trello, and its records put together and checked")
        kept, made = os.path.join(temp, "rehearsal"), os.path.join(temp, "assembled")
        status, out = r.run(os.path.join("evidence", "trello-update-card", "trello-attempt-016", "scripts", "live_run.py"), "--rehearse", "--keep-logs=" + kept, keep=lambda row: row.startswith(("--- step", "DONE", "STOPPED", "NOT DONE")))
        status2, out2 = r.run(os.path.join("evidence", "trello-update-card", "trello-attempt-016", "scripts", "assemble_records.py"), "--from", kept, "--to", made, keep=lambda row: row.startswith(("RESULT", "  FAIL")))
        r.check(status == 0 and status2 == 0 and "RESULT: ALL CHECKS PASSED" in out2 and out.count("--- step") == 17, "[the scripts' words] the rehearsal ran its 17 steps, each as expected, and the records put together from it pass their checks")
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
        f.write("$ cd skills/trello-update-card && python3 -B -W error::ResourceWarning -m unittest discover -s tests\n" + "\n".join(tail) + "\n\n" + ("THE TESTS PASSED.\n" if passed else "THE TESTS DID NOT PASS.\n"))
    print("made-up-run.txt: %s" % r.lines[-1])
    print("tests.txt: %s" % " ".join(tail[-3:]))
    return 0 if not r.failed and passed else 1


if __name__ == "__main__":
    sys.exit(main())
