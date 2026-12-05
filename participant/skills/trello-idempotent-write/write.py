#!/usr/bin/env python3
"""Makes one card with its checklist and its labels on a Trello board, in several calls, so that an interruption part
way can be RESUMED and never makes a second card.

    write.py preview --source live|fake --request REQUEST.json --allowlist FILE --state DIR
    write.py confirm --source live|fake --request REQUEST.json --allowlist FILE --state DIR \
                     --fingerprint CODE --confirmed-by NAME [--stop-after N]

A REQUEST names one write by a KEY, and says what the card is to be:

    {"key": "pdf-export-test-1", "list": "80a000000000000000000001", "title": "Export report as PDF",
     "description": "", "checklist": {"name": "Done when", "items": ["First check", "Second check"]},
     "labels": ["green", "yellow"]}

THE KEY is a short name for this one write, chosen by the person who writes the request: 6 to 40 characters, words
of small letters and digits joined by single dashes, with a digit somewhere, such as pdf-export-test-1. It is stored
in two places.
  ON THE CARD: as the last line of the card's description, `gtq-write-key: KEY`. It is sent IN THE SAME CALL THAT
    CREATES THE CARD, so there is never a card of this workflow's without its key, not even for a moment.
  ON THIS COMPUTER: in the state folder, keys/KEY.json, with the board the write was begun on, the card's id once
    Trello has given it, and a line for each call saying when it was sent and what came back. The line is written
    BEFORE the call goes. This file is a note, not the truth. What Trello holds is the truth, and where the two
    disagree the run stops.

THE STEPS of a write, in order. Each is one call to Trello:
    1. create the card, in the list named, with its title and its description ending in the key line
    2. add the checklist to the card
    3. add each item to the checklist, one call each
    4. attach each label to the card, one call each
A label is named by its colour and must already be on the board, once. This workflow never creates a label.

HOW THE STATE OF EACH STEP IS FOUND. Every preview and every confirmation asks Trello, and reads no saved copy:
    the card        every card of the board, open and archived, is read, and each description is searched for the key
                    line. The card is the one card that has it.
    the checklist   the card's checklists are read. The step is done if exactly one has the name asked for.
    each item       done if that checklist holds exactly one item with exactly that text. Ticked or not.
    each label      done if the label's id is among the card's labels.
ONLY THE MISSING STEPS ARE DONE. If the card is there, no card is created.

WHEN IT CANNOT TELL, IT STOPS AND WRITES NOTHING. It ends with the words CANNOT TELL and exit code 2 when:
    the search could not be completed: Trello did not answer, the answer could not be read, or the board has as many
      cards as are read at once (1000), so that some may be unread;
    two or more cards carry the key;
    a card mentions the key in its description, and not as the whole key line;
    this computer's note says a card was created and no card on the board carries the key (it was deleted, moved
      to another board, or its key line was edited out);
    this computer's note says a call was sent and IT IS NOT KNOWN WHETHER TRELLO ACTED ON IT (no answer came, or an
      answer that does not say, or the run died before the answer), and Trello does not show the thing now. It may
      still arrive. However long ago that was, nothing is sent until a person has looked in Trello and, if it is not
      there, removed the note by hand. The workflow never decides for itself that a call did not happen;
    this computer's note says the write was begun on another board;
    the card answers by its id and is not yet among the board's cards;
    the card is found and DISAGREES WITH THE REQUEST: another title, another list, archived, a checklist or an item
      or a label the request does not have, the checklist or an item there twice, a text that differs only in
      capitals or spacing, or a key line for another key as well. The workflow does not repair a card. A person may have changed it on purpose.
There is no switch to go on anyway. A person looks at the card in Trello, puts it right or changes the request, and
previews again. ONLY A SEARCH THAT WAS COMPLETED AND FOUND NO CARD WITH THE KEY ALLOWS A CARD TO BE CREATED.

What a person may change on the card without stopping a rerun: the description, so long as the key line stays a
line of its own; and ticking an item. The preview says so when it sees either.

confirm   does the missing steps of one preview, named by its fingerprint, and only if all of this holds:
            a fingerprint and the confirming person's name are given;
            the saved preview is unaltered, unused and at most 15 minutes old;
            the request, worked out again against Trello, is exactly what the preview showed: the same card found
            or not found, and the same steps done and to do.
          Before EACH call Trello is read once more: before the card is created the board is searched for the key
          again; before every other step the card is read again, and must hold what the preview saw and what this
          run has added, and nothing else. After each call Trello is read back, and the one new thing must be the
          one Trello answered with.
          A CALL THAT GETS NO ANSWER IS NEVER SENT AGAIN. Trello is read: if the thing is there, once, the run goes
          on with it. If it is not there, the run stops, because it is not known whether it will still arrive, and
          no later preview offers that step until a person has looked (see above).
          This run's claim on the key is checked, and its time brought up to now, before every call.
          A RERUN AFTER AN INTERRUPTION IS A NEW PREVIEW AND A NEW CONFIRMATION. A fingerprint is used once.
          --stop-after N stops the run on purpose after N calls, as an interruption would. For tests and records.

What this cannot do. TRELLO HAS NO RULE AGAINST A SECOND CARD, CHECKLIST OR ITEM WITH THE SAME NAME, and its
requests have no "only if there is none like it" condition. Between this workflow's last read and its write, another
run on another computer with the same key could create the same card; two would then carry the key, and every later
run would stop and say so. One run at a time may confirm a key in one state folder. A run that was killed leaves
its claim behind: the next run sees that the program is no longer running and takes the claim over, saying so. If
that cannot be checked, a claim is taken over after ten minutes without a call. That every card of a board is returned when it
has fewer than 1000 is Trello's documented behaviour, taken on trust; a board with 1000 or more cannot be used.
THE NOTE ON THIS COMPUTER IS WHAT REMEMBERS A CALL THAT MAY HAVE HAPPENED. If the note is deleted, or another state
folder is used, while a card that was created has not yet shown among the board's cards, the search finds nothing
and A SECOND CARD IS CREATED. The same if the key line is edited out of the card, or the card is moved to another
board, and the note is lost too. Deleting the note is a person's deliberate act, after looking at the board.
A step added back after a person deleted it goes to the bottom: the order of items is not kept or checked.
Copying a card in Trello copies its key line, and every later run then stops because two cards carry the key.
Anyone who can write in the state folder can make, re-open or re-date a saved preview: the fingerprint is a
checksum, not a secret, and a program that can run the preview can read it and confirm. That a PERSON read the
preview is a rule for whoever runs this, not something the tool can know. The allowlist is the file named on the
command line.

TEXT THAT LOOKS LIKE A SECRET in the title, the description, the checklist's name or an item is refused before
Trello is asked anything. It is a list of shapes, not a guarantee.

Other people's text (the board's and the list's names, other cards, and whatever on the found card is not what the
request asked for) is shown on screen so that a person can check it. It is NOT saved, and nothing in it is acted on.

--pretend-minutes-later N (confirm) is for tests: it moves "now" forward. It can only make a preview older.
--log FILE saves the output with other people's text left out. A name ending in .txt.
--result FILE saves the result record as Markdown. A name ending in .md.

For a live run the connection comes from the environment variables TRELLO_API_KEY and TRELLO_API_TOKEN. Neither is
stored. They are sent in a header, never in an address. The token's own record is read from an address that holds
the token; that address is never shown or saved. The output is searched for the key and the token before it is shown.

Exit codes: 0 done, or nothing to do; 1 refused, nothing written by this run; 2 a person needs to look: it cannot
tell, or the run stopped part way.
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
MAX_JSON = 256 * 1024
MAX_ITEMS = 10
MAX_LABELS = 5
MAX_LINE = 200
MAX_DESCRIPTION = 2000
CARD_LIMIT = 1000         # how many of a board's cards are asked for at once. As many as that, and some may be unread
TRELLO_ID = re.compile(r"[0-9a-f]{24}")
SHORT = re.compile(r"[A-Za-z0-9]{8}")
KEY = re.compile(r"(?=[a-z0-9-]{6,40}$)(?=.*[0-9])[a-z0-9]+(-[a-z0-9]+)*")      # words of small letters and digits joined by single dashes, with a digit somewhere
KEY_WORD = "gtq-write-key:"
COLOUR = re.compile(r"[a-z]{3,10}(_dark|_light)?")
REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,60}")
TIME_FORMAT = "%Y-%m-%d %H:%M:%S UTC"
SHOWN_FOR_IT = "/tokens/[the token]"
CARD_FIELDS = "name,desc,idList,idBoard,closed,idLabels,shortLink"
REFUSALS = (400, 401, 403, 404)   # answers that mean Trello did not take the write. Any other failure is not taken to mean that
UNSEEN = re.compile("[\\x00-\\x1f\\x7f-\\xa0\\u00ad\\u034f\\u061c\\u115f\\u1160\\u2000-\\u200f\\u2028\\u2029\\u202a-\\u202e\\u205f-\\u2069\\u2800\\u3000\\u3164\\ufeff\\ud800-\\udfff\\U000e0000-\\U000e007f]")
MARKUP = re.compile(r"[|`<>\[\]]")       # characters that mean something to a Markdown page. Shown as a question mark
NOT_SAVED = "[shown on screen and not saved: %d characters]"

READ_AGAIN = 3       # how many times Trello is read after a call it accepted or did not answer, if it does not show the new thing yet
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


class CannotTell(Exception):
    """The state of the write could not be worked out, so nothing is written. The message says what is and is not
    known. `theirs` holds lines of other people's text shown on screen with it and not saved."""

    def __init__(self, message, theirs=()):
        Exception.__init__(self, message)
        self.theirs = list(theirs)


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


def key_line(key):
    return "%s %s" % (KEY_WORD, key)


def full_description(request):
    """The description as it is sent: what the request gives, a blank line, and the key line last."""
    return (request["description"] + "\n\n" if request["description"] else "") + key_line(request["key"])


def carries(desc, key):
    """How a description relates to a key: "line" if one of its lines is exactly the key line, "mention" if the key
    is in there some other way, None if it is not there at all. The key counts as there when it stands as a whole
    word: `write-1` is not in `write-10`. Capitals, look-alike characters, kinds of dash and the backslashes a
    Markdown editor puts before a dash do not hide it."""
    lines = [line.strip() for line in desc.replace("\r\n", "\n").split("\n")]
    if key_line(key) in lines:
        return "line"
    folded = tidy(desc).replace("\\", "")
    return "mention" if re.search(r"(?<![a-z0-9-])%s(?![a-z0-9-])" % re.escape(key), folded) else None


def other_keys(desc, key):
    """How many lines of a description are key lines for some OTHER key."""
    lines = [line.strip() for line in desc.replace("\r\n", "\n").split("\n")]
    return sum(1 for line in lines if tidy(line).startswith(KEY_WORD) and line != key_line(key))


# ---------------------------------------------------------------- the connection

WRITES = {     # the only calls that can change anything: (the path's shape, the names its body has, no more and no fewer)
    "card": (re.compile(r"/cards"), ("idList", "name", "desc", "pos")),
    "checklist": (re.compile(r"/checklists"), ("idCard", "name", "pos")),
    "item": (re.compile(r"/checklists/[0-9a-f]{24}/checkItems"), ("name", "pos")),
    "label": (re.compile(r"/cards/[0-9a-f]{24}/idLabels"), ("value",)),
}


def good_write(kind, path, body):
    shape, names = WRITES.get(kind, (None, ()))
    return (shape is not None and isinstance(path, str) and shape.fullmatch(path) is not None and isinstance(body, dict) and tuple(sorted(body)) == tuple(sorted(names))
            and all(isinstance(value, str) and value for value in body.values()) and body.get("pos", "bottom") == "bottom")


class Connection:
    """Every request goes through here and is written down. Only `confirm` is given a way to write."""

    def __init__(self, get, post, token_path):
        self._get, self._post, self._token_path = get, post, token_path
        self.sent = []

    def posted(self):
        return sum(1 for method, _ in self.sent if method == "POST")

    def get(self, path, params=None):
        self.sent.append(("GET", SHOWN_FOR_IT if path == self._token_path else path))
        try:
            status, _, body = self._get(path, params)
        except (OSError, TimeoutError) as err:
            reason = "could not reach Trello (%s)" % type(getattr(err, "reason", err)).__name__
            if self.posted():
                raise NeedsLooking("after a write was sent, a read failed: %s" % reason)
            raise CannotTell("a read failed: %s. What Trello holds is not known" % reason)
        return status, body

    def token(self):
        """The token's own record. The path holds the token, so it is never written down."""
        return self.get(self._token_path, {"fields": "permissions,dateExpires,idMember"})

    def post(self, kind, path, body):
        """One of the four calls of a write. Nothing else."""
        if self._post is None:
            raise Refused("this command has no way to write")
        if not good_write(kind, path, body):
            raise Refused("a write is one of four calls, each with exactly what it needs: the card, the checklist, an item, a label")
        self.sent.append(("POST", path))
        status, _, answer = self._post(path, None, body)
        return status, answer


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
        if params or not any(good_write(kind, path, body) for kind in WRITES):
            raise Refused("the only writes this workflow sends are the four calls of one card: the card, its checklist, an item, a label")
        return send("POST", path, None, body)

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


def one_line(text, limit=MAX_LINE):
    """A title, a checklist's name or an item: 1 to 200 characters on one line, no spaces at its ends, and no character
    that cannot be seen."""
    return isinstance(text, str) and 1 <= len(text) <= limit and text == text.strip() and "\n" not in text and not any(unseen(ch) for ch in text) and tidy(text) != ""


def good_description(text):
    """A description: empty, or up to 2000 characters, lines ended by a plain line break, none ending in a space, no
    character that cannot be seen, and nothing in it that could be taken for a key line."""
    if text == "":
        return True
    if not isinstance(text, str) or len(text) > MAX_DESCRIPTION or text != text.strip() or tidy(text) == "":
        return False
    return all(line == line.rstrip() and not any(unseen(ch) for ch in line) for line in text.split("\n")) and "gtq-write-key" not in tidy(text)


def read_request(path):
    name = os.path.basename(path)
    if not name.endswith(".json") or not REF.fullmatch(name[:-5]):
        raise Refused("a request is a file whose name is letters, digits and dashes, ending in .json")
    data = read_json(path, "request")
    if not isinstance(data, dict) or set(data) != {"key", "list", "title", "description", "checklist", "labels"}:
        raise Refused("the request must have exactly 'key', 'list', 'title', 'description', 'checklist' and 'labels'")
    if not isinstance(data["key"], str) or not KEY.fullmatch(data["key"]):
        raise Refused("'key' names this one write: 6 to 40 small letters, digits and dashes, beginning with a letter or a digit")
    if not isinstance(data["list"], str) or not TRELLO_ID.fullmatch(data["list"]):
        raise Refused("'list' is the id of the list the card goes in (24 characters). A name is not accepted")
    if not one_line(data["title"]):
        raise Refused("'title' is the card's title: 1 to %d characters on one line, with no spaces at its ends and no unseen characters" % MAX_LINE)
    if not isinstance(data["description"], str) or not good_description(data["description"]):
        raise Refused("'description' is the card's description: empty, or up to %d characters, with no spaces at the end of a line and no unseen characters. "
                      "It may not hold the words gtq-write-key: the key line is added by the workflow" % MAX_DESCRIPTION)
    checklist = data["checklist"]
    if not isinstance(checklist, dict) or set(checklist) != {"name", "items"} or not one_line(checklist["name"]):
        raise Refused("'checklist' has exactly 'name' and 'items'. The name is 1 to %d characters on one line" % MAX_LINE)
    items = checklist["items"]
    if not isinstance(items, list) or not 1 <= len(items) <= MAX_ITEMS or not all(one_line(item) for item in items):
        raise Refused("the checklist's 'items' are 1 to %d texts, each 1 to %d characters on one line" % (MAX_ITEMS, MAX_LINE))
    if len(set(tidy(item) for item in items)) != len(items):
        raise Refused("two of the checklist's items are the same text, or differ only in capitals or spacing. An item is asked for once")
    labels = data["labels"]
    if not isinstance(labels, list) or len(labels) > MAX_LABELS or not all(isinstance(label, str) and COLOUR.fullmatch(label) for label in labels) or len(set(labels)) != len(labels):
        raise Refused("'labels' is a list of up to %d colours, such as \"green\", each once. For a card with no labels it is []" % MAX_LABELS)
    for what, text in [("the title", data["title"]), ("the description", data["description"]), ("the checklist's name", checklist["name"])] + [("item %d" % n, item) for n, item in enumerate(items, 1)]:
        private = looks_private(text)
        if private:
            raise Refused("THE REQUEST HOLDS SOMETHING THAT LOOKS LIKE A SECRET: %s, in %s. A card can be read by everyone on the board. It is not repeated here. "
                          "Take it out, or if it is not a secret, reword it so that it does not have that shape" % (private[0], what))
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    return {"name": name[:-5], "key": data["key"], "list": data["list"], "title": data["title"], "description": data["description"], "checklist": checklist["name"], "items": list(items),
            "labels": list(labels), "source": name, "source_sha": sha}


def steps_of(request):
    """The calls of the write, in order: [{"step": a name for it, "kind", "text"}]."""
    steps = [{"step": "the card", "kind": "card", "text": request["title"]}, {"step": "the checklist", "kind": "checklist", "text": request["checklist"]}]
    steps += [{"step": "item %d" % n, "kind": "item", "text": item} for n, item in enumerate(request["items"], 1)]
    steps += [{"step": "the label %s" % colour, "kind": "label", "text": colour} for colour in request["labels"]]
    return steps


def running(pid):
    """Whether a program with this number is running on this computer. If that cannot be told, it is taken to be."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except (OSError, OverflowError, ValueError):
        return True
    return True


def claim_request(state, name):
    """Only one run at a time may confirm a key. The claim is a file made with 'create only if absent', holding the
    time, a mark of this run's own, and this program's number. A claim left by a run that is no longer running, or
    that has made no call for ten minutes, is taken over. Returns (path, mark)."""
    path, mark = os.path.join(state, "claims", name), random_source.token_hex(8)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for _ in range(2):
        try:
            handle = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(handle, ("%s|%s|%d" % (stamp(now_utc()), mark, os.getpid())).encode("ascii"))
            os.close(handle)
            return path, mark
        except FileExistsError:
            try:
                with open(path, encoding="ascii") as f:
                    fields = f.read().strip().split("|")
                since = parse(fields[0].strip())
                pid = int(fields[2]) if len(fields) > 2 else None
            except (OSError, ValueError, IndexError):
                since, pid = None, None
            if since is None or since > now_utc():
                raise Refused("there is a claim on this request that cannot be read, or is dated in the future. If no run is confirming it, remove the file "
                              "%s from the claims folder of the state folder by hand, and preview again" % json.dumps(name))
            alive = running(pid) if pid else True
            if alive and now_utc() - since <= datetime.timedelta(minutes=CLAIM_MINUTES):
                raise Refused("another run is confirming this request at this moment (its claim was last renewed at %s, and the program that made it is still running, or that cannot be "
                              "checked). If no run is, wait until %d minutes after that time, then preview again" % (stamp(since), CLAIM_MINUTES))
            say("NOTE: an earlier run left its claim on this key (last renewed at %s) and %s. Its claim is taken over." % (
                stamp(since), "is no longer running: it was killed, or it crashed" if not alive else "has made no call for more than %d minutes" % CLAIM_MINUTES))
            try:
                os.remove(path)
            except OSError:
                pass
    raise Refused("another run took this request at the same moment")


def holds(claim):
    """True if the claim file is still this run's own."""
    try:
        with open(claim[0], encoding="ascii") as f:
            return f.read().split("|")[1].strip() == claim[1]
    except (OSError, IndexError):
        return False


def release(claim):
    if holds(claim):            # never another run's
        try:
            os.remove(claim[0])
        except OSError:
            pass


def note_path(state, key):
    return os.path.join(state, "keys", key + ".json")


def read_note(state, key):
    """This computer's note of a key: {"key", "board_id", "card_id", "calls"}. Each call is {"step", "sent_at",
    "came_back", "preview"} and, once it is read back, "id". A note that is there and cannot be read is a reason to
    stop: it may say that a card was created."""
    path = note_path(state, key)
    try:
        with open(path, encoding="utf-8") as f:
            note = json.load(f)
        card_id, board_id = note["card_id"], note["board_id"]
        good = (note["key"] == key and isinstance(note["calls"], list) and all(value is None or (isinstance(value, str) and TRELLO_ID.fullmatch(value)) for value in (card_id, board_id))
                and all(isinstance(call, dict) and isinstance(call["step"], str) and isinstance(call["came_back"], str) and parse(call["sent_at"]) for call in note["calls"]))
        if not good:
            raise ValueError("not a note of a key")
    except FileNotFoundError:
        return {"key": key, "board_id": None, "card_id": None, "calls": []}
    except (OSError, ValueError, KeyError, TypeError):
        raise CannotTell("this computer's note of the key %s (keys/%s.json in the state folder) is there and cannot be read. It may record a card that was created. "
                         "Look on the board for a card whose description ends with the key line. If there is none, remove the note by hand and preview again" % (key, key))
    return note


def not_known(note, done):
    """The calls this computer noted that MAY have happened: sent, with no answer or an answer that does not say, for
    a step that Trello does not show now. Only the last call noted for a step counts. A step that is there, or that
    Trello refused, is known."""
    last = {}
    for call in note["calls"]:
        last[call["step"]] = call
    known = ["status %d" % status for status in (200,) + REFUSALS]
    return [call for step, call in last.items() if step not in done and call["came_back"] not in known]


# ---------------------------------------------------------------- reading Trello


def read_me(conn):
    status, body = conn.get("/members/me", {"fields": "id"})
    if status == 401:
        raise Refused("Trello rejected the key or the token (401). Check TRELLO_API_KEY and TRELLO_API_TOKEN")
    if status != 200 or not isinstance(body, dict) or not isinstance(body.get("id"), str) or not TRELLO_ID.fullmatch(body["id"]):
        raise Refused("Trello did not say which member this token belongs to (status %d)" % status)
    return body["id"]


def read_list(conn, list_id):
    status, body = conn.get("/lists/%s" % list_id, {"fields": "name,closed,idBoard"})
    if status in (400, 403, 404):
        raise Refused("Trello answered %d for the list %s. It does not exist, or this token's member may not see it" % (status, list_id))
    if status == 401:
        raise Refused("Trello rejected the key or the token (401), or this token may not see the list")
    if status != 200 or not isinstance(body, dict) or body.get("id") != list_id or not isinstance(body.get("idBoard"), str) or not TRELLO_ID.fullmatch(body["idBoard"]) or not isinstance(body.get("closed"), bool):
        raise Refused("Trello's answer for the list %s could not be used (status %d)" % (list_id, status))
    return {"id": list_id, "board_id": body["idBoard"], "closed": body["closed"], "name": clean_line(body.get("name"), 80)}


def read_board(conn, board_id):
    status, body = conn.get("/boards/%s" % board_id, {"fields": "name,closed,prefs"})
    prefs = body.get("prefs") if status == 200 and isinstance(body, dict) else None
    level = prefs.get("permissionLevel") if isinstance(prefs, dict) else None
    if not isinstance(body, dict) or body.get("id") != board_id or not isinstance(body.get("closed"), bool) or level not in ("private", "org", "enterprise", "public"):
        raise Refused("Trello did not give the list's board with its visibility (status %d), so nothing is assumed" % status)
    return {"id": board_id, "closed": body["closed"], "name": clean_line(body.get("name"), 80), "visibility": level}


def read_role(conn, board_id, me):
    """What the token's member is on the board: "admin", "normal", "observer", or words saying it is none of them."""
    status, body = conn.get("/boards/%s/memberships" % board_id, {"filter": "all"})
    if status != 200 or not isinstance(body, list):
        raise Refused("Trello did not give the board's memberships (status %d), so it is not known whether this member may write there. Nothing is assumed" % status)
    mine = [row for row in body if isinstance(row, dict) and row.get("idMember") == me]
    if len(mine) != 1 or mine[0].get("deactivated") is not False or mine[0].get("memberType") not in ("admin", "normal", "observer"):
        return "not an active member"
    return mine[0]["memberType"]


def read_labels(conn, board_id, colours):
    """The id of the board's one label of each colour asked for: {colour: id}. A colour the board has no label of, or
    more than one, is refused: this workflow never creates a label, and never guesses between two."""
    if not colours:
        return {}
    status, body = conn.get("/boards/%s/labels" % board_id, {"fields": "name,color", "limit": "1000"})
    if status != 200 or not isinstance(body, list) or not all(isinstance(row, dict) and isinstance(row.get("id"), str) and TRELLO_ID.fullmatch(row["id"]) for row in body):
        raise Refused("Trello did not give the board's labels (status %d), so a label cannot be chosen" % status)
    found = {}
    for colour in colours:
        ids = [row["id"] for row in body if row.get("color") == colour]
        if len(ids) != 1:
            raise Refused("the board has %s of the colour %s, and exactly one is needed. This workflow attaches a label that is already on the board, and never creates one%s"
                          % ("no label" if not ids else "%d labels" % len(ids), quoted(colour), "" if not ids else ". Which of them is meant cannot be told from a colour"))
        found[colour] = ids[0]
    return found


def search_key(conn, board_id, key):
    """Every card of the board, open and archived, searched for the key. Returns (the cards whose description has the
    key line, how many cards were read, one short code for all of them). Stops with CannotTell if the search could
    not be completed, or a card mentions the key in some other way."""
    status, body = conn.get("/boards/%s/cards" % board_id, {"filter": "all", "fields": CARD_FIELDS, "limit": str(CARD_LIMIT)})
    if status != 200 or not isinstance(body, list):
        raise CannotTell("THE SEARCH FOR THE KEY COULD NOT BE COMPLETED: Trello did not give the board's cards (status %d). Whether a card with the key %s is there is NOT KNOWN, "
                         "so no card is created and nothing is added. Preview again later" % (status, key))
    if len(body) >= CARD_LIMIT:
        raise CannotTell("THE SEARCH FOR THE KEY COULD NOT BE COMPLETED: the board has %d cards or more, which is as many as are read at once, so some may be unread. "
                         "Whether a card with the key %s is there is NOT KNOWN. This workflow is for a board with fewer cards" % (CARD_LIMIT, key))
    cards, mentions = [], []
    for raw in body:
        ok = (isinstance(raw, dict) and all(isinstance(raw.get(k), str) and TRELLO_ID.fullmatch(raw[k]) for k in ("id", "idList", "idBoard")) and raw["idBoard"] == board_id
              and isinstance(raw.get("desc"), str) and isinstance(raw.get("name"), str) and isinstance(raw.get("closed"), bool) and isinstance(raw.get("shortLink"), str)
              and SHORT.fullmatch(raw["shortLink"]) and isinstance(raw.get("idLabels"), list) and all(isinstance(i, str) and TRELLO_ID.fullmatch(i) for i in raw["idLabels"]))
        if not ok:
            raise CannotTell("THE SEARCH FOR THE KEY COULD NOT BE COMPLETED: Trello's list of the board's cards could not be read. Whether a card with the key %s is there is NOT KNOWN" % key)
        how = carries(raw["desc"], key)
        if how == "line":
            cards.append({"id": raw["id"], "short": raw["shortLink"], "list_id": raw["idList"], "closed": raw["closed"], "title": raw["name"], "desc": raw["desc"], "labels": sorted(raw["idLabels"])})
        elif how == "mention":
            mentions.append(raw["id"])
    if len(set(row["id"] for row in body)) != len(body):
        raise CannotTell("THE SEARCH FOR THE KEY COULD NOT BE COMPLETED: Trello's list of the board's cards names one card twice")
    if mentions:
        raise CannotTell("A CARD MENTIONS THE KEY %s IN ITS DESCRIPTION, AND NOT AS THE KEY LINE: card id %s. The key line is a line of its own that reads exactly `%s`. "
                         "Whether that card is this write's cannot be told. Look at it in Trello: put the key line right if it is, or take the key out of it if it is not"
                         % (key, ", ".join(mentions), key_line(key)))
    code = sha_of(canonical(sorted([row["id"], row["name"], row["desc"], row["idList"], row["closed"], sorted(row["idLabels"])] for row in body)))[:16]
    return cards, len(body), code


def read_checklists(conn, card_id):
    """The card's checklists as Trello has them now: [{"id", "name", "items": [{"id", "text", "ticked"}]}]."""
    status, body = conn.get("/cards/%s/checklists" % card_id, {"checkItems": "all", "checkItem_fields": "name,state,pos", "fields": "name,pos,idCard"})
    if status != 200 or not isinstance(body, list):
        raise CannotTell("Trello did not give the checklists of card id %s (status %d), so which steps are done is NOT KNOWN" % (card_id, status))
    found = []
    for raw in body:
        items = raw.get("checkItems") if isinstance(raw, dict) else None
        ok = (isinstance(raw, dict) and isinstance(raw.get("id"), str) and TRELLO_ID.fullmatch(raw["id"]) and isinstance(raw.get("name"), str) and raw.get("idCard") == card_id and isinstance(items, list)
              and all(isinstance(i, dict) and isinstance(i.get("id"), str) and TRELLO_ID.fullmatch(i["id"]) and isinstance(i.get("name"), str) and i.get("state") in ("complete", "incomplete") for i in items))
        if not ok:
            raise CannotTell("Trello's list of the checklists of card id %s could not be read, so which steps are done is NOT KNOWN" % card_id)
        rows = sorted(items, key=lambda i: (i.get("pos") if isinstance(i.get("pos"), (int, float)) and not isinstance(i.get("pos"), bool) else 0, i["id"]))
        found.append({"id": raw["id"], "name": raw["name"], "items": [{"id": i["id"], "text": i["name"], "ticked": i["state"] == "complete"} for i in rows]})
    return found


def read_card(conn, card_id):
    """One card by its id, as (status, the card or None)."""
    status, raw = conn.get("/cards/%s" % card_id, {"fields": CARD_FIELDS})
    ok = (status == 200 and isinstance(raw, dict) and raw.get("id") == card_id and all(isinstance(raw.get(k), str) and TRELLO_ID.fullmatch(raw[k]) for k in ("idList", "idBoard"))
          and isinstance(raw.get("desc"), str) and isinstance(raw.get("name"), str) and isinstance(raw.get("closed"), bool) and isinstance(raw.get("shortLink"), str) and SHORT.fullmatch(raw["shortLink"])
          and isinstance(raw.get("idLabels"), list) and all(isinstance(i, str) and TRELLO_ID.fullmatch(i) for i in raw["idLabels"]))
    if not ok:
        return status, None
    return status, {"id": card_id, "short": raw["shortLink"], "list_id": raw["idList"], "board_id": raw["idBoard"], "closed": raw["closed"], "title": raw["name"], "desc": raw["desc"], "labels": sorted(raw["idLabels"])}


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


def card_state(card, checklists, request, label_ids):
    """What the found card holds of each step, and how it disagrees with the request.
    Returns (done, disagreements, lines of the card's own text for the screen, notes). `done` is {step name: the id
    of the thing that is there}. A step that is not in `done` is missing."""
    done, wrong, theirs, notes = {"the card": card["id"]}, [], [], []
    if card["closed"]:
        wrong.append("the card is archived")
    if card["list_id"] != request["list"]:
        wrong.append("the card is in another list (list id %s) than the request names" % card["list_id"])
    if card["title"] != request["title"]:
        wrong.append("the card's title is not the request's")
        theirs.append("  The card's title now: %s" % clean_line(card["title"], 120))
    if card["desc"].replace("\r\n", "\n") != full_description(request):
        notes.append("THE CARD'S DESCRIPTION HAS BEEN EDITED since it was created. The key line is still a line of its own, so the card is found. The description is left as it is")
    if other_keys(card["desc"], request["key"]):
        wrong.append("the card's description has a key line for ANOTHER key as well: one card is one write's")
    named = [c for c in checklists if c["name"] == request["checklist"]]
    others = [c for c in checklists if c["name"] != request["checklist"]]
    if others:
        near = [c for c in others if tidy(c["name"]) == tidy(request["checklist"])]
        wrong.append("the card has %s the request does not have%s" % (plural(len(others), "checklist"), ", one of them with the request's name in other capitals or spacing" if near else ""))
        theirs += ["  A checklist on the card: %s" % clean_line(c["name"], 100) for c in others[:5]]
    if len(named) > 1:
        wrong.append("the card has the checklist %s %d times" % (quoted(request["checklist"]), len(named)))
    elif named:
        done["the checklist"] = named[0]["id"]
        for number, text in enumerate(request["items"], 1):
            same = [i for i in named[0]["items"] if i["text"] == text]
            if len(same) > 1:
                wrong.append("item %d is on the checklist %d times" % (number, len(same)))
            elif same:
                done["item %d" % number] = same[0]["id"]
                if same[0]["ticked"]:
                    notes.append("ITEM %d HAS BEEN TICKED by someone. It counts as there, and is left ticked" % number)
        extra = [i for i in named[0]["items"] if i["text"] not in request["items"]]
        if extra:
            near = [i for i in extra if tidy(i["text"]) in [tidy(text) for text in request["items"]]]
            wrong.append("the checklist has %s the request does not have%s" % (plural(len(extra), "item"), ", %d of them an item of the request in other capitals or spacing" % len(near) if near else ""))
            theirs += ["  An item on the checklist: %s" % clean_line(i["text"], 100) for i in extra[:5]]
    for colour in request["labels"]:
        if label_ids[colour] in card["labels"]:
            done["the label %s" % colour] = label_ids[colour]
    unasked = [i for i in card["labels"] if i not in label_ids.values()]
    if unasked:
        wrong.append("the card has %s the request does not have (label id %s)" % (plural(len(unasked), "label"), ", ".join(unasked)))
    return done, wrong, theirs, notes


def lost_card(conn, note, key, board_id):
    """This computer's note names a card, and no card on the board carries the key. Says what can be found out."""
    status, card = read_card(conn, note["card_id"])
    if card is None:
        what = "Trello answers %d for that card: it has been deleted, or this token may no longer see it" % status if status in (400, 401, 403, 404) else "Trello's answer for that card could not be used (status %d)" % status
    elif card["board_id"] != board_id:
        what = "that card is now on another board (board id %s)" % card["board_id"]
    elif carries(card["desc"], key) == "line":
        return CannotTell("THE CARD OF THE KEY %s WAS CREATED, as card id %s, and Trello gives it by its id WITH ITS KEY LINE, BUT IT IS NOT AMONG THE BOARD'S CARDS as Trello lists them now. "
                          "A new card can take a moment to show there. Nothing is sent. Preview again in a minute. Do not change the card" % (key, note["card_id"]))
    else:
        what = "that card is on the board, and ITS KEY LINE IS GONE from its description: it was edited out"
    return CannotTell("THIS COMPUTER'S NOTE SAYS THE CARD OF THE KEY %s WAS CREATED, as card id %s, AND NO CARD ON THE BOARD CARRIES THE KEY. %s. No card is created and nothing is added. "
                      "If the card should be completed, put the line `%s` back as a line of its own at the end of its description, on this board. If this write should start afresh, "
                      "give the request a new key" % (key, note["card_id"], what[0].upper() + what[1:], key_line(key)))


def build_proposal(conn, request, allowlist_path, state, now):
    """The one place that decides what a request means, from what Trello holds at this moment. The preview shows its
    result; confirm compares with it. Returns (proposal, what was read)."""
    allowed, allow_note = load_allowlist(allowlist_path)
    me = read_me(conn)
    column = read_list(conn, request["list"])
    if column["board_id"] not in allowed:
        raise Refused("the list %s is on the board %s, which is not on the sandbox allowlist (%s). This workflow writes only to a board listed there"
                      % (column["id"], column["board_id"], os.path.basename(allowlist_path)))
    board = read_board(conn, column["board_id"])
    if board["closed"] or column["closed"]:
        raise Refused("the list %s is %s. Nothing is written there" % (column["id"], "on a closed board" if board["closed"] else "archived"))
    if board["visibility"] == "public":
        raise Refused("THE BOARD IS PUBLIC. Anyone on the internet can read a card on it. This workflow does not write to a public board")
    role = read_role(conn, board["id"], me)
    facts, reasons = check_token(conn, board["id"], me)
    facts["role"] = role
    if role not in ("admin", "normal"):
        reasons.insert(0, "the token's member is %s of the board, and only an ordinary member or an admin may write with this workflow" % ("an observer" if role == "observer" else role))
    if reasons:
        raise Refused("; ".join(reasons))
    label_ids = read_labels(conn, board["id"], request["labels"])
    cards, total, board_code = search_key(conn, board["id"], request["key"])
    note = read_note(state, request["key"])
    key, steps = request["key"], steps_of(request)
    done, notes, theirs, checklists = {}, [], [], []
    if note["board_id"] and note["board_id"] != board["id"]:
        raise CannotTell("THIS COMPUTER'S NOTE SAYS A WRITE WITH THE KEY %s WAS BEGUN ON ANOTHER BOARD (board id %s), and this request names a list on board id %s. A card with the key may be there, "
                         "and this board's cards would not show it. A key names one write. Nothing is sent. Give this request a key of its own, or name the list the write was begun in"
                         % (key, note["board_id"], board["id"]))
    if len(cards) > 1:
        raise CannotTell("%d CARDS CARRY THE KEY %s: card id %s. Which of them is this write's cannot be told, so nothing is added to either. Look at them in Trello, "
                         "and take the key line out of the one that is not wanted, or archive it and take its key line out" % (len(cards), key, ", ".join(card["id"] for card in cards)))
    if not cards:
        if note["card_id"]:
            raise lost_card(conn, note, key, board["id"])
        card = None
    else:
        card = cards[0]
        if note["card_id"] and note["card_id"] != card["id"]:
            raise CannotTell("THIS COMPUTER'S NOTE SAYS THE CARD OF THE KEY %s IS card id %s, AND THE CARD ON THE BOARD THAT CARRIES THE KEY IS card id %s. Which is this write's cannot be told. "
                             "Look at both in Trello" % (key, note["card_id"], card["id"]))
        checklists = read_checklists(conn, card["id"])
        done, wrong, theirs, notes = card_state(card, checklists, request, label_ids)
        if wrong:
            raise CannotTell("THE CARD WITH THE KEY %s IS FOUND (card id %s, short link %s) AND IT DISAGREES WITH THE REQUEST: %s. This workflow does not repair a card: a person may have changed it "
                             "on purpose. Nothing is added. Look at the card in Trello, then put the card or the request right and preview again" % (key, card["id"], card["short"], "; ".join(wrong)), theirs)
    unknown = not_known(note, done)
    if unknown:
        call = unknown[0]
        raise CannotTell("A CALL FOR %s OF THE KEY %s WAS SENT at %s, AND IT IS NOT KNOWN WHETHER TRELLO ACTED ON IT (what came back: %s). Trello does not show it now. IT MAY STILL ARRIVE, "
                         "and a second call would then make a second one. So nothing is sent, now or later, until a person has looked. LOOK AT THE %s IN TRELLO, in your browser%s. "
                         "If it shows there, preview again: it will be found. If you are sure it is not there and will not arrive, remove this computer's note of the key by hand "
                         "(the file keys/%s.json in the state folder) and preview again: the card is found by its key, and what is missing is offered. That is a person's decision. "
                         "This workflow does not make it, however long it waits" % (call["step"].upper(), key, call["sent_at"], call["came_back"], "BOARD" if call["step"] == "the card" else "CARD",
                                                                                 ", among the archived cards too" if call["step"] == "the card" else "", key))
    plan = [dict(step, state="there" if step["step"] in done else "to do", id=done.get(step["step"])) for step in steps]
    found = None if card is None else {"id": card["id"], "short": card["short"], "state": sha_of(canonical([card, checklists]))[:16]}
    proposal = {"request": request["name"], "source": request["source"], "source_sha": request["source_sha"], "allowlist": allow_note, "member": sha_of(me)[:16], "board_id": board["id"], "list_id": column["id"],
                "key": key, "title": request["title"], "description": full_description(request), "checklist": request["checklist"], "items": request["items"], "labels": label_ids,
                "card": found, "plan": plan, "notes": notes, "action": "write" if any(step["state"] == "to do" for step in plan) else "nothing",
                "permission": facts, "visibility": board["visibility"], "cards_read": total}
    return proposal, {"board": board, "list": column, "card": card, "checklists": checklists, "board_code": board_code, "member": me}


def fingerprint_of(proposal, made_at):
    return sha_of(canonical({"proposal": proposal, "made_at": made_at}))


def requests_line(conn):
    kinds = sorted(set(method for method, _ in conn.sent))
    say("Requests sent to Trello: %d. %s" % (len(conn.sent), "Every one was a GET, which reads and cannot change anything."
                                             if kinds == ["GET"] else "Kinds: %s." % ", ".join(kinds)))
    for method, path in conn.sent:
        say("  %s %s" % (method, path))


def head(proposal, read=None):
    say("Board:      board id %s. On the sandbox allowlist: yes." % proposal["board_id"])
    if read:
        say("            Its name: %s" % read["board"]["name"], "            Its name: " + NOT_SAVED % len(read["board"]["name"]))
    say("            The allowlist is %s." % proposal["allowlist"])
    say("List:       list id %s." % proposal["list_id"])
    if read:
        say("            Its name: %s" % read["list"]["name"], "            Its name: " + NOT_SAVED % len(read["list"]["name"]))
    say("Key:        %s. On the card it is the last line of the description: `%s`" % (proposal["key"], key_line(proposal["key"])))


def what_step(step, proposal):
    if step["kind"] == "card":
        return "create the card, with the key line in its description"
    if step["kind"] == "checklist":
        return "add the checklist %s to the card" % quoted(step["text"], 80)
    if step["kind"] == "item":
        return "add %s to the checklist: %s" % (step["step"], quoted(step["text"], 80))
    return "attach %s to the card (label id %s)" % (step["step"], proposal["labels"][step["text"]])


def plan_lines(proposal):
    lines = []
    for number, step in enumerate(proposal["plan"], 1):
        lines.append("  %2d. %-13s %s" % (number, "TO DO" if step["state"] == "to do" else "ALREADY THERE", what_step(step, proposal) + ("" if step["state"] == "to do" else ". It is %s id %s" % (
            {"card": "card", "checklist": "checklist", "item": "item", "label": "label"}[step["kind"]], step["id"]))))
    return lines


# ---------------------------------------------------------------- preview


def cmd_preview(args, conn):
    request = read_request(args.request)
    proposal, read = build_proposal(conn, request, args.allowlist, args.state, now_utc())
    again, read_again = build_proposal(conn, request, args.allowlist, args.state, now_utc())
    before, after = read["board_code"], read_again["board_code"]
    if after != before or canonical(again) != canonical(proposal):
        raise Refused("the board's cards changed in Trello while the preview was being made. Preview again")
    writing, facts, card, plan = proposal["action"] == "write", proposal["permission"], proposal["card"], proposal["plan"]
    todo = [step for step in plan if step["state"] == "to do"]
    say("PREVIEW. Nothing has been written." if writing else "NOTHING TO DO. Nothing has been written.")
    say("")
    head(proposal, read)
    say("Request:    %s, sha256 %s." % (proposal["source"], proposal["source_sha"][:16]))
    say("")
    say("THE SEARCH FOR THE KEY, made now against Trello: every card of the board, open and archived, was read (%s), and each description" % plural(proposal["cards_read"], "card"))
    if card is None:
        say("  searched for the key line. NO CARD CARRIES THE KEY. The search was completed. So this is a write that has not begun, and the card would be created.")
    else:
        say("  searched for the key line. ONE CARD CARRIES THE KEY: card id %s (short link %s). IT IS THIS WRITE'S CARD. NO CARD WOULD BE CREATED." % (card["id"], card["short"]))
        say("  It agrees with the request: the same title, in the list named, not archived, and nothing on it that the request does not have.")
    for note in proposal["notes"]:
        say("  %s." % note)
    say("")
    say("WHAT THE CARD IS TO BE, exactly:")
    say("    title        | %s" % proposal["title"])
    for number, line in enumerate(proposal["description"].split("\n")):
        say("    %s | %s" % ("description " if number == 0 else "            ", line))
    say("    checklist    | %s" % proposal["checklist"])
    for number, item in enumerate(proposal["items"], 1):
        say("    item %-2d      | %s" % (number, item))
    say("    labels       | %s" % (", ".join("%s (label id %s)" % (colour, label_id) for colour, label_id in proposal["labels"].items()) or "none"))
    say("")
    say("THE STEPS OF THIS WRITE, and what Trello holds of each now:")
    for line in plan_lines(proposal):
        say(line)
    say("")
    if writing:
        say("THE CHANGE, exactly: %s to Trello, for the %s marked TO DO, in that order, and nothing else. %s" % (
            plural(len(todo), "call"), "step" if len(todo) == 1 else "steps", "One new card." if card is None else "NO NEW CARD: the steps are added to card id %s." % card["id"]))
    else:
        say("EVERY STEP IS ALREADY THERE. The write of the key %s is complete, as card id %s. Nothing is sent." % (proposal["key"], card["id"]))
    say("")
    scope_line = "The token:  it belongs to member id %s. Write scope for this board: %s. Read: %s. It expires: %s."
    scope = ("yes" if facts["token_write"] else "NO", "yes" if facts["token_read"] else "NO", facts["token_expires"])
    say(scope_line % ((read["member"],) + scope), scope_line % (("[an account's id: shown on screen and not saved]",) + scope))
    say("Permission check, asked of Trello: the token's member is on this board as: %s. That role may create and change cards. The board is %s."
        % (facts["role"], {"private": "private", "org": "visible to everyone in its workspace", "enterprise": "visible to everyone in its organisation"}[proposal["visibility"]]))
    say("Duplicate check: the search for the key above. Cards on the board that carry the key: %d." % (0 if card is None else 1))
    say("Where Trello cannot check: Trello has no rule against a second card, checklist or item with the same name, and its requests have no")
    say("  'only if there is none like it' condition. So before each call the confirmation reads Trello again, and stops if it is not what")
    say("  this preview saw plus what the run itself has added. A call that gets no answer is never sent again.")
    say("")
    say("Snapshot of every card of the board, as Trello returned them, before the preview: %s" % before)
    say("Snapshot of every card of the board, as Trello returned them, after the preview:  %s" % after)
    say("The two are the same. The board is unchanged, as far as two reads can show. A snapshot is of every card read: its id,")
    say("  title, description, list, whether it is archived, and its labels.")
    requests_line(conn)
    say("")
    if not writing:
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
    say("Nothing has been written. To do the steps marked TO DO, a person who has read this preview confirms it by its fingerprint.")
    say("The fingerprint is a checksum, not a secret: that a person read this is a rule for whoever runs the tool, and is not checked by it.")
    return 0


# ---------------------------------------------------------------- confirm


def good_record(record):
    """Whether a saved preview's proposal names things in the shapes this tool writes. A record is read from a file,
    and a file can be edited."""
    try:
        ids = [record["board_id"], record["list_id"]] + list(record["labels"].values()) + ([record["card"]["id"]] if record["card"] else [])
        return (all(isinstance(value, str) and TRELLO_ID.fullmatch(value) for value in ids) and KEY.fullmatch(record["key"]) is not None and one_line(record["title"])
                and isinstance(record["plan"], list) and all(step["state"] in ("there", "to do") and step["kind"] in WRITES for step in record["plan"]))
    except (KeyError, TypeError, AttributeError):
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
    if (before["board_id"], before["list_id"]) != (now["board_id"], now["list_id"]):
        said.append("the list is not on the board the preview found it on")
    if (before["card"] is None) != (now["card"] is None):
        said.append("THE PREVIEW FOUND NO CARD WITH THE KEY, AND ONE IS THERE NOW, so no card is created" if before["card"] is None else "the card the preview found is no longer found by the key")
    elif before["card"] != now["card"] or before["plan"] != now["plan"] or before["notes"] != now["notes"]:
        said.append("THE CARD HAS CHANGED SINCE THE PREVIEW: a step that was missing is there now, or something on the card was edited")
    if before["labels"] != now["labels"]:
        said.append("the board's labels are not what the preview found")
    if before["permission"] != now["permission"] or before["member"] != now["member"] or before["visibility"] != now["visibility"]:
        said.append("the token, what its member may do on the board, or the board's visibility is not what the preview showed")
    if not said and canonical(before) != canonical(now):
        said.append("what Trello returns for this request is not what the preview showed")
    return said


def keep(claim):
    """True if the claim is still this run's own, and if so its time is brought up to now, so that a run that is
    working is not taken for one that was killed."""
    if not holds(claim):
        return False
    try:
        with open(claim[0], "w", encoding="ascii") as f:
            f.write("%s|%s|%d" % (stamp(now_utc()), claim[1], os.getpid()))
    except OSError:
        return False
    return True


class Stopped(Exception):
    """The run was stopped on purpose after a number of calls (--stop-after), as an interruption would stop it."""


def save_note(state, note):
    save_json(note_path(state, note["key"]), note)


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
    claim = claim_request(args.state, request["key"])
    try:
        return confirm_claimed(args, conn, request, code, name, claim)
    finally:
        release(claim)


def confirm_claimed(args, conn, request, code, name, claim):
    preview_file, saved, made, status = read_preview_record(args.state, code)      # read AFTER the claim
    if status != "open":
        raise Refused("the preview %s has been used (recorded as '%s'). A fingerprint is used once. Preview again: it finds what is there, and offers only what is missing" % (code, status))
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
    if before.get("request") != request["name"] or before.get("key") != request["key"]:
        raise Refused("the preview %s was made for another request or another key. Make a new preview and read it" % code)
    if (before["source"], before["source_sha"]) != (request["source"], request["source_sha"]):
        raise Refused("the change is not the one that was previewed: the request is not the file the preview showed. Make a new preview and read it")
    proposal, read = build_proposal(conn, request, args.allowlist, args.state, now)
    differs = differences(before, proposal)
    if differs:
        raise Refused("the change is not the one that was previewed: %s. Make a new preview and read it" % "; ".join(differs))
    key, me, board_id, plan = proposal["key"], proposal["member"], proposal["board_id"], proposal["plan"]
    todo = [step for step in plan if step["state"] == "to do"]

    say("CONFIRMATION for preview %s, given by: %s (the name given with the confirmation)." % (code, name))
    say("")
    head(proposal)
    say("")
    say("Checked in this run, before writing. The run stops at the first check that fails, so each line below was passed:")
    say("  the preview is %s old, and the limit is %d: ok" % (plural(int(age.total_seconds() // 60), "minute"), LIMIT_MINUTES))
    say("  what the saved preview holds still matches its fingerprint, and it is marked as not used: ok")
    say("  the list's board is on the sandbox allowlist, and is not public: ok")
    say("  the token may write to this board, and its member may create and change cards: ok")
    say("  the search for the key, made again, found what the preview found: %s: ok" % ("no card" if proposal["card"] is None else "card id %s" % proposal["card"]["id"]))
    say("  each step is as the preview showed it: %d already there, %d to do: ok" % (len(plan) - len(todo), len(todo)))
    say("")
    if not holds(claim):
        raise Refused("this run's claim on the key has been taken by another run, so it sends nothing")

    note = read_note(args.state, key)
    note["board_id"] = board_id
    result = {"fingerprint": saved["fingerprint"], "confirmed_by": name, "confirmed_at": stamp(confirmed), "preview_made_at": saved["made_at"], "source": proposal["source"],
              "source_sha": proposal["source_sha"], "board_id": board_id, "list_id": proposal["list_id"], "key": key, "card": proposal["card"] and {"id": proposal["card"]["id"], "short": proposal["card"]["short"]},
              "steps": [dict(step, by="there before this run" if step["state"] == "there" else "not done") for step in plan], "status": "sending", "read_back": None}
    written_file = os.path.join(args.state, "written", code + ".json")
    have = {step["step"]: step["id"] for step in plan if step["state"] == "there"}       # what is there: what the preview saw, and what this run adds
    card_id = have.get("the card")
    label_ids = proposal["labels"]

    def look():
        """What Trello holds of the write at this moment: {step name: id}. Before a card exists, the board is searched
        for the key. After, the card is read by its id and must agree with the request."""
        if card_id is None:
            column = read_list(conn, proposal["list_id"])           # a card goes where its list is: the list must still be on the board that was checked
            if column["board_id"] != board_id or column["closed"]:
                raise CannotTell("the list %s is no longer an open list of the board that was checked (it is on board id %s)" % (column["id"], column["board_id"]))
            cards, _, _ = search_key(conn, board_id, key)
            if len(cards) > 1:
                raise CannotTell("%d cards carry the key %s: card id %s" % (len(cards), key, ", ".join(card["id"] for card in cards)))
            if not cards:
                return {}, None
            card = cards[0]
        else:
            status, card = read_card(conn, card_id)
            if card is None or card["board_id"] != board_id or carries(card["desc"], key) != "line":
                raise CannotTell("card id %s is no longer on the board with its key line (status %d): it was deleted, moved to another board, or its key line was edited out" % (card_id, status))
            carrying = [other["id"] for other in search_key(conn, board_id, key)[0]]
            if not carrying:
                return {}, None                # the card answers by its id and is not yet among the board's cards: it has not shown there yet
            if carrying != [card_id]:
                raise CannotTell("the key %s is no longer carried by this write's card alone: it is carried by card id %s" % (key, ", ".join(carrying)))
        done, wrong, _, _ = card_state(card, read_checklists(conn, card["id"]), request, label_ids)
        if wrong:
            raise CannotTell("card id %s now disagrees with the request: %s" % (card["id"], "; ".join(wrong)))
        return done, card

    def sent_any():
        return conn.posted() > 0

    def stop(problem):
        """Before any call of this run, a change is a refusal. After one, a person must look: the write is part done."""
        if sent_any():
            return NeedsLooking(problem)
        return Refused(problem)

    saved["state"] = "writing"
    save_json(preview_file, saved)
    save_json(written_file, result)            # written down BEFORE any request goes
    say("Confirmed at %s. The calls below are made by this same run of the command." % stamp(confirmed))
    say("")
    current = {"step": None, "sent": False}
    calls = 0
    try:
        for number, step in enumerate(plan, 1):
            if step["state"] == "there":
                continue
            label = step["step"]
            try:
                now_there, _ = look()             # the last read before this call
            except CannotTell as lost:
                raise stop("just before step %d: %s. %s" % (number, lost, "Nothing was sent" if not sent_any() else "This step was not sent"))
            if now_there != have:
                extra, gone = sorted(set(now_there) - set(have)), sorted(set(have) - set(now_there))
                raise stop("just before step %d, Trello did not hold what the preview saw and this run has added%s%s. %s" % (
                    number, ": THERE NOW, and not put there by this run: %s" % ", ".join(extra) if extra else "", ": NO LONGER THERE: %s" % ", ".join(gone) if gone else "",
                    "Nothing was sent" if not sent_any() else "This step was not sent"))
            if not keep(claim):
                raise stop("just before step %d, this run's claim on the key had been taken by another run, so it sends nothing more. %s" % (number, "Nothing was sent" if not sent_any() else "This step was not sent"))
            if step["kind"] == "card":
                path, body = "/cards", {"idList": proposal["list_id"], "name": proposal["title"], "desc": proposal["description"], "pos": "bottom"}
            elif step["kind"] == "checklist":
                path, body = "/checklists", {"idCard": card_id, "name": proposal["checklist"], "pos": "bottom"}
            elif step["kind"] == "item":
                path, body = "/checklists/%s/checkItems" % have["the checklist"], {"name": step["text"], "pos": "bottom"}
            else:
                path, body = "/cards/%s/idLabels" % card_id, {"value": label_ids[step["text"]]}
            note["calls"].append({"step": label, "sent_at": stamp(now_utc()), "came_back": "nothing yet", "preview": code})
            save_note(args.state, note)            # written down BEFORE the call goes
            answered, answer = None, {}
            current.update(step=label, sent=True)
            try:
                answered, answer = conn.post(step["kind"], path, body)
            except (OSError, TimeoutError) as err:
                say("Step %d, %s: the call was sent and NO ANSWER came back (%s). It was not sent again. Reading Trello to see:" % (number, label, type(getattr(err, "reason", err)).__name__))
            accepted = answered == 200
            answered_id = answer.get("id") if accepted and isinstance(answer, dict) and isinstance(answer.get("id"), str) and TRELLO_ID.fullmatch(answer["id"]) else None
            if step["kind"] == "label":
                answered_id = label_ids[step["text"]] if accepted else None       # Trello answers with the card's labels, not with a new id
            if step["kind"] == "card" and answered_id:
                card_id = answered_id              # known from here on, whatever happens next
                note.update(card_id=card_id)
                save_note(args.state, note)
            new_id = None
            for attempt in range(READ_AGAIN + 1):
                try:
                    there, card = look()
                except CannotTell as lost:
                    raise NeedsLooking("step %d, %s, was sent, and what Trello holds could then not be worked out: %s" % (number, label, lost))
                new_id = there.get(label)
                if new_id or not (accepted or answered is None) or attempt == READ_AGAIN:
                    break
                say("  Trello does not show it yet. Reading again in %d seconds. The call is not sent again." % PAUSE_SECONDS)
                pause()
            note["calls"][-1]["came_back"] = "no answer" if answered is None else "status %d" % answered
            if answered is not None and not accepted:
                current["sent"] = False
                save_note(args.state, note)
                if answered in REFUSALS and not new_id:
                    result["steps"][number - 1]["by"] = "Trello refused it (%d)" % answered
                    problem = "Trello answered %d to step %d, %s, and read back afterwards it is not there, so it was not done. What Trello said in refusing is not repeated here" % (answered, number, label)
                    if calls:
                        raise NeedsLooking(problem + ". THE STEPS BEFORE IT WERE DONE, so the write is part done. Preview again: it finds what is there")
                    raise NotWritten(problem)
                raise NeedsLooking("Trello answered %d to step %d, %s. Read back afterwards, it is %s. IT IS NOT KNOWN whether it will still arrive. Preview again in a minute"
                                   % (answered, number, label, "there" if new_id else "not there"))
            if not new_id:
                current["sent"] = False
                save_note(args.state, note)
                result["steps"][number - 1]["by"] = "sent, and not there when read back"
                raise NeedsLooking("step %d, %s, was sent%s, and read back afterwards it is NOT THERE. IT IS NOT KNOWN whether it will still arrive. It was not sent again. "
                                   "Preview again in a minute: it finds what is there%s" % (number, label, " and Trello accepted it" if accepted else " and no answer came",
                                                                                           ". Until a person has looked, it will not offer this step again"))
            if answered_id and new_id != answered_id:
                current["sent"] = False
                raise NeedsLooking("step %d, %s: Trello answered with the id %s, and read back afterwards the one that is there has the id %s. Look at the card" % (number, label, answered_id, new_id))
            if step["kind"] == "card":
                card_id = new_id
                note.update(card_id=card_id)
                result["card"] = {"id": card["id"], "short": card["short"]}
            calls += 1
            have[label] = new_id
            note["calls"][-1]["id"] = new_id
            save_note(args.state, note)
            result["steps"][number - 1].update(id=new_id, by="done by this run at %s" % stamp(now_utc()))
            save_json(written_file, result)        # kept at once, so that the new id is not lost
            current["sent"] = False
            say("Step %d DONE: %s. %s id %s.%s" % (number, what_step(step, proposal), {"card": "Card", "checklist": "Checklist", "item": "Item", "label": "Label"}[step["kind"]], new_id,
                                                  "" if accepted else " No answer came to the call; it was found by reading Trello."))
            if there != have:
                raise NeedsLooking("after step %d, Trello holds something this run did not put there, or lacks something it did. Look at the card" % number)
            if args.stop_after and calls == args.stop_after and number < len(plan) and any(later["state"] == "to do" for later in plan[number:]):
                raise Stopped("STOPPED ON PURPOSE after %s (--stop-after %d), as an interruption would stop it. %d of this run's %d steps were done. THE WRITE IS PART DONE"
                              % (plural(calls, "call"), args.stop_after, calls, len(todo)))
        say("")
        say("Read back from Trello after the last call. Each line is worked out afresh from what Trello returns now:")
        try:
            carrying = [found["id"] for found in search_key(conn, board_id, key)[0]]
            _, card = read_card(conn, card_id)
            lists = read_checklists(conn, card_id) if card else []
        except CannotTell as lost:
            raise NeedsLooking("the steps were done, and Trello could then not be read back: %s" % lost)
        named = [c for c in lists if c["name"] == proposal["checklist"]]
        as_sent = card is not None and card["desc"].replace("\r\n", "\n") == proposal["description"]
        checks = [("the key %s is carried by exactly one card of the board, card id %s" % (key, card_id), carrying == [card_id]),
                  ("its title is the request's, it is in the list named, and it is not archived", card is not None and (card["title"], card["list_id"], card["closed"]) == (proposal["title"], proposal["list_id"], False)),
                  ("its description %s" % ("is exactly what was previewed, ending in the key line" if as_sent else "HAS BEEN EDITED BY A PERSON, and still has the key line as a line of its own"),
                   card is not None and carries(card["desc"], key) == "line" and not other_keys(card["desc"], key)),
                  ("it has one checklist, %s, with exactly the %s asked for, each once" % (quoted(proposal["checklist"], 80), plural(len(proposal["items"]), "item")),
                   len(lists) == 1 and len(named) == 1 and sorted(i["text"] for i in named[0]["items"]) == sorted(proposal["items"])),
                  ("its labels are exactly the %d asked for" % len(label_ids), card is not None and sorted(card["labels"]) == sorted(label_ids.values()))]
        for what, ok in checks:
            say("  %s: %s" % (what, "yes" if ok else "NO"))
        result["read_back"] = [[what, ok] for what, ok in checks]
        if not all(ok for _, ok in checks):
            raise NeedsLooking("the steps were done and the card does not read back as asked. See the lines marked NO")
        result["status"] = "complete"
        save_json(written_file, result)
    except (Refused, NeedsLooking, CannotTell, Stopped, KeyboardInterrupt, Exception) as stopped:
        if current["sent"]:                         # a call was sent and the run stopped before it was read back
            for row in result["steps"]:
                if row["step"] == current["step"]:
                    row["by"] = "sent, and NOT READ BACK"
        done_now = sum(1 for row in result["steps"] if row["by"].startswith("done by this run"))
        result["status"] = ("nothing sent" if not sent_any() else "every step of this run was done, and the card did NOT read back as asked" if done_now == len(todo)
                            else "stopped part way: %d of this run's %d steps done" % (done_now, len(todo)))
        saved["state"] = "stopped part way" if sent_any() else "refused before anything was sent"
        try:
            save_json(written_file, result)
            save_json(preview_file, saved)
        except OSError:
            pass
        if sent_any() and not isinstance(stopped, NotWritten):
            say("")
            finish(args, result)                     # what is and is not known is recorded, whatever stopped the run
            say("")
            requests_line(conn)
            if isinstance(stopped, (Refused, CannotTell)):
                raise NeedsLooking("a call was sent, and a step after it could not be done: %s" % stopped)
            if isinstance(stopped, Stopped):
                raise NeedsLooking(str(stopped))
        raise
    saved["state"] = "written"
    save_json(preview_file, saved)
    say("")
    finish(args, result)
    say("")
    requests_line(conn)
    say("")
    say("ALL DONE: the write of the key %s is complete, as one card, card id %s. %s by this run." % (key, card_id, "1 step was done" if calls == 1 else "%d steps were done" % calls))
    return 0


def result_lines(result):
    back = result["read_back"]
    lines = ["Key: %s" % result["key"],
             "Board id: %s, on the sandbox allowlist" % result["board_id"],
             "List id: %s" % result["list_id"],
             "Card id: %s" % ("%s (short link %s)" % (result["card"]["id"], result["card"]["short"]) if result["card"] else "none: no card is known to have been created"),
             "Request: %s (file sha256 %s)" % (result["source"], result["source_sha"]),
             "Status: %s" % result["status"],
             "The steps, and the identifier of what each created or found:"]
    for number, row in enumerate(result["steps"], 1):
        lines.append("  %d. %s: %s. %s" % (number, row["step"], "%s id %s" % (row["kind"], row["id"]) if row.get("id") else "no id", row["by"][0].upper() + row["by"][1:]))
    lines += ["Confirmed by: %s, at %s" % (result["confirmed_by"], result["confirmed_at"]),
              "Preview: fingerprint %s, made %s" % (result["fingerprint"][:12], result["preview_made_at"]),
              "Read back from Trello after the last call: %s" % ("as asked: one card with the key, and every step there once" if back and all(ok for _, ok in back)
                                                                 else ("not read back as a whole by this run" if not back else "NOT as asked. See the run's output")),
              "To go on after a stop: preview again with the same request. It finds the card by its key and offers only what is missing",
              "To reverse: archive or delete the card in Trello, by hand. This workflow does not delete anything"]
    return lines


def finish(args, result):
    lines = result_lines(result)
    say("RESULT RECORD")
    for line in lines:
        say("  " + line)
    if getattr(args, "result", None):
        PENDING["result"] = (args.result, "\n".join(["# Result record: one card written in several steps to Trello", ""] + [("  - " + line.strip()) if line.startswith("  ") else "- " + line for line in lines]) + "\n")
        say("")
        say("The result record is to be saved as Markdown where --result said, once this output has been searched for credentials.")


OWN_FILES = {      # how each kind of file this tool saves begins. A file that is there and begins otherwise is not written over
    "log": re.compile(rb"(PREVIEW\. Nothing has been written\.|NOTHING TO DO\. Nothing has been written\.|CONFIRMATION for preview [0-9a-f]{12}, given by: |"
                      rb"TEST CLOCK: pretending it is |\nREFUSED: |\nA PERSON NEEDS TO LOOK: |\nCANNOT TELL: )"),
    "result": re.compile(rb"# Result record: one card written in several steps to Trello\n"),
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


def cannot_tell(problem):
    say("")
    say("CANNOT TELL: %s." % problem)
    for line in getattr(problem, "theirs", ()):
        say(line, "  " + NOT_SAVED % len(line))
    say("Nothing has been written by this run. A person needs to look.")
    return 2


def run(args, conn):
    """One command, start to finish. Returns the exit code; what it said is in LINES."""
    try:
        try:
            return {"preview": cmd_preview, "confirm": cmd_confirm}[args.command](args, conn)
        except NotWritten as refusal:
            say("")
            say("REFUSED: %s." % refusal)
            return 1
        except Refused as refusal:
            if conn.posted():
                raise NeedsLooking("a call was sent, and a step after it could not be done: %s" % refusal)
            PENDING.clear()
            return refused(refusal)
        except CannotTell as problem:
            if conn.posted():
                raise NeedsLooking("a call was sent, and what Trello holds could then not be worked out: %s" % problem)
            PENDING.clear()
            return cannot_tell(problem)
        except NeedsLooking:
            raise
        except KeyboardInterrupt:
            if conn.posted():
                raise NeedsLooking("a call was sent, and the run was then interrupted. THE WRITE MAY BE PART DONE. Preview again: it finds what is there")
            PENDING.clear()
            return refused("the run was interrupted before anything was sent")
        except Exception as failure:  # nothing may hide what was already sent
            if conn.posted():
                raise NeedsLooking("a call was sent, and the program then failed (%s). THE WRITE MAY BE PART DONE. Preview again: it finds what is there" % type(failure).__name__)
            PENDING.clear()
            return refused("the program failed before anything was sent (%s)" % type(failure).__name__)
    except NeedsLooking as problem:
        say("")
        say("A PERSON NEEDS TO LOOK: %s." % problem)
        say("Do not confirm again with this fingerprint. Preview again with the same request: it searches the board for the key and offers only what is missing.")
        return 2


def person_present(stream):
    """True if the run was started from a terminal. It keeps out a program that has none. It does not prove who typed."""
    try:
        return bool(stream.isatty())
    except (AttributeError, ValueError):
        return False


def main(argv=None):
    parser = argparse.ArgumentParser(description="Make one card with its checklist and labels in several calls, so that an interrupted write is resumed and never repeated.")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("preview", "confirm"):
        sub = commands.add_parser(command)
        sub.add_argument("--source", choices=("live", "fake"), required=True)
        sub.add_argument("--state", required=True, help="the folder where previews, notes of keys and write records are kept")
        sub.add_argument("--log", help="also save the output here, with other people's text left out")
        sub.add_argument("--request", required=True, help="the request file")
        sub.add_argument("--allowlist", required=True, help="the sandbox allowlist")
        if command == "confirm":
            sub.add_argument("--fingerprint")
            sub.add_argument("--confirmed-by")
            sub.add_argument("--result", help="save the result record here, as Markdown")
            sub.add_argument("--stop-after", type=whole_number, default=0, metavar="N", help="stop on purpose after N calls, as an interruption would")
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
        try:
            code = run(args, conn)
        finally:
            if fake is not None:
                fake.save(fake_path)
    except Refused as refusal:
        PENDING.clear()
        if "names a place this tool will not write" in str(refusal) or "a place given for a file cannot be used" in str(refusal):
            args.log = None                 # the refusal is not saved where the run was refused for
        code = refused(refusal)
    text = "\n".join(shown for shown, _ in LINES)
    kept = "\n".join(saved for _, saved in LINES)
    if any(secret and secret in text + "".join(pending[1] for pending in PENDING.values()) for secret in secrets):
        wrote = bool(conn) and conn.posted()
        show("STOPPED: a credential was found in the output, so the output was not shown or saved.%s"
             % (" A WRITE WAS SENT TO TRELLO in this run. Preview again before doing anything else: it searches the board for the key." if wrote else ""))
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
