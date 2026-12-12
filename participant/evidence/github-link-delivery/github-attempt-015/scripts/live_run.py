#!/usr/bin/env python3
"""The runs against the REAL GitHub sandbox repository, in order, for the quest github-link-delivery. A PERSON runs
this, in their own terminal, with GITHUB_TOKEN set there. The AI assistant does not run it.

    python3 live_run.py

It POSTS ONE COMMENT on issue 6 of the sandbox repository: the issue's delivery chain. Nothing else is written. The
comment stays on the issue afterwards.

The repository is read from local-data/github-add-comment/allowlist.json, which was made for an earlier quest and
which Git ignores. This script writes the chain file into local-data/github-link-delivery/, which Git ignores too.
It never prints the repository's owner into a saved file.

Only the step called CONFIRM writes to GitHub, and only after you type the fingerprint of the preview you have read.

    check the chain: issue 6, pull request 8                 whole: five links resolve
    check a chain with a CI run that is not there            the broken link is reported, with what it points to
    check a chain with an evidence file that is not there    the broken link is reported
    check a chain that names pull request 7                  CLOSED WITHOUT MERGING: reported as not delivery
    preview a chain that names pull request 7                refused: no comment is offered for it
    preview with an allowlist that lists no repository       refused, before GitHub is asked anything
    PREVIEW THE COMMENT                                      shown to you. Read it
        ... you type its fingerprint, or press Return to stop with nothing written ...
    confirm with no fingerprint                              refused
    confirm a changed copy of the chain file                 refused. The real chain file is not touched
    confirm with the test clock 16 minutes on                refused
    confirm with an allowlist that lists no repository       refused
    preview again                                            its snapshot of the repository must be the first one's
    CONFIRM                                                  THE REAL WRITE: one comment, read back
    confirm again with the same fingerprint                  already written: nothing is sent
    preview the same chain again                             nothing to do, and no fingerprint
    confirm the unused preview made before the write         refused
    check the chain again                                    the issue is read back: five cross-references found

If a confirm step that should be refused does not end as expected, the sequence stops with the words A WRITE MAY
HAVE BEEN SENT. A check or a preview cannot write.

DO NOT PRESS CTRL-C once you have typed the fingerprint.

A step passes only if it ends with the status expected AND a line of its output begins with the words expected.

Each step's output is saved under logs/ as live-NN-*.txt. The repository's owner and your account are shown to you on
screen and are NOT in the saved copies.

At the end you are asked one thing only you can see: what the issue shows in your browser.

--rehearse runs the same sequence against the made-up GitHub in a temporary folder, saving nothing in the repository.
Any other word on the command line stops the script before anything is run.
"""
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
SKILL = os.path.join(PARTICIPANT, "skills", "github-link-delivery")
TOOL = os.path.join(SKILL, "link.py")
CONTEXT = os.path.join(PARTICIPANT, "context", "github")
PERSON = "the participant"
READING_MINUTES = 10
ISSUE, PULL, UNMERGED, EVIDENCE = 6, 8, 7, "evidence/issue-6-test-output.txt"
KEY = "issue-%d-pull-%d" % (ISSUE, PULL)
TELLING = ("REFUSED", "NOTHING TO DO", "A PERSON NEEDS", "IT IS NOT KNOWN", "ALREADY WRITTEN", "NOTHING WAS SENT", "ALL DONE", "THE CHAIN IS", "  READ BACK FROM THE ISSUE")
SNAPSHOT = r"(?m)^Snapshot of the repository, as GitHub returned it, %s the preview: +([0-9a-f]{16})$"
FINGERPRINT = r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$"
STALE = ("REFUSED: the change is not the one that was previewed: THE DELIVERY COMMENT IS NOT AS THE PREVIEW FOUND IT.",
         "REFUSED: the change is not the one that was previewed: THIS STATE FOLDER'S RECORD OF THE CHAIN HAS CHANGED SINCE THE PREVIEW",
         "REFUSED: worked out again against GitHub, the comment can no longer be offered as previewed: THIS STATE FOLDER REMEMBERS POSTING THIS CHAIN'S COMMENT")


class Sequence:
    def __init__(self, rehearse):
        self.rehearse, self.number, self.wrote, self.changed, self.summary = rehearse, 0, False, False, []
        if rehearse:
            self.temp = tempfile.mkdtemp(prefix="gtq-rehearsal-")
            self.source, self.state, self.logs, self.made_in = "fake", os.path.join(self.temp, "state"), os.path.join(self.temp, "logs"), os.path.join(self.temp, "chains")
            os.makedirs(self.logs, exist_ok=True)
            self.allowlist = os.path.join(SKILL, "fixtures", "fake-allowlist.json")
            self.result = os.path.join(self.temp, "link-delivery.md")
        else:
            local = os.path.join(REPO, "local-data", "github-link-delivery")
            self.source, self.state, self.logs, self.made_in = "live", os.path.join(local, "state"), os.path.join(ATTEMPT, "logs"), local
            self.allowlist = os.path.join(REPO, "local-data", "github-add-comment", "allowlist.json")
            self.result = os.path.join(CONTEXT, "results", "link-delivery.md")
        self.empty = os.path.join(SKILL, "fixtures", "empty-allowlist.json")
        with open(TOOL, "rb") as f:
            self.tool_sha = hashlib.sha256(f.read()).hexdigest()

    def step(self, name, what, command, *extra, expect, words, show=False, chain=None, allowlist=None, contains=None):
        """Runs one command, saves its output, and stops the sequence if it did not end as expected."""
        self.number += 1
        log = os.path.join(self.logs, "live-%02d-%s.txt" % (self.number, name))
        if os.path.isfile(log) and not os.path.islink(log):
            os.remove(log)                  # an earlier run's copy, so that a file found afterwards is this run's
        args = [sys.executable, "-B", TOOL, command, "--log", log, "--source", self.source, "--state", self.state, "--chain", chain]
        if command != "check":
            args += ["--allowlist", allowlist or self.allowlist]
        done = subprocess.run(args + list(extra), capture_output=True, text=True, stdin=None)
        shown = " ".join(a if " " not in a else '"%s"' % a for a in ["python3"] + args[2:] + list(extra))
        for path, word in ((self.state, "$STATE"), (self.made_in, "$CHAINS"), (os.path.dirname(self.allowlist), "$ALLOWLISTS") if not self.rehearse else (None, None), (PARTICIPANT + os.sep, ""), (REPO + os.sep, "../")):
            shown = shown.replace(path, word) if path else shown
        if self.rehearse:
            shown = shown.replace(self.temp, "$TEMP")
        shown = re.sub(r"/[^ ]*gtq-(?:made|changed)-[^/ ]*", "$MADE", shown)
        lines = done.stdout.split("\n")
        said = any(line.startswith(words) for line in lines) and (contains is None or any(contains in line for line in lines))
        saved = os.path.isfile(log)
        good = done.returncode == expect and said and saved
        self.summary += ["", "Step %d. %s" % (self.number, what), "  $ %s" % shown,
                         "  at %s. Exit status: %d. Expected: %d, and a line beginning: %s%s" % (datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"), done.returncode, expect,
                                                                                            words.strip() if isinstance(words, str) else " OR ".join(words), ", and a line holding: %s" % contains.strip() if contains else "")]
        print("\n--- step %d: %s" % (self.number, what))
        if show:
            print(done.stdout)
        else:
            telling = [line.strip() for line in lines if line.startswith(TELLING)]
            print("    " + (telling[0][:300] if telling else "(no line beginning with one of the words looked for)"))
        print("    exit status %d. %s" % (done.returncode, "Saved as logs/%s" % os.path.basename(log) if saved else "ITS OUTPUT WAS NOT SAVED."))
        if done.stderr.strip():             # an error of the program itself. Shown, and not saved: it can hold the path of a home folder
            print("    THE STEP ALSO WROTE %d LINES TO ITS ERROR OUTPUT. They are shown here and are not saved:" % len(done.stderr.strip().split("\n")))
            print("\n".join("      " + line for line in done.stderr.strip().split("\n")[-12:]))
            self.summary.append("  The step also wrote %d lines to its error output, which were shown on screen and are not saved." % len(done.stderr.strip().split("\n")))
        self.summary.append("  As expected: %s" % ("yes" if good else "NO"))
        if not good:
            print("\nSTOPPED: this step was expected to end with status %d and to say: %s" % (expect, words if isinstance(words, str) else " OR ".join(words)))
            print("It ended with status %d%s. Nothing more is run." % (done.returncode, "" if said else ", and did not say that"))
            if self.changed:
                print("THE COMMENT WAS POSTED EARLIER IN THIS SEQUENCE, and this later step did not end as expected. LOOK AT ISSUE %d in your browser. DO NOT CHANGE ANYTHING. Tell the assistant which step stopped." % ISSUE)
                self.stop("STOPPED at step %d. The comment had been posted earlier in the sequence." % self.number)
            elif self.wrote and command == "confirm":
                if done.returncode == 1 and any(line.startswith("REFUSED: ") for line in lines):
                    print("The step itself says it was REFUSED and that nothing was written. Because it was run with the command that can write, this is still treated as below.")
                print("A COMMAND THAT CAN WRITE HAS BEEN RUN IN THIS SEQUENCE, SO A WRITE MAY HAVE BEEN SENT. Look at issue %d in your browser." % ISSUE)
                print("DO NOT CHANGE ANYTHING, and do not run this again. Tell the assistant which step stopped and what the issue shows.")
                self.stop("STOPPED at step %d. A command that can write had been run by then, so a write may have been sent." % self.number)
            else:
                print("No write was sent by this sequence%s. Tell the assistant which step stopped. It can be run again once the cause is put right."
                      % (": each earlier step that could write ended refused, as expected, and this step cannot write" if self.wrote else ""))
                self.stop("STOPPED at step %d. No write was sent: %s." % (self.number, "every earlier step that could write had ended refused, and this step cannot write" if self.wrote else "no command that can write had been run"))
            sys.exit(1)
        return done.stdout

    def stop(self, last):
        """Saves the record of the steps: each one's command, time and exit status. No output of the tool is in it."""
        head = ["The steps of the real run, in order" if not self.rehearse else "A rehearsal against the made-up GitHub",
                "github-link-delivery, attempt github-attempt-015. Written by scripts/live_run.py as it ran. The output of each step is in its own file, logs/live-NN-*.txt.",
                "$CHAINS and $STATE are under local-data/github-link-delivery, and $ALLOWLISTS is local-data/github-add-comment: Git ignores both, and their files hold the repository's owner.",
                "$MADE is a temporary folder for chain files this script makes. No token is in a command: it comes from the environment."]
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
        return os.path.isdir(os.path.join(self.state, "keys")) and bool(os.listdir(os.path.join(self.state, "keys")))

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

    def read_fingerprint(self, text):
        """Asks for the fingerprint of the preview just shown, and returns it only if it is that preview's."""
        found = re.findall(FINGERPRINT, text)
        if len(found) != 1:
            print("\nSTOPPED: the preview issued no fingerprint, so there is nothing to confirm. Nothing was written. Tell the assistant what it says.")
            self.stop("STOPPED: the preview issued no fingerprint. Nothing was written.")
            return None
        shown_at = time.time()
        print("\n" + "=" * 78)
        print("The next steps include A REAL WRITE: ONE COMMENT on issue %d, exactly as the preview just above shows it." % ISSUE)
        print("If the preview is right, type its fingerprint and press Return. To stop with nothing written, just press Return.")
        print("You have %d minutes." % READING_MINUTES)
        typed = self.ask("Fingerprint: ", found[0])
        took = int(time.time() - shown_at)
        self.summary += ["", "The person at the terminal was shown the preview of step %d and asked for its fingerprint. Typed, %d seconds after it was shown: %s%s" % (
            self.number, took, "the fingerprint of that preview, %s" % found[0] if typed == found[0] else "nothing" if not typed else "something else", " (answered by the rehearsal, not by a person)" if self.rehearse else "")]
        if typed != found[0] or took > READING_MINUTES * 60:
            print("\nSTOPPED: %s. Nothing was written. This sequence can be run again." % ("more than %d minutes passed" % READING_MINUTES if typed == found[0] else "nothing was typed" if not typed else "what was typed is not this preview's fingerprint"))
            self.stop("STOPPED: the fingerprint of the preview was not typed in time. Nothing was written.")
            return None
        return typed

    def chain(self, repository, **changes):
        whole = {"repository": repository, "issue": ISSUE, "pull_request": PULL, "evidence": EVIDENCE}
        whole.update(changes)
        return whole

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
        self.summary += ["", "The tool that was run: skills/github-link-delivery/link.py, sha256 %s." % self.tool_sha]
        if not self.rehearse:
            if not os.environ.get("GITHUB_TOKEN"):
                print("STOPPED: GITHUB_TOKEN is not set in this terminal. Nothing was run.")
                return 1
            for path in (os.path.join("local-data", "github-link-delivery", "x"), os.path.join("local-data", "github-add-comment", "allowlist.json")):
                ignored = subprocess.run(["git", "-C", REPO, "check-ignore", "-q", path]).returncode == 0
                self.summary += ["Before anything else, Git was asked whether it ignores %s: %s" % (os.path.dirname(path) if path.endswith("x") else path, "yes" if ignored else "NO")]
                if not ignored:
                    print("STOPPED: Git does not ignore %s, which holds the repository's owner. Nothing was run. Tell the assistant." % path)
                    return 1
        if not os.path.isdir(os.path.dirname(self.result)) or os.path.islink(self.result):
            print("STOPPED: the folder for the result record is not there. Nothing was run. Tell the assistant.")
            return 1
        if os.path.exists(self.result) or self.began_writing():
            print("STOPPED: an earlier run of this sequence sent a write, or a result record is already there. Nothing was run. DO NOT CHANGE ANYTHING. Tell the assistant.")
            return 1
        print("This posts ONE COMMENT on issue %d of your sandbox repository: the issue's delivery chain. The comment stays." % ISSUE)
        os.makedirs(self.state, exist_ok=True)
        chain_file = self.made(self.made_in, "chain.json", self.chain(repository))
        made = tempfile.mkdtemp(prefix="gtq-made-")       # chain files made here, in no file of the repository
        try:
            self.step("check-whole", "check the chain: issue %d, delivered by pull request %d. Expected: whole, five links resolve" % (ISSUE, PULL), "check", expect=0,
                      words="THE CHAIN IS WHOLE: 5 of 5 links resolve", chain=chain_file, contains="  #%d: CLOSED WITHOUT MERGING. NOT DELIVERY" % UNMERGED)
            self.step("check-broken-run", "check a chain that names a CI run that is not there (id 1). Expected: the broken link is reported, with what it points to", "check", expect=5,
                      words="  CI RUN, which points to CI run 1", chain=self.made(os.path.join(made, "a"), "chain.json", self.chain(repository, ci_run=1)), contains="BROKEN LINK. GitHub answers 404: the repository has no CI run with that id")
            self.step("check-broken-evidence", "check a chain that names an evidence file that is not there. Expected: the broken link is reported, with what it points to", "check", expect=5,
                      words="  EVIDENCE FILE, which points to the file evidence/no-such-file.txt at commit", chain=self.made(os.path.join(made, "b"), "chain.json", self.chain(repository, evidence="evidence/no-such-file.txt")),
                      contains="BROKEN LINK. GitHub answers 404: there is no file at that path at that commit")
            unmerged = self.made(os.path.join(made, "c"), "chain.json", self.chain(repository, pull_request=UNMERGED))
            self.step("check-closed-unmerged", "check a chain that names pull request %d, which was closed without merging. Expected: reported as that, and as NOT DELIVERY" % UNMERGED, "check", expect=5,
                      words="THE CHAIN IS NOT WHOLE: 0 of 5 links resolve. NOT DELIVERY", chain=unmerged, contains="CLOSED WITHOUT MERGING at ")
            self.step("refused-closed-unmerged", "preview a chain that names pull request %d. Expected: refused: no delivery comment is offered for it" % UNMERGED, "preview", expect=1,
                      words="REFUSED: THE CHAIN IS NOT WHOLE, SO NO DELIVERY COMMENT IS OFFERED", chain=unmerged, contains="CLOSED WITHOUT MERGING")
        finally:
            shutil.rmtree(made, ignore_errors=True)
        self.step("refused-allowlist", "preview with an allowlist that lists no repository. Expected: refused, before GitHub is asked anything", "preview", expect=1, words="REFUSED: the repository ",
                  contains="is not on the sandbox allowlist", chain=chain_file, allowlist=self.empty)
        text = self.step("preview", "THE PREVIEW OF THE COMMENT. READ IT: the repository, the five links, and the comment's exact text", "preview", expect=0,
                         words="PREVIEW. Nothing has been written.", show=True, chain=chain_file)
        first_snapshot = re.findall(SNAPSHOT % "after", text)
        fresh = "THE EXACT CHANGE: ONE NEW COMMENT on issue #%d, and nothing else." % ISSUE in text and "Carrying it: none." in text
        self.summary.append("  This preview offers one new comment, and found no comment carrying the chain's mark: %s" % ("yes" if fresh else "NO"))
        if not fresh:
            print("\nSTOPPED: the preview does not offer one new comment. A comment with this chain's mark is already on the issue. Nothing was written. Tell the assistant.")
            self.stop("STOPPED: the first preview did not offer a new comment. Nothing was written.")
            return 1
        code = self.read_fingerprint(text)
        if code is None:
            return 1
        who = ["--confirmed-by", PERSON]
        self.wrote = True           # from here on the command that can write is run
        self.step("refused-missing", "confirm with no fingerprint. Expected: refused", "confirm", *who, expect=1, words="REFUSED: no confirmation was given. A confirmation names the fingerprint of the preview it approves", chain=chain_file)
        changed = tempfile.mkdtemp(prefix="gtq-changed-")      # a copy with the same file name, in a folder of its own. The real chain file is not touched
        try:
            self.step("refused-differs", "confirm a changed copy of the chain file, which names another evidence file. Expected: refused", "confirm", "--fingerprint", code, *who, expect=1,
                      words="REFUSED: the change is not the one that was previewed: the chain file is not the file the preview showed",
                      chain=self.made(changed, "chain.json", self.chain(repository, evidence="total.py")))
        finally:
            shutil.rmtree(changed, ignore_errors=True)
        self.step("refused-expired", "confirm with the test clock 16 minutes on. Expected: refused", "confirm", "--fingerprint", code, *who, "--pretend-minutes-later", "16", expect=1,
                  words="REFUSED: this preview is too old", chain=chain_file)
        self.step("refused-allowlist-confirm", "confirm with an allowlist that lists no repository. Expected: refused", "confirm", "--fingerprint", code, *who, expect=1,
                  words="REFUSED: worked out again against GitHub, the comment can no longer be offered as previewed: the repository ", contains="is not on the sandbox allowlist", chain=chain_file, allowlist=self.empty)
        time.sleep(1.1)             # a preview is named by its fingerprint, which covers the second it was made in
        text = self.step("unchanged-preview", "preview again, after the four refused confirmations. Expected: GitHub is as the first preview saw it", "preview", expect=0, words="PREVIEW. Nothing has been written.", chain=chain_file)
        second = re.findall(FINGERPRINT, text)
        same = len(first_snapshot) == 1 and re.findall(SNAPSHOT % "before", text) == first_snapshot and len(second) == 1 and second[0] != code and "Carrying it: none." in text
        self.summary.append("  The snapshot of the repository in this preview is %s. In the first preview it was %s. The same, and still no comment with the mark, so GitHub is as it was after the four refused confirmations: %s"
                            % (", ".join(re.findall(SNAPSHOT % "before", text)) or "not found", ", ".join(first_snapshot) or "not found", "yes" if same else "NO"))
        print("    The repository is as the first preview saw it, after the four refusals: %s" % ("yes" if same else "NO"))
        if not same:
            print("\nSTOPPED: the repository is not as the first preview saw it. The four steps before this one should each have been refused, and each said it was.")
            print("Someone may have changed it, or a write may have been sent. Look at issue %d in your browser. DO NOT CHANGE ANYTHING. Tell the assistant what it shows." % ISSUE)
            self.stop("STOPPED: the repository changed before the write.")
            return 1
        text = self.step("confirm", "THE REAL WRITE: the one comment is posted, and everything is read back", "confirm", "--fingerprint", code, *who, "--result", self.result,
                         expect=0, words="ALL DONE: issue #%d carries one delivery comment" % ISSUE, show=True, chain=chain_file)
        self.changed = True
        comment = re.findall(r"(?m)^The comment: GitHub answered 201\. It made comment id ([0-9]+) on issue #%d\.$" % ISSUE, text)
        saved = os.path.isfile(self.result)
        self.summary.append("  The result record was saved by this step: %s. The comment's id, from GitHub's answer: %s" % ("yes" if saved else "NO", comment[0] if len(comment) == 1 else "NOT FOUND"))
        self.step("rerun-confirm", "confirm again with the same fingerprint. Expected: already written, and nothing is sent", "confirm", "--fingerprint", code, *who, expect=0,
                  words="NOTHING WAS SENT: no duplicate, repeated or conflicting change was made. The delivery comment is still there, once.", chain=chain_file, contains="ALREADY WRITTEN. Nothing is sent by this run.")
        time.sleep(3)
        text = self.step("rerun-preview", "preview the same chain again. Expected: nothing to do, and no fingerprint", "preview", expect=0, words="NOTHING TO DO. Nothing has been written.", chain=chain_file,
                         contains="THE DELIVERY COMMENT IS ALREADY THERE: comment id %s on issue #%d" % (comment[0] if len(comment) == 1 else "?", ISSUE))
        none = not re.findall(FINGERPRINT, text)
        self.summary.append("  This preview issued no fingerprint, so there is nothing that could be confirmed: %s" % ("yes" if none else "NO"))
        self.step("rerun-unused-preview", "confirm the unused preview that was made BEFORE the write. Expected: refused", "confirm", "--fingerprint", second[0], *who, expect=1, words=STALE, chain=chain_file)
        self.step("check-read-back", "check the chain again: THE ISSUE IS READ BACK. Expected: the comment is found, and all five cross-references in it resolve", "check", expect=0,
                  words="  READ BACK FROM THE ISSUE: all five cross-references are found in the comment, and each resolves to an artifact that exists.", chain=chain_file,
                  contains="are not counted): yes")
        writes = 0
        for name in sorted(os.listdir(self.logs)):
            if re.fullmatch(r"live-[0-9]{2}-.*\.txt", name):
                with open(os.path.join(self.logs, name), encoding="utf-8") as f:
                    writes += len(re.findall(r"(?m)^  POST ", f.read()))
        self.summary += ["", "Requests that write (POST) listed in all the saved outputs of this run, counted by this script: %d. Expected: 1." % writes]
        print("\n" + "=" * 78)
        print("All %d steps ended as expected. Requests that write, in all the saved outputs: %d (expected 1)." % (self.number, writes))
        print("ONE LAST THING, which only you can see. Open issue %d of the sandbox in your browser." % ISSUE)
        seen = self.ask("How many comments beginning 'Delivery chain for this issue' does it show? Type the number: ", "1")
        self.summary += ["", "The person at the terminal was asked how many delivery-chain comments issue %d shows in a browser. Typed: %s%s" % (ISSUE, seen if seen.isdigit() else "something that is not a number", " (answered by the rehearsal, not by a person)" if self.rehearse else "")]
        good = writes == 1 and seen == "1" and saved
        self.stop("FINISHED. Every step ended as expected. One write was sent, and the person saw one delivery-chain comment on the issue." if good else
                  "FINISHED, AND SOMETHING IS NOT AS EXPECTED: writes counted %d, comments the person saw: %s, result record saved: %s." % (writes, seen or "nothing typed", "yes" if saved else "no"))
        print("\n%s Tell the assistant: done." % ("FINISHED. One comment, posted once." if good else "FINISHED, BUT SOMETHING IS NOT AS EXPECTED. Change nothing."))
        if self.rehearse:
            print("(The rehearsal's files are in %s)" % self.temp)
        return 0 if good else 1


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--rehearse"]):
        print("STOPPED: the only word this script takes is --rehearse. Nothing was run.")
        sys.exit(1)
    sys.exit(Sequence(sys.argv[1:] == ["--rehearse"]).main())
