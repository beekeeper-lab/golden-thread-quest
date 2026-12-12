#!/usr/bin/env python3
"""The runs against the REAL Trello sandbox board, in order, for the quest trello-add-comment. A PERSON runs this, in
their own terminal, with TRELLO_API_KEY and TRELLO_API_TOKEN set there. The AI assistant does not run it.

    python3 live_run.py

It posts ONE comment on one card of the sandbox board, after you type the fingerprint of the preview you have read.
The card and the text are in participant/context/trello/comment/comment-request.json. The comment mentions nobody.
Trello may still tell the card's members and anyone watching it; the preview says who is on the card.

Only the step called CONFIRM can write to Trello, and only after you type the fingerprint.

    preview with an allowlist that lists no board          refused
    preview a comment with a mention it does not declare   refused, before Trello is asked anything. Nobody is notified
    preview one whose mention follows a full stop          refused, the same way. Made by this script, in no file
    preview a comment that looks like it holds a secret    refused, before Trello is asked anything. The made-up
                                                           password is put together by this script and is in no file
    preview                                                shown to you on screen. Read it
        ... you type the fingerprint, or press Return to stop with nothing written ...
    confirm with no fingerprint                            refused
    confirm a changed copy of the request                  refused. The real request file is not touched
    confirm with the test clock 16 minutes on              refused
    a second preview of the same request                   its snapshot of the card's comments must be the first one's:
                                                           Trello is as it was after the three refusals
    CONFIRM                                                the comment is posted, and the card is read back
    check                                                  the card is read back again
    preview again                                          nothing to post, and no fingerprint
    confirm again with the used fingerprint                refused
    confirm the SECOND preview, made before the post       refused: the comments have changed, and the comment is there
    preview the same comment typed with other capitals     nothing to post: it is found among the card's comments

The confirm steps other than CONFIRM are run with the command that CAN write, and are expected to be refused before
anything is sent. If one of them were not refused it would post a comment: the one you approved, or, for the changed
copy, a text that says it should never be posted. Each is refused by a check that is tested against the made-up
Trello; this sequence is where those checks meet the real one. From the first of them on, a step that does not end as
expected stops the sequence with the words A WRITE MAY HAVE BEEN SENT.

A step passes only if it ends with the status expected AND a line of its output begins with the words expected.

Each step's output is saved under logs/ as live-NN-*.txt. Other people's text (the board's, list's and card's names,
the comments already on the card, usernames, and the account's id) is shown to you on screen and is NOT in the
saved copies. The state folder is local-data/trello-add-comment/state, which Git ignores. If a step does not end as
expected, the sequence stops. If you take more than 15 minutes to read the preview, CONFIRM is refused as too old and
nothing is written: tell the assistant, and the sequence is run again from the start.

At the end you are asked one thing only you can see: whether the comment is on the card in your browser. Your answer
is saved with the record of the steps, logs/live-run-summary.txt, which gives each step's command, exit status and
time. Any answer but yes ends the sequence as NOT DONE.

The name given with the confirmation is the fixed words "the participant": the records hold no person's name. The
fingerprint you type is passed by this script to the confirm steps. The saved records do not hold the account's id,
so that the comment is under your name is shown by the tool's own read-back (the writer is the token's member) and
by your answer at the end.

--rehearse runs the same sequence against the made-up Trello in a temporary folder, saving nothing in the repository.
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
SKILL = os.path.join(PARTICIPANT, "skills", "trello-add-comment")
TOOL = os.path.join(SKILL, "comment.py")
CONTEXT = os.path.join(PARTICIPANT, "context", "trello")
PERSON = "the participant"
TELLING = ("REFUSED", "NOTHING TO POST", "A PERSON NEEDS", "FOUND", "NOT AS ASKED", "STOPPED", "ALL DONE")


class Sequence:
    def __init__(self, rehearse):
        self.rehearse, self.number, self.wrote, self.summary = rehearse, 0, False, []
        real = os.path.join(CONTEXT, "comment")
        if rehearse:
            self.temp = tempfile.mkdtemp(prefix="gtq-rehearsal-")
            self.source, self.state, self.logs = "fake", os.path.join(self.temp, "state"), os.path.join(self.temp, "logs")
            self.requests = os.path.join(self.temp, "comment")
            os.makedirs(self.requests)
            os.makedirs(self.logs)
            for name in ("comment-request.json", "undeclared-mention.json", "same-comment-typed-another-way.json"):       # the real requests, with the made-up Trello's card
                with open(os.path.join(real, name), encoding="utf-8") as f:
                    asked = json.load(f)
                asked["card"] = "fakeC001"
                with open(os.path.join(self.requests, name), "w", encoding="utf-8") as f:
                    json.dump(asked, f)
            self.allowlist = os.path.join(SKILL, "fixtures", "fake-allowlist.json")
            self.result = os.path.join(self.temp, "result.md")
        else:
            self.source, self.state, self.logs = "live", os.path.join(REPO, "local-data", "trello-add-comment", "state"), os.path.join(ATTEMPT, "logs")
            self.requests, self.allowlist = real, os.path.join(CONTEXT, "new-card", "sandbox-allowlist.json")
            self.result = os.path.join(CONTEXT, "results", "add-comment.md")
        self.request = os.path.join(self.requests, "comment-request.json")
        self.empty = os.path.join(real, "empty-allowlist.json")
        with open(self.request, encoding="utf-8") as f:
            self.asked = json.load(f)

    def step(self, name, what, command, *extra, expect, words, show=False, request=None, allowlist=None, absent=None):
        """Runs one command, saves its output, and stops the sequence if it did not end as expected."""
        self.number += 1
        log = os.path.join(self.logs, "live-%02d-%s.txt" % (self.number, name))
        args = [sys.executable, "-B", TOOL, command, "--source", self.source, "--state", self.state, "--log", log]
        if command in ("preview", "confirm"):
            args += ["--request", request or self.request, "--allowlist", allowlist or self.allowlist]
        done = subprocess.run(args + list(extra), capture_output=True, text=True, stdin=None)
        shown = " ".join(a if " " not in a else '"%s"' % a for a in ["python3"] + args[2:] + list(extra))
        for path, word in ((os.path.dirname(request) if request and not request.startswith(self.requests) else None, "$CHANGED"), (self.state, "$STATE"), (PARTICIPANT + os.sep, ""), (REPO + os.sep, "../")):
            shown = shown.replace(path, word) if path else shown
        if self.rehearse:
            shown = shown.replace(self.temp, "$TEMP")
        self.summary += ["", "Step %d. %s" % (self.number, what), "  $ %s" % shown,
                         "  at %s. Exit status: %d. Expected: %d, and a line beginning: %s" % (datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"), done.returncode, expect, words)]
        print("\n--- step %d: %s" % (self.number, what))
        if show:
            print(done.stdout)
        else:
            telling = [line.strip() for line in done.stdout.split("\n") if line.startswith(TELLING)]
            print("    " + (telling[0][:300] if telling else "(no line beginning REFUSED, NOTHING TO POST or FOUND)"))
        print("    exit status %d. Saved as logs/%s" % (done.returncode, os.path.basename(log)))
        said = any(line.startswith(words) for line in done.stdout.split("\n"))       # at the start of a line: never inside someone's text, which is shown indented
        if absent and any(line.startswith(absent) for line in done.stdout.split("\n")):
            said = False
        self.summary.append("  As expected: %s" % ("yes" if done.returncode == expect and said else "NO"))
        if done.returncode != expect or not said:
            print("\nSTOPPED: this step was expected to end with status %d and to say: %s" % (expect, words))
            print("It ended with status %d%s. Nothing more is run." % (done.returncode, "" if said else ", and did not say that (or said something it should not)"))
            if self.wrote:
                print("A COMMAND THAT CAN WRITE HAS BEEN RUN IN THIS SEQUENCE, SO A WRITE MAY HAVE BEEN SENT. Look at the card in your browser.")
                print("DO NOT DELETE ANYTHING, and do not run this again. Tell the assistant which step stopped and whether a new comment is on the card.")
            else:
                print("No write was sent by this sequence. Tell the assistant which step stopped. It can be run again once the cause is put right.")
            self.stop("STOPPED at step %d.%s" % (self.number, " A command that can write had been run by then, so a write may have been sent." if self.wrote else " No command that can write had been run."))
            sys.exit(1)
        return done.stdout

    def stop(self, last):
        """Saves the record of the steps: each one's command, time and exit status. No output of the tool is in it."""
        head = ["The steps of the real run, in order" if not self.rehearse else "A rehearsal against the made-up Trello",
                "trello-add-comment, attempt trello-attempt-010. Written by scripts/live_run.py as it ran. The output of each step is in its own file, logs/live-NN-*.txt.",
                "$STATE is local-data/trello-add-comment/state, which Git ignores. $CHANGED is a temporary folder. No key, token or address is in a command: they come from the environment."]
        with open(os.path.join(self.logs, "live-run-summary.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(head + self.summary + ["", last]) + "\n")

    def main(self):
        if os.path.exists(os.path.join(self.state, "written")) and os.listdir(os.path.join(self.state, "written")):
            print("STOPPED: an earlier run of this sequence already began writing. Nothing was run. DO NOT DELETE ANYTHING. Tell the assistant.")
            return 1
        os.makedirs(self.state, exist_ok=True)
        self.step("refused-allowlist", "preview with an allowlist that lists no board. Expected: refused", "preview", expect=1, words="REFUSED: the card ", allowlist=self.empty)
        self.step("refused-undeclared-mention", "preview a comment with a mention the request does not declare. Expected: refused before Trello is asked", "preview", expect=1,
                  words="REFUSED: THE TEXT HOLDS A MENTION THE REQUEST DOES NOT DECLARE", request=os.path.join(self.requests, "undeclared-mention.json"))
        private = tempfile.mkdtemp(prefix="gtq-private-")       # two requests made here, in no file of the repository: one that looks like it holds a secret, one whose mention follows a full stop
        try:
            with open(os.path.join(private, "mention-after-a-full-stop.json"), "w", encoding="utf-8") as f:
                json.dump(dict(self.asked, text="Thanks.@gtq_nobody_made_up"), f)
            self.step("refused-mention-after-a-full-stop", "preview a comment whose undeclared mention stands directly after a full stop. Expected: refused before Trello is asked", "preview", expect=1,
                      words="REFUSED: THE TEXT HOLDS A MENTION THE REQUEST DOES NOT DECLARE: @gtq_nobody_made_up", request=os.path.join(private, "mention-after-a-full-stop.json"))
            with open(os.path.join(private, "looks-like-a-secret.json"), "w", encoding="utf-8") as f:
                json.dump(dict(self.asked, text="Sign in with this.\n" + "pass" + "word: " + "made-up-" + "not-real-1"), f)
            self.step("refused-looks-like-a-secret", "preview a comment that looks like it holds a secret. Expected: refused before Trello is asked", "preview", expect=1,
                      words="REFUSED: THE TEXT HOLDS SOMETHING THAT LOOKS LIKE A SECRET", request=os.path.join(private, "looks-like-a-secret.json"))
        finally:
            shutil.rmtree(private, ignore_errors=True)
        text = self.step("preview", "the preview. READ IT: the card, the text, who is notified, where the text came from, who can read it", "preview", expect=0,
                         words="PREVIEW. Nothing has been written.", show=True)
        found = re.findall(r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$", text)       # a line of its own: never text inside a title or an item, which is shown indented
        first_snapshot = re.findall(r"(?m)^Snapshot of the card's comments, as Trello returned them, after the preview:  ([0-9a-f]{16})$", text)
        if len(found) != 1 or len(first_snapshot) != 1:
            print("\nSTOPPED: the preview issued no fingerprint, so there is nothing to confirm. Nothing was written. Tell the assistant what it says.")
            self.stop("STOPPED: the preview issued no fingerprint.")
            return 1
        if not os.path.isdir(os.path.dirname(self.result)) or os.path.islink(self.result):
            print("\nSTOPPED: the folder for the result record is not there. Nothing was written. Tell the assistant.")
            self.stop("STOPPED: the folder for the result record is not there.")
            return 1
        print("\n" + "=" * 78)
        print("The next steps include ONE REAL WRITE: the comment shown above is posted on the card shown above.")
        print("If the preview is right, type its fingerprint and press Return. To stop with nothing written, just press Return.")
        try:
            typed = input("Fingerprint: ").strip().lower()
        except EOFError:
            typed = ""
        self.summary += ["", "The person at the terminal was shown the preview of step %d and asked for its fingerprint. Typed: %s" % (
            self.number, "the fingerprint of that preview, %s" % found[0] if typed == found[0] else "nothing" if not typed else "something else")]
        if typed != found[0]:
            print("\nSTOPPED: %s. Nothing was written." % ("nothing was typed" if not typed else "what was typed is not this preview's fingerprint"))
            self.stop("STOPPED: the fingerprint was not typed. Nothing was written.")
            return 1
        code, who = typed, ["--confirmed-by", PERSON]
        self.wrote = True           # from here on the command that can write is run. If a step that should be refused is not, a comment may have been posted
        self.step("refused-missing", "confirm with no fingerprint. Expected: refused", "confirm", *who, expect=1, words="REFUSED: no confirmation was given")
        changed = tempfile.mkdtemp(prefix="gtq-changed-")      # a copy with the same file name, in a folder of its own. The real request is not touched
        try:
            with open(os.path.join(changed, os.path.basename(self.request)), "w", encoding="utf-8") as f:
                json.dump(dict(self.asked, text="GTQ changed copy (should never be posted)"), f)
            self.step("refused-differs", "confirm a changed copy of the request. Expected: refused", "confirm", "--fingerprint", code, *who, expect=1,
                      words="REFUSED: the change is not the one that was previewed: the request is not the file the preview showed", request=os.path.join(changed, os.path.basename(self.request)))
        finally:
            shutil.rmtree(changed, ignore_errors=True)
        self.step("refused-stale", "confirm with the test clock 16 minutes on. Expected: refused", "confirm", "--fingerprint", code, *who, "--pretend-minutes-later", "16", expect=1,
                  words="REFUSED: this preview is too old")
        time.sleep(1.1)             # a preview is named by its fingerprint, which covers the second it was made in
        text = self.step("second-preview", "a second preview of the same request, made before the post. Expected: Trello is as the first preview saw it", "preview", expect=0,
                         words="PREVIEW. Nothing has been written.")
        second = re.findall(r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$", text)
        second_snapshot = re.findall(r"(?m)^Snapshot of the card's comments, as Trello returned them, before the preview: ([0-9a-f]{16})$", text)
        same = len(second) == 1 and second[0] != code and second_snapshot == first_snapshot
        self.summary.append("  The snapshot of the card's comments in this preview is %s. In the first preview it was %s. The same, so Trello is as it was after the three refused confirmations: %s"
                            % (", ".join(second_snapshot) or "not found", ", ".join(first_snapshot), "yes" if same else "NO"))
        print("    The card's comments are as the first preview saw them, after the three refusals: %s" % ("yes" if same else "NO"))
        if not same:
            print("\nSTOPPED: the card's comments are not as the first preview saw them. The three steps before this one should each have been refused, and each said it was.")
            print("Look at the card in your browser. DO NOT DELETE ANYTHING. Tell the assistant whether a new comment is on the card.")
            self.stop("STOPPED: the comments changed before the write.")
            return 1
        self.step("confirmation", "THE REAL WRITE. Expected: the comment is posted and the card is read back", "confirm", "--fingerprint", code, *who, "--result", self.result,
                  expect=0, words="ALL DONE: the comment was posted once, and reads back as asked.", show=True)
        try:
            with open(self.result, encoding="utf-8") as f:
                kept = f.read().startswith("# Result record: one comment posted on a Trello card")
        except OSError:
            kept = False
        if not kept:
            print("\nSTOPPED: the comment was posted, and the result record was not saved where it should be. DO NOT DELETE ANYTHING. Tell the assistant.")
            self.stop("STOPPED: the comment was posted and the result record was not saved.")
            return 1
        self.step("check", "check: read the card back again. Expected: found", "check", "--fingerprint", code, expect=0, words="FOUND: the comment is there", show=True)
        self.step("rerun-preview", "preview again. Expected: nothing to post", "preview", expect=0, words="NOTHING TO POST. Nothing has been written.", absent="Fingerprint of this preview:")
        self.step("rerun-confirm", "confirm again with the used fingerprint. Expected: refused", "confirm", "--fingerprint", code, *who, expect=1, words="REFUSED: the preview %s has been used" % code)
        self.step("stale-confirm", "confirm the SECOND preview, which was made before the post. Expected: refused, the comments have changed and the comment is there now", "confirm",
                  "--fingerprint", second[0], *who, expect=1, words="REFUSED: the change is not the one that was previewed: THE CARD'S COMMENTS HAVE CHANGED SINCE THE PREVIEW")
        self.step("same-comment-typed-another-way", "preview the same comment typed with other capitals. Expected: found among the card's comments, nothing to post", "preview", expect=0,
                  words="NOTHING TO POST. Nothing has been written.", absent="Fingerprint of this preview:", request=os.path.join(self.requests, "same-comment-typed-another-way.json"))
        print("\nONE THING ONLY YOU CAN CHECK. Open the card in Trello, in your browser, and look at its comments.")
        try:
            seen = input("Is the new comment there ONCE, with the text you approved, under YOUR name? Type yes or no: ").strip().lower()
        except EOFError:
            seen = ""
        self.summary += ["", "The person at the terminal was asked to look at the card in their browser: is the new comment there once, with the text approved, under their name? Answered: %s"
                         % (seen if seen in ("yes", "no") else "something other than yes or no")]
        if seen != "yes":
            self.stop("NOT DONE. One write was sent and every step ended as expected, but the person looking at the card did not answer yes.")
            print("\nNOT DONE. Every step ended as expected, but you did not answer yes. DO NOT DELETE ANYTHING. Tell the assistant what you see on the card.")
            return 1
        self.stop("DONE. One write was sent: the approved comment, once. Every step ended as expected, and the person looking at the card answered yes.")
        print("\nDONE. One comment was posted, once. Every step ended as expected.")
        return 0


if __name__ == "__main__":
    sequence = Sequence("--rehearse" in sys.argv)
    try:
        sys.exit(sequence.main())
    finally:
        if sequence.rehearse:
            shutil.rmtree(sequence.temp, ignore_errors=True)
