#!/usr/bin/env python3
"""Makes the records for the quest trello-move-card, against the MADE-UP Trello. No real Trello is contacted.

    logs/move-check.txt      the preview naming the source list, the destination list and the position; the board read
                             back with the card in the intended list, at the intended place, and nowhere else; and
                             the refusals: a missing list, an archived list, and moves the rules do not allow
    logs/preview.txt         the workflow stopping at a preview, with the made-up Trello unchanged
    logs/confirmation.txt    the four refusals, then the approved run
    logs/rerun.txt           the approved workflow run again

Each command is run as a person would run it, from the `participant` folder, and its output is copied in whole. The
state folder is a temporary one outside the repository; in the records it is written $STATE.

THESE RECORDS ARE OF THE SCREEN. They show the made-up board's name and the made-up cards' titles, because a person
at the screen is shown them. What the tool SAVES of other people's text is shown in preview.txt part 3, from a file
it saved.

TWO KINDS OF CHECK, and each says which it is. A check that says "the made-up Trello's own state file" was made by
this script opening that file and reading: which list each card is in, the order of each list's cards by position,
and the writes (PUTs) and reads (GETs) the made-up Trello received. "Nothing written" means that file, leaving out
its list of requests received, is exactly what it was. A check that says "the tool says" or "the output" looks only
at what the tool printed, and shows that the words are there, not that they are true.

Run from anywhere:  python3 scripts/record_evidence.py        Exit code 0 if every check passed, 1 if not.
"""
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
SKILL = "skills/trello-move-card"
TOOL, FAKE = SKILL + "/move.py", SKILL + "/fake_trello.py"
FIX = SKILL + "/fixtures"
BAR = "-" * 78
BOARD = "81b000000000000000000001"
TODO, DOING, REVIEW, DONE, IDEAS, OLD = ("81a%021d" % n for n in range(1, 7))
CARD = {n: "81c%021d" % n for n in range(1, 12)}
START = {TODO: [1, 2], DOING: [3, 4], REVIEW: [5, 6, 7], DONE: [8], IDEAS: [9], OLD: []}       # the made-up board as it starts: each list's open cards, top first


class Record:
    def __init__(self, name, title):
        self.name, self.checks, self.failed = name, 0, []
        self.temp = tempfile.mkdtemp(prefix="gtq-move-record-")
        self.state = os.path.join(self.temp, "state")
        os.makedirs(self.state)
        self.lines = [title, "trello-move-card, attempt trello-attempt-012. Recorded by scripts/record_evidence.py.",
                      "Against the made-up Trello (skills/trello-move-card/fake_trello.py). Every board, list, card and member is made up. No real Trello was contacted.",
                      "Commands are run from the `participant` folder. $STATE is a temporary folder outside the repository.", ""]

    def say(self, text=""):
        self.lines.append(text)

    def part(self, title):
        self.say("")
        self.say("=" * 78)
        self.say(title)

    def run(self, tool, arguments, show=True):
        done = subprocess.run([sys.executable, "-B", tool] + arguments, cwd=PARTICIPANT, capture_output=True, text=True, timeout=120)
        hide = lambda text: text.replace(self.state, "$STATE").replace(self.temp, "$TEMP")       # noqa: E731
        output = hide(done.stdout + done.stderr)
        if show:
            self.say("$ python3 -B %s %s" % (tool, hide(" ".join(a if " " not in a else '"%s"' % a for a in arguments))))
            self.say(BAR)
            self.lines += output.rstrip("\n").split("\n")
            self.say(BAR)
            self.say("exit code: %d" % done.returncode)
        return done.returncode, output

    def tool(self, command, *arguments):
        return self.run(TOOL, [command, "--source", "fake", "--state", self.state] + list(arguments))

    def fake(self, *arguments):
        return self.run(FAKE, [arguments[0], "--state", self.state] + list(arguments[1:]))

    def held(self):
        """The made-up Trello's own state file, read by this script: {"sha": of it without its list of requests
        received, "lists": {list id: [card ids, top first]}, "where": {card id: [every list that holds it]},
        "archived": [card ids], "puts": the PUTs it received, "gets": how many reads}."""
        path = os.path.join(self.state, "fake-trello.json")
        if not os.path.exists(path):
            self.run(FAKE, ["show", "--state", self.state], show=False)
        with open(path, encoding="utf-8") as f:
            state = json.load(f)
        log = state.pop("log")
        cards = state["cards"]
        order = {list_id: [card_id for card_id, card in sorted(cards.items(), key=lambda pair: (pair[1]["pos"], pair[0])) if card["idList"] == list_id and not card["closed"]] for list_id in state["lists"]}
        where = {card_id: [list_id for list_id in state["lists"] if cards[card_id]["idList"] == list_id] for card_id in cards}
        return {"sha": hashlib.sha256(json.dumps(state, sort_keys=True).encode("utf-8")).hexdigest(), "lists": order, "where": where, "archived": sorted(c for c in cards if cards[c]["closed"]),
                "puts": state["puts"], "gets": sum(1 for method, _ in log if method == "GET"), "log": log, "actions": state["actions"], "checklists": state["checklists"]}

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
        self.say("  The made-up Trello's own state file (without its list of requests received), sha256 before %s, after %s. PUTs it has received: %d." % (before["sha"][:16], after["sha"][:16], len(after["puts"])))
        self.check(after["sha"] == before["sha"] and len(after["puts"]) == len(before["puts"]), "NOTHING WRITTEN: %s, the made-up Trello's own state file holds exactly what it held, and it received no PUT" % what)
        return after

    def close(self):
        self.say("")
        self.say("RESULT: ALL CHECKS PASSED. %d checks." % self.checks if not self.failed else "RESULT: %d OF %d CHECKS FAILED: %s" % (len(self.failed), self.checks, "; ".join(self.failed)))
        with open(os.path.join(ATTEMPT, "logs", self.name), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(self.lines) + "\n")
        print("%s: %s" % (self.name, self.lines[-1]))
        shutil.rmtree(self.temp, ignore_errors=True)
        return not self.failed


def fingerprint_in(output):
    found = re.search(r"^Fingerprint of this preview: ([0-9a-f]{12})$", output, re.M)
    return found.group(1) if found else None


def request(name, workflow="workflow", allowlist="fake-allowlist", folder=FIX):
    return ["--request", "%s/%s.json" % (folder, name), "--workflow", "%s/%s.json" % (FIX, workflow), "--allowlist", "%s/%s.json" % (FIX, allowlist)]


def ids(numbers):
    return [CARD[n] for n in numbers]


def refused(r, title, arguments, words, also=()):
    """One refusal: the command, the reason in its output, and the made-up Trello's own state file unchanged."""
    r.say("")
    r.say(title)
    before, previews = r.held(), r.saved_previews()
    code, out = r.tool(*arguments)
    r.check(code == 1 and "REFUSED: " in out and words in out, "the tool says it is refused, with the reason: %s (exit code 1)" % json.dumps(words))
    for more in also:
        r.check(more in out, "the output also says: %s" % json.dumps(more))
    r.check(fingerprint_in(out) is None and r.saved_previews() == previews, "no fingerprint was issued, and the state folder holds no new saved preview")
    r.unchanged(before, "after this refusal")
    return out


def approve(r, name, by="the participant", extra=()):
    code, out = r.tool("preview", *request(name))
    fingerprint = fingerprint_in(out)
    return fingerprint, r.tool("confirm", *(request(name) + ["--fingerprint", fingerprint or "none", "--confirmed-by", by] + list(extra)))


def move_check():
    r = Record("move-check.txt", "MOVE CHECK: the source, the destination and the position are previewed; the board is read back; what is refused")
    r.part("PART 1. The preview names the source list, the destination list and the position.")
    start = r.held()
    r.check({k: v for k, v in start["lists"].items() if k in START} == {k: ids(v) for k, v in START.items()}, "the made-up Trello's own state file: the board starts as its description says, with card 1 at the top of \"To do\"")
    code, out = r.tool("preview", *request("plain-move"))
    fingerprint = fingerprint_in(out)
    r.check(code == 0 and out.startswith("PREVIEW. Nothing has been written."), "the output begins PREVIEW. Nothing has been written. (exit code 0)")
    r.check('SOURCE LIST:      "To do", stage 1 of 4. List id %s.' % TODO in out, "the output names the source list, by its name, its stage and its id")
    r.check('DESTINATION LIST: "Doing", stage 2 of 4. List id %s.' % DOING in out, "the output names the destination list, by its name, its stage and its id")
    r.check("POSITION:         at the top: place 1 of 3." in out, "the output names the position: the top, place 1 of 3")
    r.check(start["lists"][DOING] == ids([3, 4]), "the made-up Trello's own state file: the destination list holds 2 cards, so place 1 of 3 is right")
    r.check("in list id %s, at place 1 of 2." % TODO in out and start["lists"][TODO][0] == CARD[1], "the output says where the card is now, and the made-up Trello's own state file agrees: top of \"To do\"")
    r.unchanged(start, "after the preview")

    r.part("PART 2. The move is confirmed, and the board is read back: the card is in the intended list, at the intended place, and nowhere else.")
    code, out = r.tool("confirm", *(request("plain-move") + ["--fingerprint", fingerprint or "none", "--confirmed-by", "the participant"]))
    r.check(code == 0 and "ALL DONE: the card was moved once" in out, "the tool says ALL DONE (exit code 0)")
    for words in ("the card is in the destination list, list id %s: yes" % DOING, "it is at the top: place 1 of 3, and place 1 was wanted: yes", "found 1, in 1 list: yes", "no longer holds it, and its other cards are as they were: yes"):
        r.check(words in out, "the tool's read-back says: %s" % json.dumps(words))
    r.check(": NO" not in out, "no line of the tool's read-back says NO")
    after = r.held()
    r.say("  Now this script reads the made-up Trello's own state file, and does not take the tool's word:")
    r.check(after["lists"][DOING] == ids([1, 3, 4]), "the made-up Trello's own state file: \"Doing\" holds card 1, then 3, then 4. Card 1 is at the top, and the others kept their order")
    r.check(after["where"][CARD[1]] == [DOING] and CARD[1] not in after["archived"], "the made-up Trello's own state file: the list card 1 is in is \"Doing\", and it is not archived")
    r.say("       (This made-up Trello keeps ONE list for each card, as the real one does, so its file cannot show a card in two lists. That check shows")
    r.say("       WHICH list, and that it is not the old one. \"Nowhere else\" rests on that, and on the next two lines.)")
    r.check(after["lists"][TODO] == ids([2]), "the made-up Trello's own state file: \"To do\" holds only card 2 now")
    r.check(after["puts"] == [{"path": "/cards/%s" % CARD[1], "body": {"idList": DOING, "pos": "top"}}], "the made-up Trello's own state file: it received one PUT, for card 1, with exactly idList and pos")
    r.check({k: v for k, v in after["lists"].items() if k not in (TODO, DOING)} == {k: v for k, v in start["lists"].items() if k not in (TODO, DOING)}, "the made-up Trello's own state file: every other list is as it was")
    r.say("")
    r.say("The check command reads the card back again, and writes nothing:")
    code, out = r.tool("check", "--fingerprint", fingerprint or "none")
    r.check(code == 0 and "FOUND: the card is in the destination list, at the place asked, and nowhere else." in out, "the tool says FOUND (exit code 0)")
    r.unchanged(after, "after the check command")

    r.part("PART 3. A destination that does not exist, or is archived, is refused BEFORE any preview. Nothing is written.")
    r.say("The made-up board has no list named \"Testing\", and its list \"Old\" is archived. Each is asked for twice: once with the usual order of")
    r.say("stages, and once with an order of stages that names the list, so that the only thing wrong is the list itself.")
    refused(r, "A list that does not exist:", ["preview"] + request("to-missing-list"), 'THE DESTINATION LIST DOES NOT EXIST: no list on the board is named "Testing"')
    refused(r, "The same, where the workflow file names \"Testing\" as a stage:", ["preview"] + request("to-missing-list", "workflow-with-missing"), 'THE DESTINATION LIST DOES NOT EXIST: no list on the board is named "Testing"')
    refused(r, "A list that is archived:", ["preview"] + request("to-archived-list"), 'THE DESTINATION LIST IS ARCHIVED: the board\'s only list named "Old" is archived')
    refused(r, "The same, where the workflow file names \"Old\" as a stage:", ["preview"] + request("to-archived-list", "workflow-with-old"), 'THE DESTINATION LIST IS ARCHIVED: the board\'s only list named "Old" is archived')

    r.part("PART 4. Moves the rules do not allow are refused, with the reason. Nothing is written.")
    refused(r, "Forward past a stage (\"To do\" to \"Review\"):", ["preview"] + request("skip-a-stage"), 'it goes forward past 1 stage ("Doing")', ['Move it to "Doing" first'])
    refused(r, "Straight to the last stage (\"To do\" to \"Done\"):", ["preview"] + request("straight-to-done"), 'it goes forward past 2 stages ("Doing", "Review")')
    refused(r, "Into a list that is not a stage (\"Ideas\"):", ["preview"] + request("not-a-stage"), "'to' names \"Ideas\", which is not a stage in the workflow file")
    r.say("")
    held = r.held()
    items = [item["state"] for checklist in held["checklists"].values() if checklist["idCard"] == CARD[5] for item in checklist["items"]]
    r.check(items.count("complete") == 2 and len(items) == 3, "the made-up Trello's own state file: card 5, in \"Review\", has 2 of its 3 checklist items ticked")
    refused(r, "INTO THE LAST STAGE WITH AN OPEN CHECKLIST ITEM (card 5, \"Review\" to \"Done\", with an approver named):", ["preview"] + request("done-open-items"),
            "THE CARD HAS 1 CHECKLIST ITEM NOT TICKED (2 of 3 are ticked)", ["there is no override"])
    refused(r, "Into the last stage with every item ticked and NO SECOND PERSON (card 6):", ["preview"] + request("done-no-approver"), "NEEDS A SECOND PERSON")
    refused(r, "A card that is not in the list the request says it is in (card 5 is in \"Review\"; the request says \"To do\"):", ["preview"] + request("wrong-source"), "THE CARD IS NOT IN THE LIST THE REQUEST SAYS IT IS IN")
    refused(r, "A request that gives a list of cards:", ["preview"] + request("bulk"), "ONE REQUEST MOVES ONE CARD", ["A bulk move is a decision for a person, not a loop"])

    r.part("PART 5. Moves the rules DO allow, other than forward by one: back, and into the last stage with a second person.")
    r.say("Back, from \"Done\" to \"To do\", three stages, confirmed by one person:")
    before = r.held()
    fingerprint, (code, out) = approve(r, "send-back")
    after = r.held()
    r.check(code == 0 and "the rules allow the move: back: ok" in out, "the tool says the rules allow it as a move back (exit code 0)")
    r.check(after["where"][CARD[8]] == [TODO] and after["lists"][TODO][0] == CARD[8] and len(after["puts"]) == len(before["puts"]) + 1, "the made-up Trello's own state file: card 8 is at the top of \"To do\", and one more PUT was received")
    r.say("")
    r.say("Into the last stage: card 6, every item ticked, with \"the pilot lead\" named as having approved it.")
    r.say("First, confirmed by someone who gives the approver's own name:")
    code, out = r.tool("preview", *request("done-approved"))
    fingerprint = fingerprint_in(out)
    r.check('A SECOND PERSON IS NAMED AS HAVING APPROVED IT: "the pilot lead". THE TOOL CANNOT CHECK THAT THIS PERSON EXISTS OR AGREED.' in out, "the preview names the approver, and says in capitals that it cannot check them")
    before = r.held()
    code, out = r.tool("confirm", *(request("done-approved") + ["--fingerprint", fingerprint or "none", "--confirmed-by", "The Pilot Lead"]))
    r.check(code == 1 and "THE PERSON CONFIRMING GIVES THE SAME NAME AS THE APPROVER" in out, "the tool says it is refused: the confirmer gives the approver's name, in other capitals (exit code 1)")
    r.unchanged(before, "after that refusal")
    r.say("")
    r.say("Then confirmed by someone else:")
    code, out = r.tool("confirm", *(request("done-approved") + ["--fingerprint", fingerprint or "none", "--confirmed-by", "the participant"]))
    after = r.held()
    r.check(code == 0 and 'Approved by, as the request says: "the pilot lead". The tool cannot check that this person exists or agreed' in out and "Confirmed by: the participant" in out,
            "the result record in the output holds both names: who approved, as the request says, and who confirmed (exit code 0)")
    r.check(after["where"][CARD[6]] == [DONE] and after["lists"][DONE][0] == CARD[6], "the made-up Trello's own state file: card 6 is at the top of \"Done\"")
    r.check(after["where"][CARD[5]] == [REVIEW], "the made-up Trello's own state file: card 5, with its open item, is still in \"Review\"")
    return r.close()


def preview_record():
    r = Record("preview.txt", "PREVIEW: the workflow stops at a preview, and the made-up Trello is unchanged")
    r.part("PART 1. The preview: the board, the lists and the exact change; the token's scope and expiry; the permission check; the duplicate check; a fingerprint.")
    r.say("The made-up Trello, as this script's own reading of its state file finds it BEFORE the preview:")
    r.fake("show")
    before = r.held()
    code, out = r.tool("preview", *request("plain-move"))
    fingerprint = fingerprint_in(out)
    r.check(code == 0 and out.startswith("PREVIEW. Nothing has been written."), "the output begins PREVIEW. Nothing has been written. (exit code 0)")
    r.check("Board:        board id %s. On the sandbox allowlist: yes." % BOARD in out, "the output shows the board, by its id")
    r.check("SOURCE LIST:" in out and "DESTINATION LIST:" in out and TODO in out and DOING in out, "the output shows both lists, by name and id")
    r.check("THE CHANGE, exactly: card id %s goes from list id %s to list id %s, to the top." % (CARD[1], TODO, DOING) in out and "idList = %s, pos = top" % DOING in out, "the output shows the exact change, and exactly what would be sent")
    r.check("Write scope for this board: yes. Read: yes. It expires: 2027-01-01T00:00:00.000Z." in out, "the output shows the token's write scope and its expiry")
    r.check("Permission check, asked of Trello: the token's member is on this board as: normal." in out, "the output shows the result of the permission check")
    r.check("Duplicate check" in out and "Is this card already in the destination list: no." in out and "which is what a copy of it would be: 0." in out, "the output shows the result of the duplicate check: not already there, and no card with the same title")
    r.check("Cards read from the board: 10, of which archived: 1." in out and len(before["where"]) - 1 == 10 and len(before["archived"]) == 1,
            "the output says how many cards it read, archived ones included, and the made-up Trello's own state file has that many on this board: 10, of which 1 archived")
    r.check("Where Trello cannot check: its request to move a card has no 'only if it is still there' condition." in out, "the output states where Trello cannot check")
    shots = re.findall(r"Snapshot of the board, as Trello returned it, (?:before|after) the preview: +([0-9a-f]{16})", out)
    r.check(len(shots) == 2 and shots[0] == shots[1], "the output shows a snapshot before and a snapshot after, and they are the same")
    r.check(fingerprint is not None and r.saved_previews() == [fingerprint + ".json"], "a fingerprint was issued, and the state folder holds one saved preview, named by it")
    after = r.unchanged(before, "after the preview")
    r.check(all(method == "GET" for method, _ in after["log"]) and after["gets"] == before["gets"] + 18, "the made-up Trello's own state file: it received 18 requests for this preview, and every one was a GET")
    r.say("")
    r.say("The made-up Trello, as this script's own reading of its state file finds it AFTER the preview:")
    r.fake("show")

    r.part("PART 2. The permission check and the duplicate check can each come out the other way.")
    r.say("The token's member is made an observer of the board:")
    r.fake("set", "--observer")
    refused(r, "", ["preview"] + request("to-bottom"), "the token's member is an observer of the board, and only an ordinary member or an admin may move a card")
    r2 = Record("unused", "")
    r2.fake("set", "--read-only")
    r.say("")
    r.say("In a second made-up Trello, the token may read boards and may not write to them:")
    before2 = r2.held()
    code, out = r2.tool("preview", *request("plain-move"))
    r.lines += r2.lines[5:]
    r.check(code == 1 and "this token may not write to this board" in out, "the tool says it is refused: the token has no write scope (exit code 1)")
    r.check(r2.held()["sha"] == before2["sha"] and r2.held()["puts"] == [], "NOTHING WRITTEN: that made-up Trello's own state file holds exactly what it held")
    shutil.rmtree(r2.temp, ignore_errors=True)
    r3 = Record("unused", "")
    r.say("")
    r.say("In a third made-up Trello, card 3 is already in \"Doing\", and the request asks to move it there from \"To do\". The duplicate check finds it:")
    before3 = r3.held()
    code, out = r3.tool("preview", *request("already-there"))
    r.lines += r3.lines[5:]
    r.check(code == 0 and out.startswith("NOTHING TO MOVE. Nothing has been written.") and "Is this card already in the destination list: YES." in out and fingerprint_in(out) is None, "the tool says NOTHING TO MOVE, and issues no fingerprint (exit code 0)")
    r.check(r3.held()["sha"] == before3["sha"] and r3.held()["puts"] == [], "NOTHING WRITTEN: that made-up Trello's own state file holds exactly what it held")
    shutil.rmtree(r3.temp, ignore_errors=True)

    r.part("PART 3. What the tool SAVES. Other people's text is on the screen and not in the file.")
    r4 = Record("unused", "")
    log = os.path.join(r4.temp, "saved-preview.txt")
    code, out = r4.tool("preview", *(request("plain-move") + ["--log", log]))
    r.lines += r4.lines[5:]
    with open(log, encoding="utf-8") as f:
        saved = f.read()
    r.say("The file it saved, whole:")
    r.say(BAR)
    r.lines += saved.rstrip("\n").split("\n")
    r.say(BAR)
    for theirs in ("Made-up sandbox board", "Made-up card 1", "81e000000000000000000001"):
        r.check(theirs in out and theirs not in saved, "%s is on the screen, and is not in the saved file" % json.dumps(theirs))
    r.check('"To do"' in saved and '"Doing"' in saved, "the names of the stages, which come from the workflow file, are in the saved file")
    shutil.rmtree(r4.temp, ignore_errors=True)
    return r.close()


def confirmation():
    r = Record("confirmation.txt", "CONFIRMATION: four refusals with nothing written, then the approved run")
    work = os.path.join(r.temp, "work")
    shutil.copytree(os.path.join(PARTICIPANT, FIX), work)
    r.part("A preview is made first. Its fingerprint is used below.")
    code, out = r.tool("preview", *request("plain-move", folder=work))
    fingerprint = fingerprint_in(out)
    start = r.held()
    r.check(fingerprint is not None and start["puts"] == [], "a fingerprint was issued, and the made-up Trello's own state file shows no PUT received")
    confirm = lambda *more, **kw: ["confirm"] + request("plain-move", folder=work, **kw) + list(more)       # noqa: E731

    r.part("REFUSAL 1. A missing confirmation.")
    refused(r, "No fingerprint is given:", confirm("--confirmed-by", "the participant"), "no confirmation was given. A confirmation names the fingerprint of the preview it approves")
    refused(r, "A fingerprint is given, and no name:", confirm("--fingerprint", fingerprint), "no confirmation was given. A confirmation gives the name of the person confirming")
    refused(r, "The word yes is given in place of a fingerprint:", confirm("--fingerprint", "yes", "--confirmed-by", "the participant"), "a fingerprint is 12 characters")

    r.part("REFUSAL 2. A change that differs from the preview.")
    path = os.path.join(work, "plain-move.json")
    with open(path, encoding="utf-8") as f:
        original = f.read()
    with open(path, "w", encoding="utf-8") as f:
        f.write(original.replace('"top"', '"bottom"'))
    r.say("The request file is changed after the preview: \"top\" becomes \"bottom\".")
    refused(r, "", confirm("--fingerprint", fingerprint, "--confirmed-by", "the participant"), "the change is not the one that was previewed: the request is not the file the preview showed")
    with open(path, "w", encoding="utf-8") as f:
        f.write(original)
    r.say("")
    r.say("The request file is put back. Now THE BOARD changes after the preview: someone else puts a card at the top of the destination list.")
    r.fake("edit", "add-card", "Doing")
    changed = r.held()
    refused(r, "", confirm("--fingerprint", fingerprint, "--confirmed-by", "the participant"), "THE DESTINATION LIST HAS CHANGED SINCE THE PREVIEW: it held 2 other cards then and holds 3 now")
    r.say("")
    r.say("A new preview is made, of the board as it is now. Its fingerprint is used from here on.")
    code, out = r.tool("preview", *request("plain-move", folder=work))
    fingerprint = fingerprint_in(out)
    r.check(fingerprint is not None and "POSITION:         at the top: place 1 of 4." in out, "a new fingerprint was issued, and the place is now 1 of 4")

    r.part("REFUSAL 3. A preview older than the stated time limit, 15 minutes.")
    refused(r, "The test clock is moved 16 minutes on:", confirm("--fingerprint", fingerprint, "--confirmed-by", "the participant", "--pretend-minutes-later", "16"),
            "this preview is too old. It was made 16 minutes ago and the limit is 15", ["TEST CLOCK: pretending it is 16 minutes later than it is."])

    r.part("REFUSAL 4. A board that is not on the sandbox allowlist.")
    refused(r, "The same request and fingerprint, with an allowlist that lists no board:", confirm("--fingerprint", fingerprint, "--confirmed-by", "the participant", allowlist="empty-allowlist"),
            "which is not on the sandbox allowlist (empty-allowlist.json)")
    refused(r, "A card on the made-up team board, which is on no allowlist:", ["preview"] + request("other-board"), "is on the board 81b000000000000000000002, which is not on the sandbox allowlist")
    now = r.held()
    r.check(now["puts"] == [] and now["sha"] == changed["sha"], "the made-up Trello's own state file: after all of these refusals it has received no PUT, and holds what it held after the other person's card was added")

    r.part("THE APPROVED RUN. The confirmation names the preview's fingerprint, and the write is made by the same run of the command.")
    result = os.path.join(r.temp, "result.md")
    code, out = r.tool(*confirm("--fingerprint", fingerprint, "--confirmed-by", "the participant", "--result", result))
    after = r.held()
    r.check(code == 0 and ("CONFIRMATION for preview %s, given by: the participant" % fingerprint) in out, "the output names the fingerprint confirmed and who confirmed (exit code 0)")
    r.check("The write below is made by this same run of the command." in out and "WRITTEN to Trello" in out and "ALL DONE" in out, "the output says the write was made by this same run, and that it is done")
    r.check(after["puts"] == [{"path": "/cards/%s" % CARD[1], "body": {"idList": DOING, "pos": "top"}}], "the made-up Trello's own state file: it received exactly one PUT, for card 1, with exactly idList and pos")
    kinds = [method for method, _ in after["log"]]
    at = kinds.index("PUT")
    last_look = [["GET", "/cards/%s" % CARD[1]], ["GET", "/boards/%s/cards" % BOARD], ["GET", "/boards/%s/lists" % BOARD], ["GET", "/cards/%s/checklists" % CARD[1]]]
    r.check(kinds.count("PUT") == 1 and after["log"][at - 4:at] == last_look and after["log"][at + 1:at + 4] == last_look[:3],
            "the made-up Trello's own state file, its list of requests in order: the four requests before the PUT were reads of the card, the board's cards, the board's lists and the checklists, and the three after it were reads of the card, the cards and the lists. (That the tool USES what it read is shown by the tests, not here.)")
    r.check(after["lists"][DOING][0] == CARD[1] and after["where"][CARD[1]] == [DOING] and len(after["lists"][DOING]) == 4, "the made-up Trello's own state file: card 1 is at the top of \"Doing\", above the other person's card, and in no other list")
    r.say("")
    r.say("The result record it saved, whole:")
    r.say(BAR)
    with open(result, encoding="utf-8") as f:
        record = f.read()
    r.lines += record.rstrip("\n").split("\n")
    r.say(BAR)
    action = after["actions"][-1]
    for words in ("Board id: %s" % BOARD, "Card id: %s" % CARD[1], "Source list id: %s" % TODO, "Destination list id: %s" % DOING):
        r.check(words in record, "the result record holds: %s" % json.dumps(words))
    times = re.search(r"Written at: (20[-0-9: ]+ UTC)\n- Confirmed by: the participant, at (20[-0-9: ]+ UTC)\n", record)
    said = re.search(r"(?m)^Confirmed at (20[-0-9: ]+ UTC)\.", out)
    r.check(bool(times and said) and times.group(2) == said.group(1) and times.group(1) >= times.group(2), "the result record holds a time written and a time confirmed with the confirmer; the time confirmed is the one the run printed, and the time written is not before it")
    r.say("       (Both times are this computer's clock, read by the tool. In this record they fall in the same second or two. A test with a clock that")
    r.say("       moves shows that the three times in a record, preview, confirmation and write, are each the right one.)")
    r.check("Trello action id %s" % action["id"] in record and action["data"]["listAfter"]["id"] == DOING and action["data"]["card"]["id"] == CARD[1],
            "the result record holds the identifier of what was changed, and the made-up Trello's own state file has that action: card 1 into \"Doing\"")

    r.part("AFTER IT. A fingerprint is used once.")
    refused(r, "The same confirmation again:", confirm("--fingerprint", fingerprint, "--confirmed-by", "the participant"), "has been used (recorded as 'written'). A fingerprint is used once")
    return r.close()


def rerun():
    r = Record("rerun.txt", "RERUN: the approved workflow run a second time makes no repeated or conflicting change")
    r.part("The approved run, once.")
    fingerprint, (code, out) = approve(r, "plain-move")
    first = r.held()
    r.check(code == 0 and len(first["puts"]) == 1 and first["lists"][DOING] == ids([1, 3, 4]), "the made-up Trello's own state file: one PUT received, and card 1 is at the top of \"Doing\"")

    r.part("PART 1. The whole workflow again, from the preview. Nothing is offered, and nothing is sent.")
    code, out = r.tool("preview", *request("plain-move"))
    r.check(code == 0 and out.startswith("NOTHING TO MOVE. Nothing has been written."), "the output begins NOTHING TO MOVE. Nothing has been written. (exit code 0)")
    r.check("THE CARD IS ALREADY IN THE DESTINATION LIST, at place 1 of 3. It is not moved again." in out, "the tool says the card is already there, and at which place")
    r.check(fingerprint_in(out) is None and "No fingerprint is issued" in out, "no fingerprint is issued, so there is nothing a confirmation could name")
    r.unchanged(first, "after the second run")

    r.part("PART 2. The first run's confirmation, given again.")
    refused(r, "", ["confirm"] + request("plain-move") + ["--fingerprint", fingerprint, "--confirmed-by", "the participant"], "has been used (recorded as 'written')")
    r.check(len(r.held()["puts"]) == 1, "the made-up Trello's own state file: still one PUT received in all")

    r.part("PART 3. THE STATED LIMIT, and how a person would notice it.")
    r.say("Trello's request to move a card has no 'only if it is still there' condition, and a card's place in a list is not kept: anyone can put")
    r.say("another card above it. Here someone else puts a card at the top of \"Doing\" after the approved run.")
    r.fake("edit", "add-card", "Doing")
    moved = r.held()
    r.check(moved["lists"][DOING][1] == CARD[1] and len(moved["lists"][DOING]) == 4, "the made-up Trello's own state file: card 1 is now second of four in \"Doing\"")
    r.say("")
    r.say("The workflow run again does NOT move the card back to the top. A second move would be a conflicting change: it would undo the other person's.")
    code, out = r.tool("preview", *request("plain-move"))
    r.check(code == 0 and out.startswith("NOTHING TO MOVE.") and "at place 2 of 4. It is not moved again." in out and "IT IS NOT AT THE TOP, which the request asks for" in out and fingerprint_in(out) is None,
            "the tool says NOTHING TO MOVE, that the card is at place 2 of 4, and IN CAPITALS that it is not at the top (exit code 0)")
    r.unchanged(moved, "after that run")
    r.say("")
    r.say("How a person would notice: the check command, run for the approved move, ends with exit code 1 and says which line no longer holds.")
    code, out = r.tool("check", "--fingerprint", fingerprint)
    r.check(code == 1 and "it is at the top: place 2 of 4: NO" in out and "the card is in the destination list, list id %s: yes" % DOING in out, "the tool says the card is in the destination list and is no longer at the top (exit code 1)")
    r.unchanged(moved, "after the check command")

    r.part("PART 4. A LOOP IS STOPPED. Three moves are written from one state folder; the fourth, within ten minutes, is refused.")
    r.say("The first move above was one. Two more:")
    for name, card, target in (("to-bottom", 2, DOING), ("send-back", 8, TODO)):
        fingerprint, (code, out) = approve(r, name)
        now = r.held()
        r.check(code == 0 and now["where"][CARD[card]] == [target], "the made-up Trello's own state file: card %d was moved (exit code 0)" % card)
        if name == "to-bottom":
            r.check(now["lists"][DOING][-1] == CARD[2] and now["puts"][-1]["body"] == {"idList": DOING, "pos": "bottom"}, "the made-up Trello's own state file: card 2 was asked to the BOTTOM, was sent with pos bottom, and is the last card of \"Doing\"")
    before = r.held()
    r.check(len(before["puts"]) == 3, "the made-up Trello's own state file: three PUTs received in all")
    r.say("")
    r.say("A fourth, a reorder within \"Doing\":")
    code, out = r.tool("preview", *request("reorder"))
    refused_fp = fingerprint_in(out)
    code, out = r.tool("confirm", *(request("reorder") + ["--fingerprint", refused_fp or "none", "--confirmed-by", "the participant"]))
    r.check(code == 1 and "THIS WOULD BE WRITE NUMBER 4 SENT FROM THIS STATE FOLDER IN 10 MINUTES, and the limit is 3" in out, "the tool says it is refused: it would be the fourth write sent in ten minutes (exit code 1)")
    r.unchanged(before, "after that refusal")
    r.say("  This limit counts the records in one state folder. A loop that used a new state folder each time would not be counted: see PROOF.md.")

    r.part("PART 5. AFTER A WRITE WHOSE OUTCOME IS NOT KNOWN. This is where a repeated change could come from, so it is shown too.")
    r5 = Record("unused", "")
    r.say("In another made-up Trello, the write is sent and no answer comes back, and the move is not done:")
    code, out = r5.tool("preview", *request("plain-move"))
    lost = fingerprint_in(out)
    r5.fake("set", "--fail-put", "1:timeout")
    code, out = r5.tool("confirm", *(request("plain-move") + ["--fingerprint", lost or "none", "--confirmed-by", "the participant"]))
    held = r5.held()
    r.lines += r5.lines[5:]
    del r5.lines[5:]
    r.check(code == 2 and "A PERSON NEEDS TO LOOK" in out and "IT IS NOT KNOWN whether the move will still arrive" in out, "the tool says a person needs to look, and that it is not known whether the move will arrive (exit code 2)")
    r.check(len(held["puts"]) == 1 and held["where"][CARD[1]] == [TODO], "that made-up Trello's own state file: it received one PUT, and card 1 is still in \"To do\"")
    r.say("")
    r.say("The same confirmation again. The write is NOT sent a second time:")
    code, out = r5.tool("confirm", *(request("plain-move") + ["--fingerprint", lost or "none", "--confirmed-by", "the participant"]))
    r.lines += r5.lines[5:]
    del r5.lines[5:]
    r.check(code == 1 and "has been used (recorded as 'stopped part way')" in out and len(r5.held()["puts"]) == 1, "the tool says the fingerprint has been used, and that made-up Trello's own state file still shows one PUT (exit code 1)")
    r.say("")
    r.say("The way forward is a new preview, which reads the board and finds where the card is. Here it is still in the source list, so a move is offered")
    r.say("again, under a new fingerprint, for a person to read. Had the lost write arrived after all, this preview would say NOTHING TO MOVE.")
    time.sleep(1.1)             # a preview is named by its fingerprint, which covers the second it was made in
    code, out = r5.tool("preview", *request("plain-move"))
    r.lines += r5.lines[5:]
    r.check(code == 0 and out.startswith("PREVIEW. Nothing has been written.") and fingerprint_in(out) not in (None, lost) and len(r5.held()["puts"]) == 1, "a new preview with a new fingerprint, and still one PUT received in all (exit code 0)")
    shutil.rmtree(r5.temp, ignore_errors=True)
    return r.close()


def main():
    ok = [move_check(), preview_record(), confirmation(), rerun()]
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(main())
