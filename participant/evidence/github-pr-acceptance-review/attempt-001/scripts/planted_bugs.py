#!/usr/bin/env python3
"""Do the tests of the pull-request review workflow notice when a safeguard or a rule is taken out? For each line
below, a COPY of the skill is made in a temporary folder, one thing in the copy is broken, and the copy's tests are
run. A bug the tests do not notice is reported as NOT NOTICED. The real skill is never changed. No network: the
tests use the made-up GitHub.

    python3 planted_bugs.py            prints the record
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PARTICIPANT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
SKILL = os.path.join(PARTICIPANT, "skills", "github-pr-acceptance-review")
R, S = "review.py", "sync.py"

BUGS = [
    (R, "a criterion can be left out of the findings", '        if skipped:\n            raise Stopped("NO FINDING FOR CRITERION', '        if False:\n            raise Stopped("NO FINDING FOR CRITERION'),
    (R, "a line the pull request does not change can be cited", '                if wrong:\n                    raise Stopped(', '                if False:\n                    raise Stopped('),
    (R, "a file the pull request does not change can be cited", '            if held is None:\n                raise Stopped(', '            if False:\n                raise Stopped('),
    (R, "a test can be cited as the change, or the change as a test", '            if self.is_test(path) != want_test:', '            if False:'),
    (R, "a status can be typed into the findings", 'if not set(row) <= {"criterion", "changes", "tests", "missing", "cannot_settle", "note", "suggested_test"}:', 'if False:'),
    (R, "a changed line with no test counts as addressed", '        if not f["tests"]:\n            gaps.append(', '        if False:\n            gaps.append('),
    (R, "a test line that checks nothing counts as a test", '        elif not f["checks"]:\n            gaps.append(', '        elif False:\n            gaps.append('),
    (R, "a test line the pull request takes out counts as a test", '        elif not f["test_added"]:\n            gaps.append(', '        elif False:\n            gaps.append('),
    (R, "a blank line can be cited", '                if blank:\n                    raise Stopped(', '                if False:\n                    raise Stopped('),
    (R, "a comment alone can be cited as the change", "        if changes and not any(not self.says_nothing(path, side, n) for path, side, numbers in changes for n in numbers):", "        if False:"),
    (R, "findings written against another commit are used", '        if findings.get("head") not in (None, data["pull"]["head"]):', '        if False:'),
    (R, "findings written against another text of the issue are used", '        if findings.get("issue_text") not in (None, text_code(data["issue"]["lines"])):', '        if False:'),
    (R, "findings that do not say what they were written against are reported as if they did", '        self.bound = findings.get("head") is not None and findings.get("issue_text") is not None', '        self.bound = True'),
    (R, "a line cited for two criteria is not said", "        return sorted((path, side, n, who) for (path, side, n), who in users.items() if len(who) > 1)", "        return []"),
    (R, "a test file made by the findings file is not said", "    if r.patterns:\n        made = r.made_tests()", "    if False:\n        made = r.made_tests()"),
    (R, "the criteria command writes a file though it found no criterion", '    if not criteria:\n        raise Stopped("NO ACCEPTANCE CRITERIA WERE FOUND. The issue\'s text has no heading \\"Acceptance criteria\\", and no findings file', '    if False:\n        raise Stopped("NO ACCEPTANCE CRITERIA WERE FOUND. The issue\'s text has no heading \\"Acceptance criteria\\", and no findings file'),
    (R, "a heading written another way lets the findings choose the criteria", "    if not titles and near:", "    if False:"),
    (R, "a heading inside a code block is taken as the heading", "    titles = [n for n, line in enumerate(lines, 1) if n not in fenced and is_title(line)]", "    titles = [n for n, line in enumerate(lines, 1) if is_title(line)]"),
    (R, "a box with no words is a criterion", '                if re.fullmatch(r"\\[[ xX]?\\]", item.group(2).strip()):', '                if False:'),
    (R, "a status of a file in hand-written records may hold markup", ' and bool(re.fullmatch(r"[a-z]{1,20}", f["status"]))', ''),
    (R, "something the reviewer names as left out does not lower the status", '        if f["missing"]:\n            gaps.append(', '        if False:\n            gaps.append('),
    (R, "no changed line cited still counts as partly", '        if not f["changes"]:\n            return "not addressed"', '        if not f["changes"]:\n            return "partly"'),
    (R, "a test alone, with no change, counts as addressed", '        if not f["changes"]:\n            return "not addressed"', '        if not f["changes"] and not f["tests"]:\n            return "not addressed"'),
    (R, "what the change cannot settle is given another status", '        if f["cannot_settle"]:\n            return "cannot tell"', '        if False:\n            return "cannot tell"'),
    (R, "words that give a verdict are let into the report", '    if VERDICT.search(value):', '    if False:'),
    (R, "the reviewer's words may hold markup or several lines", 'or re.search(r"[`|<>*#\\[\\]\\\\]|://", value):', 'or False:'),
    (R, "a note is not required", '"note": own_words(row.get("note"), "criterion %d: \'note\'" % number, needed=True)', '"note": own_words(row.get("note"), "criterion %d: \'note\'" % number) or "none"'),
    (R, "a list item under another heading is taken as a criterion", '                if level == 7 or level_of(line) <= level:\n                    break', '                if False:\n                    break'),
    (R, "a line under the heading that is not a list item is passed over quietly", '        if stray:\n            raise Stopped(', '        if False:\n            raise Stopped('),
    (R, "a line that looks like a list item before the first item is passed over", '            elif found or n in fenced or LISTISH.match(line):', '            elif found or n in fenced:'),
    (R, "a criterion can be added to an issue that has a list", '        if found and from_lines:', '        if False:'),
    (R, "two headings \"Acceptance criteria\" are chosen between", '    if len(titles) > 1:', '    if False:'),
    (R, "a blank line of the issue can be named as a criterion", 'if n > len(lines) or not lines[n - 1].strip():', 'if n > len(lines):'),
    (R, "any line with the words \"acceptance criteria\" is taken as the heading", "return bool(HEADING.fullmatch(line)) and re.sub", "return True and re.sub"),
    (R, "findings for another pull request are accepted", "if findings[\"repository\"] != data[\"repository\"][\"name\"] or findings[\"issue\"] != data[\"issue\"][\"number\"] or findings[\"pull\"] != data[\"pull\"][\"number\"]:", "if False:"),
    (R, "a report is written when no criterion was found", '        if not self.criteria:\n            raise Stopped("NO ACCEPTANCE CRITERIA WERE FOUND', '        if False:\n            raise Stopped("NO ACCEPTANCE CRITERIA WERE FOUND'),
    (R, "the words of the issue are written without --quote", '" In the issue\'s words: %s" % in_code(c["words"]) if quote else ""', '" In the issue\'s words: %s" % in_code(c["words"])'),
    (R, "the words of the issue are written raw, not in a code span", '    return "`%s`" % text.replace("`", "\'")', '    return text'),
    (R, "the cited lines are written without --quote", '        w("- Changed lines cited: %s." % cite_words(f["changes"]))\n        if quote:', '        w("- Changed lines cited: %s." % cite_words(f["changes"]))\n        if True:'),
    (R, "changes that no criterion cites are not listed", '    left = r.uncited()\n    if not left:', '    left = []\n    if not left:'),
    (R, "a file with no lines given is left out of the list of uncited changes", '            if added or removed or not held["readable"]:', '            if added or removed:'),
    (R, "the report does not say that an approval is not evidence", ' **An approval is not evidence that a criterion is met.**', ''),
    (R, "the report gives a verdict when every criterion is addressed", 'w("Every criterion has a changed line and a checking test line cited for it. That is what the findings say, and is not proof. Whether to accept the pull request is a person\'s decision, and it is not made here.")', 'w("Every criterion is met. This pull request should be approved.")'),
    (R, "a ticked box in the issue is not said to be no evidence", '"TICKED. That is somebody\'s tick, and it is not evidence" if c["ticked"] else "not ticked"', '"ticked" if c["ticked"] else "not ticked"'),
    (R, "the order of the findings in the file changes the report", '        self.findings = [by_number[c["number"]] for c in self.criteria]', '        self.findings = list(by_number.values())'),
    (R, "the order of the citations in the file changes the report", '        return sorted(found)', '        return found'),
    (R, "a file that is not the tool's is written over by --out or --log", '            if not ok:\n                raise Stopped("%s names a file that is there already and was not written by this program', '            if False:\n                raise Stopped("%s names a file that is there already and was not written by this program'),
    (R, "the records or the findings can be written over", '    if any(same_file(o, i) for o in outputs for i in inputs) or', '    if False or'),
    (R, "a file in a folder named tests is not a test", "any(part.casefold() in TEST_DIRS for part in parts[:-1]) or", "False or"),
    (R, "any file whose name has \"test\" in it is a test", "any(fnmatch.fnmatchcase(parts[-1], pattern) for pattern in TEST_NAMES)", "\"test\" in parts[-1]"),
    (R, "the same line can be cited twice for one criterion", "or len(set(numbers)) != len(numbers):", "or False:"),
    (S, "a repository that is not on the allowlist is read", 'found = sorted(set(row for row in listed if row.split("/", 1)[1].casefold() == name.casefold()))', 'found = sorted(set(row for row in listed if row.split("/", 1)[1].casefold() == name.casefold())) or ["made-up-org/shop"]'),
    (S, "a pull request's number is taken as an issue", '    if "pull_request" in raw_issue:', '    if False:'),
    (S, "the pull request's own description is kept in the copy", '"mentions_issue": mentions(', '"body": pull.get("body"), "mentions_issue": mentions('),
    (S, "the words of reviews are kept in the copy", '"reviews": len(states), "approvals"', '"review_words": [str(row.get("body")) for row in raw["reviews"]], "reviews": len(states), "approvals"'),
    (S, "the owner's name is printed", 'say("Repository:   [owner]/%s (the owner\'s name is on the allowlist and is not printed or saved)" % name)', 'say("Repository:   %s" % full)'),
    (S, "added lines are numbered from the wrong place", "            old, new = int(start.group(1)), int(start.group(2))", "            old, new = int(start.group(1)), int(start.group(2)) + 1"),
    (S, "lines taken out are numbered as lines of the new file", '            removed.append([old, lines_of(row[1:].replace("\\r", "?"))[0]])', '            removed.append([new, lines_of(row[1:].replace("\\r", "?"))[0]])'),
    (S, "what follows a carriage return in a changed line is dropped", '            added.append([new, lines_of(row[1:].replace("\\r", "?"))[0]])', '            added.append([new, lines_of(row[1:])[0]])'),
    (S, "a line that was cut does not say so", '        made.append(line if len(line) <= 300 else line[:292] + " [cut]")', '        made.append(line[:300])'),
    (S, "fewer lines than GitHub says the file changes are taken as the whole file", '    if (counts["additions"] is not None and counts["additions"] != len(parsed[0])) or (counts["deletions"] is not None and counts["deletions"] != len(parsed[1])):', '    if False:'),
    (S, "a pull request answer that does not say how many files it changes is copied", "    if not a_count(counted):", "    if False:"),
    (S, "an unchanged line of a patch moves no line number", '        elif row.startswith(" ") or row == "":\n            old, new = old + 1, new + 1', '        elif row.startswith(" ") or row == "":\n            pass'),
    (S, "a patch that is not a diff is read as if it were", "        elif old is None:\n            if row.strip():\n                return None", "        elif old is None:\n            continue"),
    (S, "a file GitHub gives no lines for is kept as readable", '    if parsed is None:\n        return dict(counts, path=path, status=status, readable=False,', '    if parsed is None:\n        return dict(counts, path=path, status=status, readable=True,'),
    (S, "a file name with .. or markup or words in it is kept and printed", '    if (not isinstance(path, str) or not PATH.fullmatch(path) or ".." in path.split("/") or len(path) > 300', '    if (not isinstance(path, str)'),
    (S, "a file name that holds the owner's name is kept", '            or re.search(r"(?i)(?<![A-Za-z0-9-])%s(?![A-Za-z0-9-])" % re.escape(owner), path)):', '            or False):'),
    (S, "a copy is saved though no two readings in a row agree", "        if attempt >= 2 and readings[-1][1] == readings[-2][1]:", "        if attempt >= 2:"),
    (S, "the records are made from the first reading, which may be the one that was not whole", "    raw, first, _ = readings[-1]", "    raw, first, _ = readings[0]"),
    (S, "a list of changed files that leaves one out is saved", "    if counted != len(files):", "    if False:"),
    (S, "only the first page of changed files is read", "        if not body:\n            return rows\n        rows += body", "        return body"),
    (S, "a review posted by someone does not change the snapshot", '"reviews": {"each": sorted([str(row.get("id")), str(row.get("state"))] for row in reviews)},', '"reviews": {"each": []},'),
    (S, "a comment posted by someone does not change the snapshot", '"labels": labels(as_issue), "comments": as_issue.get("comments"),', '"labels": labels(as_issue), "comments": None,'),
    (S, "a new commit does not change the snapshot", '"merged": raw_pull["merged"], "head": head["sha"],', '"merged": raw_pull["merged"], "head": None,'),
    (S, "a change to the issue's text does not change the snapshot", '"title": digest(raw_issue.get("title")), "body": digest(raw_issue.get("body")), "labels": labels(raw_issue)', '"title": digest(raw_issue.get("title")), "body": None, "labels": labels(raw_issue)'),
    (S, "the output is not searched for the token", "if any(secret and secret in text for secret in secrets):", "if False:"),
    (S, "an owner's name found in a live output does not stop it", "if args.source == \"live\" and owner and re.search(", "if False and owner and re.search("),
    (S, "a made-up clock is allowed for a real copy", 'if args.source != "fake":\n                raise Refused("--pretend-now', 'if False:\n                raise Refused("--pretend-now'),
    (S, "a file that is not a records file is written over", 'if not ok:\n            raise Refused("--out names a file that is there already and is not a records file', 'if False:\n            raise Refused("--out names a file that is there already and is not a records file'),
    (S, "a log is written over a file that is not this program's log", '        if not ok:\n            raise Refused("--log names a file that is there already', '        if False:\n            raise Refused("--log names a file that is there already'),
    (S, "a request is sent as a POST with a body", 'request = urllib.request.Request(url, method="GET")', 'request = urllib.request.Request(url, data=b"{}", method="POST")'),
    (S, "redirects are followed, so the token could go elsewhere", "return urllib.request.build_opener(NoRedirect)", "return urllib.request.build_opener()"),
    (S, "the output says every request was a read whatever was sent", 'return bool(self.sent) and all(method.startswith("GET") and body is False for method, _, body in self.sent)', "return True"),
    (S, "what GitHub says in refusing is read and could be shown", 'status, raw = err.code, b""', "status, raw = err.code, err.read()"),
    (S, "the pull request's files are fetched and run", "import urllib.request", "import urllib.request\nimport subprocess"),
]


def main():
    sources = {}
    for name in (R, S):
        with open(os.path.join(SKILL, name), encoding="utf-8") as f:
            sources[name] = f.read()
    with open(os.path.join(SKILL, "tests", "test_review.py"), "rb") as f:
        tests_sha = hashlib.sha256(f.read()).hexdigest()
    print("Planted bugs: does the test set of the pull-request review workflow notice each one?")
    print("review.py sha256 %s. sync.py sha256 %s." % tuple(hashlib.sha256(sources[n].encode("utf-8")).hexdigest() for n in (R, S)))
    print("tests/test_review.py sha256 %s." % tests_sha)
    print("Each bug is planted in a copy of the skill in a temporary folder. The real skill is not changed. No network is used.")
    print("")
    clean = run(None, None)
    print("  With no bug planted: %s" % ("every test passes (%s)" % clean[1] if clean[0] else "THE TESTS FAIL (%s): nothing below means anything" % clean[1]))
    missed = 0
    for number, (name, what, old, new) in enumerate(BUGS, 1):
        if sources[name].count(old) != 1:
            print("  %2d. [%s] %s: COULD NOT BE PLANTED (the line to change is there %d times)" % (number, name, what, sources[name].count(old)))
            missed += 1
            continue
        passed, said = run(name, sources[name].replace(old, new))
        missed += passed
        print("  %2d. [%s] %s: %s" % (number, name, what, "NOT NOTICED: every test still passes" if passed else "noticed (%s)" % said))
    print("")
    print("%d bugs planted. Noticed: %d. Not noticed, or not planted: %d." % (len(BUGS), len(BUGS) - missed, missed))
    print("What this shows: for these %d ways of breaking the two programs, a test fails. It does not show that no other way exists." % len(BUGS))
    return 1 if missed or not clean[0] else 0


def run(name, source):
    folder = tempfile.mkdtemp(prefix="gtq-planted-")
    try:
        copy = os.path.join(folder, "skill")
        shutil.copytree(SKILL, copy, ignore=shutil.ignore_patterns("__pycache__", ".claude"))
        if name:
            with open(os.path.join(copy, name), "w", encoding="utf-8") as f:
                f.write(source)
        done = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", os.path.join(copy, "tests")], capture_output=True, text=True, cwd=copy)
        last = [line for line in done.stderr.strip().split("\n") if line.strip()]
        ran = [line for line in last if line.startswith("Ran ")]
        return done.returncode == 0, "%s: %s" % (ran[0].split(" in ")[0] if ran else "the tests did not run", last[-1] if last else "")
    finally:
        shutil.rmtree(folder, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
