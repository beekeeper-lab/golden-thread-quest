#!/usr/bin/env python3
"""The runs against the REAL GitHub sandbox repository, in order, for the quest github-add-comment. A PERSON runs
this, in their own terminal, with GITHUB_TOKEN set there. The AI assistant does not run it.

    python3 live_run.py

It posts ONE comment on issue 1 of the private sandbox repository gtq-sandbox, after you type the fingerprint of the
preview you have read. The text is the one line of participant/context/github/comment/approved-text.md, the file
the request names as the place its text came from. The comment mentions nobody. GitHub may still tell anyone watching the issue or the repository; the preview says how many.

THE OWNER'S NAME. The repository is written owner/gtq-sandbox, and the owner is your GitHub username. It is not in any
file of the project. The script asks you to type it. It is kept only in local-data/github-add-comment/, in the
request files and the allowlist this script writes there. Before asking, the script asks Git whether it ignores that
folder, and stops if it does not. The saved records write [owner]. When the sequence ends, every file it saved under
participant/ is searched for the name you typed, in any capitals, and the sequence says so if it is found.

Only the step called CONFIRM can write to GitHub, and only after you type the fingerprint.

    preview with an allowlist that lists no repository      refused, before GitHub is asked anything
    preview a request that expects the repository PUBLIC    refused: GitHub says it is PRIVATE. Nothing is written
    preview a comment with a mention it does not declare    refused, before GitHub is asked anything
    preview a comment that looks like it holds a secret     refused, before GitHub is asked anything. The made-up
                                                            password is put together by this script and is in no file
    preview                                                 shown to you on screen. Read it
        ... you type the fingerprint, or press Return to stop with nothing written ...
    confirm with no fingerprint                             refused
    confirm a changed copy of the request                   refused. The real request file is not touched
    confirm with the test clock 16 minutes on               refused
    a second preview of the same request                    its snapshot must be the first one's: GitHub is as it was
                                                            after the three refusals
    CONFIRM                                                 the comment is posted, and the issue is read back
    check                                                   the issue and the repository's visibility are read again
    preview again                                           nothing to post, and no fingerprint
    confirm again with the used fingerprint                 refused
    confirm the SECOND preview, made before the post        refused: the comment is there now, or it is too old
    preview the same comment typed with other capitals      nothing to post: it is found among the issue's comments

The confirm steps other than CONFIRM are run with the command that CAN write, and are expected to be refused before
anything is sent. If one of them were not refused it would post a comment: the one you approved, or, for the changed
copy, a text that says it should never be posted. Each is refused by a check that is tested against the made-up
GitHub; this sequence is where those checks meet the real one. From the first of them on, a step that does not end as
expected stops the sequence with the words A WRITE MAY HAVE BEEN SENT.

A step passes only if it ends with the status expected AND a line of its output begins with the words expected.

Each step's output is saved under logs/ as live-NN-*.txt. The owner's name, the name of the token's account, the
issue's title, other people's comments and other accounts' names are shown to you on screen and are NOT in the saved
copies. The state folder is local-data/github-add-comment/state. If a step does not end as expected, the sequence
stops. A preview is good for 15 minutes. If you take more than 12 to type the fingerprint, the sequence stops before
anything that can write is run, and can be run again.

At the end you are asked two things only you can see, in your browser: whether the comment is on the issue, and
whether GitHub shows the repository as Private. Your answers are saved with the record of the steps,
logs/live-run-summary.txt. Any answer but yes ends the sequence as NOT DONE.

IF GITHUB REFUSES THE WRITE (most likely a token that may read issues and not write them), nothing was posted. The
sequence says so. Set a token that may write issues, and run the sequence again from the start: it may be run again
when the only write on record is one GitHub refused.

The name given with the confirmation is the fixed words "the participant": the records hold no person's name.

--rehearse runs the same sequence against the made-up GitHub in a temporary folder, saving nothing in the repository.
"""
import datetime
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
SKILL = os.path.join(PARTICIPANT, "skills", "github-add-comment")
TOOL = os.path.join(SKILL, "comment.py")
CONTEXT = os.path.join(PARTICIPANT, "context", "github")
PERSON = "the participant"
TELLING = ("REFUSED", "NOTHING TO POST", "A PERSON NEEDS", "FOUND", "NOT AS ASKED", "STOPPED", "ALL DONE")
FINGERPRINT = r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$"


class Sequence:
    def __init__(self, rehearse):
        self.rehearse, self.number, self.wrote, self.summary = rehearse, 0, False, []
        with open(os.path.join(CONTEXT, "comment", "comment-request.template.json"), encoding="utf-8") as f:
            self.template = json.load(f)
        self.empty = os.path.join(CONTEXT, "comment", "empty-allowlist.json")
        if rehearse:
            self.temp = tempfile.mkdtemp(prefix="gtq-rehearsal-")
            self.source, self.state, self.logs, self.private = "fake", os.path.join(self.temp, "state"), os.path.join(self.temp, "logs"), os.path.join(self.temp, "private")
            os.makedirs(self.logs)
            self.result = os.path.join(self.temp, "result.md")
        else:
            self.private = os.path.join(REPO, "local-data", "github-add-comment")
            self.source, self.state, self.logs = "live", os.path.join(self.private, "state"), os.path.join(ATTEMPT, "logs")
            self.result = os.path.join(CONTEXT, "results", "add-comment.md")

    def prepare(self):
        """Asks for the owner's name and writes the request files and the allowlist in the private folder. Returns False if it was not given."""
        if self.rehearse:
            owner, name, number = "acme-made-up", "sandbox", 7
        else:
            print("The sandbox repository is written OWNER/gtq-sandbox. OWNER is your GitHub username.")
            print("It is kept only in local-data/github-add-comment/, which Git ignores. It is not saved in any record.")
            try:
                owner = input("Type your GitHub username and press Return: ").strip()
            except EOFError:
                owner = ""
            name, number = self.template["repository"].split("/", 1)[1], self.template["issue"]
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}", owner):
                print("\nSTOPPED: that is not a GitHub username (letters, digits and dashes). Nothing was run. Run the sequence again.")
                return False
        os.makedirs(self.private, exist_ok=True)
        self.owner = owner
        asked = dict(self.template, repository="%s/%s" % (owner, name), issue=number)
        shutil.copyfile(os.path.join(CONTEXT, "comment", "approved-text.md"), os.path.join(self.private, "approved-text.md"))        # the file the request names as where its text came from
        with open(os.path.join(self.private, "typed-another-way.md"), "w", encoding="utf-8") as f:
            f.write("gtq TEST comment (Safe To Delete)\n")
        files = {"comment-request.json": asked, "expects-public.json": dict(asked, visibility="public"), "undeclared-mention.json": dict(asked, text="Thanks.@gtq-nobody-made-up"),
                 "same-comment-typed-another-way.json": dict(asked, text="gtq TEST comment (Safe To Delete)", source={"kind": "file", "path": "typed-another-way.md"}),
                 "allowlist.json": {"sandbox_repositories": ["%s/%s" % (owner, name)]}}
        for file_name, data in files.items():
            with open(os.path.join(self.private, file_name), "w", encoding="utf-8") as f:
                json.dump(data, f)
        self.asked, self.request, self.allowlist = asked, os.path.join(self.private, "comment-request.json"), os.path.join(self.private, "allowlist.json")
        self.summary += ["", "The person at the terminal was asked for the owner's name of the sandbox repository. It was typed, and is not recorded here. The request files and the allowlist were written in $PRIVATE."]
        return True

    def step(self, name, what, command, *extra, expect, words, show=False, request=None, allowlist=None, absent=None, if_not=None):
        """Runs one command, saves its output, and stops the sequence if it did not end as expected."""
        self.number += 1
        log = os.path.join(self.logs, "live-%02d-%s.txt" % (self.number, name))
        args = [sys.executable, "-B", TOOL, command, "--source", self.source, "--state", self.state, "--log", log]
        if command in ("preview", "confirm"):
            args += ["--request", request or self.request, "--allowlist", allowlist or self.allowlist]
        done = subprocess.run(args + list(extra), capture_output=True, text=True, stdin=None)
        shown = " ".join(a if " " not in a else '"%s"' % a for a in ["python3"] + args[2:] + list(extra))
        for path, word in ((os.path.dirname(request) if request and not request.startswith(self.private) else None, "$CHANGED"), (self.state, "$STATE"), (self.private, "$PRIVATE"), (PARTICIPANT + os.sep, ""), (REPO + os.sep, "../")):
            shown = shown.replace(path, word) if path else shown
        if self.rehearse:
            shown = shown.replace(self.temp, "$TEMP")
        self.summary += ["", "Step %d. %s" % (self.number, what), "  $ %s" % shown,
                         "  at %s. Exit status: %d. Expected: %d, and a line beginning: %s" % (datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"), done.returncode, expect,
                                                                                               words if isinstance(words, str) else " OR ".join(words))]
        print("\n--- step %d: %s" % (self.number, what))
        if show:
            print(done.stdout)
        else:
            telling = [line.strip() for line in done.stdout.split("\n") if line.startswith(TELLING)]
            print("    " + (telling[0][:300] if telling else "(a preview, not shown: it is the same request as the one you read)"))
        print("    exit status %d. Saved as logs/%s" % (done.returncode, os.path.basename(log)))
        if done.stderr.strip():
            print("    (the program also wrote %d lines of error output. They are not saved. The last: %s)" % (len(done.stderr.strip().split("\n")), done.stderr.strip().split("\n")[-1][:160]))
            self.summary.append("  The program wrote error output: %d lines, not saved" % len(done.stderr.strip().split("\n")))
        said = any(line.startswith(words) for line in done.stdout.split("\n"))       # at the start of a line: never inside someone's text, which is shown indented. `words` may be several, any one of which will do
        if absent and any(line.startswith(absent) for line in done.stdout.split("\n")):
            said = False
        self.summary.append("  As expected: %s" % ("yes" if done.returncode == expect and said else "NO"))
        if done.returncode != expect or not said:
            if not show:
                print(done.stdout)
            print("\nSTOPPED: this step was expected to end with status %d and to say: %s" % (expect, words if isinstance(words, str) else " OR ".join(words)))
            print("It ended with status %d%s. Nothing more is run." % (done.returncode, "" if said else ", and did not say that (or said something it should not)"))
            for line in (if_not(done) if if_not else []):
                print(line)
            if "so it was not posted" in done.stdout and done.returncode == 1 and command == "confirm" and name == "confirmation":
                print("GITHUB REFUSED THE WRITE, AND NOTHING WAS POSTED: the tool read the issue afterwards and no new comment is there.")
                print("The most likely cause is a token that may read issues and not write them. Make one that may write issues (Issues: Read and write, for this repository),")
                print("set it in this terminal, and run the sequence again from the start. It may be run again, because the only write on record is one GitHub refused.")
                self.stop("STOPPED at step %d: GitHub refused the write, and the tool read back that nothing was posted." % self.number)
                sys.exit(1)
            if self.wrote:
                print("A COMMAND THAT CAN WRITE HAS BEEN RUN IN THIS SEQUENCE, SO A WRITE MAY HAVE BEEN SENT. Look at the issue in your browser.")
                print("DO NOT DELETE ANYTHING, and do not run this again. Tell the assistant which step stopped and whether a new comment is on the issue.")
            else:
                print("No command that can write had been run. Tell the assistant which step stopped. It can be run again once the cause is put right.")
            self.stop("STOPPED at step %d.%s" % (self.number, " A command that can write had been run by then, so a write may have been sent." if self.wrote else " No command that can write had been run."))
            sys.exit(1)
        return done.stdout

    def stop(self, last):
        """Saves the record of the steps: each one's command, time and exit status. No output of the tool is in it."""
        head = ["The steps of the real run, in order" if not self.rehearse else "A rehearsal against the made-up GitHub",
                "github-add-comment, attempt github-attempt-011. Written by scripts/live_run.py as it ran. The output of each step is in its own file, logs/live-NN-*.txt.",
                "$PRIVATE is local-data/github-add-comment, which Git ignores: the request files and the allowlist are there, because they hold the owner's name. $STATE is $PRIVATE/state.",
                "$CHANGED is a temporary folder. No token is in a command: it comes from the environment."]
        with open(os.path.join(self.logs, "live-run-summary.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(head + self.summary + ["", last]) + "\n")

    def main(self):
        statuses = []
        folder = os.path.join(self.state, "written")
        for name in (os.listdir(folder) if os.path.isdir(folder) else []):
            try:
                with open(os.path.join(folder, name), encoding="utf-8") as f:
                    statuses.append(str(json.load(f).get("status")))
            except (OSError, ValueError):
                statuses.append("a record that cannot be read")
        if any(not status.startswith("GitHub refused it") for status in statuses):
            print("STOPPED: an earlier run of this sequence already began writing. Nothing was run. DO NOT DELETE ANYTHING. Tell the assistant.")
            return 1
        if statuses:
            print("An earlier run of this sequence sent a write that GitHub refused, and nothing was posted by it. So the sequence is run again from the start.")
            self.summary += ["", "An earlier run's write was refused by GitHub (%s), with nothing posted. This is a new run from the start." % "; ".join(statuses)]
        if not self.rehearse and not sys.stdin.isatty():
            print("STOPPED: this sequence asks you to type, and a real write is confirmed at a terminal. Run it in your own terminal. Nothing was run.")
            return 1
        if not self.rehearse:
            ignored = subprocess.run(["git", "-C", REPO, "check-ignore", "-q", os.path.join("local-data", "github-add-comment", "comment-request.json")], capture_output=True)
            self.summary += ["", "Git was asked whether it ignores local-data/github-add-comment/comment-request.json, where the owner's name is kept. Its answer: %s" % ("yes, ignored" if ignored.returncode == 0 else "NO (status %d)" % ignored.returncode)]
            if ignored.returncode != 0:
                print("STOPPED: Git does not say that it ignores local-data/github-add-comment/. Your username would be kept in a folder that could be committed. Nothing was run. Tell the assistant.")
                self.stop("STOPPED: Git did not confirm that local-data is ignored. Nothing was run.")
                return 1
        problem = None
        if not os.path.isdir(os.path.dirname(self.result)) or os.path.islink(self.result):
            problem = "the folder for the result record is not there"
        elif os.path.exists(self.result):
            with open(self.result, "rb") as f:
                if not f.read(200).startswith(b"# Result record: one comment posted on a GitHub issue\n"):
                    problem = "a file is already where the result record goes, and it is not a result record of this workflow"
        if problem:
            print("STOPPED: %s. Nothing was run. Tell the assistant." % problem)
            self.stop("STOPPED: %s. Nothing was run." % problem)
            return 1
        if not self.prepare():
            return 1
        os.makedirs(self.state, exist_ok=True)
        who = ["--confirmed-by", PERSON]
        self.step("refused-allowlist", "preview with an allowlist that lists no repository. Expected: refused before GitHub is asked", "preview", expect=1,
                  words="REFUSED: the repository [owner]/%s is not on the sandbox allowlist (empty-allowlist.json)" % self.asked["repository"].split("/", 1)[1], allowlist=self.empty)
        self.step("refused-expects-public", "preview a request that EXPECTS the repository to be public. Expected: refused, GitHub says it is %s" % self.asked["visibility"], "preview", expect=1,
                  words="REFUSED: THE REQUEST EXPECTS THIS REPOSITORY TO BE PUBLIC, AND GITHUB SAYS IT IS %s" % self.asked["visibility"].upper(), request=os.path.join(self.private, "expects-public.json"),
                  if_not=lambda done: ["", "YOUR SANDBOX REPOSITORY IS PUBLIC, as GitHub tells it. This sequence is for a private one, and it stops here. NOTHING WAS WRITTEN.",
                                       "A preview for a public repository was made by this step and is not used. Tell the assistant."] if done.stdout.startswith(("PREVIEW.", "NOTHING TO POST.")) else
                  ["", "If the line above says GitHub rejected the token, or answered 404 for the repository: the token is missing, expired, or may not see this repository.",
                   "Set a token that may read and write issues in this repository, and run the sequence again."])
        self.step("refused-undeclared-mention", "preview a comment whose undeclared mention stands directly after a full stop. Expected: refused before GitHub is asked", "preview", expect=1,
                  words="REFUSED: THE TEXT HOLDS A MENTION THE REQUEST DOES NOT DECLARE: @gtq-nobody-made-up", request=os.path.join(self.private, "undeclared-mention.json"))
        secret = tempfile.mkdtemp(prefix="gtq-private-")       # a request that looks like it holds a secret. It is made here, from pieces, and is in no file of the repository
        try:
            with open(os.path.join(secret, "looks-like-a-secret.json"), "w", encoding="utf-8") as f:
                json.dump(dict(self.asked, text="Sign in with this.\n" + "pass" + "word: " + "made-up-" + "not-real-1"), f)
            self.step("refused-looks-like-a-secret", "preview a comment that looks like it holds a secret. Expected: refused before GitHub is asked", "preview", expect=1,
                      words="REFUSED: THE TEXT HOLDS SOMETHING THAT LOOKS LIKE A SECRET", request=os.path.join(secret, "looks-like-a-secret.json"))
        finally:
            shutil.rmtree(secret, ignore_errors=True)
        text = self.step("preview", "the preview. READ IT: the repository, the issue, the text, WHO CAN SEE IT, where the text came from, who is told", "preview", expect=0,
                         words="PREVIEW. Nothing has been written.", show=True,
                         if_not=lambda done: ["", "If it says NOTHING TO POST, a comment with this text by your account is already on the issue: delete that comment in GitHub, and run the sequence again."]
                         if done.stdout.startswith("NOTHING TO POST.") else [])
        found = re.findall(FINGERPRINT, text)
        snapshot = r"(?m)^Snapshot of the repository and the issue, as GitHub returned them, %s the preview: +([0-9a-f]{16})$"
        first_snapshot = re.findall(snapshot % "after", text)
        if len(found) != 1 or len(first_snapshot) != 1:
            print("\nSTOPPED: the preview issued no fingerprint, so there is nothing to confirm. Nothing was written. Tell the assistant what it says.")
            self.stop("STOPPED: the preview issued no fingerprint.")
            return 1
        print("\n" + "=" * 78)
        print("The next steps include ONE REAL WRITE: the comment shown above is posted on the issue shown above.")
        print("If the preview is right, type its fingerprint and press Return. To stop with nothing written, just press Return.")
        began, typed, tries = time.time(), "", []
        for attempt in range(3):
            try:
                typed = input("Fingerprint: ").strip().lower()
            except EOFError:
                typed = ""
            tries.append("the fingerprint of that preview, %s" % found[0] if typed == found[0] else "nothing" if not typed else "something else")
            if typed == found[0] or not typed:
                break
            print("  That is not this preview's fingerprint. It is the 12 characters after 'Fingerprint of this preview:' above.%s" % (" Try again." if attempt < 2 else ""))
        took = time.time() - began
        self.summary += ["", "The person at the terminal was shown the preview of step %d and asked for its fingerprint. Typed: %s. Time taken: %d seconds" % (self.number, "; then ".join(tries), took)]
        if typed != found[0]:
            print("\nSTOPPED: the fingerprint was not typed. Nothing was written. The sequence can be run again from the start.")
            self.stop("STOPPED: the fingerprint was not typed. Nothing was written.")
            return 1
        if took > 12 * 60:
            print("\nSTOPPED: that preview is now more than 12 minutes old, and a preview is good for 15. Nothing that can write has been run. Run the sequence again from the start.")
            self.stop("STOPPED: the preview was more than 12 minutes old when its fingerprint was typed. Nothing that can write had been run.")
            return 1
        code = typed
        self.wrote = True           # from here on the command that can write is run. If a step that should be refused is not, a comment may have been posted
        self.step("refused-missing", "confirm with no fingerprint. Expected: refused", "confirm", *who, expect=1, words="REFUSED: no confirmation was given")
        changed = tempfile.mkdtemp(prefix="gtq-changed-")      # a copy with the same file name, in a folder of its own. The real request is not touched
        try:
            with open(os.path.join(changed, os.path.basename(self.request)), "w", encoding="utf-8") as f:
                json.dump(dict(self.asked, text="GTQ changed copy (should never be posted)"), f)
            with open(os.path.join(changed, "approved-text.md"), "w", encoding="utf-8") as f:           # so that the copy is a request in every way but its text
                f.write("GTQ changed copy (should never be posted)\n")
            self.step("refused-differs", "confirm a changed copy of the request. Expected: refused", "confirm", "--fingerprint", code, *who, expect=1,
                      words="REFUSED: the change is not the one that was previewed: the request is not the file the preview showed", request=os.path.join(changed, os.path.basename(self.request)))
        finally:
            shutil.rmtree(changed, ignore_errors=True)
        self.step("refused-old", "confirm with the test clock 16 minutes on. Expected: refused", "confirm", "--fingerprint", code, *who, "--pretend-minutes-later", "16", expect=1,
                  words="REFUSED: this preview is too old")
        time.sleep(1.1)             # a preview is named by its fingerprint, which covers the second it was made in
        text = self.step("second-preview", "a second preview of the same request, made before the post. Expected: GitHub is as the first preview saw it", "preview", expect=0,
                         words="PREVIEW. Nothing has been written.")
        second = re.findall(FINGERPRINT, text)
        second_snapshot = re.findall(snapshot % "before", text)
        same = len(second) == 1 and second[0] != code and second_snapshot == first_snapshot
        self.summary.append("  The snapshot of the repository and the issue in this preview is %s. In the first preview it was %s. The same, so GitHub is as it was after the three refused confirmations: %s"
                            % (", ".join(second_snapshot) or "not found", ", ".join(first_snapshot), "yes" if same else "NO"))
        print("    The repository and the issue are as the first preview saw them, after the three refusals: %s" % ("yes" if same else "NO"))
        if not same:
            print("\nSTOPPED: the issue's comments are not as the first preview saw them. The three steps before this one should each have been refused, and each said it was.")
            print("Look at the issue in your browser. DO NOT DELETE ANYTHING. Tell the assistant whether a new comment is on the issue.")
            self.stop("STOPPED: the comments changed before the write.")
            return 1
        self.step("confirmation", "CONFIRM, THE REAL WRITE. Expected: the comment is posted and the issue is read back", "confirm", "--fingerprint", code, *who, "--result", self.result,
                  expect=0, words="ALL DONE: the comment was posted once, and reads back as asked.", show=True)
        try:
            with open(self.result, encoding="utf-8") as f:
                kept = f.read().startswith("# Result record: one comment posted on a GitHub issue")
        except OSError:
            kept = False
        if not kept:
            print("\nSTOPPED: the comment was posted, and the result record was not saved where it should be. DO NOT DELETE ANYTHING. Tell the assistant.")
            self.stop("STOPPED: the comment was posted and the result record was not saved.")
            return 1
        self.step("check", "check: read the issue and the repository's visibility again. Expected: found", "check", "--fingerprint", code, expect=0, words="FOUND: the comment is there", show=True)
        self.step("rerun-preview", "preview again. Expected: nothing to post", "preview", expect=0, words="NOTHING TO POST. Nothing has been written.", absent="Fingerprint of this preview:")
        self.step("rerun-confirm", "confirm again with the used fingerprint. Expected: refused", "confirm", "--fingerprint", code, *who, expect=1, words="REFUSED: the preview %s has been used" % code)
        self.step("refused-preview-made-before-the-post", "confirm the SECOND preview, which was made before the post. Expected: refused, the comment is there now, or the preview is too old by now", "confirm",
                  "--fingerprint", second[0], *who, expect=1, words=("REFUSED: the change is not the one that was previewed: THE ISSUE'S COMMENTS HAVE CHANGED SINCE THE PREVIEW", "REFUSED: this preview is too old"))
        self.step("same-comment-typed-another-way", "preview the same comment typed with other capitals. Expected: found among the issue's comments, nothing to post", "preview", expect=0,
                  words="NOTHING TO POST. Nothing has been written.", absent="Fingerprint of this preview:", request=os.path.join(self.private, "same-comment-typed-another-way.json"))
        print("\nTWO THINGS ONLY YOU CAN CHECK. Open issue %d of the sandbox repository in GitHub, in your browser." % self.asked["issue"])
        answers = []
        for question, what in (("Is the new comment there ONCE, with the text you approved, under YOUR name? Type yes or no: ", "is the new comment there once, with the text approved, under their name"),
                               ("Does GitHub show the repository as Private (the word Private beside its name)? Type yes or no: ", "does GitHub show the repository as Private")):
            try:
                seen = input(question).strip().lower()
            except EOFError:
                seen = ""
            answers.append(seen)
            self.summary += ["", "The person at the terminal was asked to look in their browser: %s? Answered: %s" % (what, seen if seen in ("yes", "no") else "something other than yes or no")]
        found = self.search_for_owner()
        if answers != ["yes", "yes"] or found:
            self.stop("NOT DONE. One write was sent and every step ended as expected, but %s." % ("the owner's name was found in a saved file" if found else "the person looking in the browser did not answer yes to both questions"))
            print("\nNOT DONE. Every step ended as expected, but %s. DO NOT DELETE ANYTHING. Tell the assistant." % (
                "YOUR USERNAME WAS FOUND IN A SAVED FILE: %s. Do not hand anything in" % ", ".join(found) if found else "you did not answer yes to both questions"))
            return 1
        self.stop("DONE. One write was sent: the approved comment, once. Every step ended as expected, the person looking in the browser answered yes to both questions, and the owner's name is in no file this sequence saved under participant/.")
        print("\nDONE. One comment was posted, once. Every step ended as expected. Your username is in no saved file.")
        return 0

    def search_for_owner(self):
        """The files this sequence saved outside the private folder, searched for the owner's name in any capitals.
        Returns the names of the files that hold it."""
        places = [os.path.join(self.logs, name) for name in sorted(os.listdir(self.logs)) if name.startswith("live-")] + [self.result]
        held = []
        for path in places:
            try:
                with open(path, encoding="utf-8") as f:
                    if self.owner.casefold() in f.read().casefold():
                        held.append(os.path.basename(path))
            except OSError:
                pass
        self.summary += ["", "The %d files this sequence saved under participant/ (the live-NN records and the result record) were searched for the owner's name, in any capitals. Found in: %s" % (len(places), ", ".join(held) or "none")]
        return held


if __name__ == "__main__":
    sequence = Sequence("--rehearse" in sys.argv)
    try:
        sys.exit(sequence.main())
    except KeyboardInterrupt:
        print("\nINTERRUPTED BY YOU (Ctrl-C). %s" % ("A STEP MAY HAVE BEEN PART WAY THROUGH A WRITE. DO NOT DELETE ANYTHING. Look at the issue, and tell the assistant." if sequence.wrote
                                                    else "No command that can write had been run. The sequence can be run again."))
        sequence.stop("INTERRUPTED by the person at the terminal during or after step %d.%s" % (sequence.number, " A command that can write had been run." if sequence.wrote else ""))
        sys.exit(1)
    finally:
        if sequence.rehearse:
            shutil.rmtree(sequence.temp, ignore_errors=True)
