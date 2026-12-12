#!/usr/bin/env python3
"""Asks Trello what became of each local record's card, BY THE CARD'S IDENTIFIER, and saves the answers for
`report.py` to make the report from. IT ONLY READS TRELLO.

    fetch.py snapshot --source live|fake --board BOARD_ID --allowlist FILE --out RECORDS.json [--log FILE.txt]
    fetch.py fetch    --source live|fake --records RECORDS.json --allowlist FILE --out ANSWERS.json --fetch-log LOG.txt

THERE IS NO WAY TO WRITE TO TRELLO IN THIS FILE. Every request is made by one function, and that function sends GET
and nothing else. What the output says about the requests is read back from each request as it was built.

A LOCAL RECORD is six things about one card, and nothing else: the card's identifier, its short link, the board and
the list it was in, whether it was archived, and when the record was last refreshed. NO TITLE, NO DESCRIPTION AND NO
PERSON IS KEPT, in the records or in the answers.

`snapshot` makes local records from a board as it is now: every card, archived ones included. It is how the records
of a real board come to exist. (The made-up records of the fixture are made by `fake_trello.py`.)

`fetch` asks about EACH RECORD'S CARD BY ITS IDENTIFIER: `GET /cards/{id}`. It does not list a board and look the
card up in the listing, and it never matches a card by its list or its name. So a card that was moved to another
list, or to another board, is still found. The answer gives the board and the list the card is in NOW.
For a card on an allowlisted board, the list is then asked about too (`GET /lists/{id}`, once for each list): whether
it is archived, and its name. For a card that is now on a board that is NOT on the allowlist, nothing more is asked:
the board's identifier is recorded, and that is all.

EVERY ANSWER IS ONE OF THREE:
    answered        Trello described the card
    no such card    Trello answered 404. THIS CANNOT TELL A DELETED CARD FROM ONE MOVED TO A BOARD THIS TOKEN'S
                    MEMBER CANNOT SEE, if Trello answers 404 for those
    failed          anything else, with THE KIND OF ERROR and nothing more:
                        not permitted            401 or 403
                        asked too often          429
                        Trello's own error       500 to 599
                        could not be reached     no answer came
                        answer cannot be read    an answer that is not a card, or is another card than the one asked;
                                                 or, for the card's list, a 404, an answer that is not that list,
                                                 or a list that says it is on another board than the card
                        unexpected status        any other status
                    A card that answered and whose list did not is FAILED: whether it is archived is not known.
                    WHAT TRELLO SAYS IN REFUSING IS NEVER READ. Only the status is.
A failed request is not tried again. The report's next action for it is to run the fetch again.
AFTER FIVE REQUESTS IN A ROW THAT FAIL IN THE SAME WAY (could not be reached, not permitted, asked too often, or
Trello's own error), THE REST ARE NOT ASKED. "In a row" is over every request, for a card or for a list: a request
that is answered in between starts the count again. A list is asked about once, also when that fails. They are recorded as failed, "not asked: the
fetch had stopped after repeated failures". So a dead connection, a bad token or a rate limit does not mean hundreds
of doomed requests. Against a real Trello there is a short pause before each request after the first, to stay well
under Trello's limits; the length is in PAUSE_SECONDS.

THE FETCH LOG (--fetch-log) has one numbered line for every request: the number, the path asked for, the status,
and the outcome. Identifiers only: no name, no title, none of Trello's words. Each answer in the answers file names
its line, so that each exception in the report can point at the request it came from.

THE ANSWERS FILE names the records file it was made for, by that file's SHA-256 checksum. The report refuses answers
made for other records. `fetched_at` is when the fetch began, by this computer's clock, in UTC.

A LIST'S NAME is somebody's text. It is kept in the answers file ONLY IF IT IS A PLAIN NAME AS IT STANDS: at most 40
characters, each a letter a to z, a digit, a space or one of . _ / ( ) ' -, with no space at either end. Any other
name is not kept at all: nothing is cut or cleaned to make it fit. The report shows a kept name only if a person
wrote exactly that name in the rules file. A plain name is still somebody's words, and it is in the answers file.

THE BOARD OF THE RECORDS MUST BE ON THE ALLOWLIST: a file with {"sandbox_boards": [ids]}.

--pretend-now TIME is for tests, and is refused against the real Trello: it sets the clock.
--out must end in .json and is written over only if it is already a file of the same kind. Logs must end in .txt.

For a live run the key and the token come from the environment variables TRELLO_API_KEY and TRELLO_API_TOKEN. Neither
is stored. They are sent in a header, never in an address. The output of both commands, and the answers and the
fetch log before they are saved, are searched for both. (A snapshot's records hold identifiers and one time.)

Exit codes: 0 the file was written (a fetch with failed answers still exits 0: the failures are in the file);
1 refused, and nothing kept (if the answers cannot be saved after the fetch log was, the log is taken away again);
2 the command line could not be read.
"""
import argparse
import datetime
import hashlib
import http.client
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

RECORDS_FORMAT = "trello-reconciliation-records/1"
ANSWERS_FORMAT = "trello-reconciliation-answers/1"
API = "https://api.trello.com/1"
TRELLO_ID = re.compile(r"[0-9a-f]{24}")
SHORT = re.compile(r"[A-Za-z0-9]{8}")
CREDENTIAL = re.compile(r"[A-Za-z0-9._~+/=-]{8,400}")
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
A_TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
READ_LIMIT = 1000
MAX_RECORDS = 2000
GIVE_UP_AFTER = 5
PAUSE_SECONDS = 0.15
GIVE_UP_KINDS = ("could not be reached", "not permitted", "asked too often", "Trello's own error")
A_NAME = re.compile(r"[A-Za-z0-9._/()'-]([A-Za-z0-9 ._/()'-]{0,38}[A-Za-z0-9._/()'-])?")
TIMEOUT_SECONDS = 30
MAX_ANSWER = 20 * 1024 * 1024
MAX_FILE = 20 * 1024 * 1024
OUTCOMES = ("answered", "no such card", "failed")
ERROR_CLASSES = ("not permitted", "asked too often", "Trello's own error", "could not be reached", "answer cannot be read", "unexpected status",
                 "not asked: the fetch had stopped after repeated failures")

LINES = []


class Refused(Exception):
    """Nothing was written. The message is the reason."""


def say(text=""):
    LINES.append(text)


def word(text):
    """A name someone chose (a list's), kept only if it is a plain name exactly as it stands. Nothing is cut or cleaned."""
    return text if isinstance(text, str) and A_NAME.fullmatch(text) is not None else None


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime(TIME_FORMAT)


def a_time(value):
    """Whether a value is a time exactly as this tool writes one, and a real one."""
    if not isinstance(value, str) or not A_TIME.fullmatch(value):
        return False
    try:
        datetime.datetime.strptime(value, TIME_FORMAT)
    except ValueError:
        return False
    return True


def an_id(value):
    return isinstance(value, str) and TRELLO_ID.fullmatch(value) is not None


def file_sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def error_class(status):
    """The kind of error a status is. The words Trello sends with it are never looked at."""
    if status in (401, 403):
        return "not permitted"
    if status == 429:
        return "asked too often"
    if isinstance(status, int) and 500 <= status <= 599:
        return "Trello's own error"
    return "unexpected status"


# ---------------------------------------------------------------- the records


def good_record(rec):
    return (isinstance(rec, dict) and set(rec) == {"card", "short", "board", "list", "archived", "synced_at"} and an_id(rec["card"]) and an_id(rec["board"]) and an_id(rec["list"])
            and isinstance(rec["short"], str) and SHORT.fullmatch(rec["short"]) is not None and isinstance(rec["archived"], bool) and a_time(rec["synced_at"]))


def load_records(path):
    """The local records, checked whole. Returns (the file's contents, its SHA-256)."""
    try:
        with open(path, "rb") as f:
            raw = f.read(MAX_FILE + 1)
        data = json.loads(raw.decode("utf-8")) if len(raw) <= MAX_FILE else None
    except (OSError, ValueError, RecursionError):
        data = None
    if not (isinstance(data, dict) and data.get("format") == RECORDS_FORMAT and data.get("source") in ("fake", "live") and an_id(data.get("board"))
            and isinstance(data.get("records"), list) and all(good_record(rec) for rec in data["records"])):
        raise Refused("the records file could not be read as local records of this tool's format. Every record is a card, a short link, a board, a list, whether archived, and a time")
    cards = [rec["card"] for rec in data["records"]]
    if len(set(cards)) != len(cards) or len(set(rec["short"] for rec in data["records"])) != len(cards):
        raise Refused("the records file has one card twice. A card that was counted twice would make the counts wrong")
    if len(cards) > MAX_RECORDS:
        raise Refused("the records file has more than %d records. One request is made for each, and this tool does not make that many" % MAX_RECORDS)
    return data, hashlib.sha256(raw).hexdigest()


def load_allowlist(path):
    try:
        with open(path, encoding="utf-8") as f:
            boards = json.load(f)["sandbox_boards"]
        ok = isinstance(boards, list) and all(an_id(b) for b in boards)
    except (OSError, ValueError, KeyError, TypeError):
        ok = False
    if not ok:
        raise Refused("the allowlist could not be read. It is a file with {\"sandbox_boards\": [board ids]}")
    return boards


# ---------------------------------------------------------------- the connection: reads only


class Connection:
    """Every request goes through `get` and is written down. There is no other method."""

    def __init__(self, get, host, pause=0):
        self._get, self.host, self.pause = get, host, pause
        self.sent = []

    def get(self, path, params=None):
        """(status, body). A request that got no answer has the status None."""
        if self.pause and self.sent:
            time.sleep(self.pause)
        try:
            answer = self._get(path, params)
        except (OSError, TimeoutError):
            self.sent.append(("?", path, None, None))
            return None, None
        method, body = (answer[2], answer[3]) if len(answer) == 4 else ("GET (asked of the made-up Trello)", False)
        self.sent.append((method, path, body, answer[0]))
        return answer[0], answer[1]

    def only_read(self):
        return all(method.startswith("GET") and body is False for method, _, body, _ in self.sent if method != "?")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def make_live(opener=None):
    key, token = os.environ.get("TRELLO_API_KEY", ""), os.environ.get("TRELLO_API_TOKEN", "")
    for name, value in (("TRELLO_API_KEY", key), ("TRELLO_API_TOKEN", token)):
        if not value:
            raise Refused("the environment variable %s is not set" % name)
        if not CREDENTIAL.fullmatch(value):
            raise Refused("the environment variable %s holds a character that a key or a token never has, such as a space, a quote or a line ending. Set it again" % name)
    opener = opener or urllib.request.build_opener(NoRedirect)      # follows no redirect: the header goes to Trello only

    def get(path, params=None):
        if not re.fullmatch(r"/(cards|lists)/[0-9a-f]{24}|/boards/[0-9a-f]{24}(/lists|/cards)?", path):
            raise Refused("against a real Trello this tool asks for a board, its lists and cards, one card, or one list, by identifier, and nothing else")
        request = urllib.request.Request(API + path + ("?" + urllib.parse.urlencode(params) if params else ""), method="GET")          # GET, and only GET
        request.add_header("Authorization", 'OAuth oauth_consumer_key="%s", oauth_token="%s"' % (key, token))      # in a header, never in the address
        request.add_header("Accept", "application/json")
        try:
            with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
                status, raw = response.status, response.read(MAX_ANSWER + 1)
            if len(raw) > MAX_ANSWER:
                raise OSError("AnswerTooLarge")
        except urllib.error.HTTPError as err:
            status, raw = err.code, b""              # what Trello says in refusing is not read
            err.close()
        except (http.client.HTTPException, ValueError) as err:          # the error's own words are dropped: they can hold the header
            raise OSError(type(err).__name__) from None
        try:
            parsed = json.loads(raw.decode("utf-8")) if raw.strip() else {}
        except (ValueError, RecursionError):
            parsed = {}
        return status, parsed, request.get_method(), request.data is not None

    return Connection(get, "api.trello.com", PAUSE_SECONDS), [key, token]


# ---------------------------------------------------------------- snapshot: local records from a board as it is now


def cmd_snapshot(args, conn, clock, source, secrets=()):
    if not an_id(args.board):
        raise Refused("the board is given by its id: 24 characters, digits and the letters a to f")
    if args.board not in load_allowlist(args.allowlist):
        raise Refused("the board is not on the allowlist. Nothing was asked of Trello")
    status, lists = conn.get("/boards/%s/lists" % args.board, {"filter": "all", "fields": "name,closed,idBoard"})
    if status == 401:
        raise Refused("Trello rejected the key or the token, or this token's member may not see the board (401)")
    ok = status == 200 and isinstance(lists, list) and all(isinstance(row, dict) and an_id(row.get("id")) and isinstance(row.get("closed"), bool) and row.get("idBoard") == args.board for row in lists)
    if not ok:
        raise Refused("Trello did not give the board's lists (%s), so it is not known which lists are archived. No records were made" % ("status %s" % status if status else "it could not be reached"))
    status, cards = conn.get("/boards/%s/cards" % args.board, {"filter": "all", "fields": "idBoard,idList,closed,shortLink", "limit": str(READ_LIMIT)})
    ok = status == 200 and isinstance(cards, list) and all(
        isinstance(row, dict) and an_id(row.get("id")) and an_id(row.get("idList")) and isinstance(row.get("shortLink"), str) and SHORT.fullmatch(row["shortLink"])
        and isinstance(row.get("closed"), bool) and row.get("idBoard") == args.board for row in cards)
    if not ok:
        raise Refused("Trello did not give the board's cards in a shape that can be used (%s). No records were made" % ("status %s" % status if status else "it could not be reached"))
    if len(cards) >= READ_LIMIT:
        raise Refused("the board has %d cards or more, which is as many as one listing gives. With some unread the records would not be whole. No records were made" % READ_LIMIT)
    if len(set(row["id"] for row in cards)) != len(cards) or len(set(row["shortLink"] for row in cards)) != len(cards):
        raise Refused("Trello's listing gave one card twice. No records were made")
    closed_lists = {row["id"] for row in lists if row["closed"]}
    unknown = sorted(set(row["idList"] for row in cards) - {row["id"] for row in lists})
    if unknown:
        raise Refused("Trello's listing has a card in a list that is not among the board's lists. No records were made")
    at = clock()
    records = [{"card": row["id"], "short": row["shortLink"], "board": args.board, "list": row["idList"], "archived": row["closed"] or row["idList"] in closed_lists, "synced_at": at}
               for row in sorted(cards, key=lambda r: r["id"])]
    data = {"format": RECORDS_FORMAT, "source": source, "board": args.board, "records": records}
    if any(secret and secret in json.dumps(data) for secret in secrets):
        raise Refused("a credential was found in what would be saved")
    save_json(args.out, data, RECORDS_FORMAT)
    say("Board: %s" % args.board)
    say("Read from: %s" % ("a real Trello" if source == "live" else "the made-up Trello. No real Trello was contacted"))
    say("")
    say("LOCAL RECORDS MADE: %d, one for each card on the board, archived ones included. All refreshed at %s." % (len(records), at))
    say("  Recorded as archived (the card, or the list it is in): %d. Not archived: %d." % (sum(1 for r in records if r["archived"]), sum(1 for r in records if not r["archived"])))
    say("  Each record is the card's identifier, its short link, its board, its list, whether archived, and that time. No title and no person.")
    say("")
    say("RESULT: RECORDS WRITTEN.")
    say_requests(conn)
    return 0


# ---------------------------------------------------------------- fetch: one request for each record, by identifier


def ask_card(conn, card):
    """(outcome, error class, status, body). The card is asked for by its identifier and by nothing else."""
    status, body = conn.get("/cards/%s" % card, {"fields": "idBoard,idList,closed,shortLink"})
    if status is None:
        return "failed", "could not be reached", None, None
    if status == 404:
        return "no such card", None, 404, None
    if status != 200:
        return "failed", error_class(status), status, None
    if not (isinstance(body, dict) and body.get("id") == card and an_id(body.get("idBoard")) and an_id(body.get("idList")) and isinstance(body.get("closed"), bool)):
        return "failed", "answer cannot be read", 200, None
    return "answered", None, 200, body


def ask_list(conn, ident, board):
    """(error class or None, status, {"archived", "name"} or None)."""
    status, body = conn.get("/lists/%s" % ident, {"fields": "name,closed,idBoard"})
    if status is None:
        return "could not be reached", None, None
    if status != 200:
        return ("answer cannot be read" if status == 404 else error_class(status)), status, None
    if not (isinstance(body, dict) and body.get("id") == ident and isinstance(body.get("closed"), bool) and body.get("idBoard") == board):
        return "answer cannot be read", 200, None
    return None, 200, {"archived": body["closed"], "name": word(body.get("name"))}


def cmd_fetch(args, conn, clock, source):
    records, records_sha = load_records(args.records)
    if records["source"] != source:
        raise Refused("the records were made from %s, and this fetch is asked of %s" % (("the made-up Trello", "a real Trello") if source == "live" else ("a real Trello", "the made-up Trello")))
    boards = load_allowlist(args.allowlist)
    if records["board"] not in boards or any(rec["board"] != records["board"] for rec in records["records"]):
        raise Refused("the records are of a board that is not on the allowlist, or are not all of one board. Nothing was asked of Trello")
    fetched_at = clock()
    log, answers, lists, gave_up = [], [], {}, False
    run = [None, 0]          # the kind of failure the last requests ended in, and how many in a row

    def logged(path, status, outcome):
        log.append("%04d  GET %-38s %-4s %s" % (len(log) + 1, path, status if status is not None else "none", outcome))
        return len(log)

    def count(kind):
        """Counts requests in a row that failed in the same way. Returns whether to stop asking."""
        run[:] = [kind, run[1] + 1 if kind == run[0] else 1] if kind in GIVE_UP_KINDS else [None, 0]
        return run[1] >= GIVE_UP_AFTER

    for rec in records["records"]:
        card = rec["card"]
        answer = {"card": card, "log_line": None, "outcome": "failed", "error_class": None, "status": None, "board": None, "list": None, "board_allowed": None,
                  "card_archived": None, "list_archived": None, "list_name": None, "list_log_line": None}
        if gave_up:
            answer["error_class"] = "not asked: the fetch had stopped after repeated failures"
            answers.append(answer)
            continue
        outcome, kind, status, body = ask_card(conn, card)
        answer.update(outcome=outcome, error_class=kind, status=status, log_line=logged("/cards/%s" % card, status, outcome if kind is None else "failed: %s" % kind))
        gave_up = count(kind)
        if outcome == "answered":
            allowed = body["idBoard"] in boards
            answer.update(board=body["idBoard"], list=body["idList"], card_archived=body["closed"], board_allowed=allowed)
            if allowed:
                if body["idList"] not in lists:
                    kind, status, about = ask_list(conn, body["idList"], body["idBoard"])
                    lists[body["idList"]] = (kind, status, about, logged("/lists/%s" % body["idList"], status, "answered" if kind is None else "failed: %s" % kind))
                    gave_up = count(kind)
                kind, status, about, line = lists[body["idList"]]
                answer["list_log_line"] = line
                if kind is None:
                    answer.update(list_archived=about["archived"], list_name=about["name"])
                else:           # the card answered and its list did not: whether it is archived cannot be known, so the record is failed
                    answer.update(outcome="failed", error_class=kind, status=status, list_archived=None)
        answers.append(answer)
    data = {"format": ANSWERS_FORMAT, "source": source, "board": records["board"], "records_sha256": records_sha, "fetched_at": fetched_at, "answers": answers}
    log_text = "\n".join(["Fetch log. One line for each request: its number, what was asked for, the status, the outcome. Identifiers only.",
                          "Asked of %s, beginning at %s, for the records with SHA-256 %s." % ("a real Trello" if source == "live" else "the made-up Trello", fetched_at, records_sha)] + log) + "\n"
    counts = {o: sum(1 for a in answers if a["outcome"] == o) for o in OUTCOMES}
    say("Records: %d, of the board %s" % (len(answers), records["board"]))
    say("Asked of: %s" % ("a real Trello" if source == "live" else "the made-up Trello. No real Trello was contacted"))
    say("")
    say("EACH RECORD'S CARD WAS ASKED FOR BY ITS IDENTIFIER. Answered: %d. No such card: %d. Failed: %d." % (counts["answered"], counts["no such card"], counts["failed"]))
    kinds = {}
    for a in answers:
        if a["outcome"] == "failed":
            kinds[a["error_class"]] = kinds.get(a["error_class"], 0) + 1
    for kind in sorted(kinds):
        say("  failed, %s: %d" % (kind, kinds[kind]))
    elsewhere = sum(1 for a in answers if a["board_allowed"] is False)
    say("  Now on a board that is not on the allowlist, and so asked nothing more about: %d." % elsewhere)
    say("  Lists asked about, once each: %d." % len(lists))
    if gave_up:
        say("  AFTER %d REQUESTS IN A ROW THAT FAILED IN THE SAME WAY (%s), THE REST WERE NOT ASKED." % (GIVE_UP_AFTER, run[0]))
    say("")
    say("The fetch log has %d lines, one for each request." % len(log))
    return data, log_text, counts


def say_requests(conn):
    say("")
    if conn.only_read():
        say("Requests sent: %d, all to %s. Every one that was sent was a GET with no body, which reads and cannot change anything." % (len(conn.sent), conn.host))
    else:
        say("Requests sent: %d, to %s. NOT EVERY ONE COULD BE READ BACK AS A PLAIN GET." % (len(conn.sent), conn.host))
    shapes = {}
    for method, path, _, _ in conn.sent:
        shape = ("no answer came" if method == "?" else method) + " " + re.sub(r"[0-9a-f]{24}", "{id}", path)
        shapes[shape] = shapes.get(shape, 0) + 1
    for shape in sorted(shapes):
        say("  %s  x%d" % (shape, shapes[shape]))


# ---------------------------------------------------------------- files


def save_json(path, data, kind):
    tmp = "%s.%d.tmp" % (path, os.getpid())
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1, ensure_ascii=True, sort_keys=True)
            f.write("\n")
        os.replace(tmp, path)
    except OSError as err:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise Refused("the file could not be written where --out says (%s). Trello had been read by then, and nothing was changed there" % type(err).__name__)


def same_file(a, b):
    try:
        if os.path.exists(a) and os.path.exists(b) and os.path.samefile(a, b):
            return True
    except OSError:
        pass
    a, b = (unicodedata.normalize("NFC", os.path.realpath(p)).casefold() for p in (a, b))
    return a == b


def check_places(args, kind):
    """--out is a .json file that is new or is already a file of the kind about to be written. Logs are .txt files that
    are new or begin as a log of this tool begins. So nothing else that was there is written over."""
    logs = [p for p in (getattr(args, "log", None), getattr(args, "fetch_log", None)) if p]
    inputs = [p for p in (args.allowlist, getattr(args, "records", None)) if p]
    if not args.out.endswith(".json"):
        raise Refused("--out must end in .json")
    if any(not p.endswith(".txt") for p in logs):
        raise Refused("a log's name must end in .txt")
    paths = [args.out] + logs
    if any(same_file(a, b) for i, a in enumerate(paths) for b in paths[i + 1:]) or any(same_file(p, q) for p in paths for q in inputs):
        raise Refused("two of the files named are one file, or a file to be written is one that is read. Nothing was asked of Trello")
    if os.path.lexists(args.out):
        try:
            if os.path.islink(args.out):
                raise ValueError
            with open(args.out, encoding="utf-8") as f:
                ok = json.load(f).get("format") == kind
        except (OSError, ValueError, AttributeError, RecursionError):
            ok = False
        if not ok:
            raise Refused("--out names a file that is there already and is not a file of the kind this command writes. It is not written over")
    for p in logs:
        if os.path.lexists(p):
            try:
                if os.path.islink(p):
                    raise ValueError
                with open(p, "rb") as f:
                    ok = re.match(rb"Fetch log\. One line for each request|Board: [0-9a-f]{24}\nRead from: |Records: [0-9]+, of the board [0-9a-f]{24}\n|REFUSED: ", f.read(80)) is not None
            except (OSError, ValueError):
                ok = False
            if not ok:
                raise Refused("a log names a file that is there already and is not a log of this tool. It is not written over")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Ask Trello what became of each local record's card, by identifier. Reads only.")
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("snapshot")
    sub.add_argument("--board", required=True)
    sub.add_argument("--out", required=True, help="the records file to write")
    sub.add_argument("--log", help="also save the output here")
    both = [sub]
    sub = commands.add_parser("fetch")
    sub.add_argument("--records", required=True)
    sub.add_argument("--out", required=True, help="the answers file to write")
    sub.add_argument("--fetch-log", required=True, help="one numbered line for each request")
    sub.add_argument("--log", help="also save the output here")
    both.append(sub)
    for sub in both:
        sub.add_argument("--source", choices=("live", "fake"), required=True)
        sub.add_argument("--allowlist", required=True)
        sub.add_argument("--state", help="with --source fake: the folder that holds the made-up Trello")
        sub.add_argument("--pretend-now", metavar="TIME", help="tests only, made-up Trello only: the clock, as 2026-12-01T08:00:00Z")
    args = parser.parse_args(argv)
    del LINES[:]
    secrets, code, conn, log, fake = [], 0, None, None, None
    try:
        check_places(args, RECORDS_FORMAT if args.command == "snapshot" else ANSWERS_FORMAT)
        log = args.log
        clock = now_utc
        if args.pretend_now:
            if args.source != "fake":
                raise Refused("--pretend-now is for the made-up Trello only. A real run is stamped with the real time")
            if not a_time(args.pretend_now):
                raise Refused("--pretend-now is a time such as 2026-12-01T08:00:00Z")
            clock = lambda: args.pretend_now  # noqa: E731
        if args.source == "fake":
            if not args.state:
                raise Refused("--source fake needs --state, the folder that holds the made-up Trello")
            import fake_trello
            try:
                fake = fake_trello.FakeTrello.open(args.state)
            except (OSError, ValueError):
                raise Refused("--state does not hold a made-up Trello. `fake_trello.py new` makes one")
            conn = Connection(fake.get, "the made-up Trello")
        else:
            if args.state:
                raise Refused("--state is for the made-up Trello only")
            conn, secrets = make_live()
        if args.command == "snapshot":
            code = cmd_snapshot(args, conn, clock, args.source, secrets)
        else:
            data, log_text, counts = cmd_fetch(args, conn, clock, args.source)
            if any(secret and secret in json.dumps(data) + log_text for secret in secrets):
                raise Refused("a credential was found in what would be saved")
            try:
                with open(args.fetch_log, "w", encoding="utf-8") as f:
                    f.write(log_text)
            except OSError:
                raise Refused("the fetch log could not be written, so the answers were not saved either: an answer would point at a line that is not there")
            try:
                save_json(args.out, data, ANSWERS_FORMAT)
            except Refused:
                try:
                    os.remove(args.fetch_log)           # no log is left that no answers point at
                except OSError:
                    pass
                raise
            say("")
            say("RESULT: ANSWERS WRITTEN. %d answered, %d no such card, %d failed. Nothing was changed in Trello." % (counts["answered"], counts["no such card"], counts["failed"]))
            say_requests(conn)
    except Refused as refusal:
        del LINES[:]
        say("REFUSED: %s." % refusal)
        say("No records, no answers and no fetch log were kept. Nothing was changed in Trello: this tool can only read.")
        say("Requests sent to Trello before this refusal: %d." % (len(conn.sent) if conn is not None else 0))
        code = 1
    except Exception as surprise:           # anything unforeseen
        del LINES[:]
        say("REFUSED: the tool stopped on something it did not foresee (%s)." % type(surprise).__name__)
        say("Nothing was changed in Trello: this tool can only read. Look at the files before trusting them.")
        code = 1
    text = "\n".join(LINES)
    if any(secret and secret in text for secret in secrets):
        print("STOPPED: a credential was found in the output, so the output was not shown or saved.")
        return 1
    if secrets:
        text += "\n\nThe output above, and the answers and the fetch log if this was a fetch, were searched for the API key and the token: neither found."
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode("ascii", "backslashreplace").decode("ascii"))
    if log:
        try:
            with open(log, "w", encoding="utf-8") as f:
                f.write(text + "\n")
        except OSError:
            print("\nTHE OUTPUT ABOVE COULD NOT BE SAVED where --log said. What it says stands.")
    return code


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.exit(main())
