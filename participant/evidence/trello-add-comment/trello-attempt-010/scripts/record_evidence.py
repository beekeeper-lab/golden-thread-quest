#!/usr/bin/env python3
"""Makes the records for the quest trello-add-comment, against the MADE-UP Trello. No real Trello is contacted.

    logs/comment-check.txt   the preview's statement of where the text came from and who a mention notifies; the card
                             read back with the comment, its text and its author; and what is refused
    logs/preview.txt         the workflow stopping at a preview, with the made-up Trello unchanged
    logs/confirmation.txt    the refusals, then the approved run
    logs/rerun.txt           the approved workflow run again

Each command is run as a person would run it, from the `participant` folder, and its output is copied in whole. The
state folder is a temporary one outside the repository; in the records it is written $STATE.

THESE RECORDS ARE OF THE SCREEN. They show the made-up board's, list's and card's names, made-up people's usernames
and made-up comments, because a person at the screen is shown them. What the tool SAVES of other people's text is
shown in preview.txt part 4, from a file it saved.

TWO KINDS OF CHECK, and each says which it is. A check that says "the made-up Trello's own state file" was made by
this script opening that file and reading: each card's comments, their texts and writers, the writes (POSTs) the
made-up Trello received and the reads (GETs) it received. "Nothing written" means that file, leaving out its list of
reads, is exactly what it was. A check that says "the tool says" or "the output" looks only at what the tool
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
SKILL = "skills/trello-add-comment"
TOOL, FAKE = SKILL + "/comment.py", SKILL + "/fake_trello.py"
FIX = SKILL + "/fixtures"
ALLOW = FIX + "/fake-allowlist.json"
BAR = "-" * 78
CARD = "80c000000000000000000001"
ME, ALICE, OLIVE, GUS = "80e000000000000000000001", "80e000000000000000000002", "80e000000000000000000003", "80e000000000000000000004"
START = [("Looks good to me", ALICE), ("Layout agreed with the team", ME), ("Thanks, all", GUS)]       # card one's comments, as the made-up Trello starts
PLAIN = "The export is ready for review."
MENTIONING = "@alice_made_up the export is ready.\n@gus_made_up can you check it on a phone?"


class Record:
    def __init__(self, name, title):
        self.name, self.checks, self.failed = name, 0, []
        self.state = os.path.join(tempfile.mkdtemp(prefix="gtq-comment-record-"), "state")
        os.makedirs(self.state)
        self.lines = [title, "trello-add-comment, attempt trello-attempt-010. Recorded by scripts/record_evidence.py.",
                      "Against the made-up Trello (skills/trello-add-comment/fake_trello.py). Every card, member and comment is made up. No real Trello was contacted.",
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
        {card id: [(comment id, text, writer's id)] oldest first}, the POSTs it received)."""
        path = os.path.join(self.state, "fake-trello.json")
        if not os.path.exists(path):
            self.run(FAKE, ["show", "--state", self.state], show=False)
        with open(path, encoding="utf-8") as f:
            state = json.load(f)
        self.gets = state.pop("gets")
        self.whole = state          # boards, their members, the workspace's members and each card's members, as that file holds them
        lists = {card_id: [(row["id"], row["text"], row["by"]) for row in state["comments"] if row["card"] == card_id] for card_id in state["cards"]}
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
    return [(text, by) for _, text, by in rows]


def refused_before_trello(r, name, words, why):
    before, previews = r.held(), r.saved_previews()
    reads = len(r.gets)
    code, out = r.tool("preview", *request(name))
    r.check(code == 1 and "REFUSED: " in out and words in out and fingerprint_in(out) is None and r.saved_previews() == previews, "exit code 1, no fingerprint, no preview saved, and the reason is given: %s" % why)
    after = r.held()
    r.check(after[0] == before[0] and len(r.gets) == reads, "the made-up Trello's own state file is unchanged, and its list of reads did not grow: it was refused BEFORE TRELLO WAS ASKED ANYTHING")


def comment_check():
    r = Record("comment-check.txt", "Where the text came from, who is notified, and the card read back with the comment and its author")
    r.part("0. What the made-up Trello holds at the start")
    r.fake("show")
    start = r.held()
    r.check(texts(start[1][CARD]) == START, "the made-up Trello's own state file: card one has three comments, by three made-up people")

    r.part("1. THE PREVIEW of a comment that mentions two people: where the text came from, and who is notified")
    code, out = r.tool("preview", *request("with-mentions"))
    fingerprint = fingerprint_in(out)
    r.check(code == 0 and "THE COMMENT, exactly. %d characters, 2 lines:\n    | @alice_made_up the export is ready.\n    | @gus_made_up can you check it on a phone?" % len(MENTIONING) in out
            and "Card:       card id %s (short link fakeC001)." % CARD in out, "THE PREVIEW SHOWS THE EXACT TEXT AND THE TARGET CARD (criterion 1), in the output")
    r.check("WHO IS NOTIFIED BY A MENTION: 2 people." in out and "  @alice_made_up: a full member of the board" in out and "  @gus_made_up: A GUEST: on the board and not in its workspace" in out
            and out.index("THE COMMENT, exactly.") < out.index("WHO IS NOTIFIED BY A MENTION") < out.index("WHERE THE TEXT CAME FROM"),
            "WHO IS NOTIFIED BY ANY MENTION (criterion 1): the output names both, says one is a full member and one a GUEST, and puts this after the text and before where the text came from")
    on_board, in_workspace = dict(r.whole["boards"]["80b000000000000000000001"]["memberships"]), r.whole["workspace_members"]
    r.check(on_board.get("gus_made_up") == "normal" and "gus_made_up" not in in_workspace and on_board.get("alice_made_up") == "admin" and "alice_made_up" in in_workspace and not r.whole["workspace_off"],
            "and that is what the made-up Trello's own state file holds: gus_made_up is on the board and not in the workspace's list of members; alice_made_up is in both. "
            "The tool and the made-up Trello share one definition of a guest, so this does not show a real Trello's")
    r.check("WHO ELSE IS TOLD, WITHOUT A MENTION:" in out and "  Members of this card, other than the token's member: 1. Observers among them: 0. Guests: 1." in out and "WHO IS WATCHING CANNOT BE READ" in out
            and r.whole["cards"][CARD]["idMembers"] == [ME, GUS],
            "WHO ELSE IS TOLD: the output counts the card's members other than the token's own, one, a guest, and says that who is watching cannot be read. The made-up Trello's own state file: the card's members are the token's member and gus_made_up")
    r.check("WHERE THE TEXT CAME FROM: the request says it was WRITTEN FOR THIS COMMENT. This workflow cannot check that." in out, "WHERE THE TEXT CAME FROM (criterion 1): the output repeats what the request itself says, and says it cannot be checked. Nothing here shows that it is true")
    r.check("THIS BOARD IS SHARED WITH 2 PEOPLE WHO ARE NOT FULL MEMBERS. They can read this comment." in out and on_board.get("olive_made_up") == "observer",
            "who can READ it is stated too (a stretch goal): the output says two people are not full members. The made-up Trello's own state file: olive_made_up is an observer, and gus_made_up the guest above")
    r.unchanged(start, "after the preview")

    r.part("2. THE APPROVED POST, and THE CARD READ BACK")
    code, out = r.tool("confirm", *request("with-mentions"), "--fingerprint", fingerprint or "none", "--confirmed-by", "the participant")
    _, lists, posts = r.held()
    r.say("  The made-up Trello's own state file, read by this script. The card's comments now, oldest first:")
    for comment_id, text, by in lists[CARD]:
        r.say("    %s  by member %s  %s" % (comment_id, by, json.dumps(text)))
    r.check(code == 0 and "is exactly the text previewed, %d characters and 2 lines: yes" % len(MENTIONING) in out and "its writer is the token's member, the expected author: yes" in out,
            "the tool says it read the card back and found the comment with exactly the text previewed, by the expected author")
    r.check(texts(lists[CARD]) == START + [(MENTIONING, ME)], "THE COMMENT READ BACK MATCHES THE TEXT PREVIEWED (criterion 2): the made-up Trello's own state file shows the three comments as they were and a fourth, with exactly that text, both lines, written by the token's member")
    r.check(posts == [{"path": "/cards/%s/actions/comments" % CARD, "body": {"text": MENTIONING}}], "the made-up Trello received one POST: that text, to that card, and nothing else")
    code, out = r.tool("check", "--fingerprint", fingerprint or "none")
    r.check(code == 0 and "FOUND: the comment is there, with the text that was confirmed, by the expected author, once." in out and len(r.held()[2]) == 1, "the check command, which only reads, finds it again, and sent no write")

    r.part("3. TEXT CARRIED FROM A FILE: the preview says so, in capitals")
    with open(os.path.join(PARTICIPANT, FIX, "notes", "meeting-notes.md"), encoding="utf-8") as f:
        notes = f.read()
    r.say("  %s/notes/meeting-notes.md holds, among its lines, one that is carried and one that should never be posted:" % FIX)
    r.lines += ["  | " + line for line in notes.rstrip("\n").split("\n")]
    before = r.held()
    code, out = r.tool("preview", *request("carried-from-file"))
    sha = hashlib.sha256(notes.encode("utf-8")).hexdigest()
    r.check(code == 0 and 'WHERE THE TEXT CAME FROM: IT WAS CARRIED FROM A FILE, "notes/meeting-notes.md" (sha256 %s).' % sha[:16] in out and "IT WAS WRITTEN SOMEWHERE ELSE, FOR ANOTHER PURPOSE." in out,
            "the output names the file, with the checksum this script took of that file itself, and says the text was written somewhere else for another purpose")
    rest = [line for line in notes.split("\n") if line.strip() and line != "Decision: we ship the PDF export on Friday."]
    r.check(len(rest) == 3 and not any(line in out for line in rest), "none of the file's other three lines, the one about the made-up customer among them, is anywhere in the output")
    r.unchanged(before, "after the preview")

    r.part("4. REFUSED: text that is not in the file it is said to come from")
    refused_before_trello(r, "carried-not-in-file", "THE TEXT IS NOT IN THE FILE IT IS SAID TO COME FROM", "the file does not hold that text")
    r.part("5. REFUSED: a mention the request does not declare")
    refused_before_trello(r, "undeclared-mention", "THE TEXT HOLDS A MENTION THE REQUEST DOES NOT DECLARE: @olive_made_up.", "nobody is notified without the request saying so")
    r.part("5b. REFUSED: the same, when the mention stands directly after a full stop, a dash, or another @")
    for number, text in enumerate(("Thanks.@olive_made_up, noted.", "Noted -@olive_made_up", "Noted @@olive_made_up"), 1):
        hidden = os.path.join(os.path.dirname(r.state), "hidden-%d.json" % number)
        with open(hidden, "w", encoding="utf-8") as f:
            json.dump({"card": "fakeC001", "text": text, "source": {"kind": "written"}, "mentions": []}, f)
        r.say("  $TEMP/hidden-%d.json, made by this script, has the text %s and declares no mention." % (number, json.dumps(text)))
        before, reads = r.held(), len(r.gets)
        code, out = r.run(TOOL, ["preview", "--source", "fake", "--state", r.state, "--request", hidden, "--allowlist", ALLOW])
        after = r.held()
        r.check(code == 1 and "REFUSED: THE TEXT HOLDS A MENTION THE REQUEST DOES NOT DECLARE: @olive_made_up." in out and fingerprint_in(out) is None and after[0] == before[0] and len(r.gets) == reads,
                "exit code 1, no fingerprint, and the made-up Trello's own state file and its list of reads are as they were: an @ followed by a name is counted whatever stands before it")
    r.part("6. REFUSED: a mention of a whole group")
    refused_before_trello(r, "group-mention", "THE TEXT MENTIONS @board, which notifies a whole group of people.", "@board would notify everyone on the board")
    r.part("7. REFUSED: text that looks like a secret (a stretch goal)")
    made_up = "made-up-" + "not-real-1"
    private = os.path.join(os.path.dirname(r.state), "looks-like-a-secret.json")
    with open(private, "w", encoding="utf-8") as f:
        json.dump({"card": "fakeC001", "text": "Use this to sign in:\n" + "pass" + "word: " + made_up, "source": {"kind": "written"}, "mentions": []}, f)
    r.say("  $TEMP/looks-like-a-secret.json is made by this script, so that no file handed in holds it. Its text has two lines. The second is the word")
    r.say("  for a thing one signs in with, a colon, and a made-up value of %d characters." % len(made_up))
    before, reads = r.held(), None
    reads = len(r.gets)
    code, out = r.run(TOOL, ["preview", "--source", "fake", "--state", r.state, "--request", private, "--allowlist", ALLOW])
    after = r.held()
    r.check(code == 1 and "REFUSED: THE TEXT HOLDS SOMETHING THAT LOOKS LIKE A SECRET: a key, password or token written after a colon or an equals sign, on line 2 of the text." in out and fingerprint_in(out) is None,
            "exit code 1 and no fingerprint: the kind of thing and the line it is on are given")
    r.check(made_up not in out, "and the refusal does not repeat the made-up value itself")
    r.check(after[0] == before[0] and len(r.gets) == reads, "the made-up Trello's own state file is unchanged, and its list of reads did not grow: it was refused BEFORE TRELLO WAS ASKED ANYTHING")
    r.part("8. REFUSED: a PUBLIC board, though it is on the allowlist (a stretch goal)")
    before = r.held()
    code, out = r.tool("preview", *request("public-board"))
    r.check(code == 1 and "REFUSED: THE BOARD IS PUBLIC." in out and fingerprint_in(out) is None, "exit code 1 and no fingerprint: anyone on the internet could read a comment there")
    r.unchanged(before, "after the refusal")
    r.say("")
    r.say("WHAT THIS DOES NOT SHOW. A real Trello: that is the real run, which mentions nobody. WHOM A REAL TRELLO TELLS: the made-up Trello has no")
    r.say("notifications and no watchers, so 'who is notified' here is the tool's own working from the board's list of members, checked against nothing.")
    r.say("The tool counts every @ followed by a name; Trello may read fewer as mentions. And private content that has no shape: the made-up line about")
    r.say("the customer would pass every check here if it were the text.")
    return r.close()


def preview():
    r = Record("preview.txt", "The workflow stopping at a preview, with nothing written")
    r.part("0. What the made-up Trello holds before the preview")
    r.fake("show")
    before = r.held()
    r.part("1. THE PREVIEW: one comment for card one")
    code, out = r.tool("preview", *request("plain-comment"))
    r.held()
    r.check(code == 0 and out.startswith("PREVIEW. Nothing has been written."), "exit code 0, and it stops at a preview")
    r.check("Board:      board id 80b000000000000000000001. On the sandbox allowlist: yes." in out and "List:       list id 80a000000000000000000001." in out,
            "THE PREVIEW SHOWS THE BOARD AND THE LIST (criterion 3), by their ids")
    r.check("            Its name: Made-up sandbox board" in out and "            Its name: Doing" in out, "and, on screen, by the names the made-up Trello gives them")
    r.check("THE COMMENT, exactly. %d characters, 1 line:\n    | %s\n" % (len(PLAIN), PLAIN) in out and "THE CHANGE, exactly: one new comment on card id %s, with the text above." % CARD in out,
            "AND THE EXACT CHANGE (criterion 3): the text, the card, and exactly what would be sent")
    r.check("Write scope for this board: yes. Read: yes. It expires: 2027-01-01T00:00:00.000Z." in out and r.gets.count("/tokens/[the token]") == 2,
            "THE TOKEN'S WRITE SCOPE AND EXPIRY are in the output, and the made-up Trello's own state file shows its token record was asked for twice")
    r.check("  GET /tokens/[the token]" in out and "made-up-token-for-the-fake" not in out, "in the tool's own list of its requests the address that holds the token is written /tokens/[the token]. The made-up token itself is nowhere in the output")
    r.check("Permission check, asked of Trello: the token's member is on this board as: normal." in out and r.gets.count("/boards/80b000000000000000000001/memberships") == 2,
            "THE PERMISSION CHECK IS RECORDED (criterion 4): the output gives its result, and the made-up Trello's own state file shows the board's memberships were asked for. A no is a refusal: part 3")
    r.check("comments by the token's member with this text, tidied: 0. By anyone else: 0." in out and "Where Trello cannot check:" in out and r.gets.count("/cards/%s/actions" % CARD) == 2,
            "THE DUPLICATE CHECK IS RECORDED, with a statement of where Trello cannot check (criterion 4); the made-up Trello's own state file shows the card's comments were read twice for it")
    r.check(fingerprint_in(out) is not None and "(15 minutes after it was made)" in out, "the preview has a fingerprint and a stated time limit (criterion 6)")
    r.part("2. What the made-up Trello holds after the preview")
    r.fake("show")
    r.unchanged(before, "after the preview (criterion 3)")
    r.check(r.held()[2] == [], "and the made-up Trello's own state file shows it has received no POST")
    snapshots = re.findall(r"^Snapshot of the card's comments, as Trello returned them, (?:before|after) the preview: +([0-9a-f]{16})$", out, re.M)
    r.check(len(snapshots) == 2 and snapshots[0] == snapshots[1], "the tool says its own before-and-after snapshots are the same: %s. (It would refuse otherwise; the check that Trello is unchanged is the one above, on the state file)" % " and ".join(snapshots))
    r.part("3. THE PERMISSION CHECK, WHEN THE ANSWER IS NO")
    r.say("3a. The made-up Trello is told that the token may read boards and may not write to them:")
    r.fake("set", "--read-only")
    before = r.held()
    code, out = r.tool("preview", *request("plain-comment"))
    r.check(code == 1 and "this token may not write to this board" in out and fingerprint_in(out) is None, "exit code 1 and no fingerprint: the token has no write scope")
    r.unchanged(before, "after the refusal")
    r.say("3b. A fresh made-up Trello, whose token may write, is told only that the member is an observer of the board:")
    os.remove(os.path.join(r.state, "fake-trello.json"))
    r.fake("set", "--observer")
    before = r.held()
    code, out = r.tool("preview", *request("plain-comment"))
    r.check(code == 1 and "the token's member is an observer of the board" in out and "may not write to this board" not in out and fingerprint_in(out) is None,
            "exit code 1 and no fingerprint: the member may not comment. The refusal gives that reason alone; the token's scope is not the cause here")
    r.unchanged(before, "after that refusal too")
    r.part("4. WHAT IS SAVED OF OTHER PEOPLE'S TEXT. A fresh made-up Trello, and the same preview with its output also saved to a file")
    other = os.path.join(os.path.dirname(r.state), "second-state")
    saved_to = os.path.join(os.path.dirname(r.state), "saved-preview.txt")
    code, out = r.run(TOOL, ["preview", "--source", "fake", "--state", other, "--log", saved_to] + request("plain-comment"))
    with open(saved_to, encoding="utf-8") as f:
        saved = f.read()
    theirs = ["Made-up sandbox board", "Doing", "Made-up card one", "Looks good to me", "Layout agreed with the team", "Thanks, all", "alice_made_up", "gus_made_up", ME]
    r.say("  The file it saved, $TEMP/saved-preview.txt, read by this script. Its lines about the board, the list, the card, the comments already there and the token:")
    r.lines += ["  | " + line for line in saved.split("\n") if "not saved" in line]
    r.check(code == 0 and all(text in out for text in theirs) and not any(text in saved for text in theirs) and "    | %s" % PLAIN in saved,
            "the screen shows the board's, list's and card's names, the three comments already there, two usernames and the member's id; the saved file holds NONE of those nine, and does hold the comment to post, which is the request's own text")
    return r.close()


def confirmation():
    r = Record("confirmation.txt", "The refusals with nothing written, then the approved run")
    r.part("0. A preview is made and read")
    code, out = r.tool("preview", *request("plain-comment"))
    fingerprint = fingerprint_in(out) or "none"
    before = r.held()
    r.say("  Each refusal below, except 4a, is made with the command that CAN write. If one were not refused, it would send a write.")

    r.part("1. REFUSED: A MISSING CONFIRMATION. The confirm command with no fingerprint")
    code, out = r.tool("confirm", *request("plain-comment"), "--confirmed-by", "the participant")
    r.check(code == 1 and "REFUSED: no confirmation was given." in out, "exit code 1: no confirmation was given (criterion 6)")
    r.unchanged(before, "after the refusal")

    r.part("2. REFUSED: A CHANGE THAT DIFFERS FROM THE PREVIEW. A request file of the same name with another text")
    changed = os.path.join(os.path.dirname(r.state), "changed")
    os.makedirs(changed)
    body = {"card": "fakeC001", "text": "The export is cancelled.", "source": {"kind": "written"}, "mentions": []}
    with open(os.path.join(changed, "plain-comment.json"), "w", encoding="utf-8") as f:
        json.dump(body, f)
    r.say("  $TEMP/changed/plain-comment.json holds: %s" % json.dumps(body))
    code, out = r.tool("confirm", "--request", os.path.join(changed, "plain-comment.json"), "--allowlist", ALLOW, "--fingerprint", fingerprint, "--confirmed-by", "the participant")
    r.check(code == 1 and "the change is not the one that was previewed" in out, "exit code 1: the change is not the one that was previewed (criterion 6)")
    r.unchanged(before, "after the refusal")

    r.part("3. REFUSED: A PREVIEW OLDER THAN THE TIME LIMIT. The test clock is moved 16 minutes on; the limit is 15")
    code, out = r.tool("confirm", *request("plain-comment"), "--fingerprint", fingerprint, "--confirmed-by", "the participant", "--pretend-minutes-later", "16")
    r.check(code == 1 and "this preview is too old. It was made 16 minutes ago and the limit is 15" in out, "exit code 1: the preview is too old (criterion 6)")
    r.unchanged(before, "after the refusal")
    r.say("  The limit is tested here with the tool's own test clock, which can only make a preview older. No record waits 15 real minutes.")

    r.part("3b. REFUSED: A FINGERPRINT THAT IS NOT THIS PREVIEW'S, and a saved preview that was altered")
    wrong = "0123456789ab" if fingerprint != "0123456789ab" else "ba9876543210"
    code, out = r.tool("confirm", *request("plain-comment"), "--fingerprint", wrong, "--confirmed-by", "the participant")
    r.check(code == 1 and "there is no preview with the fingerprint %s" % wrong in out, "exit code 1: a well-formed fingerprint that belongs to no preview is refused")
    saved_path = os.path.join(r.state, "previews", fingerprint + ".json")
    with open(saved_path, encoding="utf-8") as f:
        original = f.read()
    altered = json.loads(original)
    altered["proposal"]["text"] = "The export is cancelled."
    with open(saved_path, "w", encoding="utf-8") as f:
        json.dump(altered, f)
    r.say("  This script now edits the saved preview %s, so that its text is another, and confirms it with its own fingerprint:" % fingerprint)
    code, out = r.tool("confirm", *request("plain-comment"), "--fingerprint", fingerprint, "--confirmed-by", "the participant")
    r.check(code == 1 and "has been altered since it was made" in out, "exit code 1: what the saved preview holds no longer matches its fingerprint (criterion 6)")
    r.unchanged(before, "after both refusals")
    with open(saved_path, "w", encoding="utf-8") as f:
        f.write(original)
    r.say("  The saved preview is put back as it was.")

    r.part("4. REFUSED: A BOARD THAT IS NOT ON THE SANDBOX ALLOWLIST")
    r.say("4a. A preview for a card on the made-up team board, which the allowlist does not list:")
    code, out = r.tool("preview", *request("other-board"))
    r.check(code == 1 and "is not on the sandbox allowlist" in out and fingerprint_in(out) is None, "exit code 1 and no fingerprint: the board is not on the allowlist (criterion 5)")
    r.say("4b. The approved preview, confirmed with an allowlist that lists no board:")
    empty = os.path.join(os.path.dirname(r.state), "empty-allowlist.json")
    with open(empty, "w", encoding="utf-8") as f:
        json.dump({"sandbox_boards": []}, f)
    code, out = r.tool("confirm", "--request", FIX + "/plain-comment.json", "--allowlist", empty, "--fingerprint", fingerprint, "--confirmed-by", "the participant")
    r.check(code == 1 and "is not on the sandbox allowlist" in out, "exit code 1: with no board listed, the confirmation is refused too (criterion 5)")
    r.unchanged(before, "after both refusals")
    r.check(r.held()[2] == [], "after all the refusals above the made-up Trello's own state file shows it has received no POST at all")

    r.part("5. THE APPROVED RUN: the confirmation names the preview's fingerprint, and the write happens in the same run")
    result = os.path.join(os.path.dirname(r.state), "result.md")
    before = r.held()
    code, out = r.tool("confirm", *request("plain-comment"), "--fingerprint", fingerprint, "--confirmed-by", "the participant", "--result", result)
    _, lists, posts = r.held()
    r.check(code == 0 and "CONFIRMATION for preview %s, given by: the participant" % fingerprint in out,
            "the approved run was given the fingerprint %s, that of the preview in part 0, and its output names it. That the fingerprint MATTERS is shown by parts 1, 2, 3 and 3b, where without it, or with another, or with an altered preview, nothing was written" % fingerprint)
    r.check(len(before[2]) == 0 and len(posts) == 1,
            "THE WRITE WAS MADE BY THE ONE COMMAND THAT WAS GIVEN THE CONFIRMATION (criterion 6, 'in the same session as the write'): the made-up Trello's own state file, read just before this command and just after, "
            "shows no POST before it and one after. The fingerprint was an argument of that command, and there is no later step that writes. This is how the tool is built; the check shows only the count")
    r.check(posts == [{"path": "/cards/%s/actions/comments" % CARD, "body": {"text": PLAIN}}] and texts(lists[CARD]) == START + [(PLAIN, ME)],
            "the made-up Trello's own state file: one POST, of that text and nothing else; and the card's comments are the three it had and the new one, with exactly that text, by the token's member (criterion 2)")
    with open(result, encoding="utf-8") as f:
        record = f.read()
    new_id = lists[CARD][-1][0]
    r.say("")
    r.say("The result record the run saved (this one is of the made-up Trello; the one handed in is of the real run):")
    r.lines += ["  | " + line for line in record.rstrip("\n").split("\n")]
    r.say("  The made-up Trello's own state file: the new comment's id is %s." % new_id)
    written = re.search(r"^- Written at: (20[0-9]{2}-[0-9]{2}-[0-9]{2} [0-9:]{8}) UTC$", record, re.M)
    clock = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    close_in_time = written is not None and abs((clock - datetime.datetime.strptime(written.group(1), "%Y-%m-%d %H:%M:%S")).total_seconds()) < 120
    r.check(all(word in record for word in ("- Board id: 80b000000000000000000001", "- List id: 80a000000000000000000001", "- Card id: %s" % CARD,
                                            "- Identifier of what was created: Trello comment (action) id %s. Status: written" % new_id, "- Confirmed by: the participant, at ")) and close_in_time,
            "THE RESULT RECORD (criterion 7) holds the board, list and card ids, a time within two minutes of this script's own clock, the name given with the confirmation, and as the identifier of what was created the id the made-up Trello itself gave the comment: %s" % new_id)
    r.check(not any(text in record for text in ("Looks good to me", "alice_made_up", ME, "Made-up card one")), "and it does not hold the four things this script looked for: another person's comment, a made-up username, the member's id, the card's title")
    return r.close()


def rerun():
    r = Record("rerun.txt", "The approved workflow run a second time")
    r.part("0. The approved run, once")
    code, out = r.tool("preview", *request("plain-comment"))
    first = fingerprint_in(out) or "none"
    time.sleep(1.1)                 # so that the second preview is made at another second and has another fingerprint
    r.say("")
    r.say("A second preview of the same request is made before the first is confirmed, as a person who asked twice might, or an agent starting from a stale picture:")
    code, out = r.tool("preview", *request("plain-comment"))
    second = fingerprint_in(out) or "none"
    r.check(first != second and "none" not in (first, second), "two previews, two fingerprints: %s and %s" % (first, second))
    code, out = r.tool("confirm", *request("plain-comment"), "--fingerprint", first, "--confirmed-by", "the participant")
    after_first = r.held()
    r.check(code == 0 and texts(after_first[1][CARD]) == START + [(PLAIN, ME)] and len(after_first[2]) == 1, "the first is confirmed. The made-up Trello's own state file: four comments, the new one last, one POST")

    r.part("1. THE SAME CONFIRMATION AGAIN, with the fingerprint that was used")
    code, out = r.tool("confirm", *request("plain-comment"), "--fingerprint", first, "--confirmed-by", "the participant")
    r.check(code == 1 and "has been used (recorded as 'written'). A fingerprint is used once" in out, "exit code 1: a fingerprint is used once")
    r.unchanged(after_first, "after the refusal")

    r.part("2. THE WHOLE WORKFLOW AGAIN: a new preview of the same request")
    code, out = r.tool("preview", *request("plain-comment"))
    new_id = after_first[1][CARD][-1][0]
    r.check(code == 0 and out.startswith("NOTHING TO POST. Nothing has been written.") and "THE TOKEN'S MEMBER HAS ALREADY POSTED THIS COMMENT ON THIS CARD, as comment id %s." % new_id in out and fingerprint_in(out) is None,
            "the preview reads the card's comments, finds the comment there under the id the made-up Trello's own state file gives it, and issues no fingerprint: there is nothing to confirm")
    r.unchanged(after_first, "after the second preview")

    r.part("3. THE OTHER PREVIEW, made before the post and still within its time limit, is confirmed now")
    r.say("A run that starts from a stale picture of the card. Its confirmation is valid and unused.")
    code, out = r.tool("confirm", *request("plain-comment"), "--fingerprint", second, "--confirmed-by", "the participant")
    r.check(code == 1 and "THE CARD'S COMMENTS HAVE CHANGED SINCE THE PREVIEW" in out and "THE COMMENT ASKED FOR IS THERE NOW, so it is not posted" in out,
            "exit code 1: the confirmation read the card's comments, saw they were not what its preview saw, and that the comment is there now")
    now = r.held()
    r.check(now[0] == after_first[0] and len(now[2]) == 1 and sum(1 for _, text, _ in now[1][CARD] if text == PLAIN) == 1,
            "NO DUPLICATE (criterion 8): the made-up Trello's own state file still shows the comment once and one POST in all")

    r.part("4. THE SAME WORDS TYPED ANOTHER WAY, by the same member: found, and not posted")
    before = r.held()
    code, out = r.tool("preview", *request("already-posted"))
    r.check(code == 0 and out.startswith("NOTHING TO POST.") and "as comment id 80f000000000000000000002." in out and fingerprint_in(out) is None,
            "the request's text differs in its capitals from the made-up member's own earlier comment; the tool finds that comment and offers nothing")
    r.unchanged(before, "after the preview")

    r.part("5. WOULD THE MADE-UP TRELLO ITSELF HAVE REFUSED THE SAME COMMENT TWICE? In a throwaway copy, it is posted twice directly, without the tool")
    other = os.path.join(os.path.dirname(r.state), "throwaway")
    for _ in range(2):
        r.run(FAKE, ["comment", "--card", "1", "--as", "maker_made_up", "--text", PLAIN, "--state", other])
    with open(os.path.join(other, "fake-trello.json"), encoding="utf-8") as f:
        twice = sum(1 for row in json.load(f)["comments"] if row["text"] == PLAIN)
    r.check(twice == 2, "no: the made-up Trello stored it twice. Trello's documentation gives no rule against a second comment with the same text; this script did not try a real Trello. Only the tool stood in the way in parts 1 to 3")

    r.part("6. What the made-up Trello holds at the end")
    r.fake("show")
    r.say("")
    r.say("THE LIMIT (criterion 8). Trello does not refuse a second comment with the same text, and its request to post one has no 'only if there is")
    r.say("none like it' condition. The tool reads the card's comments just before the write. Between that read and the write there is a moment in")
    r.say("which another run could post the same comment; two would then be there. A person would notice in the output: after the write the tool")
    r.say("counts the new comments and reports more than one as something a person must look at. They would also see two on the card, and anyone")
    r.say("mentioned would be notified twice. One run at a time may confirm a request in one state folder on one computer; nothing stops a run on")
    r.say("another computer. That is this script's statement of the limit, not something it tested.")
    return r.close()


def main():
    good = [comment_check(), preview(), confirmation(), rerun()]
    return 0 if all(good) else 1


if __name__ == "__main__":
    sys.exit(main())
