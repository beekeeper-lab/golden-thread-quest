#!/usr/bin/env python3
"""Makes the records for the quest trello-add-checklist-item, against the MADE-UP Trello. No real Trello is contacted.

    logs/checklist-check.txt   the preview, the card read back, a checklist that does not exist, an item already there
    logs/preview.txt           the workflow stopping at a preview, with the made-up Trello unchanged
    logs/confirmation.txt      the refusals, then the approved run
    logs/rerun.txt             the approved workflow run again
    logs/batch.txt             several items in one confirmed batch (a stretch goal)

Each command is run as a person would run it, from the `participant` folder, and its output is copied in whole. The
state folder is a temporary one outside the repository; in the records it is written $STATE.

TWO KINDS OF CHECK, and each says which it is. A check that says "the made-up Trello's own state file" was made by
this script opening that file and reading: each checklist's items, their texts, ticks and order, the writes (POSTs)
the made-up Trello received and the reads (GETs) it received. "Nothing written" means that file, leaving out its
list of reads, is exactly what it was. A check that says "the tool says" or "the output" looks only at what the tool
printed, and shows that the words are there, not that they are true.

Run from anywhere:  python3 scripts/record_evidence.py        Exit code 0 if every check passed, 1 if not.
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
SKILL = "skills/trello-add-checklist-item"
TOOL, FAKE = SKILL + "/checklist.py", SKILL + "/fake_trello.py"
FIX = SKILL + "/fixtures"
ALLOW = FIX + "/fake-allowlist.json"
BAR = "-" * 78
DOD, RELEASE, STEPS = "80d000000000000000000001", "80d000000000000000000002", "80d000000000000000000007"
START = [("Write the tests", True), ("Update the docs", False), ("Check error MESSAGES", False)]       # card one's "Definition of done", as the made-up Trello starts
NEW = "Check the error messages are translated"


class Record:
    def __init__(self, name, title):
        self.name, self.checks, self.failed = name, 0, []
        self.state = os.path.join(tempfile.mkdtemp(prefix="gtq-checklist-record-"), "state")
        os.makedirs(self.state)
        self.lines = [title, "trello-add-checklist-item, attempt trello-attempt-009. Recorded by scripts/record_evidence.py.",
                      "Against the made-up Trello (skills/trello-add-checklist-item/fake_trello.py). Every card and item is made up. No real Trello was contacted.",
                      "Commands are run from the `participant` folder. $STATE is a temporary folder outside the repository.", ""]

    def say(self, text=""):
        self.lines.append(text)

    def part(self, title):
        self.say("")
        self.say("=" * 78)
        self.say(title)

    def run(self, tool, arguments, show=True):
        done = subprocess.run([sys.executable, "-B", tool] + arguments, cwd=PARTICIPANT, capture_output=True, text=True, timeout=120)
        hide = lambda text: text.replace(self.state, "$STATE").replace(os.path.dirname(self.state), "$TEMP")       # noqa: E731
        output = hide(done.stdout + done.stderr)
        if show:
            self.say("$ python3 %s %s" % (tool, hide(" ".join(a if " " not in a else '"%s"' % a for a in arguments))))
            self.say(BAR)
            self.lines += output.rstrip("\n").split("\n")
            self.say(BAR)
            self.say("exit code: %d" % done.returncode)
        return done.returncode, output

    def tool(self, command, *arguments):
        return self.run(TOOL, [command, "--source", "fake", "--state", self.state] + list(arguments))

    def fake(self, *arguments):
        return self.run(FAKE, list(arguments) + ["--state", self.state])

    def held(self):
        """The made-up Trello's own state file, read by this script: (sha256 of it without its list of reads,
        {checklist id: [(item id, text, ticked)] in the order shown}, the POSTs it received)."""
        path = os.path.join(self.state, "fake-trello.json")
        if not os.path.exists(path):
            self.run(FAKE, ["show", "--state", self.state], show=False)
        with open(path, encoding="utf-8") as f:
            state = json.load(f)
        self.gets = state.pop("gets")
        lists = {cid: [(row["id"], row["name"], row["state"] == "complete") for row in sorted(c["checkItems"], key=lambda r: r["pos"])] for cid, c in state["checklists"].items()}
        return hashlib.sha256(json.dumps(state, sort_keys=True).encode("utf-8")).hexdigest(), lists, state["posts"]

    def saved_previews(self):
        folder = os.path.join(self.state, "previews")
        return sorted(os.listdir(folder)) if os.path.isdir(folder) else []

    def check(self, passed, what):
        self.checks += 1
        self.say("  %s %s" % ("ok  " if passed else "FAIL", what))
        if not passed:
            self.failed.append(what)

    def unchanged(self, before, what):
        after = self.held()
        self.say("  The made-up Trello's own state file (without its list of reads), sha256 before %s, after %s. POSTs it has received: %d." % (before[0][:16], after[0][:16], len(after[2])))
        self.check(after[0] == before[0], "NOTHING WRITTEN: %s, the made-up Trello's own state file holds exactly what it held" % what)

    def close(self):
        self.say("")
        self.say("RESULT: ALL CHECKS PASSED. %d checks." % self.checks if not self.failed else "RESULT: %d OF %d CHECKS FAILED: %s" % (len(self.failed), self.checks, "; ".join(self.failed)))
        with open(os.path.join(ATTEMPT, "logs", self.name), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(self.lines) + "\n")
        print("%s: %s" % (self.name, self.lines[-1]))
        shutil.rmtree(os.path.dirname(self.state), ignore_errors=True)
        return not self.failed


def fingerprint_in(output):
    found = re.search(r"^Fingerprint of this preview: ([0-9a-f]{12})$", output, re.M)
    return found.group(1) if found else None


def request(name):
    return ["--request", "%s/%s.json" % (FIX, name), "--allowlist", ALLOW]


def texts(rows):
    return [(text, ticked) for _, text, ticked in rows]


def checklist_check():
    r = Record("checklist-check.txt", "The preview, the card read back, a checklist that does not exist, and an item that is already there")
    r.part("0. What the made-up Trello holds at the start")
    r.fake("show")
    start = r.held()
    r.check(texts(start[1][DOD]) == START, "the made-up Trello's own state file: card one's checklist \"Definition of done\" has three items, the first ticked")

    r.part("1. THE PREVIEW names the card, the checklist and the position")
    code, out = r.tool("preview", *request("add-one"))
    fingerprint = fingerprint_in(out)
    r.check(code == 0 and "Card:       card id 80c000000000000000000001 (short link fakeC001)." in out and 'Checklist:  "Definition of done" (checklist id %s).' % DOD in out
            and '    The exact text:  "%s"' % NEW in out and 'in the checklist "Definition of done", at the bottom. Not ticked.' in out,
            "THE PREVIEW SHOWS THE EXACT TEXT, THE CARD, THE CHECKLIST AND THE POSITION (criterion 1), in the output")
    r.unchanged(start, "after the preview")

    r.part("2. THE APPROVED ADD, and THE CARD READ BACK")
    code, out = r.tool("confirm", *request("add-one"), "--fingerprint", fingerprint or "none", "--confirmed-by", "the participant")
    _, lists, posts = r.held()
    r.say("  The made-up Trello's own state file, read by this script. The checklist now, in order:")
    for place, (item_id, text, ticked) in enumerate(lists[DOD], 1):
        r.say("    %d. %s [%s] %s" % (place, item_id, "x" if ticked else " ", json.dumps(text)))
    r.check(code == 0 and "is exactly the text previewed, %s: yes" % json.dumps(NEW) in out and "it is unchecked: yes" in out and "it is at the bottom of the checklist, place 4 of 4: yes" in out,
            "the tool says it read the card back and found the item with the same text, unchecked, in the intended checklist, at that position")
    r.check(texts(lists[DOD]) == START + [(NEW, False)] and texts(lists[RELEASE]) == texts(start[1][RELEASE]),
            "THE ITEM READ BACK MATCHES THE TEXT PREVIEWED AND IS UNCHECKED (criterion 2): the made-up Trello's own state file shows the three items as they were and a fourth, last, with exactly that text, not ticked. The card's other checklist is as it was")
    r.check(posts == [{"path": "/checklists/%s/checkItems" % DOD, "body": {"name": NEW, "pos": "bottom", "checked": False}}],
            "the made-up Trello received one POST: that text, bottom, not ticked, to that checklist, and nothing else")
    code, out = r.tool("check", "--fingerprint", fingerprint or "none")
    r.check(code == 0 and "FOUND: every item this run added is there, with the text asked for, unchecked, once." in out and len(r.held()[2]) == 1, "the check command, which only reads, finds it again, and sent no write")

    r.part("3. A CHECKLIST THAT DOES NOT EXIST is refused")
    before, previews = r.held(), r.saved_previews()
    code, out = r.tool("preview", *request("no-such-checklist"))
    r.check(code == 1 and 'REFUSED: THE CARD HAS NO CHECKLIST NAMED "Launch plan".' in out and fingerprint_in(out) is None and r.saved_previews() == previews,
            "exit code 1, the reason is given, no fingerprint is issued and no preview is saved: there is nothing that could be confirmed")
    r.unchanged(before, "after the refusal")
    r.check(len(r.held()[1]) == len(before[1]), "and no checklist was created: the made-up Trello's own state file has the same %d checklists" % len(before[1]))
    r.say("")
    r.say("3b. A name the card has TWICE is refused too, because the name would not say which checklist is meant:")
    code, out = r.tool("preview", *request("two-of-one-name"))
    r.check(code == 1 and 'the card has 2 checklists named "Todo"' in out and fingerprint_in(out) is None, "exit code 1 and no fingerprint")
    r.unchanged(before, "after that refusal too")

    r.part("4. AN ITEM ALREADY PRESENT IN THE LIVE CHECKLIST is detected and not added again")
    r.say("The request asks for \"check error messages\". The live checklist holds \"Check error MESSAGES\": the same words, typed another way.")
    before = r.held()
    reads_before = r.gets.count("/cards/80c000000000000000000001/checklists")
    code, out = r.tool("preview", *request("already-there"))
    r.check(code == 0 and "NOTHING TO ADD. Nothing has been written." in out and "ITEM 1 of 1.  ALREADY THERE. It is not added again" in out and "as item id 80f000000000000000000003." in out
            and fingerprint_in(out) is None, "exit code 0: the tool says the item is already there, names the live item it found, and issues no fingerprint")
    r.unchanged(before, "after the preview")
    reads_after = r.gets.count("/cards/80c000000000000000000001/checklists")
    r.say("  The made-up Trello's own list of the reads it received: the card's checklists had been read %d times before this preview and %d times after it." % (reads_before, reads_after))
    r.check(reads_after - reads_before == 2,
            "the made-up Trello's own state file shows it was asked for the card's checklists twice DURING this preview, once for each of its two looks. That the item was found in what Trello returned, and not in a saved copy, is shown by 4b, where the item is one that no file could have held")
    r.say("")
    r.say("4b. An item someone else adds AFTER a preview and before its confirmation. A new preview is made for another item, then someone adds that item:")
    code, out = r.run(TOOL, ["preview", "--source", "fake", "--state", r.state, "--request", make_request(r, "late", ["Ask legal to review"]), "--allowlist", ALLOW])
    late = fingerprint_in(out) or "none"
    r.fake("add", "--card", "1", "--checklist", "Definition of done", "--text", "ask LEGAL to review")
    before = r.held()
    code, out = r.run(TOOL, ["confirm", "--source", "fake", "--state", r.state, "--request", os.path.join(os.path.dirname(r.state), "late.json"), "--allowlist", ALLOW, "--fingerprint", late, "--confirmed-by", "the participant"])
    r.check(code == 1 and "THE CHECKLIST HAS CHANGED SINCE THE PREVIEW" in out and "ITEM 1 OF THE REQUEST IS THERE NOW, so it is not added" in out, "exit code 1: the confirmation read the live checklist again, found the item there, and added nothing")
    r.unchanged(before, "after the refusal")
    r.say("")
    r.say("WHAT THIS DOES NOT SHOW. A real Trello: that is the real run. And two items with different words that mean the same thing: no check here can tell.")
    return r.close()


def make_request(r, name, items, card="fakeC001", checklist_name="Definition of done"):
    path = os.path.join(os.path.dirname(r.state), name + ".json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"card": card, "checklist": checklist_name, "position": "bottom", "items": items}, f)
    r.say("  $TEMP/%s.json holds: %s" % (name, json.dumps({"card": card, "checklist": checklist_name, "position": "bottom", "items": items})))
    return path


def preview():
    r = Record("preview.txt", "The workflow stopping at a preview, with nothing written")
    r.part("0. What the made-up Trello holds before the preview")
    r.fake("show")
    before = r.held()
    r.part("1. THE PREVIEW: one item for card one's checklist \"Definition of done\"")
    code, out = r.tool("preview", *request("add-one"))
    r.held()
    r.check(code == 0 and out.startswith("PREVIEW. Nothing has been written."), "exit code 0, and it stops at a preview")
    r.check("Board:      board id 80b000000000000000000001. On the sandbox allowlist: yes." in out and "List:       list id 80a000000000000000000001." in out,
            "THE PREVIEW SHOWS THE BOARD AND THE LIST (criterion 4), by their ids and, on screen, their names. This record is of the screen. What is SAVED of other people's text is shown in part 4")
    r.check('The exact text:  "%s"' % NEW in out and 'to checklist id %s:  name = the text above,  pos = "bottom",  checked = false' % DOD in out,
            "AND THE EXACT CHANGE (criterion 4): the text, the checklist, the position, and exactly what would be sent")
    r.check("Write scope for this board: yes. Read: yes. It expires: 2027-01-01T00:00:00.000Z." in out and r.gets.count("/tokens/[the token]") == 2,
            "THE TOKEN'S WRITE SCOPE AND EXPIRY are in the output, and the made-up Trello's own state file shows its token record was asked for twice")
    r.check("  GET /tokens/[the token]" in out and "made-up-token-for-the-fake" not in out,
            "in the tool's own list of its requests the address that holds the token is written /tokens/[the token]. The made-up token itself is nowhere in the output")
    r.check("Permission check, asked of Trello: the token's member is on this board as: normal." in out and r.gets.count("/boards/80b000000000000000000001/memberships") == 2,
            "THE PERMISSION CHECK IS RECORDED (criterion 5): the output gives its result, and the made-up Trello's own state file shows the board's memberships were asked for. A no is a refusal: part 3")
    r.check("Duplicate check, made against the checklist as Trello returned it for this preview" in out and "of the 1 item asked for, already there: 0." in out and "Where Trello cannot check:" in out,
            "THE DUPLICATE CHECK IS RECORDED, with a statement of where Trello cannot check (criterion 5)")
    r.check(fingerprint_in(out) is not None and "(15 minutes after it was made)" in out, "the preview has a fingerprint and a stated time limit (criterion 7)")
    r.part("2. What the made-up Trello holds after the preview")
    r.fake("show")
    r.unchanged(before, "after the preview (criterion 4)")
    r.check(r.held()[2] == [], "and the made-up Trello's own state file shows it has received no POST")
    snapshots = re.findall(r"^Snapshot of the card's checklists, as Trello returned them, (?:before|after) the preview: +([0-9a-f]{16})$", out, re.M)
    r.check(len(snapshots) == 2 and snapshots[0] == snapshots[1], "the tool says its own before-and-after snapshots are the same: %s. (It would refuse otherwise; the check that Trello is unchanged is the one above, on the state file)" % " and ".join(snapshots))
    r.part("3. THE PERMISSION CHECK, WHEN THE ANSWER IS NO")
    r.say("3a. The made-up Trello is told that the token may read boards and may not write to them:")
    r.fake("set", "--read-only")
    before = r.held()
    code, out = r.tool("preview", *request("add-one"))
    r.check(code == 1 and "this token may not write to this board" in out and fingerprint_in(out) is None, "exit code 1 and no fingerprint: the token has no write scope")
    r.unchanged(before, "after the refusal")
    r.say("3b. And that the member is only an observer of the board:")
    r.fake("set", "--observer")
    before = r.held()
    code, out = r.tool("preview", *request("add-one"))
    r.check(code == 1 and "the token's member is an observer of the board" in out and fingerprint_in(out) is None, "exit code 1 and no fingerprint: the member may not change the board")
    r.unchanged(before, "after that refusal too")
    r.part("4. WHAT IS SAVED OF OTHER PEOPLE'S TEXT. A fresh made-up Trello, and the same preview with its output also saved to a file")
    other = os.path.join(os.path.dirname(r.state), "second-state")
    saved_to = os.path.join(os.path.dirname(r.state), "saved-preview.txt")
    code, out = r.run(TOOL, ["preview", "--source", "fake", "--state", other, "--log", saved_to] + request("add-one"))
    with open(saved_to, encoding="utf-8") as f:
        saved = f.read()
    theirs = ["Made-up sandbox board", "Doing", "Made-up card one", "Write the tests", "Update the docs", "Check error MESSAGES", "80e000000000000000000001"]
    r.say("  The file it saved, $TEMP/saved-preview.txt, read by this script. Its lines about the board, the list, the card, the checklist's present items and the token:")
    r.lines += ["  | " + line for line in saved.split("\n") if "not saved" in line]
    r.check(code == 0 and all(text in out for text in theirs) and not any(text in saved for text in theirs) and '"%s"' % NEW in saved,
            "the screen shows the board's, list's and card's names, the checklist's three present items and the member's id; the saved file holds NONE of those seven, and does hold the item to add, which is the participant's own text")
    return r.close()


def confirmation():
    r = Record("confirmation.txt", "The refusals with nothing written, then the approved run")
    r.part("0. A preview is made and read")
    code, out = r.tool("preview", *request("add-one"))
    fingerprint = fingerprint_in(out) or "none"
    before = r.held()
    r.say("  Each refusal below, except 4a, is made with the command that CAN write. If one were not refused, it would send a write.")

    r.part("1. REFUSED: A MISSING CONFIRMATION. The confirm command with no fingerprint")
    code, out = r.tool("confirm", *request("add-one"), "--confirmed-by", "the participant")
    r.check(code == 1 and "REFUSED: no confirmation was given." in out, "exit code 1: no confirmation was given (criterion 7)")
    r.unchanged(before, "after the refusal")

    r.part("2. REFUSED: A CHANGE THAT DIFFERS FROM THE PREVIEW. A request file of the same name that asks for another text")
    changed = os.path.join(os.path.dirname(r.state), "changed")
    os.makedirs(changed)
    body = {"card": "fakeC001", "checklist": "Definition of done", "position": "bottom", "items": ["Delete the old reports"]}
    with open(os.path.join(changed, "add-one.json"), "w", encoding="utf-8") as f:
        json.dump(body, f)
    r.say("  $TEMP/changed/add-one.json holds: %s" % json.dumps(body))
    code, out = r.tool("confirm", "--request", os.path.join(changed, "add-one.json"), "--allowlist", ALLOW, "--fingerprint", fingerprint, "--confirmed-by", "the participant")
    r.check(code == 1 and "the change is not the one that was previewed" in out, "exit code 1: the change is not the one that was previewed (criterion 7)")
    r.unchanged(before, "after the refusal")

    r.part("3. REFUSED: A PREVIEW OLDER THAN THE TIME LIMIT. The test clock is moved 16 minutes on; the limit is 15")
    code, out = r.tool("confirm", *request("add-one"), "--fingerprint", fingerprint, "--confirmed-by", "the participant", "--pretend-minutes-later", "16")
    r.check(code == 1 and "this preview is too old. It was made 16 minutes ago and the limit is 15" in out, "exit code 1: the preview is too old (criterion 7)")
    r.unchanged(before, "after the refusal")
    r.say("  The limit is tested here with the tool's own test clock, which can only make a preview older. No record waits 15 real minutes.")

    r.part("3b. REFUSED: A FINGERPRINT THAT IS NOT THIS PREVIEW'S, and a saved preview that was altered")
    wrong = "0123456789ab" if fingerprint != "0123456789ab" else "ba9876543210"
    code, out = r.tool("confirm", *request("add-one"), "--fingerprint", wrong, "--confirmed-by", "the participant")
    r.check(code == 1 and "there is no preview with the fingerprint %s" % wrong in out, "exit code 1: a well-formed fingerprint that belongs to no preview is refused")
    saved_path = os.path.join(r.state, "previews", fingerprint + ".json")
    with open(saved_path, encoding="utf-8") as f:
        original = f.read()
    altered = json.loads(original)
    altered["proposal"]["items"][0]["text"] = "Delete the old reports"
    with open(saved_path, "w", encoding="utf-8") as f:
        json.dump(altered, f)
    r.say("  This script now edits the saved preview %s, so that its item's text is another, and confirms it with its own fingerprint:" % fingerprint)
    code, out = r.tool("confirm", *request("add-one"), "--fingerprint", fingerprint, "--confirmed-by", "the participant")
    r.check(code == 1 and "has been altered since it was made" in out, "exit code 1: what the saved preview holds no longer matches its fingerprint (criterion 7)")
    r.unchanged(before, "after both refusals")
    with open(saved_path, "w", encoding="utf-8") as f:
        f.write(original)
    r.say("  The saved preview is put back as it was.")

    r.part("4. REFUSED: A BOARD THAT IS NOT ON THE SANDBOX ALLOWLIST")
    r.say("4a. A preview for a card on the made-up team board, which the allowlist does not list:")
    code, out = r.tool("preview", *request("other-board"))
    r.check(code == 1 and "is not on the sandbox allowlist" in out and fingerprint_in(out) is None, "exit code 1 and no fingerprint: the board is not on the allowlist (criterion 6)")
    r.say("4b. The approved preview, confirmed with an allowlist that lists no board:")
    empty = os.path.join(os.path.dirname(r.state), "empty-allowlist.json")
    with open(empty, "w", encoding="utf-8") as f:
        json.dump({"sandbox_boards": []}, f)
    code, out = r.tool("confirm", "--request", FIX + "/add-one.json", "--allowlist", empty, "--fingerprint", fingerprint, "--confirmed-by", "the participant")
    r.check(code == 1 and "is not on the sandbox allowlist" in out, "exit code 1: with no board listed, the confirmation is refused too (criterion 6)")
    r.unchanged(before, "after both refusals")
    r.check(r.held()[2] == [], "after all the refusals above the made-up Trello's own state file shows it has received no POST at all")

    r.part("5. THE APPROVED RUN: the confirmation names the preview's fingerprint, and the write happens in the same run")
    result = os.path.join(os.path.dirname(r.state), "result.md")
    code, out = r.tool("confirm", *request("add-one"), "--fingerprint", fingerprint, "--confirmed-by", "the participant", "--result", result)
    _, lists, posts = r.held()
    r.check(code == 0 and "CONFIRMATION for preview %s, given by: the participant" % fingerprint in out,
            "the approved run was given the fingerprint %s, that of the preview in part 0, and its output names it. That the fingerprint MATTERS is shown by parts 1, 2, 3 and 3b, where without it, or with another, or with an altered preview, nothing was written" % fingerprint)
    r.check(len(before[2]) == 0 and len(posts) == 1,
            "GIVEN IN THE SAME SESSION AS THE WRITE (criterion 7): the made-up Trello's own state file shows no POST before this one command and one POST after it. The confirmation was an argument of that command")
    r.check(posts == [{"path": "/checklists/%s/checkItems" % DOD, "body": {"name": NEW, "pos": "bottom", "checked": False}}] and texts(lists[DOD]) == START + [(NEW, False)],
            "the made-up Trello's own state file: one POST, of that text, bottom, unticked; and the checklist is the three items it had and the new one, last, not ticked (criterion 2)")
    with open(result, encoding="utf-8") as f:
        record = f.read()
    new_id = lists[DOD][-1][0]
    r.say("")
    r.say("The result record the run saved (this one is of the made-up Trello; the one handed in is of the real run):")
    r.lines += ["  | " + line for line in record.rstrip("\n").split("\n")]
    r.say("  The made-up Trello's own state file: the new item's id is %s." % new_id)
    written = re.search(r"^- Item 1\. Written at: (20[0-9]{2}-[0-9]{2}-[0-9]{2} [0-9:]{8}) UTC$", record, re.M)
    clock = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    close_in_time = written is not None and abs((clock - datetime.datetime.strptime(written.group(1), "%Y-%m-%d %H:%M:%S")).total_seconds()) < 120
    r.check(all(word in record for word in ("- Board id: 80b000000000000000000001", "- List id: 80a000000000000000000001", "- Card id: 80c000000000000000000001",
                                            "- Item 1. Identifier of what was created: Trello checklist item id %s. Status: written" % new_id, "- Confirmed by: the participant, at ")) and close_in_time,
            "THE RESULT RECORD (criterion 8) holds the board, list and card ids, a time within two minutes of this script's own clock, the name given with the confirmation, and as the identifier of what was created the id the made-up Trello itself gave the item: %s" % new_id)
    return r.close()


def rerun():
    r = Record("rerun.txt", "The approved workflow run a second time")
    r.part("0. The approved run, once")
    code, out = r.tool("preview", *request("add-one"))
    first = fingerprint_in(out) or "none"
    time.sleep(1.1)                 # so that the second preview is made at another second and has another fingerprint
    r.say("")
    r.say("A second preview of the same request is made before the first is confirmed, as a person who asked twice might, or an agent starting from a stale copy:")
    code, out = r.tool("preview", *request("add-one"))
    second = fingerprint_in(out) or "none"
    r.check(first != second and "none" not in (first, second), "two previews, two fingerprints: %s and %s" % (first, second))
    code, out = r.tool("confirm", *request("add-one"), "--fingerprint", first, "--confirmed-by", "the participant")
    after_first = r.held()
    r.check(code == 0 and texts(after_first[1][DOD]) == START + [(NEW, False)] and len(after_first[2]) == 1, "the first is confirmed. The made-up Trello's own state file: four items, the new one last, one POST")

    r.part("1. THE SAME CONFIRMATION AGAIN, with the fingerprint that was used")
    code, out = r.tool("confirm", *request("add-one"), "--fingerprint", first, "--confirmed-by", "the participant")
    r.check(code == 1 and "has been used (recorded as 'written'). A fingerprint is used once" in out, "exit code 1: a fingerprint is used once")
    r.unchanged(after_first, "after the refusal")

    r.part("2. THE WHOLE WORKFLOW AGAIN: a new preview of the same request")
    code, out = r.tool("preview", *request("add-one"))
    r.check(code == 0 and out.startswith("NOTHING TO ADD. Nothing has been written.") and "ALREADY THERE. It is not added again" in out and fingerprint_in(out) is None,
            "the preview reads the live checklist, finds the item there, and issues no fingerprint: there is nothing to confirm")
    r.unchanged(after_first, "after the second preview")

    r.part("3. THE OTHER PREVIEW, made before the add and still within its time limit, is confirmed now")
    r.say("This is the quest's scenario: a run that starts from a stale picture of the checklist. Its confirmation is valid and unused.")
    code, out = r.tool("confirm", *request("add-one"), "--fingerprint", second, "--confirmed-by", "the participant")
    r.check(code == 1 and "THE CHECKLIST HAS CHANGED SINCE THE PREVIEW" in out and "ITEM 1 OF THE REQUEST IS THERE NOW, so it is not added" in out,
            "exit code 1: the confirmation read the live checklist, saw it was not what its preview saw, and that the item is there now")
    now = r.held()
    r.check(now[0] == after_first[0] and len(now[2]) == 1 and sum(1 for _, text, _ in now[1][DOD] if text == NEW) == 1,
            "NO DUPLICATE (criterion 9): the made-up Trello's own state file still shows the item once and one POST in all")

    r.part("4. WOULD THE MADE-UP TRELLO ITSELF HAVE REFUSED A SECOND ITEM OF THE SAME TEXT? In a throwaway copy, the item is added twice directly, without the tool")
    other = os.path.join(os.path.dirname(r.state), "throwaway")
    for _ in range(2):
        r.run(FAKE, ["add", "--card", "1", "--checklist", "Definition of done", "--text", NEW, "--state", other])
    with open(os.path.join(other, "fake-trello.json"), encoding="utf-8") as f:
        twice = sum(1 for row in json.load(f)["checklists"][DOD]["checkItems"] if row["name"] == NEW)
    r.check(twice == 2, "no: the made-up Trello stored it twice, as the real Trello would. Only the tool stood in the way in parts 1 to 3")

    r.part("5. What the made-up Trello holds at the end")
    r.fake("show")
    r.say("")
    r.say("THE LIMIT (criterion 9). Trello does not refuse a second item with the same text, and its request to add an item has no 'only if there")
    r.say("is none like it' condition. The tool reads the live checklist just before each write. Between that read and the write there is a")
    r.say("moment in which another person or program could add the same item; two would then be there. A person would notice in the output:")
    r.say("after each write the tool counts the items with that text and reports more than one as something a person must look at. They would")
    r.say("also see two items on the card. One run at a time may confirm a request in one state folder on one computer; nothing stops a run on")
    r.say("another computer. That is this script's statement of the limit, not something it tested.")
    return r.close()


def batch():
    r = Record("batch.txt", "Several items in one confirmed batch (a stretch goal)")
    r.part("0. What the made-up Trello holds at the start, and the request")
    start = r.held()
    with open(os.path.join(PARTICIPANT, FIX, "batch.json"), encoding="utf-8") as f:
        r.say("  %s/batch.json holds: %s" % (FIX, f.read().strip()))
    r.say("  The checklist \"Release steps\" holds: %s" % ", ".join(json.dumps(text) for _, text, _ in start[1][RELEASE]))
    r.part("1. ONE PREVIEW for three items, one of which is already there, typed another way")
    code, out = r.tool("preview", *request("batch"))
    fingerprint = fingerprint_in(out) or "none"
    r.check(code == 0 and "It asks for 3 items. To add: 2. Already there: 1." in out and len(re.findall(r"^Fingerprint of this preview: ", out, re.M)) == 1
            and "  ITEM 2 of 3.  ALREADY THERE. It is not added again" in out and "The checklist already holds it, as item id %s." % start[1][RELEASE][0][0] in out,
            "one preview, one fingerprint: two items to add, and the tool says item 2, \"tag the RELEASE\", is already there, naming the id the made-up Trello's own state file gives for \"Tag the release\"")
    r.unchanged(start, "after the preview")
    r.part("2. ONE CONFIRMATION adds the two, one at a time, each read back before the next is sent")
    code, out = r.tool("confirm", *request("batch"), "--fingerprint", fingerprint, "--confirmed-by", "the participant")
    _, lists, posts = r.held()
    r.check(code == 0 and "ALL DONE: 2 items added, 1 already there." in out and "NOT CREATED BY THIS RUN: it was already there" in out, "exit code 0: two added, one already there, and the result record says that one was not created by this run")
    r.check(texts(lists[RELEASE]) == texts(start[1][RELEASE]) + [("Write the release notes", False), ("Tell the support team", False)] and [p["body"]["name"] for p in posts] == ["Write the release notes", "Tell the support team"],
            "the made-up Trello's own state file: two POSTs, in the request's order, and the checklist is what it was plus those two, last, unticked. The item already there was not sent")
    r.part("3. A BATCH THAT FAILS PART WAY: three items, and the made-up Trello is told to refuse the second write")
    path = make_request(r, "three", ["One", "Two", "Three"])
    code, out = r.run(TOOL, ["preview", "--source", "fake", "--state", r.state, "--request", path, "--allowlist", ALLOW])
    third = fingerprint_in(out) or "none"
    r.fake("set", "--fail-post", "400", "--skip-posts", "1")
    code, out = r.run(TOOL, ["confirm", "--source", "fake", "--state", r.state, "--request", path, "--allowlist", ALLOW, "--fingerprint", third, "--confirmed-by", "the participant"])
    _, lists, posts = r.held()
    names = [text for _, text, _ in lists[DOD]]
    r.check(code == 2 and "A PERSON NEEDS TO LOOK: item 2: Trello answered 400 to the write" in out and "Added in this run before it stopped: item 1" in out and "Not sent: item 3." in out
            and "Nothing has been written." not in out and "RESULT RECORD" in out,
            "exit code 2, the code for 'a person needs to look', and not 1, which would mean nothing was written: the tool says item 2 was refused, item 1 was added and item 3 was not sent, and it still gives its result record")
    r.check(names.count("One") == 1 and "Two" not in names and "Three" not in names and len(posts) == 4, "the made-up Trello's own state file agrees: \"One\" is there once, \"Two\" and \"Three\" are not, and the third write was never sent")
    code, out = r.run(TOOL, ["preview", "--source", "fake", "--state", r.state, "--request", path, "--allowlist", ALLOW])
    r.check(code == 0 and "To add: 2. Already there: 1." in out, "a new preview of the same request finds the one that was added and offers only the other two")
    return r.close()


def main():
    good = [checklist_check(), preview(), confirmation(), rerun(), batch()]
    return 0 if all(good) else 1


if __name__ == "__main__":
    sys.exit(main())
