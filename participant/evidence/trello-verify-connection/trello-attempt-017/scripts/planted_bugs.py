#!/usr/bin/env python3
"""Plants one bug at a time in a COPY of verify.py and runs the tests against the copy. A bug the tests do not notice
is a hole in the tests. The real files are never changed: every copy is in a temporary folder, with its own copy of
the made-up Trello, the fixtures and the tests.

Each bug is one piece of verify.py replaced by another. A piece not found exactly once means the bug could not be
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
SKILL = os.path.join("skills", "trello-verify-connection")
KEEP = [SKILL]

BUGS = [
    ('a token that expires in six days is no warning', '        if days < warn_days:', '        if False:'),
    ('the warning comes only in the last week', 'WARN_DAYS = 14', 'WARN_DAYS = 5'),
    ('a token that expires in exactly fourteen days is warned of', '        if days < warn_days:', '        if days <= warn_days:'),
    ('an expired token is used', '        if left <= datetime.timedelta(0):', '        if False:'),
    ('the days left are one too many', '        days = left.days  ', '        days = left.days + 1  '),
    ('the test clock is not used', '    now = now_utc() + datetime.timedelta(days=args.pretend_days_later or 0)', '    now = now_utc()'),
    ('a token that never expires is no warning', '        warnings.append("THE TOKEN NEVER EXPIRES.', '        [].append("THE TOKEN NEVER EXPIRES.'),
    ('an expiry that cannot be read is taken as never', '    else:\n        raise Unusable("Trello gave the token\'s expiry in a form that could not be read', '    elif False:\n        raise Unusable("Trello gave the token\'s expiry in a form that could not be read'),
    ('a rejected token goes on to the next read', '    if status == 401:\n        raise Unusable("TRELLO REJECTED THE KEY OR THE TOKEN (401).', '    if False:\n        raise Unusable("TRELLO REJECTED THE KEY OR THE TOKEN (401).'),
    ('a member that could not be read is accepted', '    if status != 200 or not isinstance(body, dict) or not isinstance(body.get("id"), str) or not TRELLO_ID.fullmatch(body["id"]):\n        raise Unusable("Trello did not say which member', '    if False:\n        raise Unusable("Trello did not say which member'),
    ('a token that may not read boards is usable', '    if not read:\n        raise Unusable("THE TOKEN MAY NOT READ BOARDS', '    if False:\n        raise Unusable("THE TOKEN MAY NOT READ BOARDS'),
    ('write scope is no warning for a connection that only reads', '    if write and purpose == "read":', '    if False:'),
    ('write scope is a warning for a connection meant to write', '    if write and purpose == "read":', '    if write:'),
    ('write on the account is not listed', '    if rows["Member"][1]:', '    if False:'),
    ('scope broader than needed is listed and is no warning', '    warnings += ["THE TOKEN\'S SCOPE IS BROADER THAN NEEDED: it has %s" % row.split(".")[0].split(":")[0] for row in extra]', '    pass'),
    ("the board scope is read from the member's permission", '    read, write, every, named = rows["Board"]', '    read, write, every, named = rows["Member"]'),
    ('write is reported as no', '"yes" if read else "no", "YES" if write else "no", scope', '"yes" if read else "no", "no", scope'),
    ('closed boards are not asked for', '    status, body = conn.get("/members/me/boards", {"fields": "closed", "filter": "all"})', '    status, body = conn.get("/members/me/boards", {"fields": "closed", "filter": "open"})'),
    ('board names are asked for', '    status, body = conn.get("/members/me/boards", {"fields": "closed", "filter": "all"})', '    status, body = conn.get("/members/me/boards", {"fields": "closed,name", "filter": "all"})'),
    ('boards that could not be listed are taken as no boards', '    if not ok or len(set(row["id"] for row in body)) != len(body):\n        raise Unusable', '    if not ok:\n        return []\n    if False:\n        raise Unusable'),
    ('boards beyond the expected ones are no warning', '        if others:\n            warnings.append', '        if False:\n            warnings.append'),
    ('an expected board the member does not see is passed over', '            if board_id not in seen:\n                raise Unusable', '            if board_id not in seen:\n                continue\n            if False:\n                raise Unusable'),
    ('an expected board that cannot be read is reported with 0 lists', '            if count is None:\n                raise Unusable', '            if count is None:\n                count = 0\n            if False:\n                raise Unusable'),
    ("an error answer for a board's lists is counted as no lists", '    return status, (len(body) if good else None)', '    return status, (len(body) if good else 0)'),
    ('a 500 for an expected board is called inaccessible', '"IS INACCESSIBLE" if status in INACCESSIBLE else "COULD NOT BE READ"', '"IS INACCESSIBLE"'),
    ('not usable ends as a pass', '        say("RESULT: NOT USABLE. %s." % problem)\n        return 1', '        say("RESULT: NOT USABLE. %s." % problem)\n        return 0'),
    ('warnings are counted and not named', '        for number, row in enumerate(warnings, 1):\n            say("  %d. %s." % (number, row))', '        for number, row in enumerate([], 1):\n            say("  %d. %s." % (number, row))'),
    ("the member's id is saved", 'say("  member id %s, username %s, name %s" % (me, username, name), "  member id %s, %s. Username and name: shown on screen and not saved." % (AN_ACCOUNT, code_of(me)))', 'say("  member id %s, username %s, name %s" % (me, username, name))'),
    ('the requests are not listed', '    for method, path in conn.sent:\n        say("  %s %s" % (method, path))', '    for method, path in []:\n        say("  %s %s" % (method, path))'),
    ('the address that holds the token is listed as it is', '        self.sent.append(("GET", SHOWN_FOR_IT if path == self._token_path else path))', '        self.sent.append(("GET", path))'),
    ("the token's address is kept among those searched", '        if path != self._token_path:\n            self.built.append', '        if True:\n            self.built.append'),
    ('the key is put in the address', '        url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")\n        request = urllib.request.Request(url, method="GET")', '        url = API + path + "?" + urllib.parse.urlencode(dict(params or {}, key=key))\n        request = urllib.request.Request(url, method="GET")'),
    ('the token is left out of the header', '\'OAuth oauth_consumer_key="%s", oauth_token="%s"\' % (key, token))', '\'OAuth oauth_consumer_key="%s"\' % key)'),
    ('a missing key is not noticed', '        if not value:\n            raise Refused("the environment variable %s is not set" % name)', '        if False:\n            raise Refused("the environment variable %s is not set" % name)'),
    ('a board that cannot be read is reported as reachable and empty', '    elif status in INACCESSIBLE:\n        say("RESULT: INACCESSIBLE. Trello answered %d. NOTHING WAS READ." % status)', '    elif status in INACCESSIBLE:\n        say("RESULT: REACHABLE, AND EMPTY. Trello answered 200. The board is open. Open lists: 0. Open cards: 0.")\n        code = 0\n    elif False:\n        say("RESULT: INACCESSIBLE. Trello answered %d. NOTHING WAS READ." % status)'),
    ('a 404 is not counted as inaccessible', 'INACCESSIBLE = (401, 403, 404) ', 'INACCESSIBLE = (401, 403) '),
    ('a 500 is counted as inaccessible', 'INACCESSIBLE = (401, 403, 404) ', 'INACCESSIBLE = (401, 403, 404, 500, 429) '),
    ('inaccessible ends as a pass', '        say("  A token that has expired or been revoked gives the same answer for every board: run `check` to tell that apart.")\n        code = 1', '        say("  A token that has expired or been revoked gives the same answer for every board: run `check` to tell that apart.")\n        code = 0'),
    ('the words that it is not an empty board are left out', '        say("  THIS IS NOT AN EMPTY BOARD. No list and no card was read, so none is counted, and no count of 0 is given.")', '        pass'),
    ('a board with lists and no cards is called empty', '            empty = lists == 0 and count == 0', '            empty = count == 0'),
    ('a board whose cards could not be read is called empty', '        count = len(cards) if cards_status == 200 and isinstance(cards, list) else None', '        count = len(cards) if cards_status == 200 and isinstance(cards, list) else 0'),
    ('an empty board is not marked as empty', '", AND EMPTY" if empty else "", "closed"', '"", "closed"'),
    ('a closed board is called open', '"closed" if body["closed"] else "open", lists,', '"open", lists,'),
    ('no answer to a probe is called inaccessible', '    elif status is None:\n        say("RESULT: COULD NOT BE CHECKED. No answer came', '    elif status is None:\n        say("RESULT: INACCESSIBLE. No answer came'),
    ('could not be checked ends as a pass', '    status, body = conn.get("/boards/%s" % board_id, {"fields": "closed"})\n    code = 2', '    status, body = conn.get("/boards/%s" % board_id, {"fields": "closed"})\n    code = 0'),
    ('any text is taken as a board id', '    if not isinstance(board_id, str) or not TRELLO_ID.fullmatch(board_id):', '    if not isinstance(board_id, str):'),
    ('a program failure ends as a pass', '            say("RESULT: COULD NOT BE CHECKED. The program failed (%s). Nothing here is to be relied on." % type(failure).__name__)\n            code = 2', '            say("RESULT: COULD NOT BE CHECKED. The program failed (%s). Nothing here is to be relied on." % type(failure).__name__)\n            code = 0'),
    ('the log may be written over another file', '                problem = "a file is already there, and it does not begin as this tool\'s own file begins"', '                problem = None'),
    ("the log may be written inside the tool's own folder", '    elif full.casefold() == own.casefold() or full.casefold().startswith(own.casefold() + os.sep):', '    elif False:'),
    ('the note of the search is left out of the saved log', '            write_whole(args.log, "\\n".join([kept] + notes) + "\\n")', '            write_whole(args.log, kept + "\\n")'),
    ('an expiry soon has no exit code of its own', '        return 4 if soon else 3', '        return 3'),
    ('every warning ends with the code for an expiry soon', '        return 4 if soon else 3', '        return 4'),
    ('an expiry soon is not marked as soon', '        if days < warn_days:\n            soon = True', '        if days < warn_days:\n            soon = False'),
    ('a record with no expiry in it is read as never', '    if "idMember" not in body or "dateExpires" not in body:', '    if "idMember" not in body:'),
    ('a record with no member in it is accepted', '    if "idMember" not in body or "dateExpires" not in body:', '    if "dateExpires" not in body:'),
    ('a permission that says write in another form is read as no', 'isinstance(row.get("read"), bool) and isinstance(row.get("write"), bool) for row in permissions)', 'isinstance(row.get("read"), bool) for row in permissions)'),
    ('a record with no permissions is accepted', '    good = isinstance(permissions, list) and bool(permissions) and all(', '    good = isinstance(permissions, list) and all('),
    ('write on a kind of thing the tool does not know is passed over', '    if odd_write:\n        extra.append', '    if False:\n        extra.append'),
    ('write on an organisation is not listed', '    if rows["Organization"][1]:', '    if False:'),
    ('a date that does not exist stops the program', '        except ValueError:\n            raise Unusable("Trello gave the token\'s expiry as a date that does not exist', '        except KeyError:\n            raise Unusable("Trello gave the token\'s expiry as a date that does not exist'),
    ("no answer for the token's record is called a record that cannot be read", '    if status is None:\n        raise Unusable("Trello could not be reached when the token\'s own record', '    if False:\n        raise Unusable("Trello could not be reached when the token\'s own record'),
    ('--warn-days 0 is accepted', '    if args.warn_days < 1:', '    if False:'),
    ('an expected file that lists no board is read on', '    if not expected:\n        raise Refused', '    if False:\n        raise Refused'),
    ('only a secret found whole stops the output', '    return [secret] + sorted(set(secret[at:at + 12] for at in range(len(secret) - 11))) if len(secret) > 12 else [secret]', '    return [secret]'),
    ('the connection that is used follows redirects', '    opener = opener or urllib.request.build_opener(NoRedirect)', '    opener = opener or urllib.request.build_opener()'),
    ('a request has no time limit', '            with opener.open(request, timeout=TIMEOUT_SECONDS) as response:', '            with opener.open(request) as response:'),
    ('a refusal from Trello is turned into an empty answer', '            status, raw = err.code, b""              # what Trello says in refusing is not read', '            status, raw = 200, b"[]"'),
    ('an answer that cannot be read is taken as an empty list', '        except (ValueError, RecursionError):\n            parsed = {}', '        except (ValueError, RecursionError):\n            parsed = []'),
    ('an answer of any length is read', '            if len(raw) > MAX_ANSWER:', '            if False:'),
    ("a board's answer about another board is accepted", '    if status == 200 and isinstance(body, dict) and body.get("id") == board_id and isinstance(body.get("closed"), bool):', '    if status == 200 and isinstance(body, dict) and isinstance(body.get("closed"), bool):'),
    ('an answer for lists that is not a list is counted', '    good = status == 200 and isinstance(body, list) and all(isinstance(row, dict) for row in body)', '    good = status == 200'),
    ('the days are counted from the local clock', '    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0, tzinfo=None)', '    return datetime.datetime.now().replace(microsecond=0) + datetime.timedelta(hours=9)'),
    ('the days left are rounded and not cut', '        days = left.days  ', '        days = round(left.total_seconds() / 86400)  '),
    ('a token that expires at this very second is not expired', '        if left <= datetime.timedelta(0):', '        if left < datetime.timedelta(0):'),
    ('an empty token is accepted', '    for name, value in (("TRELLO_API_KEY", key), ("TRELLO_API_TOKEN", token)):', '    for name, value in (("TRELLO_API_KEY", key),):'),
    ('a refusal has the code of a result', '        say("Requests sent to Trello: %d." % (len(conn.sent) if conn else 0))\n        code = 2', '        say("Requests sent to Trello: %d." % (len(conn.sent) if conn else 0))\n        code = 1'),
    ('the log may be written through a link', '    elif os.path.islink(path) or os.path.isdir(path) or (os.path.exists(path) and (not os.path.isfile(path) or os.stat(path).st_nlink > 1)):', '    elif os.path.isdir(path):'),
    ('--warn-days is not used', '        if days < warn_days:\n            soon = True', '        if days < WARN_DAYS:\n            soon = True'),
    ('a token that names another member is accepted', '    if body["idMember"] != me:', '    if False:'),
    ('a token record that could not be read is accepted', '    if not good:\n        raise Unusable("Trello did not say what this token may do in a form', '    if permissions is None:\n        permissions = []\n    if False:\n        raise Unusable("Trello did not say what this token may do in a form'),
    ('warnings end as a pass', '        return 4 if soon else 3', '        return 0'),
    ('the addresses built are not searched', '    if any(piece in text or piece in kept or piece in built for secret in secrets for piece in pieces(secret)):', '    if any(piece in text or piece in kept for secret in secrets for piece in pieces(secret)):'),
    ('the output is not searched', '    if any(piece in text or piece in kept or piece in built for secret in secrets for piece in pieces(secret)):', '    if any(piece in built for secret in secrets for piece in pieces(secret)):'),
    ('a refusal ends as a pass', '        say("Requests sent to Trello: %d." % (len(conn.sent) if conn else 0))\n        code = 2', '        say("Requests sent to Trello: %d." % (len(conn.sent) if conn else 0))\n        code = 0'),
]

NOT_PLANTED = [
    ("the tool is given a way to send a write", "it would take new code, not one piece replaced. The test test_the_tool_has_no_way_to_send_anything_but_a_get reads the source for one"),
    ("an empty key or token is searched for, and so found everywhere", "a key or token that is empty is refused before a connection is made, so the search never gets one. Planted, it changed nothing a test could see"),
    ("what Trello says in refusing a request is read", "nothing the tool prints or decides comes from the text of a refusal, so reading it changes nothing that can be seen. Planted, no test noticed, and none could"),
    ("no answer from Trello is taken for a rejected token", "the piece of code it would replace is no longer found once only"),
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
    with open(os.path.join(folder, SKILL, "verify.py"), "w", encoding="utf-8") as f:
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
    done = subprocess.run(["git", "-C", PARTICIPANT, "status", "--porcelain", "--untracked-files=all"], capture_output=True, text=True)
    return done.returncode, done.stdout


def main():
    only = sys.argv[1:]
    with open(os.path.join(PARTICIPANT, SKILL, "verify.py"), encoding="utf-8") as f:
        source = f.read()
    before = git_state()
    temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-vc-bugs-"))
    lines = ["Planted bugs: one at a time, in a copy of verify.py, with the tests run against the copy",
             "trello-verify-connection, attempt trello-attempt-017. Made by scripts/planted_bugs.py.", ""]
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
    lines += ["", "Git was asked for the state of the repository before and after, and answered both times: %s." % (
        "the same state, so no bug was left in a real file" if same else "NOT THE SAME STATE, OR GIT COULD NOT ANSWER"),
        "", "This is a list somebody chose. It says these bugs are caught. It does not say the tests are complete.",
        "Every bug here is caught against the made-up Trello. None is a way the real Trello differs from the made-up one: no test here can catch that."]
    if not only:
        with open(os.path.join(ATTEMPT, "logs", "planted-bugs.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
    print("\n".join(line for line in lines if not line.startswith("  caught")))
    return 0 if not missed and not unplanted and same else 1


if __name__ == "__main__":
    sys.exit(main())
