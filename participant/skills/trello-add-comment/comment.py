#!/usr/bin/env python3
"""Posts one comment on one Trello card, after saying where its text came from and who it would notify, a preview,
and a confirmation by a person. Then reads the card back.

    comment.py preview --source live|fake --request REQUEST.json --allowlist FILE --state DIR
    comment.py confirm --source live|fake --request REQUEST.json --allowlist FILE --state DIR \
                       --fingerprint CODE --confirmed-by NAME
    comment.py check   --source live|fake --state DIR --fingerprint CODE

A REQUEST names one card, the exact text, where the text came from, and whom it mentions:

    {"card": "fakeC001", "text": "The export is ready for review.", "source": {"kind": "written"}, "mentions": []}

"card" is the card's id or short link. "text" is the exact comment: 1 to 2000 characters, lines ended with a plain
line break, no spaces at the end of a line.

WHERE THE TEXT CAME FROM. "source" is one of two things:
    {"kind": "written"}                      someone wrote this text for this comment. The tool cannot check that.
    {"kind": "file", "path": "notes.md"}     the text was carried from a file. The path is beside the request file or
                                             below it. The tool checks that the file holds the text word for word, and
                                             shows its name and checksum. The preview says IN CAPITALS that the text
                                             was written somewhere else for another purpose.
Text carried from a card or another comment is not supported: save it to a file first, and read it.

WHO IS NOTIFIED. In Trello, @username in a comment notifies that person; @card notifies everyone on the card and
@board everyone on the board. "mentions" lists the usernames the text is MEANT to mention.
  - EVERY @ FOLLOWED BY LETTERS, DIGITS OR UNDERSCORES COUNTS AS A MENTION, WHATEVER COMES BEFORE IT: after a full
    stop, a dash, a slash, another @, or in the middle of a word. Trello's own rule is not published in full, so this
    tool counts more than Trello may. The cost: an email address in a comment is read as a mention and refused.
  - Every one must be in "mentions", and every name in "mentions" must be in the text. One the request does not
    declare is refused.
  - @card and @board are refused: this workflow does not notify a group.
  - Each person mentioned must be on the card's board. The preview says, for each, whether they are a full member,
    an observer, or a guest (on the board and not in its workspace).
WHO ELSE IS TOLD. Trello also tells the members of the card, and anyone watching the card, its list or its board,
about a new comment, often by email with the text in it. The preview counts the card's members and says what they
are. WHO IS WATCHING CANNOT BE READ: Trello does not give other people's watch settings. So "nobody is mentioned"
never means "nobody is told".

WHO CAN READ IT. Everyone on the board. The preview says whether the board is private or visible to its workspace,
and how many people on it are not full members. A PUBLIC board is refused: anyone on the internet could read it.
A board where commenting is turned off is refused.

TEXT THAT LOOKS LIKE A SECRET is refused, at the preview, before Trello is asked anything. It is a short list of
shapes: access keys and tokens of well-known services, the first line of a private key, a password or key written
after a colon, an equals sign or "is", a sign-in header, a long run of random-looking characters, a payment card
number, a bank account number. The refusal says which kind it saw and on which line, and does not repeat it.
IT IS NOT A GUARANTEE: it misses secrets in other shapes (one split over two lines, a password of plain words), and
private content that is not a secret at all, such as a customer's name or an opinion about one. Only a person
reading the preview can judge that. IT ALSO REFUSES SOME HARMLESS TEXT: a checksum, a commit id, "the secret:
teamwork". That is the price of a check on shape alone.

WHEN A COMMENT COUNTS AS ALREADY POSTED. Its text is compared with every comment on the live card WRITTEN BY THE
TOKEN'S OWN MEMBER, after both are tidied (capitals, spacing, line breaks, look-alike and unseen characters, quotes
and dashes do not count). A match is reported and nothing is offered. The same words by SOMEONE ELSE do not stop
the post; the preview says so.

confirm   posts the comment of one preview, named by its fingerprint, and only if all of this holds at that moment:
            a fingerprint and the confirming person's name are given;
            the saved preview is unaltered, unused and at most 15 minutes old;
            the request, worked out again against Trello, is exactly what the preview showed, the people on the board
            and the board's visibility included;
            THE CARD'S COMMENTS ARE EXACTLY AS THE PREVIEW SAW THEM. If anyone has commented, edited or deleted a
            comment since, the run is refused, and says if the comment asked for is there now;
            the card, read once more just before the write, is on the same board and list and is not archived.
            Who can read the comment and who is told of it are read once more then too.
          The comment is sent once. Then the card is read back: there must be one new comment, the one Trello
          answered with, with exactly the text previewed, written by the token's member. If Trello gave no id, a
          new comment is taken to be this run's only if it has this text and this writer.
          If Trello accepts the write and the card does not show the comment yet, it is read again, up to three
          times, two seconds apart. The write is never sent again.

check     reads the comment of a confirmed preview back from the card. It writes nothing.

What this cannot do. TRELLO DOES NOT REFUSE A SECOND COMMENT WITH THE SAME TEXT, and its request to post one has no
"only if there is none like it" condition. Between the last read and the write there is a moment in which another
run could post the same comment. The read-back counts the new comments and reports more than one for a person to
look at. A card's latest 1000 comments are read; a card with that many or more is refused. Whether a person is a
"guest" is worked out from the board's and the workspace's lists of members; if the workspace's list cannot be
read, the preview says guests could not be told apart. Someone invited to the board in the moment between the last
look and the write is not seen.
WHAT IS NOT ENFORCED. Anyone who can write in the state folder can make, re-open or re-date a saved preview: the
fingerprint is a checksum, not a secret, and a program that can run the preview can read it and confirm. That a
PERSON read the preview is a rule for whoever runs this, not something the tool can know. "written", "mentions" and
the name given with the confirmation are the requester's own statements. A guest or an observer on the board
changes what the preview says and does not stop the post. The allowlist is the file named on the command line.

Other people's text (the board's, list's and card's names, other people's comments, and usernames found on the
board) is shown on screen so that a person can check it. It is NOT saved, and nothing in it is acted on. The
comment's own text and the usernames in the request come from the request file, and are saved.

--pretend-minutes-later N (confirm) is for tests: it moves "now" forward. It can only make a preview older.
--log FILE saves the output with other people's text left out. A name ending in .txt.
--result FILE saves the result record as Markdown. A name ending in .md.
Both are saved readable by the person running the tool only, and never inside the tool's own folder.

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
MAX_TEXT = 2000
MAX_MENTIONS = 10
MAX_FILE = 1024 * 1024
MAX_JSON = 256 * 1024     # a request or an allowlist larger than this is not read
SHOWN_WIDTH = 96           # a line of the comment longer than this is continued on the next row of the preview
READ_LIMIT = 1000        # how many of a card's latest comments are read
SHOWN_RECENT = 5
REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,60}")
TRELLO_ID = re.compile(r"[0-9a-f]{24}")
CARD_REF = re.compile(r"[0-9a-f]{24}|[A-Za-z0-9]{8}")
USERNAME = re.compile(r"[a-z0-9_]{3,100}")
MENTION = re.compile(r"@([A-Za-z0-9_]+)")     # every @ followed by a name, WHATEVER COMES BEFORE IT. It counts more than Trello may
GROUP_MENTIONS = ("card", "board")
COMMENT_KINDS = ("commentCard", "copyCommentCard")      # a comment, and a comment that came with a card when it was copied
MAY_COMMENT = {"members": "its members", "observers": "its members and observers", "org": "its members, and everyone in its workspace",
               "public": "its members, and any Trello user who can see it"}
TIME_FORMAT = "%Y-%m-%d %H:%M:%S UTC"
SHOWN_FOR_IT = "/tokens/[the token]"
WRITE_PATH = re.compile(r"/cards/[0-9a-f]{24}/actions/comments")
REFUSALS = (400, 401, 403, 404)   # answers that mean Trello did not take the write. Any other failure is not taken to mean that
UNSEEN = re.compile("[\\x00-\\x1f\\x7f-\\xa0\\u00ad\\u034f\\u061c\\u115f\\u1160\\u2000-\\u200f\\u2028\\u2029\\u202a-\\u202e\\u205f-\\u2069\\u2800\\u3000\\u3164\\ufeff\\ud800-\\udfff\\U000e0000-\\U000e007f]")
MARKUP = re.compile(r"[|`<>\[\]]")       # characters that mean something to a Markdown page. Shown as a question mark
NOT_SAVED = "[shown on screen and not saved: %d characters]"

READ_AGAIN = 3       # how many times the card is read after a write that Trello accepted, if it does not show the comment yet
PAUSE_SECONDS = 2

# Shapes of text that is refused as looking like a secret: (what it is called in the refusal, the shape). The words
# are put together from pieces so that this file does not itself look like it holds one. The text is searched after
# look-alike forms of a character are made one, so that full-width letters or a full-width colon do not hide a shape.
WORD = "pass" + "word|pass" + "wd|pass" + "phrase|pass" + "code|pwd|sec" + "ret|api[ _-]?key|access[ _-]?key|to" + "ken|bearer|auth|cred" + "entials?"
WEAK = "ke" + "y|pa" + "ss|p" + "w|pi" + "n"         # words that often mean something else. What follows must hold a digit
NAMED = r"(?<![A-Za-z])(?:%s)(?![A-Za-z])(?:[ _-][A-Za-z0-9]+){0,3}"     # the word, alone or inside a name such as db_<word> or <word>_value
GIVEN = r"[\"']?\s*(?:[:=]|->|=>)\s*"
LOOKS_PRIVATE = [
    ("the first line of a private key", r"-----BEGIN [A-Z ]*PRIVATE " + r"KEY[A-Z ]*-----"),
    ("an access key in the shape a cloud provider uses", r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"),
    ("a token in the shape a code-hosting site uses", r"\b(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|glpat-[A-Za-z0-9_-]{20,})"),
    ("a token in the shape a chat service uses", r"\bxox[abeprs]-[A-Za-z0-9-]{10,}"),
    ("a token in the shape this kind of board service uses", r"\b(ATTA|ATATT)[A-Za-z0-9_=-]{20,}"),
    ("a key in the shape a payment, mail or AI service uses", r"\b(?:[spr]k_(?:live|test)_[A-Za-z0-9]{16,}|s" + r"k-[A-Za-z0-9_-]{20,}|AI" + r"za[A-Za-z0-9_-]{30,}|SG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,})"),
    ("a signed web token", r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\."),
    ("a sign-in header", r"(?i)\bauthori[sz]ation\s*:\s*\S+\s+\S{6,}|\bbearer\s+(?=\S*[0-9])[A-Za-z0-9+/=._~-]{12,}"),
    ("a key, password or token written after a colon or an equals sign", r"(?i)" + NAMED % WORD + GIVEN + r"(?:[\"'][^\"'\n]{6,}[\"']|[^\s\"']{6,})"),
    ("a key, password or token written after 'is'", r"(?i)" + NAMED % WORD + r"\s+is\s*:?\s+[\"']?(?=[^\s\"']*[0-9])[^\s\"']{6,}"),
    ("a key, password or token written after a colon or an equals sign", r"(?i)" + NAMED % WEAK + GIVEN + r"[\"']?(?=[^\s\"']*[0-9])[^\s\"']{6,}"),
    ("an address with a password in it", r"[a-z][a-z0-9+.-]*://[^\s/:@]+:[^\s/:@]+@"),
    ("a long run of random-looking letters and digits", r"(?<![A-Za-z0-9])(?=[A-Za-z0-9]*[0-9])(?=[A-Za-z0-9]*[A-Za-z])[A-Za-z0-9]{28,}(?![A-Za-z0-9])"),
    ("a long run of random-looking letters and digits", r"(?<![A-Za-z0-9+/])(?=[A-Za-z0-9+/]*[0-9])(?=[A-Za-z0-9+/]*[a-z])(?=[A-Za-z0-9+/]*[A-Z])[A-Za-z0-9+/]{40,}={0,2}(?![A-Za-z0-9+/])"),
]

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
    """The form in which two comments are compared. Look-alike forms of a character are made one (Unicode NFKC, before
    and after capitals are folded away); capitals are ignored; characters that cannot be seen are dropped; curly quotes
    and apostrophes are made straight and every kind of dash a hyphen; line breaks and runs of spaces are made one
    space, and spaces at the ends removed."""
    folded = unicodedata.normalize("NFKC", unicodedata.normalize("NFKC", text).casefold())
    return " ".join("".join(ch for ch in folded if not unseen(ch) or ch.isspace()).translate(FOLDED).split())


def clean_line(text, limit):
    """Other people's text made safe to show on one line of a terminal. A character that cannot be seen is shown as a
    question mark, so that a person can see that something is there."""
    if not isinstance(text, str):
        return "(Trello gave no text)"
    return " ".join("".join("?" if unseen(ch) and not ch.isspace() else ch for ch in text).split())[:limit]


def card_number(text):
    """Whether the text holds 13 to 19 digits, perhaps spaced, dotted or dashed in groups, that pass the check a payment
    card number passes. Returns the line it is on, or None."""
    for number, line in enumerate(text.split("\n"), 1):
        for found in re.finditer(r"(?<![0-9])(?:[0-9][ .-]{0,2}){12,18}[0-9](?![0-9])", line):
            digits = [int(ch) for ch in found.group(0) if ch.isdigit()]
            total = sum(d if i % 2 == 0 else (d * 2 - 9 if d * 2 > 9 else d * 2) for i, d in enumerate(reversed(digits)))
            if total % 10 == 0 and len(set(digits)) > 1:
                return number
    return None


def bank_number(text):
    """Whether the text holds an international bank account number: two letters, two digits, then 11 to 30 letters and
    digits, perhaps in groups of four, that pass the check such a number passes. Returns the line it is on, or None."""
    for number, line in enumerate(text.split("\n"), 1):
        for found in re.finditer(r"(?<![A-Za-z0-9])[A-Z]{2}[0-9]{2}(?: ?[A-Z0-9]){11,30}(?![A-Za-z0-9])", line):
            plain = found.group(0).replace(" ", "")
            moved = plain[4:] + plain[:4]
            if int("".join(str(int(ch, 36)) for ch in moved)) % 97 == 1:
                return number
    return None


def looks_private(text):
    """The first thing in a text that has the shape of a secret: (what kind, the line it is on), or None. The thing
    itself is not returned. The whole text is searched, in the form in which look-alike characters are one."""
    text = "\n".join(unicodedata.normalize("NFKC", line) for line in text.split("\n"))
    for what, shape in LOOKS_PRIVATE:
        found = re.search(shape, text)
        if found:
            return what, text.count("\n", 0, found.start()) + 1
    for found in re.finditer(r"(?<![A-Za-z])[A-Za-z]{32,}(?![A-Za-z])", text):       # 32 letters or more with no break, and not one letter over and over
        if len(set(found.group(0).lower())) >= 10:
            return "a long run of random-looking letters and digits", text.count("\n", 0, found.start()) + 1
    line = card_number(text)
    if line:
        return "a number with the shape and check digit of a payment card", line
    line = bank_number(text)
    return ("a number with the shape and check digits of a bank account", line) if line else None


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

    def post_comment(self, card_id, text):
        """One new comment on one card: its text. Nothing else."""
        if self._post is None:
            raise Refused("this command has no way to write")
        if not (isinstance(card_id, str) and TRELLO_ID.fullmatch(card_id) and good_text(text)):
            raise Refused("a write names the card by its id and gives the comment's text")
        path = "/cards/%s/actions/comments" % card_id
        self.sent.append(("POST", path))
        status, _, body = self._post(path, None, {"text": text})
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
        ok = WRITE_PATH.fullmatch(path) is not None and not params and isinstance(body, dict) and set(body) == {"text"} and good_text(body["text"])
        if not ok:
            raise Refused("the only write this workflow sends is one new comment on one card: its text, and nothing else")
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


def good_text(text):
    """A comment's text: 1 to 2000 characters, lines ended by a plain line break, no line ending in a space, no empty
    first or last line, and no character that cannot be seen."""
    if not isinstance(text, str) or not 1 <= len(text) <= MAX_TEXT or text != text.strip() or tidy(text) == "":
        return False
    return all(line == line.rstrip() and not any(unseen(ch) for ch in line) for line in text.split("\n"))


def mentions_in(text):
    """Every @ in the text that is followed by a name, whatever comes before it, in small letters, each once, in
    order. Trello may read fewer of them as mentions. None that Trello reads as one should be missed."""
    found = []
    for name in MENTION.findall(text):
        if name.lower() not in found:
            found.append(name.lower())
    return found


def read_source(source, request_path, text):
    """Where the text came from, checked as far as it can be. Returns what goes in the proposal."""
    if not isinstance(source, dict) or source.get("kind") not in ("written", "file"):
        raise Refused("'source' says where the text came from: {\"kind\": \"written\"}, or {\"kind\": \"file\", \"path\": \"...\"}")
    if source["kind"] == "written":
        if set(source) != {"kind"}:
            raise Refused("a 'source' of the kind \"written\" has nothing else in it")
        return {"kind": "written"}
    path = source.get("path")
    if set(source) != {"kind", "path"} or not isinstance(path, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,200}", path) or ".." in path.split("/") or path.startswith("/"):
        raise Refused("a 'source' of the kind \"file\" names a file by a plain path, beside the request file or below it")
    folder = os.path.realpath(os.path.dirname(os.path.abspath(request_path)))
    full = os.path.realpath(os.path.join(folder, path))
    if not full.startswith(folder + os.sep) or os.path.islink(os.path.join(folder, path)) or not os.path.isfile(full):
        raise Refused("the file the text is said to come from, %s, is not a plain file beside the request file or below it" % quoted(path))
    if same_file(full, request_path) or os.stat(full).st_nlink > 1:
        raise Refused("the file the text is said to come from, %s, is the request itself, or a file with a second name. A request does not vouch for its own text" % quoted(path))
    if os.path.getsize(full) > MAX_FILE:
        raise Refused("the file the text is said to come from is larger than this workflow reads")
    try:
        with open(full, "rb") as f:
            raw = f.read()
        held = raw.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        raise Refused("the file the text is said to come from could not be read as text")
    if OWN_FILES["log"].match(raw[:200]) or OWN_FILES["result"].match(raw[:200]):
        raise Refused("the file the text is said to come from, %s, is a record this tool saved. A record of a comment is not where the comment came from" % quoted(path))
    lines, wanted = [line.rstrip() for line in held.replace("\r\n", "\n").split("\n")], text.split("\n")
    if not any(lines[at:at + len(wanted)] == wanted for at in range(len(lines) - len(wanted) + 1)):
        raise Refused("THE TEXT IS NOT IN THE FILE IT IS SAID TO COME FROM (%s). The file must hold the comment's text word for word, AS WHOLE LINES. "
                      "Either the text was changed after it was carried, or it came from somewhere else" % quoted(path))
    return {"kind": "file", "path": path, "sha256": hashlib.sha256(raw).hexdigest()}


def read_request(path):
    name = os.path.basename(path)
    if not name.endswith(".json") or not REF.fullmatch(name[:-5]):
        raise Refused("a request is a file whose name is letters, digits and dashes, ending in .json")
    data = read_json(path, "request")
    if not isinstance(data, dict) or set(data) != {"card", "text", "source", "mentions"}:
        raise Refused("the request must have exactly 'card', 'text', 'source' and 'mentions'")
    if not isinstance(data["card"], str) or not CARD_REF.fullmatch(data["card"]):
        raise Refused("'card' is the card's id (24 characters) or its short link (8 characters). A title is not accepted")
    text = data["text"]
    if not good_text(text):
        raise Refused("'text' is the comment: 1 to %d characters, lines ended by a plain line break, no spaces at the end of a line or of the text, and no unseen characters" % MAX_TEXT)
    private = looks_private(text)
    if private:
        raise Refused("THE TEXT HOLDS SOMETHING THAT LOOKS LIKE A SECRET: %s, on line %d of the text. A comment can be read by everyone on the board. "
                      "It is not repeated here. Take it out, or if it is not a secret, reword it so that it does not have that shape" % private)
    declared = data["mentions"]
    if not isinstance(declared, list) or len(declared) > MAX_MENTIONS or not all(isinstance(n, str) and USERNAME.fullmatch(n) for n in declared) or len(set(declared)) != len(declared):
        raise Refused("'mentions' is a list of up to %d usernames, in small letters without the @, each once. For a comment that mentions nobody it is []" % MAX_MENTIONS)
    found = mentions_in(text)
    groups = [n for n in found if n in GROUP_MENTIONS] + [n for n in declared if n in GROUP_MENTIONS]
    if groups:
        raise Refused("THE TEXT MENTIONS @%s, which notifies a whole group of people. This workflow does not do that. Mention the people by name, or post it by hand" % groups[0])
    undeclared, unused = [n for n in found if n not in declared], [n for n in declared if n not in found]
    if undeclared:
        raise Refused("THE TEXT HOLDS A MENTION THE REQUEST DOES NOT DECLARE: @%s. A mention notifies that person. Every @name in the text must be listed in 'mentions', "
                      "so that nobody is notified without the request saying so. An @ followed by a name is counted wherever it stands, an email address included" % ", @".join(undeclared))
    if unused:
        raise Refused("'mentions' lists %s, and the text does not mention them" % ", ".join(unused))
    source = read_source(data["source"], path, text)
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    return {"name": name[:-5], "card": data["card"], "text": text, "origin": source, "mentions": list(declared), "source": name, "source_sha": sha}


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
    status, body = conn.get("/cards/%s" % ref, {"fields": "name,idBoard,idList,closed,shortLink,idMembers"})
    if status == 401:
        raise Refused("Trello rejected the key or the token (401), or this token may not see the card")
    if status in (400, 403, 404):
        raise Refused("Trello answered %d for the card %s. It does not exist, or this token's member may not see it" % (status, quoted(ref)))
    ok = (status == 200 and isinstance(body, dict) and all(isinstance(body.get(k), str) and TRELLO_ID.fullmatch(body[k]) for k in ("id", "idBoard", "idList"))
          and isinstance(body.get("shortLink"), str) and re.fullmatch(r"[A-Za-z0-9]{8}", body["shortLink"]) and isinstance(body.get("closed"), bool)
          and isinstance(body.get("idMembers"), list) and all(isinstance(m, str) and TRELLO_ID.fullmatch(m) for m in body["idMembers"]) and len(set(body["idMembers"])) == len(body["idMembers"]))
    if not ok or ref not in (body["id"], body["shortLink"]):
        raise Refused("Trello's answer for the card %s could not be used (status %d)" % (quoted(ref), status))
    return {"id": body["id"], "short": body["shortLink"], "board_id": body["idBoard"], "list_id": body["idList"], "closed": body["closed"], "title": clean_line(body.get("name"), 100), "members": list(body["idMembers"])}


def read_board(conn, board_id):
    status, body = conn.get("/boards/%s" % board_id, {"fields": "name,closed,prefs,idOrganization"})
    prefs = body.get("prefs") if status == 200 and isinstance(body, dict) else None
    level = prefs.get("permissionLevel") if isinstance(prefs, dict) else None
    may = prefs.get("comments") if isinstance(prefs, dict) else None
    if (not isinstance(body, dict) or body.get("id") != board_id or not isinstance(body.get("closed"), bool) or level not in ("private", "org", "enterprise", "public")
            or not (may == "disabled" or may in MAY_COMMENT)):
        raise Refused("Trello did not give the card's board with its visibility and who may comment on it (status %d), so nothing is assumed" % status)
    org = body.get("idOrganization")
    return {"id": board_id, "closed": body["closed"], "name": clean_line(body.get("name"), 80), "visibility": level, "may_comment": may,
            "workspace": org if isinstance(org, str) and TRELLO_ID.fullmatch(org) else None}


def read_list(conn, list_id, board_id):
    status, body = conn.get("/lists/%s" % list_id, {"fields": "name,closed,idBoard"})
    if status != 200 or not isinstance(body, dict) or body.get("id") != list_id or body.get("idBoard") != board_id or not isinstance(body.get("closed"), bool):
        raise Refused("Trello did not give the card's list as a list of the card's board (status %d), so nothing is assumed" % status)
    return {"id": list_id, "closed": body["closed"], "name": clean_line(body.get("name"), 80)}


def read_people(conn, board):
    """Everyone on the board: [{"id", "username", "role", "kind", "outside"}]. `kind` is "full member", "observer",
    "guest" or "not active". `outside` is True for someone on the board who is not an active member of its
    workspace (a guest, whatever their role), False for someone who is, None if that could not be told. Also how the
    workspace's list fared: "read", "not readable", or "none" for a board in no workspace."""
    status, body = conn.get("/boards/%s/memberships" % board["id"], {"filter": "all", "member": "true", "member_fields": "username"})
    if status != 200 or not isinstance(body, list) or not body:
        raise Refused("Trello did not give the board's memberships (status %d), so it is not known who could read a comment. Nothing is assumed" % status)
    inside, workspace = None, "none"
    if board["workspace"]:
        workspace = "not readable"
        org_status, org = conn.get("/organizations/%s/memberships" % board["workspace"], {"filter": "all"})
        if org_status == 200 and isinstance(org, list) and org and all(isinstance(row, dict) and isinstance(row.get("idMember"), str) for row in org):
            inside, workspace = set(row["idMember"] for row in org if row.get("deactivated") is not True), "read"      # someone switched off in the workspace is not counted as inside it
    people = []
    for row in body:
        member = row.get("member") if isinstance(row, dict) else None
        name = member.get("username") if isinstance(member, dict) else None
        ok = (isinstance(row, dict) and isinstance(row.get("idMember"), str) and TRELLO_ID.fullmatch(row["idMember"]) and isinstance(name, str) and USERNAME.fullmatch(name)
              and row.get("memberType") in ("admin", "normal", "observer") and isinstance(row.get("deactivated"), bool))
        if not ok:
            raise Refused("Trello's list of the board's members could not be read, so it is not known who could read a comment or who a mention would notify")
        outside = None if inside is None else row["idMember"] not in inside
        kind = "not active" if row["deactivated"] else "observer" if row["memberType"] == "observer" else "guest" if outside else "full member"
        people.append({"id": row["idMember"], "username": name, "role": row["memberType"], "kind": kind, "outside": outside})
    if len(set(p["id"] for p in people)) != len(people) or len(set(p["username"] for p in people)) != len(people):
        raise Refused("Trello's list of the board's members names one member twice, so nothing is assumed")
    return people, workspace


def audience(card, board, people, workspace, me):
    """Who can read a comment on the card, and who is told of one without being mentioned. Counts and one short code
    each; nobody's name or id."""
    active = [p for p in people if p["kind"] != "not active"]
    readers = {"visibility": board["visibility"], "people": len(active), "observers": sum(1 for p in active if p["kind"] == "observer"),
               "guests": sum(1 for p in active if p["outside"]) if workspace == "read" else None, "workspace": workspace,
               "not_full": sum(1 for p in active if p["kind"] == "observer" or p["outside"]),
               "who": sha_of(canonical(sorted([p["id"], p["kind"], p["outside"]] for p in people)))[:16]}
    by_id = {p["id"]: p for p in people}
    on_card = [by_id.get(member) for member in card["members"] if member != me]
    told = {"card_members": len(on_card), "observers": sum(1 for p in on_card if p and p["kind"] == "observer"),
            "guests": sum(1 for p in on_card if p and p["kind"] != "not active" and p["outside"]) if workspace == "read" else None,
            "unknown": sum(1 for p in on_card if p is None or p["kind"] == "not active"), "who": sha_of(canonical(sorted(m for m in card["members"] if m != me)))[:16]}
    return readers, told


def read_comments(conn, card_id):
    """The card's comments as Trello has them NOW, oldest first: [{"id", "text", "by"}], and whether there may be more
    than were read. A comment that came with the card when it was copied from another is one of them."""
    status, body = conn.get("/cards/%s/actions" % card_id, {"filter": ",".join(COMMENT_KINDS), "limit": str(READ_LIMIT), "fields": "type,date,data,idMemberCreator", "memberCreator": "false"})
    if status != 200 or not isinstance(body, list):
        raise Refused("Trello did not give the card's comments (status %d), so the check for a comment already posted cannot be made" % status)
    found = []
    for raw in body:
        data = raw.get("data") if isinstance(raw, dict) else None
        on_card = data.get("card") if isinstance(data, dict) else None
        ok = (isinstance(raw, dict) and raw.get("type") in COMMENT_KINDS and isinstance(raw.get("id"), str) and TRELLO_ID.fullmatch(raw["id"]) and isinstance(raw.get("date"), str)
              and isinstance(raw.get("idMemberCreator"), str) and TRELLO_ID.fullmatch(raw["idMemberCreator"]) and isinstance(data, dict) and isinstance(data.get("text"), str)
              and isinstance(on_card, dict) and on_card.get("id") == card_id)
        if not ok:
            raise Refused("Trello's list of the card's comments could not be read, so the check for a comment already posted cannot be made")
        found.append({"id": raw["id"], "text": data["text"], "by": raw["idMemberCreator"], "date": raw["date"]})
    if len(set(c["id"] for c in found)) != len(found):
        raise Refused("Trello's list of the card's comments names one comment twice, so nothing is assumed")
    found.sort(key=lambda c: (c["date"], c["id"]))
    return [{"id": c["id"], "text": c["text"], "by": c["by"]} for c in found], len(found) >= READ_LIMIT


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
        reasons.append("this token may not write to this board. A comment sent with it would be refused by Trello. A write needs a token made with write scope")
    return facts, reasons


# ---------------------------------------------------------------- what a request means


def state_of(comments):
    """One short code for a card's comments as Trello has them: each one's id, text and writer, in order. Any change changes it."""
    return sha_of(canonical([[c["id"], c["text"], c["by"]] for c in comments]))[:16]


def build_proposal(conn, request, allowlist_path):
    """The one place that decides what a request means. The preview shows its result; confirm compares with it.
    Returns (proposal, what was read)."""
    allowed, note = load_allowlist(allowlist_path)
    me = read_me(conn)
    card = read_card(conn, request["card"])
    if card["board_id"] not in allowed:
        raise Refused("the card %s is on the board %s, which is not on the sandbox allowlist (%s). This workflow writes only to a board listed there"
                      % (card["short"], card["board_id"], os.path.basename(allowlist_path)))
    board, column = read_board(conn, card["board_id"]), read_list(conn, card["list_id"], card["board_id"])
    if card["closed"] or board["closed"] or column["closed"]:
        raise Refused("the card %s is %s. Nothing is posted on it" % (card["short"], "archived" if card["closed"] else "on a closed board" if board["closed"] else "in an archived list"))
    if board["visibility"] == "public":
        raise Refused("THE BOARD IS PUBLIC. Anyone on the internet can read a comment on it, and search engines can keep it. This workflow does not post on a public board")
    if board["may_comment"] == "disabled":
        raise Refused("COMMENTING IS TURNED OFF ON THIS BOARD. Trello would refuse the comment")
    people, workspace = read_people(conn, board)
    mine = [p for p in people if p["id"] == me]
    role = mine[0]["role"] if len(mine) == 1 and mine[0]["kind"] != "not active" else "not an active member"
    facts, reasons = check_token(conn, board["id"], me)
    facts["role"], facts["board_lets"] = role, board["may_comment"]
    if role not in ("admin", "normal"):
        reasons.insert(0, "the token's member is %s of the board, and only an ordinary member or an admin may comment with this workflow" % ("an observer" if role == "observer" else role))
    if reasons:
        raise Refused("; ".join(reasons))
    by_name = {p["username"]: p for p in people}
    notified = []
    for name in request["mentions"]:
        person = by_name.get(name)
        if person is None or person["kind"] == "not active":
            raise Refused("THE TEXT MENTIONS @%s, WHO IS NOT AN ACTIVE MEMBER OF THIS BOARD. Whether Trello would notify them is not known from here, so it is not posted. "
                          "A username is matched exactly" % name)
        notified.append({"username": name, "kind": person["kind"], "outside": person["outside"], "self": person["id"] == me})
    comments, capped = read_comments(conn, card["id"])
    if capped:
        raise Refused("the card has %d comments or more, which is as many as this workflow reads. With older ones unread it could not say that the comment is not there already, "
                      "or that nothing else changed. Post on this card by hand" % READ_LIMIT)
    readers, told = audience(card, board, people, workspace, me)
    same_mine = [c["id"] for c in comments if c["by"] == me and tidy(c["text"]) == tidy(request["text"])]
    same_others = sum(1 for c in comments if c["by"] != me and tidy(c["text"]) == tidy(request["text"]))
    proposal = {"request": request["name"], "source": request["source"], "source_sha": request["source_sha"], "allowlist": note, "member": me,
                "board_id": board["id"], "list_id": column["id"], "card": {"id": card["id"], "short": card["short"]},
                "text": request["text"], "origin": request["origin"], "notified": notified, "told": told, "readers": readers,
                "comments": {"count": len(comments), "state": state_of(comments), "capped": capped},
                "action": "present" if same_mine else "post", "present": same_mine, "same_by_others": same_others, "permission": facts}
    return proposal, {"card": card, "board": board, "list": column, "people": people, "comments": comments}


def snapshot(read):
    """One short code for everything Trello returned of the card's comments."""
    return state_of(read["comments"])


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


def origin_lines(origin):
    if origin["kind"] == "written":
        return ["WHERE THE TEXT CAME FROM: the request says it was WRITTEN FOR THIS COMMENT. This workflow cannot check that. If it is in fact",
                "  taken from notes, a chat, another card or an assistant's working, stop here."]
    return ["WHERE THE TEXT CAME FROM: IT WAS CARRIED FROM A FILE, %s (sha256 %s). The file holds it word for word." % (quoted(origin["path"]), origin["sha256"][:16]),
            "  IT WAS WRITTEN SOMEWHERE ELSE, FOR ANOTHER PURPOSE. READ IT AS THE PEOPLE BELOW WOULD, for anything private, before confirming."]


def readers_lines(readers):
    where = {"private": "private: the people on it can read it, and so may the admins of its workspace", "org": "visible to everyone in its workspace, on the board or not",
             "enterprise": "visible to everyone in its organisation, on the board or not"}[readers["visibility"]]
    lines = ["WHO CAN READ IT: everyone on the board. The board is %s." % where,
             "  People on the board: %d. Observers, who can read and not change: %d." % (readers["people"], readers["observers"])]
    if readers["workspace"] == "not readable":
        lines.append("  GUESTS (on the board and not in its workspace): COULD NOT BE TOLD APART. Trello did not give the workspace's list of members.")
    elif readers["workspace"] == "none":
        lines.append("  GUESTS: the board is in no workspace, so nobody on it is a guest of one. Everyone on it was invited to it by name.")
    else:
        lines.append("  Guests, who are on the board and not in its workspace: %d. An observer who is a guest is counted in both." % readers["guests"])
    if readers["not_full"]:
        lines.append("  THIS BOARD IS SHARED WITH %s. They can read this comment." % ("1 PERSON WHO IS NOT A FULL MEMBER" if readers["not_full"] == 1 else "%d PEOPLE WHO ARE NOT FULL MEMBERS" % readers["not_full"]))
    lines.append("  Not read by this tool: whether the board has an invite link, and Power-Ups or integrations that copy comments elsewhere.")
    return lines


def what_they_are(person):
    kind = {"full member": "a full member of the board", "observer": "AN OBSERVER of the board", "guest": "A GUEST: on the board and not in its workspace"}[person["kind"]]
    return kind + (", AND A GUEST: not in its workspace" if person["kind"] == "observer" and person["outside"] else "")


def notified_lines(notified):
    if not notified:
        return ["WHO IS NOTIFIED BY A MENTION: nobody. The text holds no @ followed by a name."]
    lines = ["WHO IS NOTIFIED BY A MENTION: %s. Each is declared in the request and is on this board:" % ("1 person" if len(notified) == 1 else "%d people" % len(notified))]
    for person in notified:
        lines.append("  @%s: %s%s" % (person["username"], what_they_are(person), " (this is the token's own member)" if person["self"] else ""))
    return lines


def told_lines(told):
    lines = ["WHO ELSE IS TOLD, WITHOUT A MENTION: Trello tells the members of a card, and anyone watching the card, its list or its board,",
             "  about a new comment, often by email with the text in it. That is Trello's documented behaviour; this tool does not test it.",
             "  Members of this card, other than the token's member: %d.%s" % (told["card_members"], "" if not told["card_members"] else " Observers among them: %d. Guests: %s.%s" % (
                 told["observers"], "could not be told apart" if told["guests"] is None else told["guests"], " NOT ACTIVE ON THE BOARD, OR NOT ON IT: %d." % told["unknown"] if told["unknown"] else "")),
             "  WHO IS WATCHING CANNOT BE READ: Trello does not give other people's watch settings. Take it that people are."]
    return lines


# ---------------------------------------------------------------- preview


def cmd_preview(args, conn):
    request = read_request(args.request)
    proposal, read = build_proposal(conn, request, args.allowlist)
    before = snapshot(read)
    again, read_again = build_proposal(conn, request, args.allowlist)
    after = snapshot(read_again)
    if after != before or canonical(again) != canonical(proposal):
        raise Refused("the card's comments, or the people on the board, changed in Trello while the preview was being made. Preview again")
    posting, facts, comments = proposal["action"] == "post", proposal["permission"], read["comments"]
    names_of = {p["id"]: p["username"] for p in read["people"]}
    say("PREVIEW. Nothing has been written." if posting else "NOTHING TO POST. Nothing has been written.")
    say("")
    head(proposal, read)
    say("Request:    %s, sha256 %s." % (proposal["source"], proposal["source_sha"][:16]))
    say("")
    say("THE COMMENT, exactly. %d characters, %s:" % (len(proposal["text"]), plural(proposal["text"].count("\n") + 1, "line")))
    long_lines = False
    for line in proposal["text"].split("\n"):
        say("    | %s" % line[:SHOWN_WIDTH])
        for at in range(SHOWN_WIDTH, len(line), SHOWN_WIDTH):       # every row of the comment begins with a mark, so that its own words cannot pass for a line of this preview
            say("    > %s" % line[at:at + SHOWN_WIDTH])
            long_lines = True
    if long_lines:
        say("  A row that begins with > continues the line above it: a line longer than %d characters is shown on more than one row." % SHOWN_WIDTH)
    say("")
    for line in notified_lines(proposal["notified"]) + told_lines(proposal["told"]):
        say(line)
    card_people = [names_of.get(m, "someone not on the board") for m in read["card"]["members"] if m != proposal["member"]]
    if card_people:
        shown = "  They are, on screen only: %s" % ", ".join("@" + name if name in names_of.values() else name for name in card_people)
        say(shown, "  They are, on screen only: " + NOT_SAVED % (len(shown) - 28))
    say("")
    for line in origin_lines(proposal["origin"]) + [""] + readers_lines(proposal["readers"]):
        say(line)
    say("")
    say("THE CARD'S COMMENTS AS TRELLO HAS THEM NOW: %d. The latest %d, oldest first. They are other people's text: shown, and not saved." % (len(comments), min(SHOWN_RECENT, len(comments))))
    for c in comments[-SHOWN_RECENT:]:
        who = "the token's member" if c["by"] == proposal["member"] else "@" + names_of[c["by"]] if c["by"] in names_of else "someone no longer on the board"
        shown = "  %s, by %s: %s" % (c["id"], who, clean_line(c["text"], 100))
        say(shown, "  %s, by %s: %s" % (c["id"], "the token's member" if c["by"] == proposal["member"] else "[someone else: shown on screen and not saved]", NOT_SAVED % len(c["text"])))
    if not comments:
        say("  (there are none)")
    say("")
    if posting:
        say("THE CHANGE, exactly: one new comment on card id %s, with the text above. Exactly what is sent to Trello, and nothing else:  text = the text above" % proposal["card"]["id"])
    else:
        say("THE TOKEN'S MEMBER HAS ALREADY POSTED THIS COMMENT ON THIS CARD, as comment id %s. It is not posted again." % ", ".join(proposal["present"]))
        say("  Texts are compared tidied: capitals, spacing, line breaks and look-alike characters do not count.")
    if proposal["same_by_others"]:
        say("  THE SAME WORDS HAVE BEEN POSTED ON THIS CARD BY SOMEONE ELSE, %s. That does not stop this post. Judge whether it should."
            % ("once" if proposal["same_by_others"] == 1 else "%d times" % proposal["same_by_others"]))
    say("")
    scope_line = "The token:  it belongs to member id %s. Write scope for this board: %s. Read: %s. It expires: %s."
    scope = ("yes" if facts["token_write"] else "NO", "yes" if facts["token_read"] else "NO", facts["token_expires"])
    say(scope_line % ((proposal["member"],) + scope), scope_line % (("[an account's id: shown on screen and not saved]",) + scope))
    say("Permission check, asked of Trello: the token's member is on this board as: %s. The board lets these comment: %s." % (facts["role"], MAY_COMMENT[facts["board_lets"]]))
    say("Duplicate check, made against the card's comments as Trello returned them for this preview (the requests are listed below; this tool reads")
    say("  no saved copy of a card): comments by the token's member with this text, tidied: %d. By anyone else: %d." % (len(proposal["present"]), proposal["same_by_others"]))
    say("Where Trello cannot check: Trello does not refuse a second comment with the same text, and its request to post one has no")
    say("  'only if there is none like it' condition. The confirmation reads the card's comments again just before the write and stops")
    say("  if they are not exactly what this preview saw. After the write it counts the new comments.")
    say("")
    say("Snapshot of the card's comments, as Trello returned them, before the preview: %s" % before)
    say("Snapshot of the card's comments, as Trello returned them, after the preview:  %s" % after)
    say("The two are the same. Trello is unchanged, as far as two reads can show. A snapshot is of every comment read:")
    say("  its id, its text and who wrote it.")
    requests_line(conn)
    say("")
    if not posting:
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
    say("Nothing has been written. To post this comment, a person who has read this preview confirms it by its fingerprint.")
    say("The fingerprint is a checksum, not a secret: that a person read this is a rule for whoever runs the tool, and is not checked by it.")
    return 0


# ---------------------------------------------------------------- confirm


def good_record(record):
    """Whether a saved preview's proposal, or a saved write, names things in the shapes this tool writes. A record is
    read from a file, and a file can be edited."""
    try:
        ids = [record["board_id"], record["list_id"], record["card"]["id"], record["member"]]
        return (all(isinstance(value, str) and TRELLO_ID.fullmatch(value) for value in ids) and re.fullmatch(r"[A-Za-z0-9]{8}", record["card"]["short"]) is not None
                and good_text(record["text"]))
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
    if before["origin"] != now["origin"]:
        said.append("the file the text is said to come from is not the file the preview read")
    if before["readers"] != now["readers"] or before["notified"] != now["notified"] or before.get("told") != now["told"]:
        said.append("WHO CAN READ THE COMMENT, OR WHO IS TOLD OF IT, HAS CHANGED SINCE THE PREVIEW: someone has joined or left the board or the card, changed role, or the board's visibility has changed")
    if before["comments"]["state"] != now["comments"]["state"]:
        said.append("THE CARD'S COMMENTS HAVE CHANGED SINCE THE PREVIEW: it had %d then and has %d now, or one was edited%s"
                    % (before["comments"]["count"], now["comments"]["count"], ". THE COMMENT ASKED FOR IS THERE NOW, so it is not posted" if before["action"] == "post" and now["action"] == "present" else ""))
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


def confirm_claimed(args, conn, request, code, name, claim):
    preview_file, saved, made, status = read_preview_record(args.state, code)      # read AFTER the claim
    if status != "open":
        raise Refused("the preview %s has been used (recorded as '%s'). A fingerprint is used once. Preview again: a comment that is "
                      "there will be found, and not posted again" % (code, status))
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
    card_id, text, me = proposal["card"]["id"], proposal["text"], proposal["member"]

    say("CONFIRMATION for preview %s, given by: %s (the name given with the confirmation)." % (code, name))
    say("")
    head(proposal)
    say("")
    say("Checked in this run, before writing. The run stops at the first check that fails, so each line below was passed:")
    say("  the preview is %s old, and the limit is %d: ok" % (plural(int(age.total_seconds() // 60), "minute"), LIMIT_MINUTES))
    say("  what the saved preview holds still matches its fingerprint, and it is marked as not used: ok")
    say("  the request, worked out again against Trello, is exactly what the preview showed: ok")
    say("  the card's board is on the sandbox allowlist, and is not public: ok")
    say("  the people on the board, the card's members, and who the comment would notify, are as the preview showed: ok")
    say("  the token may write to this board, and its member may comment: ok")
    say("  the card's comments are exactly as the preview saw them: the same %s, texts and writers: ok" % plural(proposal["comments"]["count"], "comment"))
    say("")

    result = {"fingerprint": saved["fingerprint"], "confirmed_by": name, "confirmed_at": stamp(confirmed), "preview_made_at": saved["made_at"],
              "source": proposal["source"], "source_sha": proposal["source_sha"], "board_id": proposal["board_id"], "list_id": proposal["list_id"], "card": proposal["card"],
              "member": me, "text": text, "origin": proposal["origin"], "notified": proposal["notified"], "status": "sending", "comment_id": None, "written_at": None, "read_back": None}
    written_file = os.path.join(args.state, "written", code + ".json")
    if not holds(claim):
        raise Refused("this run's claim on the request has been taken by another run, so it sends nothing")

    def look(card_too=False):
        """The card's comments as Trello has them now. Before the write, the card and its board too: the card must
        still be on the board and in the list the preview showed, and not archived, and who can read the comment and
        who is told of it must be what the preview showed."""
        if card_too:
            card = read_card(conn, card_id)
            if (card["board_id"], card["list_id"], card["closed"]) != (proposal["board_id"], proposal["list_id"], False):
                raise Refused("THE CARD IS NOT WHERE THE PREVIEW FOUND IT: it has been moved to another board or list, or archived, since this run began its checks")
            board = read_board(conn, card["board_id"])
            people, workspace = read_people(conn, board)
            if board["closed"] or board["may_comment"] != proposal["permission"]["board_lets"] or audience(card, board, people, workspace, me) != (proposal["readers"], proposal["told"]):
                raise Refused("WHO CAN READ THE COMMENT, OR WHO IS TOLD OF IT, CHANGED WHILE THIS RUN WAS MAKING ITS CHECKS: someone joined or left the board or the card, or the board's settings changed")
        return [(c["id"], c["text"], c["by"]) for c in read_comments(conn, card_id)[0]]

    base = [(c["id"], c["text"], c["by"]) for c in read["comments"]]
    try:
        now_there = look(card_too=True)             # the last read before the write
    except Refused as gone:
        raise Refused("just before the write: %s. Nothing was sent" % gone)
    if now_there != base:
        raise Refused("just before the write, the card's comments were not what the preview saw. Someone has commented, edited or deleted. Nothing was sent")
    known = set(row[0] for row in now_there)
    saved["state"] = "writing"
    save_json(preview_file, saved)
    save_json(written_file, result)            # written down BEFORE the request goes
    say("Confirmed at %s. The write below is made by this same run of the command." % stamp(confirmed))
    say("")
    current = {"answered_id": None, "sent": False}
    try:
        answered, body = None, {}
        current["sent"] = True
        try:
            answered, body = conn.post_comment(card_id, text)
        except (OSError, TimeoutError) as err:
            say("The write was sent and NO ANSWER came back (%s). It was not sent again. Reading the card to see:" % type(getattr(err, "reason", err)).__name__)
        accepted = answered == 200
        answered_id = body.get("id") if accepted and isinstance(body, dict) and isinstance(body.get("id"), str) and TRELLO_ID.fullmatch(body["id"]) else None
        current["answered_id"] = answered_id
        if answered_id:
            say("Trello answered 200, and gave the new comment the id %s." % answered_id)
        after = look()
        new = [row for row in after if row[0] not in known]
        for _ in range(READ_AGAIN):
            if not accepted or new:
                break
            say("Trello accepted the write and the card does not show the comment yet. Reading it again in %d seconds. The write is not sent again." % PAUSE_SECONDS)
            pause()
            after = look()
            new = [row for row in after if row[0] not in known]
        if answered is not None and not accepted:
            current["sent"] = False
            if answered in REFUSALS and not new:
                result["status"] = "Trello refused it (%d) and nothing was written" % answered
                raise NotWritten("Trello answered %d to the write, and read back afterwards the card has no new comment, so it was not posted. "
                                 "What Trello said in refusing is not repeated here" % answered)
            result["status"] = "sent, and Trello answered %d" % answered
            raise NeedsLooking("Trello answered %d to the write. Read back afterwards, the card has %s. IT IS NOT KNOWN whether this run posted one. Look at the card"
                               % (answered, plural(len(new), "new comment")))
        if len(new) != 1 or (answered_id and new[0][0] != answered_id):
            current["sent"] = False
            result.update(status="sent%s, and read back as %d new comment%s%s" % (", and Trello gave it the id %s" % answered_id if answered_id else "", len(new), "" if len(new) == 1 else "s",
                                                                                  ", which has another id" if len(new) == 1 else ""), comment_id=answered_id)
            raise NeedsLooking("the write was sent%s, and read back afterwards the card has %s%s. One was wanted, and it should be the one Trello answered with. %s"
                               % (" and Trello accepted it%s" % (", giving the new comment the id %s" % answered_id if answered_id else "") if accepted else " and no answer came",
                                  plural(len(new), "new comment"), " (comment id %s)" % ", ".join(row[0] for row in new) if new else "",
                                  "IT IS NOT KNOWN whether the comment will still arrive. Preview again in a minute: a comment that is there will be found" if not new
                                  else "Someone else may have commented at the same moment. Look at the card"))
        comment_id, got_text, got_by = new[0]
        if not answered_id and (got_by != me or got_text != text):          # no id came back, so only its text and its writer could say it is this run's
            current["sent"] = False
            result.update(status="sent, no id came back, and the one new comment on the card is not this run's", comment_id=None)
            raise NeedsLooking("the write was sent and Trello gave no id for a new comment. Read back afterwards, the card has one new comment (comment id %s), and it is NOT THIS RUN'S: "
                               "it has another writer or another text. Someone else commented at that moment. IT IS NOT KNOWN whether this run's comment will still arrive. "
                               "Do not delete that comment. Preview again in a minute" % comment_id)
        result.update(status="written", comment_id=comment_id, written_at=stamp(now_utc()))
        save_json(written_file, result)        # kept at once, so that the new comment's id is not lost
        current["sent"] = False
        say("WRITTEN to Trello: comment id %s.%s" % (comment_id, "" if accepted else " No answer came to the write; the comment was found by reading the card."))
        say("")
        say("Read back from Trello after the write, from the card's comments:")
        same_mine = sum(1 for row in after if row[2] == me and tidy(row[1]) == tidy(text))
        card = read_card(conn, card_id)
        checks = [("the text of comment id %s is exactly the text previewed, %s and %s" % (comment_id, plural(len(text), "character"), plural(text.count("\n") + 1, "line")), got_text == text),
                  ("its writer is the token's member, the expected author", got_by == me),
                  ("the card's comments are what the preview saw, plus this one, and nothing else", after == base + [new[0]]),
                  ("comments on the card by the token's member with this text, tidied: %d. One is wanted" % same_mine, same_mine == 1),
                  ("the card is still on the board and in the list the preview showed, and is not archived", (card["board_id"], card["list_id"], card["closed"]) == (proposal["board_id"], proposal["list_id"], False))]
        for what, ok in checks:
            say("  %s: %s" % (what, "yes" if ok else "NO"))
        result["read_back"] = [[what, ok] for what, ok in checks]
        save_json(written_file, result)
        if not all(ok for _, ok in checks):
            raise NeedsLooking("the comment was posted as comment id %s, and it does not read back as asked. See the lines marked NO" % comment_id)
    except (Refused, NeedsLooking, KeyboardInterrupt, Exception) as stopped:
        if current["sent"]:                         # a write was sent and the run stopped before it was read back
            result.update(status="sent%s, and NOT READ BACK" % (", and Trello accepted it and gave it the id %s" % current["answered_id"] if current["answered_id"] else ""),
                          comment_id=current["answered_id"])
        saved["state"] = "stopped part way"
        try:
            save_json(written_file, result)
            save_json(preview_file, saved)
        except OSError:
            pass
        if conn.posted() and not isinstance(stopped, NotWritten):
            say("")
            finish(args, result)                     # what is and is not known is recorded, whatever stopped the run
            if isinstance(stopped, Refused):
                raise NeedsLooking("a write was sent, and a step after it could not be done: %s" % stopped)
        raise
    saved["state"] = "written"
    save_json(preview_file, saved)
    say("")
    finish(args, result)
    say("")
    requests_line(conn)
    say("")
    say("ALL DONE: the comment was posted once, and reads back as asked.")
    return 0


def result_lines(result):
    back, origin = result["read_back"], result["origin"]
    return ["Board id: %s, on the sandbox allowlist" % result["board_id"],
            "List id: %s" % result["list_id"],
            "Card id: %s (short link %s)" % (result["card"]["id"], result["card"]["short"]),
            "Request: %s (file sha256 %s)" % (result["source"], result["source_sha"]),
            "Identifier of what was created: Trello comment (action) id %s. Status: %s" % (result["comment_id"] or "none", result["status"]),
            "The comment's text: %s, sha256 %s" % (plural(len(result["text"]), "character"), sha_of(result["text"])),
            "Where the text came from: %s" % ("written for this comment, by the request's own statement" if origin["kind"] == "written" else "carried from the file %s (sha256 %s)" % (quoted(origin["path"]), origin["sha256"])),
            "Mentions, each of which notifies that person: %s" % (", ".join("@%s (%s)" % (p["username"], p["kind"]) for p in result["notified"]) or "none"),
            "Written at: %s" % (result["written_at"] or "not written by this run"),
            "Confirmed by: %s, at %s" % (result["confirmed_by"], result["confirmed_at"]),
            "Preview: fingerprint %s, made %s" % (result["fingerprint"][:12], result["preview_made_at"]),
            "Read back from the card after the write: %s" % ("as asked: the same text, by the expected author, once" if back and all(ok for _, ok in back)
                                                               else ("not read back by this run" if not back else "NOT as asked. See the run's output")),
            "To reverse: delete comment id %s on the card in Trello, by hand. This workflow does not delete comments. A notification already sent is not unsent" % (result["comment_id"] or "none")]


def finish(args, result):
    lines = result_lines(result)
    say("RESULT RECORD")
    for line in lines:
        say("  " + line)
    if getattr(args, "result", None):
        PENDING["result"] = (args.result, "\n".join(["# Result record: one comment posted on a Trello card", ""] + ["- " + line for line in lines]) + "\n")
        say("")
        say("The result record is to be saved as Markdown where --result said, once this output has been searched for credentials.")


OWN_FILES = {      # how each kind of file this tool saves begins. A file that is there and begins otherwise is not written over
    "log": re.compile(rb"(PREVIEW\. Nothing has been written\.|NOTHING TO POST\. Nothing has been written\.|CONFIRMATION for preview [0-9a-f]{12}, given by: |"
                      rb"COMMENT CHECK for the write of preview |TEST CLOCK: pretending it is |\nREFUSED: |\nA PERSON NEEDS TO LOOK: )"),
    "result": re.compile(rb"# Result record: one comment posted on a Trello card\n"),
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
    folder, if it is the request or the allowlist, if two of them are one file, or if a file is already there that
    does not begin as this tool's own file of that kind begins."""
    places = [(kind, getattr(args, option, None), "--" + option) for kind, option in (("log", "log"), ("result", "result")) if getattr(args, option, None)]
    inputs = [path for path in (getattr(args, "request", None), getattr(args, "allowlist", None)) if path]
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
    handle, tmp = tempfile.mkstemp(prefix=".comment-", suffix=".tmp", dir=os.path.dirname(os.path.abspath(path)))      # a new file of this run's own, never one that was waiting there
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
        comment_id = result["comment_id"]
        if not good_record(result) or not (comment_id is None or (isinstance(comment_id, str) and TRELLO_ID.fullmatch(comment_id))) or not isinstance(result["status"], str):
            raise ValueError("not a record of a write")
    except FileNotFoundError:
        raise Refused("there is no record of a write for the fingerprint %s" % code)
    except (OSError, ValueError, KeyError, TypeError):
        raise Refused("the record of the write %s cannot be read" % code)
    say("COMMENT CHECK for the write of preview %s. Nothing is written by this command." % code)
    say("")
    say("Card:       card id %s (short link %s), on board id %s." % (result["card"]["id"], result["card"]["short"], result["board_id"]))
    comments, capped = read_comments(conn, result["card"]["id"])
    text, me = result["text"], result["member"]
    say("")
    if not comment_id:
        say("  No comment id is recorded for it (%s), so there is nothing to read back." % shown_status(result["status"]))
        good = False
    else:
        held = [c for c in comments if c["id"] == comment_id]
        same = sum(1 for c in comments if c["by"] == me and tidy(c["text"]) == tidy(text))
        checks = [("the card holds comment id %s%s" % (comment_id, " among its latest %d" % READ_LIMIT if capped else ""), len(held) == 1),
                  ("its text is exactly the text that was confirmed", bool(held) and held[0]["text"] == text),
                  ("its writer is the member whose token posted it, the expected author", bool(held) and held[0]["by"] == me),
                  ("comments on the card by that member with this text, tidied: %d. One is wanted" % same, same == 1)]
        good = True
        for what, ok in checks:
            say("  %s: %s" % (what, "yes" if ok else "NO"))
            good = good and ok
    say("")
    requests_line(conn)
    say("")
    say("FOUND: the comment is there, with the text that was confirmed, by the expected author, once." if good else "NOT AS ASKED: see above. The card's comments may have been changed since.")
    return 0 if good else 1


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
                raise NeedsLooking("a write was sent, and the run was then interrupted. A comment may have been posted")
            PENDING.clear()
            return refused("the run was interrupted before anything was sent")
        except Exception as failure:  # nothing may hide what was already sent
            if conn.posted():
                raise NeedsLooking("a write was sent, and the program then failed (%s). A comment may have been posted" % type(failure).__name__)
            PENDING.clear()
            return refused("the program failed before anything was sent (%s)" % type(failure).__name__)
    except NeedsLooking as problem:
        say("")
        say("A PERSON NEEDS TO LOOK: %s." % problem)
        if args.command == "confirm":
            say("Do not confirm again with this fingerprint. Preview again: it reads the card's comments and finds what is there.")
        return 2


def person_present(stream):
    """True if the run was started from a terminal. It keeps out a program that has none. It does not prove who typed."""
    try:
        return bool(stream.isatty())
    except (AttributeError, ValueError):
        return False


def main(argv=None):
    parser = argparse.ArgumentParser(description="Preview one comment for a card, with where its text came from and who it notifies, confirm, and read the card back.")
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
             % (" A WRITE WAS SENT TO TRELLO in this run. Preview again before doing anything else: it reads the card's comments." if wrote else ""))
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
