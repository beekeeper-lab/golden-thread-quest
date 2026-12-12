#!/usr/bin/env python3
"""Makes the records for the quest trello-idempotent-write, against the MADE-UP Trello. No real Trello is contacted.

    logs/partial-run.txt     a write interrupted after the card was created and before its checklist and labels, and
                             the rerun that finds the card, does only the missing steps and makes no second card
    logs/preview.txt         the workflow stopping at a preview, with the made-up Trello unchanged
    logs/confirmation.txt    the refusals, then the approved run
    logs/rerun.txt           the approved workflow run again
    logs/every-step.txt      (a stretch goal) the write interrupted at every step, three ways, and each recovering
    logs/manual-edit.txt     (a stretch goal) the key surviving a person's edit of the card, and where it does not

Each command is run as a person would run it, from the `participant` folder, and its output is copied in whole. The
state folder is a temporary one outside the repository; in the records it is written $STATE.

THESE RECORDS ARE OF THE SCREEN. They show the made-up board's and list's names, because a person at the screen is
shown them. What the tool SAVES of other people's text is shown in preview.txt part 4, from a file it saved.

TWO KINDS OF CHECK, and each says which it is. A check that says "the made-up Trello's own state file" was made by
this script opening that file and reading: every card, its description, its checklists, items and labels, and the
writes (POSTs) the made-up Trello received, and its one list, in order, of every request it received. "Nothing
written" means that file, leaving out its lists of the requests it received, is exactly what it was. A check that says "the tool says" or "the output" looks only at what the tool printed, and
shows that the words are there, not that they are true.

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
SKILL = "skills/trello-idempotent-write"
TOOL, FAKE = SKILL + "/write.py", SKILL + "/fake_trello.py"
FIX = SKILL + "/fixtures"
ALLOW = FIX + "/fake-allowlist.json"
BAR = "-" * 78
KEY = "made-up-write-1"
LINE = "gtq-write-key: " + KEY
TITLE, DESC = "Made-up export card", "A made-up card for a made-up export."
GREEN, YELLOW = "80d000000000000000000001", "80d000000000000000000002"
WHOLE = ("Done when", ["First check", "Second check"], [GREEN, YELLOW])      # the checklist, its items and the labels of a complete write
CALLS = ["/cards", "/checklists", "checkItems", "checkItems", "idLabels", "idLabels"]
STEPS = ["the card", "the checklist", "item 1", "item 2", "the label green", "the label yellow"]


class Record:
    def __init__(self, name, title):
        self.name, self.checks, self.failed = name, 0, []
        self.temp = tempfile.mkdtemp(prefix="gtq-write-record-")
        self.fresh()
        self.lines = [title, "trello-idempotent-write, attempt trello-attempt-011. Recorded by scripts/record_evidence.py.",
                      "Against the made-up Trello (skills/trello-idempotent-write/fake_trello.py). Every board, list, card and label is made up. No real Trello was contacted.",
                      "Commands are run from the `participant` folder. $STATE is a temporary folder outside the repository.", ""]

    def fresh(self):
        """A new state folder: a made-up Trello as it starts, and nothing remembered on this computer."""
        self.state = os.path.join(self.temp, "state")
        shutil.rmtree(self.state, ignore_errors=True)
        os.makedirs(self.state)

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
            self.say("$ python3 %s %s" % (tool, hide(" ".join(a if " " not in a else '"%s"' % a for a in arguments))))
            self.say(BAR)
            self.lines += output.rstrip("\n").split("\n")
            self.say(BAR)
            self.say("exit code: %d" % done.returncode)
        return done.returncode, output

    def tool(self, command, *arguments, show=True):
        return self.run(TOOL, [command, "--source", "fake", "--state", self.state] + list(arguments), show)

    def fake(self, *arguments, show=True):
        return self.run(FAKE, list(arguments) + ["--state", self.state], show)

    def held(self, key=KEY):
        """The made-up Trello's own state file, read by this script: (sha256 of it without its lists of the requests it received, the cards
        that carry the key as [(id, title, description, list, archived, checklists [(name, [items])], labels)], the
        POSTs it received)."""
        path = os.path.join(self.state, "fake-trello.json")
        if not os.path.exists(path):
            self.run(FAKE, ["show", "--state", self.state], show=False)
        with open(path, encoding="utf-8") as f:
            state = json.load(f)
        self.gets = state.pop("gets")
        self.log = state.pop("log")          # every request the made-up Trello received, reads and writes together, in order
        state.pop("hidden")
        self.ids = {"checklists": {cid: [i["id"] for i in c["items"]] for cid, c in state["checklists"].items()}}
        self.cards_in_all = len(state["cards"])
        line, ours = "gtq-write-key: " + key, []
        for card_id, card in sorted(state["cards"].items()):
            if line in [row.strip() for row in card["desc"].split("\n")]:
                lists = [(c["name"], [i["name"] for i in c["items"]]) for _, c in sorted(state["checklists"].items()) if c["idCard"] == card_id]
                ours.append((card_id, card["name"], card["desc"], card["idList"], card["closed"], lists, sorted(card["idLabels"])))
        return hashlib.sha256(json.dumps(state, sort_keys=True).encode("utf-8")).hexdigest(), ours, state["posts"]

    def check(self, passed, what):
        self.checks += 1
        self.say("  %s %s" % ("ok  " if passed else "FAIL", what))
        if not passed:
            self.failed.append(what)

    def unchanged(self, before, what):
        after = self.held()
        self.say("  The made-up Trello's own state file (without its lists of the requests it received), sha256 before %s, after %s. POSTs it has received: %d." % (before[0][:16], after[0][:16], len(after[2])))
        self.check(after[0] == before[0], "NOTHING WRITTEN: %s, the made-up Trello's own state file holds exactly what it held" % what)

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


def request(name="plain-write"):
    return ["--request", "%s/%s.json" % (FIX, name), "--allowlist", ALLOW]


def confirm(r, fingerprint, *more, show=True):
    return r.tool("confirm", *request(), "--fingerprint", fingerprint or "none", "--confirmed-by", "the participant", *more, show=show)


def is_whole(ours):
    """One card carries the key, with the request's title, in the list, not archived, and exactly the checklist, items and labels asked for."""
    return len(ours) == 1 and (ours[0][1], ours[0][3], ours[0][4]) == (TITLE, "80a000000000000000000001", False) and ours[0][5] == [(WHOLE[0], WHOLE[1])] and ours[0][6] == WHOLE[2]


def paths(posts):
    return [post["path"] if post["path"].count("/") == 1 else post["path"].split("/")[-1] for post in posts]


def there(out):
    return len(re.findall(r"^ +[0-9]+\. ALREADY THERE", out, re.M)), len(re.findall(r"^ +[0-9]+\. TO DO", out, re.M))


def partial_run():
    r = Record("partial-run.txt", "A write interrupted after the card was created, and the rerun that completes it without a second card")
    r.part("0. What the made-up Trello holds at the start")
    r.fake("show")
    start = r.held()
    r.check(start[1] == [] and start[2] == [] and r.cards_in_all == 2, "the made-up Trello's own state file: two cards that are nothing to do with this write, none that carries the key, and no POST received")

    r.part("1. THE PREVIEW of the whole write: six steps, all to do")
    code, out = r.tool("preview", *request())
    first = fingerprint_in(out)
    r.check(code == 0 and "NO CARD CARRIES THE KEY. The search was completed." in out and there(out) == (0, 6), "the output says the search for the key was completed and found no card, and lists six steps, each TO DO")
    r.unchanged(start, "after the preview")

    r.part("2. THE WRITE, INTERRUPTED after the card was created and before its checklist and labels (--stop-after 1)")
    code, out = confirm(r, first, "--stop-after", "1")
    _, ours, posts = r.held()
    r.check(code == 2 and "A PERSON NEEDS TO LOOK: STOPPED ON PURPOSE after 1 call (--stop-after 1)" in out and "THE WRITE IS PART DONE" in out, "exit code 2, the code that means a person must look, and the output says the write is part done")
    r.check(len(posts) == 1 and posts[0] == {"path": "/cards", "body": {"idList": "80a000000000000000000001", "name": TITLE, "desc": DESC + "\n\n" + LINE, "pos": "bottom"}},
            "EACH WRITE CARRIES A STABLE KEY STORED ON THE CARD (criterion 1): the made-up Trello received one POST, the creation of the card, and its description ends with the key line. The key went IN THE SAME CALL as the card")
    r.check(len(ours) == 1 and ours[0][2].split("\n")[-1] == LINE and ours[0][5] == [] and ours[0][6] == [],
            "the made-up Trello's own state file: one card carries the key, and it is A BARE CARD: no checklist, no labels. This is the state the quest describes")
    card_id = ours[0][0] if ours else "none"
    with open(os.path.join(r.state, "keys", KEY + ".json"), encoding="utf-8") as f:
        note = json.load(f)
    r.say("  This computer's note of the key, $STATE/keys/%s.json, read by this script: card_id %s, and %d call noted (%s, came back: %s)." % (
        KEY, note["card_id"], len(note["calls"]), note["calls"][0]["step"], note["calls"][0]["came_back"]))
    r.check(note["card_id"] == card_id and [c["step"] for c in note["calls"]] == ["the card"], "the key is stored locally too: the note holds the id the made-up Trello gave the card")

    r.part("3. What the made-up Trello holds after the interruption")
    r.fake("show")
    before = r.held()

    r.part("4. THE RERUN, first its preview: IT LOOKS FOR THE KEY AND FOR EACH STEP'S RESULT BEFORE ACTING (criterion 2)")
    asked_before = len(r.log)
    code, out = r.tool("preview", *request())
    second = fingerprint_in(out)
    r.held()
    asked = r.log[asked_before:]
    r.check(code == 0 and "ONE CARD CARRIES THE KEY: card id %s" % card_id in out and "IT IS THIS WRITE'S CARD. NO CARD WOULD BE CREATED." in out, "the output says the card was found by its key, and that no card would be created")
    r.check(there(out) == (1, 5) and "   1. ALREADY THERE create the card, with the key line in its description. It is card id %s" % card_id in out and "   2. TO DO         add the checklist" in out,
            "the output gives the state of each of the six steps: the card ALREADY THERE, the checklist, both items and both labels TO DO")
    r.check(second is not None and second != first, "a rerun is a new preview with a new fingerprint (%s), and not the first one's (%s)" % (second, first))
    r.say("  The requests the made-up Trello received DURING THIS PREVIEW, from its own list, in order: %s" % ", ".join("%s %s" % (m, p.replace("80b000000000000000000001", "BOARD").replace(card_id, "CARD")) for m, p in asked))
    r.check(all(m == "GET" for m, _ in asked) and ["GET", "/boards/80b000000000000000000001/cards"] in asked and ["GET", "/cards/%s/checklists" % card_id] in asked,
            "the made-up Trello's own list of the requests it received during this preview, and not before it: every one a read; the board's cards were read, to search for the key; and the found card's checklists were read, for each step's result")
    r.unchanged(before, "after the rerun's preview")

    r.part("5. THE RERUN, confirmed: ONLY THE MISSING STEPS ARE PERFORMED AND NO SECOND CARD IS CREATED (criterion 3)")
    asked_before = len(r.log)
    code, out = confirm(r, second)
    _, ours, posts = r.held()
    asked = r.log[asked_before:]
    gaps, since = [], 0
    for method, path in asked:
        if method == "POST":
            gaps.append(since)
            since = 0
        elif path in ("/cards/%s" % card_id, "/cards/%s/checklists" % card_id, "/boards/80b000000000000000000001/cards"):
            since += 1
    r.say("  From the made-up Trello's own list, in order, of the requests it received during this run: reads of the card, its checklists or the board's cards before each of its %d POSTs: %s." % (len(gaps), ", ".join(str(g) for g in gaps)))
    r.check(len(gaps) == 5 and all(g >= 3 for g in gaps), "BEFORE ACTING (criterion 2): the made-up Trello's own ordered list shows that before each of the five POSTs of this run, and after the one before it, the card, its checklists and the board's cards were read again")
    r.say("  The made-up Trello's own state file, read by this script. Every POST it has received, in order:")
    for number, post in enumerate(posts, 1):
        r.say("    %d. POST %s  %s" % (number, post["path"], json.dumps(post["body"])))
    r.check(code == 0 and "Step 1 DONE" not in out and "Step 2 DONE" in out and "Step 6 DONE" in out and "5 steps were done by this run" in out, "exit code 0, and the output shows steps 2 to 6 done by this run, and not step 1")
    r.check(paths(posts) == CALLS and paths(posts).count("/cards") == 1, "the made-up Trello's own state file: SIX POSTs in all across the two runs, each of the six calls once, in order, and ONE of them created a card")
    r.check(is_whole(ours) and ours[0][0] == card_id and r.cards_in_all == 3,
            "the made-up Trello's own state file: ONE card carries the key, the same card (%s), now with the checklist, both items and both labels. The board has three cards: the two it started with and this one. NO SECOND CARD" % card_id)

    r.part("6. THE SAME, WITH THE PROGRAM REALLY KILLED, and what this computer noted about the write lost: the key on the card alone is enough")
    r.fresh()
    r.say("A fresh made-up Trello. It is told to do the first POST and then END THE PROGRAM AT ONCE (os._exit), as the computer would if it killed it.")
    r.say("The program gets to do nothing more: it cannot print, note the card's id, mark anything, or give back its claim on the key.")
    r.fake("set", "--fail-post", "1:dead")
    code, out = r.tool("preview", *request(), show=False)
    killed_preview = fingerprint_in(out)
    code, out = confirm(r, killed_preview)
    with open(os.path.join(r.state, "keys", KEY + ".json"), encoding="utf-8") as f:
        note = json.load(f)
    with open(os.path.join(r.state, "previews", "%s.json" % killed_preview), encoding="utf-8") as f:
        marked = json.load(f)["state"]
    left = os.path.exists(os.path.join(r.state, "claims", KEY))
    r.say("  What the killed program left in $STATE, read by this script: its claim on the key: %s. The preview is marked: %s. The note of the key: card id %s, and the call for %s noted as sent, came back: %s."
          % ("still there" if left else "gone", marked, note["card_id"], note["calls"][-1]["step"], note["calls"][-1]["came_back"]))
    r.check(code == 137 and out.strip() == "" and left and marked == "writing" and note["card_id"] is None and note["calls"][-1]["came_back"] == "nothing yet",
            "exit code 137 and no output at all. The run never learned the card's id. It left its claim, a preview marked as being written, and a note that says only that the call was sent")
    for folder in ("keys", "previews", "written"):
        shutil.rmtree(os.path.join(r.state, folder), ignore_errors=True)
    r.say("  This script has now deleted $STATE/keys, $STATE/previews and $STATE/written: everything this computer noted about the write. The dead program's claim is left where it is.")
    _, ours, posts = r.held()
    r.check(len(ours) == 1 and len(posts) == 1 and not os.path.exists(os.path.join(r.state, "keys")), "the made-up Trello's own state file: one card carries the key, and it received one POST")
    killed_id = ours[0][0] if ours else "none"
    code, out = r.tool("preview", *request())
    r.check(code == 0 and "ONE CARD CARRIES THE KEY: card id %s" % killed_id in out and there(out) == (1, 5), "the preview finds the card BY THE KEY ON THE CARD, with nothing local to go on, and offers the five missing steps")
    code, out = confirm(r, fingerprint_in(out), show=False)
    r.say("  The confirmation's first line: %s" % out.split("\n")[0])
    _, ours, posts = r.held()
    r.check(code == 0 and "an earlier run left its claim on this key" in out and "is no longer running: it was killed, or it crashed. Its claim is taken over." in out,
            "confirmed: exit code 0. The tool saw that the program that held the claim is no longer running, said so, and took the claim over")
    r.check(is_whole(ours) and ours[0][0] == killed_id and paths(posts) == CALLS, "the made-up Trello's own state file: the same one card, complete, six POSTs in all, one of them a card")

    r.part("7. WHEN IT CANNOT TELL: a call to create the card that got NO ANSWER, and no card is there")
    r.fresh()
    r.say("A fresh made-up Trello. It is told not to act on the first POST and to give no answer:")
    r.fake("set", "--fail-post", "1:timeout")
    code, out = r.tool("preview", *request(), show=False)
    code, out = confirm(r, fingerprint_in(out))
    r.check(code == 2 and "step 1, the card, was sent and no answer came, and read back afterwards it is NOT THERE. IT IS NOT KNOWN whether it will still arrive. It was not sent again." in out,
            "exit code 2: the call was sent once, no answer came, the card is not there when read, and it is NOT sent again")
    before = r.held()
    r.check(len(before[2]) == 1 and before[1] == [], "the made-up Trello's own state file: it received one POST and holds no card with the key")
    code, out = r.tool("preview", *request())
    r.check(code == 2 and "CANNOT TELL: A CALL FOR THE CARD OF THE KEY made-up-write-1 WAS SENT at " in out and "IT IS NOT KNOWN WHETHER TRELLO ACTED ON IT (what came back: no answer)" in out and fingerprint_in(out) is None,
            "the rerun's preview: exit code 2, CANNOT TELL, and NO FINGERPRINT, so there is nothing that could be confirmed. It does not retry, now or later: it tells a person to look at the board")
    r.unchanged(before, "after that preview")

    r.part("8. THE DANGEROUS CASE: the create WAS done, no answer came, and the card is slow to show among the board's cards")
    r.fresh()
    r.say("A fresh made-up Trello. It is told to DO the first POST and give no answer, and then, for a long time, not to show the new card when the board's cards are listed:")
    r.fake("set", "--fail-post", "1:applied-timeout", "--lag", "10000")
    code, out = r.tool("preview", *request(), show=False)
    code, out = confirm(r, fingerprint_in(out), show=False)
    r.say("  The first run ended with exit code %d: %s" % (code, " ".join(line for line in out.split("\n") if line.startswith("A PERSON NEEDS TO LOOK"))[:210]))
    before = r.held()
    r.check(code == 2 and len(before[1]) == 1 and len(before[2]) == 1, "the made-up Trello's own state file: THE CARD IS THERE, with its key line. But the tool, reading the board's cards, could not see it")
    code, out = r.tool("preview", *request(), show=False)
    r.say("  The rerun's preview says: %s" % " ".join(line for line in out.split("\n") if line.startswith("CANNOT TELL"))[:330])
    r.check(code == 2 and "CANNOT TELL: A CALL FOR THE CARD OF THE KEY" in out and fingerprint_in(out) is None,
            "the rerun's preview: CANNOT TELL, no fingerprint. A search that finds nothing is NOT believed while a call that may have happened is noted. Had it been believed, a second card would have been made here")
    r.unchanged(before, "after that preview")
    with open(os.path.join(r.state, "fake-trello.json"), encoding="utf-8") as f:
        state = json.load(f)
    state["hidden"] = []
    with open(os.path.join(r.state, "fake-trello.json"), "w", encoding="utf-8") as f:
        json.dump(state, f)
    r.say("  This script has now told the made-up Trello to show the card among the board's cards, as a real one would in time.")
    code, out = r.tool("preview", *request(), show=False)
    seen = there(out)
    code2, out2 = confirm(r, fingerprint_in(out), show=False)
    _, ours, posts = r.held()
    r.check(code == 0 and seen == (1, 5) and code2 == 0 and is_whole(ours) and paths(posts) == CALLS,
            "once the card shows, the preview finds it BY ITS KEY, though this computer never learned its id, and offers the five missing steps. Confirmed: one card, complete, six POSTs in all, one of them a card")
    r.say("")
    r.say("WHAT THIS DOES NOT SHOW. A real Trello: that is the real run. A real network failure: the interruptions here are a planned stop, a made-up")
    r.say("kill and a made-up silence. That a real Trello returns every card of a board when asked for all of them is taken from its documentation.")
    return r.close()


def preview():
    r = Record("preview.txt", "The workflow stopping at a preview, with nothing written")
    r.part("0. What the made-up Trello holds before the preview")
    r.fake("show")
    before = r.held()
    r.part("1. THE PREVIEW of one write")
    code, out = r.tool("preview", *request())
    r.held()
    r.check(code == 0 and out.startswith("PREVIEW. Nothing has been written."), "exit code 0, and it stops at a preview")
    r.check("Board:      board id 80b000000000000000000001. On the sandbox allowlist: yes." in out and "List:       list id 80a000000000000000000001." in out,
            "THE PREVIEW SHOWS THE BOARD AND THE LIST (criterion 4), by their ids")
    r.check("            Its name: Made-up sandbox board" in out and "            Its name: To do" in out, "and, on screen, by the names the made-up Trello gives them")
    r.check("    title        | %s\n" % TITLE in out and "                 | %s\n" % LINE in out and "    item 2       | Second check\n" in out and there(out) == (0, 6)
            and "THE CHANGE, exactly: 6 calls to Trello, for the steps marked TO DO, in that order, and nothing else. One new card." in out,
            "THE EXACT MATERIAL CHANGES (criterion 4): the output gives the card's title, its description with the key line, the checklist, each item and each label, and the six calls that would be made")
    r.check("Write scope for this board: yes. Read: yes. It expires: 2027-01-01T00:00:00.000Z." in out and r.gets.count("/tokens/[the token]") == 2,
            "THE TOKEN'S WRITE SCOPE AND EXPIRY: stated in the output, and the made-up Trello's own list of reads shows the token's record was asked for")
    r.check("  GET /tokens/[the token]" in out and "made-up-token-for-the-fake" not in out, "in the tool's own list of its requests the address that holds the token is written /tokens/[the token]. The made-up token itself is nowhere in the output")
    r.check("Permission check, asked of Trello: the token's member is on this board as: normal." in out and r.gets.count("/boards/80b000000000000000000001/memberships") == 2,
            "THE PERMISSION CHECK (criterion 5): the output states the member's role, and the made-up Trello's own list of reads shows the board's memberships were asked for")
    r.check("Duplicate check: the search for the key above. Cards on the board that carry the key: 0." in out and "Where Trello cannot check:" in out and r.gets.count("/boards/80b000000000000000000001/cards") == 2,
            "THE DUPLICATE CHECK (criterion 5): the output states the result of the search for the key, and where Trello cannot check. The made-up Trello's own list of reads shows the board's cards were asked for")
    r.check(fingerprint_in(out) is not None and "(15 minutes after it was made)" in out, "the preview has a fingerprint and a stated time limit (criterion 7)")

    r.part("2. NOTHING WAS WRITTEN, and the board is unchanged")
    r.unchanged(before, "after the preview")
    r.check(r.held()[2] == [], "and the made-up Trello's own state file shows it has received no POST")
    snapshots = re.findall(r"^Snapshot of every card of the board, as Trello returned them, (?:before|after) the preview: +([0-9a-f]{16})$", out, re.M)
    r.check(len(snapshots) == 2 and snapshots[0] == snapshots[1], "the tool says its own before-and-after snapshots of every card of the board are the same: %s. (It would refuse otherwise; the check that the board is unchanged is the one above, on the state file.)" % " and ".join(snapshots))
    r.check(not os.path.exists(os.path.join(r.state, "keys")), "and a preview notes nothing about the key on this computer: $STATE/keys is not there")

    r.part("3. A TOKEN OR A MEMBER THAT MAY NOT WRITE is refused at the preview")
    r.say("3a. The made-up Trello is told that the token may read boards and may not write to them:")
    r.fake("set", "--read-only")
    before = r.held()
    code, out = r.tool("preview", *request())
    r.check(code == 1 and "this token may not write to this board" in out and fingerprint_in(out) is None, "exit code 1 and no fingerprint: the token has no write scope")
    r.unchanged(before, "after the refusal")
    r.say("3b. A fresh made-up Trello, whose token may write, is told only that the member is an observer of the board:")
    r.fresh()
    r.fake("set", "--observer")
    before = r.held()
    code, out = r.tool("preview", *request())
    r.check(code == 1 and "the token's member is an observer of the board" in out and "may not write to this board" not in out and fingerprint_in(out) is None,
            "exit code 1 and no fingerprint: the member may not write. The refusal gives that reason alone")
    r.unchanged(before, "after that refusal too")

    r.part("4. WHAT IS SAVED OF OTHER PEOPLE'S TEXT. A fresh made-up Trello, and the same preview with its output also saved to a file")
    r.fresh()
    log = os.path.join(r.temp, "saved-preview.txt")
    code, out = r.tool("preview", *request(), "--log", log, show=False)
    with open(log, encoding="utf-8") as f:
        saved = f.read()
    r.say("The file the tool saved ($TEMP/saved-preview.txt), its first 9 lines:")
    r.lines += ["  | " + line for line in saved.split("\n")[:9]]
    theirs = ["Its name: Made-up sandbox board", "Its name: To do", "80e000000000000000000001"]
    r.check(code == 0 and all(text in out for text in theirs) and not any(text in saved for text in theirs) and "    title        | %s" % TITLE in saved,
            "the board's name, the list's name and the member's id are on screen and NOT in the saved file. The request's own text is saved")
    r.check(not any(text in out + saved for text in ("Made-up older card", "Nothing to do with any write", "Made-up archived card")),
            "the other cards of the board were read to search them for the key. Nothing of them, title or description, is shown or saved")
    return r.close()


def confirmation():
    r = Record("confirmation.txt", "The confirmation: what is refused, and the approved run")
    r.part("0. The preview that the rest of this record refers to")
    code, out = r.tool("preview", *request())
    fingerprint = fingerprint_in(out) or "none"
    start = r.held()

    r.part("1. REFUSED: a missing confirmation")
    code, out = r.tool("confirm", *request(), "--confirmed-by", "the participant")
    r.check(code == 1 and "REFUSED: no confirmation was given." in out, "exit code 1: no confirmation was given (criterion 7)")
    r.unchanged(start, "after the refusal")

    r.part("2. REFUSED: a change that differs from the preview")
    changed = os.path.join(r.temp, "changed")
    os.makedirs(changed)
    with open(os.path.join(PARTICIPANT, FIX, "plain-write.json"), encoding="utf-8") as f:
        asked = json.load(f)
    with open(os.path.join(changed, "plain-write.json"), "w", encoding="utf-8") as f:
        json.dump(dict(asked, title="Made-up export card, changed"), f)
    r.say("  $TEMP/changed/plain-write.json is a copy of the request with another title. The real fixture is not touched.")
    code, out = r.tool("confirm", "--request", os.path.join(changed, "plain-write.json"), "--allowlist", ALLOW, "--fingerprint", fingerprint, "--confirmed-by", "the participant")
    r.check(code == 1 and "the change is not the one that was previewed: the request is not the file the preview showed" in out, "exit code 1: the change is not the one that was previewed (criterion 7)")
    r.unchanged(start, "after the refusal")

    r.part("3. REFUSED: a preview older than the stated time limit. The tool's test clock is moved 16 minutes on; it can only make a preview older")
    code, out = confirm(r, fingerprint, "--pretend-minutes-later", "16")
    r.check(code == 1 and "this preview is too old. It was made 16 minutes ago and the limit is 15" in out, "exit code 1: the preview is too old (criterion 7). This is the test clock, not sixteen minutes of waiting")
    r.unchanged(start, "after the refusal")

    r.part("3b. REFUSED: a fingerprint that belongs to no preview, and a saved preview that was altered")
    wrong = ("0" if fingerprint[0] != "0" else "1") + fingerprint[1:]
    code, out = confirm(r, wrong)
    r.check(code == 1 and "there is no preview with the fingerprint %s" % wrong in out, "exit code 1: a well-formed fingerprint that belongs to no preview is refused")
    path = os.path.join(r.state, "previews", fingerprint + ".json")
    with open(path, encoding="utf-8") as f:
        saved = json.load(f)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(dict(saved, proposal=dict(saved["proposal"], title="Altered in the saved file")), f)
    r.say("  This script has now changed the title inside the saved preview, $STATE/previews/%s.json." % fingerprint)
    code, out = confirm(r, fingerprint)
    r.check(code == 1 and "has been altered since it was made" in out, "exit code 1: what the saved preview holds no longer matches its fingerprint (criterion 7)")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(saved, f)
    r.say("  The saved preview is put back as it was.")
    r.unchanged(start, "after both refusals")

    r.part("4. REFUSED: a board that is not on the sandbox allowlist")
    code, out = r.tool("preview", *request("other-board"))
    r.check(code == 1 and "is not on the sandbox allowlist" in out and fingerprint_in(out) is None, "exit code 1 and no fingerprint: the list is on the made-up team board, which the allowlist leaves out (criterion 6)")
    code, out = r.tool("confirm", "--request", "%s/plain-write.json" % FIX, "--allowlist", "context/trello/idempotent/empty-allowlist.json", "--fingerprint", fingerprint, "--confirmed-by", "the participant")
    r.check(code == 1 and "is not on the sandbox allowlist" in out, "exit code 1: with an allowlist that lists no board, the confirmation of the approved preview is refused too (criterion 6)")
    r.unchanged(start, "after both refusals")
    r.check(r.held()[2] == [], "after all the refusals above the made-up Trello's own state file shows it has received no POST at all")

    r.part("5. THE APPROVED RUN: the confirmation names the preview's fingerprint, and the writes happen in the same run")
    result = os.path.join(r.temp, "result.md")
    before = r.held()
    code, out = confirm(r, fingerprint, "--result", result)
    _, ours, posts = r.held()
    r.check(code == 0 and "CONFIRMATION for preview %s, given by: the participant" % fingerprint in out,
            "the approved run was given the fingerprint %s, that of the preview in part 0, and its output names it. That the fingerprint MATTERS is shown by parts 1 to 3b, where without it, or with another, or with an altered preview, nothing was written" % fingerprint)
    r.check(len(before[2]) == 0 and len(posts) == 6,
            "THE WRITES WERE MADE BY THE ONE COMMAND THAT WAS GIVEN THE CONFIRMATION (criterion 7, 'in the same session as the write'): the made-up Trello's own state file, read just before this command and just after, "
            "shows no POST before it and six after. The fingerprint was an argument of that command. This is how the tool is built; the check shows only the count")
    r.check(paths(posts) == CALLS and is_whole(ours), "the made-up Trello's own state file: the six calls, each once, in order; and one card carries the key, with the checklist, both items and both labels")
    with open(result, encoding="utf-8") as f:
        record = f.read()
    r.say("")
    r.say("The result record the run saved (this one is of the made-up Trello; the one handed in is of the real run):")
    r.lines += ["  | " + line for line in record.rstrip("\n").split("\n")]
    card_id = ours[0][0] if ours else "none"
    (checklist_id, item_ids), = [(cid, items) for cid, items in r.ids["checklists"].items()] or [("none", ["none", "none"])]
    r.check(all(word in record for word in ("  - 2. the checklist: checklist id %s. Done by this run" % checklist_id, "  - 3. item 1: item id %s. Done by this run" % item_ids[0], "  - 4. item 2: item id %s. Done by this run" % item_ids[1],
                                            "  - 5. the label green: label id %s. Done by this run" % GREEN, "  - 6. the label yellow: label id %s. Done by this run" % YELLOW)),
            "the identifiers the record gives for the checklist, the two items and the two labels are the ones the made-up Trello's own state file holds for them")
    r.check(all(word in record for word in ("- Key: %s" % KEY, "- Board id: 80b000000000000000000001", "- List id: 80a000000000000000000001", "- Card id: %s" % card_id, "- Status: complete",
                                            "  - 1. the card: card id %s. Done by this run at 20" % card_id, "- Confirmed by: the participant, at 20")) and record.count("Done by this run at 20") == 6,
            "THE RESULT RECORD (criterion 8) holds the key, the board and list ids, the id the made-up Trello itself gave the card (%s), an identifier and a time for each of the six steps, and the name given with the confirmation" % card_id)
    r.check("80e000000000000000000001" not in record and "Made-up sandbox board" not in record, "and it does not hold the member's id or the board's name")
    return r.close()


def rerun():
    r = Record("rerun.txt", "The approved workflow run a second time")
    r.part("0. Two previews of the same request, a second apart, and the first is confirmed")
    code, out = r.tool("preview", *request(), show=False)
    first = fingerprint_in(out) or "none"
    time.sleep(1.1)                 # so that the second preview is made at another second and has another fingerprint
    code, out = r.tool("preview", *request(), show=False)
    second = fingerprint_in(out) or "none"
    r.check(first != second and "none" not in (first, second), "two previews, two fingerprints: %s and %s" % (first, second))
    code, out = confirm(r, first, show=False)
    done = r.held()
    r.check(code == 0 and is_whole(done[1]) and paths(done[2]) == CALLS, "the first is confirmed. The made-up Trello's own state file: one card with the key, complete, and six POSTs")
    card_id = done[1][0][0] if done[1] else "none"

    r.part("1. THE WORKFLOW RUN AGAIN: its preview")
    code, out = r.tool("preview", *request())
    r.check(code == 0 and out.startswith("NOTHING TO DO. Nothing has been written.") and "EVERY STEP IS ALREADY THERE. The write of the key %s is complete, as card id %s. Nothing is sent." % (KEY, card_id) in out
            and there(out) == (6, 0) and fingerprint_in(out) is None, "exit code 0, NOTHING TO DO: all six steps are found ALREADY THERE, and NO FINGERPRINT is issued, so there is nothing that could be confirmed (criterion 9)")
    r.unchanged(done, "after running it again")

    r.part("2. The used fingerprint, confirmed again")
    code, out = confirm(r, first)
    r.check(code == 1 and "has been used (recorded as 'written'). A fingerprint is used once" in out, "exit code 1: a fingerprint is used once")
    r.unchanged(done, "after the refusal")

    r.part("3. THE OTHER PREVIEW, made BEFORE the write and confirmed AFTER it: the conflicting change")
    code, out = confirm(r, second)
    r.check(code == 1 and "THE PREVIEW FOUND NO CARD WITH THE KEY, AND ONE IS THERE NOW, so no card is created" in out, "exit code 1: that preview saw no card, and one carries the key now. No second card is created (criterion 9)")
    now = r.held()
    r.check(now[0] == done[0] and paths(now[2]) == CALLS and len(now[1]) == 1 and r.cards_in_all == 3, "the made-up Trello's own state file is exactly what it was: six POSTs, one card with the key, three cards on the board")

    r.part("4. Run again from another computer, which remembers nothing")
    for folder in ("keys", "previews", "written"):
        shutil.rmtree(os.path.join(r.state, folder), ignore_errors=True)
    r.say("  This script has deleted $STATE/keys, $STATE/previews and $STATE/written.")
    code, out = r.tool("preview", *request(), show=False)
    r.say("  The preview's first line: %s" % out.split("\n")[0])
    r.check(code == 0 and out.startswith("NOTHING TO DO.") and fingerprint_in(out) is None, "NOTHING TO DO again: the key on the card says the write is complete, with nothing local to go on")
    r.unchanged(done, "after that preview")

    r.part("5. WOULD THE MADE-UP TRELLO ITSELF HAVE REFUSED A SECOND CARD? A person copies the card, key line and all")
    r.fake("edit", "--key", KEY, "copy")
    two = r.held()
    r.check(len(two[1]) == 2, "no: the made-up Trello's own state file now holds two cards with the key line. Trello's documentation gives no rule against it; this script did not try a real Trello")
    code, out = r.tool("preview", *request())
    r.check(code == 2 and "CANNOT TELL: 2 CARDS CARRY THE KEY %s" % KEY in out and fingerprint_in(out) is None, "and the workflow then stops: exit code 2, CANNOT TELL, no fingerprint. It adds nothing to either card. That is how a person would notice")
    r.unchanged(two, "after that preview")

    r.part("6. What the made-up Trello holds at the end")
    r.fake("show")
    r.say("")
    r.say("THE LIMIT (criterion 9). Trello has no rule against a second card, checklist or item with the same name, and its requests have no 'only if")
    r.say("there is none like it' condition. The tool searches the board for the key just before it creates the card. Between that search and the")
    r.say("create there is a moment in which another run, on another computer with the same key, could create the same card; two would then carry the")
    r.say("key. A person would notice because every later preview stops with CANNOT TELL and names both cards, as part 5 shows, and they would see")
    r.say("two cards on the board. One run at a time may confirm a key in one state folder on one computer. That is this script's statement of the")
    r.say("limit, not something it tested.")
    return r.close()


def every_step():
    r = Record("every-step.txt", "(A stretch goal) The write interrupted at every step, three ways, and each recovering to one complete card")
    r.say("For each way of being interrupted and each of the six calls: a fresh made-up Trello and an empty state folder; the write is previewed and")
    r.say("confirmed and the interruption happens; then the workflow is run again, preview and confirmation, until it is complete. The commands' outputs")
    r.say("are not copied here, there are 22 turns; partial-run.txt shows them in whole for the first call. In each line below, the exit codes and 'found")
    r.say("N of 6 steps' are from the tool's output. The counts of POSTs and cards, the card's id and 'complete' are this script's reading of the made-up")
    r.say("Trello's own state file.")
    ways = [("STOPPED ON PURPOSE after the call (--stop-after): the gentlest interruption. The tool reads the step back, notes it and tidies up before it stops", None, range(1, 6), 2),
            ("THE CALL IS DONE AND THE PROGRAM IS THEN REALLY KILLED (os._exit): it notes nothing, prints nothing, and leaves its claim on the key behind", "dead", range(1, 7), 137),
            ("THE CALL IS DONE AND NO ANSWER COMES BACK: the tool must find it by reading, and go on", "applied-timeout", range(1, 7), 0)]
    for title, how, calls, expected in ways:
        r.part(title)
        for call in calls:
            r.fresh()
            if how:
                r.fake("set", "--fail-post", "%d:%s" % (call, how), show=False)
            code, out = r.tool("preview", *request(), show=False)
            code, out = confirm(r, fingerprint_in(out), *(["--stop-after", str(call)] if not how else []), show=False)
            _, ours, posts = r.held()
            first_id = ours[0][0] if ours else "none"
            mid = "after the interruption: exit code %d, %d POST%s received, %d card with the key" % (code, len(posts), "" if len(posts) == 1 else "s", len(ours))
            first_ok = code == expected and len(ours) == 1 and len(posts) == (6 if expected == 0 else call)
            if how == "applied-timeout":
                first_ok = first_ok and "the call was sent and NO ANSWER came back" in out and "it was found by reading Trello" in out
                mid += ". The tool said no answer came and that it found the step by reading"
            runs = 1
            if not (expected == 0 or (is_whole(ours) and how == "dead" and call == 6)):
                code2, out2 = r.tool("preview", *request(), show=False)
                already = there(out2)
                code3, out3 = confirm(r, fingerprint_in(out2), show=False)
                runs, first_ok = 2, first_ok and already == (call, 6 - call) and code3 == 0
                mid += ". The rerun's preview found %d of 6 steps already there" % already[0]
            elif how == "dead":
                code2, out2 = r.tool("preview", *request(), show=False)
                first_ok = first_ok and out2.startswith("NOTHING TO DO.")
                mid += ". The rerun's preview: NOTHING TO DO"
            _, ours, posts = r.held()
            r.check(first_ok and is_whole(ours) and ours[0][0] == first_id and paths(posts) == CALLS and r.cards_in_all == 3,
                    "call %d, %s: %s. At the end, in %d run%s: ONE card with the key, THE SAME CARD, complete, six POSTs in all, each call once, three cards on the board" % (call, STEPS[call - 1], mid, runs, "" if runs == 1 else "s"))
    r.part("THE CALL GETS NO ANSWER AND WAS NOT DONE: the tool cannot know, so it stops, and no later run sends the call until a person has looked")
    for call in range(2, 7):
        r.fresh()
        r.fake("set", "--fail-post", "%d:timeout" % call, show=False)
        code, out = r.tool("preview", *request(), show=False)
        code, out = confirm(r, fingerprint_in(out), show=False)
        _, ours, posts = r.held()
        stopped = code == 2 and len(posts) == call and "was sent and no answer came, and read back afterwards it is NOT THERE" in out
        code2, out2 = r.tool("preview", *request(), show=False)
        refused = code2 == 2 and "CANNOT TELL: A CALL FOR %s OF THE KEY" % STEPS[call - 1].upper() in out2 and fingerprint_in(out2) is None and len(r.held()[2]) == call
        os.remove(os.path.join(r.state, "keys", KEY + ".json"))        # a person has looked at the card, seen that the step is not there, and removed the note by hand
        code3, out3 = r.tool("preview", *request(), show=False)
        already = there(out3)
        code4, out4 = confirm(r, fingerprint_in(out3), show=False)
        _, ours, posts = r.held()
        r.check(stopped and refused and already == (call - 1, 7 - call) and code4 == 0 and is_whole(ours) and len(posts) == 7 and paths(posts).count("/cards") == 1,
                "call %d, %s: the run stopped with exit code 2 after sending it once. The rerun's preview said CANNOT TELL and offered nothing. Then this script removed the note of the key, as a person "
                "who had looked at the card would; the next preview found %d steps there and the rest was done. At the end: ONE card, complete. Seven POSTs in all, because the made-up Trello "
                "never acted on the one that got no answer" % (call, STEPS[call - 1], already[0]))
    r.say("  Call 1, the card, is the case of partial-run.txt parts 7 and 8: the rerun says CANNOT TELL, however long it waits, and offers nothing.")
    r.say("")
    r.say("WHAT THIS DOES NOT SHOW. These are made-up interruptions against a made-up Trello. The kill is real: the program is ended by the system, on this")
    r.say("computer. The network failure is not: the made-up Trello simply gives no answer. The real run has one planned stop, after the first call.")
    return r.close()


def manual_edit():
    r = Record("manual-edit.txt", "(A stretch goal) The key surviving a person's edit of the card, and where it does not")
    r.part("0. A write stopped after the card was created")
    code, out = r.tool("preview", *request(), show=False)
    code, out = confirm(r, fingerprint_in(out), "--stop-after", "1", show=False)
    _, ours, posts = r.held()
    card_id = ours[0][0] if ours else "none"
    r.check(code == 2 and len(ours) == 1 and len(posts) == 1, "the made-up Trello's own state file: one bare card carries the key, card id %s" % card_id)

    r.part("1. A PERSON EDITS THE DESCRIPTION, writing a sentence above the key line. THE KEY SURVIVES")
    r.fake("edit", "--key", KEY, "describe", "A person wrote this in the browser.")
    edited = r.held()
    r.check(len(edited[1]) == 1 and edited[1][0][2] == "A made-up card for a made-up export.\n\nA person wrote this in the browser.\n\n" + LINE, "the made-up Trello's own state file: the description now has the person's sentence, and the key line is still its last line")
    code, out = r.tool("preview", *request())
    r.check(code == 0 and "ONE CARD CARRIES THE KEY: card id %s" % card_id in out and "THE CARD'S DESCRIPTION HAS BEEN EDITED since it was created." in out and there(out) == (1, 5),
            "the card is found by its key, the preview SAYS the description was edited, and it offers the five missing steps")
    r.check("A person wrote this" not in out, "what the person wrote is not shown by the tool: it is their text")
    code, out = confirm(r, fingerprint_in(out), show=False)
    _, ours, posts = r.held()
    r.check(code == 0 and len(ours) == 1 and ours[0][0] == card_id and ours[0][5] == [(WHOLE[0], WHOLE[1])] and ours[0][6] == WHOLE[2] and paths(posts) == CALLS,
            "confirmed, exit code 0. The made-up Trello's own state file: the same one card, now with the checklist, items and labels; six POSTs in all, one of them a card")
    r.check(ours[0][2] == edited[1][0][2], "and the description is EXACTLY AS THE PERSON LEFT IT: the tool did not put it back")

    r.part("2. A PERSON TICKS AN ITEM. It still counts as there")
    r.fresh()
    code, out = r.tool("preview", *request(), show=False)
    confirm(r, fingerprint_in(out), "--stop-after", "3", show=False)
    r.fake("edit", "--key", KEY, "tick", "First check")
    code, out = r.tool("preview", *request(), show=False)
    r.say("  The rerun's preview says: %s" % " ".join(line.strip() for line in out.split("\n") if "TICKED" in line))
    code2, out2 = confirm(r, fingerprint_in(out), show=False)
    _, ours, posts = r.held()
    r.check(code == 0 and "ITEM 1 HAS BEEN TICKED by someone. It counts as there, and is left ticked." in out and there(out) == (3, 3) and code2 == 0 and is_whole(ours) and paths(posts) == CALLS,
            "the ticked item is found as there. Confirmed: the made-up Trello's own state file shows one complete card and six POSTs in all, so the item was not added a second time")

    r.part("3. A PERSON EDITS THE TITLE. The card is still FOUND by its key, and the workflow STOPS: it does not repair a card")
    r.fresh()
    code, out = r.tool("preview", *request(), show=False)
    confirm(r, fingerprint_in(out), "--stop-after", "1", show=False)
    r.fake("edit", "--key", KEY, "title", "Renamed by a person")
    before = r.held()
    code, out = r.tool("preview", *request())
    r.check(code == 2 and "CANNOT TELL: THE CARD WITH THE KEY %s IS FOUND" % KEY in out and "IT DISAGREES WITH THE REQUEST: the card's title is not the request's" in out and fingerprint_in(out) is None,
            "exit code 2, CANNOT TELL, no fingerprint: the key survived the edit, so no second card is offered; and the title is not put back, because a person may have meant it")
    r.unchanged(before, "after that preview")

    r.part("4. WHERE THE KEY DOES NOT SURVIVE: a person deletes the key line itself")
    r.fake("edit", "--key", KEY, "title", TITLE, show=False)
    r.fake("edit", "--key", KEY, "drop-key-line")
    before = r.held()
    r.check(before[1] == [] and r.cards_in_all == 3, "the made-up Trello's own state file: the card is still on the board, and no card carries the key line now")
    code, out = r.tool("preview", *request())
    r.check(code == 2 and "CANNOT TELL: THIS COMPUTER'S NOTE SAYS THE CARD OF THE KEY %s WAS CREATED" % KEY in out and "ITS KEY LINE IS GONE from its description" in out and fingerprint_in(out) is None,
            "exit code 2, CANNOT TELL, no fingerprint. What saves it is THE SECOND PLACE THE KEY IS KEPT: this computer's note still has the card's id, so the tool knows a card was made, reads it, and says its key line is gone")
    r.unchanged(before, "after that preview")

    r.part("5. THE LIMIT: the key line deleted from the card AND this computer's note lost")
    shutil.rmtree(os.path.join(r.state, "keys"))
    r.say("  This script has deleted $STATE/keys. Nothing now connects the card to the write.")
    code, out = r.tool("preview", *request(), show=False)
    r.say("  The preview's first line: %s" % out.split("\n")[0])
    r.say("  And it says: %s" % " ".join(line.strip() for line in out.split("\n") if "NO CARD CARRIES THE KEY" in line))
    r.check(code == 0 and "NO CARD CARRIES THE KEY." in out and fingerprint_in(out) is not None,
            "THE WORKFLOW WOULD NOW CREATE A SECOND CARD if this preview were confirmed. It is not confirmed here. This is the limit, stated in the design: the key must survive in at least one of its two places")
    r.unchanged(before, "after that preview")
    return r.close()


def main():
    good = [partial_run(), preview(), confirmation(), rerun(), every_step(), manual_edit()]
    return 0 if all(good) else 1


if __name__ == "__main__":
    sys.exit(main())
