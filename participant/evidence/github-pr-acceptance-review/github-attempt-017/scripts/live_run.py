#!/usr/bin/env python3
"""The run against the REAL GitHub sandbox repository, for the quest github-pr-acceptance-review. A PERSON runs this,
in their own terminal, with GITHUB_TOKEN set there. The AI assistant does not run it.

    python3 -B live_run.py

IT ONLY READS GITHUB, AND IT RUNS NOTHING OF THE PULL REQUEST. Nothing in it, or in the two programs it runs, can
approve, comment on, label, merge or change anything.

    1  copy                       issue 6 and the changed lines of pull request 8 of the sandbox are read into
                                  local-data/github-pr-acceptance-review/, which Git ignores
    2  list the criteria          from that copy and participant/context/github/pr-review/findings-sandbox.json.
                                  Saved, with line numbers and no words, as criteria-sandbox.md beside it. The
                                  criteria ARE THEN SHOWN ON SCREEN WITH THEIR WORDS, for you, and that is not saved
    3  report                     saved, with file names and line numbers and no words, as report-sandbox.md
    4  report again               the same copy and findings. The file must be the same, byte for byte
    5  report from findings that  a copy of the findings, changed by this script to cite line 99 of total.py. Must be
       cite a line that is not    stopped, with nothing written
       changed
    6  copy a repository that is  must be refused, and must say that no request had been sent
       not on the allowlist
    7  copy again                 its snapshot must be the one of step 1: nothing was posted to the issue or the pull
                                  request in between, by this run or by anyone

Then you are asked two things only you can see: how many files the pull request shows as changed in your browser,
and whether the report's status is the one you would give. Your answers are saved with the record of the steps.

Each step's output is saved under logs/ as live-NN-*.txt. When the steps are done this script searches every file
it saved for every line of the issue's text and every changed line of code in the local copy (those of 12
characters or more), for the token, and for the repository owner's name, and says what it found.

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
SKILL = os.path.join(PARTICIPANT, "skills", "github-pr-acceptance-review")
CONTEXT = os.path.join(PARTICIPANT, "context", "github", "pr-review")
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
        self.rehearse, self.steps, self.problems = rehearse, [], []
        if rehearse:
            self.work = tempfile.mkdtemp(prefix="pr-review-rehearsal-")
            self.logs, self.private, self.saved = os.path.join(self.work, "logs"), os.path.join(self.work, "local-data"), os.path.join(self.work, "saved")
            self.source = ["--source", "fake", "--state", os.path.join(self.work, "made-up-github")]
            self.name, self.issue, self.pull, self.allow, self.findings, self.bad = "shop", "12", "14", os.path.join(CONTEXT, "allowlist-demo.json"), os.path.join(CONTEXT, "findings-demo.json"), ("shop/refunds.py", 1)
        else:
            self.work = None
            self.logs, self.private, self.saved = os.path.join(ATTEMPT, "logs"), os.path.join(REPO, "local-data", "github-pr-acceptance-review"), CONTEXT
            self.source = ["--source", "live"]
            self.name, self.issue, self.pull, self.allow, self.findings, self.bad = "gtq-sandbox", "6", "8", os.path.join(REPO, "local-data", "github-add-comment", "allowlist.json"), os.path.join(CONTEXT, "findings-sandbox.json"), ("total.py", 0)
        self.records = os.path.join(self.private, "records-sandbox.json")
        self.criteria_md, self.report_md = os.path.join(self.saved, "criteria-sandbox.md"), os.path.join(self.saved, "report-sandbox.md")

    def log(self, number, name):
        return os.path.join(self.logs, "live-%02d-%s.txt" % (number, name))

    def step(self, number, name, tool, argv, expect, begins, quiet=False):
        """Run one command. It passes only if it ends with the status expected and a line of its output begins as expected."""
        command = [sys.executable, "-B", os.path.join(SKILL, tool)] + argv
        print()
        print("=" * 100)
        print("STEP %d: %s" % (number, name.replace("-", " ")))
        print("=" * 100)
        started = datetime.datetime.now(datetime.timezone.utc).strftime(TIME_FORMAT)
        done = subprocess.run(command, stdout=subprocess.PIPE, text=True)          # the error output goes to the screen and is not saved
        said = done.stdout
        with open(self.log(number, name), "w", encoding="utf-8") as f:
            f.write(said if said.strip() else "(this step printed nothing: what it made is the file it was told to write)\n")
        print(said if not quiet else "(its output is saved; it ended with status %d)" % done.returncode)
        ok = done.returncode == expect and (begins is None or any(line.startswith(begins) for line in said.splitlines()))
        self.steps.append((number, name, tool, done.returncode, expect, begins, ok, started))
        if not ok:
            self.problems.append("step %d (%s) ended with status %d, expected %d%s" % (number, name, done.returncode, expect, " and a line beginning \"%s\"" % begins if begins else ""))
        return ok, said


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rehearse", action="store_true")
    args = parser.parse_args()
    seq = Sequence(args.rehearse)
    print("THE REAL RUN for github-pr-acceptance-review. It only reads GitHub, and runs nothing of the pull request." if not args.rehearse
          else "REHEARSAL against the made-up GitHub. Nothing real is contacted and nothing is saved in the repository.")
    if not args.rehearse:
        if not os.environ.get("GITHUB_TOKEN"):
            print("STOPPED before anything: GITHUB_TOKEN is not set in this terminal. Set it here, yourself, and run this again.")
            return 1
        for path in (os.path.join("local-data", "github-pr-acceptance-review", "x"), os.path.join("local-data", "github-add-comment", "allowlist.json")):
            if subprocess.run(["git", "-C", REPO, "check-ignore", "-q", path]).returncode != 0:
                print("STOPPED before anything: Git does not ignore %s, which holds the issue's text, the code or the owner's name." % path)
                return 1
    for path in (seq.findings, seq.allow):
        if not os.path.exists(path):
            print("STOPPED before anything: the file %s is not there." % os.path.relpath(path, REPO))
            return 1
    for folder in (seq.logs, seq.private, seq.saved):
        os.makedirs(folder, exist_ok=True)
    earlier = os.path.join(seq.private, "earlier-run")              # an earlier run's own files are kept, out of the hand-in. Only files this script names are moved
    for path in [os.path.join(seq.logs, name) for name in os.listdir(seq.logs) if re.fullmatch(r"live-[0-9]{2}-.*\.txt|live-run-summary\.txt", name)] + [seq.criteria_md, seq.report_md]:
        if os.path.exists(path):
            os.makedirs(earlier, exist_ok=True)
            os.replace(path, os.path.join(earlier, os.path.basename(path)))
    notes = []

    def finish(answers=()):
        lines = ["THE REAL RUN, step by step. github-pr-acceptance-review, attempt github-attempt-017. Written by scripts/live_run.py." if not args.rehearse else "REHEARSAL against the made-up GitHub.",
                 "Repository: [owner]/%s. Issue %s, pull request %s." % (seq.name, seq.issue, seq.pull), ""]
        for number, name, tool, code, expect, begins, ok, started in seq.steps:
            lines.append("%-4s step %d  %-46s %-9s status %d (expected %d)%s. Started %s" % ("ok" if ok else "FAIL", number, name, tool, code, expect, ", and a line beginning \"%s\"" % begins if begins else "", started))
        lines += [""] + notes + list(answers)
        lines += ["", "sha256 of the tools and the findings that ran:", "  sync.py    %s" % sha(os.path.join(SKILL, "sync.py")), "  review.py  %s" % sha(os.path.join(SKILL, "review.py")),
                  "  %s  %s" % (os.path.basename(seq.findings), sha(seq.findings))]
        lines += ["", "THIS RUN: EVERY STEP ENDED AS EXPECTED" if not seq.problems else "THIS RUN: NOT AS EXPECTED: " + "; ".join(seq.problems)]
        with open(os.path.join(seq.logs, "live-run-summary.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        print()
        print(lines[-1])
        print("The record of the steps is logs/live-run-summary.txt." if not args.rehearse else "The rehearsal's folder is %s. It is removed if every step ended as expected." % seq.work)
        return 0 if not seq.problems else 1

    copy = ["copy"] + seq.source + ["--repository", seq.name, "--issue", seq.issue, "--pull", seq.pull, "--allowlist", seq.allow]
    ok, said = seq.step(1, "copy", "sync.py", copy + ["--out", seq.records], 0, "COPIED from GitHub")
    if not ok:
        return finish()
    first = json.loads(read(seq.records))
    if "Every one was a GET with no body" not in said or "The two are the same" not in said or "NOTHING OF THE PULL REQUEST WAS RUN" not in said:
        seq.problems.append("step 1 did not say that every request was a GET, that its two readings agree, or that nothing was run")
    if "IT TOOK" in said:
        notes.append("Step 1 took more than two readings to get two that agree. Its own output says where the earlier one differed.")

    ok, said = seq.step(2, "list-the-criteria", "review.py", ["criteria", "--records", seq.records, "--findings", seq.findings, "--out", seq.criteria_md], 0, None)
    if not ok:
        print("The criteria could not be listed. The step's output above says why. Tell the assistant what it says.")
        return finish()
    print("THE CRITERIA WITH THEIR WORDS, shown on this screen only. This is not saved anywhere:")
    print()
    sys.stdout.flush()
    subprocess.run([sys.executable, "-B", os.path.join(SKILL, "review.py"), "criteria", "--records", seq.records, "--findings", seq.findings, "--quote"])

    report = ["report", "--records", seq.records, "--findings", seq.findings]
    ok, said = seq.step(3, "report", "review.py", report + ["--out", seq.report_md], 0, "REVIEWED from the local copy")
    if not ok:
        return finish()
    again = os.path.join(seq.private, "report-again.md")
    ok, said = seq.step(4, "report-again", "review.py", report + ["--out", again], 0, "REVIEWED from the local copy", quiet=True)
    if not ok:
        return finish()
    same = sha(again) == sha(seq.report_md)
    notes.append("Steps 3 and 4 wrote the same file, byte for byte: %s (sha256 %s)" % ("yes" if same else "NO", sha(seq.report_md)))
    if not same:
        seq.problems.append("reporting twice gave two different files")
    statuses = re.findall(r"(?m)^## Criterion [0-9]+: (.+)$", read(seq.report_md))
    notes.append("The saved report has %d criteri%s, with the status%s: %s." % (len(statuses), "on" if len(statuses) == 1 else "a", "" if len(statuses) == 1 else "es", ", ".join(statuses)))

    bad = json.loads(read(seq.findings))
    path, row = seq.bad
    bad["findings"][row]["changes"] = [{"path": path, "lines": [99]}]
    made = tempfile.mkdtemp(prefix="gtq-made-")
    try:
        bad_file = os.path.join(made, os.path.basename(seq.findings))
        with open(bad_file, "w", encoding="utf-8") as f:
            json.dump(bad, f)
        nowhere = os.path.join(seq.private, "should-not-exist.md")
        ok, said = seq.step(5, "report-from-findings-that-cite-a-line-not-changed", "review.py", ["report", "--records", seq.records, "--findings", bad_file, "--out", nowhere], 2, "STOPPED: criterion")
        if os.path.exists(nowhere) or "as added by this pull request, and it is NOT" not in said:
            seq.problems.append("findings that cite a line the pull request does not change wrote a report, or were not stopped for that reason")
    finally:
        shutil.rmtree(made, ignore_errors=True)

    nowhere = os.path.join(seq.private, "should-not-exist.json")
    ok, said = seq.step(6, "copy-a-repository-not-on-the-allowlist", "sync.py", ["copy"] + seq.source + ["--repository", "not-on-the-allowlist", "--issue", seq.issue, "--pull", seq.pull, "--allowlist", seq.allow, "--out", nowhere],
                        1, "REFUSED: no repository named")
    if os.path.exists(nowhere) or "Requests sent to GitHub before this refusal: 0." not in said:
        seq.problems.append("a copy of a repository that is not on the allowlist wrote a file, or did not say that no request had been sent")

    second_path = os.path.join(seq.private, "records-sandbox-again.json")
    ok, said = seq.step(7, "copy-again", "sync.py", copy + ["--out", second_path], 0, "COPIED from GitHub", quiet=True)
    if not ok:
        return finish()
    second = json.loads(read(second_path))
    unchanged = second["snapshot"] == first["snapshot"]
    notes.append("Snapshot of the issue and the pull request at step 1: %s. At step 7: %s. The same: %s." % (first["snapshot"], second["snapshot"], "yes" if unchanged else "NO"))
    notes.append("Reviews on the pull request at step 1: %d. At step 7: %d." % (first["pull"]["reviews"], second["pull"]["reviews"]))
    if not unchanged:
        notes.append("  Something was posted or changed between step 1 and step 7. These steps send only reads, so it was not them.")
        seq.problems.append("the snapshot at the end is not the one at the start")

    # ------------------------------------------------------------ what was saved is searched
    saved = [os.path.join(seq.logs, name) for name in sorted(os.listdir(seq.logs)) if re.fullmatch(r"live-[0-9]{2}-.*\.txt", name)] + [seq.criteria_md, seq.report_md]
    own = read(os.path.join(SKILL, "sync.py")) + read(os.path.join(SKILL, "review.py")) + read(seq.findings)
    every = sorted(set(line.strip() for line in first["issue"]["lines"] + [first["issue"]["title"], first["pull"]["title"]] + [text for f in first["files"] for _, text in f["added"] + f["removed"]] if len(line.strip()) >= 12))
    sought = [line for line in every if line not in own]
    with_text = [os.path.basename(p) for p in saved if any(line in read(p) for line in sought)]
    env_value = "" if args.rehearse else os.environ.get("GITHUB_TOKEN", "")          # held only to search the saved files for it
    files_holding_it = [os.path.basename(p) for p in saved if env_value and env_value in read(p)]
    try:
        owners = sorted(set(row.split("/", 1)[0] for row in json.loads(read(seq.allow))["sandbox_repositories"]))
    except (OSError, ValueError, KeyError, AttributeError, TypeError):
        owners = []
    with_owner = [os.path.basename(p) for p in saved if any(re.search(r"(?i)(?<![A-Za-z0-9-])%s(?![A-Za-z0-9-])" % re.escape(o), read(p)) for o in owners)]
    notes.append("The %d files saved by this run (the seven step outputs, the criteria list and the report) were searched for each of %d lines of the issue's text, the two titles and the changed code in the local copy: %s. "
                 "(Lines under 12 characters are not searched for. %d line(s) are also words the tools or the findings themselves hold, and were left out.)"
                 % (len(saved), len(sought), "found in none" if not with_text else "FOUND IN " + ", ".join(with_text), len(every) - len(sought)))
    notes.append("They were searched for the token: %s." % ("found in none" if not files_holding_it else "FOUND IN " + ", ".join(files_holding_it)) if not args.rehearse else "(A rehearsal has no token to search for.)")
    notes.append("They were searched for the repository owner's name, as a whole word, as the allowlist gives it: %s." % ("found in none" if not with_owner else "FOUND IN " + ", ".join(with_owner)))
    notes.append("The summary itself, which is written last, is not one of the files searched.")
    if with_text or files_holding_it or with_owner:
        seq.problems.append("a line of the issue or the code, the token or the owner's name is in a saved file")

    # ------------------------------------------------------------ the two things only the person can see
    print()
    print("=" * 100)
    print("TWO QUESTIONS. Open pull request %s of the sandbox in your browser and click its 'Files changed' tab." % seq.pull)
    print("=" * 100)
    count = ask("How many files does the tab say were changed? Type the number: ")
    count = count if count.isascii() and count.isdigit() and len(count) <= 5 else "(no number)"
    answers = ["The person counted %s changed file(s) on the pull request's page in their browser. The local copy holds %d: %s." % (count, len(first["files"]), "the same" if count == str(len(first["files"])) else "NOT THE SAME")]
    if count != str(len(first["files"])):
        seq.problems.append("the person's count of changed files is not the local copy's")
    print()
    print("The report says: %s" % ", ".join("criterion %d %s" % (n, status) for n, status in enumerate(statuses, 1)))
    pick = ask("Is that the status you would give, having read the criteria above and the change? Type yes, no or unsure: ").lower()
    answers.append("Asked whether the report's status is the one they would give, the person answered: %s. (Any answer is recorded. It does not pass or fail the run.)" % (pick if pick in ("yes", "no", "unsure") else "(no clear answer)"))
    code = finish(answers)
    if args.rehearse and code == 0:
        shutil.rmtree(seq.work, True)
    return code


if __name__ == "__main__":
    sys.exit(main())
