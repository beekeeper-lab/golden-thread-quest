#!/usr/bin/env python3
"""Posts one comment on one GitHub issue, after a preview that shows its exact text, where the text came from and
WHO CAN SEE IT, and only when that preview is confirmed by its fingerprint. Then reads the issue back. It is built so
that a person can read the preview and say yes. It cannot know that a person did: see WHAT IS NOT ENFORCED.

    comment.py preview --source live|fake --request REQUEST.json --allowlist FILE --state DIR
    comment.py confirm --source live|fake --request REQUEST.json --allowlist FILE --state DIR \
                       --fingerprint CODE --confirmed-by NAME
    comment.py check   --source live|fake --state DIR --fingerprint CODE

A REQUEST names one issue, the visibility the person EXPECTS, the exact text, where it came from, and whom it mentions:

    {"repository": "acme-made-up/sandbox", "issue": 7, "visibility": "private",
     "text": "The export is ready for review.", "source": {"kind": "written"}, "mentions": []}

"text" is the exact comment: 1 to 2000 characters, lines ended with a plain line break, no spaces at the end of a
line. A pull request is an issue to GitHub, and its number may be given; the preview says which it is.

VISIBILITY. A comment on a PUBLIC repository can be read by anyone on the internet, is sent by email at once to
everyone watching, is copied by search engines and archives, and CANNOT BE UNSENT: deleting it later does not recall
the emails or the copies. So the request says which visibility the person EXPECTS: "private", "public", or
"internal" (visible to everyone in the organisation's enterprise). The tool asks GitHub what the repository is.
  - If GitHub's answer is not what the request expects, the run is REFUSED, in capitals: the mistake this guards
    against is not posting in public, it is posting in public while believing it was private.
  - If they agree, the preview states the visibility directly under the text, and for a public repository says what
    that means.
  - At the confirmation, and once more just before the write, GitHub is asked again. After the write it is asked
    again and the read-back says whether the repository still has the visibility the preview showed.

WHERE THE TEXT CAME FROM. "source" is one of two things:
    {"kind": "written"}                      someone wrote this text for this comment. The tool cannot check that.
    {"kind": "file", "path": "notes.md"}     the text was carried from a file. The path is beside the request file or
                                             below it. The tool checks that the file holds the text word for word,
                                             as whole lines, and shows its name and checksum. The preview says IN
                                             CAPITALS that the text was written somewhere else for another purpose,
                                             and, on a public repository, that it is about to become public.
Text carried from an issue or another comment is not supported: save it to a file first, and read it.

WHO IS NOTIFIED. In GitHub, @username in a comment notifies that person, and @organisation/team notifies a whole
team. "mentions" lists the usernames the text is MEANT to mention.
  - EVERY @ FOLLOWED BY A NAME COUNTS AS A MENTION, WHATEVER COMES BEFORE IT, and an @ written as an HTML code
    (&#64;) counts too. This tool counts more than GitHub may. The cost: an email address in a comment is read as
    a mention and refused, and so is code that holds an @. Such text is posted by hand.
  - Every one must be in "mentions", and every name in "mentions" must be in the text. One the request does not
    declare is refused.
  - A team mention is refused: this workflow does not notify a group.
  - Each person mentioned must be a collaborator of the repository, as GitHub answers when asked. Someone who is not
    is refused: on a private repository they would not be told, and on a public one they would be, and they are
    outside the repository.
WHO ELSE IS TOLD. GitHub also tells everyone subscribed to the issue (its author, its assignees, everyone who has
commented, and anyone who chose to) and everyone watching the repository, usually by email with the text in it. The
preview counts the issue's author, assignees and commenters, and gives the number of people watching the repository
as GitHub reports it. WHO SUBSCRIBED BY HAND CANNOT BE READ. So "nobody is mentioned" never means "nobody is told".

TEXT THAT LOOKS LIKE A SECRET is refused, at the preview, before GitHub is asked anything. It is a list of shapes:
access keys and tokens of well-known services, the first line of a private key, a password or key written after a
colon, an equals sign or "is", a sign-in header, a long run of random-looking characters, a payment card number, a
bank account number. The refusal says which kind it saw and on which line, and does not repeat it. IT IS NOT A
GUARANTEE: it misses secrets in other shapes, and PRIVATE CONTENT THAT IS NOT A SECRET AT ALL, such as what was said
in a private discussion, a customer's name or an opinion about one. Only a person reading the preview can judge
that. It also refuses some harmless text: a checksum, a commit id.

WHEN A COMMENT COUNTS AS ALREADY POSTED. Its text is compared with every comment on the live issue WRITTEN BY THE
TOKEN'S OWN ACCOUNT, after both are tidied (capitals, spacing, line breaks, look-alike and unseen characters, quotes
and dashes do not count). A match is reported and nothing is offered. The same words by SOMEONE ELSE do not stop the
post; the preview says so.

confirm   posts the comment of one preview, named by its fingerprint, and only if all of this holds at that moment:
            a fingerprint and the confirming person's name are given;
            the saved preview is unaltered, unused and at most 15 minutes old;
            the request, worked out again against GitHub, is exactly what the preview showed: the repository's
            visibility, who the comment would notify and who else is told included;
            THE ISSUE'S COMMENTS ARE EXACTLY AS THE PREVIEW SAW THEM. If anyone has commented, edited or deleted a
            comment since, the run is refused, and says if the comment asked for is there now;
            the repository and the issue, read once more just before the write, are as the preview showed: the
            same repository and issue by GitHub's own ids, not only by name and number, and with the title read.
          The comment is sent once. Then the issue is read back: there must be one new comment, the one GitHub
          answered with, with exactly the text previewed, written by the token's account. If GitHub gave no id, a
          new comment is taken to be this run's only if it has this text and this writer.
          If GitHub accepts the write and the issue does not show the comment yet, it is read again, up to three
          times, two seconds apart. The write is never sent again.
          This run's claim on the request is checked, and its time brought up to now, before the write.

check     reads the comment of a confirmed preview back from the issue, and the repository's visibility. It writes
          nothing. If the run recorded no comment id (it stopped before reading back), it looks for a comment by
          that account with exactly that text, says what it finds, and ends with the code that means a person
          must look.

What this cannot do. GITHUB DOES NOT REFUSE A SECOND COMMENT WITH THE SAME TEXT, and its request to post one has no
"only if there is none like it" condition. Between the last read and the write there is a moment in which another
run could post the same comment. The read-back counts the new comments and reports more than one for a person to
look at. An issue's latest 1000 comments are read; an issue with that many or more is refused. A repository made
public in the moment between the last look and the write is seen only by the read-back, after the comment is there.
Who has access to a private repository is not listed: the preview says it is private, not who can read it.
A comment can set off automation on the repository, and a reference such as #12 leaves a note on that issue.
That a file holds the text does not show where the text first came from: whoever wrote the request could have
written the file.
WHAT IS NOT ENFORCED. Anyone who can write in the state folder can make, re-open or re-date a saved preview: the
fingerprint is a checksum, not a secret, and a program that can run the preview can read it and confirm. That a
PERSON read the preview is a rule for whoever runs this, not something the tool can know. "written", "mentions" and
the name given with the confirmation are the requester's own statements. A public repository changes what the
preview says and does not stop the post, if the request expects it. The allowlist is the file named on the command
line. What a fine-grained token may do cannot be asked of GitHub; the preview says so.

Other people's text (the issue's title, other people's comments, and usernames found on the issue) is shown on
screen so that a person can check it. It is NOT saved, and nothing in it is acted on. THE OWNER'S NAME in the
repository's name, and the name of the token's own account, are shown on screen and NOT saved: the saved output
writes [owner] and [the token's account]. THE CHECKSUMS OF THE REQUEST FILE AND OF THE ALLOWLIST are shown on screen
and NOT saved either: those files hold the owner's name and little else, so a checksum of one would let a guess at
the name be confirmed. The comment's own text and the usernames in the request come from the request file, and are
saved.

--pretend-minutes-later N (confirm) is for tests: it moves "now" forward. It can only make a preview older.
--log FILE saves the output with other people's text left out. A name ending in .txt.
--result FILE saves the result record as Markdown. A name ending in .md.
Both are saved readable by the person running the tool only, and never inside the tool's own folder.

For a live run the connection comes from the environment variable GITHUB_TOKEN. It is not stored. It is sent in a
header, never in an address. The output is searched for the token before it is shown.

Exit codes: 0 done; 1 refused or not found, nothing written by this run; 2 a person needs to look.
"""
import argparse
import datetime
import hashlib
import html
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

API = "https://api.github.com"
API_VERSION = "2022-11-28"
LIMIT_MINUTES = 15
CLAIM_MINUTES = 10
TIMEOUT_SECONDS = 30
MAX_TEXT = 2000
MAX_MENTIONS = 10
MAX_FILE = 1024 * 1024
MAX_JSON = 256 * 1024     # a request or an allowlist larger than this is not read
SHOWN_WIDTH = 96           # a line of the comment longer than this is continued on the next row of the preview
PAGE = 100                 # how many comments are asked for at once
PAGES = 10                 # and how many times. An issue with PAGE * PAGES comments or more is refused
SHOWN_RECENT = 5
REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,60}")
REPOSITORY = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9._-]{1,100}")
LOGIN = re.compile(r"[a-z0-9][a-z0-9-]{0,38}")
MENTION = re.compile(r"@([A-Za-z0-9][A-Za-z0-9_-]*)(/[A-Za-z0-9._-]+)?")     # every @ followed by a name, WHATEVER COMES BEFORE IT. It counts more than GitHub may
VISIBILITIES = ("private", "public", "internal")
TIME_FORMAT = "%Y-%m-%d %H:%M:%S UTC"
WRITE_PATH = re.compile(r"/repos/[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9._-]{1,100}/issues/[1-9][0-9]{0,8}/comments")
REFUSALS = (400, 401, 403, 404, 410, 422)   # answers that mean GitHub did not take the write. Any other failure is not taken to mean that
UNSEEN = re.compile("[\\x00-\\x1f\\x7f-\\xa0\\u00ad\\u034f\\u061c\\u115f\\u1160\\u2000-\\u200f\\u2028\\u2029\\u202a-\\u202e\\u205f-\\u2069\\u2800\\u3000\\u3164\\ufeff\\ud800-\\udfff\\U000e0000-\\U000e007f]")
MARKUP = re.compile(r"[|`<>\[\]]")       # characters that mean something to a Markdown page. Shown as a question mark
NOT_SAVED = "[shown on screen and not saved: %d characters]"
ACCOUNT = "[the token's account]"

READ_AGAIN = 3       # how many times the issue is read after a write that GitHub accepted, if it does not show the comment yet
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

# More shapes, for this workflow: (what it is called in the refusal, the shape). Put together from pieces, as above.
MORE_PRIVATE = [
    ("a token in the shape a code-hosting site uses", r"\bgh[pousr]_[A-Za-z0-9_]{30,}"),
    ("a key, password or token written after a colon or an equals sign", r"(?i)[A-Z0-9_]*(?:PASS" + r"WORD|PASS" + r"WD|SEC" + r"RET_?KEY|PRIVATE_?KEY|API_?KEY)[A-Z0-9_]*\s*[:=]\s*[\"']?[^\s\"']{4,}"),
    ("a key, password or token written after a colon or an equals sign", r"(?i)(?<![a-z])(?:pass" + r"word|pass" + r"wd|pass" + r"wort|pw" + r"d|pin)\s*[:=]\s*[\"']?[^\s\"']{4,}"),
    ("a name and password given to a command", r"(?:^|\s)(?:-u|--user)\s+[^\s:]+:[^\s:]{4,}"),
    ("an address that lets anyone post to a chat channel", r"(?i)(?:discord(?:app)?\.com/api/webhooks/|hooks\.slack\.com/services/)[A-Za-z0-9/_-]{8,}"),
    ("a key in the shape a payment, mail or AI service uses", r"\bGOC" + r"SPX-[A-Za-z0-9_-]{16,}"),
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
    """A write was sent, and GitHub's answer and a read afterwards show that nothing was written."""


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
        return "(GitHub gave no text)"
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


def unsummed(text):
    """A line as it is saved: a checksum of the request file or of the allowlist is left out."""
    return re.sub(r"sha256 [0-9a-f]{16,64}", "sha256 [shown on screen and not saved: the file holds the owner's name]", text)


def more_private(text):
    """As looks_private, for the shapes this workflow adds: (what kind, the line it is on), or None."""
    text = "\n".join(unicodedata.normalize("NFKC", line) for line in text.split("\n"))
    for what, shape in MORE_PRIVATE:
        found = re.search(shape, text, re.M)
        if found:
            return what, text.count("\n", 0, found.start() + (1 if found.group(0)[:1].isspace() else 0)) + 1
    return None


def masked(repository):
    """A repository's name as it is saved: the owner's name is left out. A repository named after its owner, as
    owner/owner or owner/owner.github.io are, would give the owner away, so its own name is left out too."""
    owner, name = repository.split("/", 1)
    return "[owner]/" + ("[a name that holds the owner's name]" if owner.casefold() in name.casefold() else name)


def hidden(path):
    """An address as it is saved: whatever stands where the owner and the repository's name stand is replaced, however
    it is written."""
    found = re.fullmatch(r"/repos/([^/]+)/([^/]+)(/.*)?", path)
    return path if not found else "/repos/%s%s" % (masked("%s/%s" % (found.group(1), found.group(2))), found.group(3) or "")


# ---------------------------------------------------------------- the connection


class Connection:
    """Every request goes through here and is written down. Only `confirm` is given a way to write."""

    def __init__(self, get, post):
        self._get, self._post = get, post
        self.sent = []
        self.scopes = None          # what GitHub says a classic token may do, from a header of its answers. A fine-grained token gets none

    def posted(self):
        return any(method == "POST" for method, _ in self.sent)

    def get(self, path, params=None):
        self.sent.append(("GET", path))
        try:
            status, headers, body = self._get(path, params)
        except (OSError, TimeoutError) as err:
            reason = "could not reach GitHub (%s)" % type(getattr(err, "reason", err)).__name__
            if self.posted():
                raise NeedsLooking("after a write was sent, a read failed: %s" % reason)
            raise Refused(reason)
        head = {str(name).lower(): str(value) for name, value in (headers or {}).items()}
        if "x-oauth-scopes" in head:
            self.scopes = head["x-oauth-scopes"]
        if status in (403, 429) and (head.get("x-ratelimit-remaining") == "0" or "retry-after" in head):
            problem = "GitHub is limiting how many requests this token may make (status %d). Wait, and preview again" % status
            if self.posted():
                raise NeedsLooking("after a write was sent, a read was refused: %s" % problem)
            raise Refused(problem)
        if status in (301, 302, 307, 308):
            raise Refused("GitHub redirected a request: the repository was renamed or moved, and this workflow does not follow it")
        return status, body

    def post_comment(self, repository, number, text):
        """One new comment on one issue: its text. Nothing else."""
        if self._post is None:
            raise Refused("this command has no way to write")
        path = "/repos/%s/issues/%s/comments" % (repository, number)
        if not (isinstance(number, int) and not isinstance(number, bool) and WRITE_PATH.fullmatch(path) and good_text(text)):
            raise Refused("a write names the repository and the issue's number and gives the comment's text")
        self.sent.append(("POST", path))
        status, _, body = self._post(path, None, {"body": text})
        return status, body


def make_live(may_write, opener=None):
    token = os.environ.get("GITHUB_TOKEN", "")
    if not token:
        raise Refused("the environment variable GITHUB_TOKEN is not set")
    opener = opener or urllib.request.build_opener(NoRedirect)

    def send(method, path, params, body):
        url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
        data = json.dumps(body).encode("utf-8") if body is not None else None
        request = urllib.request.Request(url, data=data, method=method)
        request.add_header("Authorization", "Bearer %s" % token)      # in a header, never in the address
        request.add_header("Accept", "application/vnd.github+json")
        request.add_header("X-GitHub-Api-Version", API_VERSION)
        request.add_header("User-Agent", "github-add-comment-skill")
        if data is not None:
            request.add_header("Content-Type", "application/json")
        try:
            with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
                status, headers, raw = response.status, dict(response.headers), response.read()
        except urllib.error.HTTPError as err:
            status, headers, raw = err.code, dict(err.headers or {}), b""              # what GitHub says in refusing is not read
            err.close()
        except http.client.HTTPException as err:
            raise OSError(type(err).__name__)
        try:
            parsed = json.loads(raw.decode("utf-8")) if raw.strip() else {}
        except (ValueError, RecursionError):
            parsed = {}
        return status, headers, parsed

    def get(path, params=None):
        return send("GET", path, params, None)

    def post(path, params, body):
        ok = WRITE_PATH.fullmatch(path) is not None and not params and isinstance(body, dict) and set(body) == {"body"} and good_text(body["body"])
        if not ok:
            raise Refused("the only write this workflow sends is one new comment on one issue: its text, and nothing else")
        return send("POST", path, params, body)

    return Connection(get, post if may_write else None), [token]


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
    entries = data.get("sandbox_repositories") if isinstance(data, dict) else None
    if not isinstance(entries, list) or not all(isinstance(entry, str) and REPOSITORY.fullmatch(entry) for entry in entries):
        raise Refused("the sandbox allowlist must hold a list of repositories named sandbox_repositories, each written owner/name")
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    return set(entry.lower() for entry in entries), "the file %s, sha256 %s, which lists %s" % (os.path.basename(path), sha[:16], plural(len(set(entries)), "repository").replace("repositorys", "repositories"))


def good_text(text):
    """A comment's text: 1 to 2000 characters, lines ended by a plain line break, no line ending in a space, no empty
    first or last line, and no character that cannot be seen."""
    if not isinstance(text, str) or not 1 <= len(text) <= MAX_TEXT or text != text.strip() or tidy(text) == "":
        return False
    return all(line == line.rstrip() and not any(unseen(ch) for ch in line) for line in text.split("\n"))


def mentions_in(text):
    """Every @ in the text that is followed by a name, whatever comes before it: (the people, in small letters, each
    once, in order; the teams, written organisation/team). GitHub may read fewer of them as mentions. None that
    GitHub reads as one should be missed."""
    people, teams = [], []
    for name, team in MENTION.findall(text) + MENTION.findall(html.unescape(text)):          # an @ written as an HTML code, such as &#64;, is an @ once GitHub shows it
        if team:
            if (name + team).lower() not in teams:
                teams.append((name + team).lower())
        elif name.lower() not in people:
            people.append(name.lower())
    return people, teams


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
    if not isinstance(data, dict) or set(data) != {"repository", "issue", "visibility", "text", "source", "mentions"}:
        raise Refused("the request must have exactly 'repository', 'issue', 'visibility', 'text', 'source' and 'mentions'")
    if not isinstance(data["repository"], str) or not REPOSITORY.fullmatch(data["repository"]):
        raise Refused("'repository' is written owner/name. An address is not accepted")
    number = data["issue"]
    if not isinstance(number, int) or isinstance(number, bool) or not 1 <= number <= 999999999:
        raise Refused("'issue' is the issue's number, a whole number above zero. A title or an address is not accepted")
    if data["visibility"] not in VISIBILITIES:
        raise Refused("'visibility' says who you EXPECT to be able to read the comment: \"private\", \"public\" or \"internal\". The tool checks it against what GitHub says")
    text = data["text"]
    if not good_text(text):
        raise Refused("'text' is the comment: 1 to %d characters, lines ended by a plain line break, no spaces at the end of a line or of the text, and no unseen characters" % MAX_TEXT)
    private = looks_private(text) or more_private(text)
    if private:
        raise Refused("THE TEXT HOLDS SOMETHING THAT LOOKS LIKE A SECRET: %s, on line %d of the text. On a public repository a comment can be read by anyone and cannot be unsent. "
                      "It is not repeated here. Take it out, or if it is not a secret, reword it so that it does not have that shape" % private)
    declared = data["mentions"]
    if not isinstance(declared, list) or len(declared) > MAX_MENTIONS or not all(isinstance(n, str) and LOGIN.fullmatch(n) for n in declared) or len(set(declared)) != len(declared):
        raise Refused("'mentions' is a list of up to %d usernames, in small letters without the @, each once. For a comment that mentions nobody it is []" % MAX_MENTIONS)
    found, teams = mentions_in(text)
    if teams:
        raise Refused("THE TEXT MENTIONS THE TEAM @%s, which notifies a whole group of people. This workflow does not do that. Mention the people by name, or post it by hand" % teams[0])
    undeclared, unused = [n for n in found if n not in declared], [n for n in declared if n not in found]
    if undeclared:
        raise Refused("THE TEXT HOLDS A MENTION THE REQUEST DOES NOT DECLARE: @%s. A mention notifies that person. Every @name in the text must be listed in 'mentions', "
                      "so that nobody is notified without the request saying so. An @ followed by a name is counted wherever it stands, an email address included, and an @ written as an HTML code too. "
                      "A name with an underscore in it cannot be declared. Text that needs an @ which is not a mention, such as code, cannot be posted with this workflow: post it by hand" % ", @".join(undeclared))
    if unused:
        raise Refused("'mentions' lists %s, and the text does not mention them" % ", ".join(unused))
    source = read_source(data["source"], path, text)
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    return {"name": name[:-5], "repository": data["repository"], "issue": number, "expects": data["visibility"], "text": text, "origin": source, "mentions": list(declared), "source": name, "source_sha": sha}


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
            say("NOTE: an earlier run left its claim on this request (last renewed at %s) and %s. Its claim is taken over." % (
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


# ---------------------------------------------------------------- reading GitHub


def read_me(conn):
    status, body = conn.get("/user")
    if status == 401:
        raise Refused("GitHub rejected the token (401). Check GITHUB_TOKEN. A token also stops working when it expires")
    if status != 200 or not isinstance(body, dict) or not isinstance(body.get("login"), str) or not isinstance(body.get("id"), int) or isinstance(body.get("id"), bool):
        raise Refused("GitHub did not say which account this token belongs to (status %d). A token that is not a person's, such as an app's, has no account, and this workflow needs one" % status)
    return {"login": body["login"], "id": body["id"]}


def read_repository(conn, name):
    status, body = conn.get("/repos/%s" % name)
    if status == 401:
        raise Refused("GitHub rejected the token (401). Check GITHUB_TOKEN")
    if status in (403, 404):
        raise Refused("GitHub answered %d for the repository. It does not exist, or this token may not see it" % status)
    may = body.get("permissions") if status == 200 and isinstance(body, dict) else None
    ok = (isinstance(may, dict) and isinstance(body.get("full_name"), str) and body["full_name"].lower() == name.lower() and isinstance(body.get("private"), bool)
          and isinstance(body.get("archived"), bool) and isinstance(body.get("id"), int))
    if not ok:
        raise Refused("GitHub's answer for the repository could not be used (status %d): it does not give the repository's visibility and what this account may do there. Nothing is assumed" % status)
    if body.get("visibility") is not None and body["visibility"] not in VISIBILITIES:
        raise Refused("GitHub's answer for the repository gives a visibility this workflow does not know, so nothing is assumed")
    visibility = body["visibility"] if body.get("visibility") is not None else ("private" if body["private"] else "public")          # an older answer has only the private flag
    if (visibility == "public") == body["private"]:
        raise Refused("GitHub's answer for the repository says two different things about its visibility, so nothing is assumed")
    watchers = body.get("subscribers_count")
    return {"name": body["full_name"], "id": body["id"], "visibility": visibility, "archived": body["archived"], "disabled": body.get("disabled") is True,
            "may": sorted(key for key in ("admin", "maintain", "push", "triage", "pull") if may.get(key) is True),
            "watchers": watchers if isinstance(watchers, int) and not isinstance(watchers, bool) else None}


def read_issue(conn, repository, number):
    status, body = conn.get("/repos/%s/issues/%d" % (repository, number))
    if status in (404, 410):
        raise Refused("GitHub answered %d for issue %d. It does not exist in that repository, or was deleted" % (status, number))
    author = body.get("user") if status == 200 and isinstance(body, dict) else None
    people = body.get("assignees") if isinstance(author, dict) else None
    ok = (isinstance(author, dict) and body.get("number") == number and isinstance(body.get("id"), int) and not isinstance(body.get("id"), bool) and body.get("state") in ("open", "closed")
          and isinstance(body.get("locked"), bool) and isinstance(author.get("login"), str)
          and isinstance(author.get("id"), int) and isinstance(people, list) and all(isinstance(p, dict) and isinstance(p.get("login"), str) and isinstance(p.get("id"), int) for p in people))
    if not ok:
        raise Refused("GitHub's answer for issue %d could not be used (status %d)" % (number, status))
    return {"number": number, "id": body["id"], "state": body["state"], "locked": body["locked"], "pull": "pull_request" in body, "title": clean_line(body.get("title"), 100),
            "title_sha": sha_of(body.get("title") if isinstance(body.get("title"), str) else "")[:16],
            "author": {"login": author["login"], "id": author["id"]}, "assignees": [{"login": p["login"], "id": p["id"]} for p in people]}


def read_comments(conn, repository, number):
    """The issue's comments as GitHub has them NOW, oldest first: [{"id", "text", "by", "login"}]. Asked for a page at
    a time until a page is not full. An issue with as many comments as are read, or more, is refused."""
    found = []
    for page in range(1, PAGES + 1):
        status, body = conn.get("/repos/%s/issues/%d/comments" % (repository, number), {"per_page": str(PAGE), "page": str(page)})
        if status != 200 or not isinstance(body, list):
            raise Refused("GitHub did not give the issue's comments (status %d), so the check for a comment already posted cannot be made" % status)
        for raw in body:
            writer = raw.get("user") if isinstance(raw, dict) else None
            if isinstance(raw, dict) and "user" in raw and writer is None:
                writer = {"id": 0, "login": "an account that has been deleted"}          # GitHub may give no writer for a comment whose account is gone
            ok = (isinstance(writer, dict) and isinstance(raw.get("id"), int) and not isinstance(raw.get("id"), bool) and isinstance(raw.get("body"), str)
                  and isinstance(writer.get("id"), int) and not isinstance(writer.get("id"), bool) and isinstance(writer.get("login"), str))
            if not ok:
                raise Refused("GitHub's list of the issue's comments could not be read, so the check for a comment already posted cannot be made")
            found.append({"id": raw["id"], "text": raw["body"], "by": writer["id"], "login": writer["login"]})
        if len(body) < PAGE:
            break
    else:
        raise Refused("the issue has %d comments or more, which is as many as this workflow reads. With older ones unread it could not say that the comment is not there already, "
                      "or that nothing else changed. Post on this issue by hand" % (PAGE * PAGES))
    if len(set(c["id"] for c in found)) != len(found):
        raise Refused("GitHub's list of the issue's comments names one comment twice: a comment was added or removed while the pages were being read. Preview again")
    return sorted(found, key=lambda c: c["id"])


def is_collaborator(conn, repository, login):
    """Whether GitHub says this person is a collaborator of the repository: True, False, or None if it would not say."""
    status, _ = conn.get("/repos/%s/collaborators/%s" % (repository, login))
    return True if status == 204 else False if status == 404 else None


# ---------------------------------------------------------------- what a request means


def state_of(comments):
    """One short code for an issue's comments as GitHub has them: each one's id, text and writer, in order. Any change changes it."""
    return sha_of(canonical([[c["id"], c["text"], c["by"]] for c in comments]))[:16]


def may_comment(repository, issue):
    """(whether this account may comment on this issue, in words why). GitHub lets anyone who can read a repository
    comment on its issues, unless the conversation is locked: then only people who may write to the repository."""
    writer = any(key in repository["may"] for key in ("admin", "maintain", "push", "triage"))
    if issue["locked"] and not writer:
        return False, "the conversation is LOCKED, and only people who may write to the repository may comment on it"
    if not repository["may"]:
        return False, "GitHub says this account may do nothing in this repository"
    return True, "this account's rights here: %s%s" % (", ".join(repository["may"]), ". The conversation is locked, and people who may write to the repository may still comment" if issue["locked"] else "")


def facts_of(issue):
    """What of an issue must be the same at the confirmation as at the preview: that it is the same issue, with the
    title the person read, in the same state."""
    return {key: issue[key] for key in ("number", "id", "state", "locked", "pull", "title_sha")}


def audience(issue, comments, repository, me):
    """Who is told of a new comment without being mentioned: counts and one short code; nobody's name or id."""
    others = {}
    for person in [issue["author"]] + issue["assignees"] + [{"login": c["login"], "id": c["by"]} for c in comments]:
        if person["id"] != me["id"]:
            others[person["id"]] = person["login"]
    return {"on_issue": len(others), "watchers": repository["watchers"], "who": sha_of(canonical(sorted(others)))[:16]}, [others[key] for key in sorted(others)]


def build_proposal(conn, request, allowlist_path):
    """The one place that decides what a request means. The preview shows its result; confirm compares with it.
    Returns (proposal, what was read)."""
    allowed, note = load_allowlist(allowlist_path)
    if request["repository"].lower() not in allowed:
        raise Refused("the repository %s is not on the sandbox allowlist (%s). This workflow writes only to a repository listed there. Nothing was asked of GitHub"
                      % (masked(request["repository"]), os.path.basename(allowlist_path)))
    me = read_me(conn)
    repository = read_repository(conn, request["repository"])
    if repository["visibility"] != request["expects"]:
        raise Refused("THE REQUEST EXPECTS THIS REPOSITORY TO BE %s, AND GITHUB SAYS IT IS %s.%s Nothing is posted. What the person who asked believes about this repository is not so. "
                      "TELL THEM. Only they can say whether the comment is still wanted there, knowing who can read it" % (
                          request["expects"].upper(), repository["visibility"].upper(),
                          " ANYONE ON THE INTERNET COULD READ A COMMENT THERE, and it could not be unsent." if repository["visibility"] == "public" else ""))
    if repository["archived"] or repository["disabled"]:
        raise Refused("the repository is %s. Nothing is posted there" % ("archived, and can only be read" if repository["archived"] else "disabled"))
    issue = read_issue(conn, repository["name"], request["issue"])
    allowed_to, why = may_comment(repository, issue)
    if not allowed_to:
        raise Refused("this account may not comment on issue %d: %s" % (issue["number"], why))
    notified = []
    for login in request["mentions"]:
        inside = is_collaborator(conn, repository["name"], login)
        if inside is not True:
            raise Refused("THE TEXT MENTIONS @%s, %s. %s So it is not posted. A username is matched exactly" % (
                login, "AND GITHUB WOULD NOT SAY WHETHER THEY ARE A COLLABORATOR OF THIS REPOSITORY" if inside is None else "WHO IS NOT A COLLABORATOR OF THIS REPOSITORY",
                "On a public repository they would be notified, and they are outside it." if repository["visibility"] == "public" else "Whether they would be notified is not known from here."))
        notified.append({"login": login, "self": login == me["login"].lower()})
    comments = read_comments(conn, repository["name"], issue["number"])
    same_mine = [c["id"] for c in comments if c["by"] == me["id"] and tidy(c["text"]) == tidy(request["text"])]
    same_others = sum(1 for c in comments if c["by"] != me["id"] and tidy(c["text"]) == tidy(request["text"]))
    told, names = audience(issue, comments, repository, me)
    proposal = {"request": request["name"], "source": request["source"], "source_sha": request["source_sha"], "allowlist": note, "account": sha_of(str(me["id"]))[:16],
                "repository": repository["name"], "repository_id": repository["id"], "expects": request["expects"], "visibility": repository["visibility"], "issue": facts_of(issue),
                "text": request["text"], "origin": request["origin"], "notified": notified, "told": told,
                "comments": {"count": len(comments), "state": state_of(comments)},
                "action": "present" if same_mine else "post", "present": same_mine, "same_by_others": same_others, "permission": {"may": repository["may"], "why": why, "scopes": conn.scopes}}
    return proposal, {"me": me, "repository": repository, "issue": issue, "comments": comments, "names": names}


def snapshot(read):
    """One short code for what GitHub returned of the repository and the issue: the repository's visibility, the issue's
    state, and every comment's id, text and writer."""
    return sha_of(canonical([read["repository"]["visibility"], read["repository"]["archived"], read["issue"]["state"], read["issue"]["locked"], state_of(read["comments"])]))[:16]


def fingerprint_of(proposal, made_at):
    return sha_of(canonical({"proposal": proposal, "made_at": made_at}))


def requests_line(conn, repository):
    kinds = sorted(set(method for method, _ in conn.sent))
    say("Requests sent to GitHub: %d. %s" % (len(conn.sent), "Every one was a GET, which reads and cannot change anything."
                                             if kinds == ["GET"] else "Kinds: %s." % ", ".join(kinds)))
    for method, path in conn.sent:
        shown = re.sub(r"(/collaborators/).*", r"\1[a username from the request]", path) if "/collaborators/" in path else path
        say("  %s %s" % (method, shown), "  %s %s" % (method, hidden(shown)))


def where(visibility):
    return {"private": "PRIVATE: it can be read by the people who have been given access to this repository, and by nobody else",
            "internal": "INTERNAL: it can be read by everyone in the organisation's enterprise",
            "public": "PUBLIC: IT CAN BE READ BY ANYONE ON THE INTERNET, signed in to GitHub or not"}[visibility]


def head(proposal, read=None):
    repository, issue = proposal["repository"], proposal["issue"]
    line = "Repository: %s. On the sandbox allowlist: yes."
    say(line % repository, line % masked(repository))
    say("            The allowlist is %s." % proposal["allowlist"], "            The allowlist is %s." % unsummed(proposal["allowlist"]))
    say("%s %d, %s%s." % ("Pull request:" if issue["pull"] else "Issue:     ", issue["number"], issue["state"], ", its conversation locked" if issue["locked"] else ""))
    if read:
        say("            Its title, for you to check it is the one you mean. It is other people's text: shown, and not acted on.")
        say("            | %s" % read["issue"]["title"], "            | " + NOT_SAVED % len(read["issue"]["title"]))


def origin_lines(origin):
    if origin["kind"] == "written":
        return ["WHERE THE TEXT CAME FROM: the request says it was WRITTEN FOR THIS COMMENT. This workflow cannot check that. If it is in fact",
                "  taken from notes, a chat, another issue or an assistant's working, stop here."]
    return ["WHERE THE TEXT CAME FROM: IT WAS CARRIED FROM A FILE, %s (sha256 %s). The file holds it word for word." % (quoted(origin["path"]), origin["sha256"][:16]),
            "  IT WAS WRITTEN SOMEWHERE ELSE, FOR ANOTHER PURPOSE. READ IT AS THE PEOPLE BELOW WOULD, for anything private, before confirming."]


def visibility_lines(proposal):
    visibility = proposal["visibility"]
    lines = ["WHO CAN SEE IT: the repository is %s." % where(visibility), "  The request expects: %s. GitHub says: %s. They agree." % (proposal["expects"], visibility)]
    if visibility == "public":
        lines += ["  A COMMENT HERE IS PERMANENT IN EVERY WAY THAT MATTERS. It is emailed at once to the people listed below, copied by search engines and",
                  "  archives, and shown to anyone who opens the issue. DELETING IT LATER DOES NOT UNSEND IT."]
        if proposal["origin"]["kind"] == "file":
            lines.append("  THIS TEXT WAS CARRIED FROM A FILE AND IS ABOUT TO BECOME PUBLIC. If the file is notes of a private discussion, STOP HERE.")
    else:
        lines.append("  Who has been given access to the repository is not listed here. A repository can be made public later, and its comments with it.")
    lines.append("  NO CHECK HERE CAN TELL WHETHER THE TEXT ITSELF IS PRIVATE: what was said in a private discussion has no shape a program can see. Read it as they would.")
    return lines


def notified_lines(notified):
    if not notified:
        return ["WHO IS NOTIFIED BY A MENTION: nobody. The text holds no @ followed by a name."]
    lines = ["WHO IS NOTIFIED BY A MENTION: %s. Each is declared in the request, and GitHub says each is a collaborator of this repository:" % ("1 person" if len(notified) == 1 else "%d people" % len(notified))]
    for person in notified:
        lines.append("  @%s%s" % (person["login"], " (this is the token's own account)" if person["self"] else ""))
    return lines


def told_lines(told):
    return ["WHO ELSE IS TOLD, WITHOUT A MENTION: GitHub tells everyone subscribed to the issue and everyone watching the repository, usually by",
            "  email with the text in it. That is GitHub's documented behaviour; this tool does not test it.",
            "  On this issue, other than the token's account: its author, its assignees and everyone who has commented: %s." % plural(told["on_issue"], "person").replace("persons", "people"),
            "  Watching the repository, as GitHub reports it: %s." % ("not given" if told["watchers"] is None else plural(told["watchers"], "account")),
            "  WHO SUBSCRIBED TO THE ISSUE BY HAND CANNOT BE READ. Take it that people did."]


# ---------------------------------------------------------------- preview


def cmd_preview(args, conn):
    request = read_request(args.request)
    proposal, read = build_proposal(conn, request, args.allowlist)
    before = snapshot(read)
    again, read_again = build_proposal(conn, request, args.allowlist)
    after = snapshot(read_again)
    if after != before or canonical(again) != canonical(proposal):
        raise Refused("the issue's comments, the issue or the repository changed in GitHub while the preview was being made. Preview again")
    posting, comments, me = proposal["action"] == "post", read["comments"], read["me"]
    say("PREVIEW. Nothing has been written." if posting else "NOTHING TO POST. Nothing has been written.")
    say("")
    head(proposal, read)
    line = "Request:    %s, sha256 %s." % (proposal["source"], proposal["source_sha"][:16])
    say(line, unsummed(line))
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
    carried = ["  That the file holds the text shows that the two agree. It does not show where the text first came from, or who wrote the file."] if proposal["origin"]["kind"] == "file" else []
    for line in visibility_lines(proposal) + [""] + origin_lines(proposal["origin"]) + carried + [""] + notified_lines(proposal["notified"]) + told_lines(proposal["told"]):
        say(line, line.replace(" (this is the token's own account)", ""))
    if read["names"]:
        shown = "  They are, on screen only: %s" % ", ".join("@" + name for name in read["names"])
        say(shown, "  They are, on screen only: " + NOT_SAVED % (len(shown) - 28))
    say("  ALSO: a comment can set off automation on the repository (workflows, bots), which this tool does not read.")
    if re.search(r"#[0-9]+|/(issues|pull)/[0-9]+", proposal["text"]):
        say("  THE TEXT REFERS TO ANOTHER ISSUE OR PULL REQUEST. GitHub puts a note on that one, linking back here, for everyone who can see both.")
    say("")
    say("THE ISSUE'S COMMENTS AS GITHUB HAS THEM NOW: %d. The latest %d, oldest first. They are other people's text: shown, and not saved." % (len(comments), min(SHOWN_RECENT, len(comments))))
    for c in comments[-SHOWN_RECENT:]:
        mine = c["by"] == me["id"]
        say("  comment id %d, by %s: %s" % (c["id"], "the token's account" if mine else "@" + c["login"], clean_line(c["text"], 100)),
            "  comment id %d, by %s: %s" % (c["id"], "the token's account" if mine else "[someone else: shown on screen and not saved]", NOT_SAVED % len(c["text"])))
    if not comments:
        say("  (there are none)")
    say("")
    if posting:
        line = "THE CHANGE, exactly: one new comment on %s %d of %s, with the text above. Exactly what is sent to GitHub, and nothing else:  body = the text above"
        say(line % ("pull request" if proposal["issue"]["pull"] else "issue", proposal["issue"]["number"], proposal["repository"]),
            line % ("pull request" if proposal["issue"]["pull"] else "issue", proposal["issue"]["number"], masked(proposal["repository"])))
    else:
        say("THE TOKEN'S ACCOUNT HAS ALREADY POSTED THIS COMMENT ON THIS ISSUE, as comment id %s. It is not posted again." % ", ".join(str(i) for i in proposal["present"]))
        say("  Texts are compared tidied: capitals, spacing, line breaks and look-alike characters do not count.")
    if proposal["same_by_others"]:
        say("  THE SAME WORDS HAVE BEEN POSTED ON THIS ISSUE BY SOMEONE ELSE, %s. That does not stop this post. Judge whether it should."
            % ("once" if proposal["same_by_others"] == 1 else "%d times" % proposal["same_by_others"]))
    say("")
    account_line = "The token:  it acts as the account %s."
    say(account_line % ("@" + me["login"]), account_line % ACCOUNT)
    scopes = proposal["permission"]["scopes"]
    say("            %s" % ("What GitHub says the token may do (its scopes): %s." % quoted(scopes, 120) if scopes is not None else
                             "GitHub reports no scopes for this token, as for a fine-grained token, and does not say what the TOKEN may do. A token that may not write to issues is refused by GitHub at the write."))
    say("Permission check, asked of GitHub: may this account comment on this issue: yes. %s." % (proposal["permission"]["why"][0].upper() + proposal["permission"]["why"][1:]))
    say("Duplicate check, made against the issue's comments as GitHub returned them for this preview (the requests are listed below; this tool reads")
    say("  no saved copy of an issue): comments by the token's account with this text, tidied: %d. By anyone else: %d." % (len(proposal["present"]), proposal["same_by_others"]))
    say("Where GitHub cannot check: GitHub does not refuse a second comment with the same text, and its request to post one has no")
    say("  'only if there is none like it' condition. The confirmation reads the issue's comments again just before the write and stops")
    say("  if they are not exactly what this preview saw. After the write it counts the new comments.")
    say("")
    say("Snapshot of the repository and the issue, as GitHub returned them, before the preview: %s" % before)
    say("Snapshot of the repository and the issue, as GitHub returned them, after the preview:  %s" % after)
    say("The two are the same. GitHub is unchanged, as far as two reads can show. A snapshot is of the repository's visibility, the")
    say("  issue's state, and every comment read: its id, its text and who wrote it.")
    requests_line(conn, proposal["repository"])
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
        number = record["issue"]["number"]
        return (isinstance(record["repository"], str) and REPOSITORY.fullmatch(record["repository"]) is not None and isinstance(number, int) and not isinstance(number, bool) and number > 0
                and record["visibility"] in VISIBILITIES and good_text(record["text"]) and isinstance(record["account"], str))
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
    if (before["repository"], before["repository_id"]) != (now["repository"], now["repository_id"]) or (before["issue"]["number"], before["issue"]["id"]) != (now["issue"]["number"], now["issue"]["id"]):
        said.append("THE REPOSITORY OR THE ISSUE IS NOT THE ONE THE PREVIEW SHOWED: another repository or another issue now answers to that name or number")
    if before["visibility"] != now["visibility"]:
        said.append("THE REPOSITORY'S VISIBILITY HAS CHANGED SINCE THE PREVIEW: it was %s then and is %s now" % (before["visibility"].upper(), now["visibility"].upper()))
    if before["issue"] != now["issue"] and before["issue"]["id"] == now["issue"]["id"]:
        said.append("the issue has been closed, reopened, locked or unlocked, or its title has been changed, since the preview")
    if before["origin"] != now["origin"]:
        said.append("the file the text is said to come from is not the file the preview read")
    if before["notified"] != now["notified"] or before["told"] != now["told"]:
        said.append("WHO IS TOLD OF THE COMMENT HAS CHANGED SINCE THE PREVIEW: someone has been assigned or unassigned, has commented, or has begun or stopped watching the repository")
    if before["comments"]["state"] != now["comments"]["state"]:
        said.append("THE ISSUE'S COMMENTS HAVE CHANGED SINCE THE PREVIEW: it had %d then and has %d now, or one was edited%s"
                    % (before["comments"]["count"], now["comments"]["count"], ". THE COMMENT ASKED FOR IS THERE NOW, so it is not posted" if before["action"] == "post" and now["action"] == "present" else ""))
    if before["permission"] != now["permission"] or before["account"] != now["account"]:
        said.append("the token, or what its account may do in the repository, is not what the preview showed")
    if not said and canonical(before) != canonical(now):
        said.append("what GitHub returns for this request is not what the preview showed")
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
    repository, number, text, me = proposal["repository"], proposal["issue"]["number"], proposal["text"], read["me"]

    say("CONFIRMATION for preview %s, given by: %s (the name given with the confirmation)." % (code, name))
    say("")
    head(proposal)
    say("")
    say("Checked in this run, before writing. The run stops at the first check that fails, so each line below was passed:")
    say("  the preview is %s old, and the limit is %d: ok" % (plural(int(age.total_seconds() // 60), "minute"), LIMIT_MINUTES))
    say("  what the saved preview holds still matches its fingerprint, and it is marked as not used: ok")
    say("  the request, worked out again against GitHub, is exactly what the preview showed: ok")
    say("  the repository is on the sandbox allowlist: ok")
    say("  THE REPOSITORY'S VISIBILITY IS WHAT THE REQUEST EXPECTS AND WHAT THE PREVIEW SHOWED: %s: ok" % proposal["visibility"])
    say("  who the comment would notify, and who else is told, are as the preview showed: ok")
    say("  this account may comment on this issue: ok")
    say("  the issue's comments are exactly as the preview saw them: the same %s, texts and writers: ok" % plural(proposal["comments"]["count"], "comment"))
    say("")

    result = {"fingerprint": saved["fingerprint"], "confirmed_by": name, "confirmed_at": stamp(confirmed), "preview_made_at": saved["made_at"],
              "source": proposal["source"], "source_sha": proposal["source_sha"], "repository": repository, "issue": proposal["issue"], "visibility": proposal["visibility"],
              "account": proposal["account"], "account_id": me["id"], "text": text, "origin": proposal["origin"], "notified": proposal["notified"], "status": "sending", "comment_id": None, "written_at": None,
              "read_back": None}
    written_file = os.path.join(args.state, "written", code + ".json")
    if not holds(claim):
        raise Refused("this run's claim on the request has been taken by another run, so it sends nothing")

    def rows(comments):
        return [(c["id"], c["text"], c["by"]) for c in comments]

    def look(all_of_it=False):
        """The issue's comments as GitHub has them now. Before the write, the repository and the issue too: the
        repository must still have the visibility the preview showed, and who is told must be the same."""
        if all_of_it:
            now_repository = read_repository(conn, repository)
            if now_repository["visibility"] != proposal["visibility"]:
                raise Refused("THE REPOSITORY'S VISIBILITY CHANGED WHILE THIS RUN WAS MAKING ITS CHECKS: it is %s now, and the preview showed %s" % (now_repository["visibility"].upper(), proposal["visibility"].upper()))
            if now_repository["id"] != proposal["repository_id"]:
                raise Refused("ANOTHER REPOSITORY now answers to this name: it is not the one the preview showed")
            if now_repository["archived"] or now_repository["disabled"] or now_repository["may"] != proposal["permission"]["may"]:
                raise Refused("the repository was archived, or what this account may do in it changed, while this run was making its checks")
            now_issue = read_issue(conn, repository, number)
            if facts_of(now_issue) != proposal["issue"]:
                raise Refused("the issue was closed, reopened, locked, unlocked or retitled, or another issue took its number, while this run was making its checks")
            now_comments = read_comments(conn, repository, number)
            if audience(now_issue, now_comments, now_repository, me)[0] != proposal["told"]:
                raise Refused("WHO IS TOLD OF THE COMMENT CHANGED WHILE THIS RUN WAS MAKING ITS CHECKS: someone was assigned, commented, or began or stopped watching")
            return rows(now_comments)
        return rows(read_comments(conn, repository, number))

    base = rows(read["comments"])
    try:
        now_there = look(all_of_it=True)             # the last read before the write
    except Refused as gone:
        raise Refused("just before the write: %s. Nothing was sent" % gone)
    if now_there != base:
        raise Refused("just before the write, the issue's comments were not what the preview saw. Someone has commented, edited or deleted. Nothing was sent")
    if not keep(claim):
        raise Refused("just before the write, this run's claim on the request had been taken by another run. Nothing was sent")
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
            answered, body = conn.post_comment(repository, number, text)
        except (OSError, TimeoutError) as err:
            say("The write was sent and NO ANSWER came back (%s). It was not sent again. Reading the issue to see:" % type(getattr(err, "reason", err)).__name__)
        accepted = answered == 201
        answered_id = body.get("id") if accepted and isinstance(body, dict) and isinstance(body.get("id"), int) and not isinstance(body.get("id"), bool) else None
        current["answered_id"] = answered_id
        if answered_id:
            say("GitHub answered 201, and gave the new comment the id %d." % answered_id)
        after = look()
        new = [row for row in after if row[0] not in known]
        for _ in range(READ_AGAIN):
            if not accepted or new:
                break
            say("GitHub accepted the write and the issue does not show the comment yet. Reading it again in %d seconds. The write is not sent again." % PAUSE_SECONDS)
            pause()
            after = look()
            new = [row for row in after if row[0] not in known]
        if answered is not None and not accepted:
            current["sent"] = False
            if answered in REFUSALS and not new:
                result["status"] = "GitHub refused it (%d) and nothing was written" % answered
                raise NotWritten("GitHub answered %d to the write, and read back afterwards the issue has no new comment, so it was not posted. %sWhat GitHub said in refusing is not repeated here" % (
                    answered, "A token that may read and not write to issues is refused in this way, and so is one that GitHub is limiting. " if answered in (403, 404) else ""))
            result["status"] = "sent, and GitHub answered %d" % answered
            raise NeedsLooking("GitHub answered %d to the write. Read back afterwards, the issue has %s. IT IS NOT KNOWN whether this run posted one. Look at the issue"
                               % (answered, plural(len(new), "new comment")))
        if len(new) != 1 or (answered_id and new[0][0] != answered_id):
            current["sent"] = False
            result.update(status="sent%s, and read back as %d new comment%s%s" % (", and GitHub gave it the id %d" % answered_id if answered_id else "", len(new), "" if len(new) == 1 else "s",
                                                                                  ", which has another id" if len(new) == 1 else ""), comment_id=answered_id)
            raise NeedsLooking("the write was sent%s, and read back afterwards the issue has %s%s. One was wanted, and it should be the one GitHub answered with. %s"
                               % (" and GitHub accepted it%s" % (", giving the new comment the id %d" % answered_id if answered_id else "") if accepted else " and no answer came",
                                  plural(len(new), "new comment"), " (comment id %s)" % ", ".join(str(row[0]) for row in new) if new else "",
                                  "IT IS NOT KNOWN whether the comment will still arrive. Preview again in a minute: a comment that is there will be found" if not new
                                  else "Someone else may have commented at the same moment. Look at the issue"))
        comment_id, got_text, got_by = new[0]
        if not answered_id and (got_by != me["id"] or got_text != text):          # no id came back, so only its text and its writer could say it is this run's
            current["sent"] = False
            result.update(status="sent, no id came back, and the one new comment on the issue is not this run's", comment_id=None)
            raise NeedsLooking("the write was sent and GitHub gave no id for a new comment. Read back afterwards, the issue has one new comment (comment id %d), and it is NOT THIS RUN'S: "
                               "it has another writer or another text. Someone else commented at that moment. IT IS NOT KNOWN whether this run's comment will still arrive. "
                               "Do not delete that comment. Preview again in a minute" % comment_id)
        result.update(status="written", comment_id=comment_id, written_at=stamp(now_utc()))
        save_json(written_file, result)        # kept at once, so that the new comment's id is not lost
        current["sent"] = False
        say("WRITTEN to GitHub: comment id %d.%s" % (comment_id, "" if accepted else " No answer came to the write; the comment was found by reading the issue."))
        say("")
        say("Read back from GitHub after the write. Each line is worked out afresh from what GitHub returns now:")
        same_mine = sum(1 for row in after if row[2] == me["id"] and tidy(row[1]) == tidy(text))
        repository_now, issue_now = read_repository(conn, repository), read_issue(conn, repository, number)
        checks = [("the text of comment id %d is exactly the text previewed, %s and %s" % (comment_id, plural(len(text), "character"), plural(text.count("\n") + 1, "line")), got_text == text),
                  ("its writer is the token's account, the expected author", got_by == me["id"]),
                  ("THE REPOSITORY STILL HAS THE VISIBILITY THE PREVIEW SHOWED: %s. GitHub says now: %s" % (proposal["visibility"], repository_now["visibility"]), repository_now["visibility"] == proposal["visibility"]),
                  ("the issue's comments are what the preview saw, plus this one, and nothing else", after == base + [new[0]]),
                  ("comments on the issue by the token's account with this text, tidied: %d. One is wanted" % same_mine, same_mine == 1),
                  ("the issue is as the preview showed it: %s%s" % (proposal["issue"]["state"], ", locked" if proposal["issue"]["locked"] else ""),
                   facts_of(issue_now) == proposal["issue"])]
        for what, ok in checks:
            say("  %s: %s" % (what, "yes" if ok else "NO"))
        result["read_back"] = [[what, ok] for what, ok in checks]
        result["visibility_after"] = repository_now["visibility"]
        save_json(written_file, result)
        if not all(ok for _, ok in checks):
            raise NeedsLooking("the comment was posted as comment id %d, and it does not read back as asked. See the lines marked NO%s" % (
                comment_id, ". THE REPOSITORY IS NOW %s: the comment can be read by more people than the preview said" % repository_now["visibility"].upper() if repository_now["visibility"] != proposal["visibility"] else ""))
    except (Refused, NeedsLooking, KeyboardInterrupt, Exception) as stopped:
        if current["sent"]:                         # a write was sent and the run stopped before it was read back
            result.update(status="sent%s, and NOT READ BACK" % (", and GitHub accepted it and gave it the id %d" % current["answered_id"] if current["answered_id"] else ""),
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
            say("")
            requests_line(conn, repository)
            if isinstance(stopped, Refused):
                raise NeedsLooking("a write was sent, and a step after it could not be done: %s" % stopped)
        raise
    saved["state"] = "written"
    save_json(preview_file, saved)
    say("")
    finish(args, result)
    say("")
    requests_line(conn, repository)
    say("")
    say("ALL DONE: the comment was posted once, and reads back as asked.")
    return 0


def result_lines(result, shown):
    """The result record. `shown` is true for the screen; the saved record leaves the owner's name out."""
    back, origin = result["read_back"], result["origin"]
    return ["Repository: %s, on the sandbox allowlist" % (result["repository"] if shown else masked(result["repository"])),
            "%s number: %d" % ("Pull request" if result["issue"]["pull"] else "Issue", result["issue"]["number"]),
            "Visibility the preview showed: %s. After the write GitHub says: %s" % (result["visibility"], result.get("visibility_after") or "not read back by this run"),
            "Request: %s (file sha256 %s)" % (result["source"], result["source_sha"] if shown else "shown on screen and not saved: the file holds the owner's name"),
            "Identifier of what was created: GitHub issue comment id %s. Status: %s" % (result["comment_id"] or "none", result["status"]),
            "The comment's text: %s, sha256 %s" % (plural(len(result["text"]), "character"), sha_of(result["text"])),
            "Where the text came from: %s" % ("written for this comment, by the request's own statement" if origin["kind"] == "written" else "carried from the file %s (sha256 %s)" % (quoted(origin["path"]), origin["sha256"])),
            "Mentions, each of which notifies that person: %s" % (", ".join("@" + p["login"] for p in result["notified"]) or "none"),
            "Written at: %s" % (result["written_at"] or "not written by this run"),
            "Confirmed by: %s, at %s" % (result["confirmed_by"], result["confirmed_at"]),
            "Preview: fingerprint %s, made %s" % (result["fingerprint"][:12], result["preview_made_at"]),
            "Read back from the issue after the write: %s" % ("as asked: the same text, by the expected author, once, and the repository's visibility as the preview showed" if back and all(ok for _, ok in back)
                                                               else ("not read back by this run" if not back else "NOT as asked. See the run's output")),
            "To reverse: delete comment id %s on the issue in GitHub, by hand. This workflow does not delete comments. Emails already sent are not unsent" % (result["comment_id"] or "none")]


def finish(args, result):
    say("RESULT RECORD")
    for seen, kept in zip(result_lines(result, True), result_lines(result, False)):
        say("  " + seen, "  " + kept)
    if getattr(args, "result", None):
        PENDING["result"] = (args.result, "\n".join(["# Result record: one comment posted on a GitHub issue", ""] + ["- " + line for line in result_lines(result, False)]) + "\n")
        say("")
        say("The result record is to be saved as Markdown where --result said, once this output has been searched for credentials.")


OWN_FILES = {      # how each kind of file this tool saves begins. A file that is there and begins otherwise is not written over
    "log": re.compile(rb"(PREVIEW\. Nothing has been written\.|NOTHING TO POST\. Nothing has been written\.|CONFIRMATION for preview [0-9a-f]{12}, given by: |NOTE: an earlier run left its claim |"
                      rb"COMMENT CHECK for the write of preview |TEST CLOCK: pretending it is |\nREFUSED: |\nA PERSON NEEDS TO LOOK: )"),
    "result": re.compile(rb"# Result record: one comment posted on a GitHub issue\n"),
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
    """Before anything is asked of GitHub: every place this run was told to save a file is one it may write. A place is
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
            raise Refused("%s names a place this tool will not write: it is not a path. Nothing was asked of GitHub" % option)
        own = os.path.realpath(os.path.dirname(os.path.abspath(__file__)))
        if not path.endswith(ENDINGS[kind]):
            problem = "its name does not end in %s" % ENDINGS[kind]
        elif full.casefold() == own.casefold() or full.casefold().startswith(own.casefold() + os.sep):
            problem = "it is inside the tool's own folder"
        if problem:
            raise Refused("%s names a place this tool will not write: %s. Nothing was asked of GitHub" % (option, problem))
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
            raise Refused("%s names a place this tool will not write: %s. Nothing was asked of GitHub" % (option, problem))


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
    """Prints, and does not fail if the terminal cannot show a character or has gone away. What was sent to GitHub has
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
        comment_id, account = result["comment_id"], result["account_id"]
        if (not good_record(result) or not (comment_id is None or (isinstance(comment_id, int) and not isinstance(comment_id, bool))) or not isinstance(result["status"], str)
                or not isinstance(account, int) or isinstance(account, bool)):
            raise ValueError("not a record of a write")
    except FileNotFoundError:
        raise Refused("there is no record of a write for the fingerprint %s" % code)
    except (OSError, ValueError, KeyError, TypeError):
        raise Refused("the record of the write %s cannot be read" % code)
    repository, number, text = result["repository"], result["issue"]["number"], result["text"]
    say("COMMENT CHECK for the write of preview %s. Nothing is written by this command." % code)
    say("")
    line = "Repository: %s. %s %d."
    say(line % (repository, "Pull request" if result["issue"]["pull"] else "Issue", number), line % (masked(repository), "Pull request" if result["issue"]["pull"] else "Issue", number))
    now_repository = read_repository(conn, repository)
    comments = read_comments(conn, repository, number)
    say("")
    if not comment_id:
        mine = [c["id"] for c in comments if c["by"] == account and c["text"] == text]
        say("  No comment id is recorded for this write. What the run recorded: %s." % clean_line(result["status"], 120))
        say("  Comments on the issue now, by the account whose token was used, with exactly this text: %d%s." % (len(mine), " (comment id %s)" % ", ".join(str(i) for i in mine) if mine else ""))
        say("  THE REPOSITORY'S VISIBILITY: the preview showed %s. GitHub says now: %s." % (result["visibility"], now_repository["visibility"]))
        say("")
        requests_line(conn, repository)
        if result["status"].startswith("GitHub refused it") and not mine:
            say("")
            say("NOT POSTED: GitHub refused the write, and no such comment is on the issue.")
            return 1
        raise NeedsLooking("a write was sent for this preview and its result was not recorded. %s. Preview again: a comment that is there is found, and not posted again" % (
            "THE COMMENT IS ON THE ISSUE NOW, as comment id %s" % ", ".join(str(i) for i in mine) if mine else "No such comment is on the issue now. IT IS NOT KNOWN whether it will still arrive"))
    else:
        held = [c for c in comments if c["id"] == comment_id]
        same = sum(1 for c in comments if c["by"] == account and tidy(c["text"]) == tidy(text))
        checks = [("the issue holds comment id %d" % comment_id, len(held) == 1),
                  ("its text is exactly the text that was confirmed", bool(held) and held[0]["text"] == text),
                  ("its writer is the account whose token posted it, the expected author", bool(held) and held[0]["by"] == account),
                  ("THE REPOSITORY HAS THE VISIBILITY THE PREVIEW SHOWED: %s. GitHub says now: %s" % (result["visibility"], now_repository["visibility"]), now_repository["visibility"] == result["visibility"]),
                  ("comments on the issue by that account with this text, tidied: %d. One is wanted" % same, same == 1)]
        good = True
        for what, ok in checks:
            say("  %s: %s" % (what, "yes" if ok else "NO"))
            good = good and ok
    say("")
    requests_line(conn, repository)
    say("")
    say("FOUND: the comment is there, with the text that was confirmed, by the expected author, once, and the repository's visibility is what the preview showed." if good
        else "NOT AS ASKED: see above. The issue's comments or the repository may have been changed since.")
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
            say("Do not confirm again with this fingerprint. Preview again: it reads the issue's comments and finds what is there.")
        return 2


def person_present(stream):
    """True if the run was started from a terminal. It keeps out a program that has none. It does not prove who typed."""
    try:
        return bool(stream.isatty())
    except (AttributeError, ValueError):
        return False


def main(argv=None):
    parser = argparse.ArgumentParser(description="Preview one comment for a GitHub issue, with its visibility, where its text came from and who is told, confirm, and read the issue back.")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("preview", "confirm", "check"):
        sub = commands.add_parser(command)
        sub.add_argument("--source", choices=("live", "fake"), required=True)
        sub.add_argument("--state", required=True, help="the folder where previews and write records are kept")
        sub.add_argument("--log", help="also save the output here, with other people's text and the owner's name left out")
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
    secrets, conn, fake, fake_path = [], None, None, os.path.join(args.state, "fake-github.json")
    try:
        try:
            check_places(args)
        except (OSError, ValueError):
            raise Refused("a place given for a file cannot be used: it names a file that cannot be read, or is not a path. Nothing was asked of GitHub")
        if args.source == "fake":
            import fake_github
            fake = fake_github.FakeGitHub.open(fake_path)
            conn = Connection(fake.get, fake.post if writes else None)
        else:
            if writes and not person_present(sys.stdin):
                raise Refused("a real write is confirmed at a terminal, and this run was not started from one")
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
             % (" A WRITE WAS SENT TO GITHUB in this run. Preview again before doing anything else: it reads the issue's comments." if wrote else ""))
        return 2 if wrote else 1
    notes = []
    try:
        write_pending()
    except (OSError, ValueError):
        notes.append("\nA FILE COULD NOT BE SAVED where --result said. What the output above says stands.")
    if secrets:
        notes.append("\nThe output above was searched for the token: not found.")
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
