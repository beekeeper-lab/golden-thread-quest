#!/usr/bin/env python3
"""The runs against the REAL GitHub, in order, for the quest github-query-issues. A PERSON runs this, in their own
terminal, with GITHUB_TOKEN set there. The AI assistant does not run it.

    python3 live_run.py

EVERY STEP ONLY READS. The one request the tool can build is a search, which changes nothing on GitHub. There is no
fingerprint to type and nothing to confirm.

THE OWNER'S NAME. The repository is written owner/gtq-sandbox, and the owner is your GitHub username. It is not in
any file of the project. The script asks you to type it, and keeps it only in local-data/github-query-issues/,
after asking Git whether it ignores that folder. The tool writes [owner] wherever the name would appear. When the
sequence ends, every file it saved under participant/ is searched for the name, in any capitals.

    list the saved queries                                   no request is sent
    all-issues                                               expected: COMPLETE. Its total is used below
    label-nobody-uses                                        expected: COMPLETE, with zero
    mine-open, by assignee                                   expected: COMPLETE, with whatever number there is
    bugs, by label                                           expected: COMPLETE, with whatever number there is
    changed-since, with a date long ago given here           expected: COMPLETE, the same total as all-issues
    changed-since, with a date far in the future             expected: COMPLETE, with zero. The two together show
                                                             the date doing something on the real GitHub
    sprint-one, by milestone                                 TRIED. Whatever GitHub answers is recorded
    on-the-board, by project number 1                        TRIED. Whatever GitHub answers is recorded
    all-issues again, with a page size a third of the total  expected: COMPLETE, the SAME total, in three pages or more.
                                                             The page size is changed in a copy of the configuration,
                                                             in a temporary folder: no code is changed

The two steps called TRIED do not stop the sequence whatever they end as: your sandbox may have no milestone named
Sprint 1 and no project number 1, and how GitHub's search answers for those is exactly what is not known beforehand.

At the end you are asked one thing only you can see: how many issues the repository's Issues tab shows, open and
closed together. Your number is compared with the total GitHub's search stated. That is the one check in this
sequence that does not come from the tool.

The steps are a few seconds apart, because GitHub allows 30 searches a minute. If GitHub says its rate limit is used
up, the sequence stops; wait a minute and run it again from the start. A sandbox with more than 150 issues stops it too.

Each step's output is saved under logs/ as live-NN-*.txt, and those of an earlier run of this sequence are removed first. Result files go to local-data/github-query-issues/.
--rehearse runs the same sequence against the made-up GitHub in a temporary folder, saving nothing in the repository.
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
SKILL = os.path.join(PARTICIPANT, "skills", "github-query-issues")
TOOL = os.path.join(SKILL, "query.py")
CONFIG = os.path.join(PARTICIPANT, "context", "github", "queries.yaml")
PAUSE_SECONDS = 4          # between steps. GitHub allows 30 searches a minute; this sequence sends about a dozen
TOO_MANY = 150             # issues. A sandbox with more is not what this sequence is for: its steps would use up the searches GitHub allows in a minute
TELLING = ("RESULT:", "REFUSED", "SHORTFALL", "STOPPED", "Total GitHub stated", "Pages answered", "Issues saved", "Saved queries")


class Sequence:
    def __init__(self, rehearse):
        self.rehearse, self.number, self.summary, self.owner = rehearse, 0, [], ""
        if rehearse:
            self.temp = tempfile.mkdtemp(prefix="gtq-rehearsal-")
            self.private, self.logs, self.source = os.path.join(self.temp, "private"), os.path.join(self.temp, "logs"), "fake"
            os.makedirs(self.logs)
        else:
            self.private, self.logs, self.source = os.path.join(REPO, "local-data", "github-query-issues"), os.path.join(ATTEMPT, "logs"), "live"
        self.repository = os.path.join(self.private, "repository.json")

    def ask(self, prompt):
        try:
            return input(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            print("")
            return ""

    def step(self, name, what, arguments, expect=None, words=None, config=CONFIG, show=False):
        """Runs one command and saves its output. With `expect`, stops the sequence if it did not end as expected."""
        self.number += 1
        if self.number > 2 and not self.rehearse:
            time.sleep(PAUSE_SECONDS)
        log = os.path.join(self.logs, "live-%02d-%s.txt" % (self.number, name))
        args = [sys.executable, "-B", TOOL] + arguments + ["--config", config] if arguments[0] == "list" else \
            [sys.executable, "-B", TOOL, "run", "--config", config, "--repository-file", self.repository, "--source", self.source,
             "--out", os.path.join(self.private, "results", name + ".json"), "--work", os.path.join(self.private, "work"), "--log", log] + arguments
        if self.rehearse and arguments[0] != "list":
            args += ["--fixture", os.path.join(SKILL, "fixtures", "issues.json")]
        done = subprocess.run(args, capture_output=True, text=True, stdin=None)
        if arguments[0] == "list":              # `list` has no --log of its own: its output is saved here
            with open(log, "w", encoding="utf-8") as f:
                f.write(done.stdout)
        shown = " ".join(a if " " not in a else '"%s"' % a for a in ["python3", "-B"] + args[2:])
        for path, word in ((os.path.dirname(config) if config != CONFIG else None, "$MADE"), (self.private, "$PRIVATE"), (PARTICIPANT + os.sep, ""), (REPO + os.sep, "../")):
            shown = shown.replace(path, word) if path else shown
        if self.rehearse:
            shown = shown.replace(self.temp, "$TEMP")
        self.summary += ["", "Step %d. %s" % (self.number, what), "  $ %s" % shown,
                         "  at %s. Exit status: %d.%s" % (datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"), done.returncode,
                                                         " Expected: %d, and a line beginning: %s" % (expect, words) if expect is not None else " TRIED: no outcome was expected of this step.")]
        print("\n--- step %d: %s" % (self.number, what))
        if show:
            print(done.stdout)
        else:
            for line in done.stdout.split("\n"):
                if line.startswith(TELLING):
                    print("    " + line[:240])
        print("    exit status %d. Saved as logs/%s" % (done.returncode, os.path.basename(log)))
        if done.stderr.strip():
            print("    THE STEP ALSO WROTE %d LINES TO ITS ERROR OUTPUT. They are shown here and are not saved:" % len(done.stderr.strip().split("\n")))
            print("\n".join("      " + line for line in done.stderr.strip().split("\n")[-12:]))
            self.summary.append("  The step also wrote %d lines to its error output, which were shown on screen and are not saved." % len(done.stderr.strip().split("\n")))
        result = [line for line in done.stdout.split("\n") if line.startswith(("RESULT:", "REFUSED:"))]
        self.summary.append("  It said: %s" % (result[0][:200] if result else "(no line beginning RESULT or REFUSED)"))
        if expect is not None:
            said = any(line.startswith(words) for line in done.stdout.split("\n"))
            self.summary.append("  As expected: %s" % ("yes" if done.returncode == expect and said else "NO"))
            if done.returncode != expect or not said:
                print("\nSTOPPED: this step was expected to end with status %d and to say: %s" % (expect, words))
                print("It ended with status %d. Nothing more is run. Nothing was changed on GitHub: every step only reads. Tell the assistant what the lines above say." % done.returncode)
                self.stop("STOPPED at step %d. Every step only reads, so nothing was changed on GitHub." % self.number)
                sys.exit(1)
        return done.stdout

    def stop(self, last):
        head = ["The steps of the real run, in order" if not self.rehearse else "A rehearsal against the made-up GitHub",
                "github-query-issues, attempt github-attempt-012. Written by scripts/live_run.py as it ran. The output of each step is in its own file, logs/live-NN-*.txt.",
                "$PRIVATE is local-data/github-query-issues, which Git ignores: the repository file, which holds the owner's name, and the result files are there.",
                "$MADE is a temporary folder for a changed copy of the configuration. No token is in a command: it comes from the environment."]
        with open(os.path.join(self.logs, "live-run-summary.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(head + self.summary + ["", last]) + "\n")

    def total_in(self, text):
        found = re.findall(r"(?m)^Total GitHub stated: ([0-9]+)$", text)
        return int(found[0]) if len(found) == 1 else None

    def main(self):
        with open(TOOL, "rb") as f:
            self.summary += ["", "The tool that was run: skills/github-query-issues/query.py, sha256 %s." % hashlib.sha256(f.read()).hexdigest()]
        with open(CONFIG, "rb") as f:
            self.summary += ["The configuration: context/github/queries.yaml, sha256 %s." % hashlib.sha256(f.read()).hexdigest()]
        if self.rehearse:
            owner = "acme-made-up"
            os.makedirs(self.private)
            with open(self.repository, "w", encoding="utf-8") as f:
                json.dump({"repository": "acme-made-up/sandbox"}, f)
        else:
            if not os.environ.get("GITHUB_TOKEN"):
                print("STOPPED: GITHUB_TOKEN is not set in this terminal. Nothing was run. Set it, and run this again.")
                return 1
            ignored = subprocess.run(["git", "-C", REPO, "check-ignore", "-q", os.path.join("local-data", "github-query-issues", "repository.json")]).returncode == 0
            self.summary += ["", "Git was asked whether it ignores local-data/github-query-issues/repository.json, where the owner's name is kept. Its answer: %s" % ("yes, ignored" if ignored else "NO")]
            if not ignored:
                print("STOPPED: Git does not say that it ignores local-data/github-query-issues/. Your username would be kept in a folder that could be committed. Nothing was run. Tell the assistant.")
                return 1
            print("The sandbox repository is written OWNER/gtq-sandbox. OWNER is your GitHub username.")
            print("It is kept only in local-data/github-query-issues/, which Git ignores. It is not saved in any record.")
            owner = self.ask("Type your GitHub username and press Return: ")
            if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", owner):
                print("\nSTOPPED: that is not a GitHub username (letters, digits and dashes). Nothing was run. Run the sequence again.")
                return 1
            os.makedirs(self.private, exist_ok=True)
            with open(self.repository, "w", encoding="utf-8") as f:
                json.dump({"repository": "%s/gtq-sandbox" % owner}, f)
            self.summary += ["The person at the terminal was asked for the owner's name of the sandbox repository. It was typed, and is not recorded here."]
        self.owner = owner
        for name in os.listdir(self.logs):          # records of an earlier run of this sequence are not left beside this run's
            if re.fullmatch(r"live-[0-9]{2}-[a-z-]+\.txt|live-run-summary\.txt", name):
                os.remove(os.path.join(self.logs, name))
        self.step("list", "list the saved queries. No request is sent", ["list"], expect=0, words="Saved queries in the configuration:", show=True)
        text = self.step("all-issues", "all-issues: every issue of the repository. Expected: complete", ["--query", "all-issues"], expect=0, words="RESULT: COMPLETE.", show=True)
        total = self.total_in(text)
        if total is None:
            print("\nSTOPPED: the run did not state a total. Tell the assistant.")
            self.stop("STOPPED: all-issues stated no total.")
            return 1
        if total > TOO_MANY:
            print("\nSTOPPED: the repository has %d issues. This sequence is for a small sandbox: with more than %d its steps would use up the searches GitHub allows in a minute. Tell the assistant." % (total, TOO_MANY))
            self.stop("STOPPED: the repository has more issues than this sequence is for. Every step only reads.")
            return 1
        self.step("zero", "label-nobody-uses: a label nobody uses. Expected: complete, with zero", ["--query", "label-nobody-uses"], expect=0, words="RESULT: COMPLETE. The query matches nothing: GitHub stated 0 and 0 issues were saved.")
        self.step("assignee", "mine-open: by assignee, the token's own account. Expected: complete", ["--query", "mine-open"], expect=0, words="RESULT: COMPLETE.")
        self.step("label", "bugs: by label. Expected: complete", ["--query", "bugs"], expect=0, words="RESULT: COMPLETE.")
        text = self.step("date-long-ago", "changed-since, with the date 1 January 2000 given here. Expected: complete, with every issue", ["--query", "changed-since", "--set", "since=2000-01-01"], expect=0, words="RESULT: COMPLETE.")
        every = self.total_in(text) == total
        self.summary.append("  Its total is %s, and all-issues stated %d. The same: %s" % (self.total_in(text), total, "yes" if every else "NO"))
        if not every:
            print("\nSTOPPED: every issue was updated after the year 2000, and this query did not state the total that all-issues stated. Tell the assistant.")
            self.stop("STOPPED: the date query with a date long ago did not agree with all-issues.")
            return 1
        self.step("date-far-ahead", "changed-since, with the date 1 January 2099 given here. Expected: complete, with zero", ["--query", "changed-since", "--set", "since=2099-01-01"], expect=0,
                  words="RESULT: COMPLETE. The query matches nothing: GitHub stated 0 and 0 issues were saved.")
        self.step("milestone", "sprint-one: by milestone. TRIED: the sandbox may have no such milestone", ["--query", "sprint-one"])
        self.step("project", "on-the-board: by project number 1. TRIED: the owner may have no such project, and how GitHub's search answers then is not known beforehand", ["--query", "on-the-board"])
        if total >= 3:
            size = max(1, total // 3)
            made = tempfile.mkdtemp(prefix="gtq-made-")
            try:
                with open(CONFIG, encoding="utf-8") as f:
                    original = f.read()
                if original.count("\npage_size: 30\n") != 1:
                    print("\nSTOPPED: the configuration's page size is not where this script expects it. Tell the assistant.")
                    self.stop("STOPPED: the page size could not be changed in a copy of the configuration.")
                    return 1
                changed = os.path.join(made, "queries.yaml")
                with open(changed, "w", encoding="utf-8") as f:
                    f.write(original.replace("\npage_size: 30\n", "\npage_size: %d\n" % size))
                self.summary += ["", "A copy of the configuration was made in $MADE with one change, page_size: %d in place of 30, so that the %d issues span three pages or more. No code was changed." % (size, total)]
                text = self.step("several-pages", "all-issues again, page size %d, from a changed copy of the configuration. Expected: complete, the same total, in three pages or more" % size,
                                 ["--query", "all-issues"], expect=0, words="RESULT: COMPLETE.", config=changed, show=True)
            finally:
                shutil.rmtree(made, ignore_errors=True)
            pages = re.findall(r"(?m)^Pages answered:      ([0-9]+)", text)
            same = self.total_in(text) == total and len(pages) == 1 and int(pages[0]) >= 3
            self.summary.append("  The total stated is %s, as in step 2 (%d), and the pages answered are %s, three or more: %s" % (self.total_in(text), total, ", ".join(pages) or "not found", "yes" if same else "NO"))
            print("    The same total as before, in three pages or more: %s" % ("yes" if same else "NO"))
            if not same:
                print("\nSTOPPED: the second run of all-issues did not state the same total in three pages or more. An issue may have been opened in between. Tell the assistant.")
                self.stop("STOPPED: the run with a smaller page size did not agree with the first.")
                return 1
        else:
            self.summary += ["", "A run over three pages was NOT made: the repository has %d issues, and three pages need at least three." % total]
            print("\n--- (a run over three pages is not made: the repository has fewer than three issues)")
        print("\nONE THING ONLY YOU CAN CHECK. Open the sandbox repository on GitHub, in your browser, and click Issues.")
        print("It shows a number beside Open and a number beside Closed. Add the two together. Pull requests are on another tab and do not count.")
        typed = self.ask("How many issues is that, open and closed together? Type the number: ")
        agree = typed.isascii() and typed.isdigit() and int(typed) == total
        self.summary += ["", "The person at the terminal was asked how many issues the repository's Issues tab shows, open and closed together. Answered: %s. The total GitHub's search stated for all-issues: %d. The same: %s"
                         % (typed if typed.isascii() and typed.isdigit() and len(typed) < 7 else "something that is not a number", total, "yes" if agree else "NO")]
        found = self.search_for_owner()
        if not agree or found:
            self.stop("NOT DONE. Every step ended as expected, but %s." % ("the owner's name was found in a saved file" if found else "the number the person read in the browser is not the total the search stated"))
            print("\nNOT DONE. %s Tell the assistant." % ("YOUR USERNAME WAS FOUND IN A SAVED FILE: %s. Do not hand anything in." % ", ".join(found) if found
                                                         else "The search stated %d and you typed %s. That is worth understanding before anything is handed in." % (total, typed or "nothing")))
            return 1
        self.stop("DONE. Every step only read. Every step with an expected ending ended as expected, the person's count in the browser equals the total the search stated, and the owner's name is in no file this sequence saved under participant/.")
        print("\nDONE. Nothing was changed on GitHub. The search's total, %d, is the number you counted. Your username is in no saved file." % total)
        return 0

    def search_for_owner(self):
        """The files this sequence saved under the logs folder, searched for the owner's name WHERE AN OWNER STANDS: before a
        slash and the repository's name, or after `repo:` or `project:`, in any capitals. The bare name is not searched
        for: a username such as `bug` or `sue` is inside ordinary words of every record."""
        owner = re.escape(self.owner)
        where = re.compile(r"(?i)(?:repo:|project:)%s/|(?<![A-Za-z0-9-])%s/(?:gtq-sandbox|sandbox)" % (owner, owner))
        held, places = [], sorted(name for name in os.listdir(self.logs) if name.startswith("live-"))
        for name in places:
            with open(os.path.join(self.logs, name), encoding="utf-8", errors="replace") as f:
                if where.search(f.read()):
                    held.append(name)
        self.summary += ["", "The %d files this sequence saved under logs/ were searched for the owner's name where an owner stands (before the repository's name, or after repo: or project:), in any capitals. Found in: %s"
                         % (len(places), ", ".join(held) or "none")]
        return held


if __name__ == "__main__":
    sequence = Sequence("--rehearse" in sys.argv)
    try:
        sys.exit(sequence.main())
    finally:
        if sequence.rehearse:
            shutil.rmtree(sequence.temp, ignore_errors=True)
