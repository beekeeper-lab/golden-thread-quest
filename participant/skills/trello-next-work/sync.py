#!/usr/bin/env python3
"""Copies the cards of one Trello board into a local file, for `rank.py` to rank. IT ONLY READS TRELLO.

    sync.py copy --source live|fake --board BOARD_ID --allowlist FILE --out RECORDS.json [--log FILE]

THERE IS NO WAY TO WRITE TO TRELLO IN THIS FILE. Every request is made by one function, and that function sends GET
and nothing else. No code here builds a POST, PUT or DELETE. What the output says about the requests is read back
from each request as it was built: its method, and whether it carried a body.

THE BOARD MUST BE ON THE ALLOWLIST: a file with {"sandbox_boards": [ids]}. A board that is not listed is not read.

What is copied for each card, archived cards included, and nothing else:

    id, short          Trello's own id and the card's short link (the eight characters in its address)
    title              the card's name, cut to 100 characters. KEPT IN THE LOCAL FILE ONLY, for a person to read on
                       screen. The ranking never reads it
    list_id            `idList`, the list the card is in
    closed             `closed`: true means archived
    pos                `pos`, Trello's number for the card's place in its list. Lower is nearer the top
    due, due_complete  `due` rewritten in UTC to the second, and `dueComplete`
    labels             the NAMES of the card's labels, cut to 40 characters, with every character that is not a
                       letter a to z, a digit, a space or one of . _ / ( ) ' - replaced by a question mark. Labels
                       with no name are counted
    members            NOT the people. Two facts from `idMembers`: whether the token's own member is among them, and
                       how many others are. The ids are compared and then dropped
    checklist          from `badges`: how many checklist items the card has and how many are ticked
    blocked_by         short links read from lines of the description that say "Blocked by: <short link>" or
                       "Blocked by: https://trello.com/c/<short link>". A line that has the words "blocked by" in
                       any capitals, with anything that is not a letter between or around them, and cannot be read
                       that way is COUNTED (`blocked_by_unreadable`), so that the ranking can be cautious. A line
                       that says it in other words ("waiting on", "blokced by") is not seen
    last_activity      `dateLastActivity`, in UTC

NOT COPIED: descriptions (they are read for "Blocked by" lines and dropped), comments, people's names, member ids,
attachments, the board's name. The board's lists are copied by id, name and whether archived, in the board's order.

`copied_at` is when the copy was taken, by this computer's clock, in UTC. It is one time for the whole file.

A SNAPSHOT is one short code worked out from everything Trello returned about the board's lists and cards. The board
is listed twice: the records are made from the first listing, and the second is compared with it. If the two differ,
something on the board changed while it was being copied; the copy is still saved and the output says so. This copy
cannot be the cause: it sends only reads. The snapshot is saved in the records, so a later copy can be compared.

WHAT A SNAPSHOT CAN AND CANNOT SHOW. It covers what this token's member can see of the board's lists and cards. It
does not cover comments, attachments or another board. Two equal snapshots show that two listings agree.

--pretend-now TIME is for tests, and is refused against the real Trello: it sets the clock `copied_at` is taken from.
--log FILE saves the output, also when the run is refused (but not when it is refused for its file names). The
output holds no title, no description and no person. --out must end in .json and --log in .txt, and --out is not
written over unless it is already a records file of this format.

For a live run the key and the token come from the environment variables TRELLO_API_KEY and TRELLO_API_TOKEN. Neither
is stored. They are sent in a header, never in an address. The output is searched for both before it is shown.

Exit codes: 0 the records were written; 1 refused and nothing written, or a credential was found in the output, in
which case the output is withheld.
"""
import argparse
import datetime
import hashlib
import http.client
import json
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

FORMAT = "trello-next-work/1"
API = "https://api.trello.com/1"
TRELLO_ID = re.compile(r"[0-9a-f]{24}")
SHORT = re.compile(r"[A-Za-z0-9]{8}")
CARD_ADDRESS = re.compile(r"https://trello\.com/c/([A-Za-z0-9]{8})(?:/[A-Za-z0-9%._~-]*)?")
BLOCK_LINE = re.compile(r"\s*(?:[-*]\s+)?blocked by\s*:\s*(\S+)\s*", re.I)
NOT_A_LETTER = re.compile(r"[\W_]+")
CREDENTIAL = re.compile(r"[A-Za-z0-9._~+/=-]{8,400}")
SAFE = re.compile(r"[^A-Za-z0-9 ._/()'-]")
CARD_FIELDS = "name,desc,idList,closed,pos,due,dueComplete,idMembers,labels,shortLink,dateLastActivity,badges"
LIST_FIELDS = "name,closed,pos"
READ_LIMIT = 1000
MAX_BLOCKERS = 20
TIMEOUT_SECONDS = 30
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"

LINES = []


class Refused(Exception):
    """Nothing was written. The message is the reason."""


def say(text=""):
    LINES.append(text)


def unseen(ch):
    """Whether a character cannot be seen on a screen or changes how its neighbours are shown."""
    code = ord(ch)
    return (unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp") or 0xFE00 <= code <= 0xFE0F or 0xE0100 <= code <= 0xE01EF
            or 0x180B <= code <= 0x180F or code in (0xFFA0, 0x115F, 0x1160, 0x3164, 0x2800, 0x034F, 0x00A0))


def clean_line(text, limit):
    """Other people's text made safe to show on one line of a terminal: what cannot be seen becomes a question mark."""
    if not isinstance(text, str):
        return ""
    return " ".join("".join("?" if unseen(ch) and not ch.isspace() else ch for ch in text).split())[:limit]


def word(text, limit=40):
    """A name someone chose on the board (a list, a label), made safe for a Markdown file: cut short, and every
    character that is not a letter, a digit, a space or one of . _ / ( ) ' - replaced by a question mark."""
    cleaned = SAFE.sub("?", clean_line(text, limit)).strip()
    return cleaned or None


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0, tzinfo=None)


def in_utc(value):
    """One of Trello's times, rewritten in UTC to the second, or None if it cannot be read."""
    for shape in ("%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S%z"):
        try:
            return datetime.datetime.strptime(value, shape).astimezone(datetime.timezone.utc).strftime(TIME_FORMAT)
        except (TypeError, ValueError, OverflowError):
            pass
    return None


def a_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value == value and abs(value) != float("inf")


def a_count(value):
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 100000


# ---------------------------------------------------------------- the connection: reads only


class Connection:
    """Every request goes through `get` and is written down. There is no other method."""

    def __init__(self, get):
        self._get = get
        self.sent = []

    def get(self, path, params=None):
        try:
            answer = self._get(path, params)
        except (OSError, TimeoutError) as err:
            self.sent.append(("?", path, None))
            raise Refused("could not reach Trello (%s)" % type(getattr(err, "reason", err)).__name__)
        # A live answer carries, as its 3rd and 4th parts, the method of the request as it was built and whether it had a body.
        method, body = (answer[2], answer[3]) if len(answer) == 4 else ("GET (asked of the made-up Trello)", False)
        self.sent.append((method, path, body))
        return answer[0], answer[1]

    def only_read(self):
        return bool(self.sent) and all(method.startswith("GET") and body is False for method, _, body in self.sent)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def default_opener():
    """What sends a real request: it follows no redirect, so the header with the key and the token goes to Trello only."""
    return urllib.request.build_opener(NoRedirect)


def make_live(opener=None):
    key, token = os.environ.get("TRELLO_API_KEY", ""), os.environ.get("TRELLO_API_TOKEN", "")
    for name, value in (("TRELLO_API_KEY", key), ("TRELLO_API_TOKEN", token)):
        if not value:
            raise Refused("the environment variable %s is not set" % name)
        if not CREDENTIAL.fullmatch(value):         # a stray space, quote or line ending would break the header, and the error would show the value
            raise Refused("the environment variable %s holds a character that a key or a token never has, such as a space, a quote or a line ending. Set it again" % name)
    opener = opener or default_opener()

    def get(path, params=None):
        url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
        request = urllib.request.Request(url, method="GET")          # GET, and only GET. No body is ever attached
        request.add_header("Authorization", 'OAuth oauth_consumer_key="%s", oauth_token="%s"' % (key, token))      # in a header, never in the address
        request.add_header("Accept", "application/json")
        try:
            with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
                status, raw = response.status, response.read()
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

    return Connection(get), [key, token]


# ---------------------------------------------------------------- reading Trello


def load_allowlist(path):
    try:
        with open(path, encoding="utf-8") as f:
            boards = json.load(f)["sandbox_boards"]
        ok = isinstance(boards, list) and all(isinstance(b, str) and TRELLO_ID.fullmatch(b) for b in boards)
    except (OSError, ValueError, KeyError, TypeError):
        ok = False
    if not ok:
        raise Refused("the allowlist could not be read. It is a file with {\"sandbox_boards\": [board ids]}")
    return boards


def read_me(conn):
    status, body = conn.get("/members/me", {"fields": "id"})
    if status == 401:
        raise Refused("Trello rejected the key or the token (401). Check TRELLO_API_KEY and TRELLO_API_TOKEN")
    if status != 200 or not isinstance(body, dict) or not isinstance(body.get("id"), str) or not TRELLO_ID.fullmatch(body["id"]):
        raise Refused("Trello did not say which member this token belongs to (status %d), so \"mine\" cannot be told from \"someone else's\"" % status)
    return body["id"]


def read_board(conn, board_id):
    status, body = conn.get("/boards/%s" % board_id, {"fields": "closed"})
    if status in (401, 403, 404):
        raise Refused("Trello answered %d for the board. It does not exist, or this token's member may not see it" % status)
    if status != 200 or not isinstance(body, dict) or body.get("id") != board_id or not isinstance(body.get("closed"), bool):
        raise Refused("Trello's answer for the board could not be used (status %d)" % status)
    if body["closed"]:
        raise Refused("the board is closed. A closed board has no next card")


def read_listing(conn, board_id):
    """The board's lists and cards as Trello returns them now, ARCHIVED ONES INCLUDED, and one short code for both."""
    status, lists = conn.get("/boards/%s/lists" % board_id, {"filter": "all", "fields": LIST_FIELDS})
    ok = status == 200 and isinstance(lists, list) and bool(lists) and all(
        isinstance(row, dict) and isinstance(row.get("id"), str) and TRELLO_ID.fullmatch(row["id"]) and isinstance(row.get("name"), str)
        and isinstance(row.get("closed"), bool) and a_number(row.get("pos")) for row in lists)
    if not ok or len(set(row["id"] for row in lists)) != len(lists):
        raise Refused("Trello did not give the board's lists (status %d), so it is not known which lists exist or are archived. Nothing is copied" % status)
    status, cards = conn.get("/boards/%s/cards" % board_id, {"filter": "all", "fields": CARD_FIELDS, "limit": str(READ_LIMIT)})
    ok = status == 200 and isinstance(cards, list) and all(
        isinstance(row, dict) and isinstance(row.get("id"), str) and TRELLO_ID.fullmatch(row["id"]) and isinstance(row.get("idList"), str) and TRELLO_ID.fullmatch(row["idList"])
        and isinstance(row.get("shortLink"), str) and SHORT.fullmatch(row["shortLink"]) and isinstance(row.get("closed"), bool) and a_number(row.get("pos")) for row in cards)
    if not ok:
        raise Refused("Trello did not give the board's cards in a shape that can be used (status %d). Nothing is copied" % status)
    if len(cards) >= READ_LIMIT:
        raise Refused("the board has %d cards or more, which is as many as one listing gives. With some unread the copy would not be whole. Nothing is copied" % READ_LIMIT)
    if len(set(row["id"] for row in cards)) != len(cards) or len(set(row["shortLink"] for row in cards)) != len(cards):
        raise Refused("Trello's listing gave one card twice, so the copy would not be sound. Nothing is copied")
    code = hashlib.sha256(json.dumps([sorted(lists, key=lambda r: r["id"]), sorted(cards, key=lambda r: r["id"])], sort_keys=True, ensure_ascii=True).encode("utf-8")).hexdigest()[:16]
    return lists, cards, code


def blockers_in(desc):
    """The short links named by "Blocked by:" lines of a description, and how many such lines could not be read."""
    found, unreadable = [], 0
    for line in (desc if isinstance(desc, str) else "").splitlines():
        letters = " ".join(NOT_A_LETTER.sub(" ", line.casefold()).split())          # "Blocked-by", "BLOCKED  BY" and the like are seen too
        if "blocked by" not in letters and "blockedby" not in letters:
            continue
        match = BLOCK_LINE.fullmatch(line)
        value = match.group(1) if match else ""
        address = CARD_ADDRESS.fullmatch(value)
        if SHORT.fullmatch(value):
            found.append(value)
        elif address:
            found.append(address.group(1))
        else:
            unreadable += 1
    named = sorted(set(found))
    if len(named) > MAX_BLOCKERS:
        named, unreadable = named[:MAX_BLOCKERS], unreadable + len(named) - MAX_BLOCKERS
    return named, min(unreadable, 1000)


def record_of(row, me):
    """One card as it is kept. Returns (record, the names of what could not be read)."""
    unread = []
    due = row.get("due")
    if due is not None:
        due = in_utc(due)
        if due is None:
            unread.append("due")
    members = row.get("idMembers")
    if not isinstance(members, list) or not all(isinstance(m, str) and TRELLO_ID.fullmatch(m) for m in members):
        raise Refused("Trello's answer about who is on card %s could not be read, so it is not known whose it is. Nothing is copied" % row["shortLink"])
    labels = row.get("labels")
    if not isinstance(labels, list) or not all(isinstance(label, dict) for label in labels):
        raise Refused("Trello's answer about the labels of card %s could not be read, so it is not known whether it is marked as blocked. Nothing is copied" % row["shortLink"])
    names = [word(label.get("name")) for label in labels]
    badges = row.get("badges")
    if isinstance(badges, dict) and a_count(badges.get("checkItems")) and a_count(badges.get("checkItemsChecked")) and badges["checkItemsChecked"] <= badges["checkItems"]:
        checklist = {"items": badges["checkItems"], "ticked": badges["checkItemsChecked"]}
    else:
        checklist = None
        unread.append("checklist")
    if not isinstance(row.get("desc"), str):
        raise Refused("Trello did not give the description of card %s, so it is not known whether it says it is blocked. Nothing is copied" % row["shortLink"])
    blocked_by, unreadable = blockers_in(row["desc"])
    if not isinstance(row.get("dueComplete"), bool):
        unread.append("dueComplete")
    return {"id": row["id"], "short": row["shortLink"], "title": clean_line(row.get("name"), 100), "list_id": row["idList"], "closed": row["closed"], "pos": row["pos"],
            "due": due, "due_complete": row.get("dueComplete") is True, "labels": sorted(set(n for n in names if n)), "labels_unnamed": sum(1 for n in names if not n),
            "members": {"me": me in members, "others": len(set(members) - {me})}, "checklist": checklist, "blocked_by": blocked_by, "blocked_by_unreadable": unreadable,
            "last_activity": in_utc(row.get("dateLastActivity")), "unread": sorted(unread)}


def save_json(path, data):
    tmp = "%s.%d.tmp" % (path, os.getpid())
    try:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1, ensure_ascii=False, sort_keys=True)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except OSError as err:
        try:
            os.remove(tmp)                          # it holds the titles
        except OSError:
            pass
        raise Refused("the records could not be written where --out says (%s). Trello had been read by then, and nothing was changed there" % type(err).__name__)


def same_file(a, b):
    """Whether two paths name one file, also when one is spelled with other capitals or another form of an accent."""
    try:
        if os.path.samefile(a, b):
            return True
    except OSError:
        pass
    a, b = (unicodedata.normalize("NFC", os.path.realpath(p)).casefold() for p in (a, b))
    return a == b


def check_places(args):
    """--out is a .json file that is new or is already a records file of this format. --log is a .txt file. So neither
    can write over a rules file, the allowlist, a program or anything else that was there."""
    if not args.out.endswith(".json"):
        raise Refused("--out names the records file, and its name must end in .json")
    if args.log and not args.log.endswith(".txt"):
        raise Refused("--log names a file whose name must end in .txt")
    if args.log and same_file(args.log, args.out):
        raise Refused("--log and --out name the same file")
    if same_file(args.out, args.allowlist):
        raise Refused("--out names the allowlist. It is never written over")
    if os.path.lexists(args.out):
        try:
            with open(args.out, encoding="utf-8") as f:
                ok = json.load(f).get("format") == FORMAT
        except (OSError, ValueError, AttributeError, RecursionError):
            ok = False
        if not ok:
            raise Refused("--out names a file that is there already and is not a records file of this format. It is not written over")


# ---------------------------------------------------------------- copy


def cmd_copy(args, conn, clock):
    if not TRELLO_ID.fullmatch(args.board):
        raise Refused("the board is given by its id: 24 characters, digits and the letters a to f")
    if args.board not in load_allowlist(args.allowlist):
        raise Refused("the board is not on the allowlist, so it is not read")
    me = read_me(conn)
    read_board(conn, args.board)
    lists, cards, first = read_listing(conn, args.board)
    copied_at = clock().strftime(TIME_FORMAT)
    records = sorted((record_of(row, me) for row in cards), key=lambda r: r["id"])
    _, _, second = read_listing(conn, args.board)
    kept_lists = [{"id": row["id"], "name": word(row["name"]) or "?", "closed": row["closed"]} for row in sorted(lists, key=lambda row: (row["pos"], row["id"]))]
    data = {"format": FORMAT, "board": {"id": args.board}, "copied_at": copied_at, "snapshot": first, "lists": kept_lists, "cards": records,
            "note": "Copied by sync.py. Titles are kept for a person to read on screen and are never read by the ranking. No descriptions, no people."}
    save_json(args.out, data)

    live = [r for r in records if not r["closed"]]
    say("COPIED from Trello into a local file. Trello was only read.")
    say("")
    say("Board:      %s" % args.board)
    say("Copied at:  %s, by this computer's clock%s" % (copied_at, " (a made-up time, set by --pretend-now)" if args.pretend_now else ""))
    say("Lists:      %d (%d archived)" % (len(kept_lists), sum(1 for row in kept_lists if row["closed"])))
    say("Cards:      %d (%d open, %d archived)" % (len(records), len(live), len(records) - len(live)))
    say("  open cards with no due date: %d. With no label that has a name: %d. With no member: %d. With no checklist item: %d"
        % (sum(1 for r in live if r["due"] is None), sum(1 for r in live if not r["labels"]), sum(1 for r in live if not r["members"]["me"] and not r["members"]["others"]),
           sum(1 for r in live if r["checklist"] is not None and r["checklist"]["items"] == 0)))
    say("  open cards whose description names a blocker: %d. With a \"blocked by\" line that could not be read: %d"
        % (sum(1 for r in live if r["blocked_by"]), sum(1 for r in live if r["blocked_by_unreadable"])))
    unread = sorted(set(name for r in records for name in r["unread"]))
    if unread:
        say("COULD NOT BE READ for %d card(s), and recorded as not known: %s" % (sum(1 for r in records if r["unread"]), ", ".join(unread)))
    say("NOT copied: descriptions, comments, people's names, member ids. Titles are in the local file and are not in this output.")
    say("")
    say("Snapshot of the board, first listing:  %s" % first)
    say("Snapshot of the board, second listing: %s" % second)
    if first == second:
        say("The two are the same: the two listings of the board agree, so no change to a list or a card shows between them.")
    else:
        say("THE TWO DIFFER: something on the board changed while it was being copied. This copy sends only reads, so it was")
        say("not this copy. The records are of the first listing. Copy again.")
    if conn.only_read():
        say("Requests sent to Trello: %d. Every one was a GET with no body, which reads and cannot change anything." % len(conn.sent))
        say("  (%s)" % ("That is read back from each request as it was built, not assumed." if not any(m.endswith(")") for m, _, _ in conn.sent)
                         else "This is the made-up Trello. For the real one the line above is read back from each request as built."))
    else:
        say("Requests sent to Trello: %d. NOT EVERY ONE WAS A PLAIN GET: %s" % (len(conn.sent), ", ".join(sorted(set("%s%s" % (m, " with a body" if b else "") for m, _, b in conn.sent)))))
    shown = ["%s %s" % (method.split(" ")[0], path.replace(args.board, "{board}")) for method, path, _ in conn.sent]
    for line in sorted(set(shown)):
        say("  %s  x%d" % (line, shown.count(line)))
    say("")
    say("Records written to the file given with --out: %s" % os.path.basename(args.out))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Copy a Trello board's cards into a local file. Reads only.")
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("copy")
    sub.add_argument("--source", choices=("live", "fake"), required=True)
    sub.add_argument("--board", required=True)
    sub.add_argument("--allowlist", required=True)
    sub.add_argument("--out", required=True, help="the records file to write")
    sub.add_argument("--state", help="with --source fake: the folder that holds the made-up Trello")
    sub.add_argument("--pretend-now", metavar="TIME", help="tests only, made-up Trello only: the clock value for copied_at, as 2026-12-01T08:00:00Z")
    sub.add_argument("--log", help="also save the output here")
    args = parser.parse_args(argv)
    del LINES[:]
    secrets, code, log, places_refused, conn = [], 0, args.log, True, None
    try:
        check_places(args)
        places_refused = False
        clock = now_utc
        if args.pretend_now:
            if args.source != "fake":
                raise Refused("--pretend-now is for the made-up Trello only. A real copy is stamped with the real time")
            try:
                fixed = datetime.datetime.strptime(args.pretend_now, TIME_FORMAT)
            except ValueError:
                raise Refused("--pretend-now is a time such as 2026-12-01T08:00:00Z")
            clock = lambda: fixed  # noqa: E731
        if args.source == "fake":
            if not args.state:
                raise Refused("--source fake needs --state, the folder that holds the made-up Trello")
            import fake_trello
            fake = fake_trello.FakeTrello.open(args.state)
            conn = Connection(fake.get)
        else:
            conn, secrets = make_live()
        code = cmd_copy(args, conn, clock)
    except Refused as refusal:
        if places_refused:
            log = None                              # a run refused for its file names writes to none of them
        say("")
        say("REFUSED: %s." % refusal)
        say("No records were written. Nothing was changed in Trello: this command can only read.")
        say("Requests sent to Trello before this refusal: %d." % (len(conn.sent) if conn is not None else 0))
        code = 1
    text = "\n".join(LINES)
    if any(secret and secret in text for secret in secrets):
        print("STOPPED: a credential was found in the output, so the output was not shown or saved.")
        return 1
    if secrets:
        text += "\n\nThe output above was searched for the API key and the token: neither found."
    print(text)
    if log:
        try:
            os.makedirs(os.path.dirname(os.path.abspath(log)), exist_ok=True)
            with open(log, "w", encoding="utf-8") as f:
                f.write(text + "\n")
        except OSError:
            print("\nTHE OUTPUT ABOVE COULD NOT BE SAVED where --log said. What it says stands.")
    return code


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.exit(main())
