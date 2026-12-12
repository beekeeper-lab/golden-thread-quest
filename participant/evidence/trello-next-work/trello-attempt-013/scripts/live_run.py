#!/usr/bin/env python3
"""The run against the REAL Trello sandbox board, for the quest trello-next-work. A PERSON runs this, in their own
terminal, with TRELLO_API_KEY and TRELLO_API_TOKEN set there. The AI assistant does not run it.

    python3 -B live_run.py

IT ONLY READS TRELLO. Nothing in it, or in the two commands it runs, can move, change or create anything on a board.

    1  copy the board              the sandbox board is read into local-data/trello-next-work/, which Git ignores
    2  rank                        from that local copy and participant/context/trello/next-work/rules-sandbox.json, with
                                   the clock value this script reads once at its start. The cards' titles are shown ON
                                   SCREEN for you. The recommendation is saved, with short links and no titles, as
                                   participant/context/trello/next-work/recommendation-sandbox.md
    3  rank again                  the same copy, rules and clock value. The file must be the same, byte for byte
    4  rank as if a day had gone   the same copy with a clock value 25 hours after it was taken. A MADE-UP clock value,
                                   on your real copy: every card must carry the stale warning. Kept in local-data only
    5  rank with no clock value    must be stopped, with nothing written
    6  copy a board that is not    must be refused, and must say that no request had been sent. That is the tool's own
       on the allowlist            word: nothing outside the tool counts the requests of a real run
    7  copy the board again        its snapshot must be the one of step 1: the board is as it was

The clock value is read once, when the copy of step 1 is done.

Then you are asked two things only you can see: how many cards are on the board in your browser, and whether the
recommended card is the one you would pick. Your answers are saved with the record of the steps.

Each step's output is saved under logs/ as live-NN-*.txt. Titles are shown to you on screen and are NOT in the saved
copies. When the steps are done this script checks that in two ways. It ranks once more from a copy of the local
records with every title emptied, and the recommendation and its log must be the saved ones, byte for byte. And it
searches every file it saved for every title in the local copy, and for the key and the token, and says what it
found. The names of the stages and of the labels that you gave for the rules
file ARE saved. What a step writes to its error output is shown on screen and not saved.

--rehearse runs the same steps against the made-up Trello in a temporary folder, saving nothing in the repository.
"""
import argparse
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)
PARTICIPANT = os.path.abspath(os.path.join(ATTEMPT, "..", "..", ".."))
REPO = os.path.dirname(PARTICIPANT)
SKILL = os.path.join(PARTICIPANT, "skills", "trello-next-work")
CONTEXT = os.path.join(PARTICIPANT, "context", "trello", "next-work")
SANDBOX, MADE_UP, NOT_LISTED = "6afdf376f8b9111df7e27f99", "80b000000000000000000001", "80b0000000000000000000ff"
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def ask(question):
    try:
        return input(question).strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return ""


class Sequence:
    def __init__(self, rehearse):
        self.rehearse = rehearse
        self.steps, self.problems = [], []
        if rehearse:
            self.work = tempfile.mkdtemp(prefix="next-work-rehearsal-")
            self.logs, self.private, self.saved_md = os.path.join(self.work, "logs"), os.path.join(self.work, "local-data"), os.path.join(self.work, "recommendation-sandbox.md")
            self.source = ["--source", "fake", "--state", os.path.join(self.work, "made-up-trello")]
            self.board, self.rules, self.rules_other = MADE_UP, os.path.join(CONTEXT, "rules-demo.json"), os.path.join(CONTEXT, "rules-demo-labels-first.json")
        else:
            self.work = None
            self.logs, self.private, self.saved_md = os.path.join(ATTEMPT, "logs"), os.path.join(REPO, "local-data", "trello-next-work"), os.path.join(CONTEXT, "recommendation-sandbox.md")
            self.source = ["--source", "live"]
            self.board, self.rules, self.rules_other = SANDBOX, os.path.join(CONTEXT, "rules-sandbox.json"), os.path.join(CONTEXT, "rules-sandbox-labels-first.json")
        self.allow = os.path.join(CONTEXT, "allowlist.json")
        self.records = os.path.join(self.private, "records-sandbox.json")

    def log(self, number, name):
        return os.path.join(self.logs, "live-%02d-%s.txt" % (number, name))

    def step(self, number, name, tool, argv, expect, begins, quiet=False):
        """Run one command. It passes only if it ends with the status expected and a line of its output begins as expected."""
        log = self.log(number, name)
        command = [sys.executable, "-B", os.path.join(SKILL, tool)] + argv + ["--log", log]
        print()
        print("=" * 100)
        print("STEP %d: %s" % (number, name.replace("-", " ")))
        print("=" * 100)
        started = datetime.datetime.now(datetime.timezone.utc).strftime(TIME_FORMAT)
        sys.stdout.flush()
        done = subprocess.run(command, stdout=subprocess.PIPE if quiet else None, text=True)          # the error output goes to the screen and is not saved
        said = read(log) if os.path.exists(log) else ""
        ok = done.returncode == expect and any(line.startswith(begins) for line in said.splitlines())
        if quiet:
            print("(its output is long and is saved; it ended with status %d)" % done.returncode)
        self.steps.append((number, name, tool, done.returncode, expect, begins, ok, started))
        if not ok:
            self.problems.append("step %d (%s) ended with status %d, expected %d and a line beginning \"%s\"" % (number, name, done.returncode, expect, begins))
        return ok, said


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rehearse", action="store_true")
    args = parser.parse_args()
    seq = Sequence(args.rehearse)
    print("THE REAL RUN for trello-next-work. It only reads Trello." if not args.rehearse else "REHEARSAL against the made-up Trello. Nothing real is contacted and nothing is saved in the repository.")
    if not args.rehearse:
        missing = [name for name in ("TRELLO_API_KEY", "TRELLO_API_TOKEN") if not os.environ.get(name)]
        if missing:
            print("STOPPED before anything: %s is not set in this terminal. Set it here, yourself, and run this again." % " and ".join(missing))
            return 1
        ignored = subprocess.run(["git", "-C", REPO, "check-ignore", "-q", os.path.join("local-data", "trello-next-work", "x")]).returncode == 0
        if not ignored:
            print("STOPPED before anything: Git does not ignore local-data/, where the local copy with the cards' titles would go.")
            return 1
    for path in (seq.rules, seq.rules_other, seq.allow):
        if not os.path.exists(path):
            print("STOPPED before anything: the file %s is not there." % os.path.relpath(path, REPO))
            return 1
    os.makedirs(seq.logs, exist_ok=True)
    os.makedirs(seq.private, exist_ok=True)
    earlier = os.path.join(seq.private, "earlier-run")              # an earlier run's records are not mixed with this one's, and are kept, out of the hand-in
    for path in [os.path.join(seq.logs, name) for name in os.listdir(seq.logs) if name.startswith("live-") and name.endswith(".txt")] + [seq.saved_md]:
        if os.path.exists(path):
            os.makedirs(earlier, exist_ok=True)
            os.replace(path, os.path.join(earlier, os.path.basename(path)))
    clock = "(not read: the run stopped before the copy was made)"
    notes = []

    def finish(answers=()):
        lines = ["THE REAL RUN, step by step. trello-next-work, attempt trello-attempt-013. Written by scripts/live_run.py." if not args.rehearse else "REHEARSAL against the made-up Trello.",
                 "Board: %s. Clock value read once, by this computer's clock, when the copy of step 1 was done: %s." % (seq.board, clock), ""]
        for number, name, tool, code, expect, begins, ok, started in seq.steps:
            lines.append("%-4s step %d  %-28s %-8s status %d (expected %d), and a line beginning \"%s\". Started %s" % ("ok" if ok else "FAIL", number, name, tool, code, expect, begins, started))
        lines += [""] + notes + list(answers)
        lines += ["", "sha256 of the tools that ran:", "  sync.py  %s" % sha(os.path.join(SKILL, "sync.py")), "  rank.py  %s" % sha(os.path.join(SKILL, "rank.py")),
                  "  %s  %s" % (os.path.basename(seq.rules), sha(seq.rules)), "  %s  %s" % (os.path.basename(seq.rules_other), sha(seq.rules_other))]
        lines += ["", "THIS RUN: EVERY STEP ENDED AS EXPECTED" if not seq.problems else "THIS RUN: NOT AS EXPECTED: " + "; ".join(seq.problems)]
        with open(os.path.join(seq.logs, "live-run-summary.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        print()
        print("\n".join(lines[-1:]))
        print("The record of the steps is logs/live-run-summary.txt." if not args.rehearse else "The rehearsal's folder is %s. It is removed if every step ended as expected." % seq.work)
        return 0 if not seq.problems else 1

    copy = ["copy"] + seq.source + ["--board", seq.board, "--allowlist", seq.allow]
    rank = ["rank", "--records", seq.records, "--rules", seq.rules]

    ok, said = seq.step(1, "copy-the-board", "sync.py", copy + ["--out", seq.records], 0, "COPIED from Trello")
    if not ok:
        return finish()
    first = json.loads(read(seq.records))
    # The clock value is read AFTER the copy, and is never earlier than the copy's own time.
    clock = max(datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0, tzinfo=None), datetime.datetime.strptime(first["copied_at"], TIME_FORMAT)).strftime(TIME_FORMAT)
    open_lists = set(row["id"] for row in first["lists"] if not row["closed"])
    cards = len(first["cards"])
    on_the_board = sum(1 for c in first["cards"] if not c["closed"] and c["list_id"] in open_lists)          # what a person sees: open cards in open lists
    if "Every one was a GET with no body" not in said or "The two are the same" not in said:
        seq.problems.append("step 1 did not say that every request was a GET, or its two listings of the board differed")

    ok, said = seq.step(2, "rank", "rank.py", rank + ["--now", clock, "--out", seq.saved_md, "--also-rules", seq.rules_other, "--show-titles"], 0, "RANKED from the local copy")
    if not ok:
        return finish()
    again = os.path.join(seq.private, "recommendation-again.md")
    ok, said = seq.step(3, "rank-again", "rank.py", rank + ["--now", clock, "--out", again, "--also-rules", seq.rules_other], 0, "RANKED from the local copy", quiet=True)
    if not ok:
        return finish()
    same = sha(again) == sha(seq.saved_md)
    notes.append("Steps 2 and 3 wrote the same file, byte for byte: %s (sha256 %s)" % ("yes" if same else "NO", sha(seq.saved_md)))
    if not same:
        seq.problems.append("ranking twice gave two different files")

    later = (datetime.datetime.strptime(first["copied_at"], TIME_FORMAT) + datetime.timedelta(hours=25)).strftime(TIME_FORMAT)
    stale = os.path.join(seq.private, "recommendation-as-if-stale.md")
    ok, said = seq.step(4, "rank-as-if-a-day-had-gone", "rank.py", rank + ["--now", later, "--out", stale], 0, "WARNING: THE LOCAL COPY IS STALE", quiet=True)
    if not ok:
        return finish()
    text = read(stale)
    warned = text.count("- WARNING: STALE COPY") + text.count(". WARNING: STALE COPY")
    notes.append("Step 4, with a MADE-UP clock value 25 hours after the copy (%s): %d cards carry the stale warning, and the local copy holds %d cards." % (later, warned, cards))
    notes.append("The recommendation of step 2 has the word STALE in it: %s." % ("no" if "STALE" not in read(seq.saved_md) else "YES"))
    if warned != cards or "STALE" in read(seq.saved_md):
        seq.problems.append("the stale warning was not on every card, or was on the fresh recommendation")

    nowhere = os.path.join(seq.private, "should-not-exist.md")
    ok, said = seq.step(5, "rank-with-no-clock-value", "rank.py", rank + ["--out", nowhere], 2, "STOPPED: --now is the clock value")
    if os.path.exists(nowhere):
        seq.problems.append("a ranking with no clock value wrote a file")
    nowhere = os.path.join(seq.private, "should-not-exist.json")
    ok, said = seq.step(6, "copy-a-board-not-on-the-allowlist", "sync.py", ["copy"] + seq.source + ["--board", NOT_LISTED, "--allowlist", seq.allow, "--out", nowhere], 1, "REFUSED: the board is not on the allowlist")
    if os.path.exists(nowhere) or "Requests sent to Trello before this refusal: 0." not in said:
        seq.problems.append("a copy of a board that is not on the allowlist wrote a file, or did not say that no request had been sent")

    second_path = os.path.join(seq.private, "records-sandbox-again.json")
    ok, said = seq.step(7, "copy-the-board-again", "sync.py", copy + ["--out", second_path], 0, "COPIED from Trello", quiet=True)
    if not ok:
        return finish()
    second = json.loads(read(second_path))
    if "Every one was a GET with no body" not in said or "The two are the same" not in said:
        seq.problems.append("step 7 did not say that every request was a GET, or its two listings of the board differed")
    unchanged = second["snapshot"] == first["snapshot"]
    notes.append("Snapshot of the board at step 1: %s. At step 7: %s. The same: %s." % (first["snapshot"], second["snapshot"], "yes" if unchanged else "NO"))
    if not unchanged:
        notes.append("  The board changed between step 1 and step 7. These steps send only reads, so it was not them: someone, or something else, changed it.")
        seq.problems.append("the board's snapshot at the end is not the one at the start")

    # ------------------------------------------------------------ what was saved is searched
    saved = [os.path.join(seq.logs, name) for name in sorted(os.listdir(seq.logs)) if name.startswith("live-")] + [seq.saved_md]
    # 1. The exact check: the same ranking from a copy with every title emptied must give the same recommendation, byte for byte.
    blank = dict(first, cards=[dict(c, title="") for c in first["cards"]])
    blank_records, blank_md, blank_log = (os.path.join(seq.private, name) for name in ("records-no-titles.json", "recommendation-no-titles.md", "rank-no-titles.txt"))
    with open(blank_records, "w", encoding="utf-8") as f:
        json.dump(blank, f)
    subprocess.run([sys.executable, "-B", os.path.join(SKILL, "rank.py"), "rank", "--records", blank_records, "--rules", seq.rules, "--now", clock, "--out", blank_md,
                    "--also-rules", seq.rules_other, "--log", blank_log], stdout=subprocess.DEVNULL)
    no_title_in_md = os.path.exists(blank_md) and sha(blank_md) == sha(seq.saved_md)
    strip = lambda path: [l for l in read(path).splitlines() if not l.startswith("sha256 of the records file")] if os.path.exists(path) else None  # noqa: E731
    no_title_in_log = strip(blank_log) is not None and strip(blank_log) == strip(seq.log(2, "rank")) == strip(seq.log(3, "rank-again"))
    notes.append("Ranked once more from a copy of the local records with every title emptied: the recommendation is the saved one, byte for byte: %s. The saved logs of steps 2 and 3 are that run's log: %s."
                 % ("yes" if no_title_in_md else "NO", "yes" if no_title_in_log else "NO"))
    if not (no_title_in_md and no_title_in_log):
        seq.problems.append("the saved recommendation or its log is not what a copy with no titles gives, so a title is in it or changed it")
    # 2. The search: every saved file, for every title. A title that is also a word the tools themselves write is left out, and counted.
    own_words = read(os.path.join(SKILL, "sync.py")) + read(os.path.join(SKILL, "rank.py")) + read(seq.rules) + read(seq.rules_other)
    all_titles = sorted(set(c["title"] for c in first["cards"] + second["cards"] if len(c["title"]) >= 4))
    titles = [t for t in all_titles if t not in own_words]
    sought = []
    for name in ("TRELLO_API_KEY", "TRELLO_API_TOKEN"):
        sought.append(os.environ.get(name, ""))
    with_title = [os.path.basename(p) for p in saved if any(t in read(p) for t in titles)]
    holding = [os.path.basename(p) for p in saved if any(s and s in read(p) for s in sought)]
    notes.append("The %d files saved by this run were searched for each of %d titles in the local copy: %s. (Titles under 4 characters are not searched for. %d title(s) are also words the tools or the rules files themselves write, and were left out of the search.)"
                 % (len(saved), len(titles), "found in none" if not with_title else "FOUND IN " + ", ".join(with_title), len(all_titles) - len(titles)))
    notes.append("They were searched for the key and the token: %s." % ("found in none" if not holding else "FOUND IN " + ", ".join(holding)) if not args.rehearse
                 else "(A rehearsal has no key or token to search for.)")
    if with_title or holding:
        seq.problems.append("a title or a credential is in a saved file")

    # ------------------------------------------------------------ the two things only the person can see
    print()
    print("=" * 100)
    print("TWO QUESTIONS. Look at the board in your browser.")
    print("=" * 100)
    count = ask("How many cards can you see on the board, in all its lists? (Archived cards and archived lists are not shown, so they are not counted.) Type the number: ")
    count = count if count.isascii() and count.isdigit() and len(count) <= 5 else "(no number)"          # only a number is saved, never what else was typed
    answers = ["The person counted %s card(s) on the board in their browser. The local copy holds %d open cards in open lists (of %d cards in all, with the archived ones): %s."
               % (count, on_the_board, cards, "the same" if count == str(on_the_board) else "NOT THE SAME")]
    if count != str(on_the_board):
        seq.problems.append("the person's count of open cards is not the local copy's")
    line = [l for l in read(seq.log(2, "rank")).splitlines() if l.startswith("Recommendation:")]
    print()
    print(line[0] if line else "Recommendation: (not found)")
    pick = ask("Is that the card you would pick to work on next? Type yes, no or unsure: ").lower()
    answers.append("Asked whether the recommended card is the one they would pick, the person answered: %s. (Any answer is recorded. It does not pass or fail the run.)" % (pick if pick in ("yes", "no", "unsure") else "(no clear answer)"))
    code = finish(answers)
    if args.rehearse and code == 0:
        shutil.rmtree(seq.work, True)
    return code


if __name__ == "__main__":
    sys.exit(main())
