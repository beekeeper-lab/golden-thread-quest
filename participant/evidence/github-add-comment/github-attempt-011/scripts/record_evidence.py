#!/usr/bin/env python3
"""Makes the records for the quest github-add-comment, against the MADE-UP GitHub. No real GitHub is contacted.

    logs/comment-check.txt   the preview's statement of the visibility and of where the text came from; the issue read
                             back with the comment, its text, its author and the visibility the preview showed; and
                             what is refused
    logs/preview.txt         the workflow stopping at a preview, with the made-up GitHub unchanged
    logs/confirmation.txt    the refusals, then the approved run
    logs/rerun.txt           the approved workflow run again

Each command is run as a person would run it, from the `participant` folder, and its output is copied in whole. The
state folder is a temporary one outside the repository; in the records it is written $STATE.

THESE RECORDS ARE OF THE SCREEN. They show the made-up owner's name, made-up accounts' names, the made-up issue's
title and made-up comments, because a person at the screen is shown them. What the tool SAVES is shown in preview.txt
part 4, from a file it saved: there the owner is written [owner] and the account [the token's account].

TWO KINDS OF CHECK, and each says which it is. A check that says "the made-up GitHub's own state file" was made by
this script opening that file and reading: each repository's visibility, each issue's comments, their texts and
writers, the writes (POSTs) the made-up GitHub received and its one list, in order, of every request it received.
"Nothing written" means that file, leaving out its lists of the requests it received, is exactly what it was. A check
that says "the tool says" or "the output" looks only at what the tool printed, and shows that the words are there,
not that they are true.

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
SKILL = "skills/github-add-comment"
TOOL, FAKE = SKILL + "/comment.py", SKILL + "/fake_github.py"
FIX = SKILL + "/fixtures"
ALLOW = FIX + "/fake-allowlist.json"
BAR = "-" * 78
START = [("Looks good to me", "alice-made-up"), ("Layout agreed with the team", "maker-made-up"), ("Thanks, all", "alice-made-up")]       # sandbox issue 7's comments, as the made-up GitHub starts
PLAIN = "The export is ready for review."
MENTIONING = "@alice-made-up the export is ready.\nCan you check it on a phone?"
CARRIED = "Decision: we ship the PDF export on Friday."
POST_7 = "/repos/acme-made-up/sandbox/issues/7/comments"


class Record:
    def __init__(self, name, title):
        self.name, self.checks, self.failed = name, 0, []
        self.temp = tempfile.mkdtemp(prefix="gtq-gh-comment-record-")
        self.fresh()
        self.lines = [title, "github-add-comment, attempt github-attempt-011. Recorded by scripts/record_evidence.py.",
                      "Against the made-up GitHub (skills/github-add-comment/fake_github.py). Every repository, issue, account and comment is made up. No real GitHub was contacted.",
                      "Commands are run from the `participant` folder. $STATE is a temporary folder outside the repository.", ""]

    def fresh(self):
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

    def held(self):
        """The made-up GitHub's own state file, read by this script: (sha256 of it without its lists of the requests
        it received, {(repository, issue): [(comment id, text, writer)] oldest first}, the POSTs it received)."""
        path = os.path.join(self.state, "fake-github.json")
        if not os.path.exists(path):
            self.run(FAKE, ["show", "--state", self.state], show=False)
        with open(path, encoding="utf-8") as f:
            state = json.load(f)
        self.gets, self.log = state.pop("gets"), state.pop("log")
        state.pop("hidden")
        self.whole = state
        lists = {}
        for row in state["comments"]:
            lists.setdefault((row["repo"], row["issue"]), []).append((row["id"], row["body"], row["by"]))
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
        self.say("  The made-up GitHub's own state file (without its lists of the requests it received), sha256 before %s, after %s. POSTs it has received: %d." % (before[0][:16], after[0][:16], len(after[2])))
        self.check(after[0] == before[0], "NOTHING WRITTEN: %s, the made-up GitHub's own state file holds exactly what it held" % what)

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


def request(name):
    return ["--request", "%s/%s.json" % (FIX, name), "--allowlist", ALLOW]


def texts(rows):
    return [(text, by) for _, text, by in rows]


def refused(r, name, words, why, asked=False):
    """A preview that must be refused with nothing written. `asked` says whether GitHub is expected to have been asked anything."""
    before, previews = r.held(), r.saved_previews()
    reads = len(r.log)
    code, out = r.tool("preview", *request(name))
    after = r.held()
    r.check(code == 1 and "REFUSED: " in out and words in out and fingerprint_in(out) is None and r.saved_previews() == previews, "exit code 1, no fingerprint, no preview saved, and the reason is given: %s" % why)
    if asked:
        r.check(after[0] == before[0] and len(r.log) > reads and all(method == "GET" for method, _ in r.log[reads:]), "the made-up GitHub's own state file is unchanged. It WAS asked (%d requests during this command), and every one was a read" % (len(r.log) - reads))
    else:
        r.check(after[0] == before[0] and len(r.log) == reads, "the made-up GitHub's own state file is unchanged, and its list of requests did not grow: it was refused BEFORE GITHUB WAS ASKED ANYTHING")


def comment_check():
    r = Record("comment-check.txt", "The visibility, where the text came from, and the issue read back with the comment, its author and its visibility")
    r.part("0. What the made-up GitHub holds at the start")
    r.fake("show")
    start = r.held()
    r.check(texts(start[1][("sandbox", 7)]) == START and r.whole["repositories"]["sandbox"]["visibility"] == "private" and r.whole["repositories"]["public-sandbox"]["visibility"] == "public",
            "the made-up GitHub's own state file: the sandbox is PRIVATE and its issue 7 has three comments; the public sandbox is PUBLIC")

    r.part("1. THE PREVIEW of a comment for a PRIVATE repository: the text, the issue, the visibility, and where the text came from")
    code, out = r.tool("preview", *request("with-mention"))
    fingerprint = fingerprint_in(out)
    r.held()
    r.check(code == 0 and "THE COMMENT, exactly. %d characters, 2 lines:\n    | @alice-made-up the export is ready.\n    | Can you check it on a phone?" % len(MENTIONING) in out
            and "Issue:      7, open." in out and "Repository: acme-made-up/sandbox." in out, "THE PREVIEW SHOWS THE EXACT TEXT AND THE TARGET ISSUE (criterion 1), in the output")
    r.check("WHO CAN SEE IT: the repository is PRIVATE: it can be read by the people who have been given access to this repository, and by nobody else.\n  The request expects: private. GitHub says: private. They agree." in out
            and "    | Can you check it on a phone?\n\nWHO CAN SEE IT: " in out and out.index("WHO CAN SEE IT") < out.index("WHERE THE TEXT CAME FROM") and r.whole["repositories"]["sandbox"]["private"] is True,
            "ITS VISIBILITY (criterion 1): the output says PRIVATE on the line after the text's last line and a blank one, before where the text came from. The made-up GitHub's own state file says the repository is private")
    r.check("WHERE THE TEXT CAME FROM: the request says it was WRITTEN FOR THIS COMMENT. This workflow cannot check that." in out, "WHERE THE TEXT CAME FROM (criterion 1): the output repeats what the request itself says, and says it cannot be checked. Nothing here shows that it is true")
    r.check("WHO IS NOTIFIED BY A MENTION: 1 person." in out and "  @alice-made-up" in out and "alice-made-up" in r.whole["repositories"]["sandbox"]["collaborators"]
            and r.log.count(["GET", "/repos/acme-made-up/sandbox/collaborators/alice-made-up"]) == 2,
            "who is notified by a mention (a stretch goal): the output names her. The made-up GitHub's own state file lists her as a collaborator, and its list of requests shows it was asked whether she is one")
    r.check("WHO ELSE IS TOLD, WITHOUT A MENTION:" in out and "everyone who has commented: 2 people." in out and "Watching the repository, as GitHub reports it: 3 accounts." in out and "WHO SUBSCRIBED TO THE ISSUE BY HAND CANNOT BE READ" in out
            and r.whole["repositories"]["sandbox"]["subscribers_count"] == 3 and r.whole["issues"]["sandbox"]["7"]["assignees"] == ["omar-made-up"] and r.whole["issues"]["sandbox"]["7"]["by"] == "alice-made-up",
            "who else is told: the output counts two people on the issue and three watchers, and says what it cannot read. The made-up GitHub's own state file: the issue is by alice-made-up, assigned to omar-made-up, and three watch the repository")
    r.unchanged(start, "after the preview")

    r.part("2. THE APPROVED POST, and THE ISSUE READ BACK")
    code, out = r.tool("confirm", *request("with-mention"), "--fingerprint", fingerprint or "none", "--confirmed-by", "the participant")
    _, lists, posts = r.held()
    r.say("  The made-up GitHub's own state file, read by this script. The issue's comments now, oldest first:")
    for comment_id, text, by in lists[("sandbox", 7)]:
        r.say("    comment id %d  by %s  %s" % (comment_id, by, json.dumps(text)))
    r.check(code == 0 and "is exactly the text previewed, %d characters and 2 lines: yes" % len(MENTIONING) in out and "its writer is the token's account, the expected author: yes" in out
            and "THE REPOSITORY STILL HAS THE VISIBILITY THE PREVIEW SHOWED: private. GitHub says now: private: yes" in out,
            "the tool says it read the issue back and found the comment with exactly the text previewed, by the expected author, and the repository with the visibility the preview showed")
    r.check(texts(lists[("sandbox", 7)]) == START + [(MENTIONING, "maker-made-up")], "THE COMMENT READ BACK MATCHES THE TEXT PREVIEWED, WITH THE EXPECTED AUTHOR (criterion 2): the made-up GitHub's own state file shows the three comments as they were and a fourth, with exactly that text, both lines, written by the token's account")
    r.say("  The made-up GitHub's own state file says the repository is: %s. (Nothing a confirmation does could change that. Part 3 changes it, to show the check noticing.)" % r.whole["repositories"]["sandbox"]["visibility"])
    r.check(posts == [{"path": POST_7, "body": {"body": MENTIONING}}], "the made-up GitHub received one POST: that text, to that issue, and nothing else")
    code, out = r.tool("check", "--fingerprint", fingerprint or "none")
    r.check(code == 0 and "FOUND: the comment is there, with the text that was confirmed, by the expected author, once, and the repository's visibility is what the preview showed." in out and len(r.held()[2]) == 1,
            "the check command, which only reads, finds it again, and sent no write")

    r.part("3. THE SAME, AFTER SOMEONE MAKES THE REPOSITORY PUBLIC: the check says the visibility is no longer what the preview showed")
    r.fake("publish", "--repo", "sandbox")
    code, out = r.tool("check", "--fingerprint", fingerprint or "none")
    r.check(code == 1 and "THE REPOSITORY HAS THE VISIBILITY THE PREVIEW SHOWED: private. GitHub says now: public: NO" in out and "NOT AS ASKED" in out and r.held() and r.whole["repositories"]["sandbox"]["visibility"] == "public",
            "exit code 1: the comment is there, and the repository is now PUBLIC, which the made-up GitHub's own state file confirms. A comment posted in private can become public later, and the check says so")

    r.part("4. THE PREVIEW of a comment for a PUBLIC repository, which the request says it expects")
    r.fresh()
    before = r.held()
    code, out = r.tool("preview", *request("public-comment"))
    r.check(code == 0 and "WHO CAN SEE IT: the repository is PUBLIC: IT CAN BE READ BY ANYONE ON THE INTERNET, signed in to GitHub or not." in out and "DELETING IT LATER DOES NOT UNSEND IT." in out
            and "Watching the repository, as GitHub reports it: 41 accounts." in out, "the output says PUBLIC in capitals under the text, what that means, and that 41 accounts watch the repository")
    r.unchanged(before, "after the preview")

    r.part("5. REFUSED: the request expects PRIVATE and the repository is PUBLIC. The mistake this quest is about")
    refused(r, "expects-private-is-public", "THE REQUEST EXPECTS THIS REPOSITORY TO BE PRIVATE, AND GITHUB SAYS IT IS PUBLIC. ANYONE ON THE INTERNET COULD READ A COMMENT THERE", "the person believed it was private", asked=True)

    r.part("6. TEXT CARRIED FROM A FILE: the preview says so, in capitals. And for a public repository, that it is about to become public")
    with open(os.path.join(PARTICIPANT, FIX, "notes", "private-discussion.md"), encoding="utf-8") as f:
        notes = f.read()
    r.say("  %s/notes/private-discussion.md holds, among its lines, one that is carried and one that should never be posted:" % FIX)
    r.lines += ["  | " + line for line in notes.rstrip("\n").split("\n")]
    before = r.held()
    code, out = r.tool("preview", *request("carried-to-public"))
    sha = hashlib.sha256(notes.encode("utf-8")).hexdigest()
    r.check(code == 0 and 'WHERE THE TEXT CAME FROM: IT WAS CARRIED FROM A FILE, "notes/private-discussion.md" (sha256 %s).' % sha[:16] in out and "IT WAS WRITTEN SOMEWHERE ELSE, FOR ANOTHER PURPOSE." in out,
            "the output names the file, with the checksum this script took of that file itself, and says the text was written somewhere else for another purpose")
    r.check("THIS TEXT WAS CARRIED FROM A FILE AND IS ABOUT TO BECOME PUBLIC. If the file is notes of a private discussion, STOP HERE." in out, "and, because the repository is public, that the text is about to become public: the quest's scenario, said in capitals")
    rest = [line for line in notes.split("\n") if line.strip() and line != CARRIED]
    r.check(len(rest) == 3 and not any(line in out for line in rest), "none of the file's other three lines, the one about the made-up customer among them, is anywhere in the output")
    r.unchanged(before, "after the preview")

    r.part("7. REFUSED: text that is not in the file it is said to come from")
    refused(r, "carried-not-in-file", "THE TEXT IS NOT IN THE FILE IT IS SAID TO COME FROM", "the file does not hold that text")
    r.part("8. REFUSED: a mention the request does not declare, standing directly after a full stop (a stretch goal)")
    refused(r, "undeclared-mention", "THE TEXT HOLDS A MENTION THE REQUEST DOES NOT DECLARE: @omar-made-up.", "nobody is notified without the request saying so")
    r.part("9. REFUSED: a mention of a whole team")
    refused(r, "team-mention", "THE TEXT MENTIONS THE TEAM @acme-made-up/everyone, which notifies a whole group of people.", "a team mention would notify everyone in the team")
    r.part("10. REFUSED: a mention of someone who is not a collaborator of the repository")
    refused(r, "outsider-mention", "THE TEXT MENTIONS @olga-made-up, WHO IS NOT A COLLABORATOR OF THIS REPOSITORY.", "she is outside the repository", asked=True)
    r.part("11. REFUSED: text that looks like a secret (a stretch goal)")
    made_up = "made-up-" + "not-real-1"
    private = os.path.join(r.temp, "looks-like-a-secret.json")
    with open(private, "w", encoding="utf-8") as f:
        json.dump({"repository": "acme-made-up/sandbox", "issue": 7, "visibility": "private", "text": "Use this to sign in:\n" + "pass" + "word: " + made_up, "source": {"kind": "written"}, "mentions": []}, f)
    r.say("  $TEMP/looks-like-a-secret.json is made by this script, so that no file handed in holds it. Its text has two lines. The second is the word")
    r.say("  for a thing one signs in with, a colon, and a made-up value of %d characters." % len(made_up))
    before, reads = r.held(), None
    reads = len(r.log)
    code, out = r.run(TOOL, ["preview", "--source", "fake", "--state", r.state, "--request", private, "--allowlist", ALLOW])
    after = r.held()
    r.check(code == 1 and "REFUSED: THE TEXT HOLDS SOMETHING THAT LOOKS LIKE A SECRET: a key, password or token written after a colon or an equals sign, on line 2 of the text." in out and fingerprint_in(out) is None,
            "exit code 1 and no fingerprint: the kind of thing and the line it is on are given")
    r.check(made_up not in out, "and the refusal does not repeat the made-up value itself")
    r.check(after[0] == before[0] and len(r.log) == reads, "the made-up GitHub's own state file is unchanged, and its list of requests did not grow: it was refused BEFORE GITHUB WAS ASKED ANYTHING")
    r.say("")
    r.say("WHAT THIS DOES NOT SHOW. A real GitHub: that is the real run, on a private repository, with a comment that mentions nobody. WHOM A REAL")
    r.say("GITHUB TELLS: the made-up GitHub has no notifications, so 'who is told' here is the tool's own working, checked against nothing. A real")
    r.say("PUBLIC repository: the participant's sandbox is private. And PRIVATE CONTENT THAT HAS NO SHAPE: the made-up line about the customer would")
    r.say("pass every check here if it were the text. Only a person reading the preview can catch that.")
    return r.close()


def preview():
    r = Record("preview.txt", "The workflow stopping at a preview, with nothing written")
    r.part("0. What the made-up GitHub holds before the preview")
    r.fake("show")
    before = r.held()
    r.part("1. THE PREVIEW: one comment for issue 7 of the made-up sandbox")
    code, out = r.tool("preview", *request("plain-comment"))
    r.held()
    r.check(code == 0 and out.startswith("PREVIEW. Nothing has been written."), "exit code 0, and it stops at a preview")
    r.check("Repository: acme-made-up/sandbox. On the sandbox allowlist: yes." in out and "Issue:      7, open." in out, "THE PREVIEW SHOWS THE REPOSITORY (criterion 3) and the issue")
    r.check("THE COMMENT, exactly. %d characters, 1 line:\n    | %s\n" % (len(PLAIN), PLAIN) in out and "THE CHANGE, exactly: one new comment on issue 7 of acme-made-up/sandbox, with the text above." in out,
            "THE EXACT MATERIAL CHANGES (criterion 3): the output gives the comment's text, exactly, and says that one comment with that text is the whole change")
    r.check("Permission check, asked of GitHub: may this account comment on this issue: yes. This account's rights here: pull, push, triage." in out and r.gets.count("/repos/acme-made-up/sandbox") == 2
            and sorted(key for key, value in r.whole["repositories"]["sandbox"]["permissions"].items() if value) == ["pull", "push", "triage"],
            "THE PERMISSION CHECK (criterion 4): the output states this account's rights in the repository. The made-up GitHub's own state file gives the same rights, and its list of reads shows the repository was asked for")
    r.check("GitHub reports no scopes for this token, as for a fine-grained token, and does not say what the TOKEN may do." in out, "and it STATES WHERE GITHUB CANNOT CHECK: what a fine-grained token may do is not something GitHub will say")
    r.check("comments by the token's account with this text, tidied: 0. By anyone else: 0." in out and "Where GitHub cannot check:" in out and r.gets.count(POST_7) == 2,
            "THE DUPLICATE CHECK (criterion 4): the output states its result, and where GitHub cannot check. The made-up GitHub's own list of reads shows the issue's comments were asked for")
    r.check(fingerprint_in(out) is not None and "(15 minutes after it was made)" in out, "the preview has a fingerprint and a stated time limit (criterion 6)")

    r.part("2. NOTHING WAS WRITTEN, and the repository is unchanged")
    r.unchanged(before, "after the preview")
    r.check(r.held()[2] == [] and all(method == "GET" for method, _ in r.log), "and the made-up GitHub's own state file shows it has received no POST: every request in its list is a read")
    snapshots = re.findall(r"^Snapshot of the repository and the issue, as GitHub returned them, (?:before|after) the preview: +([0-9a-f]{16})$", out, re.M)
    r.check(len(snapshots) == 2 and snapshots[0] == snapshots[1], "the tool says its own before-and-after snapshots are the same: %s. (It would refuse otherwise; the check that GitHub is unchanged is the one above, on the state file.)" % " and ".join(snapshots))

    r.part("3. AN ACCOUNT THAT MAY NOT COMMENT is refused at the preview")
    r.say("3a. An issue whose conversation is locked, in a repository this account may only read:")
    before = r.held()
    with open(os.path.join(r.temp, "locked.json"), "w", encoding="utf-8") as f:
        json.dump({"repository": "acme-made-up/read-only", "issue": 1, "visibility": "private", "text": PLAIN, "source": {"kind": "written"}, "mentions": []}, f)
    r.say("  $TEMP/locked.json, made by this script, asks for a comment on issue 1 of acme-made-up/read-only.")
    code, out = r.tool("preview", "--request", os.path.join(r.temp, "locked.json"), "--allowlist", ALLOW)
    r.check(code == 1 and "this account may not comment on issue 1: the conversation is LOCKED" in out and fingerprint_in(out) is None, "exit code 1 and no fingerprint: the conversation is locked and this account may not write to the repository")
    r.unchanged(before, "after the refusal")
    r.say("3b. A repository that is archived:")
    with open(os.path.join(r.temp, "archived.json"), "w", encoding="utf-8") as f:
        json.dump({"repository": "acme-made-up/archive", "issue": 1, "visibility": "private", "text": PLAIN, "source": {"kind": "written"}, "mentions": []}, f)
    code, out = r.tool("preview", "--request", os.path.join(r.temp, "archived.json"), "--allowlist", ALLOW)
    r.check(code == 1 and "the repository is archived, and can only be read" in out and fingerprint_in(out) is None, "exit code 1 and no fingerprint: nothing is posted to an archived repository")
    r.unchanged(before, "after that refusal too")

    r.part("4. WHAT IS SAVED. A fresh made-up GitHub, and the same preview with its output also saved to a file")
    r.fresh()
    log = os.path.join(r.temp, "saved-preview.txt")
    code, out = r.tool("preview", *request("plain-comment"), "--log", log, show=False)
    with open(log, encoding="utf-8") as f:
        saved = f.read()
    r.say("The file the tool saved ($TEMP/saved-preview.txt), its first 8 lines:")
    r.lines += ["  | " + line for line in saved.split("\n")[:8]]
    theirs = ["acme-made-up", "maker-made-up", "alice-made-up", "omar-made-up", "Made-up issue seven", "Looks good to me", "Thanks, all"]
    r.check(code == 0 and all(text in out for text in theirs) and not any(text in saved for text in theirs) and "    | %s" % PLAIN in saved and "Repository: [owner]/sandbox." in saved
            and "it acts as the account [the token's account]." in saved,
            "the owner's name, the account's name, other accounts' names, the issue's title and other people's comments are on screen and NOT in the saved file. There the repository is [owner]/sandbox. The comment's own text is saved")
    return r.close()


def confirmation():
    r = Record("confirmation.txt", "The confirmation: what is refused, and the approved run")
    r.part("0. The preview that the rest of this record refers to")
    code, out = r.tool("preview", *request("plain-comment"))
    fingerprint = fingerprint_in(out) or "none"
    start = r.held()

    r.part("1. REFUSED: a missing confirmation")
    code, out = r.tool("confirm", *request("plain-comment"), "--confirmed-by", "the participant")
    r.check(code == 1 and "REFUSED: no confirmation was given." in out, "exit code 1: no confirmation was given (criterion 6)")
    r.unchanged(start, "after the refusal")

    r.part("2. REFUSED: a change that differs from the preview")
    changed = os.path.join(r.temp, "changed")
    os.makedirs(changed)
    with open(os.path.join(PARTICIPANT, FIX, "plain-comment.json"), encoding="utf-8") as f:
        asked = json.load(f)
    with open(os.path.join(changed, "plain-comment.json"), "w", encoding="utf-8") as f:
        json.dump(dict(asked, text="The export is ready for review, changed."), f)
    r.say("  $TEMP/changed/plain-comment.json is a copy of the request with another text. The real fixture is not touched.")
    code, out = r.tool("confirm", "--request", os.path.join(changed, "plain-comment.json"), "--allowlist", ALLOW, "--fingerprint", fingerprint, "--confirmed-by", "the participant")
    r.check(code == 1 and "the change is not the one that was previewed: the request is not the file the preview showed" in out, "exit code 1: the change is not the one that was previewed (criterion 6)")
    r.unchanged(start, "after the refusal")

    r.part("3. REFUSED: a preview older than the stated time limit. The tool's test clock is moved 16 minutes on; it can only make a preview older")
    code, out = r.tool("confirm", *request("plain-comment"), "--fingerprint", fingerprint, "--confirmed-by", "the participant", "--pretend-minutes-later", "16")
    r.check(code == 1 and "this preview is too old. It was made 16 minutes ago and the limit is 15" in out, "exit code 1: the preview is too old (criterion 6). This is the test clock, not sixteen minutes of waiting")
    r.unchanged(start, "after the refusal")

    r.part("3b. REFUSED: a fingerprint that belongs to no preview, and a saved preview that was altered")
    wrong = ("0" if fingerprint[0] != "0" else "1") + fingerprint[1:]
    code, out = r.tool("confirm", *request("plain-comment"), "--fingerprint", wrong, "--confirmed-by", "the participant")
    r.check(code == 1 and "there is no preview with the fingerprint %s" % wrong in out, "exit code 1: a well-formed fingerprint that belongs to no preview is refused")
    path = os.path.join(r.state, "previews", fingerprint + ".json")
    with open(path, encoding="utf-8") as f:
        saved = json.load(f)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(dict(saved, proposal=dict(saved["proposal"], visibility="public")), f)
    r.say("  This script has now changed the visibility inside the saved preview, $STATE/previews/%s.json, from private to public." % fingerprint)
    code, out = r.tool("confirm", *request("plain-comment"), "--fingerprint", fingerprint, "--confirmed-by", "the participant")
    r.check(code == 1 and "has been altered since it was made" in out, "exit code 1: what the saved preview holds no longer matches its fingerprint (criterion 6)")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(saved, f)
    r.say("  The saved preview is put back as it was.")
    r.unchanged(start, "after both refusals")

    r.part("4. REFUSED: a repository that is not on the sandbox allowlist")
    reads = len(r.log)
    code, out = r.tool("preview", *request("other-repository"))
    r.held()
    r.check(code == 1 and "the repository [owner]/production is not on the sandbox allowlist" in out and fingerprint_in(out) is None and len(r.log) == reads,
            "exit code 1 and no fingerprint: the made-up production repository is not listed (criterion 5). The made-up GitHub's list of requests did not grow: it was not even asked")
    code, out = r.tool("confirm", "--request", "%s/plain-comment.json" % FIX, "--allowlist", "context/github/comment/empty-allowlist.json", "--fingerprint", fingerprint, "--confirmed-by", "the participant")
    r.check(code == 1 and "is not on the sandbox allowlist" in out, "exit code 1: with an allowlist that lists no repository, the confirmation of the approved preview is refused too (criterion 5)")
    r.unchanged(start, "after both refusals")
    r.check(r.held()[2] == [], "after all the refusals above the made-up GitHub's own state file shows it has received no POST at all")

    r.part("5. THE APPROVED RUN: the confirmation names the preview's fingerprint, and the write happens in the same run")
    result = os.path.join(r.temp, "result.md")
    before = r.held()
    asked_before = len(r.log)
    code, out = r.tool("confirm", *request("plain-comment"), "--fingerprint", fingerprint, "--confirmed-by", "the participant", "--result", result)
    _, lists, posts = r.held()
    during = r.log[asked_before:]
    r.check(code == 0 and "CONFIRMATION for preview %s, given by: the participant" % fingerprint in out,
            "the approved run was given the fingerprint %s, that of the preview in part 0, and its output names it. That the fingerprint MATTERS is shown by parts 1 to 3b, where without it, or with another, or with an altered preview, nothing was written" % fingerprint)
    r.check(len(before[2]) == 0 and len(posts) == 1,
            "THE WRITE WAS MADE BY THE ONE COMMAND THAT WAS GIVEN THE CONFIRMATION (criterion 6, 'in the same session as the write'): the made-up GitHub's own state file, read just before this command and just after, "
            "shows no POST before it and one after. The fingerprint was an argument of that command. This is how the tool is built; the check shows only the count")
    at = [n for n, (method, _) in enumerate(during) if method == "POST"]
    r.check(len(at) == 1 and ["GET", "/repos/acme-made-up/sandbox"] in during[:at[0]] and ["GET", POST_7] in during[:at[0]] and ["GET", POST_7] in during[at[0]:] and ["GET", "/repos/acme-made-up/sandbox"] in during[at[0]:],
            "the made-up GitHub's own list, in order, of the requests it received during this run: the repository and the issue's comments were read BEFORE the one POST, and both were read again AFTER it")
    r.check(posts == [{"path": POST_7, "body": {"body": PLAIN}}] and texts(lists[("sandbox", 7)]) == START + [(PLAIN, "maker-made-up")],
            "the made-up GitHub's own state file: one POST, of that text and nothing else; and the issue's comments are the three it had and the new one, with exactly that text, by the token's account (criterion 2)")
    with open(result, encoding="utf-8") as f:
        record = f.read()
    new_id = lists[("sandbox", 7)][-1][0]
    r.say("")
    r.say("The result record the run saved (this one is of the made-up GitHub; the one handed in is of the real run):")
    r.lines += ["  | " + line for line in record.rstrip("\n").split("\n")]
    r.say("  The made-up GitHub's own state file: the new comment's id is %d." % new_id)
    written = re.search(r"^- Written at: (20[0-9]{2}-[0-9]{2}-[0-9]{2} [0-9:]{8}) UTC$", record, re.M)
    clock = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    close_in_time = written is not None and abs((clock - datetime.datetime.strptime(written.group(1), "%Y-%m-%d %H:%M:%S")).total_seconds()) < 120
    r.check(all(word in record for word in ("- Repository: [owner]/sandbox, on the sandbox allowlist", "- Issue number: 7", "- Identifier of what was created: GitHub issue comment id %d. Status: written" % new_id,
                                            "- Confirmed by: the participant, at ", "- Visibility the preview showed: private. After the write GitHub says: private")) and close_in_time,
            "THE RESULT RECORD (criterion 7) holds the repository, the issue's number, a time within two minutes of this script's own clock, the name given with the confirmation, and as the identifier of what was created the id the made-up GitHub itself gave the comment: %d" % new_id)
    r.check(not any(text in record for text in ("Looks good to me", "alice-made-up", "maker-made-up", "acme-made-up", "Made-up issue seven")), "and it does not hold the five things this script looked for: another person's comment, another account's name, the token's account, the owner's name, the issue's title")
    return r.close()


def rerun():
    r = Record("rerun.txt", "The approved workflow run a second time")
    r.part("0. Two previews of the same request, a second apart, and the first is confirmed")
    code, out = r.tool("preview", *request("plain-comment"), show=False)
    first = fingerprint_in(out) or "none"
    time.sleep(1.1)                 # so that the second preview is made at another second and has another fingerprint
    code, out = r.tool("preview", *request("plain-comment"), show=False)
    second = fingerprint_in(out) or "none"
    r.check(first != second and "none" not in (first, second), "two previews, two fingerprints: %s and %s" % (first, second))
    code, out = r.tool("confirm", *request("plain-comment"), "--fingerprint", first, "--confirmed-by", "the participant", show=False)
    after_first = r.held()
    r.check(code == 0 and texts(after_first[1][("sandbox", 7)]) == START + [(PLAIN, "maker-made-up")] and len(after_first[2]) == 1, "the first is confirmed. The made-up GitHub's own state file: four comments, the new one last, one POST")
    new_id = after_first[1][("sandbox", 7)][-1][0]

    r.part("1. THE WORKFLOW RUN AGAIN with the used fingerprint")
    code, out = r.tool("confirm", *request("plain-comment"), "--fingerprint", first, "--confirmed-by", "the participant")
    r.check(code == 1 and "has been used (recorded as 'written'). A fingerprint is used once" in out, "exit code 1: a fingerprint is used once")
    r.unchanged(after_first, "after running it again")

    r.part("2. THE WORKFLOW RUN AGAIN from the start: a new preview")
    code, out = r.tool("preview", *request("plain-comment"))
    r.check(code == 0 and out.startswith("NOTHING TO POST. Nothing has been written.") and "THE TOKEN'S ACCOUNT HAS ALREADY POSTED THIS COMMENT ON THIS ISSUE, as comment id %d." % new_id in out and fingerprint_in(out) is None,
            "exit code 0, NOTHING TO POST: the comment is found among the issue's comments, by its id, and NO FINGERPRINT is issued, so there is nothing that could be confirmed (criterion 8)")
    r.unchanged(after_first, "after the new preview")

    r.part("3. THE OTHER PREVIEW, made BEFORE the post and confirmed AFTER it: the conflicting change")
    code, out = r.tool("confirm", *request("plain-comment"), "--fingerprint", second, "--confirmed-by", "the participant")
    r.check(code == 1 and "THE ISSUE'S COMMENTS HAVE CHANGED SINCE THE PREVIEW" in out and "THE COMMENT ASKED FOR IS THERE NOW, so it is not posted" in out,
            "exit code 1: the issue's comments are not what that preview saw, and the comment asked for is there now (criterion 8)")
    now = r.held()
    r.check(now[0] == after_first[0] and len(now[2]) == 1 and sum(1 for _, text, _ in now[1][("sandbox", 7)] if text == PLAIN) == 1,
            "the made-up GitHub's own state file is exactly what it was: one POST in all, and the comment is on the issue once")

    r.part("4. THE SAME COMMENT, TYPED ANOTHER WAY, is found too")
    code, out = r.tool("preview", *request("already-posted"))
    r.check(code == 0 and out.startswith("NOTHING TO POST.") and "as comment id 70002." in out and fingerprint_in(out) is None,
            "exit code 0, NOTHING TO POST: 'layout  AGREED with the team' is the comment the token's account posted before this record began, typed in other capitals and spacing")
    r.unchanged(after_first, "after the preview")

    r.part("5. WOULD THE MADE-UP GITHUB ITSELF HAVE REFUSED THE SAME COMMENT TWICE? It is posted twice directly, without the tool")
    sys.path.insert(0, os.path.join(PARTICIPANT, SKILL))
    import fake_github
    throwaway = fake_github.FakeGitHub()
    answers = [throwaway.post(POST_7, None, {"body": PLAIN})[0] for _ in range(2)]
    twice = sum(1 for row in throwaway.comments if row["body"] == PLAIN)
    r.say("  This script sent the same POST twice to a made-up GitHub of its own, through the same door the tool uses. It answered: %s. It now holds that text %d times." % (" and ".join(str(a) for a in answers), twice))
    r.check(answers == [201, 201] and twice == 2, "no: the made-up GitHub accepted both and stored it twice. GitHub's documentation gives no rule against a second comment with the same text; this script did not try a real GitHub. Only the tool stood in the way in parts 1 to 3")

    r.part("6. What the made-up GitHub holds at the end")
    r.fake("show")
    r.say("")
    r.say("THE LIMIT (criterion 8). GitHub does not refuse a second comment with the same text, and its request to post one has no 'only if there is")
    r.say("none like it' condition. The tool reads the issue's comments just before the write. Between that read and the write there is a moment in")
    r.say("which another run could post the same comment; two would then be there. A person would notice in the output: after the write the tool")
    r.say("counts the new comments and reports more than one as something a person must look at. They would also see two on the issue, and everyone")
    r.say("subscribed would get two emails. One run at a time may confirm a request in one state folder on one computer; nothing stops a run on")
    r.say("another computer. That is this script's statement of the limit, not something it tested.")
    return r.close()


def main():
    good = [comment_check(), preview(), confirmation(), rerun()]
    return 0 if all(good) else 1


if __name__ == "__main__":
    sys.exit(main())
