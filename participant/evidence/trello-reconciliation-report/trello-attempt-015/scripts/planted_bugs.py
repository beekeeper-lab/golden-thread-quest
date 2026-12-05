#!/usr/bin/env python3
"""Plants one bug at a time in a COPY of the reconciliation tool and runs the tests against the copy. A bug the tests
do not notice is a hole in the tests. The real files are never changed: every copy is in a temporary folder.

Each bug is one piece of `fetch.py` or `report.py` replaced by another. If a piece is not found exactly once, the bug
could not be planted and the script says so and fails. A bug counts as caught only if every test ran against the
copy and one failed: a copy that could not be loaded counts as not planted.

THE LIST IS ONE SOMEBODY CHOSE. "All caught" means these were caught. It is not a measure of the tests.

Run from anywhere:  python3 -B scripts/planted_bugs.py      Writes logs/planted-bugs.txt at the end.
Exit code 0 if every bug was planted and caught, 1 if not. Nothing is written in the repository while it runs.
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
SKILL = os.path.join(PARTICIPANT, "skills", "trello-reconciliation-report")
R, F = "report.py", "fetch.py"

BUGS = [
    # ---- one record, one state
    (R, "a failed answer is read as an answer", '    if ans is None or ans["outcome"] == "failed":', '    if ans is None:'),
    (R, "a card Trello does not have is not missing", '    elif ans["outcome"] == "no such card":', '    elif False:'),
    (R, "an archived list does not make a record archived", '        if ans["card_archived"] or ans["list_archived"]:', '        if ans["card_archived"]:'),
    (R, "an archived card does not make a record archived", '        if ans["card_archived"] or ans["list_archived"]:', '        if ans["list_archived"]:'),
    (R, "a card on another board is not seen as on another board", 'moved_board, moved_list = ans["board"] != rec["board"], ans["list"] != rec["list"]', 'moved_board, moved_list = False, ans["list"] != rec["list"]'),
    (R, "a card in another list is not moved", 'moved_board, moved_list = ans["board"] != rec["board"], ans["list"] != rec["list"]', 'moved_board, moved_list = ans["board"] != rec["board"], False'),
    (R, "a list is compared by its name", 'moved_board, moved_list = ans["board"] != rec["board"], ans["list"] != rec["list"]', 'moved_board, moved_list = ans["board"] != rec["board"], ans["list_name"] not in ("Backlog", "Doing", "Review", "Shipped", "Icebox")'),
    (R, "stale comes before moved", '        elif moved_board or moved_list:\n            out.update(state="moved",', '        elif (moved_board or moved_list) and not old:\n            out.update(state="moved",'),
    (R, "stale comes before archived", '        if ans["card_archived"] or ans["list_archived"]:', '        if (ans["card_archived"] or ans["list_archived"]) and not old:'),
    (R, "a record at the limit is stale", '    old = age > limit_seconds', '    old = age >= limit_seconds'),
    (R, "a record is stale only at twice the limit", '    old = age > limit_seconds', '    old = age > limit_seconds * 2'),
    (R, "the limit is read as minutes", '    limit_seconds = rules["stale_after_hours"] * 3600', '    limit_seconds = rules["stale_after_hours"] * 60'),
    (R, "every record in place is stale", '        elif old:\n            out.update(state="stale",', '        elif True:\n            out.update(state="stale",'),
    (R, "no record is stale", '        elif old:\n            out.update(state="stale",', '        elif False:\n            out.update(state="stale",'),
    (R, "\"also stale\" is not said", '    if old and out["state"] != "stale":', '    if False:'),
    (R, "\"also moved\" is not said of an archived card", '            if moved_board or moved_list:\n                out["also"].append', '            if False:\n                out["also"].append'),
    (R, "a record that says archived when Trello does not is not remarked on", '        if rec["archived"] and out["state"] != "archived":', '        if False:'),
    (R, "the reason does not say the board is not on the allowlist", '". That board is not on the allowlist, so nothing more was asked about it" if not ans["board_allowed"] else ""', '""'),
    (R, "a card on a board that is not allowed gets the ordinary next action", 'next="refresh the record" if ans["board_allowed"] else', 'next="refresh the record" if True else'),
    (R, "a failed record does not name the kind of error", 'out.update(state="failed", error_class=kind, next=NEXT_FOR[kind],', 'out.update(state="failed", error_class=None, next=NEXT_FOR[kind],'),
    (R, "a failure about the list is reported as about the card", '        about_list = ans is not None and ans["list"] is not None', '        about_list = False'),
    (R, "a record with no answer is said to have been asked about", '"the answers file has no answer for this card" if ans is None else', '"Trello could not be asked about the card" if ans is None else'),
    (R, "the age is counted from the wrong end", '    age = int((now - a_time(rec["synced_at"])).total_seconds())', '    age = abs(int((a_time(rec["synced_at"]) - now).total_seconds())) + 1'),
    (R, "minutes are written wrongly in an age", 'seconds % 3600 // 60, seconds % 60)', 'seconds // 60, seconds % 60)'),
    # ---- the counts
    (R, "counts that do not sum are written anyway", '    if sum(counts.values()) != len(records["records"]) or any(r["state"] not in STATES for r in rows) or len({r["card"] for r in rows}) != len(rows):', '    if False:'),
    (R, "the table gives the count of mapped for every state", '    out += ["| %s | %d |" % (state, counts[state]) for state in STATES]', '    out += ["| %s | %d |" % (state, counts["mapped"]) for state in STATES]'),
    (R, "the total in the table is one too many", '"| **total considered** | **%d** |" % total, "",', '"| **total considered** | **%d** |" % (total + 1), "",'),
    (R, "the number of old records is the number of stale ones", 'limit, sum(1 for r in rows if r["old"]), counts["stale"]), ""]', 'limit, counts["stale"], counts["stale"]), ""]'),
    (R, "the output's count of old records is wrong", 'say("Records older than the limit of %dh, whatever their state: %d." % (rules["stale_after_hours"], sum(1 for r in rows if r["old"])))', 'say("Records older than the limit of %dh, whatever their state: %d." % (rules["stale_after_hours"], counts["stale"]))'),
    # ---- the same input, the same report
    (R, "the report holds something of the run that made it", '    out = [HEADING + records["board"], "",', '    out = [HEADING + records["board"], "<!-- %d -->" % os.getpid(),'),
    (R, "the history grows every time", '        if key not in keys:', '        if True:'),
    (R, "the trend always shows the latest runs", '        trend = history["runs"][:keys.index(key) + 1][-rules["trend_rows"]:]', '        trend = history["runs"][-rules["trend_rows"]:]'),
    (R, "the trend shows every run", '        trend = history["runs"][:keys.index(key) + 1][-rules["trend_rows"]:]', '        trend = history["runs"][:keys.index(key) + 1]'),
    # ---- the page
    (R, "a list's name is shown though no person listed it", '        return " (%s)" % row["list_name"] if row["list_name"] in rules["names"] else ""', '        return " (%s)" % row["list_name"] if row["list_name"] else ""'),
    (R, "a moved card's new list is named though no person listed the name", '            if state in ("moved", "archived") and name_of(r):', '            if state in ("moved", "archived") and r["list_name"]:'),
    (R, "a stale record's age is not given", '            age = "%s; the limit is %dh" % (age_text(r["age"]), limit) if r["old"] else ""', '            age = ""'),
    (R, "the limit is not given beside an age", '            age = "%s; the limit is %dh" % (age_text(r["age"]), limit) if r["old"] else ""', '            age = "%s" % age_text(r["age"]) if r["old"] else ""'),
    (R, "old answers carry no warning", '    if answers_age > limit * 3600:', '    if False:'),
    (R, "answers exactly at the limit carry the warning", '    if answers_age > limit * 3600:', '    if answers_age >= limit * 3600:'),
    (R, "a record with no request is not said to have none", '            if r["log_line"] is None:\n                refs.append("no request was made for this card")', '            if False:\n                refs.append("no request was made for this card")'),
    (R, "the mapped table leaves out the board", '''"| %d | `%s` | `%s` | `%s` | `%s`%s | %s before | %s |" % (r["n"], r["card"], r["short"], r["now_board"], r["now_list"],''', '''"| %d | `%s` | `%s` | `%s` | `%s`%s | %s before | %s |" % (r["n"], r["card"], r["short"], "", r["now_list"],'''),
    (R, "the mapped table leaves out the list", '''r["now_board"], r["now_list"], name_of(r), age_text(r["age"])''', '''r["now_board"], "", name_of(r), age_text(r["age"])'''),
    # ---- what the report step stops on
    (R, "answers made for other records are accepted", '    if data.get("records_sha256") != records_sha:', '    if False:'),
    (R, "an answer for a card in no record is accepted", '    if set(cards) - {r["card"] for r in records["records"]}:', '    if False:'),
    (R, "one card answered twice is accepted", '    if len(set(cards)) != len(cards):\n        raise Stopped("the answers file answers one card twice")', '    if False:\n        raise Stopped("the answers file answers one card twice")'),
    (R, "one card in two records is accepted by the report", '    if len(set(cards)) != len(cards):\n        raise Stopped("the records file has one card twice', '    if False:\n        raise Stopped("the records file has one card twice'),
    (R, "any answers file is accepted", '            and all(good(a) for a in data["answers"])):', '            ):'),
    (R, "a report as of a time before Trello was asked is made", '    if now < fetched:', '    if False:'),
    (R, "a limit of nothing is accepted", 'type(data.get("stale_after_hours")) is int and 1 <= data["stale_after_hours"]', 'type(data.get("stale_after_hours")) is int and 0 <= data["stale_after_hours"]'),
    (R, "a limit that is not a whole number is accepted", 'type(data.get("stale_after_hours")) is int and 1 <=', 'isinstance(data.get("stale_after_hours"), (int, float)) and 1 <='),
    (R, "a name to show may be anything", ' and all(isinstance(n, str) and A_NAME.fullmatch(n) for n in data["list_names_to_show"])', ''),
    (R, "a time may be in any form", '    if not isinstance(value, str) or not A_TIME.fullmatch(value):\n        return None\n    try:\n        return datetime.datetime.strptime(value, TIME_FORMAT)',
     '    if not isinstance(value, str):\n        return None\n    try:\n        return datetime.datetime.strptime(value.replace(" ", "T")[:19] + "Z", TIME_FORMAT)'),
    (R, "--out may have any ending", '    if not args.out.endswith(".md"):', '    if False:'),
    (R, "--history may have any ending", '    if args.history and not args.history.endswith(".json"):', '    if False:'),
    (R, "a history that is not ours is written over", '            if not ok or os.path.islink(args.history):', '            if False:'),
    (R, "a file to be written may be one that is read", "    if len({real(p) for p in writes}) != len(writes) or {real(p) for p in writes} & {real(p) for p in inputs_paths}:", '    if False:'),
    (R, "the words of an unforeseen error are shown", '        say("STOPPED: the program stopped on something it did not foresee (%s)." % type(surprise).__name__)', '        say("STOPPED: the program stopped on something it did not foresee (%s)." % surprise)'),
    # ---- the fetch: by identifier
    (F, "a card is asked for by its short link", '        outcome, kind, status, body = ask_card(conn, card)', '        outcome, kind, status, body = ask_card(conn, rec["short"])'),
    (F, "an answer about another card is accepted", '    if not (isinstance(body, dict) and body.get("id") == card and an_id(body.get("idBoard"))', '    if not (isinstance(body, dict) and an_id(body.get("idBoard"))'),
    (F, "a card answer without a list is accepted", ' and an_id(body.get("idList")) and isinstance(body.get("closed"), bool)):\n        return "failed", "answer cannot be read", 200, None', ' and isinstance(body.get("closed"), bool)):\n        return "failed", "answer cannot be read", 200, None'),
    (F, "a card answer that does not say whether it is archived is accepted", 'an_id(body.get("idList")) and isinstance(body.get("closed"), bool)):\n        return "failed", "answer cannot be read", 200, None', 'an_id(body.get("idList"))):\n        return "failed", "answer cannot be read", 200, None'),
    (F, "404 is a failure and not \"no such card\"", '    if status == 404:\n        return "no such card", None, 404, None', '    if False:\n        return "no such card", None, 404, None'),
    (F, "401 counts as \"no such card\"", '    if status == 404:\n        return "no such card", None, 404, None', '    if status in (404, 401):\n        return "no such card", None, 404, None'),
    (F, "no answer at all counts as \"no such card\"", '    if status is None:\n        return "failed", "could not be reached", None, None\n    if status == 404:', '    if status is None:\n        return "no such card", None, 404, None\n    if status == 404:'),
    (F, "403 is not \"not permitted\"", '    if status in (401, 403):', '    if status in (401,):'),
    (F, "401 is not \"not permitted\"", '    if status in (401, 403):', '    if status in (403,):'),
    (F, "429 is not \"asked too often\"", '    if status == 429:', '    if status == 430:'),
    (F, "only 500 is Trello's own error", '    if isinstance(status, int) and 500 <= status <= 599:', '    if isinstance(status, int) and 500 == status:'),
    (F, "the list of a card on a board that is not allowed is asked about", '            if allowed:\n                if body["idList"] not in lists:', '            if True:\n                if body["idList"] not in lists:'),
    (F, "every board counts as allowed", '            allowed = body["idBoard"] in boards', '            allowed = True'),
    (F, "a list is asked about once for each card in it", '                if body["idList"] not in lists:', '                if True:'),
    (F, "a list that could not be asked about is ignored", '''                else:           # the card answered and its list did not: whether it is archived cannot be known, so the record is failed
                    answer.update(outcome="failed", error_class=kind, status=status, list_archived=None)''', '''                else:
                    answer.update(list_archived=False)'''),
    (F, "a list answer from another board is accepted", ' and isinstance(body.get("closed"), bool) and body.get("idBoard") == board):', ' and isinstance(body.get("closed"), bool)):'),
    (F, "a list answer that does not say whether it is archived is accepted", 'body.get("id") == ident and isinstance(body.get("closed"), bool) and', 'body.get("id") == ident and'),
    (F, "a list that is not there is read as an open list", '        return ("answer cannot be read" if status == 404 else error_class(status)), status, None', '        return None, 200, {"archived": False, "name": None}'),
    (F, "a list's name is kept as it came", '    return None, 200, {"archived": body["closed"], "name": word(body.get("name"))}', '    return None, 200, {"archived": body["closed"], "name": body.get("name")}'),
    (F, "records of a board that is not on the allowlist are fetched", '    if records["board"] not in boards or any(rec["board"] != records["board"] for rec in records["records"]):', '    if any(rec["board"] != records["board"] for rec in records["records"]):'),
    (F, "records of more than one board are fetched", '    if records["board"] not in boards or any(rec["board"] != records["board"] for rec in records["records"]):', '    if records["board"] not in boards:'),
    (F, "records made from the other Trello are fetched", '    if records["source"] != source:', '    if False:'),
    (F, "one card in two records is accepted by the fetch", '    if len(set(cards)) != len(cards) or len(set(rec["short"] for rec in data["records"])) != len(cards):', '    if False:'),
    (F, "two records with one short link are accepted", '    if len(set(cards)) != len(cards) or len(set(rec["short"] for rec in data["records"])) != len(cards):', '    if len(set(cards)) != len(cards):'),
    (F, "any number of records is fetched", '    if len(cards) > MAX_RECORDS:', '    if False:'),
    (F, "a record may hold more than six things", 'isinstance(rec, dict) and set(rec) == {"card", "short", "board", "list", "archived", "synced_at"} and', 'isinstance(rec, dict) and'),
    (F, "a date that does not exist is accepted", '    try:\n        datetime.datetime.strptime(value, TIME_FORMAT)\n    except ValueError:\n        return False\n    return True', '    return True'),
    (F, "the answers do not say when Trello was asked", '    fetched_at = clock()', '    fetched_at = "2000-01-01T00:00:00Z"'),
    (F, "the answers name other records", '"records_sha256": records_sha, "fetched_at"', '"records_sha256": "0" * 64, "fetched_at"'),
    (F, "an answer names the wrong line of the log", '        return len(log)\n', '        return len(log) + 1\n'),
    (F, "the log does not give the status", '''log.append("%04d  GET %-38s %-4s %s" % (len(log) + 1, path, status if status is not None else "none", outcome))''', '''log.append("%04d  GET %-38s %-4s %s" % (len(log) + 1, path, "200", outcome))'''),
    (F, "the fetch log does not name its records", '"Asked of %s, beginning at %s, for the records with SHA-256 %s." % ("a real Trello" if source == "live" else "the made-up Trello", fetched_at, records_sha)]', '"Asked of %s, beginning at %s." % ("a real Trello" if source == "live" else "the made-up Trello", fetched_at)]'),
    (F, "answers are saved though the fetch log could not be", '''            except OSError:
                raise Refused("the fetch log could not be written''', '''            except ZeroDivisionError:
                raise Refused("the fetch log could not be written'''),
    # ---- the snapshot
    (F, "a snapshot reads a board that is not on the allowlist", '    if args.board not in load_allowlist(args.allowlist):', '    if load_allowlist(args.allowlist) is None:'),
    (F, "a snapshot does not record a card as archived for its list", '"archived": row["closed"] or row["idList"] in closed_lists,', '"archived": row["closed"],'),
    (F, "a snapshot asks for open cards only", '{"filter": "all", "fields": "idBoard,idList,closed,shortLink",', '{"filter": "open", "fields": "idBoard,idList,closed,shortLink",'),
    (F, "a snapshot asks for open lists only", '{"filter": "all", "fields": "name,closed,idBoard"}', '{"filter": "open", "fields": "name,closed,idBoard"}'),
    (F, "a snapshot of a board with too many cards is taken in part", '    if len(cards) >= READ_LIMIT:', '    if False:'),
    (F, "a snapshot with one card twice is accepted", '    if len(set(row["id"] for row in cards)) != len(cards) or len(set(row["shortLink"] for row in cards)) != len(cards):', '    if False:'),
    (F, "a snapshot with a card in an unknown list is accepted", '    if unknown:\n        raise Refused', '    if False:\n        raise Refused'),
    (F, "a snapshot's records are not sorted", '               for row in sorted(cards, key=lambda r: r["id"])]', '               for row in sorted(cards, key=lambda r: r["id"], reverse=True)]'),
    (F, "a snapshot keeps the card's title", '''"board": args.board, "list": row["idList"], "archived"''', '''"board": args.board, "title": row.get("name"), "list": row["idList"], "archived"'''),
    # ---- a real Trello
    (F, "a real Trello can be asked anything", '''        if not re.fullmatch(r"/(cards|lists)/[0-9a-f]{24}|/boards/[0-9a-f]{24}(/lists|/cards)?", path):''', '        if False:'),
    (F, "a real Trello can be asked for a list's cards", '''r"/(cards|lists)/[0-9a-f]{24}|/boards/[0-9a-f]{24}(/lists|/cards)?"''', '''r"/(cards|lists|boards)/[0-9a-f]{24}(/lists|/cards)?"'''),
    (F, "a real request is a POST", 'urllib.parse.urlencode(params) if params else ""), method="GET")', 'urllib.parse.urlencode(params) if params else ""), method="POST")'),
    (F, "the key and the token go in the address", '''        request = urllib.request.Request(API + path + ("?" + urllib.parse.urlencode(params) if params else ""), method="GET")''',
     '''        request = urllib.request.Request(API + path + "?" + urllib.parse.urlencode(dict(params or {}, key=key, token=token)), method="GET")'''),
    (F, "redirects are followed", 'opener = opener or urllib.request.build_opener(NoRedirect)', 'opener = opener or urllib.request.build_opener()'),
    (F, "a redirect is allowed by the handler", '    def redirect_request(self, *args, **kwargs):\n        return None', '    def redirect_request(self, *args, **kwargs):\n        return urllib.request.HTTPRedirectHandler.redirect_request(self, *args, **kwargs)'),
    (F, "a credential with a stray character is used", '        if not CREDENTIAL.fullmatch(value):', '        if False:'),
    (F, "a credential about to be saved does not stop the run", '            if any(secret and secret in json.dumps(data) + log_text for secret in secrets):', '            if False:'),
    (F, "a credential in the output is shown", '    if any(secret and secret in text for secret in secrets):\n        print("STOPPED', '    if False:\n        print("STOPPED'),
    (F, "an answer of any size is read", '            if len(raw) > MAX_ANSWER:', '            if False:'),
    (F, "--state is accepted against a real Trello", '''            if args.state:
                raise Refused("--state is for the made-up Trello only")''', '''            if False:
                pass'''),
    (F, "a made-up clock is accepted against a real Trello", '            if args.source != "fake":\n                raise Refused("--pretend-now is for the made-up Trello only', '            if False:\n                raise Refused("--pretend-now is for the made-up Trello only'),
    (F, "a request that is not a GET is not noticed", '        return all(method.startswith("GET") and body is False for method, _, body, _ in self.sent if method != "?")', '        return True'),
    (F, "a request with a body is not noticed", 'method.startswith("GET") and body is False for method, _, body, _', 'method.startswith("GET") for method, _, body, _'),
    # ---- places
    (F, "--out may have any ending", '    if not args.out.endswith(".json"):', '    if False:'),
    (F, "a log may have any ending", '    if any(not p.endswith(".txt") for p in logs):', '    if False:'),
    (F, "a file to be written may be one that is read", '    if any(same_file(a, b) for i, a in enumerate(paths) for b in paths[i + 1:]) or any(same_file(p, q) for p in paths for q in inputs):', '    if False:'),
    (F, "a file that is not ours is written over by --out", '''        if not ok:
            raise Refused("--out names a file that is there already''', '''        if False:
            raise Refused("--out names a file that is there already'''),
    (F, "a log that is not ours is written over", '''            if not ok:
                raise Refused("a log names a file that is there already''', '''            if False:
                raise Refused("a log names a file that is there already'''),
    (F, "the words of an unforeseen error are shown", '        say("REFUSED: the tool stopped on something it did not foresee (%s)." % type(surprise).__name__)', '        say("REFUSED: the tool stopped on something it did not foresee (%s)." % surprise)'),
    # ---- brought up to date, and added, after the two readers
    (R, "an archived card that also moved needs nothing done", '"nothing to do: the record already says so" if rec["archived"] and not (moved_board or moved_list) else', '"nothing to do: the record already says so" if rec["archived"] else'),
    (R, "every archived record needs nothing done", '"nothing to do: the record already says so" if rec["archived"] and not (moved_board or moved_list) else', '"nothing to do: the record already says so" if True else'),
    (R, "the history is written even when nothing was added", '        if added:\n            write_whole(args.history,', '        if args.history:\n            history["runs"].append(dict(history["runs"][-1], key="again"))\n            write_whole(args.history,'),
    (R, "the report is written again though it is the same", '        if not same:\n            write_whole(args.out, text.encode("utf-8"))', '        if True:\n            write_whole(args.out, text.encode("utf-8"))'),
    (R, "the time of the report plays no part in the history's key", '% (records_sha, answers_sha, rules_sha, log_sha, args.now)).encode("ascii")', '% (records_sha, answers_sha, rules_sha, log_sha, "")).encode("ascii")'),
    (R, "the answers play no part in the history's key", '% (records_sha, answers_sha, rules_sha, log_sha, args.now)).encode("ascii")', '% (records_sha, "", rules_sha, log_sha, args.now)).encode("ascii")'),
    (R, "the rules play no part in the history's key", '% (records_sha, answers_sha, rules_sha, log_sha, args.now)).encode("ascii")', '% (records_sha, answers_sha, "", log_sha, args.now)).encode("ascii")'),
    (R, "the fetch log plays no part in the history's key", '% (records_sha, answers_sha, rules_sha, log_sha, args.now)).encode("ascii")', '% (records_sha, answers_sha, rules_sha, "", args.now)).encode("ascii")'),
    (R, "a log line is quoted though it does not say what the answer says", '                elif log_lines.get(number) == wanted:', '                elif log_lines.get(number):'),
    (R, "an error class may be any words", '            return (a["error_class"] in ERROR_CLASSES and', '            return (isinstance(a["error_class"], str) and'),
    (R, "a report that is not ours is written over", '    if os.path.lexists(args.out) and not begins_as(args.out, None, re.compile(', '    if False and not begins_as(args.out, None, re.compile('),
    (R, "a file with only a report's heading is written over", ' + rb"[0-9a-f]{24}\\n\\n" + re.escape(REPORT_MARK.encode("utf-8")) + rb"\\n")):', ')):'),
    (R, "--log may have any ending", '        if getattr(args, "log", None) and not args.log.endswith(".txt"):', '        if False:'),
    (R, "a refusal is written to --log though the place was refused", '        log = args.log if ACCEPTED and getattr(args, "log", None) else None', '        log = getattr(args, "log", None)'),
    (R, "--log is written over whatever is there", '    if args.log and os.path.lexists(args.log) and not begins_as(args.log, None, OUTPUT_STARTS):', '    if False:'),
    (R, "a link counts as one of this program's files", '        if os.path.islink(path) or not os.path.isfile(path):\n            return False', '        if not os.path.isfile(path):\n            return False'),
    (R, "a fetch log that is no fetch log is accepted", '    if (len(raw) > MAX_FILE or not lines[0].startswith("Fetch log.")', '    if False and (len(raw) > MAX_FILE or not lines[0].startswith("Fetch log.")'),
    (R, "a fetch log of another time is accepted", '\n            or ("beginning at %s," % fetched_at) not in lines[1]):', '):'),
    (R, "the fetch log is named by its file name", 'log_sha[:16] if args.fetch_log else None)', 'os.path.basename(args.fetch_log) if args.fetch_log else None)'),
    (R, "the report is not put back when the history cannot be written", '            elif not same:\n                write_whole(args.out, before)', '            elif False:\n                write_whole(args.out, before)'),
    (R, "a new report is left when the history cannot be written", '            if before is None:\n                os.remove(args.out)', '            if False:\n                os.remove(args.out)'),
    (R, "a temporary file is left when a write fails", '        try:\n            os.remove(tmp)\n        except OSError:\n            pass\n        raise\n', '        raise\n'),
    (R, "a history that holds this run with other counts is accepted", '        elif history["runs"][keys.index(key)] != mine:', '        elif False:'),
    (R, "a history line whose counts do not sum is accepted", '\n                          and sum(run[s] for s in STATES) == run["total"] for run in history["runs"])', ' for run in history["runs"])'),
    (R, "a history line with a count below nothing is accepted", 'all(type(run.get(s)) is int and run[s] >= 0 for s in STATES)', 'all(type(run.get(s)) is int for s in STATES)'),
    (R, "a history with one run twice is accepted", '\n                  and len({run["key"] for run in history["runs"]}) == len(history["runs"]))', ')'),
    (R, "an answered card may have any status", ' and a["status"] == 200 and a["log_line"] is not None and', ' and a["log_line"] is not None and'),
    (R, "an answered card need not name its line of the log", ' and a["status"] == 200 and a["log_line"] is not None and', ' and a["status"] == 200 and'),
    (R, "\"no such card\" may have any status", '        return a["error_class"] is None and a["status"] == 404 and a["board"] is None and a["list"] is None', '        return a["error_class"] is None'),
    (R, "a card on the records' own board may be marked as not allowed", ' and (a["board_allowed"] or a["board"] != records["board"])', ''),
    (R, "a list's name in the answers need not be plain", '        if a["list_name"] is not None and A_NAME.fullmatch(a["list_name"]) is None:\n            return False', '        if False:\n            return False'),
    (R, "a list on a board that is not allowed may be named", 'else a["list_archived"] is None and a["list_name"] is None))', 'else a["list_archived"] is None))'),
    (R, "a failed answer's list may be any words", ' and (a["list"] is None or an_id(a["list"])) and a["status"] not in', ' and a["status"] not in'),
    (R, "answers of another board or another Trello are accepted", '    if data.get("board") != records["board"] or data.get("source") != records.get("source"):', '    if False:'),
    (R, "a record of another board is accepted by the report", '    if any(r["board"] != data["board"] for r in data["records"]):', '    if False:'),
    (R, "a record refreshed after Trello was asked is accepted", '    if any(a_time(r["synced_at"]) > fetched for r in records["records"]):', '    if False:'),
    (R, "a short link may have more after it", 'SHORT.fullmatch(r["short"]) is not None\n                  and isinstance(r["archived"], bool)', 'SHORT.match(r["short"]) is not None\n                  and isinstance(r["archived"], bool)'),
    (R, "a name is shown whatever its capitals", '        return " (%s)" % row["list_name"] if row["list_name"] in rules["names"] else ""', '        return " (%s)" % row["list_name"] if row["list_name"] and row["list_name"].lower() in [n.lower() for n in rules["names"]] else ""'),
    (R, "an exception that Trello answered has an empty error cell", '("none: Trello answered 404" if state == "missing" else "none: Trello answered")', '""'),
    (R, "the next action for \"asked too often\" is another's", '    "asked too often": "wait, then fetch again",', '    "asked too often": "fetch again later",'),
    (R, "the header says nothing passed since Trello was asked", '(now.strftime(TIME_FORMAT), age_text(answers_age)),', '(now.strftime(TIME_FORMAT), age_text(0)),'),
    (R, "the header gives the wrong limit", '"- A record is stale when it was last refreshed more than %d hours before that time." % limit,', '"- A record is stale when it was last refreshed more than %d hours before that time." % (limit + 1),'),
    (R, "the output's total is one too many", '    say("  %-9s %d" % ("total", len(rows)))', '    say("  %-9s %d" % ("total", len(rows) + 1))'),
    (R, "a card Trello could not be reached for is said to have been answered about", '"Trello could not be reached, so nothing is known about the card" if kind == "could not be reached" else', '"Trello gave no usable answer about the card" if kind == "could not be reached" else'),
    (R, "printing fails on a terminal that cannot show a letter", '    except UnicodeEncodeError:\n        print(text.encode("ascii", "backslashreplace").decode("ascii"))', '    except UnicodeEncodeError:\n        raise'),
    (F, "a list's name is kept whatever is in it", '    return text if isinstance(text, str) and A_NAME.fullmatch(text) is not None else None', '    return text if isinstance(text, str) else None'),
    (F, "a list's name is trimmed and cut to make it fit", '    return text if isinstance(text, str) and A_NAME.fullmatch(text) is not None else None', '    return text.strip()[:40] if isinstance(text, str) and A_NAME.fullmatch(text.strip()[:40]) else None'),
    (F, "the fetch never gives up", '        return run[1] >= GIVE_UP_AFTER', '        return False'),
    (F, "failures of different kinds are counted together", '[kind, run[1] + 1 if kind == run[0] else 1] if kind in GIVE_UP_KINDS else [None, 0]', '[kind, run[1] + 1] if kind in GIVE_UP_KINDS else [None, 0]'),
    (F, "an answer in between does not start the count again", '[kind, run[1] + 1 if kind == run[0] else 1] if kind in GIVE_UP_KINDS else [None, 0]', '[kind, run[1] + 1 if kind == run[0] else 1] if kind in GIVE_UP_KINDS else run[:]'),
    (F, "only a dead connection makes the fetch give up", 'GIVE_UP_KINDS = ("could not be reached", "not permitted", "asked too often", "Trello\'s own error")', 'GIVE_UP_KINDS = ("could not be reached",)'),
    (F, "a rate limit does not make the fetch give up", '"not permitted", "asked too often", "Trello\'s own error")', '"not permitted", "Trello\'s own error")'),
    (F, "an answer that cannot be read counts towards giving up", 'GIVE_UP_KINDS = ("could not be reached",', 'GIVE_UP_KINDS = ("answer cannot be read", "could not be reached",'),
    (F, "there is no pause between real requests", '    return Connection(get, "api.trello.com", PAUSE_SECONDS), [key, token]', '    return Connection(get, "api.trello.com"), [key, token]'),
    (F, "there is a pause before the first request too", '        if self.pause and self.sent:', '        if self.pause:'),
    (F, "everything about a card is asked for", 'conn.get("/cards/%s" % card, {"fields": "idBoard,idList,closed,shortLink"})', 'conn.get("/cards/%s" % card, {"fields": "all"})'),
    (F, "everything about a list is asked for", 'conn.get("/lists/%s" % ident, {"fields": "name,closed,idBoard"})', 'conn.get("/lists/%s" % ident, {"fields": "all"})'),
    (F, "a real request has no time limit", '            with opener.open(request, timeout=TIMEOUT_SECONDS) as response:', '            with opener.open(request) as response:'),
    (F, "a snapshot does not say how many cards it will take", '"fields": "idBoard,idList,closed,shortLink", "limit": str(READ_LIMIT)}', '"fields": "idBoard,idList,closed,shortLink"}'),
    (F, "a snapshot takes a list that says it is on another board", ' and row.get("idBoard") == args.board for row in lists)', ' for row in lists)'),
    (F, "a snapshot takes a card that says it is on another board", ' and row.get("idBoard") == args.board for row in cards)', ' for row in cards)'),
    (F, "a snapshot that would save a credential goes through", '    if any(secret and secret in json.dumps(data) for secret in secrets):', '    if False:'),
    (F, "the fetch log stays when the answers cannot be saved", '                    os.remove(args.fetch_log)           # no log is left that no answers point at', '                    pass'),
    (F, "a link in place of a log is written through", '                if os.path.islink(p):\n                    raise ValueError', '                if False:\n                    raise ValueError'),
    (F, "a link in place of --out is accepted", '            if os.path.islink(args.out):\n                raise ValueError', '            if False:\n                raise ValueError'),
    (F, "a temporary file is left when the answers cannot be saved", '        try:\n            os.remove(tmp)\n        except OSError:\n            pass\n        raise Refused("the file could not be written where --out says', '        raise Refused("the file could not be written where --out says'),
    (F, "a card whose list failed keeps the card's own status", 'answer.update(outcome="failed", error_class=kind, status=status, list_archived=None)', 'answer.update(outcome="failed", error_class=kind, list_archived=None)'),
    (F, "the output does not say it was searched", '        text += "\\n\\nThe output above, and the answers', '        "\\n\\nThe output above, and the answers'),
]

NOT_PLANTED = [
    ("a list's name in the answers may be any length", "a name must also be plain, and a plain name is at most 40 characters, so the second rule already refuses it."),
    ("a record newer than the report's time is accepted", "a record newer than the time Trello was asked is refused, and that time is never later than the report's."),
    ("a fetch-log line of any shape is read", "a line is quoted only if it reads exactly as the answer says, so a line of another shape is never quoted either way."),
    ("what Trello says in refusing is read (fetch.py)", "the words would be read into memory and never used: only the status is."),
    ("a network error's own words are passed on (fetch.py)", "the connection drops the error whole and keeps only that no answer came."),
    ("the mapped table shows the record's board and list instead of Trello's", "for a mapped record the two are the same by definition, so nothing changes that can be seen."),
]

BASELINE = [0]


def run_tests(folder):
    done = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=folder, capture_output=True, text=True, timeout=900)
    return done.returncode, (done.stdout + done.stderr).strip().split("\n")


def plant(sources, bug, temp, number):
    name, label, old, new = bug
    if sources[name].count(old) != 1:
        return label, "COULD NOT BE PLANTED (the piece was found %d times in %s)" % (sources[name].count(old), name)
    folder = os.path.join(temp, "bug-%03d" % number, "skill")
    shutil.copytree(SKILL, folder, ignore=shutil.ignore_patterns("__pycache__"))
    with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
        f.write(sources[name].replace(old, new))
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
    sources = {}
    for name in (R, F):
        with open(os.path.join(SKILL, name), encoding="utf-8") as f:
            sources[name] = f.read()
    before = git_state()
    temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-trec-bugs-"))
    lines = ["Planted bugs: one at a time, in a copy of fetch.py or report.py, with the tests run against the copy",
             "trello-reconciliation-report, attempt trello-attempt-015. Made by scripts/planted_bugs.py.", ""]
    try:
        clean = os.path.join(temp, "clean", "skill")
        shutil.copytree(SKILL, clean, ignore=shutil.ignore_patterns("__pycache__"))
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
            results = list(pool.map(lambda pair: (pair[1][0],) + plant(sources, pair[1], temp, pair[0]), enumerate(bugs)))
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    after = git_state()
    caught = [r for r in results if r[2] == "caught"]
    missed = [r for r in results if r[2] == "MISSED"]
    unplanted = [r for r in results if r[2].startswith("COULD NOT")]
    for name, label, outcome in results:
        lines.append("  %-11s %-10s %s%s" % (outcome if outcome in ("caught", "MISSED") else "NOT PLANTED", name, label, "" if outcome in ("caught", "MISSED") else "   " + outcome))
    lines += ["", "PLANTED: %d. CAUGHT BY THE TESTS: %d. MISSED: %d. COULD NOT BE PLANTED: %d." % (len(results) - len(unplanted), len(caught), len(missed), len(unplanted))]
    if missed:
        lines.append("MISSED: " + "; ".join(r[1] for r in missed))
    lines += ["", "THOUGHT OF AND NOT PLANTED, because the change cannot be seen from outside:"]
    lines += ["  %s: %s" % pair for pair in NOT_PLANTED]
    same = before == after and before[0] == 0
    lines += ["", "Git was asked for the state of the repository before and after, and answered both times: %s." % (
        "the same state, so no bug was left in a real file" if same else "NOT THE SAME STATE, OR GIT COULD NOT ANSWER"),
        "", "This is a list somebody chose. It says these bugs are caught. It does not say the tests are complete."]
    if not only:
        with open(os.path.join(ATTEMPT, "logs", "planted-bugs.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
    print("\n".join(line for line in lines if not line.startswith("  caught")))
    return 0 if not missed and not unplanted and same else 1


if __name__ == "__main__":
    sys.exit(main())
