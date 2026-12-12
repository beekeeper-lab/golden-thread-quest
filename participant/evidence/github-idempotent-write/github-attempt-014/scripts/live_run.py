#!/usr/bin/env python3
"""The runs against the REAL GitHub sandbox repository, in order, for the quest github-idempotent-write. A PERSON runs
this, in their own terminal, with GITHUB_TOKEN set there. The AI assistant does not run it.

    python3 live_run.py

It MAKES ONE NEW ISSUE in the sandbox repository, in three steps (the issue, two labels, one comment), and it
INTERRUPTS ITSELF ON PURPOSE after the first step, then resumes. The issue stays in the repository afterwards.

The repository is read from local-data/github-add-comment/allowlist.json, which you made for an earlier quest and
which Git ignores. This script writes the request into local-data/github-idempotent-write/, which Git ignores too.
It never prints the repository's owner into a saved file.

The two labels are "documentation" and "enhancement", which GitHub gives every new repository. If yours does not have
them, the script asks you for two that it has.

Only the two steps called CONFIRM write to GitHub, and each only after you type the fingerprint of the preview you
have read.

    preview with an allowlist that lists no repository       refused, before GitHub is asked anything
    preview a request that gives a list                      refused
    preview a request with a label the repository lacks      refused: this tool never makes a label
    PREVIEW THE WHOLE WRITE                                  shown to you: one issue, two labels, one comment. Read it
        ... you type its fingerprint, or press Return to stop with nothing written ...
    confirm with no fingerprint                              refused
    confirm a changed copy of the request                    refused. The real request file is not touched
    confirm with the test clock 16 minutes on                refused
    confirm with an allowlist that lists no repository       refused
    preview again                                            its snapshot of the repository must be the first one's
    CONFIRM, STOPPED ON PURPOSE AFTER THE ISSUE IS MADE      the interruption: the issue is there, with no labels, no comment
    confirm the unused preview made before the issue         refused: the steps are not as that preview showed
    PREVIEW AGAIN: THE RESUME                                shown to you. It must find the issue by its key: ALREADY THERE
        ... you type its fingerprint. IF YOU STOP HERE THE ISSUE STAYS WITHOUT LABELS AND COMMENT ...
    CONFIRM THE RESUME                                       only the labels and the comment are sent
    confirm again with the same fingerprint                  already written: nothing is sent
    preview the same request again                           nothing to do, and no fingerprint
    confirm the first fingerprint again                      refused: it has been used

A step that is expected to be refused is run with the command it names. If a confirm step that should be refused
does not end as expected, the sequence stops with the words A WRITE MAY HAVE BEEN SENT. A preview cannot write.

DO NOT PRESS CTRL-C once you have typed a fingerprint. If you do, the script says what it knows and saves its record.

A step passes only if it ends with the status expected AND a line of its output begins with the words expected.

Each step's output is saved under logs/ as live-NN-*.txt. The repository's owner and your account are shown to you on
screen and are NOT in the saved copies. The title, the text and the comment are fixed words of this script. They ARE
saved, and are published on the issue.

At the end you are asked one thing only you can see: what the repository shows in your browser.

--rehearse runs the same sequence against the made-up GitHub in a temporary folder, saving nothing in the repository.

--carry-on WAS ADDED AFTER THE REAL RUN STOPPED AT STEP 11. On the real GitHub, two seconds after the issue was made,
the list of issues did not yet show it. The tool refused the old preview with the words GITHUB'S ANSWERS DO NOT
AGREE, and wrote nothing. This script expected another refusal's words, and stopped. --carry-on runs the steps after
that one (the resume and the rerun), with the state folder as the first part left it, and adds them to the same
record. It does not run steps 1 to 11 again, and it does not change what was saved of them.
--as-it-happened (with --rehearse) makes the made-up GitHub's list leave the new issue out at step 11, so that a rehearsal
stops there as the real run did. --in DIR (with --rehearse) keeps the rehearsal's folder, for --carry-on.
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
SKILL = os.path.join(PARTICIPANT, "skills", "github-idempotent-write")
TOOL = os.path.join(SKILL, "write.py")
CONTEXT = os.path.join(PARTICIPANT, "context", "github")
PERSON = "the participant"
READING_MINUTES = 10
KEY = "gtq-idempotent-write-1"
TITLE = "A test issue for the idempotent-write quest"
BODY = "Made by a quest about writes that can be interrupted and resumed.\nNothing here needs doing. It is safe to close."
COMMENT = "A test comment, posted as the third step of the same write."
LABELS = ["documentation", "enhancement"]
TELLING = ("REFUSED", "NOTHING TO DO", "A PERSON NEEDS", "IT IS NOT KNOWN", "ALREADY WRITTEN", "NOTHING WAS SENT", "STOPPED", "ALL DONE")
SNAPSHOT = r"(?m)^Snapshot of the repository, as GitHub returned it, %s the preview: +([0-9a-f]{16})$"
FINGERPRINT = r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$"
RESULT_HEAD = "# Result record: one GitHub issue made in steps\n"
STALE = ("REFUSED: the change is not the one that was previewed: THE STEPS ARE NOT AS THE PREVIEW SHOWED.",
         "REFUSED: worked out again against GitHub, the request can no longer be made as previewed: GITHUB'S ANSWERS DO NOT AGREE")


class Sequence:
    def __init__(self, rehearse, folder=None, as_it_happened=False):
        self.rehearse, self.number, self.wrote, self.summary, self.as_it_happened = rehearse, 0, False, [], as_it_happened
        if rehearse:
            self.temp = folder or tempfile.mkdtemp(prefix="gtq-rehearsal-")
            self.source, self.state, self.logs, self.made_in = "fake", os.path.join(self.temp, "state"), os.path.join(self.temp, "logs"), os.path.join(self.temp, "requests")
            os.makedirs(self.logs, exist_ok=True)
            self.allowlist, self.empty = os.path.join(SKILL, "fixtures", "fake-allowlist.json"), os.path.join(SKILL, "fixtures", "empty-allowlist.json")
            self.result = os.path.join(self.temp, "idempotent-write.md")
        else:
            local = os.path.join(REPO, "local-data", "github-idempotent-write")
            self.source, self.state, self.logs, self.made_in = "live", os.path.join(local, "state"), os.path.join(ATTEMPT, "logs"), local
            self.allowlist, self.empty = os.path.join(REPO, "local-data", "github-add-comment", "allowlist.json"), os.path.join(CONTEXT, "comment", "empty-allowlist.json")
            self.result = os.path.join(CONTEXT, "results", "idempotent-write.md")
        with open(TOOL, "rb") as f:
            self.tool_sha = hashlib.sha256(f.read()).hexdigest()

    def step(self, name, what, command, *extra, expect, words, show=False, request=None, allowlist=None, absent=None, contains=None, may_fail=False):
        """Runs one command, saves its output, and stops the sequence if it did not end as expected."""
        self.number += 1
        log = os.path.join(self.logs, "live-%02d-%s.txt" % (self.number, name))
        if os.path.isfile(log) and not os.path.islink(log):
            os.remove(log)                  # an earlier run's copy, so that a file found afterwards is this run's
        args = [sys.executable, "-B", TOOL, command, "--log", log]
        if command in ("preview", "confirm"):
            args += ["--source", self.source, "--state", self.state, "--request", request, "--allowlist", allowlist or self.allowlist]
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
                         "  at %s. Exit status: %d. Expected: %d, and a line beginning: %s%s" % (datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"), done.returncode, expect, words if isinstance(words, str) else " OR ".join(words),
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
        if not good and may_fail:
            self.number -= 1
            del self.summary[-5 - (1 if done.stderr.strip() else 0):]
            return None
        if not good:
            refused_write = name in ("interrupted", "resume") and done.returncode == 1 and any(line.startswith("REFUSED: GitHub answered ") and "no issue carries the key" in line for line in done.stdout.split("\n"))
            print("\nSTOPPED: this step was expected to end with status %d and to say: %s" % (expect, words if isinstance(words, str) else " OR ".join(words)))
            print("It ended with status %d%s. Nothing more is run." % (done.returncode, "" if said else ", and did not say that (or said something it should not)"))
            if refused_write:
                print("GITHUB REFUSED THE REQUEST TO MAKE THE ISSUE, and the tool read the repository afterwards and found no issue with the key.")
                print("LOOK AT THE REPOSITORY'S ISSUES in your browser all the same, and tell the assistant what the line beginning REFUSED says. Do not run this again until then.")
                self.stop("STOPPED at step %d. GitHub refused the request to make the issue, and no issue with the key was found afterwards." % self.number)
            elif self.wrote and command != "confirm":
                print("THIS STEP CANNOT WRITE. %s" % ("An issue was made earlier in this sequence: LOOK AT THE REPOSITORY'S ISSUES, and tell the assistant what they show." if self.changed else
                                                     "Each earlier step that could write ended refused, as expected, so no write was sent by this sequence."))
                print("Tell the assistant which step stopped and what it says.%s" % ("" if self.changed else " This sequence can be run again once the cause is put right."))
                self.stop("STOPPED at step %d, which cannot write. %s" % (self.number, "An issue had been made earlier in the sequence." if self.changed else "Every earlier step that could write had ended refused. No write was sent."))
            elif self.wrote:
                if done.returncode == 1 and any(line.startswith("REFUSED: ") for line in done.stdout.split("\n")):
                    print("The step itself says it was REFUSED and that nothing was written. Because it was run with the command that can write, this is still treated as below.")
                print("A COMMAND THAT CAN WRITE HAS BEEN RUN IN THIS SEQUENCE, SO A WRITE MAY HAVE BEEN SENT. Look at the repository's issues in your browser.")
                print("DO NOT CHANGE ANYTHING, and do not run this again. Tell the assistant which step stopped and what the issue shows.")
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
            print("\nAN ISSUE WAS MADE BY THIS SEQUENCE AND MAY NOT BE COMPLETE: its labels or its comment may be missing. Leave it as it is, and tell the assistant. Previewing the same request finds it by its key.")

    def stop(self, last):
        """Saves the record of the steps: each one's command, time and exit status. No output of the tool is in it."""
        head = ["The steps of the real run, in order" if not self.rehearse else "A rehearsal against the made-up GitHub",
                "github-idempotent-write, attempt github-attempt-014. Written by scripts/live_run.py as it ran. The output of each step is in its own file, logs/live-NN-*.txt.",
                "$REQUESTS and $STATE are under local-data/github-idempotent-write, and $ALLOWLISTS is local-data/github-add-comment: Git ignores both, and their files hold the repository's owner.",
                "$MADE is a temporary folder for requests this script makes. No token is in a command: it comes from the environment."]
        with open(os.path.join(self.logs, "live-run-summary.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(head + self.summary + ["", last]) + "\n")

    def began_writing(self):
        """True if an earlier run of this sequence left a record of a write that GitHub did not plainly refuse."""
        folder = os.path.join(self.state, "runs")
        if not os.path.isdir(folder):
            return False
        for name in os.listdir(folder):
            try:
                with open(os.path.join(folder, name), encoding="utf-8") as f:
                    sent = json.load(f).get("sent")
            except (OSError, ValueError, AttributeError):
                return True
            if sent is not False:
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
        print("The next steps include A REAL WRITE: %s, as the preview just above shows it." % what)
        print("If the preview is right, type its fingerprint and press Return. To stop with nothing more written, just press Return.")
        print("You have %d minutes." % READING_MINUTES)
        typed = self.ask("Fingerprint: ", found[0])
        took = int(time.time() - shown_at)
        self.summary += ["", "The person at the terminal was shown the preview of step %d and asked for its fingerprint. Typed, %d seconds after it was shown: %s%s" % (
            self.number, took, "the fingerprint of that preview, %s" % found[0] if typed == found[0] else "nothing" if not typed else "something else", " (answered by the rehearsal, not by a person)" if self.rehearse else "")]
        if typed != found[0] or took > READING_MINUTES * 60:
            print("\nSTOPPED: %s. Nothing more was written.%s" % ("more than %d minutes passed" % READING_MINUTES if typed == found[0] else "nothing was typed" if not typed else "what was typed is not this preview's fingerprint",
                                                               " THE ISSUE IS MADE, WITHOUT ITS LABELS AND COMMENT: tell the assistant." if self.changed else " This sequence can be run again."))
            self.stop("STOPPED: the fingerprint of the preview was not typed in time. It was the preview of: %s.%s" % (what, " The issue had been made and was not completed." if self.changed else " Nothing was written."))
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
        self.summary += ["", "The tool that was run: skills/github-idempotent-write/write.py, sha256 %s." % self.tool_sha]
        if not self.rehearse:
            for folder in (os.path.join("local-data", "github-idempotent-write", "x"), os.path.join("local-data", "github-add-comment", "allowlist.json")):
                ignored = subprocess.run(["git", "-C", REPO, "check-ignore", "-q", folder]).returncode == 0
                self.summary += ["Before anything else, Git was asked whether it ignores %s: %s" % (os.path.dirname(folder) if folder.endswith("x") else folder, "yes" if ignored else "NO")]
                if not ignored:
                    print("STOPPED: Git does not ignore %s, which holds the repository's owner. Nothing was run. Tell the assistant." % folder)
                    return 1
        if not os.path.isdir(os.path.dirname(self.result)) or os.path.islink(self.result):
            print("STOPPED: the folder for the result record is not there. Nothing was run. Tell the assistant.")
            return 1
        if os.path.exists(self.result) or self.began_writing():
            print("STOPPED: an earlier run of this sequence sent a write, or a result record is already there. Nothing was run. DO NOT CHANGE ANYTHING. Tell the assistant.")
            return 1
        print("This makes ONE NEW ISSUE in your sandbox repository, with two labels and one comment. It stops itself on purpose after the issue is made, then resumes. The issue stays.")
        labels = list(LABELS)
        os.makedirs(self.state, exist_ok=True)
        made = tempfile.mkdtemp(prefix="gtq-made-")       # requests made here, in no file of the repository
        try:
            self.step("refused-allowlist", "preview with an allowlist that lists no repository. Expected: refused, before GitHub is asked anything", "preview", expect=1, words="REFUSED: the repository ",
                      contains="is not on the sandbox allowlist", request=self.made(made, "write-request.json", self.request(repository, labels)), allowlist=self.empty)
            self.step("refused-bulk", "preview a request that gives a list. Expected: refused", "preview", expect=1, words="REFUSED: ONE REQUEST MAKES ONE ISSUE",
                      request=self.made(made, "bulk.json", [self.request(repository, labels), self.request(repository, labels)]))
            self.step("refused-no-such-label", "preview a request with a label the repository does not have. Expected: refused: this tool never makes a label", "preview", expect=1,
                      words="REFUSED: THE LABEL \"gtq-no-such-label\" IS NOT IN THE REPOSITORY", request=self.made(made, "no-such-label.json", self.request(repository, ["gtq-no-such-label"])))
        finally:
            shutil.rmtree(made, ignore_errors=True)
        request_file = self.made(self.made_in, "write-request.json", self.request(repository, labels))
        text = self.step("preview", "THE PREVIEW OF THE WHOLE WRITE. READ IT: the repository, the title, the text, the two labels and the comment", "preview", expect=0,
                         words="PREVIEW. Nothing has been written.", show=True, request=request_file, may_fail=True)
        if text is None:
            print("\nThe preview was not offered. If it says a label is NOT IN THE REPOSITORY, your sandbox does not have \"documentation\" and \"enhancement\".")
            typed = self.ask("Type the names of two labels your sandbox repository has, with a comma between them (or press Return to stop): ")
            names = [name.strip() for name in typed.split(",")]
            if len(names) != 2 or not all(names) or names[0] == names[1]:
                print("STOPPED: two different names were not given. Nothing was written. This sequence can be run again.")
                self.stop("STOPPED: the first preview was refused, and two other labels were not given. Nothing was written.")
                return 1
            labels = names
            self.summary += ["", "The first preview was refused. The person at the terminal gave two other labels of the repository, and the preview was made again with those."]
            request_file = self.made(self.made_in, "write-request.json", self.request(repository, labels))
            text = self.step("preview", "THE PREVIEW OF THE WHOLE WRITE, with the labels you gave. READ IT", "preview", expect=0, words="PREVIEW. Nothing has been written.", show=True, request=request_file)
        first_snapshot = re.findall(SNAPSHOT % "after", text)
        whole = all(words in text for words in ("  1. THE ISSUE      TO DO.", "  2. THE LABELS     TO DO:", "  3. THE COMMENT    TO DO.", "  Issues that carry this key: none."))
        self.summary.append("  This preview shows all three steps as TO DO, and no issue carrying the key: %s" % ("yes" if whole else "NO"))
        if not whole:
            print("\nSTOPPED: the preview does not show all three steps as TO DO. Something with this key is already in the repository. Nothing was written. Tell the assistant.")
            self.stop("STOPPED: the first preview did not show three steps to do. Nothing was written.")
            return 1
        code = self.read_fingerprint(text, "one new issue, as the first of three steps. The run then stops on purpose, before the labels and the comment")
        if code is None:
            return 1
        who = ["--confirmed-by", PERSON]
        self.wrote = True           # from here on the command that can write is run
        self.step("refused-missing", "confirm with no fingerprint. Expected: refused", "confirm", *who, expect=1, words="REFUSED: no confirmation was given. A confirmation names the fingerprint of the preview it approves", request=request_file)
        changed = tempfile.mkdtemp(prefix="gtq-changed-")      # a copy with the same file name, in a folder of its own. The real request is not touched
        try:
            self.step("refused-differs", "confirm a changed copy of the request, with another comment. Expected: refused", "confirm", "--fingerprint", code, *who, expect=1,
                      words="REFUSED: the change is not the one that was previewed: the request is not the file the preview showed",
                      request=self.made(changed, "write-request.json", dict(self.request(repository, labels), comment="A changed copy of the request, made by the run's script: it must be refused.")))
        finally:
            shutil.rmtree(changed, ignore_errors=True)
        self.step("refused-expired", "confirm with the test clock 16 minutes on. Expected: refused", "confirm", "--fingerprint", code, *who, "--pretend-minutes-later", "16", expect=1,
                  words="REFUSED: this preview is too old", request=request_file)
        self.step("refused-allowlist-confirm", "confirm with an allowlist that lists no repository. Expected: refused", "confirm", "--fingerprint", code, *who, expect=1,
                  words="REFUSED: worked out again against GitHub, the request can no longer be made as previewed: the repository ", contains="is not on the sandbox allowlist", request=request_file, allowlist=self.empty)
        time.sleep(1.1)             # a preview is named by its fingerprint, which covers the second it was made in
        text = self.step("unchanged-preview", "preview again, after the four refused confirmations. Expected: GitHub is as the first preview saw it", "preview", expect=0, words="PREVIEW. Nothing has been written.", request=request_file)
        second = re.findall(FINGERPRINT, text)
        same = len(first_snapshot) == 1 and re.findall(SNAPSHOT % "before", text) == first_snapshot and len(second) == 1 and second[0] != code
        self.summary.append("  The snapshot of the repository in this preview is %s. In the first preview it was %s. The same, so GitHub is as it was after the four refused confirmations: %s"
                            % (", ".join(re.findall(SNAPSHOT % "before", text)) or "not found", ", ".join(first_snapshot) or "not found", "yes" if same else "NO"))
        print("    The repository is as the first preview saw it, after the four refusals: %s" % ("yes" if same else "NO"))
        if not same:
            print("\nSTOPPED: the repository is not as the first preview saw it. The four steps before this one should each have been refused, and each said it was.")
            print("Someone may have changed it, or a write may have been sent. Look at the repository's issues in your browser. DO NOT CHANGE ANYTHING. Tell the assistant what they show.")
            self.stop("STOPPED: the repository changed before the write.")
            return 1
        if self.as_it_happened:             # the made-up GitHub's list leaves the new issue out of its next two readings: the interrupted run's own, and step 11's. The real list did the second
            subprocess.run([sys.executable, "-B", os.path.join(SKILL, "fake_github.py"), "set", "--state", self.state, "--list-lag", "2"], capture_output=True, check=True)
        text = self.step("interrupted", "THE REAL WRITE, STOPPED ON PURPOSE AFTER THE ISSUE IS MADE. Expected: one issue, no labels, no comment", "confirm", "--fingerprint", code, *who, "--stop-after", "issue",
                         expect=4, words="STOPPED ON PURPOSE after step 1 of 3 (the issue), by --stop-after.", show=True, request=request_file)
        self.changed = True
        number = re.findall(r"(?m)^  Issue #([0-9]+) carries the key %s\. Preview the same request again" % re.escape(KEY), text)
        self.step("stale-confirm", "confirm the unused preview that was made BEFORE the issue. Expected: refused: the steps are not as that preview showed", "confirm", "--fingerprint", second[0], *who, expect=1,
                  words="REFUSED: the change is not the one that was previewed: THE STEPS ARE NOT AS THE PREVIEW SHOWED." if self.as_it_happened else STALE, request=request_file)
        return self.rest(request_file, code, number)

    def carry_on(self):
        """The steps after step 11, for a sequence that stopped there. Reads what the first part saved, and changes none of it."""
        path = os.path.join(self.logs, "live-run-summary.txt")
        request_file = os.path.join(self.made_in, "write-request.json")
        try:
            with open(path, encoding="utf-8") as f:
                old = f.read().rstrip("\n").split("\n")
            with open(os.path.join(self.logs, "live-04-preview.txt"), encoding="utf-8") as f:
                codes = re.findall(FINGERPRINT, f.read())
            with open(os.path.join(self.logs, "live-10-interrupted.txt"), encoding="utf-8") as f:
                number = re.findall(r"(?m)^  Issue #([0-9]+) carries the key %s\. Preview the same request again" % re.escape(KEY), f.read())
            with open(os.path.join(self.logs, "live-11-stale-confirm.txt"), encoding="utf-8") as f:
                eleven = f.read()
        except OSError:
            print("STOPPED: what the first part of the run saved is not all there. Nothing was run. Tell the assistant.")
            return 1
        refused = [row for row in eleven.split("\n") if row.startswith("REFUSED: ")]
        fits = (old[-1].startswith("STOPPED at step 11. ") and len(codes) == 1 and len(number) == 1 and len(refused) == 1 and "GITHUB'S ANSWERS DO NOT AGREE" in refused[0]
                and "\nNothing has been written.\n" in eleven and "POST " not in eleven and os.path.isfile(request_file)
                and "The tool that was run: skills/github-idempotent-write/write.py, sha256 %s." % self.tool_sha in old and not os.path.exists(self.result)
                and not any(os.path.exists(os.path.join(self.logs, "live-%02d-%s.txt" % (n, name))) for n, name in ((12, "resume-preview"), (13, "resume"), (14, "rerun-confirm"), (15, "rerun-preview"), (16, "rerun-first"))))
        if not fits:
            print("STOPPED: this is for a run that stopped at step 11 with the refusal GITHUB'S ANSWERS DO NOT AGREE, made with the tool as it is now, and not yet carried on. That is not what the saved files show.")
            print("Nothing was run. DO NOT CHANGE ANYTHING. Tell the assistant.")
            return 1
        self.number, self.wrote, self.changed = 11, True, True
        self.summary = old[4:] + ["", "CARRIED ON at %s by a second run of this script, with --carry-on. Step 11 was refused, and sent no write, with other words than the script expected:"
                                  % datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
                                  "GITHUB'S ANSWERS DO NOT AGREE. The list of issues did not yet show the issue made two seconds before. The script was changed to carry on from here. Steps 1 to 11 were not run again.",
                                  "The tool was not changed: its sha256 is the one given above."]
        print("CARRYING ON after step 11. The issue #%s is in your sandbox, without labels and comment. Next: the preview of the resume." % number[0])
        return self.rest(request_file, codes[0], number)

    def rest(self, request_file, code, number):
        who = ["--confirmed-by", PERSON]
        time.sleep(1.1)
        text = self.step("resume-preview", "THE PREVIEW AGAIN: THE RESUME. READ IT. It must show the issue as ALREADY THERE, and the labels and the comment as TO DO", "preview", expect=0,
                         words="PREVIEW. Nothing has been written.", show=True, request=request_file)
        found = len(number) == 1 and "  1. THE ISSUE      ALREADY THERE: issue #%s " % number[0] in text and "  2. THE LABELS     TO DO:" in text and "  3. THE COMMENT    TO DO." in text \
            and "  Issues that carry this key: one, #%s." % number[0] in text
        self.summary.append("  This preview found the issue the interrupted run made, #%s, by its key, and shows it as ALREADY THERE, with the labels and the comment TO DO: %s" % (number[0] if number else "?", "yes" if found else "NO"))
        if not found:
            print("\nSTOPPED: the preview after the interruption does not show the issue as ALREADY THERE with the labels and the comment TO DO. Nothing more is sent.")
            print("DO NOT CHANGE ANYTHING. Tell the assistant what the preview above says.")
            self.stop("STOPPED: the resume was not offered as expected. The issue is made and not complete.")
            self.say_if_closed()
            return 1
        code2 = self.read_fingerprint(text, "the two labels and the one comment, on the issue that is already there. NO NEW ISSUE")
        if code2 is None:
            return 1
        self.step("resume", "THE REAL WRITE: THE RESUME. Expected: only the labels and the comment are sent, and everything reads back", "confirm", "--fingerprint", code2, *who, "--result", self.result,
                  expect=0, words="ALL DONE: issue #%s carries the key" % number[0], show=True, request=request_file)
        self.reopened = True
        self.step("rerun-confirm", "confirm again with the same fingerprint. Expected: already written, nothing is sent", "confirm", "--fingerprint", code2, *who, expect=0,
                  words="NOTHING WAS SENT: no duplicate, repeated or conflicting change was made. The write is still complete.", show=True, request=request_file)
        self.step("rerun-preview", "preview the same request again. Expected: nothing to do, and no fingerprint", "preview", expect=0, words="NOTHING TO DO. Nothing has been written.", absent="Fingerprint of this preview:", request=request_file)
        self.step("rerun-first", "confirm the FIRST fingerprint again, the one of the interrupted run. Expected: refused: it has been used", "confirm", "--fingerprint", code, *who, expect=1,
                  words="REFUSED: the preview %s has been used" % code, request=request_file)
        try:
            with open(self.result, encoding="utf-8") as f:
                kept = f.read().startswith(RESULT_HEAD)
        except OSError:
            kept = False
        if not kept:
            print("\nSTOPPED: the write was made, and the result record was not saved where it should be. DO NOT CHANGE ANYTHING. Tell the assistant.")
            self.stop("STOPPED: the write was made and the result record was not saved.")
            return 1
        print("\nONE THING ONLY YOU CAN CHECK. Open your sandbox repository's Issues in your browser, and look at the open issues.")
        seen = self.ask("Is there exactly ONE issue titled \"%s\", number %s, and does it have two labels and one comment? Type yes or no: " % (TITLE, number[0]), "yes")
        self.summary += ["", "The person at the terminal was asked to look at the repository's issues in their browser: is there exactly one issue with the title, with two labels and one comment? Answered: %s%s"
                         % (seen if seen in ("yes", "no") else "something other than yes or no", " (answered by the rehearsal, not by a person)" if self.rehearse else "")]
        if seen != "yes":
            self.stop("NOT DONE. The write was made and every step ended as expected, but the person looking at the repository did not answer yes.")
            print("\nNOT DONE. Every step ended as expected, but you did not answer yes. DO NOT CHANGE ANYTHING. Tell the assistant what you see.")
            return 1
        self.stop("DONE. One issue was made, in two runs with an interruption between them. Every step ended as expected, and the person looking at the repository answered yes.")
        print("\nDONE. One issue was made, in two runs with an interruption between them. Every step ended as expected.")
        return 0

    def request(self, repository, labels):
        return {"repository": repository, "key": KEY, "title": TITLE, "body": BODY, "labels": list(labels), "comment": COMMENT}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="The runs against the real GitHub sandbox repository, for the quest github-idempotent-write.", allow_abbrev=False)
    parser.add_argument("--rehearse", action="store_true", help="run against the made-up GitHub, in a temporary folder")
    parser.add_argument("--keep-logs", metavar="DIR", help="with --rehearse: copy the rehearsal's logs and records here")
    parser.add_argument("--carry-on", action="store_true", help="run the steps after step 11, for a sequence that stopped there")
    parser.add_argument("--as-it-happened", action="store_true", help="with --rehearse: the made-up list is behind at step 11, so the rehearsal stops there")
    parser.add_argument("--in", dest="folder", metavar="DIR", help="with --rehearse: make the rehearsal in this folder, and keep it")
    given = parser.parse_args()          # a word it does not know stops here, with nothing run
    if (given.keep_logs or given.as_it_happened or given.folder) and not given.rehearse:
        parser.error("--keep-logs, --as-it-happened and --in are for a rehearsal")
    if given.carry_on and given.rehearse and not given.folder:
        parser.error("a rehearsal is carried on in the folder it was made in: give --in DIR")
    if not given.rehearse and not os.environ.get("GITHUB_TOKEN"):          # only whether it is set. Its value is not looked at here
        print("STOPPED BEFORE ANYTHING WAS RUN: GITHUB_TOKEN is not set in this terminal. Nothing was asked of GitHub and no file was made. Set it, and run this again.")
        sys.exit(1)
    sequence = Sequence(given.rehearse, given.folder, given.as_it_happened)
    try:
        sys.exit(sequence.carry_on() if given.carry_on else sequence.main())
    except KeyboardInterrupt:
        print("\n\nSTOPPED BY CTRL-C, at or after step %d. %s" % (sequence.number, "A command that can write had been run by then: LOOK AT THE REPOSITORY'S ISSUES in your browser, and tell the assistant what they show. DO NOT CHANGE ANYTHING."
                                                               if sequence.wrote else "No command that can write had been run. Nothing was written. This sequence can be run again."))
        sequence.say_if_closed()
        sequence.stop("STOPPED BY CTRL-C at or after step %d. %s" % (sequence.number, "A command that can write had been run by then." if sequence.wrote else "No command that can write had been run."))
        sys.exit(1)
    finally:
        if sequence.rehearse and given.keep_logs:          # kept whether the rehearsal finished or stopped
            shutil.copytree(sequence.logs, given.keep_logs, dirs_exist_ok=True)
            if os.path.exists(sequence.result):
                shutil.copy(sequence.result, os.path.join(given.keep_logs, os.path.basename(sequence.result)))
        if sequence.rehearse and not given.folder:
            shutil.rmtree(sequence.temp, ignore_errors=True)
