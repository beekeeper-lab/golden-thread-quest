#!/usr/bin/env python3
"""The runs against the REAL Trello sandbox board, in order, for the quest trello-idempotent-write. A PERSON runs
this, in their own terminal, with TRELLO_API_KEY and TRELLO_API_TOKEN set there. The AI assistant does not run it.

    python3 live_run.py             the whole sequence
    python3 live_run.py --resume    only if the sequence stopped AFTER the first write: carries on from the rerun

It makes ONE card on the sandbox board, in TWO runs with a planned interruption between them. The card, its
checklist and its labels are in participant/context/trello/idempotent/write-request.json.

Only the two steps called WRITE can change Trello, and each only after you type the fingerprint of the preview you
have just read.

    preview with an allowlist that lists no board          refused
    preview a request that looks like it holds a secret    refused, before Trello is asked anything. The made-up
                                                           password is put together by this script and is in no file
    preview                                                shown to you on screen. Read it: six steps, all TO DO
        ... you type its fingerprint, or press Return to stop with nothing written ...
    confirm with no fingerprint                            refused
    confirm a changed copy of the request                  refused. The real request file is not touched
    confirm with the test clock 16 minutes on              refused
    a second preview of the same request                   its snapshot of the board must be the first one's:
                                                           Trello is as it was after the three refusals
    WRITE 1, stopped on purpose after the first call       the card is created, with its key. Nothing else. This is
                                                           the interruption
        ... you edit the card's description in your browser, above the key line, and press Return ...
    preview again                                          shown to you. It must find the card by its key, say the
                                                           description was edited, and offer the five missing steps
        ... you type ITS fingerprint: a rerun is a new preview and a new confirmation ...
    confirm the SECOND preview, made before the card       refused: a card carries the key now, so none is created
    WRITE 2                                                the checklist, its two items and the two labels are
                                                           added to the same card, and the card is read back
    preview again                                          nothing to do, and no fingerprint
    confirm again with the used fingerprint                refused

The confirm steps other than the two WRITEs are run with the command that CAN write, and are expected to be refused
before anything is sent. Each is told to stop after one call, so that if one of them were not refused it could make
at most the bare card: the card you approved, or, for the changed copy, a card whose title says it should never be
made. Each is refused by a check that is tested against the
made-up Trello; this sequence is where those checks meet the real one. From the first of them on, a step that does
not end as expected stops the sequence with the words A WRITE MAY HAVE BEEN SENT.

A step passes only if it ends with the status expected AND a line of its output begins with the words expected.

IF IT STOPS AFTER THE FIRST WRITE (a mistyped fingerprint three times, a hand edit that damaged the key line, a
preview that grew too old), the card is on the board, part done. That is the very state this quest is about. Read
what the step said, put it right if it says how, and run `python3 live_run.py --resume`. It previews again, asks
for that preview's fingerprint, and finishes the card. It does not create one.

Each step's output is saved under logs/ as live-NN-*.txt. Other people's text (the board's and the list's names,
the account's id, and anything on the card that the request did not ask for) is shown to you on screen and is NOT in
the saved copies. The result record of the first, interrupted write is kept as
context/trello/results/idempotent-write-first-run.md; the final one is context/trello/results/idempotent-write.md. The state folder is local-data/trello-idempotent-write/state, which Git ignores. If a step does not
end as expected, the sequence stops. A preview is good for 15 minutes. If you take more than 12 to type the first
fingerprint, the sequence stops before anything that can write is run, and can be run again. If you take more than
12 over the second, a new preview is made and shown, and you are asked again.

At the end you are asked one thing only you can see: whether there is one card, complete, in your browser. Your
answer is saved with the record of the steps, logs/live-run-summary.txt. Any answer but yes ends the sequence as NOT
DONE.

The name given with each confirmation is the fixed words "the participant": the records hold no person's name. The
fingerprints you type are passed by this script to the confirm steps.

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
SKILL = os.path.join(PARTICIPANT, "skills", "trello-idempotent-write")
TOOL = os.path.join(SKILL, "write.py")
CONTEXT = os.path.join(PARTICIPANT, "context", "trello")
PERSON = "the participant"
TELLING = ("REFUSED", "NOTHING TO DO", "A PERSON NEEDS", "CANNOT TELL", "STOPPED", "ALL DONE")
FINGERPRINT = r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$"


class Sequence:
    def __init__(self, rehearse):
        self.rehearse, self.number, self.wrote, self.summary = rehearse, 0, False, []
        self.card_made = False          # true once WRITE 1 has run: a card on the board, part done, is then what is expected
        real = os.path.join(CONTEXT, "idempotent")
        if rehearse:
            self.temp = tempfile.mkdtemp(prefix="gtq-rehearsal-")
            self.source, self.state, self.logs = "fake", os.path.join(self.temp, "state"), os.path.join(self.temp, "logs")
            self.requests = os.path.join(self.temp, "idempotent")
            os.makedirs(self.requests)
            os.makedirs(self.logs)
            with open(os.path.join(real, "write-request.json"), encoding="utf-8") as f:       # the real request, with the made-up Trello's list and labels
                asked = json.load(f)
            asked["list"] = "80a000000000000000000001"
            asked["labels"] = ["green", "yellow"]           # the made-up board has one label of each of these two colours
            with open(os.path.join(self.requests, "write-request.json"), "w", encoding="utf-8") as f:
                json.dump(asked, f)
            self.allowlist = os.path.join(SKILL, "fixtures", "fake-allowlist.json")
            self.result = os.path.join(self.temp, "result.md")
            self.result_first = os.path.join(self.temp, "result-first-run.md")
        else:
            self.source, self.state, self.logs = "live", os.path.join(REPO, "local-data", "trello-idempotent-write", "state"), os.path.join(ATTEMPT, "logs")
            self.requests, self.allowlist = real, os.path.join(CONTEXT, "new-card", "sandbox-allowlist.json")
            self.result = os.path.join(CONTEXT, "results", "idempotent-write.md")
            self.result_first = os.path.join(CONTEXT, "results", "idempotent-write-first-run.md")
        self.request = os.path.join(self.requests, "write-request.json")
        self.empty = os.path.join(real, "empty-allowlist.json")
        with open(self.request, encoding="utf-8") as f:
            self.asked = json.load(f)

    def step(self, name, what, command, *extra, expect, words, show=False, request=None, allowlist=None, absent=None, also=None):
        """Runs one command, saves its output, and stops the sequence if it did not end as expected."""
        self.number += 1
        log = os.path.join(self.logs, "live-%02d-%s.txt" % (self.number, name))
        args = [sys.executable, "-B", TOOL, command, "--source", self.source, "--state", self.state, "--log", log, "--request", request or self.request, "--allowlist", allowlist or self.allowlist]
        done = subprocess.run(args + list(extra), capture_output=True, text=True, stdin=None)
        shown = " ".join(a if " " not in a else '"%s"' % a for a in ["python3"] + args[2:] + list(extra))
        for path, word in ((os.path.dirname(request) if request and not request.startswith(self.requests) else None, "$CHANGED"), (self.state, "$STATE"), (PARTICIPANT + os.sep, ""), (REPO + os.sep, "../")):
            shown = shown.replace(path, word) if path else shown
        if self.rehearse:
            shown = shown.replace(self.temp, "$TEMP")
        self.summary += ["", "Step %d. %s" % (self.number, what), "  $ %s" % shown,
                         "  at %s. Exit status: %d. Expected: %d, and a line beginning: %s%s" % (datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"), done.returncode, expect, words if isinstance(words, str) else " OR ".join(words),
                                                                                               ", and the words: %s" % also if also else "")]
        print("\n--- step %d: %s" % (self.number, what))
        if show:
            print(done.stdout)
        else:
            telling = [line.strip() for line in done.stdout.split("\n") if line.startswith(TELLING)]
            print("    " + (telling[0][:300] if telling else "(no line beginning REFUSED, NOTHING TO DO, CANNOT TELL or ALL DONE)"))
        print("    exit status %d. Saved as logs/%s" % (done.returncode, os.path.basename(log)))
        if done.stderr.strip():
            print("    (the program also wrote %d lines of error output. They are not saved. The first: %s)" % (len(done.stderr.strip().split("\n")), done.stderr.strip().split("\n")[-1][:160]))
            self.summary.append("  The program wrote error output: %d lines, not saved" % len(done.stderr.strip().split("\n")))
        said = any(line.startswith(words) for line in done.stdout.split("\n"))       # at the start of a line: never inside someone's text, which is shown indented. `words` may be several, any one of which will do
        if absent and any(line.startswith(absent) for line in done.stdout.split("\n")):
            said = False
        if also and also not in done.stdout:
            said = False
        self.summary.append("  As expected: %s" % ("yes" if done.returncode == expect and said else "NO"))
        if done.returncode != expect or not said:
            if not show:
                print(done.stdout)
            print("\nSTOPPED: this step was expected to end with status %d and to say: %s%s" % (expect, words if isinstance(words, str) else " OR ".join(words), " ... and: %s" % also if also else ""))
            print("It ended with status %d%s. Nothing more is run." % (done.returncode, "" if said else ", and did not say that (or said something it should not)"))
            if self.card_made:
                print("THE CARD IS ON THE BOARD, PART DONE. At this point that is expected: the first write was made and the rest was not. DO NOT DELETE ANYTHING.")
                print("Read what the step said, above. If it tells you how to put something right (a damaged key line, for example), do that in Trello.")
                print("Then run this again with --resume: it previews again and finishes the same card. If you are not sure, tell the assistant which step stopped.")
            elif self.wrote:
                print("A COMMAND THAT CAN WRITE HAS BEEN RUN IN THIS SEQUENCE, SO A WRITE MAY HAVE BEEN SENT. Look at the board in your browser.")
                print("DO NOT DELETE ANYTHING, and do not run this again. Tell the assistant which step stopped and what you see on the board.")
            else:
                print("No command that can write had been run. Tell the assistant which step stopped. It can be run again once the cause is put right.")
            self.stop("STOPPED at step %d.%s" % (self.number, " The first write had been made: the card is on the board, part done." if self.card_made else
                                                 " A command that can write had been run by then, so a write may have been sent." if self.wrote else " No command that can write had been run."))
            sys.exit(1)
        return done.stdout

    def stop(self, last):
        """Saves the record of the steps: each one's command, time and exit status. No output of the tool is in it."""
        head = ["The steps of the real run, in order" if not self.rehearse else "A rehearsal against the made-up Trello",
                "trello-idempotent-write, attempt trello-attempt-011. Written by scripts/live_run.py as it ran. The output of each step is in its own file, logs/live-NN-*.txt.",
                "$STATE is local-data/trello-idempotent-write/state, which Git ignores. $CHANGED is a temporary folder. No key, token or address is in a command: they come from the environment."]
        with open(os.path.join(self.logs, "live-run-summary.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(head + self.summary + ["", last]) + "\n")

    def ask_fingerprint(self, text, what):
        """Shows what the next steps do and asks for the preview's fingerprint, up to three times. Returns (the
        fingerprint typed, how many seconds the person took), or (None, seconds) if it was not typed."""
        found = re.findall(FINGERPRINT, text)
        if len(found) != 1:
            print("\nSTOPPED: the preview issued no fingerprint, so there is nothing to confirm. %s Tell the assistant what it says." % (
                "THE CARD IS ON THE BOARD, PART DONE. DO NOT DELETE ANYTHING." if self.card_made else "Nothing was written."))
            self.stop("STOPPED: the preview of step %d issued no fingerprint." % self.number)
            sys.exit(1)
        print("\n" + "=" * 78)
        print(what)
        print("If the preview is right, type its fingerprint and press Return. To stop here, just press Return.")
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
        return (typed if typed == found[0] else None), took

    def not_typed(self):
        print("\nSTOPPED: the fingerprint was not typed. Nothing was written by this step.%s" % (
            " THE CARD IS ON THE BOARD, PART DONE. DO NOT DELETE ANYTHING. To carry on, run this again with --resume." if self.card_made else " The sequence can be run again from the start."))
        self.stop("STOPPED: the fingerprint of the preview of step %d was not typed.%s" % (self.number, " The card is on the board, part done." if self.card_made else " Nothing had been written."))
        return 1

    def main(self, resume=False):
        began = os.path.exists(os.path.join(self.state, "written")) and bool(os.listdir(os.path.join(self.state, "written")))
        if began and not resume:
            print("STOPPED: an earlier run of this sequence already began writing. Nothing was run. DO NOT DELETE ANYTHING.")
            print("To carry on from where it stopped, run this again with --resume. If you are not sure, tell the assistant.")
            return 1
        if resume and not began:
            print("STOPPED: there is nothing to resume: no run of this sequence has written anything. Run it without --resume.")
            return 1
        if not self.rehearse and not sys.stdin.isatty():
            print("STOPPED: this sequence asks you to type, and a real write is confirmed at a terminal. Run it in your own terminal. Nothing was run.")
            return 1
        os.makedirs(self.state, exist_ok=True)
        who = ["--confirmed-by", PERSON]
        second, cards_first = None, None
        if resume:
            self.number, self.wrote, self.card_made = 20, True, True          # its steps are saved as live-21-... so that the first run's files are kept
            self.summary += ["", "RESUMED with --resume, after an earlier run of the sequence stopped once the first write had been made. The earlier run's steps are in live-run-summary-first-run.txt."]
            try:
                os.replace(os.path.join(self.logs, "live-run-summary.txt"), os.path.join(self.logs, "live-run-summary-first-run.txt"))
            except OSError:
                pass
        else:
            second, cards_first = self.first_half(who)
            if second is None:
                return 1
        return self.second_half(who, second, cards_first, resume)

    def first_half(self, who):
        """Everything up to and including the first write and the hand edit. Returns (the fingerprint of the preview
        made before the card existed, how many cards the board had), or (None, None) if the sequence stopped."""
        self.step("refused-allowlist", "preview with an allowlist that lists no board. Expected: refused", "preview", expect=1, words="REFUSED: the list ", allowlist=self.empty)
        private = tempfile.mkdtemp(prefix="gtq-private-")       # a request that looks like it holds a secret. It is made here, from pieces, and is in no file of the repository
        try:
            with open(os.path.join(private, "looks-like-a-secret.json"), "w", encoding="utf-8") as f:
                json.dump(dict(self.asked, description="Sign in with this.\n" + "pass" + "word: " + "made-up-" + "not-real-1"), f)
            self.step("refused-looks-like-a-secret", "preview a request that looks like it holds a secret. Expected: refused before Trello is asked", "preview", expect=1,
                      words="REFUSED: THE REQUEST HOLDS SOMETHING THAT LOOKS LIKE A SECRET", request=os.path.join(private, "looks-like-a-secret.json"))
        finally:
            shutil.rmtree(private, ignore_errors=True)
        text = self.step("preview", "the preview. READ IT: the board, the list, the card, its checklist and labels, and the six steps", "preview", expect=0,
                         words="PREVIEW. Nothing has been written.", show=True, also="NO CARD CARRIES THE KEY. The search was completed.")
        snapshot = r"(?m)^Snapshot of every card of the board, as Trello returned them, %s the preview: +([0-9a-f]{16})$"
        first_snapshot = re.findall(snapshot % "after", text)
        cards_first = re.findall(r"open and archived, was read \(([0-9]+) cards?\)", text)
        if not os.path.isdir(os.path.dirname(self.result)) or os.path.islink(self.result) or os.path.islink(self.result_first):
            print("\nSTOPPED: the folder for the result record is not there. Nothing was written. Tell the assistant.")
            self.stop("STOPPED: the folder for the result record is not there.")
            return None, None
        first, took = self.ask_fingerprint(text, "The next steps include THE FIRST REAL WRITE: the card shown above is created, and the run then STOPS ON PURPOSE before its checklist and labels.")
        if first is None:
            self.not_typed()
            return None, None
        if took > 12 * 60:
            print("\nSTOPPED: that preview is now more than 12 minutes old, and a preview is good for 15. Nothing that can write has been run. Run the sequence again from the start.")
            self.stop("STOPPED: the first preview was more than 12 minutes old when its fingerprint was typed. Nothing that can write had been run.")
            return None, None
        self.wrote = True           # from here on the command that can write is run. If a step that should be refused is not, a card may have been made
        once = ["--stop-after", "1"]            # so that a step that should be refused, and is not, can make the bare card at most
        self.step("refused-missing", "confirm with no fingerprint. Expected: refused", "confirm", *who, *once, expect=1, words="REFUSED: no confirmation was given")
        changed = tempfile.mkdtemp(prefix="gtq-changed-")      # a copy with the same file name, in a folder of its own. The real request is not touched
        try:
            with open(os.path.join(changed, os.path.basename(self.request)), "w", encoding="utf-8") as f:
                json.dump(dict(self.asked, title="GTQ changed copy (should never be made)"), f)
            self.step("refused-differs", "confirm a changed copy of the request. Expected: refused", "confirm", "--fingerprint", first, *who, *once, expect=1,
                      words="REFUSED: the change is not the one that was previewed: the request is not the file the preview showed", request=os.path.join(changed, os.path.basename(self.request)))
        finally:
            shutil.rmtree(changed, ignore_errors=True)
        self.step("refused-old", "confirm with the test clock 16 minutes on. Expected: refused", "confirm", "--fingerprint", first, *who, *once, "--pretend-minutes-later", "16", expect=1,
                  words="REFUSED: this preview is too old")
        time.sleep(1.1)             # a preview is named by its fingerprint, which covers the second it was made in
        text = self.step("second-preview", "a second preview of the same request, made before any write. Expected: the board is as the first preview saw it", "preview", expect=0,
                         words="PREVIEW. Nothing has been written.", also="NO CARD CARRIES THE KEY. The search was completed.")
        second = re.findall(FINGERPRINT, text)
        second_snapshot = re.findall(snapshot % "before", text)
        same = len(second) == 1 and second[0] != first and len(first_snapshot) == 1 and second_snapshot == first_snapshot
        self.summary.append("  The snapshot of the board's cards in this preview is %s. In the first preview it was %s. The same, so Trello is as it was after the three refused confirmations: %s"
                            % (", ".join(second_snapshot) or "not found", ", ".join(first_snapshot) or "not found", "yes" if same else "NO"))
        print("    The board's cards are as the first preview saw them, after the three refusals: %s" % ("yes" if same else "NO"))
        if not same:
            print("\nSTOPPED: the board's cards are not as the first preview saw them. The three steps before this one should each have been refused, and each said it was.")
            print("Look at the board in your browser. DO NOT DELETE ANYTHING. Tell the assistant whether a new card is there.")
            self.stop("STOPPED: the board changed before the write.")
            return None, None
        self.card_made = True       # set before the step, so that if it does not end as expected the person is told a card may be there
        self.step("write-1-interrupted", "WRITE 1, THE FIRST REAL WRITE, stopped on purpose after the first call. Expected: the card is created with its key, and nothing else", "confirm", "--fingerprint", first, *who,
                  "--stop-after", "1", "--result", self.result_first, expect=2, words="A PERSON NEEDS TO LOOK: STOPPED ON PURPOSE after 1 call (--stop-after 1)", show=True, also="Step 1 DONE: create the card")
        print("\n" + "=" * 78)
        print("THE WRITE IS NOW INTERRUPTED: there is a bare card on the board, with no checklist and no labels.")
        print("NOW EDIT THE CARD BY HAND. In your browser, open the new card \"%s\" and edit its DESCRIPTION:" % self.asked["title"])
        print("  put the cursor at the very start of the description, type a sentence of your own, press Return twice, and save.")
        print("  LEAVE THE LINE THAT BEGINS gtq-write-key: EXACTLY AS IT IS, on a line of its own.")
        try:
            edited = input("When you have saved the edit, type done and press Return. To go on without editing, type skip: ").strip().lower()
        except EOFError:
            edited = ""
        if self.rehearse and edited == "done":
            subprocess.run([sys.executable, "-B", os.path.join(SKILL, "fake_trello.py"), "edit", "--state", self.state, "--key", self.asked["key"], "describe", "A rehearsed edit by a made-up person."], capture_output=True)
        self.edited = edited
        self.summary += ["", "The person at the terminal was asked to edit the card's description by hand in their browser, above the key line. Answered: %s" % (edited if edited in ("done", "skip") else "something other than done or skip")]
        return second[0], (int(cards_first[0]) if cards_first else None)

    def second_half(self, who, second, cards_first, resume):
        """The rerun: its preview, its confirmation by a new fingerprint, the second write, and the checks after."""
        edited = getattr(self, "edited", "")
        for attempt in range(3):
            if attempt:
                time.sleep(1.1)
            text = self.step("rerun-preview", "THE RERUN, its preview. READ IT: it must have found the card by its key, and offer only the missing steps", "preview", expect=0,
                             words="PREVIEW. Nothing has been written.", show=True, also="IT IS THIS WRITE'S CARD. NO CARD WOULD BE CREATED.")
            found_edit = "THE CARD'S DESCRIPTION HAS BEEN EDITED since it was created." in text
            self.summary.append("  The preview says the card's description was edited since it was created: %s.%s" % ("yes" if found_edit else "no", "" if resume else " The person had answered: %s" % (edited or "nothing")))
            if edited == "done" and not found_edit:
                print("\n    NOTE: you answered done, and the preview does not say the description was edited. The edit may not have been saved. That is recorded. The sequence goes on.")
            there, todo = len(re.findall(r"(?m)^ +[0-9]+\. ALREADY THERE", text)), len(re.findall(r"(?m)^ +[0-9]+\. TO DO", text))
            self.summary.append("  It lists %d step%s ALREADY THERE and %d TO DO, and says no card would be created" % (there, "" if there == 1 else "s", todo))
            if not resume and (there, todo) != (1, 5):
                print("\nSTOPPED: the rerun's preview does not list one step already there and five to do. Nothing more is run. DO NOT DELETE ANYTHING. Tell the assistant.")
                self.stop("STOPPED: the rerun's preview did not list one step there and five to do. The card is on the board, part done.")
                return 1
            third, took = self.ask_fingerprint(text, "The next steps include THE SECOND REAL WRITE: the %d steps marked TO DO are added to THE SAME CARD. No card is created." % todo)
            if third is None:
                return self.not_typed()
            if took <= 12 * 60:
                break
            print("\nThat preview is now more than 12 minutes old, and a preview is good for 15. A new one is made. Read it and type ITS fingerprint.")
            self.summary.append("  That preview was more than 12 minutes old when its fingerprint was typed, so it was not used, and a new one was made")
            third = None
        if third is None:
            return self.not_typed()
        if second:
            self.step("refused-preview-made-before-the-card", "confirm the SECOND preview, which was made before the card existed. Expected: refused, because a card carries the key now, or because it is too old by now", "confirm",
                      "--fingerprint", second, *who, "--stop-after", "1", expect=1,
                      words=("REFUSED: the change is not the one that was previewed: THE PREVIEW FOUND NO CARD WITH THE KEY, AND ONE IS THERE NOW, so no card is created", "REFUSED: this preview is too old"))
        self.step("write-2-completed", "WRITE 2, THE SECOND REAL WRITE. Expected: the missing steps are done on the same card, and it is read back", "confirm", "--fingerprint", third, *who, "--result", self.result,
                  expect=0, words="ALL DONE: the write of the key %s is complete, as one card" % self.asked["key"], show=True, also="%s by this run." % ("1 step was done" if todo == 1 else "%d steps were done" % todo))
        try:
            with open(self.result, encoding="utf-8") as f:
                kept = f.read()
            kept = kept.startswith("# Result record: one card written in several steps to Trello") and "- Status: complete" in kept
        except OSError:
            kept = False
        if not kept:
            print("\nSTOPPED: the write was completed, and the result record was not saved where it should be. DO NOT DELETE ANYTHING. Tell the assistant.")
            self.stop("STOPPED: the write was completed and the result record was not saved.")
            return 1
        text = self.step("nothing-to-do", "preview again. Expected: nothing to do", "preview", expect=0, words="NOTHING TO DO. Nothing has been written.", absent="Fingerprint of this preview:", also="EVERY STEP IS ALREADY THERE.")
        cards_last = re.findall(r"open and archived, was read \(([0-9]+) cards?\)", text)
        if cards_first is not None and cards_last:
            one_more = int(cards_last[0]) == cards_first + 1
            self.summary.append("  The tool read %d cards on the board in the first preview and %s in this one: one more, the one card this sequence made: %s. (These are the tool's own counts.)" % (cards_first, cards_last[0], "yes" if one_more else "NO"))
            print("    The board had %d cards at the first preview and has %s now: one more: %s" % (cards_first, cards_last[0], "yes" if one_more else "NO"))
        self.step("refused-used", "confirm again with the used fingerprint. Expected: refused", "confirm", "--fingerprint", third, *who, "--stop-after", "1", expect=1, words="REFUSED: the preview %s has been used" % third)
        print("\nONE THING ONLY YOU CAN CHECK. Look at the board in Trello, in your browser.")
        asked = "Is there ONE card \"%s\", with the checklist of two items, the two labels%s? Type yes or no: " % (self.asked["title"], ", and your sentence still in its description" if edited == "done" else "")
        try:
            seen = input(asked).strip().lower()
        except EOFError:
            seen = ""
        self.summary += ["", "The person at the terminal was asked to look at the board in their browser: %s Answered: %s" % (asked.replace(" Type yes or no: ", ""), seen if seen in ("yes", "no") else "something other than yes or no")]
        if seen != "yes":
            self.stop("NOT DONE. The writes were sent and every step ended as expected, but the person looking at the board did not answer yes.")
            print("\nNOT DONE. Every step ended as expected, but you did not answer yes. DO NOT DELETE ANYTHING. Tell the assistant what you see on the board.")
            return 1
        self.stop("DONE. One card was made, in two runs. Every step ended as expected, and the person looking at the board answered yes.")
        print("\nDONE. One card was made, in two runs. Every step ended as expected.")
        return 0


if __name__ == "__main__":
    sequence = Sequence("--rehearse" in sys.argv)
    try:
        sys.exit(sequence.main(resume="--resume" in sys.argv))
    except KeyboardInterrupt:
        print("\nINTERRUPTED BY YOU (Ctrl-C). %s" % ("A STEP MAY HAVE BEEN PART WAY THROUGH A WRITE. DO NOT DELETE ANYTHING. Look at the board, and run this again with --resume, or tell the assistant."
                                                    if sequence.wrote else "No command that can write had been run. The sequence can be run again."))
        sequence.stop("INTERRUPTED by the person at the terminal during or after step %d.%s" % (sequence.number, " A command that can write had been run." if sequence.wrote else ""))
        sys.exit(1)
    finally:
        if sequence.rehearse:
            shutil.rmtree(sequence.temp, ignore_errors=True)
