#!/usr/bin/env python3
"""The runs against the REAL Trello sandbox board, in order, for the quest trello-update-card. A PERSON runs this, in
their own terminal, with TRELLO_API_KEY and TRELLO_API_TOKEN set there. The AI assistant does not run it.

    python3 live_run.py

It changes a few fields of ONE card of the sandbox board, after you type the fingerprint of the preview you have
read. The card and the changes are in participant/context/trello/update/update-request.json. That request must set
the due date, because one step asks you to change the due date by hand and shows the tool noticing.

Only the step called CONFIRM writes to Trello, and only after you type the fingerprint.

    preview with an allowlist that lists no board            refused
    preview a request that would also move the card           refused: unsupported. Made by this script, in no file
    preview a request that would tick "due complete"          refused: an unsupported field
    preview a request that gives a list of cards              refused, before Trello is asked anything
    preview a request that adds a label the board lacks       refused: this tool never makes a label
    FIRST PREVIEW                                             shown to you. It is NOT the one that is written
    confirm it with no fingerprint                            refused
    confirm a changed copy of the request                     refused. The real request file is not touched
    confirm it with the test clock 16 minutes on              refused
    confirm it with an allowlist that lists no board          refused
    preview again                                             its snapshot of the board must be the first one's:
                                                              Trello is as it was after the four refusals
        ... YOU change the card's due date by hand, in your browser, and press Return ...
    preview again                                             only to see that the due date really did change
    confirm the FIRST PREVIEW                                 refused: THE DUE DATE HAS CHANGED IN TRELLO SINCE THE
                                                              PREVIEW. This is the stale run
    SECOND PREVIEW                                            shown to you. Read it: its OLD due date is yours
        ... you type its fingerprint, or press Return to stop with nothing written ...
    CONFIRM                                                   the changes are written, and the card is read back
    confirm again with the same fingerprint                   already written: nothing is sent
    preview again                                             nothing to change, and no fingerprint

The confirm steps other than CONFIRM are run with the command that CAN write, and are expected to be refused before
anything is sent. If one of them were not refused it would make the changes of the first preview. Each is refused by
a check that is tested against the made-up Trello; this sequence is where those checks meet the real one. The
confirmation of the first preview after your change by hand is run only once this script has seen, in a new preview,
that the due date is no longer what the first preview showed. If one of those confirm steps does not end as expected,
the sequence stops with the words A WRITE MAY HAVE BEEN SENT. A preview cannot write: if a preview does not end as
expected, the sequence stops and says that no write was sent.

DO NOT PRESS CTRL-C WHILE THE STEP CALLED "THE REAL WRITE" IS RUNNING. It would stop the tool before it reads the card
back. If that happens, do not run this again: tell the assistant.

A step passes only if it ends with the status expected AND a line of its output begins with the words expected.

Each step's output is saved under logs/ as live-NN-*.txt. Other people's text (the board's name, the list's name, the
card's old title, and the account's id) is shown to you on screen and is NOT in the saved copies. THE NEW NAME AND THE
LABEL'S NAME, which you wrote in the request, ARE saved. The state folder is local-data/trello-update-card/state,
which Git ignores; this script asks Git that before it does anything. It holds the old values in full.

At the end you are asked one thing only you can see: what the card shows in your browser. Your answer is saved with
the record of the steps, logs/live-run-summary.txt. Any answer but yes ends the sequence as NOT DONE.

The name given with the confirmation is the fixed words "the participant": the records hold no person's name. The
fingerprint you type is passed by this script to CONFIRM. Typing it shows that someone was at the terminal and chose
to go on; it cannot show that the preview was read. The summary records the checksum of the tool that ran.

--rehearse runs the same sequence against the made-up Trello in a temporary folder, saving nothing in the repository.
In a rehearsal the change "by hand" is made by this script, as the made-up board's admin, and the questions are
answered for you unless --ask is given too.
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
SKILL = os.path.join(PARTICIPANT, "skills", "trello-update-card")
TOOL = os.path.join(SKILL, "update.py")
CONTEXT = os.path.join(PARTICIPANT, "context", "trello")
PERSON = "the participant"
READING_MINUTES = 10
TELLING = ("REFUSED", "NOTHING TO CHANGE", "A PERSON NEEDS", "ALREADY WRITTEN", "NOTHING WAS SENT", "STOPPED", "ALL DONE")
SNAPSHOT = r"(?m)^Snapshot of the board, as Trello returned it, %s the preview: +([0-9a-f]{16})$"
FINGERPRINT = r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$"
OLD_DUE = r"(?m)^CHANGE [0-9]+\. THE DUE DATE\.\n  OLD  (\S+)$"
RESULT_HEAD = "# Result record: fields of one Trello card changed\n"


class Sequence:
    def __init__(self, rehearse, asks):
        self.rehearse, self.asks, self.number, self.wrote, self.summary = rehearse, asks or not rehearse, 0, False, []
        real = os.path.join(CONTEXT, "update")
        if rehearse:
            self.temp = tempfile.mkdtemp(prefix="gtq-rehearsal-")
            self.source, self.state, self.logs = "fake", os.path.join(self.temp, "state"), os.path.join(self.temp, "logs")
            os.makedirs(self.logs)
            fixtures = os.path.join(SKILL, "fixtures")
            self.request, self.allowlist, self.empty = os.path.join(fixtures, "three-fields.json"), os.path.join(fixtures, "fake-allowlist.json"), os.path.join(fixtures, "empty-allowlist.json")
            self.result = os.path.join(self.temp, "result.md")
        else:
            self.source, self.state, self.logs = "live", os.path.join(REPO, "local-data", "trello-update-card", "state"), os.path.join(ATTEMPT, "logs")
            self.request, self.allowlist, self.empty = os.path.join(real, "update-request.json"), os.path.join(CONTEXT, "new-card", "sandbox-allowlist.json"), os.path.join(CONTEXT, "move", "empty-allowlist.json")
            self.result = os.path.join(CONTEXT, "results", "update-card.md")
        self.asked = None
        try:
            with open(self.request, encoding="utf-8") as f:
                self.asked = json.load(f)
            with open(TOOL, "rb") as f:
                self.tool_sha = hashlib.sha256(f.read()).hexdigest()
        except (OSError, ValueError):
            self.asked = None

    def step(self, name, what, command, *extra, expect, words, show=False, request=None, allowlist=None, absent=None, contains=None, soft=False):
        """Runs one command, saves its output, and stops the sequence if it did not end as expected. With `soft`, a
        step that did not end as expected does not stop the sequence: its output is returned, and the caller decides."""
        self.number += 1
        log = os.path.join(self.logs, "live-%02d-%s.txt" % (self.number, name))
        args = [sys.executable, "-B", TOOL, command, "--source", self.source, "--state", self.state, "--log", log, "--request", request or self.request, "--allowlist", allowlist or self.allowlist]
        done = subprocess.run(args + list(extra), capture_output=True, text=True, stdin=None)
        shown = " ".join(a if " " not in a else '"%s"' % a for a in ["python3"] + args[2:] + list(extra))
        for path, word in ((os.path.dirname(request) if request else None, "$MADE"), (self.state, "$STATE"), (PARTICIPANT + os.sep, ""), (REPO + os.sep, "../")):
            shown = shown.replace(path, word) if path else shown
        if self.rehearse:
            shown = shown.replace(self.temp, "$TEMP")
        self.summary += ["", "Step %d. %s" % (self.number, what), "  $ %s" % shown,
                         "  at %s. Exit status: %d. Expected: %d, and a line beginning: %s%s" % (datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"), done.returncode, expect, words,
                                                                                    " and holding: %s" % contains if contains else "")]
        print("\n--- step %d: %s" % (self.number, what))
        if show:
            print(done.stdout)
        else:
            telling = [line.strip() for line in done.stdout.split("\n") if line.startswith(TELLING)]
            print("    " + (telling[0][:300] if telling else "(no line beginning with one of the words looked for)"))
        print("    exit status %d. Saved as logs/%s" % (done.returncode, os.path.basename(log)))
        if done.stderr.strip():             # an error of the program itself. Shown, and not saved: it can hold the path of a home folder
            print("    THE STEP ALSO WROTE %d LINES TO ITS ERROR OUTPUT. They are shown here and are not saved:" % len(done.stderr.strip().split("\n")))
            print("\n".join("      " + line for line in done.stderr.strip().split("\n")[-12:]))
            self.summary.append("  The step also wrote %d lines to its error output, which were shown on screen and are not saved." % len(done.stderr.strip().split("\n")))
        said = any(line.startswith(words) for line in done.stdout.split("\n"))       # at the start of a line: never inside someone's text, which is shown indented
        if absent and any(line.startswith(absent) for line in done.stdout.split("\n")):
            said = False
        if contains and not any(line.startswith(words) and contains in line for line in done.stdout.split("\n")):
            said = False
        if not os.path.isfile(log):          # the tool could not save its output, and says so only in a note at the end
            said = False
            print("    THE OUTPUT OF THIS STEP WAS NOT SAVED where it should be.")
            self.summary.append("  The output of this step was NOT saved.")
        self.summary.append("  As expected: %s" % ("yes" if done.returncode == expect and said else "NO"))
        if soft and (done.returncode != expect or not said):
            return ""
        if done.returncode != expect or not said:
            refused_write = name == "confirmation" and done.returncode == 1 and any(line.startswith("REFUSED: Trello answered ") and "the card holds none of the values asked for" in line for line in done.stdout.split("\n"))
            print("\nSTOPPED: this step was expected to end with status %d and to say: %s" % (expect, words))
            print("It ended with status %d%s. Nothing more is run." % (done.returncode, "" if said else ", and did not say that (or said something it should not)"))
            if refused_write:
                print("TRELLO REFUSED THE FIRST WRITE, and the tool read the card afterwards, four times, and found none of the new values on it.")
                print("LOOK AT THE CARD in your browser all the same, and tell the assistant what the line beginning REFUSED says and what the card shows. Do not run this again until then.")
                self.stop("STOPPED at step %d. Trello refused the first write, and the card was read back with none of the new values." % self.number)
            elif self.wrote and command != "confirm":
                print("THIS STEP WAS A PREVIEW, WHICH CANNOT WRITE. Each earlier step that could write ended refused, as expected, so no write was sent by this sequence.")
                print("Tell the assistant which step stopped and what it says. This sequence can be run again once the cause is put right.")
                self.stop("STOPPED at step %d, a preview, which cannot write. Every earlier step that could write had ended refused, as expected. No write was sent." % self.number)
            elif self.wrote:
                if done.returncode == 1 and any(line.startswith("REFUSED: ") for line in done.stdout.split("\n")):
                    print("The step itself says it was REFUSED and that nothing was written. Because it was run with the command that can write, this is still treated as below.")
                print("A COMMAND THAT CAN WRITE HAS BEEN RUN IN THIS SEQUENCE, SO A WRITE MAY HAVE BEEN SENT. Look at the card in your browser.")
                print("DO NOT CHANGE ANYTHING BACK, and do not run this again. Tell the assistant which step stopped and what the card shows.")
                self.stop("STOPPED at step %d. A command that can write had been run by then, so a write may have been sent." % self.number)
            else:
                print("No write was sent by this sequence. Tell the assistant which step stopped. It can be run again once the cause is put right.")
                self.stop("STOPPED at step %d. No command that can write had been run." % self.number)
            sys.exit(1)
        return done.stdout

    def stop(self, last):
        """Saves the record of the steps: each one's command, time and exit status. No output of the tool is in it."""
        head = ["The steps of the real run, in order" if not self.rehearse else "A rehearsal against the made-up Trello",
                "trello-update-card, attempt trello-attempt-016. Written by scripts/live_run.py as it ran. The output of each step is in its own file, logs/live-NN-*.txt.",
                "$STATE is local-data/trello-update-card/state, which Git ignores. $MADE is a temporary folder for requests this script makes. No key or token is in a command: they come from the environment."]
        with open(os.path.join(self.logs, "live-run-summary.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(head + self.summary + ["", last]) + "\n")

    def began_writing(self):
        """True if an earlier run of this sequence left a record of a write that Trello did not plainly refuse."""
        folder = os.path.join(self.state, "written")
        if not os.path.isdir(folder):
            return False
        for name in os.listdir(folder):
            try:
                with open(os.path.join(folder, name), encoding="utf-8") as f:
                    status = json.load(f).get("status")
            except (OSError, ValueError, AttributeError):
                return True
            if not (isinstance(status, str) and status.startswith("Trello refused it (")):
                return True
        return False

    def made(self, folder, name, whole):
        path = os.path.join(folder, name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(whole, f)
        return path

    def ask(self, prompt, rehearsed=""):
        """What the person types. Nothing, if the terminal has gone or Ctrl-C is pressed: the sequence then ends in an orderly way."""
        if not self.asks:
            print(prompt + rehearsed + "    (answered by the rehearsal)")
            return rehearsed
        try:
            return input(prompt).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("")
            return ""

    def main(self):
        asked = self.asked
        if not isinstance(asked, dict) or not isinstance(asked.get("card"), str):
            print("STOPPED: the request file is not there, or cannot be read. Nothing was run. It is:\n  %s" % os.path.relpath(self.request, REPO))
            return 1
        due = asked.get("set", {}).get("due") if isinstance(asked.get("set"), dict) else None
        plain = (isinstance(due, str) and due != "none" and set(asked) == {"card", "set", "add_labels"} and set(asked["set"]) == {"name", "due"}
                 and isinstance(asked["add_labels"], list) and len(asked["add_labels"]) == 1)
        if not plain:
            print("STOPPED: this sequence is for a request that sets the name and the due date and adds one label, and asks for nothing else. The request says otherwise. Nothing was run. Tell the assistant.")
            return 1
        self.summary += ["", "The tool that was run: skills/trello-update-card/update.py, sha256 %s." % self.tool_sha]
        if not self.rehearse:
            ignored = subprocess.run(["git", "-C", REPO, "check-ignore", "-q", os.path.join("local-data", "trello-update-card", "state", "x")]).returncode == 0
            self.summary += ["", "Before anything else, Git was asked whether it ignores local-data/trello-update-card/state: %s" % ("yes" if ignored else "NO")]
            if not ignored:
                print("STOPPED: Git does not ignore local-data/trello-update-card/state, where this run keeps its state. Nothing was run. Tell the assistant.")
                return 1
        if not os.path.isdir(os.path.dirname(self.result)) or os.path.islink(self.result):
            print("STOPPED: the folder for the result record is not there. Nothing was run. Tell the assistant.")
            return 1
        if os.path.exists(self.result):
            with open(self.result, "rb") as f:
                if not f.read(200).startswith(RESULT_HEAD.encode("utf-8")):
                    print("STOPPED: a file is already where the result record goes, and it is not a result record of this tool. Nothing was run. Tell the assistant.")
                    return 1
        if self.began_writing():
            print("STOPPED: an earlier run of this sequence already began writing. Nothing was run. DO NOT CHANGE ANYTHING BACK. Tell the assistant.")
            return 1
        os.makedirs(self.state, exist_ok=True)
        self.step("refused-allowlist", "preview with an allowlist that lists no board. Expected: refused", "preview", expect=1, words="REFUSED: the card ", contains="which is not on the sandbox allowlist", allowlist=self.empty)
        made = tempfile.mkdtemp(prefix="gtq-made-")       # requests made here, in no file of the repository. Each has its own name, so that none can be confirmed as another
        try:
            self.step("refused-unsupported", "preview a request that would also move the card to another list. Expected: refused, unsupported", "preview", expect=1,
                      words='REFUSED: UNSUPPORTED: the request has "idList"', request=self.made(made, "also-moves-the-card.json", dict(asked, idList="0" * 24)))
            self.step("refused-unsupported-field", "preview a request that would tick \"due complete\". Expected: refused, an unsupported field", "preview", expect=1,
                      words="REFUSED: UNSUPPORTED FIELD: 'set' names \"dueComplete\"", request=self.made(made, "ticks-due-complete.json", {"card": asked["card"], "set": {"dueComplete": True}}))
            self.step("refused-bulk", "preview a request that gives a list of cards. Expected: refused before Trello is asked", "preview", expect=1, words="REFUSED: ONE REQUEST CHANGES ONE CARD",
                      request=self.made(made, "bulk.json", [asked, asked]))
            self.step("refused-no-such-label", "preview a request that adds a label the board does not have. Expected: refused, this tool never makes a label", "preview", expect=1,
                      words='REFUSED: THE LABEL "GTQ no such label" IS NOT ON THE BOARD', request=self.made(made, "no-such-label.json", {"card": asked["card"], "add_labels": ["GTQ no such label"]}))
        finally:
            shutil.rmtree(made, ignore_errors=True)
        text = self.step("first-preview", "THE FIRST PREVIEW. It shows the old and the new value of each field. It is NOT the one that will be written", "preview", expect=0,
                         words="PREVIEW. Nothing has been written.", show=True)
        first_at = time.time()
        first, first_snapshot, first_due = re.findall(FINGERPRINT, text), re.findall(SNAPSHOT % "after", text), re.findall(OLD_DUE, text)
        if len(first) != 1 or len(first_snapshot) != 1 or len(first_due) != 1:
            print("\nSTOPPED: the preview issued no fingerprint, or shows no change to the due date, so the rest cannot be run. Nothing was written. Tell the assistant what it says.")
            self.stop("STOPPED: the first preview issued no fingerprint, or shows no change to the due date.")
            return 1
        code, who = first[0], ["--confirmed-by", PERSON]
        self.wrote = True           # from here on the command that can write is run. If a step that should be refused is not, the card may have been changed
        self.step("refused-missing", "confirm with no fingerprint. Expected: refused", "confirm", *who, expect=1, words="REFUSED: no confirmation was given. A confirmation names the fingerprint of the preview it approves")
        other = "2026-12-31T12:00:00Z" if due != "2026-12-31T12:00:00Z" else "2026-12-30T12:00:00Z"
        changed = tempfile.mkdtemp(prefix="gtq-changed-")      # a copy with the same file name, in a folder of its own. The real request is not touched
        try:
            self.step("refused-differs", "confirm a changed copy of the request, with another due date. Expected: refused", "confirm", "--fingerprint", code, *who, expect=1,
                      words="REFUSED: the change is not the one that was previewed: the request is not the file the preview showed",
                      request=self.made(changed, os.path.basename(self.request), dict(asked, set=dict(asked["set"], due=other))))
        finally:
            shutil.rmtree(changed, ignore_errors=True)
        self.step("refused-expired", "confirm with the test clock 16 minutes on. Expected: refused", "confirm", "--fingerprint", code, *who, "--pretend-minutes-later", "16", expect=1,
                  words="REFUSED: this preview is too old")
        self.step("refused-allowlist-confirm", "confirm the first preview with an allowlist that lists no board. Expected: refused, the board is not on the allowlist", "confirm", "--fingerprint", code, *who, expect=1,
                  words="REFUSED: worked out again against Trello, the request can no longer be made as previewed: the card ", contains="which is not on the sandbox allowlist", allowlist=self.empty)
        time.sleep(1.1)             # a preview is named by its fingerprint, which covers the second it was made in
        text = self.step("unchanged-preview", "preview again, after the four refused confirmations. Expected: Trello is as the first preview saw it", "preview", expect=0, words="PREVIEW. Nothing has been written.")
        same = re.findall(SNAPSHOT % "before", text) == first_snapshot and re.findall(FINGERPRINT, text) not in ([], first)
        self.summary.append("  The snapshot of the board in this preview is %s. In the first preview it was %s. The same, so Trello is as it was after the four refused confirmations: %s"
                            % (", ".join(re.findall(SNAPSHOT % "before", text)) or "not found", ", ".join(first_snapshot), "yes" if same else "NO"))
        print("    The board is as the first preview saw it, after the four refusals: %s" % ("yes" if same else "NO"))
        if not same:
            print("\nSTOPPED: the board is not as the first preview saw it. The four steps before this one should each have been refused, and each said it was.")
            print("Someone may have changed the board, or a write may have been sent. Look at the card in your browser. DO NOT CHANGE ANYTHING BACK. Tell the assistant what it shows.")
            self.stop("STOPPED: the board changed before the stale run.")
            return 1

        print("\n" + "=" * 78)
        print("NOW YOU CHANGE THE CARD BY HAND, to play the teammate who moves a date after the preview was made.")
        print("In your browser, open the card shown above and set its due date to ANY OTHER date and time:")
        print("  not the one it has now (%s), and not the one the request asks for (%s)." % (first_due[0], due))
        if self.rehearse:
            subprocess.run([sys.executable, "-B", os.path.join(SKILL, "fake_trello.py"), "edit", "--state", self.state, "due", asked["card"], "2026-12-09T09:00:00.000Z"], capture_output=True, text=True)
        self.ask("When you have saved the new date in Trello, press Return here: ")
        time.sleep(1.1)
        text = self.step("after-the-change-by-hand", "preview again, only to see whether the due date changed. Expected: its OLD due date is not the first preview's", "preview", expect=0, words="PREVIEW. Nothing has been written.", soft=True)
        now_due = re.findall(OLD_DUE, text)
        moved = len(now_due) == 1 and now_due[0] not in (first_due[0], due)
        self.summary.append("  The person was asked to change the card's due date by hand. The first preview's OLD due date was %s. This preview's is %s. Changed: %s" % (first_due[0], ", ".join(now_due) or "not found", "yes" if moved else "NO"))
        if not moved or time.time() - first_at > READING_MINUTES * 60:
            print("\nSTOPPED: %s. NOTHING WAS WRITTEN, and the confirmation that should be refused was NOT run. This sequence can be run again." % (
                "the due date Trello gives is still what the first preview saw, or is already the one the request asks for, or the preview could not be made" if not moved else "more than %d minutes have passed since the first preview" % READING_MINUTES))
            self.stop("STOPPED before the stale run: the due date had not been changed by hand, or too much time had passed. No write was sent.")
            return 1
        self.step("stale-run", "THE STALE RUN: confirm the FIRST preview, made before the due date was changed by hand. Expected: refused, the field changed in Trello after the preview", "confirm",
                  "--fingerprint", code, *who, expect=1, words="REFUSED: the change is not the one that was previewed: THE DUE DATE HAS CHANGED IN TRELLO SINCE THE PREVIEW", show=True)
        time.sleep(1.1)
        text = self.step("preview", "THE SECOND PREVIEW. READ IT: the board, the list, the card, and the old and new value of each field. Its OLD due date is the one you set by hand", "preview", expect=0,
                         words="PREVIEW. Nothing has been written.", show=True)
        shown_at = time.time()
        found = re.findall(FINGERPRINT, text)
        if len(found) != 1:
            print("\nSTOPPED: the preview issued no fingerprint, so there is nothing to confirm. Nothing was written. Tell the assistant what it says.")
            self.stop("STOPPED: the second preview issued no fingerprint.")
            return 1
        print("\n" + "=" * 78)
        print("The next step is THE REAL WRITE: the changes shown in the preview just above are made to that one card.")
        print("If the preview is right, type its fingerprint and press Return. To stop with nothing written, just press Return.")
        print("You have %d minutes. After that this sequence stops with nothing written." % READING_MINUTES)
        typed = self.ask("Fingerprint: ", found[0])
        took = int(time.time() - shown_at)
        self.summary += ["", "The person at the terminal was shown the preview of step %d and asked for its fingerprint. Typed, %d seconds after it was shown: %s" % (
            self.number, took, "the fingerprint of that preview, %s" % found[0] if typed == found[0] else "nothing" if not typed else "something else") + ("" if self.asks else " (answered by the rehearsal, not by a person)")]
        if typed != found[0] or took > READING_MINUTES * 60:
            print("\nSTOPPED: %s. Nothing was written by this sequence. The card still has the due date you set by hand." % (
                "more than %d minutes passed" % READING_MINUTES if typed == found[0] else "nothing was typed" if not typed else "what was typed is not this preview's fingerprint"))
            self.stop("STOPPED: the fingerprint of the second preview was not typed in time. Nothing was written.")
            return 1
        self.step("confirmation", "THE REAL WRITE. Expected: the changes are written and the card is read back", "confirm", "--fingerprint", typed, *who, "--result", self.result,
                  expect=0, words="ALL DONE: ", show=True)
        try:
            with open(self.result, encoding="utf-8") as f:
                kept = f.read().startswith(RESULT_HEAD)
        except OSError:
            kept = False
        if not kept:
            print("\nSTOPPED: the card was changed, and the result record was not saved where it should be. DO NOT CHANGE ANYTHING BACK. Tell the assistant.")
            self.stop("STOPPED: the card was changed and the result record was not saved.")
            return 1
        self.step("rerun-confirm", "confirm again with the same fingerprint. Expected: already written, nothing is sent", "confirm", "--fingerprint", typed, *who, expect=0,
                  words="NOTHING WAS SENT: no duplicate, repeated or conflicting change was made. The card still has every value.", show=True)
        self.step("rerun-preview", "preview the same request again. Expected: nothing to change", "preview", expect=0, words="NOTHING TO CHANGE. Nothing has been written.", absent="Fingerprint of this preview:")
        print("\nONE THING ONLY YOU CAN CHECK. Open the card in Trello, in your browser.")
        seen = self.ask("Does the card now show the new name, the new due date and the label that the second preview showed as NEW? Type yes or no: ", "yes")
        self.summary += ["", "The person at the terminal was asked to look at the card in their browser: does it show the new name, due date and label? Answered: %s"
                         % (seen if seen in ("yes", "no") else "something other than yes or no") + ("" if self.asks else " (answered by the rehearsal, not by a person)")]
        if seen != "yes":
            self.stop("NOT DONE. The approved changes were sent and every step ended as expected, but the person looking at the card did not answer yes.")
            print("\nNOT DONE. Every step ended as expected, but you did not answer yes. DO NOT CHANGE ANYTHING BACK. Tell the assistant what you see on the card.")
            return 1
        self.stop("DONE. The approved changes were written once. Every step ended as expected, and the person looking at the card answered yes.")
        print("\nDONE. One card was changed, once. Every step ended as expected.")
        return 0


if __name__ == "__main__":
    sequence = Sequence("--rehearse" in sys.argv, "--ask" in sys.argv)
    keep = [arg.split("=", 1)[1] for arg in sys.argv if arg.startswith("--keep-logs=")]
    try:
        code = sequence.main()
        if sequence.rehearse and keep:
            shutil.copytree(sequence.logs, keep[0], dirs_exist_ok=True)
            if os.path.exists(sequence.result):
                shutil.copy(sequence.result, os.path.join(keep[0], "result.md"))
        sys.exit(code)
    finally:
        if sequence.rehearse:
            shutil.rmtree(sequence.temp, ignore_errors=True)
