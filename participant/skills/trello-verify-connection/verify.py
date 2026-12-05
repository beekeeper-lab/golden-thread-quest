#!/usr/bin/env python3
"""Checks a Trello connection before it is trusted: which member it acts as, what its token may do and when the token
expires, which boards it reaches, and that a board it cannot reach is reported as INACCESSIBLE and never as empty.

IT ONLY READS. This tool has one way to send a request, and it sends a GET. There is no code in it that could send
anything else.

    verify.py check --source live|fake --expected FILE [--purpose read|write] [--warn-days 14] [--log FILE.txt]
    verify.py probe --source live|fake --board BOARD_ID [--log FILE.txt]

check   reads, in this order, and stops at the first thing that makes the connection unusable:
          the member the connection acts as, from Trello (never typed in);
          the token's own record: what it may read and write, on which boards, and when it expires;
          every board that member is a member of, by id; names are not asked for and so are never shown or saved;
          for each board the EXPECTED file lists, one safe read: how many open lists it has, as a number.
        The EXPECTED file is the boards this connection is meant to reach: {"sandbox_boards": ["<board id>", ...]}.
        It ends with one of three results, each with its own exit code:
          USABLE (0)                 it works, and nothing below applies
          USABLE, WITH WARNINGS (3)  it works today, and something should be looked at. Each warning is named:
                                       the token never expires;
                                       the token may write, and --purpose is read;
                                       the token may write to the member's account or an organisation;
                                       the member has boards the EXPECTED file does not list
          USABLE, WITH WARNINGS, ONE OF WHICH IS THAT THE TOKEN EXPIRES SOON (4)
                                     the token expires within --warn-days days (the date and the days left are given).
                                     THIS HAS A CODE OF ITS OWN, because the other warnings are often permanent: an
                                     ordinary Trello token is for every board of the member, so a real connection
                                     rarely ends with 0. A job that learns to go on at 3 must still stop at 4
          NOT USABLE (1)             the key or token was rejected (expired, revoked or wrong); the member could not
                                     be read; the token belongs to another member; it has expired; it may not read
                                     boards; its record could not be read; an expected board is not among the member's
                                     boards, is INACCESSIBLE, or could not be read; or Trello could not be reached, so
                                     nothing could be checked
          REFUSED, or the program failed (2)   the command could not be run as asked: a variable not set, a file not
                                     there. Nothing is claimed about the connection
        A WARNING IS NEVER COUNTED AS A PASS. A job that goes on only when the exit code is 0 stops on a warning.

probe   asks Trello for ONE board by its id and says which of these it is:
          REACHABLE (0)              and how many open lists and open cards it has. A board with none is REACHABLE, AND
                                     EMPTY: it was read, and there is nothing on it
          INACCESSIBLE (1)           Trello answered 401, 403 or 404. NOTHING WAS READ. This is not an empty board. Trello
                                     does not say whether the board does not exist or this token may not see it, and
                                     this tool does not guess
          COULD NOT BE CHECKED (2)   no answer, or an answer that is neither of those; or the command was REFUSED (a
                                     variable not set, an id that is not an id). Neither reachable nor inaccessible is known

What this cannot show. WHICH BOARDS THE TOKEN CAN READ IN ALL: the list is Trello's list of the member's own boards.
A board the member can see only through a workspace, or because it is public, can be read with the token and is not
listed or counted. That the token is the one a job will use tomorrow. That a board listed as reachable can be
WRITTEN: the token's record says what it may do, and no write is tried. That nothing else holds the same token.
What a token may do is Trello's own account of it, read with that token. "Only reads were sent" is this tool's own
list of its requests; nothing outside it watches a live run.

THE KEY AND THE TOKEN come from the environment variables TRELLO_API_KEY and TRELLO_API_TOKEN. Neither is stored.
They are sent in a header, never in an address, with one exception that Trello's API forces: the token's own record
is read from an address that holds the token. That address is never shown or saved: it is written as
/tokens/[the token]. Before anything is shown or saved, the output and every other address this run built are
searched for the key and the token; if either is found, nothing is shown or saved.

Account details (the member's id, username and name) are shown on screen so that a person can check them. They are
NOT saved by --log: there the member is given as a short code worked out from the id. Board ids are saved.

--pretend-days-later N is for tests: it moves "now" forward. It can only bring an expiry nearer.
"""
import argparse
import datetime
import hashlib
import http.client
import json
import os
import re
import sys
import tempfile
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.trello.com/1"
TIMEOUT_SECONDS = 30
MAX_JSON = 256 * 1024     # a request or an allowlist larger than this is not read
TRELLO_ID = re.compile(r"[0-9a-f]{24}")
UNSEEN = re.compile("[\\x00-\\x1f\\x7f-\\xa0\\u00ad\\u034f\\u061c\\u115f\\u1160\\u2000-\\u200f\\u2028\\u2029\\u202a-\\u202e\\u205f-\\u2069\\u2800\\u3000\\u3164\\ufeff\\ud800-\\udfff\\U000e0000-\\U000e007f]")
MARKUP = re.compile(r"[|`<>\[\]]")       # characters that mean something to a Markdown page. Shown as a question mark
SHOWN_FOR_IT = "/tokens/[the token]"
WARN_DAYS = 14
MAX_ANSWER = 8 * 1024 * 1024
READ_LIMIT = 1000
EXPIRES = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})(\.[0-9]{1,6})?Z")
INACCESSIBLE = (401, 403, 404)      # answers that mean: not for you, or not there. Trello does not say which
AN_ACCOUNT = "[an account's id: shown on screen and not saved]"

LINES = []      # each is (what is shown on screen, what is saved)


class Refused(Exception):
    """Nothing was written by this run. The message is the reason. `theirs` holds lines of other people's text that are
    shown on screen with the refusal and are not saved."""

    def __init__(self, message, theirs=()):
        Exception.__init__(self, message)
        self.theirs = list(theirs)


class Unusable(Exception):
    """The connection cannot be used. The message is the reason."""


def say(text="", saved=None):
    LINES.append((text, text if saved is None else saved))


def quoted(text, limit=60):
    return json.dumps(MARKUP.sub("?", UNSEEN.sub("?", str(text)))[:limit], ensure_ascii=False)


def plural(count, word):
    return "%d %s%s" % (count, word, "" if count == 1 else "s")


def unseen(ch):
    """Whether a character cannot be seen on a screen, or changes how its neighbours are shown: controls, formatting
    characters, variation selectors, fillers, private-use and unassigned code points, lone surrogates."""
    code = ord(ch)
    return (UNSEEN.match(ch) is not None or unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Co", "Cn") or 0xFE00 <= code <= 0xFE0F or 0xE0100 <= code <= 0xE01EF
            or 0x180B <= code <= 0x180F or code in (0xFFA0, 0x115F, 0x1160, 0x3164, 0x2800))


def clean_line(text, limit):
    """Other people's text made safe to show on one line of a terminal. A character that cannot be seen is shown as a
    question mark, so that a person can see that something is there."""
    if not isinstance(text, str):
        return "(Trello gave no text)"
    return " ".join("".join("?" if unseen(ch) and not ch.isspace() else ch for ch in text).split())[:limit]


# ---------------------------------------------------------------- the connection


class Connection:
    """Every request goes through here and is written down. There is one kind of request: a GET."""

    def __init__(self, get, token_path):
        self._get, self._token_path = get, token_path
        self.sent = []          # the paths asked for, as they are shown and saved
        self.built = []         # every address built, whole, other than the one that holds the token. Never shown: searched

    def get(self, path, params=None):
        """(status, body). status is None if no answer came."""
        self.sent.append(("GET", SHOWN_FOR_IT if path == self._token_path else path))
        if path != self._token_path:
            self.built.append(API + path + ("?" + urllib.parse.urlencode(params) if params else ""))
        try:
            status, _, body = self._get(path, params)
        except (OSError, TimeoutError) as err:
            return None, type(getattr(err, "reason", err)).__name__
        return status, body

    def token(self):
        """The token's own record. The path holds the token, so it is never written down."""
        return self.get(self._token_path, {"fields": "permissions,dateExpires,dateCreated,idMember"})


def make_live(opener=None):
    key, token = os.environ.get("TRELLO_API_KEY", ""), os.environ.get("TRELLO_API_TOKEN", "")
    for name, value in (("TRELLO_API_KEY", key), ("TRELLO_API_TOKEN", token)):
        if not value:
            raise Refused("the environment variable %s is not set" % name)
    opener = opener or urllib.request.build_opener(NoRedirect)

    def get(path, params=None):
        url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
        request = urllib.request.Request(url, method="GET")          # the only method this tool has
        request.add_header("Authorization", 'OAuth oauth_consumer_key="%s", oauth_token="%s"' % (key, token))      # in a header, never in the address
        request.add_header("Accept", "application/json")
        try:
            with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
                status, raw = response.status, response.read(MAX_ANSWER + 1)
            if len(raw) > MAX_ANSWER:
                status, raw = 0, b""                 # an answer too long to be one of Trello's: not read, and not taken for anything
        except urllib.error.HTTPError as err:
            status, raw = err.code, b""              # what Trello says in refusing is not read
            err.close()
        except http.client.HTTPException as err:
            raise OSError(type(err).__name__)
        try:
            parsed = json.loads(raw.decode("utf-8")) if raw.strip() else {}
        except (ValueError, RecursionError):
            parsed = {}
        return status, {}, parsed

    return Connection(get, "/tokens/%s" % token), [key, token]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


# ---------------------------------------------------------------- small things


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0, tzinfo=None)


def sha_of(text):
    return hashlib.sha256(text.encode("utf-8", "backslashreplace")).hexdigest()


def no_repeats(pairs):
    seen = set()
    for name, _ in pairs:
        if name in seen:
            raise Refused("the file gives the name %s twice in one place" % json.dumps(name)[:60])
        seen.add(name)
    return dict(pairs)


def read_json(path, what):
    try:
        if os.path.getsize(path) > MAX_JSON:
            raise Refused("the %s is larger than this workflow reads" % what)
        with open(path, encoding="utf-8") as f:
            return json.load(f, object_pairs_hook=no_repeats)
    except FileNotFoundError:
        raise Refused("there is no %s at the path given" % what)
    except (OSError, ValueError, UnicodeDecodeError, RecursionError):
        raise Refused("the %s is not JSON that can be read" % what)


def load_allowlist(path):
    data = read_json(path, "sandbox allowlist")
    entries = data.get("sandbox_boards") if isinstance(data, dict) else None
    if not isinstance(entries, list) or not all(isinstance(entry, str) and TRELLO_ID.fullmatch(entry) for entry in entries):
        raise Refused("the sandbox allowlist must hold a list of board ids named sandbox_boards")
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    return set(entries), "the file %s, sha256 %s, which lists %s" % (os.path.basename(path), sha[:16], plural(len(set(entries)), "board"))


def pieces(secret):
    """What a secret is searched for as: itself, and, if it is long enough, every run of 12 characters in it. So a
    secret that was cut short before it was shown is still found."""
    if not secret:
        return []
    return [secret] + sorted(set(secret[at:at + 12] for at in range(len(secret) - 11))) if len(secret) > 12 else [secret]


def code_of(member_id):
    return "code %s" % sha_of(member_id)[:12]


def requests_lines(conn):
    kinds = sorted(set(method for method, _ in conn.sent))
    say("ONLY READ OPERATIONS WERE ISSUED. Requests sent to Trello: %d. %s" % (len(conn.sent), "None." if not kinds else "Every one was a GET, which reads and cannot change anything."
                                                                               if kinds == ["GET"] else "KINDS: %s." % ", ".join(kinds)))
    say("  This tool has one way to send a request, and it sends a GET. The list is the tool's own.")
    for method, path in conn.sent:
        say("  %s %s" % (method, path))


# ---------------------------------------------------------------- check


def read_member(conn):
    status, body = conn.get("/members/me", {"fields": "username,fullName"})
    if status is None:
        raise Unusable("Trello could not be reached (%s), so nothing could be checked. This says nothing about the token" % body)
    if status == 401:
        raise Unusable("TRELLO REJECTED THE KEY OR THE TOKEN (401). The token has expired, has been revoked, or is not the right one. Nothing else was asked")
    if status != 200 or not isinstance(body, dict) or not isinstance(body.get("id"), str) or not TRELLO_ID.fullmatch(body["id"]):
        raise Unusable("Trello did not say which member this connection acts as (status %s)" % status)
    return body["id"], clean_line(body.get("username"), 60), clean_line(body.get("fullName"), 60)


def read_token(conn, me, now, warn_days, purpose):
    """Says what the token may do and when it expires. Returns (warnings, whether it is for every board, the boards it
    names). Raises Unusable for a token that cannot be used."""
    status, body = conn.token()
    permissions = body.get("permissions") if status == 200 and isinstance(body, dict) else None
    if status is None:
        raise Unusable("Trello could not be reached when the token's own record was asked for (%s), so what the token may do could not be checked" % body)
    if status == 401:
        raise Unusable("TRELLO REJECTED THE TOKEN when its own record was asked for (401). It has expired or been revoked")
    good = isinstance(permissions, list) and bool(permissions) and all(
        isinstance(row, dict) and isinstance(row.get("modelType"), str) and isinstance(row.get("idModel"), str) and isinstance(row.get("read"), bool) and isinstance(row.get("write"), bool) for row in permissions)
    if not good:
        raise Unusable("Trello did not say what this token may do in a form that could be read (status %s): each permission must say, plainly, what it is for and whether it may read and write. "
                       "Nothing is assumed, least of all that it may not write" % status)
    if "idMember" not in body or "dateExpires" not in body:
        raise Unusable("the token's own record does not say whose it is, or does not say when it expires. A record with the expiry left out is not taken to mean that it never expires")
    if body["idMember"] != me:
        raise Unusable("THE TOKEN'S OWN RECORD NAMES ANOTHER MEMBER than the one the connection acts as. The key and the token do not belong together")
    warnings, soon = [], False
    say("THE TOKEN, from its own record at Trello (%s):" % SHOWN_FOR_IT)
    rows = {}
    for kind, word in (("Board", "boards"), ("Member", "the member's account"), ("Organization", "organisations (workspaces)")):
        mine = [row for row in permissions if row.get("modelType") == kind]
        read, write = any(row.get("read") is True for row in mine), any(row.get("write") is True for row in mine)
        every = any(row.get("idModel") == "*" for row in mine)
        named = sorted(row["idModel"] for row in mine if isinstance(row.get("idModel"), str) and TRELLO_ID.fullmatch(row["idModel"]))
        rows[kind] = (read, write, every, named)
        scope = "for every one (*)" if every else "for %d named by id" % len(named) if named else "none is named"
        say("  Scope, %-28s read: %-3s  write: %-3s  %s" % (word + ":", "yes" if read else "no", "YES" if write else "no", scope if mine else "the token has no permission of this kind"))
    odd = sorted(set(row["modelType"] for row in permissions if row["modelType"] not in ("Board", "Member", "Organization")))
    odd_write = any(row["write"] for row in permissions if row["modelType"] in odd)
    if odd:
        say("  Scope, %s of a kind this tool does not know. Write among them: %s" % (plural(len(odd), "permission"), "YES" if odd_write else "no"))
    expires = body["dateExpires"]
    created = body.get("dateCreated")
    if isinstance(created, str) and EXPIRES.fullmatch(created):
        say("  Made: %s." % created)
    if expires is None:
        say("  Expires: NEVER. Trello gives no expiry for this token.")
        warnings.append("THE TOKEN NEVER EXPIRES. If it leaks, it works until someone revokes it by hand. Nothing will ever remind anyone that it exists")
    elif isinstance(expires, str) and EXPIRES.fullmatch(expires):
        try:
            at = datetime.datetime.strptime(EXPIRES.fullmatch(expires).group(1), "%Y-%m-%dT%H:%M:%S")
        except ValueError:
            raise Unusable("Trello gave the token's expiry as a date that does not exist, so it is not assumed that the token is still good")
        left = at - now
        days = left.days                      # whole days left, rounded down
        if left <= datetime.timedelta(0):
            say("  Expires: %s. THAT IS IN THE PAST." % expires)
            raise Unusable("THE TOKEN EXPIRED at %s. Make a new one" % expires)
        say("  Expires: %s. DAYS UNTIL IT EXPIRES: %d (whole days, counted from now, %s UTC)." % (expires, days, now.strftime("%Y-%m-%d %H:%M:%S")))
        if days < warn_days:
            soon = True
            warnings.append("THE TOKEN EXPIRES IN %s, at %s. That is within the %d days this check warns at. After that every read will be refused, not answered with an empty board: "
                            "make a new token before then" % ("LESS THAN A DAY" if days == 0 else "1 DAY" if days == 1 else "%d DAYS" % days, expires, warn_days))
    else:
        raise Unusable("Trello gave the token's expiry in a form that could not be read, so it is not assumed that the token is still good")
    read, write, every, named = rows["Board"]
    if not read:
        raise Unusable("THE TOKEN MAY NOT READ BOARDS. Every read of a board would be refused")
    say("  PERMISSIONS THE TOKEN HAS AND, FOR A CONNECTION WHOSE PURPOSE IS TO %s, SHOULD NOT NEED:" % purpose.upper())
    extra = []
    if write and purpose == "read":
        extra.append("write on boards. A connection that only reads needs a token made with read scope alone")
    if rows["Member"][1]:
        extra.append("write on the member's account (Trello's \"account\" scope): it could change the member's profile and settings")
    if rows["Organization"][1]:
        extra.append("write on organisations (workspaces)")
    if odd_write:
        extra.append("write on something of a kind this tool does not know. Look at the token in Trello")
    for row in extra:
        say("    - %s" % row)
    if not extra:
        say("    none")
    if every:
        say("  NOTED, AND NOT A WARNING: the token is for every board of the member, not only the boards this connection is meant for. Trello's ordinary")
        say("    tokens cannot be narrowed to one board, so there is nothing to put right. Which boards that is, is listed below.")
    warnings += ["THE TOKEN'S SCOPE IS BROADER THAN NEEDED: it has %s" % row.split(".")[0].split(":")[0] for row in extra]
    return warnings, soon


def read_boards(conn):
    """Every board the member can see: [{"id", "closed"}]. Names are not asked for."""
    status, body = conn.get("/members/me/boards", {"fields": "closed", "filter": "all"})
    ok = status == 200 and isinstance(body, list) and all(isinstance(row, dict) and isinstance(row.get("id"), str) and TRELLO_ID.fullmatch(row["id"]) and isinstance(row.get("closed"), bool) for row in body)
    if not ok or len(set(row["id"] for row in body)) != len(body):
        raise Unusable("Trello did not give the member's boards (status %s). That is NOT the same as the member having no boards: nothing is assumed" % status)
    return sorted(({"id": row["id"], "closed": row["closed"]} for row in body), key=lambda row: row["id"])


def count_lists(conn, board_id):
    """(status, how many open lists) for one board. The count is None unless Trello answered 200 with a list."""
    status, body = conn.get("/boards/%s/lists" % board_id, {"fields": "closed", "filter": "open"})
    good = status == 200 and isinstance(body, list) and all(isinstance(row, dict) for row in body)
    return status, (len(body) if good else None)


def cmd_check(args, conn):
    expected, note = load_allowlist(args.expected)
    if not expected:
        raise Refused("the expected file lists no board, so there is nothing this connection is meant to reach")
    if args.warn_days < 1:
        raise Refused("--warn-days is at least 1: with 0, a token about to expire would pass with no warning")
    now = now_utc() + datetime.timedelta(days=args.pretend_days_later or 0)
    say("TRELLO CONNECTION CHECK. It only reads.")
    if args.pretend_days_later:
        say("TEST CLOCK: pretending it is %d days later than it is." % args.pretend_days_later)
    say("Purpose of this connection, as given to the check: to %s. Boards it is meant to reach: %s." % (args.purpose, note))
    say("")
    warnings = []
    try:
        me, username, name = read_member(conn)
        say("THE MEMBER THIS CONNECTION ACTS AS, read from Trello (GET /members/me), not typed in:")
        say("  member id %s, username %s, name %s" % (me, username, name), "  member id %s, %s. Username and name: shown on screen and not saved." % (AN_ACCOUNT, code_of(me)))
        say("")
        more, soon = read_token(conn, me, now, args.warn_days, args.purpose)
        warnings += more
        say("")
        boards = read_boards(conn)
        seen = set(row["id"] for row in boards)
        say("THE BOARDS THIS MEMBER IS A MEMBER OF, by id (GET /members/me/boards). Names are not asked for. %s:" % plural(len(boards), "board"))
        say("  This is Trello's list of the member's own boards. A board the member can see only because a workspace shows it, or because it is public, is not in it.")
        for row in boards:
            say("  board id %s   %s   %s" % (row["id"], "closed" if row["closed"] else "open  ", "EXPECTED" if row["id"] in expected else "not on the expected list"))
        if not boards:
            say("  NONE. Trello answered with an empty list: this member is a member of no board at all.")
        others = sorted(seen - expected)
        if others:
            warnings.append("THE CONNECTION REACHES %d BOARD%s THE EXPECTED FILE DOES NOT LIST. A job using it could read %s" % (len(others), "" if len(others) == 1 else "S", "it" if len(others) == 1 else "them"))
        say("")
        say("ONE SAFE READ of each expected board: how many open lists it has (GET /boards/{id}/lists). No name or text is read.")
        for board_id in sorted(expected):
            if board_id not in seen:
                raise Unusable("THE EXPECTED BOARD %s IS NOT AMONG THE BOARDS THIS MEMBER IS A MEMBER OF. It is not reported as empty: it was not read" % board_id)
            status, count = count_lists(conn, board_id)
            if count is None:
                raise Unusable("THE EXPECTED BOARD %s %s: Trello answered %s to a read of it. It is not reported as empty: nothing was read" % (
                    board_id, "IS INACCESSIBLE" if status in INACCESSIBLE else "COULD NOT BE READ", status if status is not None else "nothing"))
            say("  board id %s   READ. Open lists: %d.%s" % (board_id, count, " It was read, and it has none." if count == 0 else ""))
    except Unusable as problem:
        say("")
        requests_lines(conn)
        say("")
        say("RESULT: NOT USABLE. %s." % problem)
        return 1
    say("")
    requests_lines(conn)
    say("")
    if warnings:
        say("RESULT: USABLE, WITH %s. It works today. Each of these should be looked at:" % plural(len(warnings), "WARNING").upper())
        for number, row in enumerate(warnings, 1):
            say("  %d. %s." % (number, row))
        if soon:
            say("EXIT CODE 4, NOT 3: one of the warnings is that THE TOKEN EXPIRES SOON. That one has a code of its own, so that a job which goes on at 3 still stops for it.")
        return 4 if soon else 3
    say("RESULT: USABLE. The member was read, the token may read, it does not expire within %d days, and each expected board was read." % args.warn_days)
    return 0


# ---------------------------------------------------------------- probe


def cmd_probe(args, conn):
    board_id = args.board
    if not isinstance(board_id, str) or not TRELLO_ID.fullmatch(board_id):
        raise Refused("--board is a board's id: 24 characters, each 0 to 9 or a to f")
    say("TRELLO BOARD PROBE. It only reads. One board is asked for by its id: %s." % board_id)
    say("")
    status, body = conn.get("/boards/%s" % board_id, {"fields": "closed"})
    code = 2
    if status == 200 and isinstance(body, dict) and body.get("id") == board_id and isinstance(body.get("closed"), bool):
        lists_status, lists = count_lists(conn, board_id)
        cards_status, cards = conn.get("/boards/%s/cards" % board_id, {"fields": "closed", "filter": "open", "limit": str(READ_LIMIT)})
        count = len(cards) if cards_status == 200 and isinstance(cards, list) else None
        if lists is None or count is None:
            say("RESULT: COULD NOT BE CHECKED. Trello answered 200 for the board, and %s for its lists and %s for its cards. Whether it is empty is not known." % (lists_status, cards_status))
        else:
            empty = lists == 0 and count == 0
            say("RESULT: REACHABLE%s. Trello answered 200. The board is %s. Open lists: %d. Open cards: %s." % (
                ", AND EMPTY" if empty else "", "closed" if body["closed"] else "open", lists, "%d or more" % READ_LIMIT if count >= READ_LIMIT else count))
            if empty:
                say("  IT WAS READ, AND THERE IS NOTHING ON IT. That is what an empty board looks like. A board that cannot be read never looks like this.")
            code = 0
    elif status in INACCESSIBLE:
        say("RESULT: INACCESSIBLE. Trello answered %d. NOTHING WAS READ." % status)
        say("  THIS IS NOT AN EMPTY BOARD. No list and no card was read, so none is counted, and no count of 0 is given.")
        say("  Trello does not say whether the board does not exist or this token may not see it, and this tool does not guess.")
        say("  A token that has expired or been revoked gives the same answer for every board: run `check` to tell that apart.")
        code = 1
    elif status is None:
        say("RESULT: COULD NOT BE CHECKED. No answer came from Trello (%s). Neither reachable nor inaccessible is known." % body)
    else:
        say("RESULT: COULD NOT BE CHECKED. Trello answered %s, which says neither that the board was read nor that it may not be. Neither is known." % status)
    say("")
    requests_lines(conn)
    return code


# ---------------------------------------------------------------- running


def write_whole(path, text):
    handle, tmp = tempfile.mkstemp(prefix=".verify-", suffix=".tmp", dir=os.path.dirname(os.path.abspath(path)))      # a new file of this run's own, never one that was waiting there
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        os.replace(tmp, path)           # the file stays as it was made: readable and writable by the person running the tool, and nobody else
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def show(text):
    """Prints, and does not fail if the terminal cannot show a character or has gone away. What was sent to Trello has
    been sent by now; the output must not be lost to a terminal's limits."""
    try:
        print(text)
    except UnicodeEncodeError:
        encoding = getattr(sys.stdout, "encoding", None) or "ascii"
        print(text.encode(encoding, "backslashreplace").decode(encoding, "replace"))
    except (BrokenPipeError, ValueError):
        pass


def whole_number(text):
    if not text.isascii() or not text.isdigit() or len(text) > 5:
        raise argparse.ArgumentTypeError("must be a whole number, 0 or more")
    return int(text)


def check_log(path):
    """A place for the saved output: a name ending in .txt, in a folder that is there, not inside the tool's own folder,
    not a link or a folder, and either new or a file this tool wrote."""
    full, own = os.path.realpath(path), os.path.realpath(os.path.dirname(os.path.abspath(__file__)))
    problem = None
    if "\x00" in path or not path.endswith(".txt"):
        problem = "its name does not end in .txt"
    elif full.casefold() == own.casefold() or full.casefold().startswith(own.casefold() + os.sep):
        problem = "it is inside the tool's own folder"
    elif not os.path.isdir(os.path.dirname(os.path.abspath(path))):
        problem = "its folder is not there"
    elif os.path.islink(path) or os.path.isdir(path) or (os.path.exists(path) and (not os.path.isfile(path) or os.stat(path).st_nlink > 1)):
        problem = "it is a link, a folder, or a file with a second name"
    elif os.path.exists(path):
        with open(path, "rb") as f:
            if not f.read(60).startswith((b"TRELLO CONNECTION CHECK. It only reads.", b"TRELLO BOARD PROBE. It only reads.", b"\nREFUSED: ")):
                problem = "a file is already there, and it does not begin as this tool's own file begins"
    if problem:
        raise Refused("--log names a place this tool will not write: %s. Nothing was asked of Trello" % problem)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check a Trello connection, reading only: the member, the token's scope and expiry, the boards it reaches.")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("check", "probe"):
        sub = commands.add_parser(command)
        sub.add_argument("--source", choices=("live", "fake"), required=True)
        sub.add_argument("--state", help="with --source fake: the folder that holds the made-up Trello's file")
        sub.add_argument("--log", help="also save the output here, with account details left out")
        if command == "check":
            sub.add_argument("--expected", required=True, help="the boards this connection is meant to reach")
            sub.add_argument("--purpose", choices=("read", "write"), default="read")
            sub.add_argument("--warn-days", type=whole_number, default=WARN_DAYS)
            sub.add_argument("--pretend-days-later", type=whole_number, default=0, metavar="N", help="tests only")
        else:
            sub.add_argument("--board", required=True)
    args = parser.parse_args(argv)
    del LINES[:]
    secrets, conn, fake, fake_path = [], None, None, None
    try:
        if args.log:
            try:
                check_log(args.log)
            except (OSError, ValueError):
                raise Refused("--log names a place this tool will not write: it is not a path that can be used. Nothing was asked of Trello")
        if args.source == "fake":
            if not args.state:
                raise Refused("--source fake needs --state, the folder that holds the made-up Trello's file")
            import fake_trello
            fake_path = os.path.join(args.state, "fake-trello.json")
            try:
                fake = fake_trello.FakeTrello.open(fake_path)
            except (OSError, ValueError):
                raise Refused("the made-up Trello's file in the state folder cannot be read. Nothing was done")
            conn = Connection(fake.get, fake_trello.TOKEN_PATH)
        else:
            conn, secrets = make_live()
        try:
            code = cmd_check(args, conn) if args.command == "check" else cmd_probe(args, conn)
        except Refused:
            raise
        except Exception as failure:          # nothing unforeseen may pass for a result
            say("")
            say("RESULT: COULD NOT BE CHECKED. The program failed (%s). Nothing here is to be relied on." % type(failure).__name__)
            code = 2
    except Refused as refusal:
        if "names a place this tool will not write" in str(refusal):
            args.log = None                 # the refusal is not saved where the run was refused for
        say("")
        say("REFUSED: %s." % refusal)
        say("Requests sent to Trello: %d." % (len(conn.sent) if conn else 0))
        code = 2
    if fake is not None:
        try:
            fake.save(fake_path)
        except OSError:
            say("")
            say("THE MADE-UP TRELLO'S FILE COULD NOT BE SAVED in the state folder.")
            code = code or 1
    text = "\n".join(shown for shown, _ in LINES)
    kept = "\n".join(saved for _, saved in LINES)
    built = "\n".join(conn.built) if conn else ""
    if any(piece in text or piece in kept or piece in built for secret in secrets for piece in pieces(secret)):
        show("STOPPED: the key or the token was found in the output, or in an address this run built, so nothing was shown or saved.")
        return 2
    notes = []
    if secrets:
        notes.append("\nSEARCHED FOR THE KEY AND THE TOKEN: the %d lines of this output, as shown and as saved, and the %d addresses this run built other than the one that reads the token's own record. "
                     "NEITHER WAS FOUND. Each was looked for whole, and as every run of 12 characters in it. (Had either been found, this output would not have been shown or saved.)\nThe one address not searched is %s: Trello's API puts the token in it. It is never shown or saved." % (
                         len(LINES), len(conn.built), SHOWN_FOR_IT))
    elif conn is not None:
        notes.append("\nThis run used the made-up Trello: there is no key or token to search for.")
    if args.log:                # saved BEFORE it is shown, so that a terminal that fails does not lose it
        try:
            write_whole(args.log, "\n".join([kept] + notes) + "\n")
        except (OSError, ValueError):
            notes.append("\nTHE OUTPUT ABOVE COULD NOT BE SAVED where --log said. What it says stands.")
    show("\n".join([text] + notes))
    return code


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.exit(main())
