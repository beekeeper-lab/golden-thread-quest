#!/usr/bin/env python3
"""The runs against the REAL Trello sandbox board, in order, for the quest trello-move-card. A PERSON runs this, in
their own terminal, with TRELLO_API_KEY and TRELLO_API_TOKEN set there. The AI assistant does not run it.

    python3 live_run.py

It moves ONE card of the sandbox board from one list to another, back or forward by one stage, after you type the fingerprint of the preview you
have read. The card, the list you believe it is in, and the list it goes to are in
participant/context/trello/move/move-request.json. The order of the board's stages, which you wrote, is in
participant/context/trello/move/workflow.json.

Only the step called CONFIRM can write to Trello, and only after you type the fingerprint.

    preview with an allowlist that lists no board          refused
    preview a move to a list that does not exist           refused, before any preview. Made by this script, in no file
    preview a move that skips a stage                      refused by the rules. If the card's stage has only the last
                                                           stage after it, a move INTO THE LAST STAGE with no second
                                                           person is tried in its place, and must be refused too
    preview a move from a list the card is not in          refused: the card is not where that request says
    preview a request that gives a list of cards           refused, before Trello is asked anything
    preview                                                shown to you on screen. Read it
        ... you type the fingerprint, or press Return to stop with nothing written ...
    confirm with no fingerprint                            refused
    confirm a changed copy of the request                  refused. The real request file is not touched
    confirm with the test clock 16 minutes on              refused
    a second preview of the same request                   its snapshot of the board must be the first one's: Trello
                                                           is as it was after the three refusals
    CONFIRM                                                the card is moved, and the board is read back
    check                                                  the board is read back again
    preview again                                          nothing to move, and no fingerprint
    confirm again with the used fingerprint                refused
    confirm the SECOND preview, made before the move       refused: the card has been moved, and is in the destination

The confirm steps other than CONFIRM are run with the command that CAN write, and are expected to be refused before
anything is sent. If one of them were not refused it would move the card: to the place you approved, or, for the
changed copy, to the other end of the same list. Each is refused by a check that is tested against the made-up
Trello; this sequence is where those checks meet the real one. From the first of them on, a step that does not end as
expected stops the sequence with the words A WRITE MAY HAVE BEEN SENT.

A step passes only if it ends with the status expected AND a line of its output begins with the words expected.

Each step's output is saved under logs/ as live-NN-*.txt. Other people's text (the board's name, the card's title,
and the account's id) is shown to you on screen and is NOT in the saved copies. THE NAMES OF THE STAGES, which you
wrote in the workflow file, ARE saved. The state folder is local-data/trello-move-card/state, which Git ignores; this
script asks Git that before it does anything. If a step does not end as expected, the sequence stops. If you take
more than 12 minutes to read the preview, the sequence stops with nothing written, and can be run again.

IF TRELLO REFUSES THE WRITE ITSELF and the card has not moved, the sequence says so, and may be run again once the
cause is put right. After any other stop at or after CONFIRM it will not run again: tell the assistant.

At the end you are asked one thing only you can see: where the card is on the board in your browser. Your answer is
saved with the record of the steps, logs/live-run-summary.txt, which gives each step's command, exit status and
time. Any answer but yes ends the sequence as NOT DONE.

The name given with the confirmation is the fixed words "the participant": the records hold no person's name. The
fingerprint you type is passed by this script to the confirm steps. Typing it shows that someone was at the terminal
and chose to go on; it cannot show that the preview was read. The summary records the checksum of the tool that ran.

--rehearse runs the same sequence against the made-up Trello in a temporary folder, saving nothing in the repository.
--rehearse --back rehearses a move back by one stage, of a card with an open checklist item, as the real one is.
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
SKILL = os.path.join(PARTICIPANT, "skills", "trello-move-card")
TOOL = os.path.join(SKILL, "move.py")
CONTEXT = os.path.join(PARTICIPANT, "context", "trello")
PERSON = "the participant"
READING_MINUTES = 12
TELLING = ("REFUSED", "NOTHING TO MOVE", "A PERSON NEEDS", "FOUND", "NOT AS ASKED", "STOPPED", "ALL DONE")
SNAPSHOT = r"(?m)^Snapshot of the board, as Trello returned it, %s the preview: +([0-9a-f]{16})$"


class Sequence:
    def __init__(self, rehearse, back=False):
        self.rehearse, self.number, self.wrote, self.summary = rehearse, 0, False, []
        real = os.path.join(CONTEXT, "move")
        if rehearse:
            self.temp = tempfile.mkdtemp(prefix="gtq-rehearsal-")
            self.source, self.state, self.logs = "fake", os.path.join(self.temp, "state"), os.path.join(self.temp, "logs")
            os.makedirs(self.logs)
            fixtures = os.path.join(SKILL, "fixtures")
            self.request, self.workflow, self.allowlist = os.path.join(fixtures, "back-one.json" if back else "plain-move.json"), os.path.join(fixtures, "workflow.json"), os.path.join(fixtures, "fake-allowlist.json")
            self.result = os.path.join(self.temp, "result.md")
            self.empty = os.path.join(fixtures, "empty-allowlist.json")
        else:
            self.empty = os.path.join(real, "empty-allowlist.json")
            self.source, self.state, self.logs = "live", os.path.join(REPO, "local-data", "trello-move-card", "state"), os.path.join(ATTEMPT, "logs")
            self.request, self.workflow = os.path.join(real, "move-request.json"), os.path.join(real, "workflow.json")
            self.allowlist = os.path.join(CONTEXT, "new-card", "sandbox-allowlist.json")
            self.result = os.path.join(CONTEXT, "results", "move-card.md")
        self.asked = self.stages = None
        try:
            with open(self.request, encoding="utf-8") as f:
                self.asked = json.load(f)
            with open(self.workflow, encoding="utf-8") as f:
                self.stages = json.load(f)["stages"]
            with open(TOOL, "rb") as f:
                self.tool_sha = hashlib.sha256(f.read()).hexdigest()
        except (OSError, ValueError, KeyError, TypeError):
            self.asked = None

    def step(self, name, what, command, *extra, expect, words, show=False, request=None, allowlist=None, absent=None):
        """Runs one command, saves its output, and stops the sequence if it did not end as expected."""
        self.number += 1
        log = os.path.join(self.logs, "live-%02d-%s.txt" % (self.number, name))
        args = [sys.executable, "-B", TOOL, command, "--source", self.source, "--state", self.state, "--log", log]
        if command in ("preview", "confirm"):
            args += ["--request", request or self.request, "--workflow", self.workflow, "--allowlist", allowlist or self.allowlist]
        done = subprocess.run(args + list(extra), capture_output=True, text=True, stdin=None)
        shown = " ".join(a if " " not in a else '"%s"' % a for a in ["python3"] + args[2:] + list(extra))
        for path, word in ((os.path.dirname(request) if request else None, "$MADE"), (self.state, "$STATE"), (PARTICIPANT + os.sep, ""), (REPO + os.sep, "../")):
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
            print("    " + (telling[0][:300] if telling else "(no line beginning REFUSED, NOTHING TO MOVE or FOUND)"))
        print("    exit status %d. Saved as logs/%s" % (done.returncode, os.path.basename(log)))
        if done.stderr.strip():             # an error of the program itself. Shown, and not saved: it can hold the path of a home folder
            print("    THE STEP ALSO WROTE %d LINES TO ITS ERROR OUTPUT. They are shown here and are not saved:" % len(done.stderr.strip().split("\n")))
            print("\n".join("      " + line for line in done.stderr.strip().split("\n")[-12:]))
            self.summary.append("  The step also wrote %d lines to its error output, which were shown on screen and are not saved." % len(done.stderr.strip().split("\n")))
        said = any(line.startswith(words) for line in done.stdout.split("\n"))       # at the start of a line: never inside someone's text, which is shown indented
        if absent and any(line.startswith(absent) for line in done.stdout.split("\n")):
            said = False
        self.summary.append("  As expected: %s" % ("yes" if done.returncode == expect and said else "NO"))
        if done.returncode != expect or not said:
            refused_write = name == "confirmation" and done.returncode == 1 and any(line.startswith("REFUSED: Trello answered ") and "so it was not moved" in line for line in done.stdout.split("\n"))
            print("\nSTOPPED: this step was expected to end with status %d and to say: %s" % (expect, words))
            print("It ended with status %d%s. Nothing more is run." % (done.returncode, "" if said else ", and did not say that (or said something it should not)"))
            if refused_write:
                print("TRELLO REFUSED THE WRITE, and the tool read the board afterwards and found the card where it was. Nothing was moved.")
                print("Tell the assistant what the line beginning REFUSED says. Once the cause is put right, this sequence may be run again.")
                self.stop("STOPPED at step %d. Trello refused the write, and the card was read back where it was. Nothing was moved." % self.number)
            elif self.wrote:
                if done.returncode == 1 and any(line.startswith("REFUSED: ") for line in done.stdout.split("\n")):
                    print("The step itself says it was REFUSED and that nothing was written. Because it was run with the command that can write, this is still treated as below.")
                print("A COMMAND THAT CAN WRITE HAS BEEN RUN IN THIS SEQUENCE, SO A WRITE MAY HAVE BEEN SENT. Look at the board in your browser.")
                print("DO NOT MOVE ANYTHING BACK, and do not run this again. Tell the assistant which step stopped and which list the card is in.")
                self.stop("STOPPED at step %d. A command that can write had been run by then, so a write may have been sent." % self.number)
            else:
                print("No write was sent by this sequence. Tell the assistant which step stopped. It can be run again once the cause is put right.")
                self.stop("STOPPED at step %d. No command that can write had been run." % self.number)
            sys.exit(1)
        return done.stdout

    def stop(self, last):
        """Saves the record of the steps: each one's command, time and exit status. No output of the tool is in it."""
        head = ["The steps of the real run, in order" if not self.rehearse else "A rehearsal against the made-up Trello",
                "trello-move-card, attempt trello-attempt-012. Written by scripts/live_run.py as it ran. The output of each step is in its own file, logs/live-NN-*.txt.",
                "$STATE is local-data/trello-move-card/state, which Git ignores. $MADE is a temporary folder for requests this script makes. No key or token is in a command: they come from the environment."]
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

    def made(self, folder, name, **changes):
        path = os.path.join(folder, name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(changes.pop("whole", None) or dict(self.asked, **changes), f)
        return path

    def ask(self, prompt):
        """What the person types. Nothing, if the terminal has gone or Ctrl-C is pressed: the sequence then ends in an orderly way."""
        try:
            return input(prompt).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("")
            return ""

    def main(self):
        if self.asked is None or not isinstance(self.asked, dict) or not isinstance(self.stages, list):
            print("STOPPED: the request file or the workflow file is not there, or cannot be read. Nothing was run. They are:")
            print("  %s\n  %s" % (os.path.relpath(self.request, REPO), os.path.relpath(self.workflow, REPO)))
            return 1
        self.summary += ["", "The tool that was run: skills/trello-move-card/move.py, sha256 %s." % self.tool_sha]
        if not self.rehearse:
            ignored = subprocess.run(["git", "-C", REPO, "check-ignore", "-q", os.path.join("local-data", "trello-move-card", "state", "x")]).returncode == 0
            self.summary += ["", "Before anything else, Git was asked whether it ignores local-data/trello-move-card/state: %s" % ("yes" if ignored else "NO")]
            if not ignored:
                print("STOPPED: Git does not ignore local-data/trello-move-card/state, where this run keeps its state. Nothing was run. Tell the assistant.")
                return 1
        if not os.path.isdir(os.path.dirname(self.result)) or os.path.islink(self.result):
            print("STOPPED: the folder for the result record is not there. Nothing was run. Tell the assistant.")
            return 1
        if os.path.exists(self.result):
            with open(self.result, "rb") as f:
                if not f.read(200).startswith(b"# Result record: one Trello card moved between lists\n"):
                    print("STOPPED: a file is already where the result record goes, and it is not a result record of this tool. Nothing was run. Tell the assistant.")
                    return 1
        if self.began_writing():
            print("STOPPED: an earlier run of this sequence already began writing. Nothing was run. DO NOT MOVE ANYTHING BACK. Tell the assistant.")
            return 1
        asked, stages = self.asked, self.stages
        one_person = (asked.get("from") in stages and asked.get("to") in stages and asked.get("approved_by") is None and asked.get("position") in ("top", "bottom")
                      and (stages.index(asked["to"]) < stages.index(asked["from"]) or (stages.index(asked["to"]) == stages.index(asked["from"]) + 1 and stages.index(asked["to"]) != len(stages) - 1)))
        if not one_person:
            print("STOPPED: this sequence is for a move one person may confirm: back, or forward by one stage and not into the last. The request or the workflow file says otherwise. Nothing was run. Tell the assistant.")
            return 1
        os.makedirs(self.state, exist_ok=True)
        at = stages.index(asked["from"])
        self.step("refused-allowlist", "preview with an allowlist that lists no board. Expected: refused", "preview", expect=1, words="REFUSED: the card ", allowlist=self.empty)
        made = tempfile.mkdtemp(prefix="gtq-made-")       # requests made here, in no file of the repository. Each has its own name, so that none can be confirmed as another
        try:
            self.step("refused-no-such-list", "preview a move to a list that does not exist. Expected: refused before any preview", "preview", expect=1, words="REFUSED: THE DESTINATION LIST DOES NOT EXIST",
                      request=self.made(made, "to-no-such-list.json", to="GTQ no such list"))
            if at + 2 < len(stages):
                self.step("refused-skips-a-stage", "preview a move that goes forward past a stage. Expected: refused by the rules", "preview", expect=1, words="REFUSED: THE RULES DO NOT ALLOW THIS MOVE: it goes forward past 1 stage",
                          request=self.made(made, "skips-a-stage.json", to=stages[at + 2]))
            elif at + 1 == len(stages) - 1:
                self.summary += ["", "A move that skips a stage was NOT tried: the card's stage has only the last stage after it. A move INTO THE LAST STAGE, with no second person named, is tried in its place."]
                self.step("refused-into-the-last-stage", "preview a move into the last stage, with no second person named. Expected: refused by the rules, for an open checklist item or for want of a second person",
                          "preview", expect=1, words="REFUSED: THE RULES DO NOT ALLOW THIS MOVE", request=self.made(made, "into-the-last-stage.json", to=stages[-1]))
            else:
                self.summary += ["", "A move that skips a stage was NOT tried: the card is in the last stage."]
                print("\n--- (a move that skips a stage is not tried: the card is in the last stage)")
            self.step("refused-wrong-source", "preview a move from a list the card is not in. Expected: refused", "preview", expect=1, words="REFUSED: THE CARD IS NOT IN THE LIST THE REQUEST SAYS IT IS IN",
                      request=self.made(made, "wrong-source.json", **{"from": asked["to"]}))
            self.step("refused-bulk", "preview a request that gives a list of cards. Expected: refused before Trello is asked", "preview", expect=1, words="REFUSED: ONE REQUEST MOVES ONE CARD",
                      request=self.made(made, "bulk.json", whole={"cards": [asked["card"], asked["card"]], "from": asked["from"], "to": asked["to"], "position": asked["position"], "approved_by": None}))
        finally:
            shutil.rmtree(made, ignore_errors=True)
        text = self.step("preview", "the preview. READ IT: the card, the source list, the destination list, the position, the rules, the checklists", "preview", expect=0,
                         words="PREVIEW. Nothing has been written.", show=True)
        shown_at = time.time()
        found = re.findall(r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$", text)       # a line of its own
        first_snapshot = re.findall(SNAPSHOT % "after", text)
        if len(found) != 1 or len(first_snapshot) != 1:
            print("\nSTOPPED: the preview issued no fingerprint, so there is nothing to confirm. Nothing was written. Tell the assistant what it says.")
            self.stop("STOPPED: the preview issued no fingerprint.")
            return 1
        print("\n" + "=" * 78)
        print("The next steps include ONE REAL WRITE: the card shown above is moved from the source list to the destination list shown above.")
        if stages.index(asked["to"]) < at:
            print("THIS IS A MOVE BACK, from %s to %s." % (json.dumps(asked["from"]), json.dumps(asked["to"])))
        print("If the preview is right, type its fingerprint and press Return. To stop with nothing written, just press Return.")
        print("You have %d minutes. After that this sequence stops with nothing written, and can be run again." % READING_MINUTES)
        typed = self.ask("Fingerprint: ")
        took = int(time.time() - shown_at)
        self.summary += ["", "The person at the terminal was shown the preview of step %d and asked for its fingerprint. Typed, %d seconds after it was shown: %s" % (
            self.number, took, "the fingerprint of that preview, %s" % found[0] if typed == found[0] else "nothing" if not typed else "something else")]
        if typed != found[0]:
            print("\nSTOPPED: %s. Nothing was written. This sequence can be run again." % ("nothing was typed" if not typed else "what was typed is not this preview's fingerprint"))
            self.stop("STOPPED: the fingerprint was not typed. Nothing was written.")
            return 1
        if took > READING_MINUTES * 60:
            print("\nSTOPPED: more than %d minutes passed, and the steps that follow would run past the preview's 15. Nothing was written. Run this sequence again." % READING_MINUTES)
            self.stop("STOPPED: the fingerprint was typed more than %d minutes after the preview. Nothing was written." % READING_MINUTES)
            return 1
        code, who = typed, ["--confirmed-by", PERSON]
        self.wrote = True           # from here on the command that can write is run. If a step that should be refused is not, the card may have been moved
        self.step("refused-missing", "confirm with no fingerprint. Expected: refused", "confirm", *who, expect=1, words="REFUSED: no confirmation was given")
        changed = tempfile.mkdtemp(prefix="gtq-changed-")      # a copy with the same file name, in a folder of its own. The real request is not touched
        try:
            self.step("refused-differs", "confirm a changed copy of the request. Expected: refused", "confirm", "--fingerprint", code, *who, expect=1,
                      words="REFUSED: the change is not the one that was previewed: the request is not the file the preview showed",
                      request=self.made(changed, os.path.basename(self.request), position="bottom" if asked["position"] == "top" else "top"))
        finally:
            shutil.rmtree(changed, ignore_errors=True)
        self.step("refused-stale", "confirm with the test clock 16 minutes on. Expected: refused", "confirm", "--fingerprint", code, *who, "--pretend-minutes-later", "16", expect=1,
                  words="REFUSED: this preview is too old")
        time.sleep(1.1)             # a preview is named by its fingerprint, which covers the second it was made in
        text = self.step("second-preview", "a second preview of the same request, made before the move. Expected: Trello is as the first preview saw it", "preview", expect=0,
                         words="PREVIEW. Nothing has been written.")
        second = re.findall(r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$", text)
        second_snapshot = re.findall(SNAPSHOT % "before", text)
        same = len(second) == 1 and second[0] != code and second_snapshot == first_snapshot
        self.summary.append("  The snapshot of the board in this preview is %s. In the first preview it was %s. The same, so Trello is as it was after the three refused confirmations: %s"
                            % (", ".join(second_snapshot) or "not found", ", ".join(first_snapshot), "yes" if same else "NO"))
        print("    The board is as the first preview saw it, after the three refusals: %s" % ("yes" if same else "NO"))
        if not same:
            print("\nSTOPPED: the board is not as the first preview saw it. The three steps before this one should each have been refused, and each said it was.")
            print("Someone may have changed the board, or a write may have been sent. Look at the board in your browser. DO NOT MOVE ANYTHING BACK. Tell the assistant which list the card is in.")
            self.stop("STOPPED: the board changed before the write.")
            return 1
        self.step("confirmation", "THE REAL WRITE. Expected: the card is moved and the board is read back", "confirm", "--fingerprint", code, *who, "--result", self.result,
                  expect=0, words="ALL DONE: the card was moved once, and the board reads back as asked.", show=True)
        try:
            with open(self.result, encoding="utf-8") as f:
                kept = f.read().startswith("# Result record: one Trello card moved between lists")
        except OSError:
            kept = False
        if not kept:
            print("\nSTOPPED: the card was moved, and the result record was not saved where it should be. DO NOT MOVE ANYTHING BACK. Tell the assistant.")
            self.stop("STOPPED: the card was moved and the result record was not saved.")
            return 1
        self.step("check", "check: read the board back again. Expected: found", "check", "--fingerprint", code, expect=0, words="FOUND: the card is in the destination list", show=True)
        self.step("rerun-preview", "preview again. Expected: nothing to move", "preview", expect=0, words="NOTHING TO MOVE. Nothing has been written.", absent="Fingerprint of this preview:")
        self.step("rerun-confirm", "confirm again with the used fingerprint. Expected: refused", "confirm", "--fingerprint", code, *who, expect=1, words="REFUSED: the preview %s has been used" % code)
        self.step("stale-confirm", "confirm the SECOND preview, which was made before the move. Expected: refused, the card has been moved and is in the destination list now", "confirm",
                  "--fingerprint", second[0], *who, expect=1, words="REFUSED: the change is not the one that was previewed: THE CARD HAS BEEN MOVED SINCE THE PREVIEW")
        print("\nONE THING ONLY YOU CAN CHECK. Open the board in Trello, in your browser.")
        seen = self.ask("Is the card at the %s of the list %s, and NOT in the list %s any more? Type yes or no: " % (asked["position"].upper(), json.dumps(asked["to"]), json.dumps(asked["from"])))
        self.summary += ["", "The person at the terminal was asked to look at the board in their browser: is the card at the %s of the destination list, and no longer in the source list? Answered: %s"
                         % (asked["position"], seen if seen in ("yes", "no") else "something other than yes or no")]
        if seen != "yes":
            self.stop("NOT DONE. One write was sent and every step ended as expected, but the person looking at the board did not answer yes.")
            print("\nNOT DONE. Every step ended as expected, but you did not answer yes. DO NOT MOVE ANYTHING BACK. Tell the assistant what you see on the board.")
            return 1
        self.stop("DONE. One write was sent: the approved move, once. Every step ended as expected, and the person looking at the board answered yes.")
        print("\nDONE. One card was moved, once. Every step ended as expected.")
        return 0


if __name__ == "__main__":
    sequence = Sequence("--rehearse" in sys.argv, "--back" in sys.argv)
    try:
        sys.exit(sequence.main())
    finally:
        if sequence.rehearse:
            shutil.rmtree(sequence.temp, ignore_errors=True)
