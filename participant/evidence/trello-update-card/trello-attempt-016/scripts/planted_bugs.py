#!/usr/bin/env python3
"""Plants one bug at a time in a COPY of update.py and runs the tests against the copy. A bug the tests do not notice
is a hole in the tests. The real files are never changed: every copy is in a temporary folder, with its own copy of
the made-up Trello, the fixtures and the tests.

Each bug is one piece of update.py replaced by another. A piece not found exactly once means the bug could not be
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
SKILL = os.path.join("skills", "trello-update-card")
KEEP = [SKILL]

BUGS = [
    ('any top-level part of a request is accepted', '        if key not in ("card", "set") + LISTS:', '        if False:'),
    ('any field may be set', '        if key not in SET_FIELDS:', '        if False:'),
    ('a list of cards is accepted', '    if isinstance(data, list) or (isinstance(data, dict) and ("cards" in data or isinstance(data.get("card"), list))):', '    if False:'),
    ('a request that asks for nothing is accepted', '    if not wanted and not any(lists.values()):', '    if False:'),
    ('a name of any length is accepted', 'if not plain_text(text, MAX_TITLE, False) or not text or', 'if not plain_text(text, 10 ** 6, False) or not text or'),
    ('an empty name is accepted', 'or not text or text != text.strip() or MARKUP.search(text):', 'or text != text.strip() or MARKUP.search(text):'),
    ('a name with markup is accepted', ' or text != text.strip() or MARKUP.search(text):', ' or text != text.strip():'),
    ('a name with a space at the end is accepted', 'or not text or text != text.strip() or', 'or not text or'),
    ('a name of two lines is accepted', '        if not plain_text(text, MAX_TITLE, False)', '        if not plain_text(text, MAX_TITLE, True)'),
    ('a description of any length is accepted', '        if not plain_text(text, MAX_DESC, True):', '        if not isinstance(text, str):'),
    ('a character that cannot be seen is accepted in a text', ' and not any(unseen(ch) and not (lines and ch == "\\n") for ch in text)', ''),
    ('a due date in any form is read', '    if not isinstance(text, str) or not DUE_ASKED.fullmatch(text):', '    if not isinstance(text, str):'),
    ('a due date in any year is accepted', '    if moment.year < EARLIEST_YEAR or moment.year > latest:', '    if False:'),
    ('a due date six years ahead is accepted', 'YEARS_AHEAD = 5', 'YEARS_AHEAD = 6'),
    ('a due date in 2019 is accepted', 'EARLIEST_YEAR = 2020', 'EARLIEST_YEAR = 2019'),
    ('eleven labels may be asked', 'MAX_EACH = 10 ', 'MAX_EACH = 11 '),
    ('the same label may be named twice', '        if len(set(rows)) != len(rows):', '        if False:'),
    ('a label may be added and removed at once', '        if both:\n            raise Refused("the request both adds', '        if False:\n            raise Refused("the request both adds'),
    ('any text is taken as a username', '(good_name(row) if labels else USERNAME.fullmatch(row))', '(good_name(row) if labels else True)'),
    ('a title is accepted for the card', '    if not isinstance(data["card"], str) or not CARD_REF.fullmatch(data["card"]):', '    if not isinstance(data["card"], str) or not data["card"]:'),
    ('a board that is not on the allowlist is written to', '    if card["board_id"] not in allowed:', '    if False:'),
    ('a closed board is changed', '    if board["closed"]:', '    if False:'),
    ('an archived card is changed', '    if card["closed"] or here[0]["closed"]:', '    if here[0]["closed"]:'),
    ('a card in an archived list is changed', '    if card["closed"] or here[0]["closed"]:', '    if card["closed"]:'),
    ('an observer may change a card', '    if role not in ("admin", "normal"):', '    if role not in ("admin", "normal", "observer"):'),
    ('a token that cannot write is accepted', '    if not facts["token_write"]:', '    if False:'),
    ('an expired token is accepted', '        if expires[:19] <= now_utc().strftime("%Y-%m-%dT%H:%M:%S"):', '        if False:'),
    ('a label that two labels share is accepted with the first found', '                if len(named) != 1:\n                    raise Refused("THE LABEL', '                if len(named) < 1:\n                    raise Refused("THE LABEL'),
    ('a label is matched whatever its capitals', '                named = [row for row in labels if row["name"] == name]', '                named = [row for row in labels if row["name"].lower() == name.lower()]'),
    ('a member is matched by part of a username', '                named = [row for row in members if row["username"] == username]', '                named = [row for row in members if username[:3] in row["username"]]'),
    ('preview is given a way to write', 'conn = Connection(fake.get, fake.write if writes else None, fake_trello.TOKEN_PATH)', 'conn = Connection(fake.get, fake.write, fake_trello.TOKEN_PATH)'),
    ('the connection sends a write of any shape', '        if not write_shape(method, path, body):\n            raise Refused("the only writes this workflow sends are a card\'s name, description and due date, and one label or one member added to or taken off a card")\n        self.sent.append', '        if False:\n            raise Refused("x")\n        self.sent.append'),
    ('the live connection sends a write of any shape', '        if not write_shape(method, path, body):          # checked here too', '        if False:          # checked here too'),
    ('a PUT may carry any field', 'set(body) <= {"name", "desc", "due"} and all(', 'all('),
    ("a PUT may carry the card's list too", 'set(body) <= {"name", "desc", "due"}', 'set(body) <= {"name", "desc", "due", "idList"}'),
    ('a POST may go to any part of a card', 'if method == "POST" and re.fullmatch(r"/cards/[0-9a-f]{24}/(idLabels|idMembers)", path):', 'if method == "POST" and re.fullmatch(r"/cards/[0-9a-f]{24}/.*", path):'),
    ('a DELETE may remove the card', 'if method == "DELETE" and re.fullmatch(r"/cards/[0-9a-f]{24}/(idLabels|idMembers)/[0-9a-f]{24}", path):', 'if method == "DELETE" and re.fullmatch(r"/cards/[0-9a-f]{24}(/(idLabels|idMembers)/[0-9a-f]{24})?", path):'),
    ('a real write needs no person at a terminal', '            if writes and not person_present(sys.stdin):', '            if False:'),
    ('a change that is already so is offered again', '"already": card[field] == request["set"][field]})', '"already": False})'),
    ('a label already on the card is added again', '"old": on, "new": key == "add_labels", "already": on == (key == "add_labels")})', '"old": on, "new": key == "add_labels", "already": False})'),
    ('a card that has some of the values is not refused', '    if already and len(already) < len(changes) and strict:', '    if False:'),
    ('the old value shown is the new one', 'changes.append({"field": field, "old": card[field], "new": request["set"][field],', 'changes.append({"field": field, "old": request["set"][field], "new": request["set"][field],'),
    ('a preview made while the board changes is shown', '    if after != before or canonical(again) != canonical(proposal):', '    if False:'),
    ('a fingerprint is issued when there is nothing to change', '    if not changing:\n        say("No fingerprint is issued', '    if False:\n        say("No fingerprint is issued'),
    ('the old title is saved in the log', '            out += [("       | %s" % row, SKIP) for row in rows]', '            out += [("       | %s" % row, None) for row in rows]'),
    ('a username is saved in the log', '    return [(shown, "CHANGE %d. A MEMBER is %s: %s." % (number, "ADDED" if change["new"] else "REMOVED", AN_ACCOUNT)),', '    return [(shown, None),'),
    ("an account's id is saved in the list of requests", '        say("  %s %s" % (method, path), "  %s %s" % (method, shown_path(path)))', '        say("  %s %s" % (method, path))'),
    ("the board's name is saved in the log", 'say("              Its name: %s" % read["board"]["name"], "              Its name: " + theirs(read["board"]["name"]))', 'say("              Its name: %s" % read["board"]["name"])'),
    ('the count of cards with the new title is wrong', 'not row["closed"] and tidy(row["name"]) == tidy(new_name))', 'tidy(row["name"]) != tidy(new_name))'),
    ('the snapshot leaves out what cards hold', 'sorted([row["id"], row["list_id"], row["closed"], row["name"], row["description"], row["due"], row["labels"], row["members"]] for row in read["cards"])', 'sorted([row["id"], row["list_id"], row["closed"]] for row in read["cards"])'),
    ('the preview lasts 30 minutes', 'LIMIT_MINUTES = 15', 'LIMIT_MINUTES = 30'),
    ('a confirmation needs no fingerprint', '    if not code:\n        raise Refused("no confirmation was given. A confirmation names', '    if False:\n        raise Refused("no confirmation was given. A confirmation names'),
    ('a confirmation needs no name', '    if not name:\n        raise Refused', '    if False:\n        raise Refused'),
    ('an email address is taken as the confirmer', '    if not good_name(name):\n        raise Refused("the confirming', '    if False:\n        raise Refused("the confirming'),
    ('a changed request is confirmed', '    if (before["source"], before["source_sha"]) != (request["source"], request["source_sha"]):', '    if False:'),
    ('a preview for another request file is confirmed', '    if before.get("request") != request["name"]:', '    if False:'),
    ('an old preview is confirmed', '    if age > datetime.timedelta(minutes=LIMIT_MINUTES):', '    if False:'),
    ('a preview at the limit is refused', '    if age > datetime.timedelta(minutes=LIMIT_MINUTES):', '    if age >= datetime.timedelta(minutes=LIMIT_MINUTES):'),
    ('an altered preview is confirmed', '    if genuine != saved.get("fingerprint") or genuine[:12] != code:', '    if False:'),
    ('a used preview is confirmed again', '    if status != "open":\n        raise Refused("the preview %s has been used', '    if False:\n        raise Refused("the preview %s has been used'),
    ('a written preview is written again', '    if status == "written":\n        return already_written(args, conn, saved, code)', '    if False:\n        return already_written(args, conn, saved, code)'),
    ('a fourth write in ten minutes is sent', '    if burst >= BURST:', '    if False:'),
    ('four writes are allowed in ten minutes', 'BURST = 3 ', 'BURST = 4 '),
    ('two runs may confirm one request at once', '            if now_utc() - since <= datetime.timedelta(minutes=CLAIM_MINUTES):', '            if False:'),
    ('another allowlist file is accepted at confirm', '    if before["allowlist"] != now["allowlist"]:', '    if False:'),
    ('a field that changed since the preview is written over', '        if now != change["old"]:', '        if False:'),
    ('only the first change is compared with the preview', '    for change in changes:\n        now = now_value(change, card)', '    for change in changes[:1]:\n        now = now_value(change, card)'),
    ('a field that now has the value asked for is not a difference', '        if now != change["old"]:', '        if now != change["old"] and now != change["new"]:'),
    ('the first comparison with the preview is left out', '    said += moved_fields(before["changes"], card)', '    pass'),
    ('the last read before the write is not compared', '    late = moved_fields(changes, card)', '    late = []'),
    ('a card moved since the preview is changed', '    if before["list_id"] != now["list_id"]:', '    if False:'),
    ('whether a label is on the card is read from the members', '    return change["id"] in card["labels" if change["field"] == "label" else "members"]', '    return change["id"] in card["members" if change["field"] == "label" else "labels"]'),
    ('the due date is compared with its thousandths', '    return found.group(1) + "Z"', '    return value'),
    ('the due date is sent without its thousandths', '(change["new"][:-1] + ".000Z" if change["new"] else None)', '(change["new"] if change["new"] else None)'),
    ('a cleared due date is sent as an empty text', '(change["new"][:-1] + ".000Z" if change["new"] else None)', '(change["new"][:-1] + ".000Z" if change["new"] else "")'),
    ('the description is sent under the wrong name', 'body["desc" if change["field"] == "description" else change["field"]]', 'body[change["field"]]'),
    ('a label to remove is added', '        if change["new"]:\n            ops.append(("POST"', '        if True:\n            ops.append(("POST"'),
    ('labels are sent to the members', '        part = "idLabels" if change["field"] == "label" else "idMembers"', '        part = "idMembers" if change["field"] == "label" else "idLabels"'),
    ('the name, description and due date are sent one by one', '        ops.append(("PUT", "/cards/%s" % card_id, body, fields))', '        ops += [("PUT", "/cards/%s" % card_id, {key: value}, fields) for key, value in body.items()]'),
    ('after a refused write the rest are still sent', '                stopped = (number, carried, answered)\n                break', '                stopped = (number, carried, answered)\n                continue'),
    ('after a write with no answer the rest are still sent', '                stopped = (number, carried, None)\n                break', '                stopped = (number, carried, None)\n                continue'),
    ('a write with no answer is sent again', '            except (OSError, TimeoutError) as err:\n                say("Write %d of %d (%s): sent, and NO ANSWER', '            except (OSError, TimeoutError) as err:\n                conn._write(method, path, body)\n                say("Write %d of %d (%s): sent, and NO ANSWER'),
    ('a refused first write is reported as written', '            if answered != 200:', '            if answered not in (200, 403):'),
    ('a refused later write is reported as nothing written', '            if answered in REFUSALS and not landed and not earlier:', '            if answered in REFUSALS and not landed:'),
    ('a refused write that was done all the same is reported as nothing written', '            if answered in REFUSALS and not landed and not earlier:', '            if answered in REFUSALS and not earlier:'),
    ('an answer of 500 is taken as a plain refusal', 'REFUSALS = (400, 401, 403, 404) ', 'REFUSALS = (400, 401, 403, 404, 500) '),
    ('the card is not read again when it lags', '        for _ in range(READ_AGAIN):\n            pending =', '        for _ in range(0):\n            pending ='),
    ('the read-back does not look at the values', '            ok = shows(change, card)', '            ok = True'),
    ('the read-back does not look at the fields not asked for', '        same = [field for field in SET_FIELDS if field not in touched and card[field] != base[field]]', '        same = []'),
    ("the read-back does not look at the card's list", '(card["board_id"], card["list_id"], card["closed"]) == (proposal["board_id"], proposal["list_id"], False))]', 'True)]'),
    ("the read-back does not look at the card's other labels and members", '("the card\'s other labels and members are as they were just before the write", other_labels and other_members)', '("the card\'s other labels and members are as they were just before the write", True)'),
    ('a read-back that says NO still ends as done', '        if not all(ok for _, ok in checks):\n            result["status"] = "written, and NOT READ BACK AS ASKED"', '        if False:\n            result["status"] = "written, and NOT READ BACK AS ASKED"'),
    ('the old value is not kept in the record of the write', '              "changes": changes, "outcome": ["not sent"] * len(changes),', '              "changes": [dict(change, old=None) for change in changes], "outcome": ["not sent"] * len(changes),'),
    ('the preview is not marked as used when a run stops part way', '        saved["state"] = "stopped part way"', '        saved["state"] = "open"'),
    ('the preview is not marked as written', '    saved["state"] = "written"\n    save_json(preview_file, saved)\n    say("")\n    finish(args, result)', '    save_json(preview_file, saved)\n    say("")\n    finish(args, result)'),
    ('a second confirmation says the card still has values it has lost', '        still = now_value(change, card) == change["new"]', '        still = True'),
    ('a second confirmation of a lost record goes on to write', '    except (OSError, ValueError, KeyError, TypeError):\n        raise Refused("the preview %s is marked as written, and this state folder\'s record', '    except (ValueError, KeyError, TypeError):\n        raise Refused("the preview %s is marked as written, and this state folder\'s record'),
    ('earlier writes of the same request are not counted', '            count += 1 if record["source_sha"] == source_sha and record["status"] == "written" else 0', '            count += 0'),
    ('the result record leaves out the list', '"List id: %s" % result["list_id"],', ''),
    ("the result record gives a member's id", '            saved.append(words % ("the member\'s id, which is %s" % AN_ACCOUNT[1:-1]))', '            saved.append(words % ("member id %s" % change["id"]))'),
    ('the result record leaves out who confirmed', '            "Confirmed by: %s, at %s" % (result["confirmed_by"], result["confirmed_at"]),', ''),
    ('output that holds a credential is shown and saved', '    if any(secret and secret in text + "".join(pending[1] for pending in PENDING.values()) for secret in secrets):', '    if False:'),
    ('a refusal ends as a pass', '    say("Nothing has been written.")\n    return 1', '    say("Nothing has been written.")\n    return 0'),
    ('a run that needs a person ends as a pass', '            say("Do not confirm again with this fingerprint. Preview again: it reads the card and shows what it holds now.")\n        return 2', '            say("Do not confirm again with this fingerprint. Preview again: it reads the card and shows what it holds now.")\n        return 0'),
    ('a log may be written over another file', '                if not OWN_FILES[kind].match(f.read(200)):', '                if False:'),
    ("a log may be written inside the tool's own folder", '        elif full.casefold() == own.casefold() or full.casefold().startswith(own.casefold() + os.sep):', '        elif False:'),
    ('the last check before the first write, that the card is where it was, is left out', '    if (card["board_id"], card["list_id"], card["closed"]) != (proposal["board_id"], proposal["list_id"], False):\n        raise Refused("just before', '    if False:\n        raise Refused("just before'),
    ('a due date is compared by its day only', '    return found.group(1) + "Z"', '    return found.group(1)[:10] + "T00:00:00Z"'),
    ('a label with the same name and another id is no difference', '    if not said and canonical(before) != canonical(now):', '    if False:'),
    ('a description is compared after its spaces are trimmed', '            changes.append({"field": field, "old": card[field], "new": request["set"][field], "already": card[field] == request["set"][field]})', '            changes.append({"field": field, "old": card[field].strip() if field == "description" else card[field], "new": request["set"][field], "already": card[field] == request["set"][field]})'),
    ('labels and members are sent in the reverse order', '    for change in changes:\n        if change["field"] in SET_FIELDS:\n            continue\n        part =', '    for change in reversed(changes):\n        if change["field"] in SET_FIELDS:\n            continue\n        part ='),
    ('the record of the write is not made before the first request goes', '    save_json(written_file, result)            # written down BEFORE the first request goes', '    pass'),
    ('the credential search leaves the result record out', 'if any(secret and secret in text + "".join(pending[1] for pending in PENDING.values()) for secret in secrets):', 'if any(secret and secret in text for secret in secrets):'),
    ('a written preview whose record is not of a finished write is accepted', '        if not good_record(result) or result["status"] != "written":', '        if False:'),
    ('the second confirmation does not look at labels and members', '        still = now_value(change, card) == change["new"]', '        still = change["field"] not in SET_FIELDS or now_value(change, card) == change["new"]'),
    ('a write of eleven minutes ago is counted in the ten', 'BURST_MINUTES = 10 ', 'BURST_MINUTES = 12 '),
    ('a write Trello plainly refused is counted', '            when = None if refused_plainly else parse(record["written_at"] or record["confirmed_at"])', '            when = parse(record["written_at"] or record["confirmed_at"])'),
    ('a write whose outcome is not known is not counted', '            when = None if refused_plainly else parse(record["written_at"] or record["confirmed_at"])', '            when = None if refused_plainly or not record["written_at"] else parse(record["written_at"])'),
    ('a bare list is taken as an allowlist', '    entries = data.get("sandbox_boards") if isinstance(data, dict) else None', '    entries = data.get("sandbox_boards") if isinstance(data, dict) else data'),
    ('a name given twice in a request file is accepted', '            return json.load(f, object_pairs_hook=no_repeats)', '            return json.load(f)'),
    ('a token for another board is taken as able to write here', 'row.get("modelType") == "Board" and row.get("idModel") in ("*", board_id)]', 'row.get("modelType") == "Board"]'),
    ('a deactivated member counts as a member', '    if len(mine) != 1 or mine[0].get("deactivated") is not False or', '    if len(mine) != 1 or'),
    ("another member's token is accepted", '    if not isinstance(permissions, list) or body.get("idMember") != me:', '    if not isinstance(permissions, list):'),
    ('the snapshot leaves the lists out', '    return sha_of(canonical([sorted([row["id"], row["name"], row["closed"]] for row in read["lists"]),', '    return sha_of(canonical([[],'),
    ('old text is cut on screen with no mark', '    return whole if len(whole) <= limit else "%s  (%d MORE CHARACTERS ARE NOT SHOWN)" % (whole[:limit], len(whole) - limit)', '    return whole[:limit]'),
    ('lines left out of a long text are not counted', '    return rows[:40] + (["(%d MORE LINES ARE NOT SHOWN)" % (len(rows) - 40)] if len(rows) > 40 else [])', '    return rows[:40]'),
    ('a later write is not guarded by a read of its own', '            if number > 1:                  # the first write', '            if False:                  # the first write'),
    ('the guard before a later write does not look at the field', ' or moved_fields(carried, held):', ':'),
    ('the guard before a later write does not look at where the card is', '                if (held["board_id"], held["list_id"], held["closed"]) != (proposal["board_id"], proposal["list_id"], False) or moved_fields(carried, held):', '                if moved_fields(carried, held):'),
    ('the result record gives the value asked for as the value read', '        got = result["read"][number - 1]', '        got = said_value(change, change["new"])'),
    ('a refusal does not list the requests that were sent', '            code = refused(refusal)\n            say("")\n            requests_line(conn)\n            return code', '            code = refused(refusal)\n            return code'),
]

NOT_PLANTED = [
    ("a change to a field the request does not touch stops the update", "it would take new code, not one piece replaced. The test of it is test_a_change_to_a_field_the_request_does_not_touch_does_not_stop_it"),
    ("the key or the token is put in an address", "the address is built in one place from the path and the parameters; the test test_the_key_and_token_go_in_a_header_and_never_in_an_address reads every address sent"),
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
    with open(os.path.join(folder, SKILL, "update.py"), "w", encoding="utf-8") as f:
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
    with open(os.path.join(PARTICIPANT, SKILL, "update.py"), encoding="utf-8") as f:
        source = f.read()
    before = git_state()
    temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-uc-bugs-"))
    lines = ["Planted bugs: one at a time, in a copy of update.py, with the tests run against the copy",
             "trello-update-card, attempt trello-attempt-016. Made by scripts/planted_bugs.py.", ""]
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
