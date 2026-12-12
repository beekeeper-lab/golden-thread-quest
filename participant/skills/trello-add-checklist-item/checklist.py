#!/usr/bin/env python3
"""Adds items to one checklist on one Trello card, after looking at the live checklist, a preview, and a confirmation
by a person. Then reads the card back.

    checklist.py preview --source live|fake --request REQUEST.json --allowlist FILE --state DIR
    checklist.py confirm --source live|fake --request REQUEST.json --allowlist FILE --state DIR \
                         --fingerprint CODE --confirmed-by NAME
    checklist.py check   --source live|fake --state DIR --fingerprint CODE

A REQUEST names one card, one checklist on it, a position, and one to five items:

    {"card": "fakeC001", "checklist": "Definition of done", "position": "bottom", "items": ["Check the error messages"]}

"card" is the card's id or short link. "checklist" is the checklist's name as the card shows it, matched exactly.
"position" is "bottom" or "top". Each item is the exact text to add: 1 to 200 characters, on one line.

WHEN AN ITEM COUNTS AS ALREADY THERE. Its text is compared with EVERY item of that checklist on the live card,
ticked or not, after both are tidied: look-alike forms of a character made one (Unicode NFKC), capitals ignored,
runs of spaces made one, spaces at the ends removed. An item that is already there is reported and NOT added. A
ticked item counts: otherwise a step someone has finished would come back. The same words in ANOTHER checklist of
the card do not stop the add; the preview says so in capitals. Two items of one request that tidy to the same text
are refused. Nothing here can tell that two differently worded items mean the same thing: the preview shows the
checklist's present items on screen for a person to judge.

WHAT IT WILL NOT DO, each refused at the preview, with no fingerprint:
  - a card Trello does not return, an archived card, or one on a closed board or in an archived list;
  - a card on a board that is not on the sandbox allowlist;
  - a checklist name the card does not have, or has twice. It never creates a checklist;
  - a member who is not an ordinary member or an admin of the board, or a token that may not write to boards;
  - a request in which every item is already there: that is reported, and nothing is offered for confirmation.

preview   reads Trello and writes nothing. It has no way to send a write. It shows the board, the list, the card, the
          checklist with its present items, each item to add with its position, exactly what would be sent, the
          token's write scope and expiry, the permission check and the duplicate check.

confirm   adds the items of one preview, named by its fingerprint, and only if all of this holds at that moment:
            a fingerprint and the confirming person's name are given;
            the saved preview is unaltered, unused and at most 15 minutes old;
            the request, worked out again against Trello, is exactly what the preview showed;
            THE CHECKLIST IS EXACTLY AS THE PREVIEW SAW IT: the same items, texts, ticks and order. If anyone has
            added, removed, ticked, renamed or moved an item since, the run is refused, and says if an item asked
            for is there now.
          Each item is sent once. Before each one the checklist is read again and must be what the preview saw plus
          what this run has added. After each one the card is read back: the new item must be there once, with the
          same text, not ticked, in the intended checklist, at the position asked. If one fails, the run stops and
          says which items were added and which were not. Nothing is undone.
          If Trello accepts a write and the card does not show the item yet, it is read again, up to three times,
          two seconds apart. The write is never sent again.

check     reads the items of a confirmed preview back from the card. It writes nothing.

What this cannot do. TRELLO DOES NOT REFUSE A SECOND ITEM WITH THE SAME TEXT, and its request to add an item has no
"only if there is none like it" condition. Between the last read and the write there is a moment in which another
person or program could add the same item. Two items would then be there. This run's read-back counts the items
with that text and reports more than one as something a person must look at. One run at a time may confirm a request
file, in one state folder, on this computer; nothing stops a run on another computer.
Anyone who can write in the state folder can make, re-open or re-date a saved preview: the fingerprint is a
checksum, not a secret. The allowlist is the file named on the command line.

Names and texts that are other people's (the board's, the list's and the card's names, and the checklist's present
items) are shown on screen so that a person can check them. They are NOT saved, and nothing in them is acted on.
The checklist's name and the items to add come from the request file, and are saved.

--pretend-minutes-later N (confirm) is for tests: it moves "now" forward. It can only make a preview older.
--log FILE saves the output with other people's text left out.
--result FILE saves the result record as Markdown.

For a live run the connection comes from the environment variables TRELLO_API_KEY and TRELLO_API_TOKEN. Neither is
stored. They are sent in a header, never in an address. The token's own record is read from an address that holds
the token; that address is never shown or saved. The output is searched for the key and the token before it is shown.

Exit codes: 0 done; 1 refused or not found, nothing written by this run; 2 a person needs to look.
"""
import argparse
import datetime
import hashlib
import http.client
import json
import math
import os
import re
import secrets as random_source
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.trello.com/1"
LIMIT_MINUTES = 15
CLAIM_MINUTES = 10
TIMEOUT_SECONDS = 30
MAX_ITEMS = 5
MAX_TEXT = 200
REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,60}")
TRELLO_ID = re.compile(r"[0-9a-f]{24}")
CARD_REF = re.compile(r"[0-9a-f]{24}|[A-Za-z0-9]{8}")
TIME_FORMAT = "%Y-%m-%d %H:%M:%S UTC"
SHOWN_FOR_IT = "/tokens/[the token]"
WRITE_PATH = re.compile(r"/checklists/[0-9a-f]{24}/checkItems")
REFUSALS = (400, 401, 403, 404)   # answers that mean Trello did not take the write. Any other failure is not taken to mean that
UNSEEN = re.compile("[\\x00-\\x1f\\x7f-\\xa0\\u00ad\\u034f\\u061c\\u115f\\u1160\\u2000-\\u200f\\u2028\\u2029\\u202a-\\u202e\\u205f-\\u2069\\u2800\\u3000\\u3164\\ufeff\\ud800-\\udfff\\U000e0000-\\U000e007f]")
MARKUP = re.compile(r"[|`<>\[\]]")       # characters that mean something to a Markdown page. Shown as a question mark
NOT_SAVED = "[shown on screen and not saved: %d characters]"

READ_AGAIN = 3       # how many times the card is read after a write that Trello accepted, if it does not show the item yet
PAUSE_SECONDS = 2

LINES = []      # each is (what is shown on screen, what is saved)
PENDING = {}    # files written by main() only after the output has been searched for credentials


class Refused(Exception):
    """Nothing was written by this run. The message is the reason. `theirs` holds lines of other people's text that are
    shown on screen with the refusal and are not saved."""

    def __init__(self, message, theirs=()):
        Exception.__init__(self, message)
        self.theirs = list(theirs)


class NotWritten(Refused):
    """A write was sent, and Trello's answer and a read afterwards show that nothing was written."""


class NeedsLooking(Exception):
    """A person needs to look. The message says what is and is not known."""


def pause():
    time.sleep(PAUSE_SECONDS)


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


FOLDED = {ord(ch): "'" for ch in "\u2018\u2019\u201a\u201b\u2032\u02bc\uff07"}
FOLDED.update({ord(ch): '"' for ch in "\u201c\u201d\u201e\u201f\u2033\uff02"})
FOLDED.update({ord(ch): "-" for ch in "\u2010\u2011\u2012\u2013\u2014\u2015\u2212\ufe58\ufe63\uff0d"})


def tidy(text):
    """The form in which two item texts are compared. Look-alike forms of a character are made one (Unicode NFKC, before
    and after capitals are folded away); capitals are ignored; characters that cannot be seen are dropped; curly quotes
    and apostrophes are made straight and every kind of dash a hyphen; runs of spaces are made one and spaces at the
    ends removed. "Check  Error messages " and "check error messages" tidy to the same thing. So do "Don\u2019t" and
    "Don't". Letters of another alphabet that only LOOK the same, and a full stop at the end, are NOT made the same."""
    folded = unicodedata.normalize("NFKC", unicodedata.normalize("NFKC", text).casefold())
    return " ".join("".join(ch for ch in folded if not unseen(ch) or ch.isspace()).translate(FOLDED).split())


def clean_line(text, limit):
    """Other people's text made safe to show on one line of a terminal. A character that cannot be seen is shown as a
    question mark, so that a person can see that something is there."""
    if not isinstance(text, str):
        return "(Trello gave no text)"
    return " ".join("".join("?" if unseen(ch) and not ch.isspace() else ch for ch in text).split())[:limit]


# ---------------------------------------------------------------- the connection


class Connection:
    """Every request goes through here and is written down. Only `confirm` is given a way to write."""

    def __init__(self, get, post, token_path):
        self._get, self._post, self._token_path = get, post, token_path
        self.sent = []

    def posted(self):
        return any(method == "POST" for method, _ in self.sent)

    def get(self, path, params=None):
        self.sent.append(("GET", SHOWN_FOR_IT if path == self._token_path else path))
        try:
            status, _, body = self._get(path, params)
        except (OSError, TimeoutError) as err:
            reason = "could not reach Trello (%s)" % type(getattr(err, "reason", err)).__name__
            if self.posted():
                raise NeedsLooking("after a write was sent, a read failed: %s" % reason)
            raise Refused(reason)
        return status, body

    def token(self):
        """The token's own record. The path holds the token, so it is never written down."""
        return self.get(self._token_path, {"fields": "permissions,dateExpires,idMember"})

    def post_item(self, checklist_id, text, position):
        """One new item in one checklist: its text, top or bottom, and not ticked. Nothing else."""
        if self._post is None:
            raise Refused("this command has no way to write")
        if not (isinstance(checklist_id, str) and TRELLO_ID.fullmatch(checklist_id) and good_item(text) and position in ("top", "bottom")):
            raise Refused("a write names the checklist by its id, an item's text, and top or bottom")
        path = "/checklists/%s/checkItems" % checklist_id
        self.sent.append(("POST", path))
        status, _, body = self._post(path, None, {"name": text, "pos": position, "checked": False})
        return status, body


def make_live(may_write, opener=None):
    key, token = os.environ.get("TRELLO_API_KEY", ""), os.environ.get("TRELLO_API_TOKEN", "")
    for name, value in (("TRELLO_API_KEY", key), ("TRELLO_API_TOKEN", token)):
        if not value:
            raise Refused("the environment variable %s is not set" % name)
    opener = opener or urllib.request.build_opener(NoRedirect)

    def send(method, path, params, body):
        url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
        data = json.dumps(body).encode("utf-8") if body is not None else None
        request = urllib.request.Request(url, data=data, method=method)
        request.add_header("Authorization", 'OAuth oauth_consumer_key="%s", oauth_token="%s"' % (key, token))      # in a header, never in the address
        request.add_header("Accept", "application/json")
        if data is not None:
            request.add_header("Content-Type", "application/json")
        try:
            with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
                status, raw = response.status, response.read()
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

    def get(path, params=None):
        return send("GET", path, params, None)

    def post(path, params, body):
        ok = (WRITE_PATH.fullmatch(path) is not None and not params and isinstance(body, dict) and set(body) == {"name", "pos", "checked"}
              and good_item(body["name"]) and body["pos"] in ("top", "bottom") and body["checked"] is False)
        if not ok:
            raise Refused("the only write this workflow sends is one new, unticked item in one checklist")
        return send("POST", path, params, body)

    return Connection(get, post if may_write else None, "/tokens/%s" % token), [key, token]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


# ---------------------------------------------------------------- local files


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0, tzinfo=None)


def stamp(moment):
    return moment.strftime(TIME_FORMAT)


def parse(text):
    return datetime.datetime.strptime(text, TIME_FORMAT)


def canonical(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha_of(text):
    return hashlib.sha256(text.encode("utf-8", "backslashreplace")).hexdigest()      # other people's text may hold a character that cannot be encoded


def save_json(path, data):
    """Written whole or not at all: to a file of this run's own, pushed to the disk, then renamed over the first."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False, sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def no_repeats(pairs):
    names = [name for name, _ in pairs]
    for name in names:
        if names.count(name) > 1:
            raise Refused("the file gives the name %s twice in one place" % json.dumps(name)[:60])
    return dict(pairs)


def read_json(path, what):
    try:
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


def good_item(text):
    return isinstance(text, str) and 1 <= len(text) <= MAX_TEXT and text == " ".join(text.split()) and not any(unseen(ch) for ch in text) and tidy(text) != ""


def read_request(path):
    name = os.path.basename(path)
    if not name.endswith(".json") or not REF.fullmatch(name[:-5]):
        raise Refused("a request is a file whose name is letters, digits and dashes, ending in .json")
    data = read_json(path, "request")
    if not isinstance(data, dict) or set(data) != {"card", "checklist", "position", "items"}:
        raise Refused("the request must have exactly 'card', 'checklist', 'position' and 'items'")
    if not isinstance(data["card"], str) or not CARD_REF.fullmatch(data["card"]):
        raise Refused("'card' is the card's id (24 characters) or its short link (8 characters). A title is not accepted")
    if not good_item(data["checklist"]):
        raise Refused("'checklist' is the checklist's name as the card shows it: one line, 1 to %d characters, single spaces" % MAX_TEXT)
    if data["position"] not in ("top", "bottom"):
        raise Refused("'position' is \"bottom\" or \"top\"")
    items = data["items"]
    if not isinstance(items, list) or not 1 <= len(items) <= MAX_ITEMS:
        raise Refused("'items' is a list of 1 to %d items" % MAX_ITEMS)
    for number, text in enumerate(items, 1):
        if not good_item(text):
            raise Refused("item %d must be text on one line, 1 to %d characters, with single spaces, none at its ends and no unseen characters" % (number, MAX_TEXT))
    for number, text in enumerate(items, 1):
        for earlier in range(1, number):
            if tidy(items[earlier - 1]) == tidy(text):
                raise Refused("item %d is item %d again, once both are tidied. A request asks for each item once" % (number, earlier))
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    return {"name": name[:-5], "card": data["card"], "checklist": data["checklist"], "position": data["position"], "items": list(items), "source": name, "source_sha": sha}


def claim_request(state, name):
    """Only one run at a time may confirm a request. The claim is a file made with 'create only if absent', holding the
    time and a mark of this run's own. Returns (path, mark)."""
    path, mark = os.path.join(state, "claims", name), random_source.token_hex(8)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for _ in range(2):
        try:
            handle = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(handle, ("%s|%s" % (stamp(now_utc()), mark)).encode("ascii"))
            os.close(handle)
            return path, mark
        except FileExistsError:
            try:
                with open(path, encoding="ascii") as f:
                    since = parse(f.read().split("|")[0].strip())
            except (OSError, ValueError):
                since = None
            if since is None or since > now_utc():
                raise Refused("there is a claim on this request that cannot be read, or is dated in the future. If no run is confirming it, remove the file "
                              "%s from the claims folder of the state folder by hand, and preview again" % json.dumps(name))
            if now_utc() - since <= datetime.timedelta(minutes=CLAIM_MINUTES):
                raise Refused("another run is confirming this request at this moment (its claim was made at %s). If no run is, that "
                              "run was killed: wait until %d minutes after that time, then preview again" % (stamp(since), CLAIM_MINUTES))
            try:
                os.remove(path)
            except OSError:
                pass
    raise Refused("another run took this request at the same moment")


def holds(claim):
    """True if the claim file is still this run's own."""
    try:
        with open(claim[0], encoding="ascii") as f:
            return f.read().split("|")[-1].strip() == claim[1]
    except OSError:
        return False


def release(claim):
    if holds(claim):            # never another run's
        try:
            os.remove(claim[0])
        except OSError:
            pass


# ---------------------------------------------------------------- reading Trello


def read_me(conn):
    status, body = conn.get("/members/me", {"fields": "id"})
    if status == 401:
        raise Refused("Trello rejected the key or the token (401). Check TRELLO_API_KEY and TRELLO_API_TOKEN")
    if status != 200 or not isinstance(body, dict) or not isinstance(body.get("id"), str) or not TRELLO_ID.fullmatch(body["id"]):
        raise Refused("Trello did not say which member this token belongs to (status %d)" % status)
    return body["id"]


def read_card(conn, ref):
    status, body = conn.get("/cards/%s" % ref, {"fields": "name,idBoard,idList,closed,shortLink"})
    if status == 401:
        raise Refused("Trello rejected the key or the token (401), or this token may not see the card")
    if status in (400, 403, 404):
        raise Refused("Trello answered %d for the card %s. It does not exist, or this token's member may not see it" % (status, quoted(ref)))
    ok = (status == 200 and isinstance(body, dict) and all(isinstance(body.get(k), str) and TRELLO_ID.fullmatch(body[k]) for k in ("id", "idBoard", "idList"))
          and isinstance(body.get("shortLink"), str) and re.fullmatch(r"[A-Za-z0-9]{8}", body["shortLink"]) and isinstance(body.get("closed"), bool))
    if not ok or ref not in (body["id"], body["shortLink"]):
        raise Refused("Trello's answer for the card %s could not be used (status %d)" % (quoted(ref), status))
    return {"id": body["id"], "short": body["shortLink"], "board_id": body["idBoard"], "list_id": body["idList"], "closed": body["closed"], "title": clean_line(body.get("name"), 100)}


def read_board(conn, board_id):
    status, body = conn.get("/boards/%s" % board_id, {"fields": "name,closed"})
    if status != 200 or not isinstance(body, dict) or body.get("id") != board_id or not isinstance(body.get("closed"), bool):
        raise Refused("Trello did not give the card's board (status %d), so nothing is assumed" % status)
    return {"id": board_id, "closed": body["closed"], "name": clean_line(body.get("name"), 80)}


def read_list(conn, list_id, board_id):
    status, body = conn.get("/lists/%s" % list_id, {"fields": "name,closed,idBoard"})
    if status != 200 or not isinstance(body, dict) or body.get("id") != list_id or body.get("idBoard") != board_id or not isinstance(body.get("closed"), bool):
        raise Refused("Trello did not give the card's list as a list of the card's board (status %d), so nothing is assumed" % status)
    return {"id": list_id, "closed": body["closed"], "name": clean_line(body.get("name"), 80)}


def read_checklists(conn, card_id):
    """Every checklist of the card, as Trello has it NOW, each with its items in the order the card shows them."""
    status, body = conn.get("/cards/%s/checklists" % card_id, {"checkItems": "all", "checkItem_fields": "name,state,pos", "fields": "name,pos,idCard"})
    if status != 200 or not isinstance(body, list):
        raise Refused("Trello did not give the card's checklists (status %d), so nothing is assumed" % status)
    found = []
    for raw in body:
        rows = raw.get("checkItems") if isinstance(raw, dict) else None
        ok = (isinstance(raw, dict) and isinstance(raw.get("id"), str) and TRELLO_ID.fullmatch(raw["id"]) and isinstance(raw.get("name"), str) and raw.get("idCard") == card_id
              and isinstance(rows, list) and all(isinstance(row, dict) and isinstance(row.get("id"), str) and TRELLO_ID.fullmatch(row["id"]) and isinstance(row.get("name"), str)
                                                 and row.get("state") in ("complete", "incomplete") and type(row.get("pos")) in (int, float) and math.isfinite(row["pos"]) for row in rows))
        if not ok:
            raise Refused("Trello's list of the card's checklists could not be read, so the check for an item already there cannot be made")
        if len(set(row["id"] for row in rows)) != len(rows):
            raise Refused("Trello's list of a checklist's items names one item twice, so nothing is assumed")
        items = [{"id": row["id"], "text": row["name"], "ticked": row["state"] == "complete"} for row in sorted(rows, key=lambda r: (r["pos"], r["id"]))]
        found.append({"id": raw["id"], "name": raw["name"], "items": items})
    if len(set(c["id"] for c in found)) != len(found):
        raise Refused("Trello's list of the card's checklists names one checklist twice, so nothing is assumed")
    return found


def check_permission(conn, board_id, me):
    """(facts to show and save, reasons the write may not go ahead). Asked of Trello, not assumed."""
    status, body = conn.get("/boards/%s/memberships" % board_id, {"filter": "all"})
    if status != 200 or not isinstance(body, list) or not all(isinstance(row, dict) for row in body):
        raise Refused("Trello did not give the board's memberships (status %d), so nothing is assumed" % status)
    mine = [row for row in body if row.get("idMember") == me]
    role = mine[0].get("memberType") if len(mine) == 1 and mine[0].get("deactivated") is False else None
    role = role if role in ("admin", "normal", "observer") else "not an active member"
    facts, reasons = {"role": role, "token_read": None, "token_write": None, "token_expires": None}, []
    if role not in ("admin", "normal"):
        reasons.append("the token's member is %s of the board, and only an ordinary member or an admin may change a card's checklist" % ("an observer" if role == "observer" else role))
    status, body = conn.token()
    permissions = body.get("permissions") if status == 200 and isinstance(body, dict) else None
    if not isinstance(permissions, list) or body.get("idMember") != me:
        reasons.append("Trello did not say what this token may do (status %d), so it is not assumed that it may write" % status)
        return facts, reasons
    boards = [row for row in permissions if isinstance(row, dict) and row.get("modelType") == "Board" and row.get("idModel") in ("*", board_id)]
    facts["token_read"], facts["token_write"] = any(row.get("read") is True for row in boards), any(row.get("write") is True for row in boards)
    expires = body.get("dateExpires")
    if expires is None:
        facts["token_expires"] = "never (Trello gives no expiry)"
    elif isinstance(expires, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,6})?Z", expires):
        facts["token_expires"] = expires
        if expires[:19] <= now_utc().strftime("%Y-%m-%dT%H:%M:%S"):
            reasons.append("this token expired at %s. Make a new one" % expires)
    else:
        reasons.append("Trello gave the token's expiry in a form that could not be read, so it is not assumed that the token is still good")
    if not facts["token_write"]:
        reasons.append("this token may not write to this board. An add sent with it would be refused by Trello. A write needs a token made with write scope")
    return facts, reasons


# ---------------------------------------------------------------- what a request means


def state_of(checklist):
    """One short code for a checklist as Trello has it: each item's id, text, tick and place. Any change changes it."""
    return sha_of(canonical([[item["id"], item["text"], item["ticked"]] for item in checklist["items"]]))[:16]


def build_proposal(conn, request, allowlist_path):
    """The one place that decides what a request means. The preview shows its result; confirm compares with it.
    Returns (proposal, what was read: the card, board, list and every checklist of the card)."""
    allowed, note = load_allowlist(allowlist_path)
    me = read_me(conn)
    card = read_card(conn, request["card"])
    if card["board_id"] not in allowed:
        raise Refused("the card %s is on the board %s, which is not on the sandbox allowlist (%s). This workflow writes only to a board listed there"
                      % (card["short"], card["board_id"], os.path.basename(allowlist_path)))
    board, column = read_board(conn, card["board_id"]), read_list(conn, card["list_id"], card["board_id"])
    if card["closed"] or board["closed"] or column["closed"]:
        raise Refused("the card %s is %s. Nothing is added to it" % (card["short"], "archived" if card["closed"] else "on a closed board" if board["closed"] else "in an archived list"))
    facts, reasons = check_permission(conn, board["id"], me)
    if reasons:
        raise Refused("; ".join(reasons))
    checklists = read_checklists(conn, card["id"])
    named = [c for c in checklists if c["name"] == request["checklist"]]
    if not named:
        raise Refused("THE CARD HAS NO CHECKLIST NAMED %s. It has %s. A name is matched exactly. This workflow adds an item to a checklist that is there; it does not create one"
                      % (quoted(request["checklist"]), plural(len(checklists), "checklist")),
                      theirs=["The card's checklists are named:"] + ["  %s" % quoted(clean_line(c["name"], 60)) for c in checklists[:10]] + (["  and %d more" % (len(checklists) - 10)] if len(checklists) > 10 else []) if checklists else [])
    if len(named) > 1:
        raise Refused("the card has %d checklists named %s, so the name does not say which is meant. Rename one in Trello, or add the item there by hand"
                      % (len(named), quoted(request["checklist"])))
    target = named[0]
    items = []
    for number, text in enumerate(request["items"], 1):
        there = [item["id"] for item in target["items"] if tidy(item["text"]) == tidy(text)]
        elsewhere = sorted(c["id"] for c in checklists if c["id"] != target["id"] and any(tidy(item["text"]) == tidy(text) for item in c["items"]))
        items.append({"n": number, "text": text, "action": "present" if there else "add", "present": there, "elsewhere": elsewhere})
    proposal = {"request": request["name"], "source": request["source"], "source_sha": request["source_sha"], "allowlist": note, "member": me,
                "board_id": board["id"], "list_id": column["id"], "card": {"id": card["id"], "short": card["short"]},
                "checklist": {"id": target["id"], "name": target["name"], "items": len(target["items"]), "state": state_of(target)},
                "position": request["position"], "items": items, "permission": facts}
    return proposal, {"card": card, "board": board, "list": column, "checklists": checklists, "target": target}


def snapshot(read):
    """One short code for everything Trello returned of the card's checklists: every checklist, every item."""
    return sha_of(canonical([[c["id"], c["name"], state_of(c)] for c in read["checklists"]]))[:16]


def fingerprint_of(proposal, made_at):
    return sha_of(canonical({"proposal": proposal, "made_at": made_at}))


def requests_line(conn):
    kinds = sorted(set(method for method, _ in conn.sent))
    say("Requests sent to Trello: %d. %s" % (len(conn.sent), "Every one was a GET, which reads and cannot change anything."
                                             if kinds == ["GET"] else "Kinds: %s." % ", ".join(kinds)))
    for method, path in conn.sent:
        say("  %s %s" % (method, path))


def head(proposal, read=None):
    card = proposal["card"]
    say("Board:      board id %s. On the sandbox allowlist: yes." % proposal["board_id"])
    if read:
        say("            Its name: %s" % read["board"]["name"], "            Its name: " + NOT_SAVED % len(read["board"]["name"]))
    say("            The allowlist is %s." % proposal["allowlist"])
    say("List:       list id %s." % proposal["list_id"])
    if read:
        say("            Its name: %s" % read["list"]["name"], "            Its name: " + NOT_SAVED % len(read["list"]["name"]))
    say("Card:       card id %s (short link %s)." % (card["id"], card["short"]))
    if read:
        say("            Its title, for you to check it is the card you mean. It is other people's text: shown, and not acted on.")
        say("            | %s" % read["card"]["title"], "            | " + NOT_SAVED % len(read["card"]["title"]))
    say("Checklist:  %s (checklist id %s)." % (quoted(proposal["checklist"]["name"]), proposal["checklist"]["id"]))


def place_words(position, number, adding):
    if position == "bottom":
        return "at the bottom" if adding == 1 else "at the bottom, %s of the %d new items" % (ordinal(number), adding)
    return "at the top" if adding == 1 else "at the top, %s of the %d new items" % (ordinal(number), adding)


def ordinal(number):
    return {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth"}.get(number, "number %d" % number)


# ---------------------------------------------------------------- preview


def cmd_preview(args, conn):
    request = read_request(args.request)
    proposal, read = build_proposal(conn, request, args.allowlist)
    before = snapshot(read)
    again, read_again = build_proposal(conn, request, args.allowlist)
    after = snapshot(read_again)
    if after != before or canonical(again) != canonical(proposal):
        raise Refused("the card's checklists changed in Trello while the preview was being made. Preview again")
    to_add = [item for item in proposal["items"] if item["action"] == "add"]
    target, facts = read["target"], proposal["permission"]
    say("PREVIEW. Nothing has been written." if to_add else "NOTHING TO ADD. Nothing has been written.")
    say("")
    head(proposal, read)
    say("Request:    %s, sha256 %s. It asks for %s. To add: %d. Already there: %d."
        % (proposal["source"], proposal["source_sha"][:16], plural(len(proposal["items"]), "item"), len(to_add), len(proposal["items"]) - len(to_add)))
    say("")
    say("THE CHECKLIST AS TRELLO HAS IT NOW: %s. They are other people's text: shown for you to read, and not saved." % plural(len(target["items"]), "item"))
    for place, item in enumerate(target["items"], 1):
        say("  %d. [%s] %s" % (place, "x" if item["ticked"] else " ", clean_line(item["text"], 120)), "  %d. [%s] %s  (item id %s)" % (place, "x" if item["ticked"] else " ", NOT_SAVED % len(item["text"]), item["id"]))
    if not target["items"]:
        say("  (it is empty)")
    say("")
    say("THE CHANGE, exactly:")
    adding = 0
    for item in proposal["items"]:
        say("  ITEM %d of %d.  %s" % (item["n"], len(proposal["items"]), "TO ADD" if item["action"] == "add" else "ALREADY THERE. It is not added again"))
        say("    The exact text:  %s" % json.dumps(item["text"], ensure_ascii=False))
        if item["action"] == "add":
            adding += 1
            say("    Where:           in the checklist %s, %s. Not ticked." % (quoted(proposal["checklist"]["name"]), place_words(proposal["position"], adding, len(to_add))))
            say("    Exactly what is sent to Trello, and nothing else:  to checklist id %s:  name = the text above,  pos = %s,  checked = false"
                % (proposal["checklist"]["id"], json.dumps(proposal["position"])))
        else:
            say("    The checklist already holds it, as item id %s. Texts are compared tidied: capitals, spacing and look-alike characters do not count."
                % ", ".join(item["present"]))
        if item["elsewhere"]:
            say("    THE SAME WORDS ARE IN ANOTHER CHECKLIST OF THIS CARD (checklist id %s). That does not stop this add. Judge whether it should."
                % ", ".join(item["elsewhere"]))
    say("")
    scope_line = "The token:  it belongs to member id %s. Write scope for this board: %s. Read: %s. It expires: %s."
    scope = ("yes" if facts["token_write"] else "NO", "yes" if facts["token_read"] else "NO", facts["token_expires"])
    say(scope_line % ((proposal["member"],) + scope), scope_line % (("[an account's id: shown on screen and not saved]",) + scope))
    say("Permission check, asked of Trello: the token's member is on this board as: %s. That role may change a card's checklist: yes." % facts["role"])
    say("Duplicate check, made against the checklist as Trello returned it for this preview (the requests are listed below; this tool reads no")
    say("  saved copy of a card): of the %s asked for, already there: %d." % (plural(len(proposal["items"]), "item"), len(proposal["items"]) - len(to_add)))
    say("Where Trello cannot check: Trello does not refuse a second item with the same text, and its request to add an item has no")
    say("  'only if there is none like it' condition. The confirmation reads the checklist again just before each write and stops if")
    say("  it is not exactly what this preview saw. After each write it counts the items with that text.")
    say("")
    say("Snapshot of the card's checklists, as Trello returned them, before the preview: %s" % before)
    say("Snapshot of the card's checklists, as Trello returned them, after the preview:  %s" % after)
    say("The two are the same. Trello is unchanged, as far as two reads can show. A snapshot is of every checklist of the")
    say("  card: each one's name, and each item's id, text, tick and place.")
    requests_line(conn)
    say("")
    if not to_add:
        say("Every item asked for is already there. No fingerprint is issued, because there is nothing to confirm, and nothing was sent.")
        return 0
    made = now_utc()
    made_at, expires_at = stamp(made), stamp(made + datetime.timedelta(minutes=LIMIT_MINUTES))
    fingerprint = fingerprint_of(proposal, made_at)
    code = fingerprint[:12]
    path = os.path.join(args.state, "previews", code + ".json")
    if os.path.exists(path):
        raise Refused("a preview with this fingerprint was made a moment ago. Wait a second and preview again")
    save_json(path, {"fingerprint": fingerprint, "made_at": made_at, "expires_at": expires_at, "proposal": proposal, "state": "open"})
    say("Fingerprint of this preview: %s" % code)
    say("Made:    %s" % made_at)
    say("Expires: %s (%d minutes after it was made)" % (expires_at, LIMIT_MINUTES))
    say("")
    say("Nothing has been written. To add %s, a person who has read this preview confirms it by its fingerprint."
        % ("this item" if len(to_add) == 1 else "these %d items" % len(to_add)))
    return 0


# ---------------------------------------------------------------- confirm


def good_record(record):
    """Whether a saved preview's proposal, or a saved write, names things in the shapes this tool writes. A record is
    read from a file, and a file can be edited."""
    try:
        ids = [record["board_id"], record["list_id"], record["card"]["id"], record["checklist"]["id"], record["member"]]
        return (all(isinstance(value, str) and TRELLO_ID.fullmatch(value) for value in ids) and re.fullmatch(r"[A-Za-z0-9]{8}", record["card"]["short"]) is not None
                and good_item(record["checklist"]["name"]) and record["position"] in ("top", "bottom") and isinstance(record["items"], list) and 1 <= len(record["items"]) <= MAX_ITEMS
                and all(isinstance(item, dict) and good_item(item["text"]) for item in record["items"]))
    except (KeyError, TypeError):
        return False


def read_preview_record(state, code):
    path = os.path.join(state, "previews", code + ".json")
    try:
        with open(path, encoding="utf-8") as f:
            saved = json.load(f)
        made = parse(saved["made_at"])
        genuine = fingerprint_of(saved["proposal"], saved["made_at"])
        status = saved["state"]
    except FileNotFoundError:
        raise Refused("there is no preview with the fingerprint %s. Make a preview, read it, and confirm that one" % code)
    except (OSError, ValueError, KeyError, TypeError):
        raise Refused("the saved preview %s cannot be read, so it cannot be confirmed" % code)
    if genuine != saved.get("fingerprint") or genuine[:12] != code:
        raise Refused("the saved preview %s has been altered since it was made, so it cannot be confirmed" % code)
    if not (isinstance(status, str) and good_record(saved["proposal"])):
        raise Refused("the saved preview %s does not hold what a preview holds, so it cannot be confirmed" % code)
    return path, saved, made, status


def differences(before, now):
    """How the request worked out now differs from the preview: a list of words, empty if it is the same."""
    if before["source_sha"] != now["source_sha"] or before["source"] != now["source"]:
        return ["the request is not the file the preview showed"]
    if before["allowlist"] != now["allowlist"]:
        return ["the allowlist file is not the one the preview used"]
    said = []
    if (before["card"], before["board_id"], before["list_id"]) != (now["card"], now["board_id"], now["list_id"]):
        said.append("the card is not where the preview found it: it is another card, or has moved to another list or board")
    if before["checklist"]["id"] != now["checklist"]["id"]:
        said.append("the name %s now belongs to another checklist than the one the preview showed" % quoted(now["checklist"]["name"]))
    elif before["checklist"]["state"] != now["checklist"]["state"]:
        appeared = [item["n"] for old, item in zip(before["items"], now["items"]) if old["action"] == "add" and item["action"] == "present"]
        said.append("THE CHECKLIST HAS CHANGED SINCE THE PREVIEW: it had %s then and has %s now, or an item was ticked, renamed or moved%s"
                    % (plural(before["checklist"]["items"], "item"), plural(now["checklist"]["items"], "item"),
                       ". ITEM %s OF THE REQUEST IS THERE NOW, so it is not added" % " AND ".join(str(n) for n in appeared) if appeared else ""))
    if before["permission"] != now["permission"] or before["member"] != now["member"]:
        said.append("the token, or what its member may do on the board, is not what the preview showed")
    if not said and canonical(before) != canonical(now):
        said.append("what Trello returns for this request is not what the preview showed")
    return said


def cmd_confirm(args, conn):
    code = (args.fingerprint or "").strip().lower()
    if not code:
        raise Refused("no confirmation was given. A confirmation names the fingerprint of the preview it approves, and there is no way to write without one")
    if len(code) != 12 or any(ch not in "0123456789abcdef" for ch in code):
        raise Refused("a fingerprint is 12 characters, each 0 to 9 or a to f")
    name = (args.confirmed_by or "").strip()
    if not name:
        raise Refused("no confirmation was given. A confirmation gives the name of the person confirming")
    if len(name) > 60 or "@" in name or any(unseen(ch) for ch in name) or MARKUP.search(name):
        raise Refused("the confirming person's name must be short plain text, and not an email address")
    request = read_request(args.request)
    claim = claim_request(args.state, request["name"])
    try:
        return confirm_claimed(args, conn, request, code, name, claim)
    finally:
        release(claim)


def expected_now(base, added, position):
    """What the checklist must hold: what the preview saw, plus what this run has added, in their places."""
    return (list(reversed(added)) + base) if position == "top" else (base + added)


def confirm_claimed(args, conn, request, code, name, claim):
    preview_file, saved, made, status = read_preview_record(args.state, code)      # read AFTER the claim
    if status != "open":
        raise Refused("the preview %s has been used (recorded as '%s'). A fingerprint is used once. Preview again: items that are "
                      "there will be found, and not added again" % (code, status))
    confirmed = now_utc()
    now = confirmed + datetime.timedelta(minutes=args.pretend_minutes_later or 0)
    if args.pretend_minutes_later:
        say("TEST CLOCK: pretending it is %d minutes later than it is." % args.pretend_minutes_later)
    age = now - made
    if age < datetime.timedelta(0):
        raise Refused("the preview %s is dated later than the clock says it is now" % code)
    if age > datetime.timedelta(minutes=LIMIT_MINUTES):
        raise Refused("this preview is too old. It was made %d minutes ago and the limit is %d. Make a new preview and read it" % (age.total_seconds() // 60, LIMIT_MINUTES))
    before = saved["proposal"]
    if before.get("request") != request["name"]:
        raise Refused("the preview %s was made for another request file. Make a new preview and read it" % code)
    if (before["source"], before["source_sha"]) != (request["source"], request["source_sha"]):
        raise Refused("the change is not the one that was previewed: the request is not the file the preview showed. Make a new preview and read it")
    proposal, read = build_proposal(conn, request, args.allowlist)
    differs = differences(before, proposal)
    if differs:
        raise Refused("the change is not the one that was previewed: %s. Make a new preview and read it" % "; ".join(differs))
    to_add = [item for item in proposal["items"] if item["action"] == "add"]
    checklist_id, position = proposal["checklist"]["id"], proposal["position"]

    say("CONFIRMATION for preview %s, given by: %s (the name given with the confirmation)." % (code, name))
    say("")
    head(proposal)
    say("")
    say("Checked in this run, before writing:")
    say("  the preview is %s old, and the limit is %d: ok" % (plural(int(age.total_seconds() // 60), "minute"), LIMIT_MINUTES))
    say("  what the saved preview holds still matches its fingerprint, and it is marked as not used: ok")
    say("  the request, worked out again against Trello, is exactly what the preview showed: ok")
    say("  the card's board is on the sandbox allowlist: ok")
    say("  the token may write to this board, and its member may change a card's checklist: ok")
    say("  the checklist is exactly as the preview saw it: the same %s, texts, ticks and order: ok" % plural(proposal["checklist"]["items"], "item"))
    say("")

    result = {"fingerprint": saved["fingerprint"], "confirmed_by": name, "confirmed_at": stamp(confirmed), "preview_made_at": saved["made_at"],
              "source": proposal["source"], "source_sha": proposal["source_sha"], "board_id": proposal["board_id"], "list_id": proposal["list_id"], "card": proposal["card"],
              "member": proposal["member"], "checklist": {"id": checklist_id, "name": proposal["checklist"]["name"]}, "position": position,
              "items": [{"n": item["n"], "text": item["text"], "status": "not sent" if item["action"] == "add" else "already there", "item_id": item["present"][0] if item["present"] else None,
                         "written_at": None, "read_back": None} for item in proposal["items"]]}
    written_file = os.path.join(args.state, "written", code + ".json")
    if not holds(claim):
        raise Refused("this run's claim on the request has been taken by another run, so it sends nothing")
    saved["state"] = "writing"
    save_json(preview_file, saved)
    save_json(written_file, result)
    say("Confirmed at %s. The writes below are made by this same run of the command." % stamp(confirmed))

    base = [(item["id"], item["text"], item["ticked"]) for item in read["target"]["items"]]
    added = []                                # (item id, text, False) for each item this run has added, in the order added
    order = list(reversed(to_add)) if position == "top" else to_add          # so that, at the top, they end in the order the request gives

    def look(card_too=False):
        """The checklist as Trello has it now. Before a write, the card too: it must still be on the board and in the
        list the preview showed, and not archived. A checklist travels with its card, so a card moved to another
        board would take the write with it."""
        if card_too:
            card = read_card(conn, proposal["card"]["id"])
            if (card["board_id"], card["list_id"], card["closed"]) != (proposal["board_id"], proposal["list_id"], False):
                raise Refused("THE CARD IS NOT WHERE THE PREVIEW FOUND IT: it has been moved to another board or list, or archived, since this run began its checks")
        found = [c for c in read_checklists(conn, proposal["card"]["id"]) if c["id"] == checklist_id]
        if len(found) != 1:
            raise Refused("the checklist is no longer on the card")
        return [(item["id"], item["text"], item["ticked"]) for item in found[0]["items"]]

    def stop(entry, status):
        entry["status"] = status
        save_json(written_file, result)

    current = {}                              # the item a write has been sent for and not yet read back: (entry, the id Trello answered with)
    try:
        for item in order:
            entry = result["items"][item["n"] - 1]
            say("")
            # The last read before this write: the card, and the checklist.
            try:
                now_there = look(card_too=True)
            except Refused as gone:
                stop(entry, "not sent")
                raise Refused("item %d (%s): just before its write: %s. It is not sent%s" % (item["n"], json.dumps(item["text"], ensure_ascii=False), gone, written_so_far(result)))
            if now_there != expected_now(base, added, position):
                stop(entry, "not sent")
                raise Refused("item %d (%s): just before its write, the checklist was not what the preview saw%s. Someone has changed it. It is not sent%s"
                              % (item["n"], json.dumps(item["text"], ensure_ascii=False), " plus what this run has added" if added else "", written_so_far(result)))
            known = set(row[0] for row in now_there)
            entry["status"] = "sending"
            save_json(written_file, result)        # written down BEFORE the request goes
            say("ITEM %d of %d: %s" % (item["n"], len(proposal["items"]), json.dumps(item["text"], ensure_ascii=False)))
            answered, body = None, {}
            current.update(entry=entry, answered_id=None)
            try:
                answered, body = conn.post_item(checklist_id, item["text"], position)
            except (OSError, TimeoutError) as err:
                say("  The write was sent and NO ANSWER came back (%s). It was not sent again. Reading the card to see:" % type(getattr(err, "reason", err)).__name__)
            accepted = answered == 200
            answered_id = body.get("id") if accepted and isinstance(body, dict) and isinstance(body.get("id"), str) and TRELLO_ID.fullmatch(body["id"]) else None
            current["answered_id"] = answered_id
            if answered_id:
                say("  Trello answered 200, and gave the new item the id %s." % answered_id)
            after = look()
            new = [row for row in after if row[0] not in known]
            for _ in range(READ_AGAIN):
                if not accepted or new:
                    break
                say("  Trello accepted the write and the card does not show the item yet. Reading it again in %d seconds. The write is not sent again." % PAUSE_SECONDS)
                pause()
                after = look()
                new = [row for row in after if row[0] not in known]
            if answered is not None and not accepted:
                current.clear()
                if answered in REFUSALS and not new:
                    stop(entry, "Trello refused it (%d) and nothing was written" % answered)
                    raise NotWritten("item %d: Trello answered %d to the write, and read back afterwards the checklist has no new item, so it was not added. "
                                     "What Trello said in refusing is not repeated here%s" % (item["n"], answered, written_so_far(result)))
                stop(entry, "sent, and Trello answered %d" % answered)
                raise NeedsLooking("item %d: Trello answered %d to the write. Read back afterwards, the checklist has %s. IT IS NOT KNOWN whether this "
                                   "run added one. Look at the card%s" % (item["n"], answered, plural(len(new), "new item"), written_so_far(result)))
            if len(new) != 1 or (answered_id and new[0][0] != answered_id):
                entry["item_id"] = answered_id
                stop(entry, "sent%s, and read back as %d new item%s%s" % (", and Trello gave it the id %s" % answered_id if answered_id else "", len(new), "" if len(new) == 1 else "s",
                                                                          ", which has another id" if len(new) == 1 else ""))
                current.clear()
                raise NeedsLooking("item %d: the write was sent%s, and read back afterwards the checklist has %s%s. One was wanted, and it should be the one Trello answered with. %s%s"
                                   % (item["n"], " and Trello accepted it%s" % (", giving the new item the id %s" % answered_id if answered_id else "") if accepted else " and no answer came",
                                      plural(len(new), "new item"), " (item id %s)" % ", ".join(row[0] for row in new) if new else "",
                                      "IT IS NOT KNOWN whether the item will still arrive. Preview again in a minute: an item that is there will be found" if not new
                                      else "Someone else may have added an item at the same moment. Look at the card", written_so_far(result)))
            mine = new                               # the one new item, whatever its text: its text is compared below, not assumed
            item_id = mine[0][0]
            entry.update({"status": "written", "item_id": item_id, "written_at": stamp(now_utc())})
            save_json(written_file, result)        # kept at once, so that the new item's id is not lost
            current.clear()
            added.append((item_id, item["text"], False))
            say("  WRITTEN to Trello: checklist item id %s.%s" % (item_id, "" if accepted else " No answer came to the write; the item was found by reading the card."))
            say("  Read back from Trello after the write, from the card's checklist %s:" % quoted(proposal["checklist"]["name"]))
            same_text = sum(1 for row in after if tidy(row[1]) == tidy(item["text"]))
            at_end = bool(after) and (after[0] if position == "top" else after[-1])[0] == item_id
            checks = [("the text of item id %s is exactly the text previewed, %s" % (item_id, json.dumps(item["text"], ensure_ascii=False)), mine[0][1] == item["text"]),
                      ("it is unchecked", mine[0][2] is False),
                      ("it is at the %s of the checklist, place %d of %d" % (position, 1 if position == "top" else len(after), len(after)), at_end),
                      ("the checklist is what the preview saw, plus what this run has added, and nothing else", after == expected_now(base, added, position)),
                      ("items in the checklist with this text, tidied: %d. One is wanted" % same_text, same_text == 1)]
            for what, ok in checks:
                say("    %s: %s" % (what, "yes" if ok else "NO"))
            entry["read_back"] = [[what, ok] for what, ok in checks]
            save_json(written_file, result)
            if not all(ok for _, ok in checks):
                raise NeedsLooking("item %d was added as checklist item id %s, and it does not read back as asked. See the lines marked NO%s"
                                   % (item["n"], item_id, written_so_far(result)))
        # After the last write: is the card still where the preview found it?
        card = read_card(conn, proposal["card"]["id"])
        if (card["board_id"], card["list_id"], card["closed"]) != (proposal["board_id"], proposal["list_id"], False):
            raise NeedsLooking("every item was added, and the card is NOT where the preview found it now: it was moved to another board or list, or archived, while this run was writing. "
                               "An item may have been added after it left the sandbox board%s" % written_so_far(result))
    except (Refused, NeedsLooking, KeyboardInterrupt, Exception) as stopped:
        if current.get("entry") is not None:        # a write was sent and the run stopped before it was read back
            current["entry"].update(status="sent%s, and NOT READ BACK" % (", and Trello accepted it and gave it the id %s" % current["answered_id"] if current["answered_id"] else ""),
                                    item_id=current["answered_id"])
        saved["state"] = "stopped part way"
        try:
            save_json(written_file, result)
            save_json(preview_file, saved)
        except OSError:
            pass
        if conn.posted() and any(e["status"] != "not sent" and e["status"] != "already there" for e in result["items"]):
            say("")
            finish(args, result)                     # what was and was not added is recorded, whatever stopped the run
            if any(e["status"] == "written" for e in result["items"]) and isinstance(stopped, NotWritten):
                raise NeedsLooking("%s" % stopped)   # an earlier item of this run IS on the card, so this is not "nothing written"
            if isinstance(stopped, Refused) and not isinstance(stopped, NotWritten):
                raise NeedsLooking("a write was sent, and a step after it could not be done: %s%s" % (stopped, "" if "Added in this run" in str(stopped) else written_so_far(result)))
        raise

    saved["state"] = "written"
    save_json(preview_file, saved)
    say("")
    finish(args, result)
    say("")
    requests_line(conn)
    say("")
    say("ALL DONE: %s added, %d already there. Each item added reads back as asked." % (plural(len(to_add), "item"), len(proposal["items"]) - len(to_add)))
    return 0


def written_so_far(result):
    done = ["item %d (item id %s)" % (e["n"], e["item_id"]) for e in result["items"] if e["status"] == "written"]
    left = ["item %d" % e["n"] for e in result["items"] if e["status"] == "not sent"]
    unsure = ["item %d" % e["n"] for e in result["items"] if e["status"].startswith(("sent", "sending"))]
    return ". Added in this run before it stopped: %s. Not sent: %s%s" % (", ".join(done) or "none", ", ".join(left) or "none", ". SENT, AND NOT KNOWN: %s" % ", ".join(unsure) if unsure else "")


def result_lines(result):
    lines = ["Board id: %s, on the sandbox allowlist" % result["board_id"],
             "List id: %s" % result["list_id"],
             "Card id: %s (short link %s)" % (result["card"]["id"], result["card"]["short"]),
             "Checklist: %s, checklist id %s" % (quoted(result["checklist"]["name"]), result["checklist"]["id"]),
             "Request: %s (file sha256 %s)" % (result["source"], result["source_sha"]),
             "Confirmed by: %s, at %s" % (result["confirmed_by"], result["confirmed_at"]),
             "Preview: fingerprint %s, made %s" % (result["fingerprint"][:12], result["preview_made_at"])]
    for entry in result["items"]:
        back = entry["read_back"]
        if entry["status"] == "already there":
            lines += ["Item %d. Text: %s" % (entry["n"], json.dumps(entry["text"], ensure_ascii=False)),
                      "Item %d. NOT CREATED BY THIS RUN: it was already there, as checklist item id %s. Nothing was sent for it, and there is nothing of this run's to reverse" % (entry["n"], entry["item_id"])]
            continue
        lines += ["Item %d. Text: %s" % (entry["n"], json.dumps(entry["text"], ensure_ascii=False)),
                  "Item %d. Identifier of what was created: Trello checklist item id %s. Status: %s" % (entry["n"], entry["item_id"] or "none", entry["status"]),
                  "Item %d. Position asked: %s" % (entry["n"], result["position"]),
                  "Item %d. Written at: %s" % (entry["n"], entry["written_at"] or "not written by this run"),
                  "Item %d. Read back from the card after the write: %s" % (entry["n"], "as asked: the same text, unchecked, in that checklist, at that position, once" if back and all(ok for _, ok in back)
                                                                           else ("not read back by this run" if not back else "NOT as asked. See the run's output")),
                  "Item %d. To reverse: delete checklist item id %s on the card in Trello, by hand. This workflow does not remove items" % (entry["n"], entry["item_id"] or "none")]
    return lines


def finish(args, result):
    lines = result_lines(result)
    say("RESULT RECORD")
    for line in lines:
        say("  " + line)
    if getattr(args, "result", None):
        PENDING["result"] = (args.result, "\n".join(["# Result record: items added to a Trello checklist", ""] + ["- " + line for line in lines]) + "\n")
        say("")
        say("The result record is to be saved as Markdown where --result said, once this output has been searched for credentials.")


OWN_FILES = {      # how each kind of file this tool saves begins. A file that is there and begins otherwise is not written over
    "log": re.compile(rb"(PREVIEW\. Nothing has been written\.|NOTHING TO ADD\. Nothing has been written\.|CONFIRMATION for preview [0-9a-f]{12}, given by: |"
                      rb"CHECKLIST CHECK for the write of preview |TEST CLOCK: pretending it is |\nREFUSED: |\nA PERSON NEEDS TO LOOK: )"),
    "result": re.compile(rb"# Result record: items added to a Trello checklist\n"),
}


def same_file(a, b):
    try:
        if os.path.exists(a) and os.path.exists(b):
            return os.path.samefile(a, b)
    except OSError:
        pass
    return os.path.realpath(a).casefold() == os.path.realpath(b).casefold()


def check_places(args):
    """Before anything is asked of Trello: every place this run was told to save a file is one it may write. A place is
    refused if its folder is not there, if it is a link, a folder or a file with a second name, if it is inside the
    state folder, if it is the request or the allowlist, if two of them are one file, or if a file is already there
    that does not begin as this tool's own file of that kind begins."""
    places = [(kind, getattr(args, option, None), "--" + option) for kind, option in (("log", "log"), ("result", "result"), ("rules", "out")) if getattr(args, option, None)]
    inputs = [path for path in (getattr(args, "request", None), getattr(args, "allowlist", None)) if path]
    state = os.path.realpath(args.state) if getattr(args, "state", None) else None
    for number, (kind, path, option) in enumerate(places):
        full = os.path.realpath(path)
        problem = None
        if "\x00" in path:
            raise Refused("%s names a place this tool will not write: it is not a path. Nothing was asked of Trello" % option)
        if not os.path.isdir(os.path.dirname(os.path.abspath(path))):
            problem = "its folder is not there"
        elif os.path.islink(path) or os.path.isdir(path) or (os.path.exists(path) and (not os.path.isfile(path) or os.stat(path).st_nlink > 1)):
            problem = "it is a link, a folder, or a file with a second name"
        elif state and (full.casefold() == state.casefold() or full.casefold().startswith(state.casefold() + os.sep)):
            problem = "it is inside the state folder"
        elif any(same_file(path, other) for other in inputs) or any(same_file(path, other) for _, other, _ in places[:number]):
            problem = "it is the request, the allowlist, or another file this run saves"
        elif os.path.exists(path):
            with open(path, "rb") as f:
                if not OWN_FILES[kind].match(f.read(200)):
                    problem = "a file is already there, and it does not begin as this tool's own file of that kind begins"
        if problem:
            raise Refused("%s names a place this tool will not write: %s. Nothing was asked of Trello" % (option, problem))


def write_whole(path, text):
    handle, tmp = tempfile.mkstemp(prefix=".checklist-", suffix=".tmp", dir=os.path.dirname(os.path.abspath(path)))      # a new file of this run's own, never one that was waiting there
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def write_pending():
    """Saves the result record or the rules. Called only after the output has been searched for credentials."""
    for which in list(PENDING):
        path, text = PENDING.pop(which)
        write_whole(path, text)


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


# ---------------------------------------------------------------- check


def cmd_check(args, conn):
    code = (args.fingerprint or "").strip().lower()
    if len(code) != 12 or any(ch not in "0123456789abcdef" for ch in code):
        raise Refused("a fingerprint is 12 characters, each 0 to 9 or a to f")
    try:
        with open(os.path.join(args.state, "written", code + ".json"), encoding="utf-8") as f:
            result = json.load(f)
        if not good_record(result) or not all(e.get("item_id") is None or (isinstance(e["item_id"], str) and TRELLO_ID.fullmatch(e["item_id"])) for e in result["items"]):
            raise ValueError("not a record of a write")
        entries, checklist_id, position = result["items"], result["checklist"]["id"], result["position"]
    except FileNotFoundError:
        raise Refused("there is no record of a write for the fingerprint %s" % code)
    except (OSError, ValueError, KeyError, TypeError):
        raise Refused("the record of the write %s cannot be read" % code)
    say("CHECKLIST CHECK for the write of preview %s. Nothing is written by this command." % code)
    say("")
    say("Card:       card id %s (short link %s), on board id %s." % (result["card"]["id"], result["card"]["short"], result["board_id"]))
    say("Checklist:  %s (checklist id %s)." % (quoted(result["checklist"]["name"]), checklist_id))
    found = [c for c in read_checklists(conn, result["card"]["id"]) if c["id"] == checklist_id]
    rows = found[0]["items"] if len(found) == 1 else []
    good = len(found) == 1
    if not good:
        say("  THE CHECKLIST IS NOT ON THE CARD.")
    for entry in entries:
        say("")
        say("ITEM %d: %s" % (entry["n"], json.dumps(entry["text"], ensure_ascii=False)))
        if not entry["item_id"]:
            say("  No item id is recorded for it (%s), so there is nothing to read back." % entry["status"])
            good = False
            continue
        if entry["status"] == "already there":
            there = any(row["id"] == entry["item_id"] and tidy(row["text"]) == tidy(entry["text"]) for row in rows)
            say("  It was already there and this run did not add it. The checklist still holds it as item id %s, with the same words: %s" % (entry["item_id"], "yes" if there else "NO"))
            good = good and there
            continue
        held = [(place, row) for place, row in enumerate(rows, 1) if row["id"] == entry["item_id"]]
        same = sum(1 for row in rows if tidy(row["text"]) == tidy(entry["text"]))
        checks = [("the checklist holds item id %s" % entry["item_id"], len(held) == 1),
                  ("its text is exactly the text asked for", bool(held) and held[0][1]["text"] == entry["text"]),
                  ("it is %s" % ("unchecked" if not held or not held[0][1]["ticked"] else "TICKED now"), bool(held) and not held[0][1]["ticked"]),
                  ("items in the checklist with this text, tidied: %d. One is wanted" % same, same == 1)]
        if held:
            say("  It is at place %d of %d. It was added at the %s; items added or moved since would change its place." % (held[0][0], len(rows), position))
        for what, ok in checks:
            say("  %s: %s" % (what, "yes" if ok else "NO"))
            good = good and ok
    say("")
    requests_line(conn)
    say("")
    say("FOUND: every item this run added is there, with the text asked for, unchecked, once." if good else "NOT AS ASKED: see the lines marked NO above. The checklist may have been changed since.")
    return 0 if good else 1


# ---------------------------------------------------------------- running


def whole_number(text):
    if not text.isascii() or not text.isdigit() or len(text) > 6:
        raise argparse.ArgumentTypeError("must be a whole number, 0 or more")
    return int(text)


def refused(refusal):
    say("")
    say("REFUSED: %s." % refusal)
    for line in getattr(refusal, "theirs", ()):
        say(line, NOT_SAVED % len(line))
    say("Nothing has been written.")
    return 1


def run(args, conn):
    """One command, start to finish. Returns the exit code; what it said is in LINES."""
    try:
        try:
            return {"preview": cmd_preview, "confirm": cmd_confirm, "check": cmd_check}[args.command](args, conn)
        except NotWritten as refusal:
            say("")
            say("REFUSED: %s." % refusal)
            return 1
        except Refused as refusal:
            if conn.posted():
                raise NeedsLooking("a write was sent, and a step after it could not be done: %s" % refusal)
            PENDING.clear()
            return refused(refusal)
        except NeedsLooking:
            raise
        except KeyboardInterrupt:
            if conn.posted():
                raise NeedsLooking("a write was sent, and the run was then interrupted. An item may have been added")
            PENDING.clear()
            return refused("the run was interrupted before anything was sent")
        except Exception as failure:  # nothing may hide what was already sent
            if conn.posted():
                raise NeedsLooking("a write was sent, and the program then failed (%s). An item may have been added" % type(failure).__name__)
            PENDING.clear()
            return refused("the program failed before anything was sent (%s)" % type(failure).__name__)
    except NeedsLooking as problem:
        say("")
        say("A PERSON NEEDS TO LOOK: %s." % problem)
        if args.command == "confirm":
            say("Do not confirm again with this fingerprint. Preview again: it reads the live checklist and finds what is there.")
        return 2


def person_present(stream):
    """True if the run was started from a terminal. It keeps out a program that has none. It does not prove who typed."""
    try:
        return bool(stream.isatty())
    except (AttributeError, ValueError):
        return False


def main(argv=None):
    parser = argparse.ArgumentParser(description="Look at a card's live checklist, preview the items to add, confirm, and read the card back.")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("preview", "confirm", "check"):
        sub = commands.add_parser(command)
        sub.add_argument("--source", choices=("live", "fake"), required=True)
        sub.add_argument("--state", required=True, help="the folder where previews and write records are kept")
        sub.add_argument("--log", help="also save the output here, with other people's text left out")
        if command in ("preview", "confirm"):
            sub.add_argument("--request", required=True, help="the request file")
            sub.add_argument("--allowlist", required=True, help="the sandbox allowlist")
        if command in ("confirm", "check"):
            sub.add_argument("--fingerprint")
        if command == "confirm":
            sub.add_argument("--confirmed-by")
            sub.add_argument("--result", help="save the result record here, as Markdown")
            sub.add_argument("--pretend-minutes-later", type=whole_number, default=0, metavar="N", help="tests only")
    args = parser.parse_args(argv)
    del LINES[:]
    PENDING.clear()
    writes = args.command == "confirm"       # the one command that is given a way to write, whatever the source
    secrets, conn, fake, fake_path = [], None, None, os.path.join(args.state, "fake-trello.json")
    try:
        try:
            check_places(args)
        except (OSError, ValueError):
            raise Refused("a place given for a file cannot be used: it names a file that cannot be read, or is not a path. Nothing was asked of Trello")
        if args.source == "fake":
            import fake_trello
            fake = fake_trello.FakeTrello.open(fake_path)
            conn = Connection(fake.get, fake.post if writes else None, fake_trello.TOKEN_PATH)
        else:
            if writes and not person_present(sys.stdin):
                raise Refused("a real write is confirmed by a person at a terminal, and this run was not started from one")
            conn, secrets = make_live(writes)
        code = run(args, conn)
    except Refused as refusal:
        PENDING.clear()
        if "names a place this tool will not write" in str(refusal) or "a place given for a file cannot be used" in str(refusal):
            args.log = None                 # the refusal is not saved where the run was refused for
        code = refused(refusal)
    if fake is not None:
        fake.save(fake_path)
    text = "\n".join(shown for shown, _ in LINES)
    kept = "\n".join(saved for _, saved in LINES)
    if any(secret and secret in text + "".join(pending[1] for pending in PENDING.values()) for secret in secrets):
        wrote = bool(conn) and conn.posted()
        show("STOPPED: a credential was found in the output, so the output was not shown or saved.%s"
             % (" A WRITE WAS SENT TO TRELLO in this run. Preview again before doing anything else: it reads the live checklist." if wrote else ""))
        return 2 if wrote else 1
    notes = []
    try:
        write_pending()
    except (OSError, ValueError):
        notes.append("\nA FILE COULD NOT BE SAVED where --result said. What the output above says stands.")
    if secrets:
        notes.append("\nThe output above was searched for the API key and the token: neither found.")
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
