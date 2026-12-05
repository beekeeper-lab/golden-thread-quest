#!/usr/bin/env python3
"""The runs against the REAL GitHub sandbox repository, in order, for the quest github-close-reopen. A PERSON runs
this, in their own terminal, with GITHUB_TOKEN set there. The AI assistant does not run it.

    python3 live_run.py

It CLOSES ONE ISSUE of the sandbox repository as "not planned" and then REOPENS it, so that the issue ends as it
began, with two new comments on it. You are asked for the issue's number at the start. Pick an OPEN issue of your
sandbox repository that you are happy to see closed and reopened.

The repository is read from local-data/github-add-comment/allowlist.json, which you made for an earlier quest and
which Git ignores. This script writes the two requests into local-data/github-close-reopen/, which Git ignores too.
It never prints the repository's owner into a saved file.

Only the two steps called CONFIRM write to GitHub, and each only after you type the fingerprint of the preview you
have read.

    preview a close with no reason                           refused, before GitHub is asked anything
    preview a close with a reason that is not on the list    refused
    preview a close as a duplicate that names no issue       refused
    preview a request that gives a list of issues            refused
    preview with an allowlist that lists no repository       refused
    PREVIEW THE CLOSE                                        shown to you. Read it
        ... you type its fingerprint, or press Return to stop with nothing written ...
    confirm with no fingerprint                              refused
    confirm a changed copy of the request (another note)     refused. The real request file is not touched
    confirm with the test clock 16 minutes on                refused
    confirm with an allowlist that lists no repository       refused
    preview again                                            its snapshot of the repository must be the first one's:
                                                             GitHub is as it was after the four refusals
    CONFIRM THE CLOSE                                        a comment, then the state, then the read-back and the audit log
    confirm again with the same fingerprint                  already written: nothing is sent
    preview the same request again                           nothing to change, and no fingerprint
    confirm the preview made before the close                refused: the issue's state has changed since
    PREVIEW THE REOPEN                                       shown to you. Read it
        ... you type its fingerprint, or press Return to stop. THE ISSUE WOULD THEN STAY CLOSED ...
    CONFIRM THE REOPEN                                       a comment, then the state, then the read-back and the audit log
    check the audit log                                      two entries, each as it was written

The confirm steps other than the two CONFIRMs are run with the command that CAN write, and are expected to be refused
before anything is sent. If one of those does not end as expected, the sequence stops with the words A WRITE MAY HAVE
BEEN SENT. A preview cannot write: if a preview does not end as expected, the sequence stops and says so.

DO NOT PRESS CTRL-C once you have typed a fingerprint. It would stop the tool before it reads the issue back, and
after the close it would leave the issue closed. If you do, the script says what it knows and saves its record.

A step passes only if it ends with the status expected AND a line of its output begins with the words expected.

Each step's output is saved under logs/ as live-NN-*.txt. The repository's owner, your account and the issue's title
are shown to you on screen and are NOT in the saved copies. The notes of the two requests are fixed words of this
script, and ARE saved, and are published on the issue.

At the end you are asked one thing only you can see: what the issue shows in your browser.

--rehearse runs the same sequence against the made-up GitHub in a temporary folder, saving nothing in the repository.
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
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)
PARTICIPANT = os.path.abspath(os.path.join(ATTEMPT, "..", "..", ".."))
REPO = os.path.dirname(PARTICIPANT)
SKILL = os.path.join(PARTICIPANT, "skills", "github-close-reopen")
TOOL = os.path.join(SKILL, "state.py")
CONTEXT = os.path.join(PARTICIPANT, "context", "github")
PERSON = "the participant"
READING_MINUTES = 10
CLOSE_NOTE = "A test for the close-reopen quest: nothing is wrong with this issue."
REOPEN_NOTE = "The close was only a test for the close-reopen quest."
TELLING = ("REFUSED", "NOTHING TO CHANGE", "A PERSON NEEDS", "ALREADY WRITTEN", "NOTHING WAS SENT", "STOPPED", "ALL DONE", "RESULT")
SNAPSHOT = r"(?m)^Snapshot of the repository, as GitHub returned it, %s the preview: +([0-9a-f]{16})$"
FINGERPRINT = r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$"
RESULT_HEAD = "# Result record: one GitHub issue closed or reopened\n"


class Sequence:
    def __init__(self, rehearse):
        self.rehearse, self.number, self.wrote, self.summary = rehearse, 0, False, []
        if rehearse:
            self.temp = tempfile.mkdtemp(prefix="gtq-rehearsal-")
            self.source, self.state, self.logs, self.made_in = "fake", os.path.join(self.temp, "state"), os.path.join(self.temp, "logs"), os.path.join(self.temp, "requests")
            os.makedirs(self.logs)
            self.allowlist, self.empty = os.path.join(SKILL, "fixtures", "fake-allowlist.json"), os.path.join(SKILL, "fixtures", "empty-allowlist.json")
            self.audit, self.result, self.result2 = os.path.join(self.temp, "audit-log.md"), os.path.join(self.temp, "close-reopen-1-closed.md"), os.path.join(self.temp, "close-reopen-2-reopened.md")
        else:
            local = os.path.join(REPO, "local-data", "github-close-reopen")
            self.source, self.state, self.logs, self.made_in = "live", os.path.join(local, "state"), os.path.join(ATTEMPT, "logs"), local
            self.allowlist, self.empty = os.path.join(REPO, "local-data", "github-add-comment", "allowlist.json"), os.path.join(CONTEXT, "comment", "empty-allowlist.json")
            self.audit = os.path.join(CONTEXT, "state", "audit-log.md")
            self.result, self.result2 = os.path.join(CONTEXT, "results", "close-reopen-1-closed.md"), os.path.join(CONTEXT, "results", "close-reopen-2-reopened.md")
        with open(TOOL, "rb") as f:
            self.tool_sha = hashlib.sha256(f.read()).hexdigest()

    def step(self, name, what, command, *extra, expect, words, show=False, request=None, allowlist=None, absent=None, contains=None):
        """Runs one command, saves its output, and stops the sequence if it did not end as expected."""
        self.number += 1
        log = os.path.join(self.logs, "live-%02d-%s.txt" % (self.number, name))
        if os.path.isfile(log) and not os.path.islink(log):
            os.remove(log)                  # an earlier run's copy, so that a file found afterwards is this run's
        args = [sys.executable, "-B", TOOL, command, "--log", log]
        if command in ("preview", "confirm"):
            args += ["--source", self.source, "--state", self.state, "--request", request, "--allowlist", allowlist or self.allowlist]
        if command in ("confirm", "audit"):
            args += ["--audit", self.audit]
        done = subprocess.run(args + list(extra), capture_output=True, text=True, stdin=None)
        shown = " ".join(a if " " not in a else '"%s"' % a for a in ["python3"] + args[2:] + list(extra))
        for path, word in ((self.state, "$STATE"), (self.made_in, "$REQUESTS"), (os.path.dirname(self.allowlist), "$ALLOWLISTS") if not self.rehearse else (None, None), (PARTICIPANT + os.sep, ""), (REPO + os.sep, "../")):
            shown = shown.replace(path, word) if path else shown
        if self.rehearse:
            shown = shown.replace(self.temp, "$TEMP")
        shown = re.sub(r"/[^ ]*gtq-(?:made|changed)-[^/ ]*", "$MADE", shown)
        said = any(line.startswith(words) and (contains is None or contains in line) for line in done.stdout.split("\n"))       # at the start of a line: never inside someone's text, which is shown indented
        if absent and any(line.startswith(absent) for line in done.stdout.split("\n")):
            said = False
        saved = os.path.isfile(log)
        good = done.returncode == expect and said and saved
        self.summary += ["", "Step %d. %s" % (self.number, what), "  $ %s" % shown,
                         "  at %s. Exit status: %d. Expected: %d, and a line beginning: %s%s" % (datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"), done.returncode, expect, words,
                                                                                            " and holding: %s" % contains if contains else "")]
        print("\n--- step %d: %s" % (self.number, what))
        if show:
            print(done.stdout)
        else:
            telling = [line.strip() for line in done.stdout.split("\n") if line.startswith(TELLING)]
            print("    " + (telling[0][:300] if telling else "(no line beginning with one of the words looked for)"))
        print("    exit status %d. %s" % (done.returncode, "Saved as logs/%s" % os.path.basename(log) if saved else "ITS OUTPUT WAS NOT SAVED."))
        if done.stderr.strip():             # an error of the program itself. Shown, and not saved: it can hold the path of a home folder
            print("    THE STEP ALSO WROTE %d LINES TO ITS ERROR OUTPUT. They are shown here and are not saved:" % len(done.stderr.strip().split("\n")))
            print("\n".join("      " + line for line in done.stderr.strip().split("\n")[-12:]))
            self.summary.append("  The step also wrote %d lines to its error output, which were shown on screen and are not saved." % len(done.stderr.strip().split("\n")))
        self.summary.append("  As expected: %s" % ("yes" if good else "NO"))
        if not good:
            refused_write = name.startswith("confirm-") and done.returncode == 1 and any(line.startswith("REFUSED: GitHub answered ") and "no comment of this request is on the issue" in line for line in done.stdout.split("\n"))
            print("\nSTOPPED: this step was expected to end with status %d and to say: %s" % (expect, words))
            print("It ended with status %d%s. Nothing more is run." % (done.returncode, "" if said else ", and did not say that (or said something it should not)"))
            if refused_write:
                print("GITHUB REFUSED THE FIRST WRITE, the comment, and the tool read the issue afterwards and found no comment of this request and the state as it was.")
                print("LOOK AT THE ISSUE in your browser all the same, and tell the assistant what the line beginning REFUSED says. Do not run this again until then.")
                self.stop("STOPPED at step %d. GitHub refused the first write, and the issue was read back unchanged." % self.number)
            elif self.wrote and command != "confirm":
                print("THIS STEP CANNOT WRITE. %s" % ("A change was confirmed earlier in this sequence: LOOK AT THE ISSUE, and tell the assistant what it shows." if self.changed else
                                                     "Each earlier step that could write ended refused, as expected, so no write was sent by this sequence."))
                print("Tell the assistant which step stopped and what it says.%s" % ("" if self.changed else " This sequence can be run again once the cause is put right."))
                self.stop("STOPPED at step %d, which cannot write. %s" % (self.number, "A change had been confirmed earlier in the sequence." if self.changed else "Every earlier step that could write had ended refused. No write was sent."))
            elif self.wrote:
                if done.returncode == 1 and any(line.startswith("REFUSED: ") for line in done.stdout.split("\n")):
                    print("The step itself says it was REFUSED and that nothing was written. Because it was run with the command that can write, this is still treated as below.")
                print("A COMMAND THAT CAN WRITE HAS BEEN RUN IN THIS SEQUENCE, SO A WRITE MAY HAVE BEEN SENT. Look at the issue in your browser.")
                print("DO NOT CHANGE ANYTHING BACK, and do not run this again. Tell the assistant which step stopped and what the issue shows.")
                self.stop("STOPPED at step %d. A command that can write had been run by then, so a write may have been sent." % self.number)
            else:
                print("No write was sent by this sequence. Tell the assistant which step stopped. It can be run again once the cause is put right.")
                self.stop("STOPPED at step %d. No command that can write had been run." % self.number)
            self.say_if_closed()
            sys.exit(1)
        return done.stdout

    changed = reopened = False

    def say_if_closed(self):
        if self.changed and not self.reopened:
            print("\nTHE ISSUE WAS CLOSED BY THIS SEQUENCE AND HAS NOT BEEN REOPENED BY IT. It is still closed unless someone has reopened it. Leave it as it is, and tell the assistant.")

    def stop(self, last):
        """Saves the record of the steps: each one's command, time and exit status. No output of the tool is in it."""
        head = ["The steps of the real run, in order" if not self.rehearse else "A rehearsal against the made-up GitHub",
                "github-close-reopen, attempt github-attempt-013. Written by scripts/live_run.py as it ran. The output of each step is in its own file, logs/live-NN-*.txt.",
                "$REQUESTS and $STATE are under local-data/github-close-reopen, and $ALLOWLISTS is local-data/github-add-comment: Git ignores both, and their files hold the repository's owner.",
                "$MADE is a temporary folder for requests this script makes. No token is in a command: it comes from the environment."]
        with open(os.path.join(self.logs, "live-run-summary.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(head + self.summary + ["", last]) + "\n")

    def began_writing(self):
        """True if an earlier run of this sequence left a record of a write that GitHub did not plainly refuse."""
        folder = os.path.join(self.state, "written")
        if not os.path.isdir(folder):
            return False
        for name in os.listdir(folder):
            try:
                with open(os.path.join(folder, name), encoding="utf-8") as f:
                    status = json.load(f).get("status")
            except (OSError, ValueError, AttributeError):
                return True
            if not (isinstance(status, str) and status.startswith("GitHub refused it (")):
                return True
        return False

    def made(self, folder, name, whole):
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(whole, f, indent=2)
            f.write("\n")
        return path

    def ask(self, prompt, rehearsed=""):
        if self.rehearse:
            print(prompt + rehearsed + "    (answered by the rehearsal)")
            return rehearsed
        try:
            return input(prompt).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("")
            return ""

    def read_fingerprint(self, text, what):
        """Shows what is about to be written, asks for the fingerprint, and returns it only if it is that preview's."""
        found = re.findall(FINGERPRINT, text)
        if len(found) != 1:
            print("\nSTOPPED: the preview issued no fingerprint, so there is nothing to confirm. Nothing was written by this step. Tell the assistant what it says.")
            self.stop("STOPPED: the preview of the %s issued no fingerprint." % what)
            return None
        shown_at = time.time()
        print("\n" + "=" * 78)
        print("The next steps include ONE REAL WRITE: the %s shown in the preview just above, with the comment shown there." % what)
        print("If the preview is right, type its fingerprint and press Return. To stop with nothing more written, just press Return.")
        print("You have %d minutes." % READING_MINUTES)
        typed = self.ask("Fingerprint: ", found[0])
        took = int(time.time() - shown_at)
        self.summary += ["", "The person at the terminal was shown the preview of step %d and asked for its fingerprint. Typed, %d seconds after it was shown: %s%s" % (
            self.number, took, "the fingerprint of that preview, %s" % found[0] if typed == found[0] else "nothing" if not typed else "something else", " (answered by the rehearsal, not by a person)" if self.rehearse else "")]
        if typed != found[0] or took > READING_MINUTES * 60:
            print("\nSTOPPED: %s. Nothing more was written.%s" % ("more than %d minutes passed" % READING_MINUTES if typed == found[0] else "nothing was typed" if not typed else "what was typed is not this preview's fingerprint",
                                                               " THE ISSUE IS STILL CLOSED: tell the assistant, or reopen it by hand." if self.changed else " This sequence can be run again."))
            self.stop("STOPPED: the fingerprint of the %s's preview was not typed in time.%s" % (what, " The issue had been closed and was not reopened." if self.changed else " Nothing was written."))
            return None
        return typed

    def main(self):
        try:
            with open(self.allowlist, encoding="utf-8") as f:
                repositories = json.load(f)["sandbox_repositories"]
            if len(repositories) != 1 or not isinstance(repositories[0], str):
                raise ValueError("not one repository")
        except (OSError, ValueError, KeyError, TypeError):
            print("STOPPED: the allowlist is not there, cannot be read, or does not list exactly one repository. Nothing was run. It is:\n  %s" % os.path.relpath(self.allowlist, REPO))
            return 1
        repository = repositories[0]
        self.summary += ["", "The tool that was run: skills/github-close-reopen/state.py, sha256 %s." % self.tool_sha]
        if not self.rehearse:
            for folder in (os.path.join("local-data", "github-close-reopen", "x"), os.path.join("local-data", "github-add-comment", "allowlist.json")):
                ignored = subprocess.run(["git", "-C", REPO, "check-ignore", "-q", folder]).returncode == 0
                self.summary += ["Before anything else, Git was asked whether it ignores %s: %s" % (os.path.dirname(folder) if folder.endswith("x") else folder, "yes" if ignored else "NO")]
                if not ignored:
                    print("STOPPED: Git does not ignore %s, which holds the repository's owner. Nothing was run. Tell the assistant." % folder)
                    return 1
        for path, head in ((self.result, RESULT_HEAD), (self.result2, RESULT_HEAD), (self.audit, "# Audit log: issues closed and reopened\n")):
            if not os.path.isdir(os.path.dirname(path)) or os.path.islink(path):
                print("STOPPED: the folder for a record is not there. Nothing was run. Tell the assistant.")
                return 1
            if os.path.exists(path):
                print("STOPPED: a record of an earlier run is already at %s. Nothing was run. Tell the assistant: it is not written over." % os.path.relpath(path, PARTICIPANT))
                return 1
        if self.began_writing():
            print("STOPPED: an earlier run of this sequence already began writing. Nothing was run. DO NOT CHANGE ANYTHING BACK. Tell the assistant.")
            return 1
        print("This closes ONE ISSUE of your sandbox repository as \"not planned\" and then reopens it. The issue gets two new comments, and ends open.")
        typed = self.ask("The number of an OPEN issue in your sandbox repository that you are happy to see closed and reopened: ", "2")
        if not typed.isdigit() or not 1 <= int(typed) <= 999999999:
            print("STOPPED: that is not an issue's number. Nothing was run.")
            return 1
        issue = int(typed)
        self.summary += ["", "The person at the terminal gave the issue's number: %d%s." % (issue, " (answered by the rehearsal, not by a person)" if self.rehearse else "")]
        close = {"repository": repository, "issue": issue, "action": "close", "reason": "not planned", "note": CLOSE_NOTE, "duplicate_of": None}
        reopen = dict(close, action="reopen", reason="closed in error", note=REOPEN_NOTE)
        os.makedirs(self.state, exist_ok=True)
        close_file, reopen_file = self.made(self.made_in, "close-request.json", close), self.made(self.made_in, "reopen-request.json", reopen)
        made = tempfile.mkdtemp(prefix="gtq-made-")       # requests made here, in no file of the repository. Each has its own name, so that none can be confirmed as another
        try:
            self.step("refused-no-reason", "preview a close with no reason. Expected: refused, before GitHub is asked anything", "preview", expect=1, words="REFUSED: NO REASON IS GIVEN.",
                      contains="A state is a claim", request=self.made(made, "no-reason.json", dict(close, reason=None)))
            self.step("refused-bad-reason", "preview a close with the reason \"stale\", which is not on the list. Expected: refused", "preview", expect=1,
                      words="REFUSED: THE REASON \"stale\" IS NOT ONE OF THE REASONS TO CLOSE AN ISSUE.", request=self.made(made, "bad-reason.json", dict(close, reason="stale")))
            self.step("refused-duplicate-no-number", "preview a close as a duplicate that names no other issue. Expected: refused", "preview", expect=1,
                      words="REFUSED: A CLOSE AS A DUPLICATE NAMES THE OTHER ISSUE", request=self.made(made, "duplicate-no-number.json", dict(close, reason="duplicate", note=None)))
            self.step("refused-bulk", "preview a request that gives a list of issues. Expected: refused", "preview", expect=1, words="REFUSED: ONE REQUEST CHANGES ONE ISSUE", request=self.made(made, "bulk.json", [close, close]))
        finally:
            shutil.rmtree(made, ignore_errors=True)
        self.step("refused-allowlist", "preview with an allowlist that lists no repository. Expected: refused", "preview", expect=1, words="REFUSED: the repository ",
                  contains="is not on the sandbox allowlist", request=close_file, allowlist=self.empty)
        text = self.step("preview-close", "THE PREVIEW OF THE CLOSE. READ IT: the repository, the issue, its state now and the state asked, the reason, and the exact comment", "preview", expect=0,
                         words="PREVIEW. Nothing has been written.", show=True, request=close_file)
        first_snapshot = re.findall(SNAPSHOT % "after", text)
        code = self.read_fingerprint(text, "close")
        if code is None:
            return 1
        who = ["--confirmed-by", PERSON]
        self.wrote = True           # from here on the command that can write is run
        self.step("refused-missing", "confirm with no fingerprint. Expected: refused", "confirm", *who, expect=1, words="REFUSED: no confirmation was given. A confirmation names the fingerprint of the preview it approves", request=close_file)
        changed = tempfile.mkdtemp(prefix="gtq-changed-")      # a copy with the same file name, in a folder of its own. The real request is not touched
        try:
            self.step("refused-differs", "confirm a changed copy of the request, with another note. Expected: refused", "confirm", "--fingerprint", code, *who, expect=1,
                      words="REFUSED: the change is not the one that was previewed: the request is not the file the preview showed",
                      request=self.made(changed, "close-request.json", dict(close, note="A changed copy of the request, made by the run's script: it must be refused.")))
        finally:
            shutil.rmtree(changed, ignore_errors=True)
        self.step("refused-expired", "confirm with the test clock 16 minutes on. Expected: refused", "confirm", "--fingerprint", code, *who, "--pretend-minutes-later", "16", expect=1,
                  words="REFUSED: this preview is too old", request=close_file)
        self.step("refused-allowlist-confirm", "confirm with an allowlist that lists no repository. Expected: refused", "confirm", "--fingerprint", code, *who, expect=1,
                  words="REFUSED: worked out again against GitHub, the request can no longer be made as previewed: the repository ", contains="is not on the sandbox allowlist", request=close_file, allowlist=self.empty)
        time.sleep(1.1)             # a preview is named by its fingerprint, which covers the second it was made in
        text = self.step("unchanged-preview", "preview again, after the four refused confirmations. Expected: GitHub is as the first preview saw it", "preview", expect=0, words="PREVIEW. Nothing has been written.", request=close_file)
        second = re.findall(FINGERPRINT, text)
        same = len(first_snapshot) == 1 and re.findall(SNAPSHOT % "before", text) == first_snapshot and len(second) == 1 and second[0] != code
        self.summary.append("  The snapshot of the repository in this preview is %s. In the first preview it was %s. The same, so GitHub is as it was after the four refused confirmations: %s"
                            % (", ".join(re.findall(SNAPSHOT % "before", text)) or "not found", ", ".join(first_snapshot) or "not found", "yes" if same else "NO"))
        print("    The repository is as the first preview saw it, after the four refusals: %s" % ("yes" if same else "NO"))
        if not same:
            print("\nSTOPPED: the repository is not as the first preview saw it. The four steps before this one should each have been refused, and each said it was.")
            print("Someone may have changed it, or a write may have been sent. Look at the issue in your browser. DO NOT CHANGE ANYTHING BACK. Tell the assistant what it shows.")
            self.stop("STOPPED: the repository changed before the close.")
            return 1
        self.step("confirm-close", "THE REAL WRITE: CONFIRM THE CLOSE. Expected: the comment, the state, the read-back and the audit log entry", "confirm", "--fingerprint", code, *who, "--result", self.result,
                  expect=0, words="ALL DONE: the issue is closed, with the reason \"not_planned\"", show=True, request=close_file)
        self.changed = True
        self.step("rerun-confirm", "confirm again with the same fingerprint. Expected: already written, nothing is sent", "confirm", "--fingerprint", code, *who, expect=0,
                  words="NOTHING WAS SENT: no duplicate, repeated or conflicting change was made. The issue still has that state.", show=True, request=close_file)
        self.step("rerun-preview", "preview the same request again. Expected: nothing to change", "preview", expect=0, words="NOTHING TO CHANGE. Nothing has been written.", absent="Fingerprint of this preview:", request=close_file)
        self.step("stale-confirm", "confirm the preview that was made BEFORE the close. Expected: refused, the issue's state has changed since", "confirm", "--fingerprint", second[0], *who, expect=1,
                  words="REFUSED: the change is not the one that was previewed: THE ISSUE'S STATE HAS CHANGED AT GITHUB SINCE THE PREVIEW", request=close_file)
        time.sleep(1.1)
        text = self.step("preview-reopen", "THE PREVIEW OF THE REOPEN. READ IT", "preview", expect=0, words="PREVIEW. Nothing has been written.", show=True, request=reopen_file)
        code = self.read_fingerprint(text, "reopen")
        if code is None:
            return 1
        self.step("confirm-reopen", "THE REAL WRITE: CONFIRM THE REOPEN. Expected: the comment, the state, the read-back and the audit log entry", "confirm", "--fingerprint", code, *who, "--result", self.result2,
                  expect=0, words="ALL DONE: the issue is open, with the reason \"reopened\"", show=True, request=reopen_file)
        self.reopened = True
        self.step("audit-check", "check the audit log. Expected: two entries, each as it was written", "audit", expect=0, words="RESULT: each entry is as it was written", show=True)
        for path in (self.result, self.result2, self.audit):
            try:
                with open(path, encoding="utf-8") as f:
                    kept = f.read().startswith((RESULT_HEAD, "# Audit log: issues closed and reopened\n"))
            except OSError:
                kept = False
            if not kept:
                print("\nSTOPPED: the issue was changed, and a record was not saved where it should be. DO NOT CHANGE ANYTHING BACK. Tell the assistant.")
                self.stop("STOPPED: the issue was changed and a record was not saved.")
                return 1
        print("\nONE THING ONLY YOU CAN CHECK. Open issue %d of your sandbox repository in your browser." % issue)
        seen = self.ask("Is it OPEN, and does it end with two new comments: \"Closed as not planned. ...\" and then \"Reopened: it was closed in error. ...\"? Type yes or no: ", "yes")
        self.summary += ["", "The person at the terminal was asked to look at the issue in their browser: is it open, with the two new comments? Answered: %s%s"
                         % (seen if seen in ("yes", "no") else "something other than yes or no", " (answered by the rehearsal, not by a person)" if self.rehearse else "")]
        if seen != "yes":
            self.stop("NOT DONE. Both changes were sent and every step ended as expected, but the person looking at the issue did not answer yes.")
            print("\nNOT DONE. Every step ended as expected, but you did not answer yes. DO NOT CHANGE ANYTHING BACK. Tell the assistant what you see on the issue.")
            return 1
        self.stop("DONE. The issue was closed once and reopened once. Every step ended as expected, and the person looking at the issue answered yes.")
        print("\nDONE. The issue was closed once and reopened once. Every step ended as expected.")
        return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="The runs against the real GitHub sandbox repository, for the quest github-close-reopen.", allow_abbrev=False)
    parser.add_argument("--rehearse", action="store_true", help="run against the made-up GitHub, in a temporary folder")
    parser.add_argument("--keep-logs", metavar="DIR", help="with --rehearse: copy the rehearsal's logs and records here")
    given = parser.parse_args()          # a word it does not know stops here, with nothing run
    if given.keep_logs and not given.rehearse:
        parser.error("--keep-logs is for a rehearsal")
    sequence = Sequence(given.rehearse)
    try:
        sys.exit(sequence.main())
    except KeyboardInterrupt:
        print("\n\nSTOPPED BY CTRL-C, at or after step %d. %s" % (sequence.number, "A command that can write had been run by then: LOOK AT THE ISSUE in your browser, and tell the assistant what it shows. DO NOT CHANGE ANYTHING BACK."
                                                               if sequence.wrote else "No command that can write had been run. Nothing was written. This sequence can be run again."))
        sequence.say_if_closed()
        sequence.stop("STOPPED BY CTRL-C at or after step %d. %s" % (sequence.number, "A command that can write had been run by then." if sequence.wrote else "No command that can write had been run."))
        sys.exit(1)
    finally:
        if sequence.rehearse and given.keep_logs:          # kept whether the rehearsal finished or stopped
            shutil.copytree(sequence.logs, given.keep_logs, dirs_exist_ok=True)
            for path in (sequence.audit, sequence.result, sequence.result2):
                if os.path.exists(path):
                    shutil.copy(path, os.path.join(given.keep_logs, os.path.basename(path)))
        if sequence.rehearse:
            shutil.rmtree(sequence.temp, ignore_errors=True)
