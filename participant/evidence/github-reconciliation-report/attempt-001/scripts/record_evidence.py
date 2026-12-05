#!/usr/bin/env python3
"""Makes the record `logs/reconciliation-run.txt`, and the files under participant/context/github/reconciliation/ that it is about.

    python3 -B evidence/github-reconciliation-report/attempt-001/scripts/record_evidence.py     (from the participant folder)
    python3 -B .../record_evidence.py --skill DIR --dry       check another copy of the tool and write nothing here

Everything runs against the made-up GitHub in a temporary folder. Nothing contacts anything.

Every numbered check says in square brackets WHAT IT READ, because a check that only reads the tool's own words
shows less than one that reads something the tool did not write:

    [made-up GitHub's file]   the made-up GitHub's own file, or its own list of the requests it answered
    [work file]               the list of local work, read by this script and not by the tool
    [by hand]                 an expectation written by hand in this script, before the tool ran
    [report file]             the report, the log or the history the tool wrote
    [tool's words]            only what the tool printed

A line marked `fact` states something about the fixture itself. Facts are not counted as checks.
"""
import argparse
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
CONTEXT = os.path.join(PARTICIPANT, "context", "github", "reconciliation")
AS_OF, EARLIER, LATER = "2026-12-01T12:00:00Z", "2026-11-30T12:00:00Z", "2026-12-02T12:00:00Z"
FILES = ("report.md", "report.log.md", "report.history.json")

# WRITTEN BY HAND from the fixture's table of what the work file records and what the made-up GitHub answers, and
# from the rule "the first state that fits". Not taken from the tool, and not read from the fixture's own column.
EXPECTED = {"W-01": "mapped", "W-02": "mapped", "W-03": "mapped", "W-04": "mapped", "W-05": "mapped", "W-06": "mapped",
            "W-07": "unmapped", "W-08": "unmapped", "W-09": "unmapped",
            "W-10": "failed to fetch", "W-11": "failed to fetch", "W-12": "failed to fetch", "W-13": "failed to fetch", "W-14": "failed to fetch", "W-15": "failed to fetch",
            "W-16": "missing", "W-17": "missing", "W-18": "moved", "W-19": "moved", "W-20": "moved", "W-21": "closed", "W-22": "closed", "W-23": "stale", "W-24": "stale"}
EXPECTED_COUNTS = [("unmapped", 3), ("failed to fetch", 6), ("missing", 2), ("moved", 3), ("closed", 2), ("stale", 2), ("mapped", 6)]
EXPECTED_MAPPED = {"W-01": ("shop", 1), "W-02": ("shop", 2), "W-03": ("tools", 1), "W-04": ("shop", 3), "W-05": ("shop", 4), "W-06": ("shop", 1)}
EXPECTED_CLASS = {"W-10": "server error (5xx)", "W-11": "rate limited (429)", "W-12": "not permitted (403)", "W-13": "no answer (the request failed or timed out)",
                  "W-14": "answered 200 with something that is not this issue", "W-15": "repository not on the allowlist (not asked)"}
NOT_ASKED = ("W-07", "W-08", "W-09", "W-15")          # 24 items, 4 not asked about, 2 repositories: 20 + 2 = 22 requests
PRIVATE = ("ZQXJ-PRIVATE", "made-up-org", "Harbour", "424242", "archive")

OUT = []
CHECKS = [0, 0]


def say(text=""):
    OUT.append(text)


def check(read, label, ok):
    CHECKS[0] += 1
    CHECKS[1] += 0 if ok else 1
    say("  %-4s %2d  [%s] %s" % ("ok" if ok else "FAIL", CHECKS[0], read, label))


def fact(label):
    say("  fact     %s" % label)


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def states_in(report):
    """{item: [every state the REPORT shows it under]}: from the table of mapped items and from the heading each exception is under."""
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


def block(report, item):
    lines = report.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("- **%s**" % item))
    end = next((i for i in range(start + 1, len(lines)) if not lines[i].startswith("  ")), len(lines))
    return "\n".join(lines[start:end])


class Run:
    def __init__(self, skill, work):
        self.skill, self.work = skill, work
        self.state, self.ctx = os.path.join(work, "made-up-github"), os.path.join(work, "ctx")
        self.words = ""
        sys.path.insert(0, skill)
        import fake_github
        self.fake = fake_github

    def short(self, text):
        return text.replace(self.work + os.sep, "WORK/").replace(self.skill + os.sep, "skills/github-reconciliation-report/")

    def tool(self, name, *argv, show=True, last=None):
        command = [sys.executable, "-B", os.path.join(self.skill, name)] + list(argv)
        done = subprocess.run(command, capture_output=True, text=True, cwd=PARTICIPANT)
        self.words += done.stdout + done.stderr
        if show:
            say("  $ python3 -B %s" % self.short(" ".join(command[2:])))
            lines = (done.stdout + done.stderr).rstrip().splitlines()
            if last is not None and len(lines) > last:
                say("  | (%d lines not shown)" % (len(lines) - last))
                lines = lines[-last:]
            for line in lines:
                say("  | %s" % self.short(line))
            say("  exit code %d" % done.returncode)
            say()
        return done.returncode, done.stdout + done.stderr

    def report(self, as_of, ctx=None, work="work-demo.json", **kw):
        ctx = ctx or self.ctx
        return self.tool("reconcile.py", "report", "--source", "fake", "--state", self.state, "--work", os.path.join(ctx, work), "--rules", os.path.join(ctx, "rules.json"),
                         "--allowlist", os.path.join(ctx, "allowlist-demo.json"), "--as-of", as_of, "--out", os.path.join(ctx, "report.md"), **kw)

    def shas(self, ctx=None):
        return [sha(os.path.join(ctx or self.ctx, name)) for name in FILES]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--skill", default=os.path.join(PARTICIPANT, "skills", "github-reconciliation-report"))
    parser.add_argument("--dry", action="store_true", help="write nothing outside the temporary folder")
    args = parser.parse_args()
    skill = os.path.abspath(args.skill)
    work = tempfile.mkdtemp(prefix="gtq-reconcile-record-")
    try:
        r = Run(skill, work)
        record(r)
        text = "\n".join(OUT) + "\n"
        if args.dry:
            print(text)
            print("DRY: nothing was written outside the temporary folder.")
        else:
            os.makedirs(CONTEXT, exist_ok=True)
            for name in ("fixture.md", "work-demo.json", "allowlist-demo.json", "rules.json") + FILES:
                shutil.copyfile(os.path.join(r.ctx, name), os.path.join(CONTEXT, name))
            with open(os.path.join(ATTEMPT, "logs", "reconciliation-run.txt"), "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            print("Written: logs/reconciliation-run.txt and 7 files under context/github/reconciliation/. %d checks, %d failed." % (CHECKS[0], CHECKS[1]))
        return 1 if CHECKS[1] else 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


def record(r):
    say("RECONCILIATION RUN: the report made twice from the same input, and the check that its counts sum to the total")
    say("Quest github-reconciliation-report. Made by scripts/record_evidence.py. Everything here runs against a MADE-UP GitHub in a temporary folder,")
    say("written WORK/ below. No request left this computer. Every repository, issue and piece of work is made up.")
    say("reconcile.py sha256 %s" % sha(os.path.join(r.skill, "reconcile.py")))
    say("fake_github.py sha256 %s" % sha(os.path.join(r.skill, "fake_github.py")))
    say()

    say("PART 1. The fixture: 24 pieces of local work, and a made-up GitHub that answers for them")
    say()
    r.tool("fake_github.py", "fixture", "--state", r.state, "--out-dir", r.ctx)
    before = r.fake.state_sha(r.state)
    items = json.loads(read(os.path.join(r.ctx, "work-demo.json")))["items"]
    work_sha = sha(os.path.join(r.ctx, "work-demo.json"))
    fact("the work file has %d items, counted by this script. Their identifiers: %s to %s, no two alike: %s" % (len(items), items[0]["id"], items[-1]["id"], len(set(i["id"] for i in items)) == len(items)))
    fact("this script's hand-written list of expected states has %d items: %s" % (len(EXPECTED), ", ".join("%s %d" % (s, n) for s, n in EXPECTED_COUNTS)))
    check("by hand", "the hand-written counts sum to 24: 3 + 6 + 2 + 3 + 2 + 2 + 6", sum(n for _, n in EXPECTED_COUNTS) == 24 == len(EXPECTED))
    check("work file", "the work file's identifiers are the 24 of the hand-written list", sorted(i["id"] for i in items) == sorted(EXPECTED))
    say()

    say("PART 2. An earlier report (a day before), so that the trend has a row before this one. Then THE REPORT, the first time")
    say()
    r.report(EARLIER, last=3)
    code1, out1 = r.report(AS_OF)
    first = r.shas()
    kept = os.path.join(r.work, "first")
    shutil.copytree(r.ctx, kept)
    report, log = read(os.path.join(r.ctx, "report.md")), read(os.path.join(r.ctx, "report.log.md"))

    say("PART 3. THE REPORT, a second time, from the same input (criterion 7)")
    say()
    code2, out2 = r.report(AS_OF)
    second = r.shas()
    for name, a, b in zip(FILES, first, second):
        say("  %-20s first  %s" % (name, a))
        say("  %-20s second %s" % ("", b))
    say()
    check("report file", "the report is the same, byte for byte, both times", first[0] == second[0] and read(os.path.join(kept, "report.md")) == read(os.path.join(r.ctx, "report.md")))
    check("report file", "the fetch log is the same, byte for byte, both times", first[1] == second[1])
    check("report file", "the history is the same, byte for byte, both times: the second run replaced its own row and added none", first[2] == second[2])
    check("tool's words", "what the tool printed is the same both times, and both ended with exit code 0", out1 == out2 and code1 == code2 == 0)
    again = os.path.join(r.work, "again")
    os.makedirs(again)
    for name in ("work-demo.json", "allowlist-demo.json", "rules.json"):
        shutil.copyfile(os.path.join(r.ctx, name), os.path.join(again, name))
    r.report(EARLIER, ctx=again, show=False)
    r.report(AS_OF, ctx=again, show=False)
    check("report file", "made again from nothing in another folder (the earlier report, then this one): the same three files", r.shas(again) == first)
    say()

    say("PART 4. The counts sum to the total (criterion 2), and the check comes first")
    say()
    table = re.findall(r"(?m)^\| ([1-7]) \| ([a-z ]+) \| \*\*([0-9]+)\*\* \|", report)
    counts = [(name, int(n)) for _, name, n in table]
    total_row = re.search(r"(?m)^\| \| \*\*All\*\* \| \*\*([0-9]+)\*\* \|", report)
    say("  The report's table of counts, read by this script: %s" % ", ".join("%s %d" % row for row in counts))
    say("  Sum, added up by this script: %s = %d. The work file's items, counted by this script: %d." % (" + ".join(str(n) for _, n in counts), sum(n for _, n in counts), len(items)))
    say()
    check("report file", "the seven counts in the report's table sum to 24", sum(n for _, n in counts) == 24 and len(counts) == 7)
    check("work file", "24 is the number of items in the work file, counted by this script", len(items) == 24)
    check("report file", "the report's own total row says 24", bool(total_row) and int(total_row.group(1)) == 24)
    check("by hand", "each count is the hand-written one, in the hand-written order", counts == EXPECTED_COUNTS)
    heads = [line for line in report.splitlines() if line.startswith("## ")]
    check("report file", "the first section of the report is \"1. The check that comes first\", and it says CHECK: 24 = 24. PASSED.",
          heads[0] == "## 1. The check that comes first" and "- **CHECK: 24 = 24. PASSED.**" in report)
    check("tool's words", "the first line of figures the tool printed is the check: 3 + 6 + 2 + 3 + 2 + 2 + 6 = 24", "CHECK: 3 + 6 + 2 + 3 + 2 + 2 + 6 = 24, and the work file has 24 items. PASSED." in out1)
    say()

    say("PART 5. Every item is in exactly one state (criterion 1)")
    say()
    shown = states_in(report)
    for state, _ in EXPECTED_COUNTS:
        say("  %-16s %s" % (state, ", ".join(sorted(item for item, where in shown.items() if where == [state])) or "none"))
    say()
    check("report file", "each of the work file's 24 identifiers is shown in the report under exactly one state", sorted(shown) == sorted(i["id"] for i in items) and all(len(where) == 1 for where in shown.values()))
    check("by hand", "each item's state is the one written by hand in this script", {item: where[0] for item, where in shown.items()} == EXPECTED)
    check("report file", "the number of items under each state is the count the table gives for it", all(sum(1 for where in shown.values() if where == [state]) == n for state, n in counts))
    say()

    say("PART 6. What each kind of item shows (criteria 3, 4, 5 and 6)")
    say()
    ok3 = all(re.search(r"(?m)^\| %s \| `\[owner\]/%s` \| #%d \| an open (issue|pull request) \| " % (item, repo, number), report) for item, (repo, number) in EXPECTED_MAPPED.items())
    check("by hand", "criterion 3: each of the 6 mapped items shows the repository and issue number written by hand here", ok3)
    check("by hand", "W-15 records a repository that is not on the allowlist: it is failed, GitHub was not asked, and the repository is not named on its line",
          "recorded as number #5 of a repository that is not on the allowlist" in block(report, "W-15"))
    check("report file", "W-04's number is a pull request, and the report says so", "| W-04 | `[owner]/shop` | #3 | an open pull request |" in report)
    exceptions = [item for item, state in EXPECTED.items() if state != "mapped"]
    ok4 = all(re.search(r"(?m)^  - Reason: \S.{20,}", block(report, item)) and re.search(r"(?m)^  - Next: \S.{20,}", block(report, item)) for item in exceptions)
    check("report file", "criterion 4: each of the 18 exceptions has a line \"Reason:\" and a line \"Next:\", each with words in it", ok4 and len(exceptions) == 18)
    say("  " + block(report, "W-23").replace("\n", "\n  "))
    check("by hand", "criterion 5: W-23, last checked 2026-11-10T12:00:00Z, names its age as 21 days 0 hours and the limit as 14 days", "  - Age: **21 days 0 hours**. Limit: **14 days**." in block(report, "W-23"))
    check("report file", "criterion 5: W-24 has no time of last check. It is stale, says its age is unknown, and names the limit", "  - Age: **unknown: the item has no time of last check that can be read**. Limit: **14 days**." in block(report, "W-24"))
    check("by hand", "W-05, checked exactly 14 days before, is mapped and not stale: the limit is \"more than 14 days\"", shown.get("W-05") == ["mapped"] and "| 14 days 0 hours before this report |" in report)
    say("  " + block(report, "W-12").replace("\n", "\n  "))
    check("by hand", "criterion 6: each of the 6 failed items names the error class written by hand here", all("  - Error class: **%s**." % words in block(report, item) for item, words in EXPECTED_CLASS.items()))
    cited = {item: re.search(r"  - Log: line (L[0-9]{3}) of `report.log.md`\.", block(report, item)) for item in exceptions}
    ok_log = all((cited[item] is None) == (item in NOT_ASKED) and (item in NOT_ASKED or re.search(r"(?m)^\| %s \| `GET /repos/\[owner\]/[a-z]+/issues/[0-9]+` \|" % cited[item].group(1), log)) for item in exceptions)
    check("report file", "each exception GitHub was asked about cites a line of the fetch log, and that line is a request for an issue. The 4 not asked say so", ok_log)
    check("report file", "3 items given an earlier state are also over the limit (W-12, W-20, W-22), and each says so on its line", "It would be stale if the issue were open." in block(report, "W-22") and all("Whether the issue is open is not known." in block(report, item) for item in ("W-12", "W-20"))
          and sum("  - Also: " in block(report, item) for item in exceptions) == 3)
    say()

    say("PART 7. A transferred issue: read where the redirect points, and stop")
    say()
    for item in ("W-18", "W-19", "W-20"):
        say("  " + block(report, item).replace("\n", "\n  "))
    say()
    asked = r.fake.received(r.state)
    check("by hand", "W-18 moved to a repository on the allowlist: the report names [owner]/tools and the new number, 7", "It points to `[owner]/tools` number 7." in block(report, "W-18"))
    check("by hand", "W-19 moved to a repository NOT on the allowlist: its name (archive) and its new number are not in the item's lines", "archive" not in block(report, "W-19") and "NOT on the allowlist. It is not named here" in block(report, "W-19"))
    check("by hand", "W-20's redirect gives a number for the repository: the report names no repository, and the number (424242) is nowhere in it", "as a number and not a name" in block(report, "W-20") and "424242" not in report + log)
    check("made-up GitHub's file", "the made-up GitHub was never asked for tools #7, for anything in archive, or for a repository by number: no redirect was followed",
          not [p for p in asked if p == "/repos/made-up-org/tools/issues/7" or "archive" in p or "repositories" in p])
    check("work file", "the work file is unchanged: the tool rewrote no mapping", sha(os.path.join(r.ctx, "work-demo.json")) == work_sha)
    say()

    say("PART 8. GitHub was only read, and nothing private was written")
    say()
    runs = 5          # the earlier report, this report twice, and the two made again from nothing
    fact("the made-up GitHub wrote down %d requests over %d runs" % (len(asked), runs))
    check("made-up GitHub's file", "the made-up GitHub's file is unchanged after every run above (sha256 %s...)" % before[:16], r.fake.state_sha(r.state) == before)
    check("by hand", "each run sent 22 requests: 2 repositories, and the 20 items that record a place on the allowlist", len(asked) == 22 * runs and "Requests sent to GitHub: 22." in out1)
    check("made-up GitHub's file", "every request it answered was for one of the two allowlisted repositories or an issue in one",
          all(re.fullmatch(r"/repos/made-up-org/(shop|tools)(/issues/[0-9]+)?", p) for p in asked))
    held = report + log + read(os.path.join(r.ctx, "report.history.json")) + r.words
    fact("every title, text, person and refusal of the made-up GitHub carries the marker ZQXJ-PRIVATE. Its owner is made-up-org")
    check("report file", "the marker, the owner's name, a word from the refusals, the moved-to repository's number and the name of the repository off the allowlist are in none of the three files and in nothing the tool printed", not [p for p in PRIVATE if p in held])
    check("report file", "the owner is written [owner] in every request of the fetch log", len(re.findall(r"`GET /repos/\[owner\]/", log)) == 22)
    say()

    say("PART 9. What is refused, and writes nothing")
    say()
    bad = os.path.join(r.work, "refused")
    os.makedirs(bad)
    for name in ("allowlist-demo.json", "rules.json"):
        shutil.copyfile(os.path.join(r.ctx, name), os.path.join(bad, name))
    n_before = len(r.fake.received(r.state))
    with open(os.path.join(bad, "twice.json"), "w", encoding="utf-8") as f:
        json.dump({"format": "github-local-work/1", "items": [{"id": "W-01", "repository": "shop", "number": 1}, {"id": "W-01", "repository": "shop", "number": 2}]}, f)
    code, out = r.report(AS_OF, ctx=bad, work="twice.json")
    check("tool's words", "an identifier that is there twice: refused, exit code 1", code == 1 and "is in the work file twice" in out)
    with open(os.path.join(bad, "future.json"), "w", encoding="utf-8") as f:
        json.dump({"format": "github-local-work/1", "items": [{"id": "W-01", "repository": "shop", "number": 1, "checked_at": "2026-12-05T00:00:00Z"}]}, f)
    code, out = r.report(AS_OF, ctx=bad, work="future.json")
    check("tool's words", "a last check that is after the time of asking: refused, exit code 1", code == 1 and "AFTER the time this report is asked for" in out)
    check("report file", "neither refusal left a report, a log or a history behind", not [n for n in os.listdir(bad) if n.startswith("report")])
    check("made-up GitHub's file", "neither refusal sent a request: both are met before GitHub is asked anything", len(r.fake.received(r.state)) == n_before)
    say()

    say("PART 10. The trend: the same work a day later")
    say()
    later = os.path.join(r.work, "later")
    shutil.copytree(r.ctx, later)
    r.report(LATER, ctx=later, last=11)
    trend = [line for line in read(os.path.join(later, "report.md")).splitlines() if line.startswith("| 2026-")]
    for line in trend:
        say("  %s" % line)
    say()
    check("by hand", "a day later W-05 is 15 days old: stale goes from 2 to 3 and mapped from 6 to 5, and the total stays 24",
          len(trend) == 3 and "| 24 | 3 | 6 | 2 | 3 | 2 | 2 | 6 |" in trend[1] and trend[1].startswith("| 2026-12-01T12:00:00Z |") and "| 24 | 3 | 6 | 2 | 3 | 2 | 3 | 5 |" in trend[2]
          and trend[2].startswith("| 2026-12-02T12:00:00Z |") and trend[2].endswith("(this report) |"))
    later_report = read(os.path.join(later, "report.md"))
    check("by hand", "the later report names the one item that changed state, and how: W-05, mapped, now stale",
          "Items whose state changed since the row before (2026-12-01T12:00:00Z): 1.\n\n- W-05: mapped, now stale.\n" in later_report)
    check("report file", "the report filed with this record says that no item changed state since the report a day before it", "Items whose state changed since the row before (2026-11-30T12:00:00Z): none." in report)
    check("report file", "the report filed with this record was not touched by the later one: it was made in a copy", r.shas() == first)
    say()

    say("%d checks. Failed: %d." % (CHECKS[0], CHECKS[1]))
    say("What this record shows: against a made-up GitHub, the tool gave each of 24 hand-labelled items the expected state, its counts summed, and two runs agreed.")
    say("What it does not show: anything about the real GitHub. That is in logs/live-*.txt, if they are there.")


if __name__ == "__main__":
    sys.exit(main())
