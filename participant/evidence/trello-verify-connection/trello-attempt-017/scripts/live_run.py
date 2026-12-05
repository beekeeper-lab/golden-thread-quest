#!/usr/bin/env python3
"""The runs against the REAL Trello, in order, for the quest trello-verify-connection. A PERSON runs this, in their
own terminal, with TRELLO_API_KEY and TRELLO_API_TOKEN set there. The AI assistant does not run it.

    python3 live_run.py

EVERY STEP ONLY READS. Nothing in Trello is changed: the tool has no way to send anything but a GET.

    check the connection                       the member, the token's scope and expiry, the boards it reaches, and
                                               one safe read of each board in context/trello/verify-expected.json. Expected:
                                               USABLE, or USABLE WITH WARNINGS (exit status 0, 3 or 4). Its output
                                               is shown to you
    probe a board id that is not yours         an invented id, which is nobody's board. Expected: INACCESSIBLE, and
                                               not "empty". (A board that EXISTS and is refused cannot be shown with
                                               your token: it is shown against the made-up Trello only.)
    probe a sandbox board                      Expected: REACHABLE. Shown beside the one above, for the contrast

A step passes only if it ends with a status expected AND a line of its output begins with the words expected.

Each step's output is saved under logs/ as live-NN-*.txt. Your member id, username and name are shown to you on
screen and are NOT in the saved copies. Board ids ARE saved; board names are never asked for.

At the end you are asked one thing only you can see: whether the number of boards the check found is the number of
your own boards in Trello. The check lists the boards you are a member of; a board you can see only through a
workspace is not counted, so "no" is a possible and honest answer. Your answer is saved with the record of the steps, logs/live-run-summary.txt. Any answer is recorded;
none of them stops anything, because nothing was changed.

--rehearse runs the same sequence against the made-up Trello in a temporary folder, saving nothing in the repository.
Any other word on the command line stops the script before anything is run.
"""
import argparse
import datetime
import hashlib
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
REPO = os.path.dirname(PARTICIPANT)
SKILL = os.path.join(PARTICIPANT, "skills", "trello-verify-connection")
TOOL = os.path.join(SKILL, "verify.py")
INVENTED = "f" * 24          # a well-formed board id that is nobody's
TELLING = ("RESULT", "REFUSED", "STOPPED")


class Sequence:
    def __init__(self, rehearse):
        self.rehearse, self.number, self.summary = rehearse, 0, []
        if rehearse:
            self.temp = tempfile.mkdtemp(prefix="gtq-rehearsal-")
            self.logs, self.state = os.path.join(self.temp, "logs"), os.path.join(self.temp, "state")
            os.makedirs(self.logs)
            self.expected = os.path.join(SKILL, "fixtures", "expected.json")
            self.extra = ["--source", "fake", "--state", self.state]
            subprocess.run([sys.executable, "-B", os.path.join(SKILL, "fake_trello.py"), "set", "--state", self.state, "--board-write", "--expires", "never"], capture_output=True, text=True)
        else:
            self.logs = os.path.join(ATTEMPT, "logs")
            self.expected = os.path.join(PARTICIPANT, "context", "trello", "verify-expected.json")          # the one real sandbox board. See the note in main()
            self.extra = ["--source", "live"]
        with open(TOOL, "rb") as f:
            self.tool_sha = hashlib.sha256(f.read()).hexdigest()

    def step(self, name, what, command, *extra, expect, words):
        """Runs one command, saves its output, and stops the sequence if it did not end as expected."""
        self.number += 1
        log = os.path.join(self.logs, "live-%02d-%s.txt" % (self.number, name))
        if os.path.isfile(log) and not os.path.islink(log):
            os.remove(log)                  # an earlier run's copy, so that a file found afterwards is this run's
        args = [sys.executable, "-B", TOOL, command] + self.extra + ["--log", log] + list(extra)
        done = subprocess.run(args, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        shown = " ".join(["python3"] + args[2:]).replace(PARTICIPANT + os.sep, "").replace(REPO + os.sep, "../")
        if self.rehearse:
            shown = shown.replace(self.temp, "$TEMP")
        said = any(line.startswith(words) for line in done.stdout.split("\n"))
        saved = os.path.isfile(log)
        good = done.returncode in expect and said and saved
        self.summary += ["", "Step %d. %s" % (self.number, what), "  $ %s" % shown,
                         "  at %s. Exit status: %d. Expected: %s, and a line beginning: %s" % (datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"), done.returncode,
                                                                                         " or ".join(str(code) for code in expect), words),
                         "  As expected: %s" % ("yes" if good else "NO")]
        print("\n--- step %d: %s" % (self.number, what))
        print(done.stdout)
        print("    exit status %d. %s" % (done.returncode, "Saved as logs/%s" % os.path.basename(log) if saved else "ITS OUTPUT WAS NOT SAVED."))
        if done.stderr.strip():             # an error of the program itself. Shown, and not saved: it can hold the path of a home folder
            print("    THE STEP ALSO WROTE %d LINES TO ITS ERROR OUTPUT. They are shown here and are not saved:" % len(done.stderr.strip().split("\n")))
            print("\n".join("      " + line for line in done.stderr.strip().split("\n")[-12:]))
            self.summary.insert(-1, "  The step also wrote %d lines to its error output, which were shown on screen and are not saved." % len(done.stderr.strip().split("\n")))
        if not good:
            print("\nSTOPPED: this step was expected to end with status %s and to say: %s" % (" or ".join(str(code) for code in expect), words))
            print("It ended with status %d. Nothing more is run. NOTHING IN TRELLO WAS CHANGED: every step only reads." % done.returncode)
            print("Tell the assistant which step stopped and what its RESULT line says. This sequence can be run again.")
            self.stop("STOPPED at step %d. Every step only reads, so nothing in Trello was changed." % self.number)
            sys.exit(1)
        return done.stdout

    def stop(self, last):
        head = ["The steps of the real run, in order" if not self.rehearse else "A rehearsal against the made-up Trello",
                "trello-verify-connection, attempt trello-attempt-017. Written by scripts/live_run.py as it ran. The output of each step is in its own file, logs/live-NN-*.txt.",
                "No key or token is in a command: they come from the environment. Every step only reads."]
        with open(os.path.join(self.logs, "live-run-summary.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(head + self.summary + ["", last]) + "\n")

    def main(self):
        try:
            with open(self.expected, encoding="utf-8") as f:
                boards = json.load(f)["sandbox_boards"]
            first = sorted(boards)[0]
        except (OSError, ValueError, KeyError, IndexError, TypeError):
            print("STOPPED: the file of expected boards is not there, cannot be read, or lists none. Nothing was run. It is:\n  %s" % os.path.relpath(self.expected, REPO))
            return 1
        self.summary += ["", "The tool that was run: skills/trello-verify-connection/verify.py, sha256 %s." % self.tool_sha,
                         "The boards the connection is meant to reach: %s, which lists %d." % (os.path.relpath(self.expected, PARTICIPANT), len(boards))]
        text = self.step("check", "check the connection: the member, the token's scope and expiry, the boards, one safe read. Expected: usable, with or without warnings",
                         "check", "--expected", self.expected, "--purpose", "read", expect=(0, 3, 4), words="RESULT: USABLE")
        found = re.findall(r"(?m)^  board id [0-9a-f]{24}   (open  |closed)   ", text)
        self.step("probe-denied", "probe a board id that is not yours (an invented one). Expected: INACCESSIBLE, and not empty", "probe", "--board", INVENTED, expect=(1,), words="RESULT: INACCESSIBLE. Trello answered ")
        self.step("probe-sandbox", "probe a sandbox board, for the contrast. Expected: REACHABLE", "probe", "--board", first, expect=(0,), words="RESULT: REACHABLE")
        opened, closed = found.count("open  "), found.count("closed")
        print("\nONE THING ONLY YOU CAN CHECK. Open Trello in your browser and count the boards that are yours (the ones you are a member of).")
        if self.rehearse:
            seen = "yes"
            print("The check found %d open and %d closed. (answered by the rehearsal: yes)" % (opened, closed))
        else:
            try:
                seen = input("The check found %d open board%s and %d closed. Is %d the number of open boards you see in Trello? Type yes, no or unsure: " % (opened, "" if opened == 1 else "s", closed, opened)).strip().lower()
            except (EOFError, KeyboardInterrupt):
                seen = ""
        self.summary += ["", "The check listed %d open boards and %d closed. The person at the terminal was asked whether %d is the number of open boards they see in Trello. Answered: %s%s" % (
            opened, closed, opened, seen if seen in ("yes", "no", "unsure") else "something other than yes, no or unsure", " (answered by the rehearsal, not by a person)" if self.rehearse else "")]
        self.stop("DONE. Three steps, each ended as expected. Every one only read.")
        print("\nDONE. Three steps, each ended as expected. Nothing in Trello was changed.")
        return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="The read-only runs against the real Trello, for the quest trello-verify-connection.", allow_abbrev=False)
    parser.add_argument("--rehearse", action="store_true", help="run against the made-up Trello, in a temporary folder")
    parser.add_argument("--keep-logs", metavar="DIR", help="with --rehearse: copy the rehearsal's logs here")
    given = parser.parse_args()          # a word it does not know stops here, with nothing run
    if given.keep_logs and not given.rehearse:
        parser.error("--keep-logs is for a rehearsal")
    sequence = Sequence(given.rehearse)
    keep = [given.keep_logs] if given.keep_logs else []
    try:
        code = sequence.main()
        if sequence.rehearse and keep:
            shutil.copytree(sequence.logs, keep[0], dirs_exist_ok=True)
        sys.exit(code)
    finally:
        if sequence.rehearse:
            shutil.rmtree(sequence.temp, ignore_errors=True)
