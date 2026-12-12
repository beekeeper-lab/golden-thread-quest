#!/usr/bin/env python3
"""Plants one bug at a time in a COPY of state.py and runs the tests against the copy. A bug the tests do not notice
is a hole in the tests. The real files are never changed: every copy is in a temporary folder, with its own copy of
the made-up GitHub, the fixtures and the tests.

Each bug is one piece of state.py replaced by another. A piece not found exactly once means the bug could not be
planted, and the script says so and fails. A bug counts as caught only if every test ran against the copy and one
failed.

THE LIST IS ONE SOMEBODY CHOSE. "All caught" means these were caught. It is not a measure of the tests.

Run from anywhere:  python3 -B scripts/planted_bugs.py      Writes logs/planted-bugs.txt at the end.
"""
import concurrent.futures
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)
PARTICIPANT = os.path.abspath(os.path.join(ATTEMPT, "..", "..", ".."))
SKILL = os.path.join("skills", "github-close-reopen")
KEEP = [SKILL]

BUGS = [
    ('a write of any shape is sent by the connection',
     '        if not write_shape(method, path, body):\n            raise Refused("the only writes this workflow sends are one comment on one issue, and that issue\'s state with its reason")',
     '        if False:\n            raise Refused("the only writes this workflow sends are one comment on one issue, and that issue\'s state with its reason")'),
    ('a write of any shape is sent by the live connection',
     '        if not write_shape(method, path, body):          # checked here too, at the last point before the network',
     '        if False:          # checked here too, at the last point before the network'),
    ('a comment may carry any other field',
     '        return set(body) == {"body"} and isinstance(body["body"], str) and 0 < len(body["body"]) <= MAX_NOTE + 200',
     '        return isinstance(body["body"], str) and 0 < len(body["body"]) <= MAX_NOTE + 200'),
    ('a PATCH may carry any body',
     '        return body in ([{"state": "closed", "state_reason": row["github"]} for row in CLOSE_REASONS.values()] + [{"state": "open", "state_reason": "reopened"}])',
     '        return True or body in ([{"state": "closed", "state_reason": row["github"]} for row in CLOSE_REASONS.values()] + [{"state": "open", "state_reason": "reopened"}])'),
    ('a POST may go to any address',
     '    if method == "POST" and re.fullmatch(ISSUE_PATH + "/comments", path):',
     '    if method == "POST" and True:'),
    ('preview is given a way to write',
     '                conn = Connection(fake.get, fake.write if writes else None)',
     '                conn = Connection(fake.get, fake.write)'),
    ('a real write does not need a person at a terminal',
     '                if writes and not person_present(sys.stdin):',
     '                if False:'),
    ('an allowlist entry of any shape is accepted',
     '    if not isinstance(entries, list) or not all(isinstance(entry, str) and REPOSITORY.fullmatch(entry) for entry in entries):',
     '    if not isinstance(entries, list) or not all(isinstance(entry, str) for entry in entries):'),
    ('a list of issues is accepted',
     '    if isinstance(data, list) or (isinstance(data, dict) and ("issues" in data or isinstance(data.get("issue"), list))):',
     '    if False:'),
    ('a request may hold other keys',
     '    if not isinstance(data, dict) or set(data) != {"repository", "issue", "action", "reason", "note", "duplicate_of"}:',
     '    if not isinstance(data, dict):'),
    ('a request with no reason is not refused as such',
     '    if reason is None or reason == "":',
     '    if False:'),
    ('a reason that is not on the list is accepted',
     '    if not isinstance(reason, str) or reason not in allowed:',
     '    if not isinstance(reason, str):'),
    ('a duplicate needs no number',
     '        if not isinstance(other, int) or isinstance(other, bool) or not 1 <= other <= 999999999:',
     '        if False:'),
    ('an issue may be a duplicate of itself',
     '        if other == number:',
     '        if False:'),
    ('duplicate_of may be given with another reason',
     '    elif other is not None:',
     '    elif False:'),
    ('a reason that needs a note is accepted without one',
     '    elif note is None or note == "":',
     '    elif False:'),
    ('a note of any shape is accepted',
     '    elif not good_note(note):',
     '    elif False:'),
    ('a note shaped like a secret is accepted',
     '        if private:',
     '        if False:'),
    ('completed needs no note',
     '    "completed": {"github": "completed", "says": "Closed as completed.", "note": True, "duplicate_of": False, "means": "the work was done", "needs": "a note saying what completed it"},',
     '    "completed": {"github": "completed", "says": "Closed as completed.", "note": False, "duplicate_of": False, "means": "the work was done", "needs": "a note saying what completed it"},'),
    ('not planned is sent to GitHub as completed',
     '    "not planned": {"github": "not_planned", "says": "Closed as not planned.", "note": True, "duplicate_of": False, "means": "it will not be done", "needs": "a note saying why"},',
     '    "not planned": {"github": "completed", "says": "Closed as not planned.", "note": True, "duplicate_of": False, "means": "it will not be done", "needs": "a note saying why"},'),
    ("the duplicate's comment does not name the other issue",
     '    "duplicate": {"github": "duplicate", "says": "Closed as a duplicate of #%d.", "note": False, "duplicate_of": True, "means": "the same thing is tracked in another issue",',
     '    "duplicate": {"github": "duplicate", "says": "Closed as a duplicate.%.0d", "note": False, "duplicate_of": True, "means": "the same thing is tracked in another issue",'),
    ("a reopen's comment says the wrong reason",
     '    "closed in error": {"github": "reopened", "says": "Reopened: it was closed in error.", "note": True, "duplicate_of": False, "means": "it should not have been closed", "needs": "a note saying why"},',
     '    "closed in error": {"github": "reopened", "says": "Reopened: not fixed.", "note": True, "duplicate_of": False, "means": "it should not have been closed", "needs": "a note saying why"},'),
    ('the note is left out of the comment',
     '    visible = says + (" " + request["note"] if request["note"] else "")',
     '    visible = says + ""'),
    ('the mark does not depend on the note',
     '    mark = sha_of(canonical([request["repository"].lower(), request["issue"], request["action"], request["reason"], request["note"], request["duplicate_of"]]))[:16]',
     '    mark = sha_of(canonical([request["repository"].lower(), request["issue"], request["action"], request["reason"], request["duplicate_of"]]))[:16]'),
    ('four changes in ten minutes are allowed',
     'BURST = 3',
     'BURST = 4'),
    ('any number of changes in ten minutes is allowed',
     '    if burst >= BURST:',
     '    if False:'),
    ('a preview is good for 16 minutes',
     'LIMIT_MINUTES = 15',
     'LIMIT_MINUTES = 16'),
    ('a preview never expires',
     '    if age > datetime.timedelta(minutes=LIMIT_MINUTES):',
     '    if False:'),
    ('an audit entry whose checksum is wrong is accepted',
     '        if hashlib.sha256(body.encode("utf-8")).hexdigest() != tail.group(1):',
     '        if False:'),
    ('an audit entry that does not follow the one before is accepted',
     '        if fields["previous entry"] != last:',
     '        if False:'),
    ('an audit entry laid out wrongly is accepted',
     '        if rows[0] != str(number) or rows[1] != "" or tuple(fields) != AUDIT_FIELDS or len(rows) != len(AUDIT_FIELDS) + 3 or not tail:',
     '        if rows[0] != str(number) or rows[1] != "" or len(rows) != len(AUDIT_FIELDS) + 3 or not tail:'),
    ("an audit log that is not this tool's is added to",
     '    if not text.startswith(AUDIT_HEAD + AUDIT_INTRO):',
     '    if False:'),
    ('append adds to an audit log with problems',
     '    if problems:\n        raise OSError("; ".join(problems))',
     '    if False:\n        raise OSError("; ".join(problems))'),
    ('confirm writes although the audit log has problems',
     '    if problems:\n        raise Refused("THE AUDIT LOG CANNOT BE ADDED TO: %s. Nothing is changed at GitHub while the record of changes is in doubt" % "; ".join(problems))',
     '    if False:\n        raise Refused("THE AUDIT LOG CANNOT BE ADDED TO: %s. Nothing is changed at GitHub while the record of changes is in doubt" % "; ".join(problems))'),
    ('confirm needs no audit log',
     '    if not args.audit:',
     '    if False:'),
    ('the audit entry does not name the entry before it',
     '    rows = ["## Entry %d" % number, ""] + ["- %s: %s" % (name, values[name] if name != "previous entry" else previous) for name in AUDIT_FIELDS]',
     '    rows = ["## Entry %d" % number, ""] + ["- %s: %s" % (name, values[name] if name != "previous entry" else "none") for name in AUDIT_FIELDS]'),
    ('a repository that is not on the allowlist is written to',
     '    if request["repository"].lower() not in allowed:',
     '    if False:'),
    ('an archived repository is changed',
     '    if repository["archived"] or repository["disabled"]:',
     '    if False:'),
    ('a pull request is closed',
     '    if issue["pull"]:',
     '    if False:'),
    ('an issue already closed is closed again, whatever its reason',
     '    if issue["state"] == wanted:',
     '    if False:'),
    ('an issue closed with another reason is nothing to change',
     '        if issue["state_reason"] == rule["github"] and (wanted == "closed" or mine):',
     '        if True:'),
    ('an open issue asked to be reopened is nothing to change',
     '        if issue["state_reason"] == rule["github"] and (wanted == "closed" or mine):',
     '        if issue["state_reason"] == rule["github"]:'),
    ('not fixed is accepted for an issue closed as not planned',
     '    if action == "reopen" and issue["state"] == "closed" and reason == "not fixed" and issue["state_reason"] != "completed":',
     '    if action == "reopen" and issue["state"] == "closed" and reason == "not fixed" and False:'),
    ('a duplicate of a pull request is accepted',
     '        if other["pull"]:',
     '        if False:'),
    ('a duplicate of a closed issue is accepted',
     '        if other["state"] != "open" and action_now == "change":',
     '        if False:'),
    ('an issue with an open linked pull request is closed',
     '    if action == "close" and action_now == "change" and (linked or history["by_hand"]):',
     '    if False:'),
    ('only a link made by hand stops a close',
     '    if action == "close" and action_now == "change" and (linked or history["by_hand"]):',
     '    if action == "close" and action_now == "change" and history["by_hand"]:'),
    ('a link made by hand does not stop a close',
     '    if action == "close" and action_now == "change" and (linked or history["by_hand"]):',
     '    if action == "close" and action_now == "change" and linked:'),
    ('a closed pull request stops a close',
     '    linked = [row for row in history["pulls"] if row["open"] and row["same"] and row["closing"]]',
     '    linked = [row for row in history["pulls"] if row["same"] and row["closing"]]'),
    ('a pull request that only mentions the issue stops a close',
     '    linked = [row for row in history["pulls"] if row["open"] and row["same"] and row["closing"]]',
     '    linked = [row for row in history["pulls"] if row["open"] and row["same"]]'),
    ('an account that may only read may close any issue',
     '    if not (writer or author):',
     '    if False:'),
    ('the right to read counts as a right to write',
     '    writer = any(key in repository["may"] for key in ("admin", "maintain", "push", "triage"))',
     '    writer = any(key in repository["may"] for key in ("admin", "maintain", "push", "triage", "pull"))'),
    ('every issue counts as opened by the account',
     '    author = issue["author"] == me["id"]',
     '    author = True'),
    ('a locked issue is changed by its author',
     '    if issue["locked"] and not writer:',
     '    if False:'),
    ("a comment by anyone counts as this request's",
     '    mine = [row for row in comments if row["by"] == me["id"] and row["text"] == text and row["at"] >= since]',
     '    mine = [row for row in comments if row["text"] == text and row["at"] >= since]'),
    ("a comment from before the last change of state counts as this request's",
     '    mine = [row for row in comments if row["by"] == me["id"] and row["text"] == text and row["at"] >= since]',
     '    mine = [row for row in comments if row["by"] == me["id"] and row["text"] == text]'),
    ('a preview whose two reads differ is shown',
     '    if after != before or canonical(again) != canonical(proposal):',
     '    if False:'),
    ('an altered saved preview is confirmed',
     '    if genuine != saved.get("fingerprint") or genuine[:12] != code:',
     '    if False:'),
    ('a changed request file is confirmed, with both checks of it taken out',
     '    if (before["source"], before["source_sha"]) != (request["source"], request["source_sha"]):',
     '    if False:'),
    ('another allowlist file is accepted at confirm',
     '    if before["allowlist"] != now["allowlist"]:',
     '    if False:'),
    ('a change of state since the preview does not stop the run',
     '    if before["now"] != now["now"]:',
     '    if False:'),
    ('a change of title since the preview does not stop the run',
     '    if before["issue"]["title_sha"] != now["issue"]["title_sha"]:',
     '    if False:'),
    ('a new comment since the preview does not stop the run',
     '    if before["comments"] != now["comments"]:',
     '    if False:'),
    ('a change in the history since the preview does not stop the run',
     '    if before["history"] != now["history"]:',
     '    if False:'),
    ('a change in the duplicated issue since the preview does not stop the run',
     '    if before["duplicate_of"] != now["duplicate_of"]:',
     '    if False:'),
    ('a change of rights since the preview does not stop the run',
     '    if before["permission"] != now["permission"] or before["account"] != now["account"]:',
     '    if False:'),
    ('a confirmation with no fingerprint is accepted',
     '    if not code:',
     '    if False:'),
    ('a confirmation with no name is accepted',
     '    if not name:',
     '    if False:'),
    ('a preview of another request file is confirmed',
     '    if before.get("request") != request["name"]:',
     '    if False:'),
    ('a fingerprint already written is written again',
     '    if status == "written":',
     '    if False:'),
    ('a used preview is confirmed again',
     '    if status != "open":',
     '    if False:'),
    ('a preview from the future is accepted',
     '    if age < datetime.timedelta(0):',
     '    if False:'),
    ('a request that no longer works out is confirmed',
     '    if differs:',
     '    if False:'),
    ('the issue is not read just before the first write',
     '    if not unchanged(issue):\n        raise Refused("just before the write, THE ISSUE WAS NOT AS THE PREVIEW FOUND IT: its state, its reason or its title has changed since this run began its checks. NOTHING WAS SENT. Make a new preview and read it")',
     '    if False:\n        raise Refused("just before the write, THE ISSUE WAS NOT AS THE PREVIEW FOUND IT: its state, its reason or its title has changed since this run began its checks. NOTHING WAS SENT. Make a new preview and read it")'),
    ('the comment is posted although it is already there',
     '        if posted:',
     '        if False:'),
    ('the state is sent after the comment was refused',
     '            if answered != 201:',
     '            if False:'),
    ('the issue is not read between the two writes',
     '            if not unchanged(issue):',
     '            if False:'),
    ('a refused change of state is not noticed',
     '            if answered != 200:',
     '            if False:'),
    ('a refused comment that landed is called nothing written',
     '            if at == 1 and answered in REFUSALS and not mine and was:',
     '            if at == 1 and answered in REFUSALS:'),
    ('the state is not read back',
     '        checks = [("the issue\'s state is %s, and %s was asked" % (issue["state"], wanted["state"]), issue["state"] == wanted["state"]),',
     '        checks = [("the issue\'s state is %s, and %s was asked" % (issue["state"], wanted["state"]), True),'),
    ('the reason is not read back',
     '                  ("the reason GitHub gives is %s, and %s was asked" % (reason_words(issue["state_reason"]), reason_words(wanted["reason"])), issue["state_reason"] == wanted["reason"]),',
     '                  ("the reason GitHub gives is %s, and %s was asked" % (reason_words(issue["state_reason"]), reason_words(wanted["reason"])), True),'),
    ('the comment is not read back',
     '                  ("the comment of this request is on the issue once%s" % (": comment id %d" % mine[0]["id"] if len(mine) == 1 else ": found %d times" % len(mine)), len(mine) == 1),',
     '                  ("the comment of this request is on the issue once%s" % (": comment id %d" % mine[0]["id"] if len(mine) == 1 else ": found %d times" % len(mine)), True),'),
    ('the event is not read back',
     '                   len(new) == 1 and len(ours) == 1),',
     '                   True),'),
    ('a changed title after the writes is not noticed',
     '                  ("the issue\'s title is as the preview saw it, and it has no comment that was not there but this one", issue["title_sha"] == proposal["issue"]["title_sha"]',
     '                  ("the issue\'s title is as the preview saw it, and it has no comment that was not there but this one", True'),
    ('a new comment by someone else after the writes is not noticed',
     '                   and sorted(row["id"] for row in comments) == sorted([row["id"] for row in read["comments"]] + [row["id"] for row in mine if row["id"] != proposal["comment_there"]]))]',
     '                   and True or sorted(row["id"] for row in comments) == sorted([row["id"] for row in read["comments"]] + [row["id"] for row in mine if row["id"] != proposal["comment_there"]]))]'),
    ('a read-back that says NO still ends ALL DONE',
     '        if not all(ok for _, ok in checks):',
     '        if False:'),
    ('a half-done change gets no audit entry',
     '        if conn.wrote() and not isinstance(stopped_by, NotWritten):',
     '        if False:'),
    ('a write still unfinished is recorded as written',
     '        if not good_record(result) or result["status"] != "written":',
     '        if not good_record(result):'),
    ('a rerun does not say the issue has changed since',
     '    still = (issue["state"], issue["state_reason"]) == (result["wanted"]["state"], result["wanted"]["reason"])',
     '    still = True'),
    ("the owner's name is saved",
     '    return "[owner]/" + ("[a name that holds the owner\'s name]" if owner.casefold() in name.casefold() else name)',
     '    return owner + "/" + ("[a name that holds the owner\'s name]" if owner.casefold() in name.casefold() else name)'),
    ('a repository named after its owner is saved by name',
     '    return "[owner]/" + ("[a name that holds the owner\'s name]" if owner.casefold() in name.casefold() else name)',
     '    return "[owner]/" + (name)'),
    ('an address is saved with the owner in it',
     '    return path if not found else "/repos/%s%s" % (masked("%s/%s" % (found.group(1), found.group(2))), found.group(3) or "")',
     '    return path if True else "/repos/%s%s" % (masked("%s/%s" % (found.group(1), found.group(2))), found.group(3) or "")'),
    ('the checksum of the request file is saved',
     '    return re.sub(r"sha256 [0-9a-f]{16,64}", "sha256 [shown on screen and not saved: the file holds the owner\'s name]", text)',
     '    return text or re.sub(r"sha256 [0-9a-f]{16,64}", "sha256 [shown on screen and not saved: the file holds the owner\'s name]", text)'),
    ('output that holds the token is shown and saved',
     '    if any(secret and secret in text + kept + "".join(pending[1] for pending in PENDING.values()) for secret in secrets):',
     '    if False:'),
    ("the duplicate's reason is not sent",
     '                answered, answer = conn.write("PATCH", "/repos/%s/issues/%d" % (repository, number), {"state": wanted["state"], "state_reason": wanted["reason"]})',
     '                answered, answer = conn.write("PATCH", "/repos/%s/issues/%d" % (repository, number), {"state": wanted["state"], "state_reason": "not_planned" if wanted["state"] == "closed" else "reopened"})'),
    ('answers of GitHub that do not agree are built on',
     '    if last and (last["kind"] == "closed") != (issue["state"] == "closed"):',
     '    if False:'),
    ("the tool's own comment is not found after its own change of state",
     'own_last = last is not None and last["by"] == me["id"] and',
     'own_last = False and last is not None and last["by"] == me["id"] and'),
    ('a link that appears as the change is written is not seen in the read-back',
     'not linked_now and not history["by_hand"] and (other_now is None',
     '(other_now is None'),
    ('a duplicated issue closed as the change is written is not seen in the read-back',
     '(other_now["state"] == "open" and not other_now["pull"])',
     'True'),
    ('a new comment between the two writes does not stop the second',
     '            elif others:',
     '            elif False:'),
    ('GH-N after a closing word is not seen',
     '#|GH-|https',
     '#|https'),
    ("the issue's address after a closing word is not seen",
     '#|GH-|https?://github',
     '#|GH-|ftps?://github'),
    ('an audit log that cannot be written is found out only after the writes',
     '    if not os.access(folder, os.W_OK | os.X_OK) or (os.path.exists(args.audit) and not os.access(args.audit, os.W_OK)):',
     '    if False:'),
    ('an audit log that is not there checks as good',
     '    if not os.path.exists(args.audit):\n        say("")\n        say("RESULT: THERE IS NO AUDIT LOG',
     '    if False:\n        say("")\n        say("RESULT: THERE IS NO AUDIT LOG'),
    ("the owner's name in a file's name or a note is saved",
     '    if not OWNER[0] or not isinstance(text, str):',
     '    if True:'),
    ("the audit log's confirmer is fixed words",
     '"confirmed by": result["confirmed_by"],',
     '"confirmed by": "the participant",'),
    ("the result record's confirmer is fixed words",
     '"Confirmed by: %s, at %s" % (result["confirmed_by"],',
     '"Confirmed by: %s, at %s" % ("the participant",'),
    ('an unlink before a link undoes it',
     'by_hand = max(by_hand - 1, 0)',
     'by_hand -= 1'),
    ("the comment id recorded is the issue's first comment",
     'comment_id=mine[0]["id"] if len(mine) == 1 else None',
     'comment_id=comments[0]["id"] if len(mine) == 1 else None'),
    ("the event id recorded is the issue's first change",
     'event_id=ours[0]["id"] if len(ours) == 1 and len(new) == 1 else None',
     'event_id=history["changes"][0]["id"] if len(ours) == 1 and len(new) == 1 else None'),
    ('a note with no letters is accepted',
     ' and sum(ch.isalpha() for ch in text) >= 5)',
     ')'),
    ("the repository's id is saved",
     '"Repository:   %s (its id at GitHub is shown on screen and not saved; %s). On the sandbox allowlist: yes." % (masked(repository["name"]), repository["visibility"]))',
     '"Repository:   %s (repository id %d, %s). On the sandbox allowlist: yes." % (masked(repository["name"]), repository["id"], repository["visibility"]))'),
    ('the checksum of the request file is saved in the preview',
     'say("              The allowlist is %s." % proposal["allowlist"], "              The allowlist is %s." % unsummed(proposal["allowlist"]))',
     'say("              The allowlist is %s." % proposal["allowlist"])'),
]

NOT_PLANTED = [
    ("the state is sent before the comment", "it would take code moved, not one piece replaced. The test test_the_two_writes_and_no_other reads the order of the writes the made-up GitHub received"),
    ("a changed request file is confirmed, with one check of it taken out", "the file is compared with the preview in two places, before and after GitHub is read. With either one taken out the other still refuses, in the same words. The bug above takes out the first; then the second refuses, and the test that counts the requests sent fails"),
    ("two confirmations add to the audit log at once and one entry is lost", "the folder of the log is held while an entry is added. Taking the hold out changes nothing a test of one run at a time can see. An independent reader showed the loss, before the hold, with two runs and a delay"),
    ("the audit entry's time is the preview's, or the result's time is the confirmation's", "in a test all three fall in the same second, so no test here tells them apart. The record check of the real run compares them: preview, then confirmation, then written"),
    ("only the first page of comments, history or issues is read", "the made-up repository has too few of each to fill a page"),
    ("the token is put in an address", "the address is built in one place from the path; the test test_the_token_goes_in_a_header_and_only_the_two_writes_are_sent reads every address and header sent"),
    ("the real GitHub refuses the reason \"duplicate\"", "no test against a made-up GitHub can show what the real one takes. The real run did not send that reason"),
]

BASELINE = [0]


def run_tests(folder):
    done = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=os.path.join(folder, SKILL), capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL)
    return done.returncode, (done.stdout + done.stderr).strip().split("\n")


def copy_tree(to):
    for part in KEEP:
        shutil.copytree(os.path.join(PARTICIPANT, part), os.path.join(to, part), ignore=shutil.ignore_patterns("__pycache__"))


def plant(source, bug, temp, number):
    label, old, new = bug
    if source.count(old) != 1:
        return label, "COULD NOT BE PLANTED (the piece was found %d times)" % source.count(old)
    folder = os.path.join(temp, "bug-%03d" % number, "participant")
    copy_tree(folder)
    with open(os.path.join(folder, SKILL, "state.py"), "w", encoding="utf-8") as f:
        f.write(source.replace(old, new))
    code, tail = run_tests(folder)
    shutil.rmtree(os.path.dirname(folder), ignore_errors=True)
    if code == 0:
        return label, "MISSED"
    ran = [line for line in tail if line.startswith("Ran ")]
    if not ran or int(ran[-1].split()[1]) < BASELINE[0]:
        return label, "COULD NOT BE PLANTED (the copy with this bug could not be loaded, so the tests never ran against it)"
    return label, "caught"


def git_state():
    """A checksum of every file of the skill, so that a bug left in a real file, tracked by Git or not, would show."""
    import hashlib
    whole = hashlib.sha256()
    for folder, _, names in sorted(os.walk(os.path.join(PARTICIPANT, SKILL))):
        for name in sorted(names):
            if "__pycache__" not in folder:
                with open(os.path.join(folder, name), "rb") as f:
                    whole.update(name.encode() + b"\0" + f.read())
    return 0, whole.hexdigest()


def main():
    only = sys.argv[1:]
    with open(os.path.join(PARTICIPANT, SKILL, "state.py"), encoding="utf-8") as f:
        source = f.read()
    before = git_state()
    temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-cr-bugs-"))
    lines = ["Planted bugs: one at a time, in a copy of state.py, with the tests run against the copy",
             "github-close-reopen, attempt github-attempt-013. Made by scripts/planted_bugs.py.", ""]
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
        bugs = [b for b in BUGS if not only or any(word in b[0] for word in only)]
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(lambda pair: plant(source, pair[1], temp, pair[0]), enumerate(bugs)))
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    after = git_state()
    caught = [r for r in results if r[1] == "caught"]
    missed = [r for r in results if r[1] == "MISSED"]
    unplanted = [r for r in results if r[1].startswith("COULD NOT")]
    for label, outcome in results:
        lines.append("  %-11s %s%s" % (outcome if outcome in ("caught", "MISSED") else "NOT PLANTED", label, "" if outcome in ("caught", "MISSED") else "   " + outcome))
    lines += ["", "PLANTED: %d. CAUGHT BY THE TESTS: %d. MISSED: %d. COULD NOT BE PLANTED: %d." % (len(results) - len(unplanted), len(caught), len(missed), len(unplanted))]
    if missed:
        lines.append("MISSED: " + "; ".join(r[0] for r in missed))
    lines += ["", "THOUGHT OF AND NOT PLANTED:"]
    lines += ["  %s: %s" % pair for pair in NOT_PLANTED]
    same = before == after and before[0] == 0
    lines += ["", "Every file of the skill was read before and after, and a checksum taken of them all: %s." % (
        "the same, so no bug was left in a real file" if same else "NOT THE SAME"),
        "", "This is a list somebody chose. It says these bugs are caught. It does not say the tests are complete.",
        "Every bug here is caught against the made-up GitHub. None is a way the real GitHub differs from the made-up one: no test here can catch that."]
    if not only:
        with open(os.path.join(ATTEMPT, "logs", "planted-bugs.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
    print("\n".join(line for line in lines if not line.startswith("  caught")))
    return 0 if not missed and not unplanted and same else 1


if __name__ == "__main__":
    sys.exit(main())
