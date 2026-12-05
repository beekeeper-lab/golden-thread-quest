#!/usr/bin/env python3
"""Makes the two records for the quest github-query-issues, against the MADE-UP GitHub. No real GitHub is contacted.

    logs/query-run.txt       a query over three pages with the page count, the total stated and the number saved; a
                             changed query run with no code change; and a query that matches nothing, reporting zero
    logs/shortfall-run.txt   a page failing partway: the shortfall reported as a failure, and no result presented as
                             complete; other ways a result could look complete and not be; and a run resumed

Each command is run as a person would run it, from the `participant` folder, and its output is copied in whole.
Result files and the folder for kept pages are in a temporary folder outside the repository, written $TEMP.

TWO KINDS OF CHECK, and each says which it is. A check that says "this script's own count" was made by this script
opening the made-up GitHub's fixture file, skills/github-query-issues/fixtures/issues.json, and counting for itself,
without the tool and without the made-up GitHub's search. A check that says "the result file" was made by opening
the file the tool wrote. A check that says "the tool says" or "the output" looks only at what the tool printed, and
shows that the words are there, not that they are true.

Run from anywhere:  python3 scripts/record_evidence.py        Exit code 0 if every check passed, 1 if not.
"""
import difflib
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
SKILL = "skills/github-query-issues"
TOOL = SKILL + "/query.py"
CONFIG = "context/github/queries.yaml"
FIXTURE = SKILL + "/fixtures/issues.json"
REPOSITORY = SKILL + "/fixtures/repository.json"
BAR = "-" * 78

with open(os.path.join(PARTICIPANT, FIXTURE), encoding="utf-8") as _f:
    HELD = [issue for issue in json.load(_f)["issues"] if not issue["pull_request"]]        # the made-up issues, read by this script. Pull requests left out


def numbers(test):
    return sorted(issue["number"] for issue in HELD if test(issue))


STATE = {issue["number"]: issue["state"] for issue in HELD}


def tool_sha():
    with open(os.path.join(PARTICIPANT, TOOL), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


class Record:
    def __init__(self, name, title):
        self.name, self.checks, self.failed = name, 0, []
        self.temp = tempfile.mkdtemp(prefix="gtq-query-record-")
        self.work = os.path.join(self.temp, "work")
        self.lines = [title, "github-query-issues, attempt github-attempt-012. Recorded by scripts/record_evidence.py.",
                      "Against the made-up GitHub (skills/github-query-issues/fake_github.py). Every issue, label, milestone, project and login is made up. No real GitHub was contacted.",
                      "Commands are run from the `participant` folder. $TEMP is a temporary folder outside the repository.", ""]

    def say(self, text=""):
        self.lines.append(text)

    def part(self, title):
        self.say("")
        self.say("=" * 78)
        self.say(title)

    def run(self, query, out, extra=(), config=CONFIG, show=True):
        arguments = ["run", "--config", config, "--query", query, "--repository-file", REPOSITORY, "--source", "fake", "--fixture", FIXTURE,
                     "--out", os.path.join(self.temp, out), "--work", self.work] + list(extra)
        return self.command(arguments, show)

    def command(self, arguments, show=True):
        done = subprocess.run([sys.executable, "-B", TOOL] + arguments, cwd=PARTICIPANT, capture_output=True, text=True, timeout=120)
        hide = lambda text: text.replace(self.temp, "$TEMP")       # noqa: E731
        output = hide(done.stdout + done.stderr)
        if show:
            self.say("$ python3 -B %s %s" % (TOOL, hide(" ".join(a if " " not in a else '"%s"' % a for a in arguments))))
            self.say(BAR)
            self.lines += output.rstrip("\n").split("\n")
            self.say(BAR)
            self.say("exit code: %d" % done.returncode)
        return done.returncode, output

    def result(self, out):
        """The result file the tool wrote, read by this script. None if there is none."""
        path = os.path.join(self.temp, out)
        if not os.path.exists(path):
            return None
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def check(self, passed, what):
        self.checks += 1
        self.say("  %s %s" % ("ok  " if passed else "FAIL", what))
        if not passed:
            self.failed.append(what)

    def fact(self, holds, what):
        """Something about the fixture or about what this script did, that does not depend on the tool. Not counted as a check of the tool."""
        self.say("  %s %s" % ("fact" if holds else "FAIL", what))
        if not holds:
            self.failed.append(what)

    def close(self):
        self.say("")
        self.say("THIS RECORD: ALL %d CHECKS OF THE TOOL PASSED. (Lines marked `fact` are about the fixture or this script, and are not counted.)" % self.checks if not self.failed
                 else "THIS RECORD: %d CHECKS FAILED, of %d: %s" % (len(self.failed), self.checks, "; ".join(self.failed)))
        with open(os.path.join(ATTEMPT, "logs", self.name), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(self.lines) + "\n")
        print("%s: %s" % (self.name, self.lines[-1]))
        shutil.rmtree(self.temp, ignore_errors=True)
        return not self.failed


def whole(r, query, out, wanted, pages, extra=(), config=CONFIG, what=""):
    """One run that should be complete: the output's three numbers, and the result file against this script's own count."""
    code, text = r.run(query, out, extra, config)
    result = r.result(out)
    lines = text.split("\n")
    r.check(code == 0 and ("RESULT: COMPLETE. GitHub stated %d, %d were saved, in %d page%s, and GitHub gave no link to a further page." % (len(wanted), len(wanted), pages, "" if pages == 1 else "s")) in lines,
            "the tool says COMPLETE: GitHub stated %d, %d were saved, in %d page%s (exit code 0)" % (len(wanted), len(wanted), pages, "" if pages == 1 else "s"))
    r.check("Total GitHub stated: %d" % len(wanted) in lines and "Pages answered:      %d" % pages in lines and any(line.startswith("Issues saved:        %d, in the file" % len(wanted)) for line in lines),
            "the output gives the page count, the total GitHub stated and the number saved, each on a line of its own, with exactly those numbers")
    r.check(result is not None and result["complete"] is True and (result["pages"], result["total_github_stated"], result["saved"]) == (pages, len(wanted), len(wanted)) and len(result["issues"]) == len(wanted),
            "the result file: it says complete, %d page%s, total stated %d, saved %d, and it holds %d issues" % (pages, "" if pages == 1 else "s", len(wanted), len(wanted), len(wanted)))
    r.check(result is not None and sorted((issue["number"], issue["state"]) for issue in result["issues"]) == [(number, STATE[number]) for number in wanted],
            "this script's own count of the fixture%s: %d issues, and the result file holds exactly those issues, by number, each in the state the fixture gives it" % (what, len(wanted)))
    return text, result


def query_run():
    r = Record("query-run.txt", "QUERY RUN: every page of a saved query, the total GitHub stated against the number saved; a changed query; a query that matches nothing")
    r.part("PART 1. The saved queries, as the tool reads them from the configuration file. Each has a name and a purpose.")
    code, out = r.command(["list", "--config", CONFIG])
    r.check(code == 0 and all(("      filters:    %s = " % kind) in out or (", %s = " % kind) in out for kind in ("label", "milestone", "project", "assignee")),
            "the output lists a query for each of: label, milestone, project, assignee (exit code 0)")
    r.check(out.count("      purpose:    ") == out.count("\n  ") - out.count("\n      ") and out.count("      purpose:    ") >= 7, "the output shows a purpose for every query listed")

    r.part("PART 2. A query that spans three pages: the issues labelled bug. Page size 30, from the configuration.")
    bugs = numbers(lambda i: "bug" in i["labels"])
    text, straight = whole(r, "bugs", "bugs.json", bugs, 3, what=", issues whose labels include bug")
    r.check(text.count("GitHub gave a link to a further page.") == 2 and "  Page 3: 6 issues. Total stated on this page: 66. GitHub gave NO link to a further page: this is the last." in text,
            "the output shows three pages: two that came with a link to a further page, and a third of 6 issues that came with none")
    r.check("Requests sent to GitHub: 3." in text and "  GET (the made-up GitHub) /search/issues  x3" in text, "the output says three requests were sent, each a search")
    r.fact(len(HELD) == 75 and len(bugs) == 66, "this script's own count: the fixture holds 75 issues, of which 66 are labelled bug. So 66 is not simply everything")

    r.part("PART 3. Each of the other kinds of query: by milestone, by project, by assignee. And every issue.")
    r.say("By milestone:")
    whole(r, "sprint-one", "sprint.json", numbers(lambda i: i["milestone"] == "Sprint 1"), 1, what=", issues in the milestone Sprint 1")
    r.say("")
    r.say("By project:")
    whole(r, "on-the-board", "board.json", numbers(lambda i: 1 in i["projects"]), 1, what=", issues on project 1")
    r.say("")
    r.say("By assignee. @me is the account whose token is used; in the made-up GitHub that is maker-made-up. This query is also open issues only:")
    whole(r, "mine-open", "mine.json", numbers(lambda i: "maker-made-up" in i["assignees"] and i["state"] == "open"), 1, what=", open issues assigned to maker-made-up")
    r.say("")
    r.say("Every issue of the repository. The fixture also holds three pull requests, which are not issues and are not asked for:")
    whole(r, "all-issues", "all.json", numbers(lambda i: True), 3, what=", every issue that is not a pull request")

    r.part("PART 4. A CHANGED QUERY, RUN WITH NO CODE CHANGE.")
    changed = os.path.join(r.temp, "queries-changed.yaml")
    with open(os.path.join(PARTICIPANT, CONFIG), encoding="utf-8") as f:
        original = f.read()
    was = "    purpose: 'Every issue labelled bug, open or closed, for a look at how much of the work is defects. (A query by LABEL.)'\n    label: 'bug'\n"
    now = "    purpose: 'The OPEN issues waiting for triage, for the weekly triage meeting.'\n    label: 'needs triage'\n    state: open\n"
    edited = original.replace("page_size: 30", "page_size: 3").replace(was, now)
    with open(changed, "w", encoding="utf-8") as f:
        f.write(edited)
    r.say("A copy of the configuration is made at $TEMP/queries-changed.yaml and edited. Nothing else is touched. Every line that differs:")
    r.say(BAR)
    for line in difflib.unified_diff(original.split("\n"), edited.split("\n"), "context/github/queries.yaml", "$TEMP/queries-changed.yaml", lineterm="", n=0):
        r.say(line)
    r.say(BAR)
    r.fact(original.count(was) == 1 and edited.count(now) == 1 and edited.count("page_size: 3\n") == 1, "the copy has the query `bugs` with another purpose, another label and a state, and a page size of 3 in place of 30")
    r.say("The tool's own file, skills/github-query-issues/query.py, sha256 %s, is the file that ran in PART 2 and runs again here. This script changes" % tool_sha())
    r.say("no file of the tool. (That is a statement of what this script does, not a check that could fail.)")
    triage = numbers(lambda i: "needs triage" in i["labels"] and i["state"] == "open")
    text, result = whole(r, "bugs", "changed.json", triage, 3, config=changed, what=", OPEN issues labelled needs triage")
    r.fact(len(numbers(lambda i: "needs triage" in i["labels"])) == 10 and len(triage) == 8, "this script's own count: 10 issues are labelled needs triage, of which 8 are open. So `state: open` changes the answer, and so does the label")
    r.check('The search as sent: repo:[owner]/sandbox is:issue label:"needs triage" state:open' in text and "Page size asked for: 3" in text and "Purpose: The OPEN issues waiting for triage" in text,
            "the output shows the purpose, the search and the page size that the changed configuration asks for")
    r.check(result is not None and result["filters"] == {"label": "needs triage", "state": "open"} and result["page_size"] == 3 and result["issues"] != straight["issues"],
            "the result file: it records the changed filters and page size, and holds other issues than PART 2's")
    r.say("")
    r.say("The same without editing a file at all: a query whose date is given when it is run.")
    since = numbers(lambda i: "bug" in i["labels"] and i["updated_at"][:10] >= "2026-10-01")
    text, result = whole(r, "bugs-updated-since", "since.json", since, 2, extra=["--set", "since=2026-10-01"], what=", issues labelled bug and updated on or after 1 October 2026")
    r.check("updated:>=2026-10-01" in text and result is not None and result["parameters"] == {"since": "2026-10-01"} and all(i["updated"][:10] >= "2026-10-01" for i in result["issues"]),
            "the result file: it records the date given, and every issue in it was updated on or after that date")

    r.part("PART 5. A QUERY THAT MATCHES NOTHING REPORTS ZERO, NOT AN ERROR.")
    code, text = r.run("label-nobody-uses", "zero.json")
    result = r.result("zero.json")
    r.check(code == 0 and "RESULT: COMPLETE. The query matches nothing: GitHub stated 0 and 0 issues were saved. That is an answer, not an error." in text,
            "the tool says COMPLETE, that GitHub stated 0 and 0 were saved, and that this is an answer (exit code 0)")
    r.check("Total GitHub stated: 0" in text.split("\n") and "INCOMPLETE" not in text and "REFUSED" not in text and "FAILED" not in text, "the output gives the total stated as 0 and the number saved as 0, and nowhere says incomplete or refused")
    r.check(result is not None and result["complete"] is True and result["issues"] == [] and result["total_github_stated"] == 0, "the result file: it says complete, total stated 0, and holds no issues")
    r.fact(numbers(lambda i: "gtq-no-such-label" in i["labels"]) == [], "this script's own count of the fixture: no issue has that label")
    r.say("")
    r.say("ZERO IS NOT WHAT A FAILED SEARCH LOOKS LIKE. In a copy of the configuration the assignee query asks for a login that does not exist. The")
    r.say("made-up GitHub refuses that search with status 422. (From memory, the real GitHub does the same for a login it does not know. For a PROJECT")
    r.say("number it does not know, what the real GitHub answers is not known here: see PROOF.md.) The tool does not call a refused search zero:")
    wrong = os.path.join(r.temp, "queries-wrong.yaml")
    with open(wrong, "w", encoding="utf-8") as f:
        f.write(original.replace("    assignee: '@me'", "    assignee: 'nobody-made-up'"))
    r.fact(original.count("    assignee: '@me'") == 1, "the copy differs from the configuration in that one value")
    code, text = r.run("mine-open", "wrong.json", config=wrong)
    r.check(code == 2 and "RESULT: INCOMPLETE." in text and "THIS RUN FAILED." in text and "GitHub could not run the search (status 422)" in text and "Total GitHub stated: not stated" in text and "The query matches nothing" not in text,
            "the tool says INCOMPLETE, THIS RUN FAILED, that GitHub could not run the search, and that no total was stated (exit code 2)")
    r.check(r.result("wrong.json") is None, "no result file was written for it")
    return r.close()


def shortfall_run():
    r = Record("shortfall-run.txt", "SHORTFALL RUN: a page fails partway; the shortfall is a failure and nothing is presented as complete")
    bugs = numbers(lambda i: "bug" in i["labels"])
    r.part("PART 1. A page fails partway. The same query as before, over three pages; the made-up GitHub answers the third page with an error.")
    code, text = r.run("bugs", "bugs.json", extra=["--fault", "fail_page=3"])
    r.check(code == 2 and "RESULT: INCOMPLETE. page 3: GitHub did not answer with a page of results (status 500). Before it, 2 pages and 60 issues had arrived." in text and "THIS RUN FAILED." in text,
            "the tool says INCOMPLETE, THIS RUN FAILED, which page failed and how much had arrived (exit code 2, which is this tool's code for a failed run)")
    r.check("SHORTFALL: GitHub stated 66 and 60 arrived. 6 did not." in text, "the tool says SHORTFALL, with the total stated, the number that arrived and the difference")
    r.check("Issues saved:        0" in text and "RESULT: COMPLETE" not in text and "NOT SAVED AS A RESULT" in text, "the output gives the number saved as 0, and nowhere says complete")
    r.check(r.result("bugs.json") is None and not [n for n in os.listdir(r.temp) if n.endswith((".json", ".tmp")) and n != "work"],
            "NO RESULT FILE: nothing is at the place given with --out, and no other file is beside it")
    kept = os.path.join(r.work, "bugs.INCOMPLETE.json")
    first = ""
    if os.path.exists(kept):
        with open(kept, encoding="utf-8") as f:
            first = f.read(400)
    r.say("  What IS kept, in the separate --work folder, is one file. Its name and its first lines:")
    r.say("      $TEMP/work/bugs.INCOMPLETE.json")
    for line in first.split("\n")[:4]:
        r.say("      " + line)
    r.check(os.path.isdir(r.work) and os.listdir(r.work) == ["bugs.INCOMPLETE.json"] and '"complete": false' in first and "THIS_IS_NOT_A_RESULT" in first and len(bugs) == 66,
            "the kept file is named INCOMPLETE, says complete: false and THIS_IS_NOT_A_RESULT in its first lines, and is not where a result goes")

    r.part("PART 2. The run is resumed from the page that failed. This time the made-up GitHub answers.")
    code, text = r.run("bugs", "bugs.json", extra=["--resume"])
    result = r.result("bugs.json")
    r.check(code == 0 and "RESUMING a run whose page 3 failed. 2 pages, with 60 issues, are taken from the --work folder." in text and "Requests sent to GitHub: 1." in text,
            "the tool says it is resuming from page 3, and sent one request: it did not ask again for the two pages it had (exit code 0)")
    r.check("RESULT: COMPLETE. GitHub stated 66, 66 were saved, in 3 pages" in text, "the tool says COMPLETE: GitHub stated 66, 66 were saved, in 3 pages")
    r.check("THIS RESULT WAS JOINED FROM TWO OR MORE RUNS." in text, "the tool says, in capitals, that this result was joined from two runs, and what that cannot rule out")
    r.check(result is not None and sorted(i["number"] for i in result["issues"]) == bugs and result["resumed_from_page"] == 3,
            "this script's own count of the fixture: 66 issues labelled bug, and the result file holds exactly those. It records that it was resumed from page 3")
    r.check(not os.path.exists(kept), "the kept file is gone from the --work folder: it has been used")

    r.say("")
    r.say("A RESUMED RUN IS HELD TO THE SAME CHECKS. The third page fails again; then, on the resume, the made-up GitHub leaves one issue out of it.")
    r.run("bugs", "again.json", extra=["--fault", "fail_page=3"], show=False)
    code, text = r.run("bugs", "again.json", extra=["--resume", "--fault", "drop_page=3"])
    r.check(code == 2 and "RESULT: INCOMPLETE. MISMATCH: GitHub stated 66 and 65 arrived, 1 short." in text and "RESULT: COMPLETE" not in text, "the tool says INCOMPLETE and MISMATCH: 66 stated, 65 arrived (exit code 2)")
    r.check(r.result("again.json") is None and not os.path.exists(kept), "no result file was written for it, and nothing is kept to resume from: a mismatch is run again from the start")

    r.part("PART 3. A result from an EARLIER run is at the place a failed run was to write to. It is left alone, and is not passed off as this run's.")
    with open(os.path.join(r.temp, "bugs.json"), "rb") as f:
        before = f.read()
    code, text = r.run("bugs", "bugs.json", extra=["--fault", "timeout_page=2"])
    with open(os.path.join(r.temp, "bugs.json"), "rb") as f:
        after = f.read()
    r.check(code == 2 and "SHORTFALL: GitHub stated 66 and 30 arrived. 36 did not." in text and "IT IS NOT THIS RUN'S RESULT." in text,
            "the tool says INCOMPLETE and SHORTFALL, and that the file already there is not this run's result (exit code 2)")
    r.check(before == after, "the earlier result file is byte for byte what it was")

    r.part("PART 4. OTHER WAYS A RESULT COULD LOOK COMPLETE AND NOT BE. Each is a failure, with no result file.")
    cases = [("THE SCENARIO: the first thirty, and GitHub gives no link to a further page though there are more.", "no_next_page=1", "MISMATCH: GitHub stated 66 and 30 arrived, 36 short", "first-thirty.json"),
             ("Every page arrives, and one issue is missing from the middle of one of them.", "drop_page=2", "MISMATCH: GitHub stated 66 and 65 arrived, 1 short", "dropped.json"),
             ("The total GitHub states changes between two pages: an issue was opened while the pages were read.", "total_moves_page=2", "THE TOTAL GITHUB STATES CHANGED, from 66 to 67", "moved.json"),
             ("GitHub says its results for a page are incomplete.", "incomplete_page=2", "GITHUB SAID ITS RESULTS FOR THIS PAGE ARE INCOMPLETE", "incomplete.json"),
             ("An issue comes twice, so another may have been pushed out of the pages.", "duplicate_page=3", "issue number 1 came a second time", "twice.json"),
             ("GitHub states more than a thousand, which its search cannot give in full.", "stated_total=1500", "its search gives at most 1000 results for one query", "thousand.json")]
    for title, fault, words, out in cases:
        r.say("")
        r.say(title)
        code, text = r.run("bugs", out, extra=["--fault", fault])
        r.check(code == 2 and "RESULT: INCOMPLETE." in text and "THIS RUN FAILED." in text and words in text and "RESULT: COMPLETE" not in text, "the tool says INCOMPLETE and THIS RUN FAILED: %s (exit code 2)" % json.dumps(words))
        r.check(r.result(out) is None, "no result file was written for it")
    return r.close()


def main():
    ok = [query_run(), shortfall_run()]
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(main())
