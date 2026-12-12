#!/usr/bin/env python3
"""The run against the REAL GitHub sandbox repository, for the quest github-reconciliation-report. A PERSON runs this,
in their own terminal, with GITHUB_TOKEN set there. The AI assistant does not run it.

    python3 -B live_run.py

IT ONLY READS GITHUB. Nothing in it, or in the program it runs, can comment on, label, close, move or change anything.

    1  report                     the 11 items of participant/context/github/reconciliation/work-sandbox.json are
                                  reconciled against the sandbox. Saved, with numbers and no titles, as
                                  report-sandbox.md beside it, with its fetch log and its history
    2  report again               the same work, rules and time of asking. GitHub is asked again. The three files
                                  must be the same, byte for byte
    3  a work file with one       must be refused, must write nothing, and must say that no request was sent
       identifier twice

The time of asking is this computer's clock when the script starts, in UTC, and both reports are given the same one.

The work file was written by the assistant from what earlier quests' records say the sandbox holds. THE STATES
EXPECTED are written by hand below. If the sandbox has changed since, a step is reported as NOT AS EXPECTED, and
that is a thing for a person to look at, not a fault to hide. The work file's times of last check are fixed, so
run later than 2026-12-15 the three "mapped" items would be stale.

NOT SHOWN HERE: an issue that was transferred. The sandbox has none, and making one would change GitHub.

Then you are asked two things only you can see in your browser. Your answers are saved with the record.

Each step's output is saved under logs/ as live-NN-*.txt. When the steps are done this script searches every file
it saved for the token and for the repository owner's name, and says what it found. The tool keeps no title and no
text of any issue, so there is none to search for.

The repository's owner is read from local-data/github-add-comment/allowlist.json, made for an earlier quest. It is
given to no command line and is written into no saved file.

--rehearse runs the same steps against the made-up GitHub in a temporary folder, saving nothing in the repository.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)
PARTICIPANT = os.path.abspath(os.path.join(ATTEMPT, "..", "..", ".."))
REPO = os.path.dirname(PARTICIPANT)
SKILL = os.path.join(PARTICIPANT, "skills", "github-reconciliation-report")
CONTEXT = os.path.join(PARTICIPANT, "context", "github", "reconciliation")
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
STATES = ("unmapped", "failed to fetch", "missing", "moved", "closed", "stale", "mapped")

# WRITTEN BY HAND, from what earlier quests' records say about the sandbox: issues 1, 4, 5 and 6 open, issue 2
# closed, pull requests 7 (closed, not merged) and 8 (merged), no number 9999.
EXPECTED_SANDBOX = {"S-01": "mapped", "S-02": "mapped", "S-03": "stale", "S-04": "stale", "S-05": "closed", "S-06": "closed", "S-07": "closed",
                    "S-08": "missing", "S-09": "unmapped", "S-10": "failed to fetch", "S-11": "mapped"}
EXPECTED_REHEARSAL = {"unmapped": 3, "failed to fetch": 6, "missing": 2, "moved": 3, "closed": 2, "stale": 2, "mapped": 6}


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


def states_in(report):
    found, under = {}, None
    for line in report.splitlines():
        head = re.fullmatch(r"### (.+): [0-9]+", line)
        if line.startswith("## "):
            under = "mapped" if line.startswith("## 3. Mapped items") else None
        if head:
            under = head.group(1).lower()
        row = re.match(r"\| ([A-Za-z0-9._-]+) \| `\[owner\]/", line)
        item = re.fullmatch(r"- \*\*([A-Za-z0-9._-]+)\*\*.*", line)
        if under == "mapped" and row:
            found.setdefault(row.group(1), []).append("mapped")
        if under not in (None, "mapped") and item:
            found.setdefault(item.group(1), []).append(under)
    return found


class Sequence:
    def __init__(self, rehearse):
        self.rehearse, self.steps, self.problems = rehearse, [], []
        if rehearse:
            self.work = tempfile.mkdtemp(prefix="reconcile-rehearsal-")
            self.logs, self.private, self.saved = os.path.join(self.work, "logs"), os.path.join(self.work, "local-data"), os.path.join(self.work, "saved")
            state = os.path.join(self.work, "made-up-github")
            subprocess.run([sys.executable, "-B", os.path.join(SKILL, "fake_github.py"), "fixture", "--state", state, "--out-dir", self.saved], stdout=subprocess.DEVNULL, check=True)
            self.source = ["--source", "fake", "--state", state]
            self.work_file, self.allow, self.as_of = os.path.join(self.saved, "work-demo.json"), os.path.join(self.saved, "allowlist-demo.json"), "2026-12-01T12:00:00Z"
        else:
            self.work = None
            self.logs, self.private, self.saved = os.path.join(ATTEMPT, "logs"), os.path.join(REPO, "local-data", "github-reconciliation-report"), CONTEXT
            self.source = ["--source", "live"]
            self.work_file, self.allow = os.path.join(CONTEXT, "work-sandbox.json"), os.path.join(REPO, "local-data", "github-add-comment", "allowlist.json")
            self.as_of = datetime.datetime.now(datetime.timezone.utc).strftime(TIME_FORMAT)
        self.rules = os.path.join(SKILL, "fixtures", "rules.json")
        self.report_md = os.path.join(self.saved, "report-sandbox.md")
        self.three = [self.report_md, self.report_md[:-3] + ".log.md", self.report_md[:-3] + ".history.json"]

    def log(self, number, name):
        return os.path.join(self.logs, "live-%02d-%s.txt" % (number, name))

    def step(self, number, name, argv, expect, begins, quiet=False):
        """Run one command. It passes only if it ends with the status expected and a line of its output begins as expected."""
        command = [sys.executable, "-B", os.path.join(SKILL, "reconcile.py")] + argv
        print()
        print("=" * 100)
        print("STEP %d: %s" % (number, name.replace("-", " ")))
        print("=" * 100)
        started = datetime.datetime.now(datetime.timezone.utc).strftime(TIME_FORMAT)
        done = subprocess.run(command, stdout=subprocess.PIPE, text=True)          # the error output goes to the screen and is not saved
        said = done.stdout
        with open(self.log(number, name), "w", encoding="utf-8") as f:
            f.write(said if said.strip() else "(this step printed nothing)\n")
        print(said if not quiet else "(its output is saved; it ended with status %d)" % done.returncode)
        ok = done.returncode == expect and any(line.startswith(begins) for line in said.splitlines())
        self.steps.append((number, name, done.returncode, expect, begins, ok, started))
        if not ok:
            self.problems.append("step %d (%s) ended with status %d, expected %d and a line beginning \"%s\"" % (number, name, done.returncode, expect, begins))
        return ok, said


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rehearse", action="store_true")
    args = parser.parse_args()
    seq = Sequence(args.rehearse)
    print("THE REAL RUN for github-reconciliation-report. It only reads GitHub." if not args.rehearse
          else "REHEARSAL against the made-up GitHub. Nothing real is contacted and nothing is saved in the repository.")
    if not args.rehearse:
        if not os.environ.get("GITHUB_TOKEN"):
            print("STOPPED before anything: GITHUB_TOKEN is not set in this terminal. Set it here, yourself, and run this again.")
            return 1
        for path in (os.path.join("local-data", "github-reconciliation-report", "x"), os.path.join("local-data", "github-add-comment", "allowlist.json")):
            if subprocess.run(["git", "-C", REPO, "check-ignore", "-q", path]).returncode != 0:
                print("STOPPED before anything: Git does not ignore %s, which holds the owner's name or an earlier run." % path)
                return 1
    for path in (seq.work_file, seq.allow, seq.rules):
        if not os.path.exists(path):
            print("STOPPED before anything: the file %s is not there." % os.path.relpath(path, REPO))
            return 1
    for folder in (seq.logs, seq.private, seq.saved):
        os.makedirs(folder, exist_ok=True)
    earlier = os.path.join(seq.private, "earlier-run")              # an earlier run's own files are kept, out of the hand-in. Only files this script names are moved
    for path in [os.path.join(seq.logs, name) for name in os.listdir(seq.logs) if re.fullmatch(r"live-[0-9]{2}-.*\.txt|live-run-summary\.txt", name)] + seq.three:
        if os.path.exists(path):
            os.makedirs(earlier, exist_ok=True)
            os.replace(path, os.path.join(earlier, os.path.basename(path)))
    notes = []

    def finish(answers=()):
        lines = ["THE REAL RUN, step by step. github-reconciliation-report, attempt github-attempt-018. Written by scripts/live_run.py." if not args.rehearse else "REHEARSAL against the made-up GitHub.",
                 "Work file: %s. Time of asking, given to both reports: %s." % (os.path.basename(seq.work_file), seq.as_of), ""]
        for number, name, code, expect, begins, ok, started in seq.steps:
            lines.append("%-4s step %d  %-36s status %d (expected %d), and a line beginning \"%s\". Started %s" % ("ok" if ok else "FAIL", number, name, code, expect, begins, started))
        lines += [""] + notes + list(answers)
        lines += ["", "sha256 of what ran:", "  reconcile.py       %s" % sha(os.path.join(SKILL, "reconcile.py")), "  %s  %s" % (os.path.basename(seq.work_file), sha(seq.work_file)),
                  "  rules.json         %s" % sha(seq.rules)]
        lines += ["", "THIS RUN: EVERY STEP ENDED AS EXPECTED" if not seq.problems else "THIS RUN: NOT AS EXPECTED: " + "; ".join(seq.problems)]
        with open(os.path.join(seq.logs, "live-run-summary.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        print()
        print(lines[-1])
        print("The record of the steps is logs/live-run-summary.txt." if not args.rehearse else "The rehearsal's folder is %s. It is removed if every step ended as expected." % seq.work)
        return 0 if not seq.problems else 1

    report = ["report"] + seq.source + ["--work", seq.work_file, "--rules", seq.rules, "--allowlist", seq.allow, "--as-of", seq.as_of, "--out", seq.report_md]
    ok, said = seq.step(1, "report", report, 0, "RECONCILED the work file against GitHub")
    if not ok:
        return finish()
    if "Each was built as a GET with no body" not in said or "No redirect was followed" not in said or "PASSED." not in said:
        seq.problems.append("step 1 did not say that each request was built as a GET, that no redirect was followed, or that its check passed")
    first = [sha(path) for path in seq.three]
    text = read(seq.report_md)
    shown = states_in(text)
    items = [row["id"] for row in json.loads(read(seq.work_file))["items"]]
    counts = dict((name, int(n)) for _, name, n in re.findall(r"(?m)^\| ([1-7]) \| ([a-z ]+) \| \*\*([0-9]+)\*\* \|", text))
    notes.append("The saved report's counts, read by this script: %s. Their sum: %d. Items in the work file, counted by this script: %d. The same: %s."
                 % (", ".join("%s %d" % (state, counts.get(state, -1)) for state in STATES), sum(counts.values()), len(items), "yes" if sum(counts.values()) == len(items) else "NO"))
    if sum(counts.values()) != len(items) or sorted(shown) != sorted(items) or any(len(where) != 1 for where in shown.values()):
        seq.problems.append("the report's counts do not sum to the work file's items, or an item is not under exactly one state")
    if args.rehearse:
        as_expected = counts == EXPECTED_REHEARSAL
        notes.append("The counts are the ones written by hand for the made-up fixture: %s." % ("yes" if as_expected else "NO"))
    else:
        differ = sorted(item for item in set(shown) | set(EXPECTED_SANDBOX) if shown.get(item) != [EXPECTED_SANDBOX.get(item)])
        as_expected = not differ
        notes.append("Each item's state is the one written by hand in this script before the run: %s." % ("yes, all %d" % len(items) if as_expected else "NO. These differ: " +
                     ", ".join("%s (expected %s, the report says %s)" % (item, EXPECTED_SANDBOX.get(item), "/".join(shown.get(item, ["nothing"]))) for item in differ)))
    if not as_expected:
        seq.problems.append("the states are not the ones expected. Either the sandbox has changed since the expectation was written, or the tool is wrong. A person should look")

    ok, said = seq.step(2, "report-again", report, 0, "RECONCILED the work file against GitHub", quiet=True)
    if not ok:
        return finish()
    second = [sha(path) for path in seq.three]
    for path, a, b in zip(seq.three, first, second):
        notes.append("Steps 1 and 2 wrote the same %s, byte for byte: %s (sha256 %s)" % (os.path.basename(path), "yes" if a == b else "NO", b))
    if first != second:
        seq.problems.append("reporting twice gave different files")

    made = tempfile.mkdtemp(prefix="gtq-made-")
    try:
        twice = os.path.join(made, "twice.json")
        with open(twice, "w", encoding="utf-8") as f:
            json.dump({"format": "github-local-work/1", "items": [{"id": "T-1"}, {"id": "T-1"}]}, f)
        nowhere = os.path.join(seq.private, "should-not-exist.md")
        ok, said = seq.step(3, "a-work-file-with-one-identifier-twice", ["report"] + seq.source + ["--work", twice, "--rules", seq.rules, "--allowlist", seq.allow, "--as-of", seq.as_of, "--out", nowhere],
                            1, "REFUSED: the identifier T-1 is in the work file twice")
        if os.path.exists(nowhere) or "Requests sent to GitHub before this refusal: 0." not in said:
            seq.problems.append("a work file with an identifier twice wrote a report, or did not say that no request had been sent")
    finally:
        shutil.rmtree(made, ignore_errors=True)

    # ------------------------------------------------------------ what was saved is searched
    saved = [os.path.join(seq.logs, name) for name in sorted(os.listdir(seq.logs)) if re.fullmatch(r"live-[0-9]{2}-.*\.txt", name)] + seq.three
    env_value = "" if args.rehearse else os.environ.get("GITHUB_TOKEN", "")          # held only to search the saved files for it
    files_holding_it = [os.path.basename(p) for p in saved if env_value and env_value in read(p)]
    try:
        owners = sorted(set(row.split("/", 1)[0] for row in json.loads(read(seq.allow))["sandbox_repositories"]))
    except (OSError, ValueError, KeyError, AttributeError, TypeError):
        owners = []
    with_owner = [os.path.basename(p) for p in saved if any(re.search(r"(?i)(?<![A-Za-z0-9-])%s(?![A-Za-z0-9-])" % re.escape(o), read(p)) for o in owners)]
    notes.append("The %d files saved by this run (the three step outputs, the report, its log and its history) were searched." % len(saved))
    notes.append("For the token: %s." % ("found in none" if not files_holding_it else "FOUND IN " + ", ".join(files_holding_it)) if not args.rehearse else "(A rehearsal has no token to search for.)")
    notes.append("For the repository owner's name, as a whole word, as the allowlist gives it: %s." % ("found in none" if not with_owner else "FOUND IN " + ", ".join(with_owner)))
    notes.append("The tool keeps no title and no text of an issue, so there is none to search for. The summary itself, which is written last, is not one of the files searched.")
    notes.append("NOT SHOWN by this run: a transferred issue. The sandbox has none, and making one would change GitHub. That case is shown against the made-up GitHub only.")
    if files_holding_it or with_owner:
        seq.problems.append("the token or the owner's name is in a saved file")
    if args.rehearse:
        code = finish()
        if code == 0:
            shutil.rmtree(seq.work, True)
        return code

    # ------------------------------------------------------------ the two things only the person can see
    still_open = sorted(set(int(n) for item, where in shown.items() if where[0] in ("mapped", "stale") for n in re.findall(r"(?m)^(?:\| %s \| `\[owner\]/[^`]+` \| #|- \*\*%s\*\* · recorded as `\[owner\]/[^`]+` #)([0-9]+)" % (item, item), text)))
    print()
    print("=" * 100)
    print("TWO QUESTIONS. Open the sandbox repository in your browser and click its 'Issues' tab.")
    print("=" * 100)
    count = ask("How many OPEN issues does the tab show? Type the number: ")
    count = count if count.isascii() and count.isdigit() and len(count) <= 5 else "(no number)"
    answers = ["The person counted %s open issue(s) on the sandbox's Issues tab in their browser. The report found %d different open issues among the work file's items (numbers %s): %s."
               % (count, len(still_open), ", ".join(str(n) for n in still_open) or "none", "the same" if count == str(len(still_open)) else "NOT THE SAME"),
               "  (The two can differ honestly: the report covers only the issues the work file points to, and the tab shows every open issue.)"]
    pick = ask("Now click 'Closed' on that tab. Is issue number 2 in the closed list? Type yes or no: ").lower()
    closed_2 = shown.get("S-05") == ["closed"]
    answers.append("Asked whether issue 2 is in the closed list in their browser, the person answered: %s. The report gives the item that points to it (S-05) as: %s."
                   % (pick if pick in ("yes", "no") else "(no clear answer)", "/".join(shown.get("S-05", ["nothing"]))))
    if pick in ("yes", "no") and (pick == "yes") != closed_2:
        seq.problems.append("the person's answer about issue 2 does not agree with the report")
    return finish(answers)


if __name__ == "__main__":
    sys.exit(main())
