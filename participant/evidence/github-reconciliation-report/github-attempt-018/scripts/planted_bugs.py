#!/usr/bin/env python3
"""Do the tests of the reconciliation report notice when a safeguard or a rule is taken out? For each line below, a
COPY of the skill is made in a temporary folder, one thing in the copy is broken, and the copy's tests are run. A
bug the tests do not notice is reported as NOT NOTICED. The real skill is never changed. No network: the tests use
the made-up GitHub.

    python3 -B planted_bugs.py            prints the record
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PARTICIPANT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
SKILL = os.path.join(PARTICIPANT, "skills", "github-reconciliation-report")
R = "reconcile.py"

BUGS = [
    # the states
    ("an item checked exactly on the limit is called stale", 'made["age"] > self.limit_days * 86400', 'made["age"] >= self.limit_days * 86400'),
    ("an item with no readable time of last check is called fresh", 'made["over"] = made["age"] is None or', 'made["over"] = made["age"] is not None and'),
    ("a closed issue is counted as mapped", '        if body["state"] == "closed":', '        if False:'),
    ("an item past the limit is not called stale", '        if made["over"]:\n            return dict(made, state="stale"', '        if False:\n            return dict(made, state="stale"'),
    ("an issue that is not there is counted as a failed fetch", '        if status in (404, 410):\n            entry["answer"]', '        if False:\n            entry["answer"]'),
    ("the limit in the rules file is ignored", '    return data["stale_after_days"]', '    return 14'),
    ("a number written as text is taken as a number", 'or not a_count(number, 1):', 'or not (a_count(number, 1) or str(number).isdigit()):'),
    ("true is taken as the number 1", 'return isinstance(value, int) and not isinstance(value, bool) and', 'return isinstance(value, int) and'),
    ("a 200 answer with another issue's number is accepted", ' and body["number"] == number and ', ' and '),
    ("a 200 answer whose number is true is taken as issue 1", 'a_count(body.get("number"), 1) and ', ''),
    ("a 200 answer from another repository is accepted", ' and body["repository_url"].casefold().endswith(here))', ')'),
    ("a 200 answer that does not say its repository is accepted", '\n                and isinstance(body.get("repository_url"), str) and body["repository_url"].casefold().endswith(here))', ')'),
    ("a pull request is reported as an issue", 'made["kind"] = "pull request" if "pull_request" in body else "issue"', 'made["kind"] = "issue"'),
    ("a closed item that is also old does not say so", 'return dict(made, state="closed", also=[old + " It would be stale if the issue were open."] if made["over"] else [],', 'return dict(made, state="closed", also=[],'),
    ("two items on one issue are not said to share it", '''f["shared_with"] = [other for other in by_issue[(f["repository"].casefold(), f["number"])] if other != f["id"]]''', 'f["shared_with"] = []'),
    ("whatever GitHub gives as the reason for closing is used", 'why = body.get("state_reason") if body.get("state_reason") in ("completed", "not_planned", "duplicate") else None', 'why = body.get("state_reason")'),
    # a moved issue
    ("a repository that is not on the allowlist is named when an issue moved to it", '"reason": lead + " It points to a repository that is NOT on the allowlist. It is not named here, and it was not asked anything."',
     '"reason": lead + " It points to a repository that is NOT on the allowlist: %s." % by_name.group(1)'),
    ("an address a redirect points to is written though it could not be read", '"reason": lead + " Where it points could not be read as the address of an issue. It is not written here."',
     '"reason": lead + " It points to %s." % where'),
    ("a redirect back to the same issue is called a move to another number", 'if new.casefold() == short.casefold() and new_number == number:', 'if False:'),
    ("a temporary redirect is not said to be one", '" This status means a temporary redirect, so it may not be a transfer." if status in (302, 307) else ""', '""'),
    ("a repository off the allowlist is named when the work file names it", '" · recorded as number #%d of a repository that is not on the allowlist" % f["number"]', '" · recorded as `%s` #%d, not on the allowlist" % (f["repository"], f["number"])'),
    ("an age just over the limit is shown as the limit", 'exact=limit < seconds < limit + 3600', 'exact=False'),
    ("a redirect's address is read loosely, so what follows it is passed over", 'MOVED_BY_NAME.fullmatch(where)', 'MOVED_BY_NAME.match(where)'),
    ("the moved-to repository is written as the redirect spells it", 'new = listed[by_name.group(1).casefold()].split("/", 1)[1]', 'new = by_name.group(1).split("/", 1)[1]'),
    ("redirects are followed, so the token could go elsewhere", 'return urllib.request.build_opener(NoRedirect)', 'return urllib.request.build_opener()'),
    # the allowlist, and what is sent
    ("a repository that is not on the allowlist is read", 'full = self.allowed.get(key)', 'full = self.allowed.get(key) or "made-up-" + "org/%s" % name'),
    ("the issues of a repository that could not be read are asked for all the same", '        if problem:\n            return dict(made, state="failed to fetch", error_class=problem', '        if problem and full is None:\n            return dict(made, state="failed to fetch", error_class=problem'),
    ("a repository that answers with a redirect is treated as read", "                elif status in REDIRECTS:\n                    entry[\"answer\"] = \"a redirect (%d), not followed\" % status\n                    self.repos[key] = (full, E_REPO_MOVED,", "                elif status in REDIRECTS:\n                    entry[\"answer\"] = \"a redirect (%d), not followed\" % status\n                    self.repos[key] = (full, None,"),
    ("a rejected token does not stop the run", 'made["log"], made["asked"], made["status"] = entry["line"], True, status\n        if status == 401:', 'made["log"], made["asked"], made["status"] = entry["line"], True, status\n        if False:'),
    ("a request is sent as a POST with a body", 'request = urllib.request.Request(API + path, method="GET")', 'request = urllib.request.Request(API + path, data=b"{}", method="POST")'),
    ("a request that was not a plain GET does not stop the report", 'return all(method.startswith("GET") and body is False for method, _, body in self.sent if method != "?")', 'return True'),
    ("what GitHub says in refusing is read", 'status, raw = err.code, b""', 'status, raw = err.code, err.read()'),
    ("a token with a space or a line ending in it is used", '    if not CREDENTIAL.fullmatch(token):', '    if False:'),
    # the inputs
    ("an identifier that is there twice is let through", '        if row["id"].casefold() in seen:', '        if False:'),
    ("an identifier that holds markup is let through", 'if not isinstance(row.get("id"), str) or not ITEM_ID.fullmatch(row["id"]):', 'if not isinstance(row.get("id"), str):'),
    ("a last check after the time of asking is let through", '        if seconds < 0:', '        if False:'),
    ("the times are read only when an item is reached, after GitHub has been asked", 'self.ages = {row["id"]: self.age(row) for row in items}', 'self.ages = type("Late", (), {"__getitem__": lambda _, k: self.age(next(r for r in items if r["id"] == k))})()'),
    ("rules with a field this program does not know are accepted", 'set(data) <= {"format", "stale_after_days", "note"} and ', ''),
    ("a name listed under two owners is chosen between", '        if name in found and found[name].casefold() != row.casefold():', '        if False:'),
    # the check that comes first
    ("a failed check still writes a report", '    if wrong:\n        raise Refused("THE CHECK THAT COMES FIRST FAILED', '    if False:\n        raise Refused("THE CHECK THAT COMES FIRST FAILED'),
    ("the check does not compare the items with the work file", '        if [f["id"] for f in self.found] != [row["id"] for row in self.items]:', '        if False:'),
    ("the check does not work the state out a second time", '            if f["state"] != state_from_facts(f):', '            if False:'),
    ("the check lets an exception through with no next action", '            elif f["state"] != "mapped" and not (f["reason"] and f["next"]):', '            elif False:'),
    ("the check lets a failed item through with no error class", '            elif (f["state"] == "failed to fetch" and not f["error_class"]) or', '            elif False or'),
    ("the second working-out calls a closed issue mapped", '    if f["issue_state"] == "closed":\n        return "closed"\n', ''),
    ("the second working-out cannot tell missing from moved", '    if f["status"] in (404, 410):\n        return "missing"', '    if f["status"] in (404, 410):\n        return "moved"'),
    # the files
    ("a file that is not the tool's is written over", '            if not ok:\n                raise Refused("the file %s is there already', '            if False:\n                raise Refused("the file %s is there already'),
    ("a file that only begins like the tool's heading is written over", 'lines[0].startswith(head + " · ") and lines[1] == "" and lines[2].startswith("**Written by a tool. Do not edit this file.**")', 'lines[0].startswith(head)'),
    ("a file name with markup is written into the report", '    return name if SAFE_NAME.fullmatch(name) else', '    return name if True else'),
    ("--out may have any name", 'if not SAFE_NAME.fullmatch(name) or not name.endswith(".md")', 'if not name.endswith(".md")'),
    ("a move that fails leaves the files already moved", '        for path, old in done:\n            try:', '        for path, old in []:\n            try:'),
    ("a folder that cannot be written is found only after GitHub was asked", '    if not os.path.isdir(folder) or not os.access(folder, os.W_OK):', '    if False:'),
    ("the work file, the rules or the allowlist can be written over", '        if any(same_file(path, read) for read in (args.work, args.rules, args.allowlist)):', '        if False:'),
    ("a history whose counts are not the counts of its items' states is accepted", '\n              and all(sum(1 for v in row["states"].values() if v == state) == n for state, n in row["counts"].items())', ''),
    ("a second run at the same time adds a second row", '[r for r in history if r["as_of"] != stamp] + [row]', 'history + [row]'),
    ("the trend shows every row, not the last five", 'upto[-TREND_ROWS:]', 'upto[-50:]'),
    ("the trend shows rows later than the report", '[r for r in history if r["as_of"] <= stamp]', 'history'),
    ("a row from another work file is compared item by item", '    elif previous["work"] != work_code:', '    elif False:'),
    ("the items that changed state are not listed", "changed = [(f[\"id\"], previous[\"states\"].get(f[\"id\"]), f[\"state\"]) for f in run.found if previous[\"states\"].get(f[\"id\"]) != f[\"state\"]]", "changed = []"),
    # what is never written
    ("the owner's name is written in the log", '"/repos/[owner]/%s" % full.split("/", 1)[1])', '"/repos/%s" % full)'),
    ("the owner's name in what is about to be written does not stop it", '        if any(whole_word(owner).search(held) for owner in owners):', '        if False:'),
    ("the token in what is about to be written does not stop it", '        if any(secret and secret in held for secret in secrets):', '        if False:'),
    ("the files are written before they are searched", '        files = cmd_report(args, conn, source)\n', '        files = cmd_report(args, conn, source)\n        write_all(files)\n'),
    ("an owner's name in an item's identifier is not refused at the start", '        if any(found.search(row["id"]) for row in items):', '        if False:'),
    ("an owner's name in a file's name is not refused", '        if found.search(os.path.basename(args.work)) or found.search(os.path.basename(args.out)):', '        if False:'),
    ("an owner named like a word of the report is let through, and every run then stops", '        if found.search(own_text):', '        if False:'),
    ("a hyphen after the owner's name hides it from the search", 'return re.compile(r"(?i)(?<![A-Za-z0-9])%s(?![A-Za-z0-9])" % re.escape(owner))', 'return re.compile(r"(?i)(?<![A-Za-z0-9-])%s(?![A-Za-z0-9-])" % re.escape(owner))'),
]


def main():
    with open(os.path.join(SKILL, R), encoding="utf-8") as f:
        source = f.read()
    with open(os.path.join(SKILL, "tests", "test_reconcile.py"), "rb") as f:
        tests_sha = hashlib.sha256(f.read()).hexdigest()
    print("Planted bugs: does the test set of the reconciliation report notice each one?")
    print("reconcile.py sha256 %s." % hashlib.sha256(source.encode("utf-8")).hexdigest())
    print("tests/test_reconcile.py sha256 %s." % tests_sha)
    print("Each bug is planted in a copy of the skill in a temporary folder. The real skill is not changed. No network is used.")
    print("")
    clean = run(None)
    print("  With no bug planted: %s" % ("every test passes (%s)" % clean[1] if clean[0] else "THE TESTS FAIL (%s): nothing below means anything" % clean[1]))
    missed = 0
    for number, (what, old, new) in enumerate(BUGS, 1):
        if source.count(old) != 1:
            print("  %2d. %s: COULD NOT BE PLANTED (the line to change is there %d times)" % (number, what, source.count(old)))
            missed += 1
            continue
        passed, said = run(source.replace(old, new))
        missed += passed
        print("  %2d. %s: %s" % (number, what, "NOT NOTICED: every test still passes" if passed else "noticed (%s)" % said))
    print("")
    print("%d bugs planted. Noticed: %d. Not noticed, or not planted: %d." % (len(BUGS), len(BUGS) - missed, missed))
    print("What this shows: for these %d ways of breaking the program, a test fails. It does not show that no other way exists." % len(BUGS))
    return 1 if missed or not clean[0] else 0


def run(source):
    folder = tempfile.mkdtemp(prefix="gtq-planted-")
    try:
        copy = os.path.join(folder, "skill")
        shutil.copytree(SKILL, copy, ignore=shutil.ignore_patterns("__pycache__", ".claude"))
        if source is not None:
            with open(os.path.join(copy, R), "w", encoding="utf-8") as f:
                f.write(source)
        done = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", os.path.join(copy, "tests")], capture_output=True, text=True, cwd=copy)
        last = [line for line in done.stderr.strip().split("\n") if line.strip()]
        ran = [line for line in last if line.startswith("Ran ")]
        return done.returncode == 0, "%s: %s" % (ran[0].split(" in ")[0] if ran else "the tests did not run", last[-1] if last else "")
    finally:
        shutil.rmtree(folder, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
