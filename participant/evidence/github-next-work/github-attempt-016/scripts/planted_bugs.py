#!/usr/bin/env python3
"""Do the tests of the next-issue workflow notice when a safeguard or a rule is taken out? For each line below, a COPY
of the skill is made in a temporary folder, one thing in the copy is broken, and the copy's tests are run. A bug the
tests do not notice is reported as NOT NOTICED. The real skill is never changed. No network: the tests use the
made-up GitHub.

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
SKILL = os.path.join(PARTICIPANT, "skills", "github-next-work")
R, S = "rank.py", "sync.py"

BUGS = [
    (R, "a closed issue is ranked", 'if issue["state"] == "closed":\n            return "`state` is closed', 'if False:\n            return "`state` is closed'),
    (R, "a pull request is ranked as an issue", 'if issue["pull"]:', 'if False:'),
    (R, "a blocked issue is ranked with the rest", 'elif any(b["blocking"] for b in self.blockers(number)):', 'elif False:'),
    (R, "an issue assigned to someone else is ranked with the rest", 'elif self.issues[number]["assignees"]["others"] and not self.issues[number]["assignees"]["me"]:', 'elif False:'),
    (R, "a blocker that is not in the copy does not block", 'found.append({"number": other, "blocking": True, "words": "CANNOT CHECK', 'found.append({"number": other, "blocking": False, "words": "CANNOT CHECK'),
    (R, "a closed blocker still blocks", 'found.append({"number": other, "blocking": False, "undone": undone,', 'found.append({"number": other, "blocking": True, "undone": undone,'),
    (R, "a blocker closed without being done is not said to be", 'undone = blocker["state_reason"] in NOT_DONE or (blocker["pull"] and blocker["pull_merged"] is False)', 'undone = False'),
    (R, "GitHub's own count of open blockers does not block", 'if native and native["open"]:', 'if False:'),
    (R, "an issue blocked and also someone else's does not say the second", '        if r.also_theirs(number):\n            w("- ALSO ASSIGNED', '        if False:\n            w("- ALSO ASSIGNED'),
    (R, "an issue made after the copy was taken is ranked", '        if late:\n            raise Stopped(', '        if False:\n            raise Stopped('),
    (R, "a clock value written loosely is accepted", '        if not a_time(text):\n            raise ValueError', '        if False:\n            raise ValueError'),
    (R, "a record that says a field could not be read, and gives it, is accepted", 'and not ("milestone" in c["unread"] and stone is not None)', 'and True'),
    (R, "a log is written over a file that is not this program's log", '        if not mine:\n            raise Stopped("--log names a file that is there already', '        if False:\n            raise Stopped("--log names a file that is there already'),
    (R, "a milestone inside its due day is called overdue", 'elif delta > datetime.timedelta(hours=-24):', 'elif False:'),
    (R, "the recommendation does not say what the clock value is worth", ' **If that is not the present time, the check for a stale copy below means nothing.**', ''),
    (R, "a field that changed is given as the reason for a move it did not cause", 'elif is_why(name, standing(before, number), standing(after, number)):', 'elif True:'),
    (R, "a ranked issue does not say which blocked issues wait for it", '    if waiting:\n        w("- Shown, and not used: %s wait', '    if False:\n        w("- Shown, and not used: %s wait'),
    (R, "an open blocker does not block", '"blocking": True, "words": "the text (`body`) names it, and its `state` is open', '"blocking": False, "words": "the text (`body`) names it, and its `state` is open'),
    (R, "an issue that names itself as its blocker is not blocked", '"blocking": True, "words": "the text (`body`) has a \\"Blocked by\\" line that names the issue itself', '"blocking": False, "words": "the text (`body`) has a \\"Blocked by\\" line that names the issue itself'),
    (R, "a \"blocked by\" line that cannot be read is ignored", 'if issue["blocked_by_unreadable"]:', 'if False:'),
    (R, "the label that means blocked is ignored", 'if label is not None and plain(label) in', 'if False and plain(label) in'),
    (R, "a closed milestone's date is used as if pending", 'return stone["due_on"] if stone and stone["state"] == "open" else None', 'return stone["due_on"] if stone else None'),
    (R, "a copy is never stale", 'self.stale = now - self.copied > datetime.timedelta(hours=LIMIT_HOURS)', 'self.stale = False'),
    (R, "a copy exactly 24 hours old is stale", 'self.stale = now - self.copied > datetime.timedelta(hours=LIMIT_HOURS)', 'self.stale = now - self.copied >= datetime.timedelta(hours=LIMIT_HOURS)'),
    (R, "a stale copy costs no confidence", 'return self.missing(number) + (["the local copy is stale (`copied_at`)"] if self.stale else [])', 'return self.missing(number)'),
    (R, "the stale warning is left off the excluded issues", '" WARNING: " + r.stale_words() + "." if r.stale else ""))', '""))'),
    (R, "the stale warning is left off the recommendation itself", '        if r.stale:\n            w("")\n            w("WARNING: %s." % r.stale_words())\n    w("")\n    w("## The issue with the most reactions")', '    w("")\n    w("## The issue with the most reactions")'),
    (R, "a missing assignee is not reported", 'if not issue["assignees"]["me"] and not issue["assignees"]["others"]:\n            gone.append', 'if False:\n            gone.append'),
    (R, "a label that is not on the list is not reported as missing", 'if self.best_label(number)[0] is None:\n            gone.append', 'if False:\n            gone.append'),
    (R, "a missing milestone is not reported", 'gone.append("`milestone` is not set")', 'pass'),
    (R, "confidence never reaches low", 'return LEVELS[min(len(self.because(number)), 2)]', 'return LEVELS[min(len(self.because(number)), 1)]'),
    (R, "the milestone's date does not order anything", 'return (0, due) if due else (1, "")', 'return (1, "")'),
    (R, "a date far in the future sorts after no date at all", 'return (0, due) if due else (1, "")', 'return due or "9999"'),
    (R, "labels do not order anything", 'return len(self.priority) if place is None else place', 'return 0'),
    (R, "who it is assigned to does not order anything", 'return 0 if issue["assignees"]["me"] else 1', 'return 0'),
    (R, "age does not order anything", '            return issue["created_at"]', '            return ""'),
    (R, "reactions order the issues though the rules file does not ask", 'self.order = tuple(rules["order"]) + ("number",)', 'self.order = ("reactions",) + tuple(rules["order"]) + ("number",)'),
    (R, "the order follows the order of the issues in the file", 'for number in sorted(self.issues):', 'for number in self.issues:'),
    (R, "a title is written into the recommendation", 'w("### %d. %s" % (place, tag(number)))', 'w("### %d. %s %s" % (place, tag(number), r.issues[number]["title"]))'),
    (R, "the computer's clock is read when no clock value is given", 'ranking = Ranking(data, rules, parse_now(args.now))', 'ranking = Ranking(data, rules, parse_now(args.now) if args.now else datetime.datetime.utcnow().replace(microsecond=0))'),
    (R, "rules for another repository are accepted", 'if rules["repository"] != data["repository"]["name"]:', 'if False:'),
    (R, "a file that is not the tool's is written over by --out", 'if not ok:\n            raise Stopped("--out names a file that is there already and was not written by this program', 'if False:\n            raise Stopped("--out names a file that is there already and was not written by this program'),
    (R, "the records or the rules can be written over", 'if any(same_file(o, i) for o in outputs for i in inputs) or', 'if False or'),
    (R, "the most-reacted issue is looked for among closed issues too", 'if not self.excluded_why(n) and self.issues[n]["reactions"] and', 'if self.issues[n]["reactions"] and'),
    (R, "a label with a symbol added counts as the label on the priority list", 'have = [exact(name) for name in self.issues[number]["labels"]]', 'have = [plain(name) for name in self.issues[number]["labels"]]'),
    (R, "capitals in a label stop it matching the priority list", 'have = [exact(name) for name in self.issues[number]["labels"]]', 'have = list(self.issues[number]["labels"])'),
    (R, "the comparison gives no reason when a blocker changed", '                    if name == "`state`":\n                        told = True', '                    if False:\n                        told = True'),
    (R, "a reason is written without its field", 'return "`assignees` is empty: it is assigned to nobody" if not who["others"]', 'return "it is assigned to nobody" if not who["others"]'),
    (R, "issues that would rank above the recommendation are not shown beside it", 'ahead = [n for n in r.blocked + r.theirs if r.sort_key(n) < r.sort_key(top)]', 'ahead = []'),
    (R, "the tie-break is not said to be one", 'return " The two are equal on %s, so this is the tie-break." % ", ".join(equal) if equal else ""', 'return ""'),
    (R, "the blocker is not named", 'w("- %s %s: %s." % ("BLOCKED BY" if b["blocking"] else "No longer blocked by", tag(b["number"]), b["words"]))', 'w("- %s: %s." % ("BLOCKED" if b["blocking"] else "No longer blocked", b["words"]))'),
    (S, "a repository that is not on the allowlist is read", 'found = sorted(set(row for row in listed if row.split("/", 1)[1].casefold() == name.casefold()))', 'found = sorted(set(row for row in listed if row.split("/", 1)[1].casefold() == name.casefold())) or ["made-up-org/roadmap"]'),
    (S, "an issue's text is kept in the local copy", '"blocked_by": blocked_by, "blocked_by_unreadable": unreadable,', '"blocked_by": blocked_by, "body": row.get("body"), "blocked_by_unreadable": unreadable,'),
    (S, "account ids are kept in the local copy", '"assignees": {"me": me in ids, "others": len(ids - {me})}', '"assignees": {"me": me in ids, "others": len(ids - {me}), "ids": sorted(ids)}'),
    (S, "the owner's name is printed", 'say("Repository: [owner]/%s (the owner\'s name is on the allowlist and is not printed or saved)" % name)', 'say("Repository: %s" % full)'),
    (S, "closed issues are not copied, so a closed blocker looks missing", '{"state": "all", "sort": "created"', '{"state": "open", "sort": "created"'),
    (S, "only the first page of issues is read", '        rows += body\n    else:', '        rows += body\n        break\n    else:'),
    (S, "reading stops at a page that is not full, so a server that gives fewer at a time is cut short", '        if not body:                 # read until', '        if len(body) < PAGE and page > 1 or not body:                 # read until'),
    (S, "a copy is saved though no two listings in a row agree", '        if attempt >= 2 and listings[-1][1] == listings[-2][1]:', '        if attempt >= 2:'),
    (S, "the records are made from the first listing, which may be the one that was not whole", '    rows, first, held = listings[-1]', '    rows, first, held = listings[0]'),
    (S, "a list of issues that leaves out the pull requests is saved", '    if left_out:\n        raise Refused(', '    if False:\n        raise Refused('),
    (S, "a token that may not read pull requests is not told the cross-check was skipped", '    if pulls is None:\n        say("NOT CROSS-CHECKED', '    if False:\n        say("NOT CROSS-CHECKED'),
    (S, "it is not said that an earlier listing differed", '    if len(listings) > 2:\n        say("IT TOOK', '    if False:\n        say("IT TOOK'),
    (S, "a \"blocked by\" line that cannot be read is dropped", '        unreadable += bad', '        unreadable += 0'),
    (S, "\"unblocked by\" and \"blocked by\" in the middle of a sentence are read as blocked", 'BLOCK_LINE = re.compile(r"[\\s>*_~`#+-]*blocked', 'BLOCK_LINE = re.compile(r".*blocked'),
    (S, "\"Blocked by: none\" blocks", '        if NOT_ANY.fullmatch(rest):\n            continue', '        if False:\n            continue'),
    (S, "a line inside an HTML comment is read", 'text = HTML_COMMENT.sub(" ", text if isinstance(text, str) else "")', 'text = text if isinstance(text, str) else ""'),
    (S, "a hidden character hides a \"Blocked by\" line", 'line = "".join(ch for ch in line if not (unicodedata.category(ch) in ("Cf", "Cc") and ch != "\\t"))', 'line = line'),
    (S, "only the first number on a \"Blocked by\" line is read", '        for token in re.split(', '        for token in rest.split()[:1] if False else re.split(') if False else (S, "numbers after the first on a \"Blocked by\" line are dropped", '            if number:\n                found.append(int(number.group(1)))', '            if number and not found:\n                found.append(int(number.group(1)))'),
    (S, "the snapshot takes in what GitHub gives differently each time, so an untouched repository is refused", 'kept = {row["number"]: essence(row) for row in rows}', 'kept = {row["number"]: row for row in rows}'),
    (S, "the snapshot leaves out an issue's title", '"title": digest(row.get("title")), ', ''),
    (S, "the snapshot leaves out an issue's text", '"body": digest(row.get("body")),', '"body": None,'),
    (S, "the snapshot leaves out the labels", '"labels": sorted(str(label.get("name") if isinstance(label, dict) else label) for label in row.get("labels") or [] if isinstance(label, (dict, str))),', '"labels": [],'),
    (S, "a refusal for a change does not say where", '"; ".join(said[:8])', '""'),
    (S, "a log can be written over the allowlist", 'if same_file(args.out, args.allowlist) or (args.log and same_file(args.log, args.allowlist)):', 'if same_file(args.out, args.allowlist):'),
    (S, "a log is written over a file that is not this program's log", '        if not ok:\n            raise Refused("--log names a file that is there already', '        if False:\n            raise Refused("--log names a file that is there already'),
    (S, "any words GitHub gives as the reason an issue was closed are kept", 'row["state_reason"] if row.get("state_reason") in REASONS else None', 'row.get("state_reason")'),
    (S, "GitHub's own count of blockers is not copied", "native = {\"open\": summary[\"blocked_by\"], \"total\": summary[\"total_blocked_by\"]}", "native = None"),
    (S, "an issue with no text in GitHub's answer stops the copy with an error", 'blockers_in(row.get("body"), full)', 'blockers_in(row["body"], full)'),
    (S, "an issue of another repository is read as a blocker of this one", '% re.escape(full), re.I)', '% "[^/]+/[^/]+", re.I)'),
    (S, "a milestone that cannot be read is recorded as no milestone", '        milestone = None\n        unread.append("milestone")', '        milestone = None'),
    (S, "the output is not searched for the token", 'if any(secret and secret in text for secret in secrets):', 'if False:'),
    (S, "a made-up clock is allowed for a real copy", 'if args.source != "fake":\n                raise Refused("--pretend-now', 'if False:\n                raise Refused("--pretend-now'),
    (S, "a file that is not a records file is written over", 'if not ok:\n            raise Refused("--out names a file that is there already and is not a records file', 'if False:\n            raise Refused("--out names a file that is there already and is not a records file'),
    (S, "a request is sent as a POST with a body", 'request = urllib.request.Request(url, method="GET")', 'request = urllib.request.Request(url, data=b"{}", method="POST")'),
    (S, "redirects are followed, so the token could go elsewhere", 'return urllib.request.build_opener(NoRedirect)', 'return urllib.request.build_opener()'),
    (S, "the output says every request was a read whatever was sent", 'return bool(self.sent) and all(method.startswith("GET") and body is False for method, _, body in self.sent)', 'return True'),
    (S, "an owner's name found in a live output does not stop it", 'if args.source == "live" and owner and re.search(', 'if False and owner and re.search('),
    (S, "what GitHub says in refusing is read and could be shown", 'status, raw = err.code, b""', 'status, raw = err.code, err.read()'),
]


def main():
    sources = {}
    for name in (R, S):
        with open(os.path.join(SKILL, name), encoding="utf-8") as f:
            sources[name] = f.read()
    with open(os.path.join(SKILL, "tests", "test_next_work.py"), "rb") as f:
        tests_sha = hashlib.sha256(f.read()).hexdigest()
    print("Planted bugs: does the test set of the next-issue workflow notice each one?")
    print("rank.py sha256 %s. sync.py sha256 %s." % tuple(hashlib.sha256(sources[n].encode("utf-8")).hexdigest() for n in (R, S)))
    print("tests/test_next_work.py sha256 %s." % tests_sha)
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
