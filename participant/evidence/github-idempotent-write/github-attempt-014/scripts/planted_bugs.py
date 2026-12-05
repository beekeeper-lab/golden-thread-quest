#!/usr/bin/env python3
"""Plants one bug at a time in a COPY of write.py and runs the tests against the copy. A bug the tests
do not notice is a hole in the tests. The real files are never changed: every copy is in a temporary folder, with its
own copy of the fixtures and the tests.

Each bug is one piece of write.py replaced by another. A piece not found exactly once means the bug could not be planted,
and the script says so and fails. A bug counts as caught only if every test ran against the copy and one failed.

THE LIST IS ONE SOMEBODY CHOSE. "All caught" means these were caught. It is not a measure of the tests.

Run from anywhere:  python3 -B scripts/planted_bugs.py      Writes logs/planted-bugs.txt at the end.
"""
import concurrent.futures
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)
PARTICIPANT = os.path.abspath(os.path.join(ATTEMPT, "..", "..", ".."))
SKILL = os.path.join("skills", "github-idempotent-write")

BUGS = [
    ('write.py', 'a request may hold other keys',
     '    if not isinstance(data, dict) or set(data) != {"repository", "key", "title", "body", "labels", "comment"}:',
     '    if not isinstance(data, dict):'),
    ('write.py', 'a list of issues is accepted',
     '    if isinstance(data, list) or (isinstance(data, dict) and ("issues" in data or isinstance(data.get("key"), list))):',
     '    if False:'),
    ('write.py', 'a key of any shape is accepted',
     '    if not isinstance(data["key"], str) or not KEY.fullmatch(data["key"]):',
     '    if not isinstance(data["key"], str):'),
    ('write.py', 'a title of any shape is accepted',
     '    if not good_text(data["title"], MAX_TITLE, False) or not data["title"] or MARKUP.search(data["title"]):',
     '    if False:'),
    ('write.py', 'a body may carry a mark of its own',
     'value == value.strip() and "<!--" not in value and "-->" not in value and',
     'value == value.strip() and'),
    ('write.py', 'text may hold an @',
     ' and "@" not in unicodedata.normalize("NFKC", value)',
     ''),
    ('write.py', 'an empty comment is accepted',
     '    if not good_text(data["comment"], MAX_COMMENT, True) or not data["comment"]:',
     '    if not good_text(data["comment"], MAX_COMMENT, True):'),
    ('write.py', 'the same label may be named twice',
     '    if len(set(row.lower() for row in labels)) != len(labels):',
     '    if False:'),
    ('write.py', 'text shaped like a secret is published',
     '        if private:\n            raise Refused("THE %s HOLDS SOMETHING SHAPED LIKE A SECRET',
     '        if False:\n            raise Refused("THE %s HOLDS SOMETHING SHAPED LIKE A SECRET'),
    ('write.py', "the issue's text has no mark",
     '"issue_text": (data["body"] + "\\n\\n" + mark) if data["body"] else mark,',
     '"issue_text": data["body"] or "x",'),
    ('write.py', 'the comment has no mark',
     '"comment_text": data["comment"] + "\\n\\n" + COMMENT_MARK % data["key"],',
     '"comment_text": data["comment"],'),
    ('write.py', 'the mark is the same for every key',
     'ISSUE_MARK = "<!-- gtq-write-key: %s -->"',
     'ISSUE_MARK = "<!-- gtq-write-key: all%.0s -->"'),
    ('write.py', 'a write of any shape is sent',
     '        if not write_shape(method, path, body):\n            raise Refused("the only writes this workflow sends are one new issue, labels for that issue, and one comment on it")\n        self.sent.append',
     '        if False:\n            raise Refused("the only writes this workflow sends are one new issue, labels for that issue, and one comment on it")\n        self.sent.append'),
    ('write.py', 'an issue may be sent with labels in it',
     '        return set(body) == {"title", "body"} and',
     '        return {"title", "body"} <= set(body) and'),
    ('write.py', 'an issue may be sent with no mark',
     ' and re.search(r"<!-- gtq-write-key: [a-z0-9-]{3,40} -->\\Z", body["body"]) is not None',
     ''),
    ('write.py', 'a repository that is not on the allowlist is written to',
     '    if request["repository"].lower() not in allowed:',
     '    if False:'),
    ('write.py', 'an archived repository is written to',
     '    if repo["archived"] or not repo["has_issues"]:',
     '    if False:'),
    ('write.py', 'a label the repository does not have is asked for',
     '    if absent:\n        near =',
     '    if False:\n        near ='),
    ('write.py', 'an account that may only read is offered the labels',
     '    if request["labels"] and not writer:',
     '    if False:'),
    ('write.py', 'two issues with the key are not noticed',
     '    if len(with_key) > 1:',
     '    if False:'),
    ('write.py', 'the local record of an issue whose mark is gone is ignored',
     '    if found is None and remembered is not None:',
     '    if False:'),
    ('write.py', 'a local record that disagrees with GitHub is ignored',
     '    if found is not None and remembered is not None and remembered != found["number"]:',
     '    if False:'),
    ('write.py', 'an open issue with the same title does not stop a new one',
     '        if twins:',
     '        if False:'),
    ('write.py', 'a key on a pull request is taken',
     '        if found["pull"]:',
     '        if False:'),
    ('write.py', "a key on someone else's issue is taken",
     '        if found["by"] != me["id"]:',
     '        if False:'),
    ('write.py', 'a key on a closed issue is taken',
     '        if found["state"] != "open":',
     '        if False:'),
    ('write.py', 'an edited issue is taken as it is',
     '        if differs:\n            raise Refused("THE KEY %s IS ON ISSUE #%d, AND ITS %s NOT WHAT',
     '        if False:\n            raise Refused("THE KEY %s IS ON ISSUE #%d, AND ITS %s NOT WHAT'),
    ('write.py', 'two comments with the key are not noticed',
     '        if len(mine) > 1:\n            raise Refused("%d COMMENTS ON ISSUE',
     '        if False:\n            raise Refused("%d COMMENTS ON ISSUE'),
    ('write.py', "a comment by anyone with the mark counts as this write's",
     '        mine = [row for row in marked if row["by"] == me["id"]]',
     '        mine = list(marked)'),
    ('write.py', 'the mark is looked for only at the end of the text',
     '    return ISSUE_MARK % key in issue["body"]',
     '    return issue["body"].endswith(ISSUE_MARK % key) and issue["body"].count("\\n") < 4'),
    ('write.py', 'every label is sent though some are there',
     '"labels": sorted(row for row in request["labels"] if row not in found["labels"]),',
     '"labels": sorted(request["labels"]),'),
    ('write.py', 'only the first page of issues is read',
     '        if len(body) < PAGE:\n            return found',
     '        if True:\n            return found'),
    ('write.py', 'a list of 1000 issues is read as whole',
     '    raise Refused("there are %d or more of %s, which is as many as this workflow reads.',
     '    return found\n    raise Refused("there are %d or more of %s, which is as many as this workflow reads.'),
    ('write.py', 'an issue in the list that cannot be read is passed over',
     '            raise Refused("GitHub\'s list of the repository\'s issues holds one that could not be read, so nothing is assumed about the list")',
     '            continue'),
    ('write.py', 'a preview whose two reads differ is shown',
     '    if canonical(again) != canonical(proposal):',
     '    if False:'),
    ('write.py', 'an altered saved preview is confirmed',
     '    if genuine != saved.get("fingerprint") or genuine[:12] != code:',
     '    if False:'),
    ('write.py', 'another allowlist file is accepted at confirm',
     '    if before["allowlist"] != now["allowlist"]:',
     '    if False:'),
    ('write.py', 'steps that changed since the preview do not stop the run',
     '    if before["steps"] != now["steps"] or before["issue"] != now["issue"]:',
     '    if False:'),
    ('write.py', 'a repository that changed since the preview does not stop the run',
     '    if not said and before["snapshot"] != now["snapshot"]:\n        said.append',
     '    if False:\n        said.append'),
    ('write.py', 'a confirmation with no fingerprint is accepted',
     '    if not code:',
     '    if False:'),
    ('write.py', 'a confirmation with no name is accepted',
     '    if not name:',
     '    if False:'),
    ('write.py', 'a preview of another request file is confirmed',
     '    if before.get("request") != request["name"]:',
     '    if False:'),
    ('write.py', 'a changed request is confirmed',
     '    if (before["source"], before["source_sha"]) != (request["source"], request["source_sha"]):',
     '    if False:'),
    ('write.py', 'a fingerprint already written is written again',
     '    if status == "written":\n        return already_written(args, conn, request, code)',
     '    if False:\n        return already_written(args, conn, request, code)'),
    ('write.py', 'a used preview is confirmed again',
     '    if status != "open":',
     '    if False:'),
    ('write.py', 'a preview never expires',
     '    if age > datetime.timedelta(minutes=LIMIT_MINUTES):',
     '    if False:'),
    ('write.py', 'a preview is good for 16 minutes',
     'LIMIT_MINUTES = 15',
     'LIMIT_MINUTES = 16'),
    ('write.py', 'a request that no longer works out is confirmed',
     '    if differs:\n        raise Refused("the change is not the one that was previewed: %s. NOTHING WAS SENT.',
     '    if False:\n        raise Refused("the change is not the one that was previewed: %s. NOTHING WAS SENT.'),
    ('write.py', 'the issue is made again though it is there',
     '        if steps["issue"] == "there":\n            issue = {"number": proposal["issue"]["number"]',
     '        if False:\n            issue = {"number": proposal["issue"]["number"]'),
    ('write.py', 'a lost answer to the create is taken as not made, and the run goes on to say refused',
     '                if seen is None and answered in REFUSALS:',
     '                if seen is None:'),
    ('write.py', 'a lost answer to the create is not looked for',
     '                seen = settle(find_issue, lambda row: row is not None, "an issue with the key")',
     '                seen = None'),
    ('write.py', 'the create is sent again after a lost answer',
     '            answered, answer = send(conn, issues_path, {"title": request["title"], "body": request["issue_text"]})',
     '            answered, answer = send(conn, issues_path, {"title": request["title"], "body": request["issue_text"]})\n            if answered is None:\n                answered, answer = send(conn, issues_path, {"title": request["title"], "body": request["issue_text"]})'),
    ('write.py', 'the issue is not written down when it is made',
     '            save_key_record(args.state, request, "issue made", issue["number"], code)\n            save_json(run_file, result)',
     '            save_json(run_file, result)'),
    ('write.py', '--stop-after is ignored',
     '        if args.stop_after == step:',
     '        if False:'),
    ('write.py', 'the issue is not read again before the labels',
     '        if not (now_issue and carries(now_issue, key) and now_issue["state"] == "open"):',
     '        if False:'),
    ('write.py', 'labels already there are sent again',
     '        elif not missing:',
     '        elif False:'),
    ('write.py', 'accepted labels are not read back',
     '                if not has_all(read_one(conn, repository, issue["number"])):',
     '                if False:'),
    ('write.py', 'a lost answer to the labels is taken as done',
     '                if settle(lambda: read_one(conn, repository, issue["number"]), has_all, "every label asked for") is None:',
     '                if False:'),
    ('write.py', 'two comments with the key before the comment step are not noticed',
     '        if len(there) > 1:',
     '        if False:'),
    ('write.py', 'the comment is posted though it is there',
     '        if there:\n            comment_id = there[0]["id"]',
     '        if False:\n            comment_id = there[0]["id"]'),
    ('write.py', 'a lost answer to the comment is taken as done with nothing there',
     '                if seen is None:\n                    result["status"] = "stopped at the comment"',
     '                if False:\n                    result["status"] = "stopped at the comment"'),
    ('write.py', 'a read-back that says NO still ends ALL DONE',
     '        if not all(ok for _, ok in checks):',
     '        if False:'),
    ('write.py', 'two issues with the key at the end are not noticed',
     'len(with_key) == 1 and with_key[0]["number"] == issue["number"]),',
     'True),'),
    ('write.py', 'the labels are not read back at the end',
     'bool(final) and all(row in final["labels"] for row in request["labels"])),',
     'True),'),
    ('write.py', 'a stopped run leaves its preview open',
     '        saved["state"] = "stopped part way"\n        save_json(run_file, result)\n        save_json(preview_file, saved)\n        say("")\n        say("STOPPED ON PURPOSE',
     '        save_json(run_file, result)\n        save_json(preview_file, saved)\n        say("")\n        say("STOPPED ON PURPOSE'),
    ('write.py', 'a failed run leaves its preview open',
     '        saved["state"] = "stopped part way" if result["sent"] else "open"',
     '        saved["state"] = "open"'),
    ('write.py', 'a finished write is not written down as complete',
     '    record = save_key_record(args.state, request, "complete", issue["number"], code)',
     '    record = save_key_record(args.state, request, "issue made", issue["number"], code)'),
    ('write.py', 'not known ends with the exit code of a refusal',
     '        requests_line(conn)\n        return 3',
     '        requests_line(conn)\n        return 1'),
    ('write.py', 'a person-needs-to-look ends with exit code 0',
     '        requests_line(conn)\n        return 2',
     '        requests_line(conn)\n        return 0'),
    ('write.py', 'the stop on purpose ends with exit code 0',
     '        requests_line(conn)\n        return 4',
     '        requests_line(conn)\n        return 0'),
    ('write.py', 'a kill after a write is reported as nothing sent',
     '            if conn.wrote():\n                raise Unknown("A WRITE WAS SENT, AND THE RUN WAS THEN INTERRUPTED.',
     '            if False:\n                raise Unknown("A WRITE WAS SENT, AND THE RUN WAS THEN INTERRUPTED.'),
    ('write.py', 'preview is given a way to write',
     'conn = Connection(fake.get, fake.write if writes else None)',
     'conn = Connection(fake.get, fake.write)'),
    ('write.py', 'a real write does not need a person at a terminal',
     '            if writes and not person_present(sys.stdin):',
     '            if False:'),
    ('write.py', 'output that holds the token is shown and saved',
     '    if any(secret and secret in text + kept + "".join(pending[1] for pending in PENDING.values()) for secret in secrets):',
     '    if False:'),
    ('write.py', "the owner's name is saved",
     '    return "[owner]/" + (',
     '    return owner + "/" + ('),
    ('write.py', "the repository's id is saved",
     '"Repository:   %s (its id at GitHub is shown on screen and not saved; %s). On the sandbox allowlist: yes." % (masked(repo["name"]), repo["visibility"]))',
     '"Repository:   %s (repository id %d, %s). On the sandbox allowlist: yes." % (masked(repo["name"]), repo["id"], repo["visibility"]))'),
    ('write.py', "the request's checksum is saved",
     '"Request:      %s, sha256 [shown on screen and not saved: the file holds the owner\'s name]." % request["source"])',
     '"Request:      %s, sha256 %s." % (request["source"], request["source_sha"][:16]))'),
    ('write.py', 'the already-written rerun does not read GitHub',
     '    left = to_do(proposal["steps"])\n    say("Read from GitHub now:',
     '    left = []\n    say("Read from GitHub now:'),
    ('write.py', 'a closed issue with the same title stops a new one',
     'twins = [row for row in everything if row["state"] == "open" and not row["pull"]',
     'twins = [row for row in everything if not row["pull"]'),
    ('write.py', 'an open issue with the same title and another key stops a new one',
     ' and "<!-- gtq-write-key: " not in row["body"]]',
     ']'),
    ('write.py', 'only the title of the issue is compared',
     '(("title", found["title"] == request["title"]), ("text", plain(found["body"]) == plain(request["issue_text"])))',
     '(("title", found["title"] == request["title"]),)'),
    ('write.py', 'text is compared with its spaces and blank lines',
     'for row in (text or "").replace("\\r\\n", "\\n").replace("\\r", "\\n").split("\\n") if row.strip())',
     'for row in (text or "").split("\\n"))'),
    ('write.py', 'two previews in one second share a fingerprint',
     '    if (left or record_only) and os.path.exists(record):',
     '    if False:'),
    ('write.py', 'a complete write is offered again',
     '    if not left and not record_only:\n        return 0',
     '    if False:\n        return 0'),
    ('write.py', 'a write never read back cannot be recorded later',
     'record_only = not left and proposal["remembered"] in ("issue made", "not known")',
     'record_only = False'),
    ('write.py', 'the warning after a lost create is not shown',
     '    if pending == "issue" and proposal["steps"]["issue"] == "to do":',
     '    if False:'),
    ('write.py', 'the warning after a lost comment is not shown',
     '    elif pending == "comment" and proposal["steps"]["comment"] == "to do":',
     '    elif False:'),
    ('write.py', 'any number of issues in ten minutes is allowed',
     '    if burst >= BURST and before["steps"]["issue"] == "to do":',
     '    if False:'),
    ('write.py', 'finishing an issue counts toward the limit on making them',
     'when = parse(record["confirmed_at"]) if record.get("asked_for_an_issue") else None',
     'when = parse(record["confirmed_at"]) if record.get("sent") else None'),
    ('write.py', 'a half-written file in the runs folder counts as a write',
     '        if not name.endswith(".json"):          # a file left half written by a run that was killed\n            continue',
     '        if False:\n            continue'),
    ('write.py', 'no word is left before the request to make the issue leaves',
     '            save_key_record(args.state, request, "not known", None, code, pending="issue")          # BEFORE the request leaves: whatever stops this run now, the next one is told',
     '            pass'),
    ('write.py', 'no word is left before the comment leaves',
     '            save_key_record(args.state, request, "issue made", issue["number"], code, pending="comment")',
     '            pass'),
    ('write.py', 'no word is left before the labels leave',
     '            save_key_record(args.state, request, "issue made", issue["number"], code, pending="labels")',
     '            pass'),
    ('write.py', 'what is pending is never cleared',
     '    record.update(status=status or record["status"], issue=issue if issue is not None else record["issue"], pending=pending)',
     '    record.update(status=status or record["status"], issue=issue if issue is not None else record["issue"], pending=pending or record.get("pending"))'),
    ('write.py', "a change in the folder's record of the key since the preview is not noticed",
     '    if (before["remembered"], before["pending"]) != (now["remembered"], now["pending"]):',
     '    if False:'),
    ('write.py', "the claim is on the request file's name",
     'claim = claim_request(args.state, os.path.basename(key_file(args.state, request))[:-5])',
     'claim = claim_request(args.state, request["name"])'),
    ('write.py', 'a list that is behind is taken for a mark that was removed',
     '        if there and carries(there, key):\n            raise Refused("GITHUB\'S ANSWERS DO NOT AGREE',
     '        if False:\n            raise Refused("GITHUB\'S ANSWERS DO NOT AGREE'),
    ('write.py', 'the new issue is not read back',
     'if not (made_now and carries(made_now, key) and made_now["by"] == me and made_now["title"] == request["title"] and plain(made_now["body"]) == plain(request["issue_text"])):',
     'if False:'),
    ('write.py', "the new issue's text is not read back",
     ' and made_now["title"] == request["title"] and plain(made_now["body"]) == plain(request["issue_text"])):',
     ' and made_now["title"] == request["title"]):'),
    ('write.py', "an issue that appears after a lost answer need not be this account's",
     '        if mine and (mine[0]["by"] != me or mine[0]["pull"]):',
     '        if False:'),
    ('write.py', 'two issues after a lost answer: the run goes on with the first',
     '        if len(mine) > 1:\n            raise NeedsLooking("%d issues carry the key now',
     '        if False:\n            raise NeedsLooking("%d issues carry the key now'),
    ('write.py', "a second issue of this account's with the title is not seen at the end",
     'len(expected_new)), new_mine == expected_new),',
     'len(expected_new)), True),'),
    ('write.py', "someone else's new issue fails the last read-back",
     'if row["number"] not in before_run and row["by"] == me and row["title"] == request["title"]]',
     'if row["number"] not in before_run]'),
    ('write.py', "the comment's text is not read back at the end",
     'len(comments) == 1 and plain(comments[0]["text"]) == plain(request["comment_text"]) or',
     'len(comments) == 1 or'),
    ('write.py', 'the result record names only the last confirmation',
     'in order: %s" % ", ".join(record["runs"]),',
     'in order: %s" % record["runs"][-1],'),
    ('write.py', 'the result record says every label was added by this run',
     'result["steps"]["labels"] = "added by this run: %s" % ", ".join(missing)',
     'result["steps"]["labels"] = "added by this run: %s" % ", ".join(sorted(request["labels"]))'),
    ('write.py', "the owner's name inside a longer word is saved",
     '    return re.sub("(?i)" + re.escape(OWNER[0]), "[owner]", text)',
     '    return re.sub(r"(?i)(?<![A-Za-z0-9])%s(?![A-Za-z0-9])" % re.escape(OWNER[0]), "[owner]", text)'),
    ('write.py', 'a refusal after a write is reported as nothing written',
     '            if conn.wrote():\n                raise NeedsLooking("a write was sent, and a step after it could not be done: %s" % refusal)',
     '            if False:\n                raise NeedsLooking("a write was sent, and a step after it could not be done: %s" % refusal)'),
    ('write.py', 'a read that fails after a write is reported as a refusal',
     '            if self.wrote():\n                raise NeedsLooking("after a write was sent, a read failed: %s" % reason)',
     '            if False:\n                raise NeedsLooking("after a write was sent, a read failed: %s" % reason)'),
    ('write.py', 'a limit met after a write is reported as a refusal',
     '            if self.wrote():\n                raise NeedsLooking("after a write was sent, a read was refused: %s" % problem)',
     '            if False:\n                raise NeedsLooking("after a write was sent, a read was refused: %s" % problem)'),
    ('write.py', 'a redirect is not refused',
     '        if status in (301, 302, 307, 308):',
     '        if False:'),
    ('write.py', 'a preview dated in the future is confirmed',
     '    if age < datetime.timedelta(0):',
     '    if False:'),
    ('write.py', 'a run whose claim was taken writes all the same',
     '    if not holds(claim):\n        raise Refused("this run\'s claim on the request was taken',
     '    if False:\n        raise Refused("this run\'s claim on the request was taken'),
    ('write.py', 'a repository that answers under another name is accepted',
     ' and body["full_name"].lower() == name.lower() and isinstance(body.get("private"), bool)\n            and isinstance(body.get("archived"), bool) and a_whole_number(body.get("id")) and isinstance(body.get("has_issues"), bool)):',
     ' and isinstance(body.get("private"), bool)\n            and isinstance(body.get("archived"), bool) and a_whole_number(body.get("id")) and isinstance(body.get("has_issues"), bool)):'),
    ('write.py', 'the list of requests printed leaves out the writes',
     '        self.sent.append((method, path))\n        status, _, answer = self._write(method, path, body)',
     '        status, _, answer = self._write(method, path, body)'),
    ('write.py', 'the preview is not marked as being written before the first request',
     '    saved["state"] = "writing"\n    save_json(preview_file, saved)\n    save_json(run_file, result)            # written down BEFORE the first request goes',
     '    save_json(run_file, result)            # written down BEFORE the first request goes'),
]

NOT_PLANTED = [
    ("two runs with two state folders make the same key at the same moment", "GitHub has no 'create only if it is not there'. No one piece of the tool, changed, makes or mends that: it is a limit, and the design note says so"),
    ("the real GitHub's list is behind for longer than six seconds after a create", "no test against a made-up GitHub shows how long the real one's list can be behind. The made-up one is told to be behind, and the tool then says it does not know"),
    ("a mark is taken off and the title is changed, with no local record", "nothing is left to find the issue by. The design note says so"),
]

BASELINE = [0]


def run_tests(folder):
    done = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=os.path.join(folder, SKILL), capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL)
    return done.returncode, (done.stdout + done.stderr).strip().split("\n")


def copy_tree(to):
    shutil.copytree(os.path.join(PARTICIPANT, SKILL), os.path.join(to, SKILL), ignore=shutil.ignore_patterns("__pycache__"))


def plant(sources, bug, temp, number):
    name, label, old, new = bug
    if sources[name].count(old) != 1:
        return name, label, "COULD NOT BE PLANTED (the piece was found %d times)" % sources[name].count(old)
    folder = os.path.join(temp, "bug-%03d" % number, "participant")
    copy_tree(folder)
    with open(os.path.join(folder, SKILL, name), "w", encoding="utf-8") as f:
        f.write(sources[name].replace(old, new))
    code, tail = run_tests(folder)
    shutil.rmtree(os.path.dirname(folder), ignore_errors=True)
    if code == 0:
        return name, label, "MISSED"
    ran = [line for line in tail if line.startswith("Ran ")]
    if not ran or int(ran[-1].split()[1]) < BASELINE[0]:
        return name, label, "COULD NOT BE PLANTED (the copy with this bug could not be loaded, so the tests never ran against it)"
    return name, label, "caught"


def files_sum():
    """A checksum of every file of the skill, so that a bug left in a real file, tracked by Git or not, would show."""
    whole = hashlib.sha256()
    for folder, _, names in sorted(os.walk(os.path.join(PARTICIPANT, SKILL))):
        for name in sorted(names):
            if "__pycache__" not in folder:
                with open(os.path.join(folder, name), "rb") as f:
                    whole.update(name.encode() + b"\0" + f.read())
    return whole.hexdigest()


def main():
    only = sys.argv[1:]
    sources = {}
    for name in ("write.py",):
        with open(os.path.join(PARTICIPANT, SKILL, name), encoding="utf-8") as f:
            sources[name] = f.read()
    before = files_sum()
    temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-iw-bugs-"))
    lines = ["Planted bugs: one at a time, in a copy of write.py, with the tests run against the copy",
             "github-idempotent-write, attempt github-attempt-014. Made by scripts/planted_bugs.py.", ""]
    try:
        clean = os.path.join(temp, "clean", "participant")
        copy_tree(clean)
        code, tail = run_tests(clean)
        lines.append("FIRST, THE COPY WITH NO BUG IN IT: %s  (%s)" % ("the tests pass" if code == 0 else "THE TESTS FAIL", tail[-3] if len(tail) > 2 else ""))
        lines.append("  A bug counts as caught only if every test ran against the copy and one failed.")
        lines.append("")
        if code != 0:
            print("\n".join(lines + tail[-30:]))
            return 1
        BASELINE[0] = int([line for line in tail if line.startswith("Ran ")][-1].split()[1])
        bugs = [b for b in BUGS if not only or any(word in b[1] for word in only)]
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(lambda pair: plant(sources, pair[1], temp, pair[0]), enumerate(bugs)))
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    caught = [r for r in results if r[2] == "caught"]
    missed = [r for r in results if r[2] == "MISSED"]
    unplanted = [r for r in results if r[2].startswith("COULD NOT")]
    for name, label, outcome in results:
        lines.append("  %-11s %-9s %s%s" % (outcome if outcome in ("caught", "MISSED") else "NOT PLANTED", name, label, "" if outcome in ("caught", "MISSED") else "   " + outcome))
    lines += ["", "PLANTED: %d. CAUGHT BY THE TESTS: %d. MISSED: %d. COULD NOT BE PLANTED: %d." % (len(results) - len(unplanted), len(caught), len(missed), len(unplanted))]
    if missed:
        lines.append("MISSED: " + "; ".join("%s: %s" % (r[0], r[1]) for r in missed))
    lines += ["", "THOUGHT OF AND NOT PLANTED:"]
    lines += ["  %s: %s" % pair for pair in NOT_PLANTED]
    same = files_sum() == before
    lines += ["", "Every file of the skill was read before and after, and a checksum taken of them all: %s." % ("the same, so no bug was left in a real file" if same else "NOT THE SAME"),
              "", "This is a list somebody chose. It says these bugs are caught. It does not say the tests are complete."]
    if not only:
        with open(os.path.join(ATTEMPT, "logs", "planted-bugs.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
    print("\n".join(line for line in lines if not line.startswith("  caught")))
    return 0 if not missed and not unplanted and same else 1


if __name__ == "__main__":
    sys.exit(main())
