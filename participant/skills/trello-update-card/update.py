#!/usr/bin/env python3
"""Changes a small, fixed set of fields on ONE Trello card, after a preview that shows the old and the new value of
each, and a confirmation tied to that exact preview. Then reads the card back.

    update.py preview --source live|fake --request REQUEST.json --allowlist FILE --state DIR
    update.py confirm --source live|fake --request REQUEST.json --allowlist FILE --state DIR \
                      --fingerprint CODE --confirmed-by NAME

THE FIVE FIELDS THIS WORKFLOW MAY CHANGE, and nothing else:
    name          the card's title: 1 to 200 characters, one line, plain printable text
    description   up to 2000 characters. Lines may be broken. Empty text clears it
    due           an exact date and time in UTC, such as "2026-12-15T17:00:00Z", or "none" to clear it. A date before
                  2020, or more than five years from now, is refused as a likely slip
    labels        added or removed BY NAME. A label must already be on the board. This tool never makes a label
    members       added or removed BY USERNAME. A person must already be on the board's own list of members. This
                  tool never invites anyone

A REQUEST names one card and what to change:

    {"card": "fakeC001", "set": {"name": "...", "description": "...", "due": "2026-12-15T17:00:00Z"},
     "add_labels": ["bug"], "remove_labels": [], "add_members": [], "remove_members": []}

"card" is the card's id or its short link. Every other part may be left out, and at least one change must be asked.
ANYTHING ELSE IS REFUSED, and the refusal names it: the list, the position, archiving, the cover, checklists,
attachments, custom fields, the "due complete" tick, a start date. ONE REQUEST CHANGES ONE CARD.

A CHANGE THAT IS ALREADY SO. If the card already has every value asked for, nothing is offered: NOTHING TO CHANGE.
If it has some of them, the request is refused and says which, so that a person takes them out and looks again.

preview   reads the card and shows, for each field, the OLD value Trello has and the NEW value asked for. It writes
          nothing. It issues a fingerprint of exactly what it showed, good for 15 minutes.

confirm   makes the changes of one preview, named by its fingerprint, and only if all of this holds at that moment:
            a fingerprint and the confirming person's name are given;
            the saved preview is unaltered and at most 15 minutes old;
            the request is the file the preview showed, and the card's board is on the sandbox allowlist;
            EACH FIELD TO BE CHANGED STILL HAS THE OLD VALUE THE PREVIEW SHOWED. This is read twice: when the request
            is worked out again, and once more just before the first write. A field somebody changed since the
            preview stops the run, and it says what the preview saw and what is there now;
            the card is still on the same board, in the same list, and is not archived;
            this state folder's records do not show 3 confirmations written in the last 10 minutes.
          A change to a field this request does NOT touch does not stop it: somebody else's edit of the description
          does not block a new due date.
          Then it sends: the name, the description and the due date together, in one request; each label and each
          member in a request of its own, because that is how Trello takes them. Before each request after the
          first, the card is read once more: if it has been moved or archived, or that label or member is no longer
          as the preview showed, that request and the rest are not sent. If a request is refused or gets no answer,
          nothing more is sent. Either way the card is read back, and the output says exactly which changes are on
          the card and which are not.
          A fingerprint that has already been written is not written again: the card is read, and the output says
          whether it still has the values.

What this cannot do. TRELLO HAS NO "CHANGE ONLY IF IT IS STILL THE OLD VALUE" CONDITION. Between a read and the
write that follows it there is a moment in which someone else could change the field, and this write would then
replace what they wrote. It is as long as one request to Trello takes: usually a fraction of a second, and at most
the 30 seconds this tool waits for an answer. The read-back shows what the card holds afterwards, not whose change
was lost. "STILL HAS THE OLD VALUE" MEANS THAT AND NO MORE: a field changed and changed back, a card moved and moved
back, or archived and brought back, since the preview, is not noticed. A text shown on screen is cut at 200
characters a line and 40 lines, and says how much is not shown; its length and code are of the whole text. The code
is a plain checksum: someone who can guess a title can check the guess against a saved code.
The old value of every field is kept in the state folder's record of the write, so that a person can put it back.
A due date is compared to the second. Whether a card's due date is ticked as complete is not looked at.
WHAT IS NOT ENFORCED. Anyone who can write in the state folder can make, re-open or re-date a saved preview: the
fingerprint is a checksum, not a secret. That a PERSON read the preview is a rule for whoever runs this. The
confirmer's name is words given to the tool. The allowlist is the file named on the command line. The limit of 3
writes in 10 minutes counts this state folder's own records.

Other people's text (the board's name, the list's name, the card's old title and description, usernames) is shown on
screen so that a person can check it. It is NOT saved in the files --log and --result name: there a text is given as
its length and a short code worked out from it, and an account as "not saved". The new name comes from the request,
which the person running this wrote, and is saved. A new description is shown in full and saved as a code. THE STATE
FOLDER holds all of it in full: the old and new values, and account ids. Keep it out of anything shared.

--pretend-minutes-later N (confirm) is for tests: it moves "now" forward. It can only make a preview older.
--log FILE saves the output with other people's text left out. A name ending in .txt.
--result FILE saves the result record as Markdown. A name ending in .md.

For a live run the connection comes from the environment variables TRELLO_API_KEY and TRELLO_API_TOKEN. Neither is
stored. They are sent in a header, never in an address. The token's own record is read from an address that holds
the token; that address is never shown or saved. The output is searched for the key and the token before it is shown.

Exit codes: 0 done, nothing to change, or already written and still so; 1 refused or not found, nothing written by
this run; 2 a person needs to look (a write was sent and the card does not read back as asked, or only part was
written). A command line this tool cannot read also ends with 2, from the argument parser, with nothing sent.
"""
import argparse
import datetime
import hashlib
import http.client
import json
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
MAX_JSON = 256 * 1024     # a request or an allowlist larger than this is not read
MAX_NAME = 40              # a label's name, a confirmer
MAX_TITLE = 200
MAX_DESC = 2000
MAX_EACH = 10              # how many labels, or members, one request may add or remove
BURST = 3                  # this many confirmations written from one state folder ...
BURST_MINUTES = 10         # ... within this many minutes, and the next is refused
READ_LIMIT = 1000          # how many of a board's cards, labels or members are read
EARLIEST_YEAR = 2020
YEARS_AHEAD = 5
REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,60}")
TRELLO_ID = re.compile(r"[0-9a-f]{24}")
CARD_REF = re.compile(r"[0-9a-f]{24}|[A-Za-z0-9]{8}")
TIME_FORMAT = "%Y-%m-%d %H:%M:%S UTC"
SHOWN_FOR_IT = "/tokens/[the token]"
REFUSALS = (400, 401, 403, 404)   # answers that mean Trello did not take the write. Any other failure is not taken to mean that
UNSEEN = re.compile("[\\x00-\\x1f\\x7f-\\xa0\\u00ad\\u034f\\u061c\\u115f\\u1160\\u2000-\\u200f\\u2028\\u2029\\u202a-\\u202e\\u205f-\\u2069\\u2800\\u3000\\u3164\\ufeff\\ud800-\\udfff\\U000e0000-\\U000e007f]")
MARKUP = re.compile(r"[|`<>\[\]]")       # characters that mean something to a Markdown page. Shown as a question mark
NOT_SAVED = "[shown on screen and not saved: %d characters]"

READ_AGAIN = 3       # how many times the card is read again after a write that Trello accepted, if it does not show the move yet
PAUSE_SECONDS = 2

LINES = []      # each is (what is shown on screen, what is saved)
PENDING = {}    # files written by main() only after the output has been searched for credentials
SET_FIELDS = ("name", "description", "due")
LISTS = ("add_labels", "remove_labels", "add_members", "remove_members")
USERNAME = re.compile(r"[a-z0-9_]{3,100}")
DUE_ASKED = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
DUE_GIVEN = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})(\.[0-9]{1,6})?Z")
NOT_SUPPORTED = {"idList": "the card's list", "list": "the card's list", "pos": "the card's position", "position": "the card's position", "closed": "archiving", "archived": "archiving",
                 "dueComplete": "the \"due complete\" tick", "due_complete": "the \"due complete\" tick", "start": "a start date", "cover": "the cover", "idBoard": "the card's board", "board": "the card's board",
                 "checklists": "checklists", "attachments": "attachments", "customFields": "custom fields", "custom_fields": "custom fields", "idLabels": "labels by id (labels are added or removed by name)",
                 "idMembers": "members by id (members are added or removed by username)", "labels": "labels as a whole set (use add_labels and remove_labels)",
                 "members": "members as a whole set (use add_members and remove_members)", "desc": "the description under Trello's own name for it (write \"description\")", "subscribed": "watching the card",
                 "comment": "a comment", "comments": "comments"}
AN_ACCOUNT = "[an account: shown on screen and not saved]"
SKIP = object()            # as the saved form of a line: the line is shown on screen and left out of what is saved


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
    """The form in which two names or two titles are compared. Look-alike forms of a character are made one (Unicode
    NFKC, before and after capitals are folded away); capitals are ignored; characters that cannot be seen are dropped;
    curly quotes and apostrophes are made straight and every kind of dash a hyphen; line breaks and runs of spaces are
    made one space, and spaces at the ends removed."""
    folded = unicodedata.normalize("NFKC", unicodedata.normalize("NFKC", text).casefold())
    return " ".join("".join(ch for ch in folded if not unseen(ch) or ch.isspace()).translate(FOLDED).split())


def clean_line(text, limit):
    """Other people's text made safe to show on one line of a terminal. A character that cannot be seen is shown as a
    question mark, so that a person can see that something is there."""
    if not isinstance(text, str):
        return "(Trello gave no text)"
    return " ".join("".join("?" if unseen(ch) and not ch.isspace() else ch for ch in text).split())[:limit]


def good_name(text):
    """A stage's name, or a person's role: 1 to 40 characters on one line, plain, with nothing unseen, no character
    that means something to a Markdown page, and no @."""
    return (isinstance(text, str) and 1 <= len(text) <= MAX_NAME and text == text.strip() and "@" not in text and "\n" not in text
            and not any(unseen(ch) for ch in text) and not MARKUP.search(text))



def coded(text):
    """How a text is named where it is not saved: its length, and a short code worked out from it."""
    return "%d characters, code %s" % (len(text), sha_of(text)[:12])


def theirs(text, whose="other people's text"):
    return "[%s, shown on screen and not saved: %s]" % (whose, coded(text))


def plain_text(text, most, lines):
    """Whether a text can be sent: a string of at most `most` characters with nothing in it that cannot be seen (a line
    break is allowed where `lines` is true)."""
    return isinstance(text, str) and len(text) <= most and not any(unseen(ch) and not (lines and ch == "\n") for ch in text)


# ---------------------------------------------------------------- the connection


def write_shape(method, path, body):
    """Whether a write is one of the five this workflow sends, and nothing else."""
    if not isinstance(path, str) or not isinstance(method, str):
        return False
    if method == "PUT" and re.fullmatch(r"/cards/[0-9a-f]{24}", path):
        return (isinstance(body, dict) and bool(body) and set(body) <= {"name", "desc", "due"} and all(isinstance(body[k], str) for k in ("name", "desc") if k in body)
                and ("due" not in body or body["due"] is None or (isinstance(body["due"], str) and DUE_GIVEN.fullmatch(body["due"]) is not None)))
    if method == "POST" and re.fullmatch(r"/cards/[0-9a-f]{24}/(idLabels|idMembers)", path):
        return isinstance(body, dict) and set(body) == {"value"} and isinstance(body["value"], str) and TRELLO_ID.fullmatch(body["value"]) is not None
    if method == "DELETE" and re.fullmatch(r"/cards/[0-9a-f]{24}/(idLabels|idMembers)/[0-9a-f]{24}", path):
        return body is None
    return False


def shown_path(path):
    """A path as it is saved: an account's id in it is left out."""
    return re.sub(r"(/idMembers/)[0-9a-f]{24}", r"\1[an account's id]", path)


class Connection:
    """Every request goes through here and is written down. Only `confirm` is given a way to write."""

    def __init__(self, get, write, token_path):
        self._get, self._write, self._token_path = get, write, token_path
        self.sent = []

    def wrote(self):
        return any(method != "GET" for method, _ in self.sent)

    def get(self, path, params=None):
        self.sent.append(("GET", SHOWN_FOR_IT if path == self._token_path else path))
        try:
            status, _, body = self._get(path, params)
        except (OSError, TimeoutError) as err:
            reason = "could not reach Trello (%s)" % type(getattr(err, "reason", err)).__name__
            if self.wrote():
                raise NeedsLooking("after a write was sent, a read failed: %s" % reason)
            raise Refused(reason)
        return status, body

    def token(self):
        """The token's own record. The path holds the token, so it is never written down."""
        return self.get(self._token_path, {"fields": "permissions,dateExpires,idMember"})

    def write(self, method, path, body):
        """One of the five writes. Returns Trello's status. Raises OSError or TimeoutError if no answer came."""
        if self._write is None:
            raise Refused("this command has no way to write")
        if not write_shape(method, path, body):
            raise Refused("the only writes this workflow sends are a card's name, description and due date, and one label or one member added to or taken off a card")
        self.sent.append((method, path))
        status, _, _ = self._write(method, path, body)
        return status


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

    def write(method, path, body):
        if not write_shape(method, path, body):          # checked here too, at the last point before the network
            raise Refused("the only writes this workflow sends are a card's name, description and due date, and one label or one member added to or taken off a card")
        return send(method, path, None, body)

    return Connection(get, write if may_write else None, "/tokens/%s" % token), [key, token]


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
    return hashlib.sha256(text.encode("utf-8", "backslashreplace")).hexdigest()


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


def due_asked(text):
    """A due date from a request, as the moment it names, or None for "none". Raises Refused for anything else."""
    if text == "none":
        return None
    if not isinstance(text, str) or not DUE_ASKED.fullmatch(text):
        raise Refused("'due' is \"none\", or an exact date and time in UTC written as 2026-12-15T17:00:00Z. Nothing looser is read, so that no date is guessed")
    try:
        moment = datetime.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise Refused("'due' is not a date that exists")
    latest = now_utc().year + YEARS_AHEAD
    if moment.year < EARLIEST_YEAR or moment.year > latest:
        raise Refused("'due' is in the year %d. A due date before %d or after %d is refused as a likely slip" % (moment.year, EARLIEST_YEAR, latest))
    return text


def read_request(path):
    name = os.path.basename(path)
    if not name.endswith(".json") or not REF.fullmatch(name[:-5]):
        raise Refused("a request is a file whose name is letters, digits and dashes, ending in .json")
    data = read_json(path, "request")
    if isinstance(data, list) or (isinstance(data, dict) and ("cards" in data or isinstance(data.get("card"), list))):
        raise Refused("ONE REQUEST CHANGES ONE CARD. This request gives a list. A bulk change is a decision for a person, not a loop: this workflow has no way to do one")
    if not isinstance(data, dict) or "card" not in data:
        raise Refused("the request must name one card, as 'card'")
    for key in data:
        if key not in ("card", "set") + LISTS:
            raise Refused("UNSUPPORTED: the request has %s%s. This workflow changes a card's name, description, due date, labels and members, and nothing else"
                          % (json.dumps(str(key))[:60], ", which would change %s" % NOT_SUPPORTED[key] if key in NOT_SUPPORTED else ""))
    if not isinstance(data["card"], str) or not CARD_REF.fullmatch(data["card"]):
        raise Refused("'card' is the card's id (24 characters) or its short link (8 characters). A title is not accepted")
    asked = data.get("set", {})
    if not isinstance(asked, dict):
        raise Refused("'set' holds the fields to set: any of name, description and due")
    for key in asked:
        if key not in SET_FIELDS:
            raise Refused("UNSUPPORTED FIELD: 'set' names %s%s. The fields this workflow sets are name, description and due. Labels and members are added or removed, in parts of their own"
                          % (json.dumps(str(key))[:60], ", which would change %s" % NOT_SUPPORTED[key] if key in NOT_SUPPORTED else ""))
    wanted = {}
    if "name" in asked:
        text = asked["name"]
        if not plain_text(text, MAX_TITLE, False) or not text or text != text.strip() or MARKUP.search(text):
            raise Refused("'name' is 1 to %d characters on one line, with no space at either end, nothing that cannot be seen, and none of | ` < > [ ]" % MAX_TITLE)
        wanted["name"] = text
    if "description" in asked:
        text = asked["description"]
        if not plain_text(text, MAX_DESC, True):
            raise Refused("'description' is text of at most %d characters, with nothing in it that cannot be seen. Empty text clears the description" % MAX_DESC)
        wanted["description"] = text
    if "due" in asked:
        wanted["due"] = due_asked(asked["due"])
    lists = {}
    for key in LISTS:
        rows = data.get(key, [])
        labels = key.endswith("labels")
        if not isinstance(rows, list) or len(rows) > MAX_EACH or not all(isinstance(row, str) and (good_name(row) if labels else USERNAME.fullmatch(row)) for row in rows):
            raise Refused("'%s' is a list of at most %d %s" % (key, MAX_EACH, "label names, each 1 to %d plain characters" % MAX_NAME if labels else "usernames, each of small letters, digits and underscores"))
        if len(set(rows)) != len(rows):
            raise Refused("'%s' names the same thing twice" % key)
        lists[key] = list(rows)
    for kind in ("labels", "members"):
        both = sorted(set(lists["add_" + kind]) & set(lists["remove_" + kind]))
        if both:
            raise Refused("the request both adds and removes the same %s. It cannot mean both" % kind[:-1])
    if not wanted and not any(lists.values()):
        raise Refused("the request asks for no change. Give at least one of 'set', 'add_labels', 'remove_labels', 'add_members' and 'remove_members'")
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    return dict(lists, name=name[:-5], card=data["card"], set=wanted, source=name, source_sha=sha)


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


def recent_moves(state, now):
    """How many writes this state folder's own records say were SENT in the last BURST_MINUTES: every record of a write,
    whatever became of it, but one that Trello plainly refused. A write whose outcome is not known is counted."""
    folder, count = os.path.join(state, "written"), 0
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return 0
    for name in names:
        try:
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                record = json.load(f)
            refused_plainly = isinstance(record["status"], str) and record["status"].startswith("Trello refused it (")
            when = None if refused_plainly else parse(record["written_at"] or record["confirmed_at"])
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            when = None
        if when is not None and datetime.timedelta(0) <= now - when <= datetime.timedelta(minutes=BURST_MINUTES):
            count += 1
    return count


# ---------------------------------------------------------------- reading Trello


def read_me(conn):
    status, body = conn.get("/members/me", {"fields": "id"})
    if status == 401:
        raise Refused("Trello rejected the key or the token (401). Check TRELLO_API_KEY and TRELLO_API_TOKEN")
    if status != 200 or not isinstance(body, dict) or not isinstance(body.get("id"), str) or not TRELLO_ID.fullmatch(body["id"]):
        raise Refused("Trello did not say which member this token belongs to (status %d)" % status)
    return body["id"]


def due_given(value):
    """A due date as Trello gives it, to the second, in the form a request writes it. None if the card has none."""
    if value is None:
        return None
    found = DUE_GIVEN.fullmatch(value) if isinstance(value, str) else None
    if not found:
        raise Refused("Trello gave the card's due date in a form that could not be read, so it is not known what the old value is. Nothing is assumed")
    return found.group(1) + "Z"


def id_list(value):
    return isinstance(value, list) and all(isinstance(row, str) and TRELLO_ID.fullmatch(row) for row in value) and len(set(value)) == len(value)


def read_card(conn, ref):
    status, body = conn.get("/cards/%s" % ref, {"fields": "name,desc,due,idBoard,idList,closed,shortLink,idLabels,idMembers"})
    if status == 401:
        raise Refused("Trello rejected the key or the token (401), or this token may not see the card")
    if status in (400, 403, 404):
        raise Refused("Trello answered %d for the card %s. It does not exist, or this token's member may not see it" % (status, quoted(ref)))
    ok = (status == 200 and isinstance(body, dict) and all(isinstance(body.get(k), str) and TRELLO_ID.fullmatch(body[k]) for k in ("id", "idBoard", "idList"))
          and isinstance(body.get("shortLink"), str) and re.fullmatch(r"[A-Za-z0-9]{8}", body["shortLink"]) and isinstance(body.get("closed"), bool)
          and isinstance(body.get("name"), str) and isinstance(body.get("desc"), str) and id_list(body.get("idLabels")) and id_list(body.get("idMembers")))
    if not ok or ref not in (body["id"], body["shortLink"]):
        raise Refused("Trello's answer for the card %s could not be used (status %d)" % (quoted(ref), status))
    return {"id": body["id"], "short": body["shortLink"], "board_id": body["idBoard"], "list_id": body["idList"], "closed": body["closed"],
            "name": body["name"], "description": body["desc"], "due": due_given(body.get("due")), "labels": sorted(body["idLabels"]), "members": sorted(body["idMembers"])}


def a_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value == value and abs(value) != float("inf")


def read_board(conn, board_id):
    status, body = conn.get("/boards/%s" % board_id, {"fields": "name,closed"})
    if status != 200 or not isinstance(body, dict) or body.get("id") != board_id or not isinstance(body.get("closed"), bool):
        raise Refused("Trello did not give the card's board (status %d), so nothing is assumed" % status)
    return {"id": board_id, "closed": body["closed"], "name": clean_line(body.get("name"), 80)}


def read_lists(conn, board_id):
    """Every list of the board, ARCHIVED ONES INCLUDED: [{"id", "name", "closed"}], in the board's order."""
    status, body = conn.get("/boards/%s/lists" % board_id, {"filter": "all", "fields": "name,closed,pos"})
    ok = status == 200 and isinstance(body, list) and bool(body) and all(
        isinstance(row, dict) and isinstance(row.get("id"), str) and TRELLO_ID.fullmatch(row["id"]) and isinstance(row.get("name"), str) and isinstance(row.get("closed"), bool) and a_number(row.get("pos"))
        for row in body)
    if not ok or len(set(row["id"] for row in body)) != len(body):
        raise Refused("Trello did not give the board's lists (status %d), so it is not known which lists exist or are archived. Nothing is assumed" % status)
    return [{"id": row["id"], "name": row["name"], "closed": row["closed"]} for row in sorted(body, key=lambda row: (row["pos"], row["id"]))]


def read_role(conn, board_id, me):
    """What the token's member is on the board: "admin", "normal", "observer", or "not an active member"."""
    status, body = conn.get("/boards/%s/memberships" % board_id, {"filter": "all"})
    if status != 200 or not isinstance(body, list) or not all(isinstance(row, dict) for row in body):
        raise Refused("Trello did not give the board's memberships (status %d), so it is not known whether this member may change a card. Nothing is assumed" % status)
    mine = [row for row in body if row.get("idMember") == me]
    if len(mine) != 1 or mine[0].get("deactivated") is not False or mine[0].get("memberType") not in ("admin", "normal", "observer"):
        return "not an active member"
    return mine[0]["memberType"]


def read_labels(conn, board_id):
    """Every label of the board: [{"id", "name"}]."""
    status, body = conn.get("/boards/%s/labels" % board_id, {"fields": "name,color", "limit": str(READ_LIMIT)})
    ok = status == 200 and isinstance(body, list) and all(isinstance(row, dict) and isinstance(row.get("id"), str) and TRELLO_ID.fullmatch(row["id"]) and isinstance(row.get("name"), str) for row in body)
    if not ok or len(body) >= READ_LIMIT:
        raise Refused("Trello did not give the board's labels (status %d), or the board has %d or more, so it is not known which labels exist. Nothing is assumed" % (status, READ_LIMIT))
    return [{"id": row["id"], "name": row["name"]} for row in body]


def read_members(conn, board_id):
    """The board's own list of members: [{"id", "username"}]."""
    status, body = conn.get("/boards/%s/members" % board_id, {"fields": "username"})
    ok = status == 200 and isinstance(body, list) and all(isinstance(row, dict) and isinstance(row.get("id"), str) and TRELLO_ID.fullmatch(row["id"]) and isinstance(row.get("username"), str) for row in body)
    if not ok:
        raise Refused("Trello did not give the board's members (status %d), so it is not known who is on the board. Nothing is assumed" % status)
    return [{"id": row["id"], "username": row["username"]} for row in body]


def read_board_cards(conn, board_id):
    """Every card of the board, ARCHIVED ONES INCLUDED, with the fields this workflow can change."""
    status, body = conn.get("/boards/%s/cards" % board_id, {"filter": "all", "fields": "name,desc,due,idList,closed,idLabels,idMembers", "limit": str(READ_LIMIT)})
    ok = status == 200 and isinstance(body, list) and all(
        isinstance(row, dict) and isinstance(row.get("id"), str) and TRELLO_ID.fullmatch(row["id"]) and isinstance(row.get("idList"), str) and isinstance(row.get("closed"), bool)
        and isinstance(row.get("name"), str) and isinstance(row.get("desc"), str) and id_list(row.get("idLabels")) and id_list(row.get("idMembers")) and (row.get("due") is None or isinstance(row.get("due"), str))
        for row in body)
    if not ok:
        raise Refused("Trello did not give the board's cards (status %d), so the board cannot be shown to be unchanged. Nothing is assumed" % status)
    if len(body) >= READ_LIMIT:
        raise Refused("the board has %d cards or more, which is as many as this workflow reads. With some unread it could not say the board is unchanged. Change cards on this board by hand" % READ_LIMIT)
    return [{"id": row["id"], "list_id": row["idList"], "closed": row["closed"], "name": row["name"], "description": row["desc"], "due": row.get("due"),
             "labels": sorted(row["idLabels"]), "members": sorted(row["idMembers"])} for row in body]


def check_token(conn, board_id, me):
    """(facts about the token, reasons the write may not go ahead). Asked of Trello, not assumed."""
    facts, reasons = {"token_read": None, "token_write": None, "token_expires": None}, []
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
        reasons.append("this token may not write to this board. A change sent with it would be refused by Trello. A write needs a token made with write scope")
    return facts, reasons


# ---------------------------------------------------------------- what a request means


def state_of(ids):
    """One short code for some cards in an order. Any card added, removed or put elsewhere changes it."""
    return sha_of(canonical(list(ids)))[:16]


def written_before(state, source_sha):
    """How many records of a finished write this state folder holds for this same request file."""
    folder, count = os.path.join(state, "written"), 0
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return 0
    for name in names:
        try:
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                record = json.load(f)
            count += 1 if record["source_sha"] == source_sha and record["status"] == "written" else 0
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return count


def build_proposal(conn, request, allowlist_path, state, strict=True):
    """The one place that decides what a request means. The preview shows its result; confirm compares with it.
    Returns (proposal, what was read). With `strict`, a request that asks for some values the card already has is
    refused; confirm passes False, so that it can say what changed since the preview."""
    allowed, note = load_allowlist(allowlist_path)
    me = read_me(conn)
    card = read_card(conn, request["card"])
    if card["board_id"] not in allowed:
        raise Refused("the card %s is on the board %s, which is not on the sandbox allowlist (%s). This workflow writes only to a board listed there"
                      % (card["short"], card["board_id"], os.path.basename(allowlist_path)))
    board = read_board(conn, card["board_id"])
    if board["closed"]:
        raise Refused("the card %s is on a closed board. Nothing is changed on it" % card["short"])
    lists = read_lists(conn, board["id"])
    here = [row for row in lists if row["id"] == card["list_id"]]
    if len(here) != 1:
        raise Refused("Trello's list of the board's lists does not hold the list the card %s is in. Its answers disagree, so nothing is assumed" % card["short"])
    if card["closed"] or here[0]["closed"]:
        raise Refused("the card %s is %s. An archived card is not changed by this workflow" % (card["short"], "archived" if card["closed"] else "in an archived list"))
    changes = []
    for field in SET_FIELDS:
        if field in request["set"]:
            changes.append({"field": field, "old": card[field], "new": request["set"][field], "already": card[field] == request["set"][field]})
    if request["add_labels"] or request["remove_labels"]:
        labels = read_labels(conn, board["id"])
        for key in ("add_labels", "remove_labels"):
            for name in request[key]:
                named = [row for row in labels if row["name"] == name]
                if len(named) != 1:
                    raise Refused("THE LABEL %s %s. A label is matched by its exact name, and this tool never makes one" % (
                        json.dumps(name), "IS NOT ON THE BOARD" if not named else "IS THE NAME OF %d LABELS ON THE BOARD, so it is not one label" % len(named)))
                on = named[0]["id"] in card["labels"]
                changes.append({"field": "label", "what": key[:-7], "name": name, "id": named[0]["id"], "old": on, "new": key == "add_labels", "already": on == (key == "add_labels")})
    if request["add_members"] or request["remove_members"]:
        members = read_members(conn, board["id"])
        for key in ("add_members", "remove_members"):
            for username in request[key]:
                named = [row for row in members if row["username"] == username]
                if len(named) != 1:
                    raise Refused("A MEMBER TO %s IS NOT ON THE BOARD'S OWN LIST OF MEMBERS. A person is matched by their exact username, and this tool never invites anyone" % ("ADD" if key == "add_members" else "REMOVE"),
                                  ["  The username asked for: %s" % clean_line(username, 100)])
                on = named[0]["id"] in card["members"]
                changes.append({"field": "member", "what": key[:-8], "name": username, "id": named[0]["id"], "old": on, "new": key == "add_members", "already": on == (key == "add_members")})
    already = [change for change in changes if change["already"]]
    if already and len(already) < len(changes) and strict:
        raise Refused("THE CARD ALREADY HAS %d OF THE %d VALUES ASKED FOR: %s. A change that is already so is not sent again. Take %s out of the request, look at the card, and preview again" % (
            len(already), len(changes), ", ".join(change_name(change) for change in already), "it" if len(already) == 1 else "them"))
    role = read_role(conn, board["id"], me)
    facts, reasons = check_token(conn, board["id"], me)
    facts["role"] = role
    if role not in ("admin", "normal"):
        reasons.insert(0, "the token's member is %s of the board, and only an ordinary member or an admin may change a card with this workflow" % ("an observer" if role == "observer" else role))
    if reasons:
        raise Refused("; ".join(reasons))
    cards = read_board_cards(conn, board["id"])
    mine = [row for row in cards if row["id"] == card["id"]]
    if len(mine) != 1 or (mine[0]["list_id"], mine[0]["closed"]) != (card["list_id"], card["closed"]):
        raise Refused("Trello's list of the board's cards does not hold the card %s once, in the list Trello gives for the card itself. Its answers disagree, so nothing is assumed" % card["short"])
    new_name = request["set"].get("name")
    same_title = None if new_name is None else sum(1 for row in cards if row["id"] != card["id"] and not row["closed"] and tidy(row["name"]) == tidy(new_name))
    proposal = {"request": request["name"], "source": request["source"], "source_sha": request["source_sha"], "allowlist": note, "member": me, "board_id": board["id"],
                "card": {"id": card["id"], "short": card["short"]}, "list_id": card["list_id"], "changes": changes,
                "action": "present" if len(already) == len(changes) else "change", "permission": facts}
    return proposal, {"card": card, "board": board, "list": here[0], "lists": lists, "cards": cards, "same_title": same_title, "written_before": written_before(state, request["source_sha"])}


def snapshot(read):
    """One short code for the board as Trello returned it: every list (its id, name, archived or not) and every card
    (its id, its list, archived or not, and its name, description, due date, labels and members)."""
    return sha_of(canonical([sorted([row["id"], row["name"], row["closed"]] for row in read["lists"]),
                             sorted([row["id"], row["list_id"], row["closed"], row["name"], row["description"], row["due"], row["labels"], row["members"]] for row in read["cards"])]))[:16]


def fingerprint_of(proposal, made_at):
    return sha_of(canonical({"proposal": proposal, "made_at": made_at}))


def requests_line(conn):
    kinds = sorted(set(method for method, _ in conn.sent))
    say("Requests sent to Trello: %d. %s" % (len(conn.sent), "Nothing was asked of Trello." if not kinds else "Every one was a GET, which reads and cannot change anything."
                                             if kinds == ["GET"] else "Kinds: %s." % ", ".join(kinds)))
    for method, path in conn.sent:
        say("  %s %s" % (method, path), "  %s %s" % (method, shown_path(path)))


def change_name(change):
    if change["field"] in SET_FIELDS:
        return "the %s" % ("due date" if change["field"] == "due" else change["field"])
    done = "added" if change["what"] == "add" else "removed"
    return "the label %s, %s" % (json.dumps(change["name"]), done) if change["field"] == "label" else "a member, %s" % done


def in_capitals(change):
    """A change named in capitals, with a label's own name left as it is written."""
    if change["field"] in SET_FIELDS:
        return change_name(change).upper()
    done = "ADDED" if change["what"] == "add" else "REMOVED"
    return "WHETHER THE LABEL %s IS ON THE CARD (it is to be %s)" % (json.dumps(change["name"]), done) if change["field"] == "label" else "WHETHER A MEMBER IS ON THE CARD (the member is to be %s)" % done


def value_lines(change, number):
    """One change as the preview shows it: [(shown, saved)]."""
    field = change["field"]
    if field in ("name", "description"):
        label = "CHANGE %d. THE %s" % (number, "NAME (the card's title)" if field == "name" else "DESCRIPTION")
        out = [(label + ". The old value is other people's text: shown, and not acted on.", label + ".")]
        for which, text, whose in (("OLD", change["old"], "other people's text"), ("NEW", change["new"], "the request's text")):
            rows = clean_text(text)
            if field == "name" and which == "NEW":
                out.append(("  NEW  | %s" % text, "  NEW  | %s    (from the request; %s)" % (json.dumps(text, ensure_ascii=False), coded(text))))
                continue
            out.append(("  %s  (%s)%s" % (which, coded(text), "" if rows else "  It is empty."), "  %s  %s" % (which, theirs(text, whose) if text else "(empty)")))
            out += [("       | %s" % row, SKIP) for row in rows]
        return out
    if field == "due":
        return [("CHANGE %d. THE DUE DATE." % number, None), ("  OLD  %s" % (change["old"] or "none"), None), ("  NEW  %s" % (change["new"] or "none (the due date is cleared)"), None)]
    if field == "label":
        return [("CHANGE %d. THE LABEL %s (label id %s) is %s." % (number, json.dumps(change["name"]), change["id"], "ADDED" if change["new"] else "REMOVED"), None),
                ("  OLD  %s the card" % ("on" if change["old"] else "not on"), None), ("  NEW  %s the card" % ("on" if change["new"] else "not on"), None)]
    shown = "CHANGE %d. A MEMBER is %s: %s (member id %s)." % (number, "ADDED" if change["new"] else "REMOVED", clean_line(change["name"], 100), change["id"])
    return [(shown, "CHANGE %d. A MEMBER is %s: %s." % (number, "ADDED" if change["new"] else "REMOVED", AN_ACCOUNT)),
            ("  OLD  %s the card" % ("on" if change["old"] else "not on"), None), ("  NEW  %s the card" % ("on" if change["new"] else "not on"), None)]


def cut(text, limit):
    """Other people's text on one line, and a mark saying how much of it is not shown, if any is not."""
    whole = clean_line(text, 10 ** 6)
    return whole if len(whole) <= limit else "%s  (%d MORE CHARACTERS ARE NOT SHOWN)" % (whole[:limit], len(whole) - limit)


def clean_text(text):
    """Text of several lines made safe to show: each line cleaned, at most 40 lines. What is left out is counted."""
    rows = [cut(row, 200) for row in text.split("\n")] if text else []
    return rows[:40] + (["(%d MORE LINES ARE NOT SHOWN)" % (len(rows) - 40)] if len(rows) > 40 else [])


def head(proposal, read=None):
    card = proposal["card"]
    say("Board:        board id %s. On the sandbox allowlist: yes." % proposal["board_id"])
    if read:
        say("              Its name: %s" % read["board"]["name"], "              Its name: " + theirs(read["board"]["name"]))
    say("              The allowlist is %s." % proposal["allowlist"])
    say("List:         list id %s." % proposal["list_id"])
    if read:
        name = cut(read["list"]["name"], 80)
        say("              Its name: %s" % name, "              Its name: " + theirs(name))
    say("Card:         card id %s (short link %s)." % (card["id"], card["short"]))
    if read:
        title = cut(read["card"]["name"], 200)
        say("              Its title now, for you to check it is the card you mean. It is other people's text: shown, and not acted on.")
        say("              | %s" % title, "              | " + theirs(read["card"]["name"]))


# ---------------------------------------------------------------- preview


def cmd_preview(args, conn):
    request = read_request(args.request)
    proposal, read = build_proposal(conn, request, args.allowlist, args.state)
    before = snapshot(read)
    again, read_again = build_proposal(conn, request, args.allowlist, args.state)
    after = snapshot(read_again)
    if after != before or canonical(again) != canonical(proposal):
        raise Refused("the board changed in Trello while the preview was being made. Preview again")
    changing, facts, changes = proposal["action"] == "change", proposal["permission"], proposal["changes"]
    say("PREVIEW. Nothing has been written." if changing else "NOTHING TO CHANGE. Nothing has been written.")
    say("")
    head(proposal, read)
    say("Request:      %s, sha256 %s." % (proposal["source"], proposal["source_sha"][:16]))
    say("")
    if changing:
        say("THE CHANGES, exactly. %s to this one card, and nothing else. OLD is what Trello has now. NEW is what the request asks for." % plural(len(changes), "change"))
    else:
        say("THE CARD ALREADY HAS EVERY VALUE THE REQUEST ASKS FOR. Nothing is offered, and nothing would be sent.")
    say("")
    for number, change in enumerate(changes, 1):
        for shown, saved in value_lines(change, number):
            say(shown, saved)
        say("")
    if changing:
        fields = [change["field"] for change in changes if change["field"] in SET_FIELDS]
        each = len(changes) - len(fields)
        say("What would be sent to Trello, in this order, and nothing else:")
        if fields:
            say("  one request that sets %s together" % ", ".join("the " + ("due date" if field == "due" else field) for field in fields))
        if each:
            say("  %s, one for each label or member" % plural(each, "request"))
        say("  Not changed: the card's list, its position, whether it is archived, its checklists, attachments, comments and cover, and any field not named above.")
        say("  Trello may tell people watching the card.")
        say("")
    scope_line = "The token:  it belongs to member id %s. Write scope for this board: %s. Read: %s. It expires: %s."
    scope = ("yes" if facts["token_write"] else "NO", "yes" if facts["token_read"] else "NO", facts["token_expires"])
    say(scope_line % ((proposal["member"],) + scope), scope_line % (("[an account's id: shown on screen and not saved]",) + scope))
    say("Permission check, asked of Trello: the token's member is on this board as: %s. An ordinary member or an admin may change a card." % facts["role"])
    say("Duplicate check, made against the card and the board as Trello returned them for this preview:")
    say("  Does the card already have a value asked for: %s." % ("YES, ALL OF THEM" if not changing else "no, each of the %s differs from what the card has" % plural(len(changes), "change")))
    say("  Finished writes of this same request file in this state folder's records: %d.%s" % (read["written_before"], " IT HAS BEEN WRITTEN BEFORE, and the card has since been changed back or on." if read["written_before"] and changing else ""))
    if read["same_title"] is not None:
        say("  Other open cards on the board whose title is the new name: %d.%s" % (read["same_title"], " THE CARD WOULD SHARE ITS TITLE WITH ANOTHER." if read["same_title"] else ""))
    say("  Cards read from the board: %d, of which archived: %d." % (len(read["cards"]), sum(1 for row in read["cards"] if row["closed"])))
    say("Where Trello cannot check: its request to change a card has no 'only if it still has the old value' condition. The confirmation reads the card")
    say("  again just before the first write and stops if a field to be changed is not what this preview saw. After the writes it reads the card back.")
    say("")
    say("Snapshot of the board, as Trello returned it, before the preview: %s" % before)
    say("Snapshot of the board, as Trello returned it, after the preview:  %s" % after)
    say("The two are the same: a preview whose two reads differ is refused, and not shown. A snapshot is of every list of the board (its id, name,")
    say("  archived or not) and every card (its id, list, archived or not, name, description, due date, labels and members).")
    requests_line(conn)
    say("")
    if not changing:
        say("No fingerprint is issued, because there is nothing to confirm, and nothing was sent.")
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
    say("Nothing has been written. To make these changes, a person who has read this preview confirms it by its fingerprint.")
    say("The fingerprint is a checksum, not a secret: that a person read this is a rule for whoever runs the tool, and is not checked by it.")
    return 0


# ---------------------------------------------------------------- confirm


def good_change(change):
    try:
        field = change["field"]
        if not isinstance(change["already"], bool):
            return False
        if field in ("name", "description"):
            return isinstance(change["old"], str) and isinstance(change["new"], str)
        if field == "due":
            return all(value is None or (isinstance(value, str) and DUE_ASKED.fullmatch(value)) for value in (change["old"], change["new"]))
        return (field in ("label", "member") and change["what"] in ("add", "remove") and isinstance(change["id"], str) and TRELLO_ID.fullmatch(change["id"]) is not None
                and isinstance(change["old"], bool) and change["new"] is (change["what"] == "add") and isinstance(change["name"], str))
    except (KeyError, TypeError):
        return False


def good_record(record):
    """Whether a saved preview's proposal, or a saved write, names things in the shapes this tool writes. A record is
    read from a file, and a file can be edited."""
    try:
        ids = [record["board_id"], record["card"]["id"], record["member"], record["list_id"]]
        return (all(isinstance(value, str) and TRELLO_ID.fullmatch(value) for value in ids) and re.fullmatch(r"[A-Za-z0-9]{8}", record["card"]["short"]) is not None
                and isinstance(record["changes"], list) and bool(record["changes"]) and all(good_change(change) for change in record["changes"]))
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


def said_value(change, value):
    """A value as a refusal names it, in words that may be saved."""
    if change["field"] in ("name", "description"):
        return "text of %s" % coded(value)
    if change["field"] == "due":
        return value or "none"
    return "on the card" if value else "not on the card"


def now_value(change, card):
    """What the card holds now for the thing a change is about."""
    if change["field"] in SET_FIELDS:
        return card[change["field"]]
    return change["id"] in card["labels" if change["field"] == "label" else "members"]


def moved_fields(changes, card):
    """The changes whose field no longer has the old value the preview showed: [words]."""
    said = []
    for change in changes:
        now = now_value(change, card)
        if now != change["old"]:
            said.append("%s HAS CHANGED IN TRELLO SINCE THE PREVIEW: the preview saw %s, and it is now %s%s" % (
                in_capitals(change), said_value(change, change["old"]), said_value(change, now), ". IT NOW HAS THE VALUE ASKED FOR, and somebody else gave it that" if now == change["new"] else ""))
    return said


def differences(before, now, card):
    """How the request worked out now differs from the preview: a list of words, empty if it is the same."""
    if before["source_sha"] != now["source_sha"] or before["source"] != now["source"]:
        return ["the request is not the file the preview showed"]
    if before["allowlist"] != now["allowlist"]:
        return ["the allowlist file is not the one the preview used"]
    said = []
    if (before["card"], before["board_id"]) != (now["card"], now["board_id"]):
        said.append("the card is not the card the preview found, or is on another board")
    if before["list_id"] != now["list_id"]:
        said.append("THE CARD HAS BEEN MOVED SINCE THE PREVIEW: it was in list id %s then and is in list id %s now. The preview showed a list that is no longer true" % (before["list_id"], now["list_id"]))
    said += moved_fields(before["changes"], card)
    if before["permission"] != now["permission"] or before["member"] != now["member"]:
        said.append("the token, or what its member may do on the board, is not what the preview showed")
    if not said and canonical(before) != canonical(now):
        said.append("what Trello returns for this request is not what the preview showed: a label or a member it names is no longer the one the preview found")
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
    if not good_name(name):
        raise Refused("the confirming person's name must be short plain text, and not an email address")
    request = read_request(args.request)
    claim = claim_request(args.state, request["name"])
    try:
        return confirm_claimed(args, conn, request, code, name, claim)
    finally:
        release(claim)


def operations(proposal):
    """The writes a proposal means, in the order they are sent: [(method, path, body, the changes it carries)]."""
    card_id, changes = proposal["card"]["id"], proposal["changes"]
    fields = [change for change in changes if change["field"] in SET_FIELDS]
    ops = []
    if fields:
        body = {}
        for change in fields:
            body["desc" if change["field"] == "description" else change["field"]] = (change["new"][:-1] + ".000Z" if change["new"] else None) if change["field"] == "due" else change["new"]
        ops.append(("PUT", "/cards/%s" % card_id, body, fields))
    for change in changes:
        if change["field"] in SET_FIELDS:
            continue
        part = "idLabels" if change["field"] == "label" else "idMembers"
        if change["new"]:
            ops.append(("POST", "/cards/%s/%s" % (card_id, part), {"value": change["id"]}, [change]))
        else:
            ops.append(("DELETE", "/cards/%s/%s/%s" % (card_id, part, change["id"]), None, [change]))
    return ops


def already_written(args, conn, saved, code):
    """A fingerprint whose writes are recorded as done. Nothing is sent. The card is read, to say whether it still has
    the values."""
    try:
        with open(os.path.join(args.state, "written", code + ".json"), encoding="utf-8") as f:
            result = json.load(f)
        if not good_record(result) or result["status"] != "written":
            raise ValueError("not a record of a finished write")
    except (OSError, ValueError, KeyError, TypeError):
        raise Refused("the preview %s is marked as written, and this state folder's record of that write cannot be read. Nothing is sent. Preview again: it reads the card" % code)
    say("ALREADY WRITTEN. Nothing is sent by this run.")
    say("")
    say("The preview %s was confirmed by %s and written at %s. A fingerprint is written once." % (code, json.dumps(shown_status(result["confirmed_by"])), shown_status(result["written_at"])))
    say("Card:         card id %s (short link %s), on board id %s." % (result["card"]["id"], result["card"]["short"], result["board_id"]))
    card = read_card(conn, result["card"]["id"])
    say("")
    say("Read from Trello now. Does the card still have each value that was written:")
    good = True
    for change in result["changes"]:
        still = now_value(change, card) == change["new"]
        good = good and still
        say("  %s: %s" % (change_name(change), "yes" if still else "NO. It has been changed since, by someone else or by hand. This tool does not put it back"))
    say("")
    requests_line(conn)
    say("")
    say("NOTHING WAS SENT: no duplicate, repeated or conflicting change was made. %s" % ("The card still has every value." if good else "THE CARD NO LONGER HAS EVERY VALUE: see above."))
    return 0 if good else 1


def confirm_claimed(args, conn, request, code, name, claim):
    preview_file, saved, made, status = read_preview_record(args.state, code)      # read AFTER the claim
    before = saved["proposal"]
    if before.get("request") != request["name"]:
        raise Refused("the preview %s was made for another request file. Make a new preview and read it" % code)
    if (before["source"], before["source_sha"]) != (request["source"], request["source_sha"]):
        raise Refused("the change is not the one that was previewed: the request is not the file the preview showed. Make a new preview and read it")
    if status == "written":
        return already_written(args, conn, saved, code)
    if status != "open":
        raise Refused("the preview %s has been used (recorded as '%s'). A fingerprint is used once. Preview again: it reads the card and shows what it holds now" % (code, shown_status(status)))
    confirmed = now_utc()
    now = confirmed + datetime.timedelta(minutes=args.pretend_minutes_later or 0)
    if args.pretend_minutes_later:
        say("TEST CLOCK: pretending it is %d minutes later than it is." % args.pretend_minutes_later)
    age = now - made
    if age < datetime.timedelta(0):
        raise Refused("the preview %s is dated later than the clock says it is now" % code)
    if age > datetime.timedelta(minutes=LIMIT_MINUTES):
        raise Refused("this preview is too old. It was made %d minutes ago and the limit is %d. Make a new preview and read it" % (age.total_seconds() // 60, LIMIT_MINUTES))
    burst = recent_moves(args.state, confirmed)
    if burst >= BURST:
        raise Refused("THIS WOULD BE WRITE NUMBER %d CONFIRMED FROM THIS STATE FOLDER IN %d MINUTES, and the limit is %d. A bulk change is a decision for a person, not a loop. "
                      "If each of these changes was looked at by a person, wait and confirm a new preview; if not, stop here" % (burst + 1, BURST_MINUTES, BURST))
    try:
        proposal, read = build_proposal(conn, request, args.allowlist, args.state, strict=False)
    except Refused as gone:
        raise Refused("worked out again against Trello, the request can no longer be made as previewed: %s. Make a new preview and read it" % gone, gone.theirs)
    differs = differences(before, proposal, read["card"])
    if differs:
        raise Refused("the change is not the one that was previewed: %s. NOTHING WAS SENT. Make a new preview and read it" % "; ".join(differs))
    card_id, me, changes = proposal["card"]["id"], proposal["member"], proposal["changes"]

    say("CONFIRMATION for preview %s, given by: %s (the name given with the confirmation)." % (code, name))
    say("")
    head(proposal)
    say("")
    say("Checked in this run, before writing. The run stops at the first check that fails, so each line below was passed:")
    say("  the preview is %s old, and the limit is %d: ok" % (plural(int(age.total_seconds() // 60), "minute"), LIMIT_MINUTES))
    say("  what the saved preview holds still matches its fingerprint, and it is marked as not used: ok")
    say("  writes confirmed from this state folder in the last %d minutes, by its own records: %d, and the limit is %d: ok" % (BURST_MINUTES, burst, BURST))
    say("  the request is the file the preview showed, and the card's board is on the sandbox allowlist: ok")
    say("  worked out again against Trello, each thing to be changed (%d) still has the old value the preview showed, and the card is in the same list: ok" % len(changes))
    say("  the token may write to this board, and its member may change a card: ok")

    result = {"fingerprint": saved["fingerprint"], "confirmed_by": name, "confirmed_at": stamp(confirmed), "preview_made_at": saved["made_at"],
              "source": proposal["source"], "source_sha": proposal["source_sha"], "board_id": proposal["board_id"], "card": proposal["card"], "member": me, "list_id": proposal["list_id"],
              "changes": changes, "outcome": ["not sent"] * len(changes), "read": [None] * len(changes), "status": "sending", "written_at": None, "read_back": None}
    written_file = os.path.join(args.state, "written", code + ".json")
    if not holds(claim):
        raise Refused("this run's claim on the request has been taken by another run, so it sends nothing")
    try:
        card = read_card(conn, card_id)                 # the last read before the first write
    except Refused as gone:
        raise Refused("just before the write: %s. Nothing was sent" % gone)
    if (card["board_id"], card["list_id"], card["closed"]) != (proposal["board_id"], proposal["list_id"], False):
        raise Refused("just before the write, THE CARD WAS NOT WHERE THE PREVIEW FOUND IT: it has been moved to another list or board, or archived, since this run began its checks. Nothing was sent")
    late = moved_fields(changes, card)
    if late:
        raise Refused("just before the write: %s. NOTHING WAS SENT. Make a new preview and read it" % "; ".join(late))
    base = card
    say("  read once more, just before the first write: each field to be changed still has the old value, and the card is in the same list and not archived: ok")
    say("")
    saved["state"] = "writing"
    save_json(preview_file, saved)
    save_json(written_file, result)            # written down BEFORE the first request goes
    say("Confirmed at %s. The writes below are made by this same run of the command." % stamp(confirmed))
    say("")
    current = {"sent": False}

    def shows(change, card):
        return now_value(change, card) == change["new"]

    try:
        ops = operations(proposal)
        stopped = None
        for number, (method, path, body, carried) in enumerate(ops, 1):
            what = ", ".join(change_name(change) for change in carried)
            answered = None
            if number > 1:                  # the first write was guarded by the read just above; each later one is guarded by a read of its own
                held = read_card(conn, card_id)
                if (held["board_id"], held["list_id"], held["closed"]) != (proposal["board_id"], proposal["list_id"], False) or moved_fields(carried, held):
                    say("Write %d of %d (%s): NOT SENT. Read just before it, the card was no longer in its list, or was archived, or this field no longer had the old value. Nothing more is sent." % (number, len(ops), what))
                    stopped = (number, carried, "held")
                    break
            current["sent"] = True
            try:
                answered = conn.write(method, path, body)
            except (OSError, TimeoutError) as err:
                say("Write %d of %d (%s): sent, and NO ANSWER came back (%s). It was not sent again, and nothing more is sent." % (number, len(ops), what, type(getattr(err, "reason", err)).__name__))
                stopped = (number, carried, None)
                break
            if answered != 200:
                say("Write %d of %d (%s): Trello answered %d. Nothing more is sent." % (number, len(ops), what, answered))
                stopped = (number, carried, answered)
                break
            say("Write %d of %d (%s): Trello answered 200." % (number, len(ops), what))
            for change in carried:
                result["outcome"][changes.index(change)] = "sent, and Trello answered 200"
            save_json(written_file, result)
        card = read_card(conn, card_id)
        result["read"] = [said_value(change, now_value(change, card)) for change in changes]
        for _ in range(READ_AGAIN):
            pending = [change for change, outcome in zip(changes, result["outcome"]) if outcome.startswith("sent") and not shows(change, card)]
            if not pending and not (stopped and stopped[2] in REFUSALS and not any(shows(change, card) for change in stopped[1])) or (stopped and stopped[2] == "held"):
                break
            say("Reading the card again in %d seconds, to see what it holds. Nothing is sent again." % PAUSE_SECONDS)
            pause()
            card = read_card(conn, card_id)
            result["read"] = [said_value(change, now_value(change, card)) for change in changes]
        if stopped:
            number, carried, answered = stopped
            landed = [change for change in carried if shows(change, card)]
            earlier = number > 1
            for change in carried:
                result["outcome"][changes.index(change)] = "not sent: the card or the field had changed just before it" if answered == "held" else (
                    "%s, and READ BACK ON THE CARD" if change in landed else "%s, and not on the card when read back") % ("sent, no answer came" if answered is None else "sent, Trello answered %d" % answered)
            current["sent"] = False
            if answered in REFUSALS and not landed and not earlier:
                result["status"] = "Trello refused it (%d) and nothing was written" % answered
                raise NotWritten("Trello answered %d to the first write, and read back afterwards, %d times over %d seconds, the card holds none of the values asked for. That is taken to mean nothing was written. "
                                 "A write that Trello refused and still made later than that would not have been seen: look at the card. What Trello said in refusing is not repeated here" % (
                                     answered, READ_AGAIN + 1, READ_AGAIN * PAUSE_SECONDS))
            result["status"] = "stopped at write %d of %d" % (number, len(ops))
            raise NeedsLooking("the run stopped at write %d of %d (%s). Read back afterwards, of the %s asked for: %s. %s" % (
                number, len(ops), "no answer came" if answered is None else "it was not sent, because the card or the field had changed" if answered == "held" else "Trello answered %d" % answered, plural(len(changes), "change"),
                "; ".join("%s is %s" % (change_name(change), "ON THE CARD" if shows(change, card) else "not on the card") for change in changes),
                "IT IS NOT KNOWN whether the write that got no answer will still arrive. Preview again in a minute: it reads the card" if answered is None else "Look at the card, and preview again for what is left"))
        result.update(status="written", written_at=stamp(now_utc()))
        current["sent"] = False
        say("")
        say("Read back from Trello after the writes:")
        checks = []
        for change, outcome in zip(changes, result["outcome"]):
            ok = shows(change, card)
            checks.append(("%s: the card now has %s" % (change_name(change), said_value(change, now_value(change, card))) if change["field"] in SET_FIELDS else
                           "%s: it is now %s" % (change_name(change), said_value(change, now_value(change, card))), ok))
            result["outcome"][changes.index(change)] = "written, and read back" if ok else "sent, Trello answered 200, and NOT READ BACK AS ASKED"
        touched = set(change["field"] for change in changes if change["field"] in SET_FIELDS)
        same = [field for field in SET_FIELDS if field not in touched and card[field] != base[field]]
        ids = {kind: set(change["id"] for change in changes if change["field"] == kind) for kind in ("label", "member")}
        other_labels = set(card["labels"]) - ids["label"] == set(base["labels"]) - ids["label"]
        other_members = set(card["members"]) - ids["member"] == set(base["members"]) - ids["member"]
        if len(touched) < len(SET_FIELDS):
            checks.append(("of the name, the description and the due date, what this request does not touch (%s) is as it was just before the write" % ", ".join(field for field in SET_FIELDS if field not in touched), not same))
        checks += [("the card's other labels and members are as they were just before the write", other_labels and other_members),
                   ("the card is in the same list, on the same board, and is not archived", (card["board_id"], card["list_id"], card["closed"]) == (proposal["board_id"], proposal["list_id"], False))]
        for what, ok in checks:
            say("  %s: %s" % (what, "yes" if ok else "NO"))
        result["read_back"] = [[what, ok] for what, ok in checks]
        save_json(written_file, result)
        if not all(ok for _, ok in checks):
            result["status"] = "written, and NOT READ BACK AS ASKED"
            raise NeedsLooking("the writes were accepted, and the card does not read back as asked. See the lines marked NO. Someone else may have changed the card at the same moment")
    except (Refused, NeedsLooking, KeyboardInterrupt, Exception) as stopped_by:
        if current["sent"]:                         # a write was sent and the run stopped before it was read back
            result.update(status="sent, and NOT READ BACK")
        saved["state"] = "stopped part way"
        try:
            save_json(written_file, result)
            save_json(preview_file, saved)
        except OSError:
            pass
        if conn.wrote() and not isinstance(stopped_by, NotWritten):
            say("")
            finish(args, result)                     # what is and is not known is recorded, whatever stopped the run
            if isinstance(stopped_by, Refused):
                raise NeedsLooking("a write was sent, and a step after it could not be done: %s" % stopped_by)
        raise
    saved["state"] = "written"
    save_json(preview_file, saved)
    say("")
    finish(args, result)
    say("")
    requests_line(conn)
    say("")
    say("ALL DONE: %s written, once each, and the card reads back as asked." % plural(len(changes), "change"))
    return 0


def result_lines(result):
    """(the lines shown, the lines saved)."""
    back = result["read_back"]
    code = result["fingerprint"][:12]
    shown = ["Board id: %s, on the sandbox allowlist" % result["board_id"], "List id: %s" % result["list_id"],
             "Card id: %s (short link %s)" % (result["card"]["id"], result["card"]["short"]),
             "Request: %s (file sha256 %s)" % (result["source"], result["source_sha"]), "Status: %s" % result["status"]]
    saved = list(shown)
    for number, (change, outcome) in enumerate(zip(result["changes"], result["outcome"]), 1):
        field = change["field"]
        got = result["read"][number - 1]
        seen = "the value read back from the card after the writes, %s" % got if got is not None else "none: the card was not read back"
        if field in ("name", "description"):
            new = json.dumps(change["new"], ensure_ascii=False) if field == "name" else "text of %s" % coded(change["new"])
            line = "Change %d, the %s: old value text of %s; new value %s. %s. Identifier of what was changed: %s" % (
                number, field, coded(change["old"]), new, outcome, seen)
        elif field == "due":
            line = "Change %d, the due date: old value %s; new value %s. %s. Identifier of what was changed: %s" % (number, change["old"] or "none", change["new"] or "none", outcome, seen)
        elif field == "label":
            line = "Change %d, the label %s: %s. Old: %s the card; new: %s the card. %s. Identifier of what was changed: label id %s; %s" % (
                number, json.dumps(change["name"]), "added" if change["new"] else "removed", "on" if change["old"] else "not on", "on" if change["new"] else "not on", outcome, change["id"], seen)
        else:
            line = None
        if line:
            shown.append(line)
            saved.append(line)
        else:
            words = "Change %d, a member: %s. Old: %s the card; new: %s the card. %s. Identifier of what was changed: %s" % (
                number, "added" if change["new"] else "removed", "on" if change["old"] else "not on", "on" if change["new"] else "not on", outcome, "%s; " + seen)
            shown.append(words % ("member id %s" % change["id"]))
            saved.append(words % ("the member's id, which is %s" % AN_ACCOUNT[1:-1]))
    rest = ["Written at: %s" % (result["written_at"] or "not written in full by this run"),
            "Confirmed by: %s, at %s" % (result["confirmed_by"], result["confirmed_at"]),
            "Preview: fingerprint %s, made %s" % (code, result["preview_made_at"]),
            "Read back from the card after the writes: %s" % ("as asked: every change is on the card, and nothing else on it changed" if back and all(ok for _, ok in back)
                                                               else ("not read back in full by this run" if not back else "NOT as asked. See the run's output")),
            "To reverse: the old value of every field, in full, is in this state folder's record written/%s.json, under \"changes\", as \"old\". "
            "A request that sets those values back is previewed and confirmed like any other" % code]
    return shown + rest, saved + rest


def finish(args, result):
    shown, saved = result_lines(result)
    say("RESULT RECORD")
    for one, two in zip(shown, saved):
        say("  " + one, "  " + two)
    if getattr(args, "result", None):
        PENDING["result"] = (args.result, "\n".join(["# Result record: fields of one Trello card changed", ""] + ["- " + line for line in saved]) + "\n")
        say("")
        say("The result record is to be saved as Markdown where --result said, once this output has been searched for credentials.")


OWN_FILES = {      # how each kind of file this tool saves begins. A file that is there and begins otherwise is not written over
    "log": re.compile(rb"(PREVIEW\. Nothing has been written\.|NOTHING TO CHANGE\. Nothing has been written\.|CONFIRMATION for preview [0-9a-f]{12}, given by: |"
                      rb"ALREADY WRITTEN\. Nothing is sent by this run\.|TEST CLOCK: pretending it is |\nREFUSED: |\nA PERSON NEEDS TO LOOK: )"),
    "result": re.compile(rb"# Result record: fields of one Trello card changed\n"),
}


ENDINGS = {"log": ".txt", "result": ".md"}


def same_file(a, b):
    try:
        if os.path.exists(a) and os.path.exists(b):
            return os.path.samefile(a, b)
    except OSError:
        pass
    return os.path.realpath(a).casefold() == os.path.realpath(b).casefold()


def check_places(args):
    """Before anything is asked of Trello: every place this run was told to save a file is one it may write. A place is
    refused if its name does not end in .txt (a log) or .md (a result record), if it is inside the tool's own folder,
    if its folder is not there, if it is a link, a folder or a file with a second name, if it is inside the state
    folder, if it is the request or the allowlist, if two of them are one file, or if a file is
    already there that does not begin as this tool's own file of that kind begins."""
    places = [(kind, getattr(args, option, None), "--" + option) for kind, option in (("log", "log"), ("result", "result")) if getattr(args, option, None)]
    inputs = [path for path in (getattr(args, "request", None), getattr(args, "allowlist", None), getattr(args, "workflow", None)) if path]
    state = os.path.realpath(args.state) if getattr(args, "state", None) else None
    for number, (kind, path, option) in enumerate(places):
        full = os.path.realpath(path)
        problem = None
        if "\x00" in path:
            raise Refused("%s names a place this tool will not write: it is not a path. Nothing was asked of Trello" % option)
        own = os.path.realpath(os.path.dirname(os.path.abspath(__file__)))
        if not path.endswith(ENDINGS[kind]):
            problem = "its name does not end in %s" % ENDINGS[kind]
        elif full.casefold() == own.casefold() or full.casefold().startswith(own.casefold() + os.sep):
            problem = "it is inside the tool's own folder"
        if problem:
            raise Refused("%s names a place this tool will not write: %s. Nothing was asked of Trello" % (option, problem))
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
    handle, tmp = tempfile.mkstemp(prefix=".update-", suffix=".tmp", dir=os.path.dirname(os.path.abspath(path)))      # a new file of this run's own, never one that was waiting there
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


def write_pending():
    """Saves the result record. Called only after the output has been searched for credentials."""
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


def shown_status(status):
    return clean_line(status, 120)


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
            return {"preview": cmd_preview, "confirm": cmd_confirm}[args.command](args, conn)
        except NotWritten as refusal:
            say("")
            say("REFUSED: %s." % refusal)
            say("")
            requests_line(conn)
            return 1
        except Refused as refusal:
            if conn.wrote():
                raise NeedsLooking("a write was sent, and a step after it could not be done: %s" % refusal)
            PENDING.clear()
            code = refused(refusal)
            say("")
            requests_line(conn)
            return code
        except NeedsLooking:
            raise
        except KeyboardInterrupt:
            if conn.wrote():
                raise NeedsLooking("a write was sent, and the run was then interrupted. The card may have been changed")
            PENDING.clear()
            return refused("the run was interrupted before anything was sent")
        except Exception as failure:  # nothing may hide what was already sent
            if conn.wrote():
                raise NeedsLooking("a write was sent, and the program then failed (%s). The card may have been changed" % type(failure).__name__)
            PENDING.clear()
            return refused("the program failed before anything was sent (%s)" % type(failure).__name__)
    except NeedsLooking as problem:
        say("")
        say("A PERSON NEEDS TO LOOK: %s." % problem)
        if args.command == "confirm":
            say("Do not confirm again with this fingerprint. Preview again: it reads the card and shows what it holds now.")
        return 2


def person_present(stream):
    """True if the run was started from a terminal. It keeps out a program that has none. It does not prove who typed."""
    try:
        return bool(stream.isatty())
    except (AttributeError, ValueError):
        return False


def main(argv=None):
    parser = argparse.ArgumentParser(description="Preview a change to a few fields of one Trello card, with the old and new value of each, confirm it, and read the card back.")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("preview", "confirm"):
        sub = commands.add_parser(command)
        sub.add_argument("--source", choices=("live", "fake"), required=True)
        sub.add_argument("--state", required=True, help="the folder where previews and write records are kept")
        sub.add_argument("--log", help="also save the output here, with other people's text left out")
        sub.add_argument("--request", required=True, help="the request file")
        sub.add_argument("--allowlist", required=True, help="the sandbox allowlist")
        if command == "confirm":
            sub.add_argument("--fingerprint")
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
            try:
                fake = fake_trello.FakeTrello.open(fake_path)
            except (OSError, ValueError):
                raise Refused("the made-up Trello's file in the state folder cannot be read. Nothing was done")
            conn = Connection(fake.get, fake.write if writes else None, fake_trello.TOKEN_PATH)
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
        say("")
        say("Requests sent to Trello: 0. This run was refused before any connection was made.")
    if fake is not None:
        try:
            fake.save(fake_path)
        except OSError:
            say("")
            say("THE MADE-UP TRELLO'S FILE COULD NOT BE SAVED in the state folder, so what this run did to it is lost.")
            code = code or 1
    text = "\n".join(shown for shown, _ in LINES)
    kept = "\n".join(saved for _, saved in LINES if saved is not SKIP)
    if any(secret and secret in text + "".join(pending[1] for pending in PENDING.values()) for secret in secrets):
        wrote = bool(conn) and conn.wrote()
        show("STOPPED: a credential was found in the output, so the output was not shown or saved.%s"
             % (" A WRITE WAS SENT TO TRELLO in this run. Preview again before doing anything else: it reads the card." if wrote else ""))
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
