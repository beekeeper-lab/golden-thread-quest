#!/usr/bin/env python3
"""Closes or reopens ONE GitHub issue, with a stated reason from a short list, after a preview and a confirmation
tied to that exact preview. It says the reason on the issue, writes it in a local audit log, and reads the state back.

    state.py preview --source live|fake --request REQUEST.json --allowlist FILE --state DIR
    state.py confirm --source live|fake --request REQUEST.json --allowlist FILE --state DIR --audit LOG.md \\
                     --fingerprint CODE --confirmed-by NAME
    state.py rules                      prints the allowed reasons and what each requires
    state.py audit --audit LOG.md       checks that an audit log has not been edited

A STATE IS A CLAIM. "Closed as completed" tells the person who reported an issue that it was fixed. So this tool does
not close or reopen anything without a reason from the list below, and each reason needs something written.

A REQUEST names one repository, one issue, what to do, and why:

    {"repository": "owner/name", "issue": 12, "action": "close", "reason": "not planned",
     "note": "Out of scope for this release.", "duplicate_of": null}

THE REASONS. Run `state.py rules` for the list as the code holds it.
  To CLOSE:   completed     the work was done. Needs a note saying what completed it
              not planned   it will not be done. Needs a note saying why
              duplicate     the same thing is tracked in another issue. Needs that issue's number, as "duplicate_of".
                            That issue must be in the same repository, be another issue, be an issue and not a pull
                            request, and be OPEN. A note may be added
  To REOPEN:  not fixed          it was closed as completed, and the problem is still there. Needs a note
              closed in error    it should not have been closed. Needs a note
              new information    something has changed since it was closed. Needs a note
A note is 10 to 500 characters on one line, with no @, nothing that cannot be seen, and nothing shaped like a secret.
It is published on the issue, in a comment. "duplicate_of" is null unless the reason is duplicate.

REFUSED ALWAYS: no reason, or a reason that is not on the list for that action; a pull request; a list of issues (ONE
REQUEST CHANGES ONE ISSUE: a bulk close is a decision for a person, not a loop); an issue that is already closed with
ANOTHER reason than the one asked for (a conflicting change: a person sorts that out); closing an issue that a pull
request is linked to (see below). An issue that is already in the state asked for, with the reason asked for, is
NOTHING TO CHANGE: no fingerprint is issued.

A LINKED PULL REQUEST. A close is refused if GitHub's own history of the issue shows that an OPEN pull request of the
same repository refers to it with a closing word (closes, fixes, resolves, and their forms, followed by the issue's
number), or that a pull request or branch was linked to it by hand and not unlinked. WHAT THIS CANNOT SEE: a pull
request in another repository; one that mentions the issue without a closing word; for a link made by hand, which
pull request it is, or whether it is still open, so that one is refused whatever its state; a closing word followed
by the issue's number written some other way than #N, owner/name#N, GH-N or the issue's address at github.com (in
brackets, say, or as a Markdown link).

preview   reads the issue and shows its state now, the state asked for, the reason, and the EXACT COMMENT that would be
          posted. It writes nothing. It issues a fingerprint of exactly what it showed, good for 15 minutes.

confirm   makes the change of one preview, named by its fingerprint, and only if all of this holds at that moment:
            a fingerprint and the confirming person's name are given;
            the saved preview is unaltered and at most 15 minutes old;
            the request is the file the preview showed, and the repository is on the sandbox allowlist;
            worked out again against GitHub, everything is as the preview showed: the issue's state and its reason,
            its title, its comments (a new comment since the preview stops the run: read it first), the linked pull
            requests, and for a duplicate, the other issue;
            the audit log is there, is this tool's, and has not been edited;
            this state folder's records do not show 3 changes confirmed in the last 10 minutes.
          Then it sends TWO writes, in this order: the comment that says the reason, then the change of state with
          GitHub's own reason. The issue is read once more between the two. Then it reads the issue back: the state
          and the reason GitHub now shows must be the ones asked for, and the comment must be there once. Then it
          adds an entry to the audit log.
          IF THE SECOND WRITE FAILS, the issue has a comment saying it was closed, and is not closed. The output says
          so in capitals. Previewing the same request again finds that comment and offers the change of state alone.
          A fingerprint that has already been written is not written again: the issue is read, and the output says
          whether it still has the state.

THE AUDIT LOG is a Markdown file that is only added to. Each entry gives the repository (with the owner's name left
out), the issue, the action, the reason, the note, the time, who confirmed, the account as GitHub gave it (never by
name), the ids of the comment and of GitHub's own event, and the state and reason read back. Each entry ends with a
checksum of itself and of the entry before it, so a later change to an earlier entry shows. `state.py audit` checks
the chain. WHAT THE CHAIN DOES NOT STOP: someone rewriting the whole file and every checksum after their change, or
deleting entries from the end.

What this cannot do. GITHUB HAS NO "CHANGE ONLY IF IT IS STILL OPEN" CONDITION. Between a read and the write that
follows there is a moment in which someone else could change the issue. TWO WRITES ARE NOT ONE: see above. The reason
"duplicate" is sent to GitHub as its own reason of that name; if GitHub does not take it, the write is refused by
GitHub and nothing is closed. That the work was done, or that an issue really is a duplicate, is what a person
wrote: the tool checks that something was written, not that it is true.
WHAT IS NOT ENFORCED. Anyone who can write in the state folder can make, re-open or re-date a saved preview: the
fingerprint is a checksum, not a secret. That a PERSON read the preview is a rule for whoever runs this. The
confirmer's name is words given to the tool. The allowlist is the file named on the command line.

THE OWNER'S NAME. A repository is written owner/name, and the owner is usually a person. What this tool SAVES (with
--log, --result and --audit) gives the repository as [owner]/name, and the account as "[the token's account]". The
request and the allowlist hold the owner's name: keep them where Git does not look. The state folder holds it too.
Other people's text (the issue's title) is shown on screen and saved only as a length and a code.

--pretend-minutes-later N (confirm) is for tests: it moves "now" forward. It can only make a preview older.

For a live run the token comes from the environment variable GITHUB_TOKEN. It is not stored. It is sent in a header,
never in an address. The output is searched for it before it is shown or saved.

Exit codes: 0 done, nothing to change, or already written and still so; 1 refused, nothing written by this run;
2 a person needs to look (a write was sent and the issue does not read back as asked, or only one of the two writes
was made). A command line this tool cannot read also ends with 2, from the argument parser, with nothing sent.
"""
import argparse
import contextlib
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

API = "https://api.github.com"
API_VERSION = "2022-11-28"
LIMIT_MINUTES = 15
CLAIM_MINUTES = 10
TIMEOUT_SECONDS = 30
MAX_JSON = 256 * 1024
MAX_NAME = 40
MIN_NOTE, MAX_NOTE = 10, 500
BURST = 3
BURST_MINUTES = 10
PAGE = 100                 # how many comments, events or issues are asked for at once
PAGES = 10                 # and how many times. More than PAGE * PAGES of any of them is refused
REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,60}")
REPOSITORY = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/(?!\.\.?$)[A-Za-z0-9._-]{1,100}")
VISIBILITIES = ("private", "public", "internal")
TIME_FORMAT = "%Y-%m-%d %H:%M:%S UTC"
ISSUE_PATH = r"/repos/[A-Za-z0-9][A-Za-z0-9-]{0,38}/(?!\.\.?/)[A-Za-z0-9._-]{1,100}/issues/[1-9][0-9]{0,8}"
REFUSALS = (400, 401, 403, 404, 410, 422)   # answers that mean GitHub did not take the write. Any other failure is not taken to mean that
UNSEEN = re.compile("[\\x00-\\x1f\\x7f-\\xa0\\u00ad\\u034f\\u061c\\u115f\\u1160\\u2000-\\u200f\\u2028\\u2029\\u202a-\\u202e\\u205f-\\u2069\\u2800\\u3000\\u3164\\ufeff\\ud800-\\udfff\\U000e0000-\\U000e007f]")
MARKUP = re.compile(r"[|`<>\[\]]")       # characters that mean something to a Markdown page. Shown as a question mark
ACCOUNT = "[the token's account]"
NOT_SAVED = "[shown on screen and not saved: %d characters]"
READ_AGAIN = 3
PAUSE_SECONDS = 2

# The reasons, in one place. For each: what GitHub is told, what the comment says, and what the request must give.
CLOSE_REASONS = {
    "completed": {"github": "completed", "says": "Closed as completed.", "note": True, "duplicate_of": False, "means": "the work was done", "needs": "a note saying what completed it"},
    "not planned": {"github": "not_planned", "says": "Closed as not planned.", "note": True, "duplicate_of": False, "means": "it will not be done", "needs": "a note saying why"},
    "duplicate": {"github": "duplicate", "says": "Closed as a duplicate of #%d.", "note": False, "duplicate_of": True, "means": "the same thing is tracked in another issue",
                  "needs": "that issue's number, as \"duplicate_of\": an open issue of the same repository, and not this one. A note may be added"},
}
REOPEN_REASONS = {
    "not fixed": {"github": "reopened", "says": "Reopened: not fixed.", "note": True, "duplicate_of": False, "means": "it was closed as completed, and the problem is still there", "needs": "a note saying what is still wrong"},
    "closed in error": {"github": "reopened", "says": "Reopened: it was closed in error.", "note": True, "duplicate_of": False, "means": "it should not have been closed", "needs": "a note saying why"},
    "new information": {"github": "reopened", "says": "Reopened: there is new information.", "note": True, "duplicate_of": False, "means": "something has changed since it was closed", "needs": "a note saying what"},
}
REASONS = {"close": CLOSE_REASONS, "reopen": REOPEN_REASONS}
WANTED = {"close": "closed", "reopen": "open"}
MARKER = "<!-- close-reopen request %s -->"
CLOSING_WORD = r"(?i)(?<![A-Za-z])(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)(?:\s*:)?\s+(?:(?:[A-Za-z0-9._-]+/[A-Za-z0-9._-]+)?#|GH-|https?://github\.com/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+/issues/)%d(?![0-9])"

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
SKIP = object()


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


def clean_line(text, limit):
    """Other people's text made safe to show on one line of a terminal. A character that cannot be seen is shown as a
    question mark, so that a person can see that something is there."""
    if not isinstance(text, str):
        return "(GitHub gave no text)"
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


def cut(text, limit):
    """Other people's text on one line, and a mark saying how much of it is not shown, if any is not."""
    whole = clean_line(text, 10 ** 6)
    return whole if len(whole) <= limit else "%s  (%d MORE CHARACTERS ARE NOT SHOWN)" % (whole[:limit], len(whole) - limit)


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


OWNER = [None]      # the owner's name, once a request has been read


def scrub(text):
    """What is saved, with the owner's name taken out wherever it stands as a word: in a file's name, in a note."""
    if not OWNER[0] or not isinstance(text, str):
        return text
    return re.sub(r"(?i)(?<![A-Za-z0-9])%s(?![A-Za-z0-9])" % re.escape(OWNER[0]), "[owner]", text)


def hidden(path):
    """An address as it is saved: whatever stands where the owner and the repository's name stand is replaced, however
    it is written."""
    found = re.fullmatch(r"/repos/([^/]+)/([^/]+)(/.*)?", path)
    return path if not found else "/repos/%s%s" % (masked("%s/%s" % (found.group(1), found.group(2))), found.group(3) or "")


def unsummed(text):
    """A line as it is saved: a checksum of the request file or of the allowlist is left out, because the file holds the
    owner's name and a checksum of it could be used to test a guess."""
    return re.sub(r"sha256 [0-9a-f]{16,64}", "sha256 [shown on screen and not saved: the file holds the owner's name]", text)


# ---------------------------------------------------------------- the connection


def write_shape(method, path, body):
    """Whether a write is one of the two this workflow sends, and nothing else."""
    if not isinstance(path, str) or not isinstance(body, dict):
        return False
    if method == "POST" and re.fullmatch(ISSUE_PATH + "/comments", path):
        return set(body) == {"body"} and isinstance(body["body"], str) and 0 < len(body["body"]) <= MAX_NOTE + 200
    if method == "PATCH" and re.fullmatch(ISSUE_PATH, path):
        return body in ([{"state": "closed", "state_reason": row["github"]} for row in CLOSE_REASONS.values()] + [{"state": "open", "state_reason": "reopened"}])
    return False


class Connection:
    """Every request goes through here and is written down. Only `confirm` is given a way to write."""

    def __init__(self, get, write):
        self._get, self._write = get, write
        self.sent = []

    def wrote(self):
        return any(method != "GET" for method, _ in self.sent)

    def get(self, path, params=None):
        self.sent.append(("GET", path))
        try:
            status, headers, body = self._get(path, params)
        except (OSError, TimeoutError) as err:
            reason = "could not reach GitHub (%s)" % type(getattr(err, "reason", err)).__name__
            if self.wrote():
                raise NeedsLooking("after a write was sent, a read failed: %s" % reason)
            raise Refused(reason)
        head = {str(name).lower(): str(value) for name, value in (headers or {}).items()}
        if status in (403, 429) and (head.get("x-ratelimit-remaining") == "0" or "retry-after" in head):
            problem = "GitHub is limiting how many requests this token may make (status %d). Wait, and preview again" % status
            if self.wrote():
                raise NeedsLooking("after a write was sent, a read was refused: %s" % problem)
            raise Refused(problem)
        if status in (301, 302, 307, 308):
            raise Refused("GitHub redirected a request: the repository was renamed or moved, and this workflow does not follow it")
        return status, body

    def write(self, method, path, body):
        """One of the two writes. Returns (GitHub's status, its answer). Raises OSError or TimeoutError if no answer came."""
        if self._write is None:
            raise Refused("this command has no way to write")
        if not write_shape(method, path, body):
            raise Refused("the only writes this workflow sends are one comment on one issue, and that issue's state with its reason")
        self.sent.append((method, path))
        status, _, answer = self._write(method, path, body)
        return status, answer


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
        request.add_header("User-Agent", "github-close-reopen-skill")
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

    def write(method, path, body):
        if not write_shape(method, path, body):          # checked here too, at the last point before the network
            raise Refused("the only writes this workflow sends are one comment on one issue, and that issue's state with its reason")
        return send(method, path, None, body)

    return Connection(get, write if may_write else None), [token]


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


def good_note(text):
    return (isinstance(text, str) and MIN_NOTE <= len(text) <= MAX_NOTE and text == text.strip() and "\n" not in text and "@" not in unicodedata.normalize("NFKC", text)
            and not any(unseen(ch) for ch in text) and "<!--" not in text and "-->" not in text and sum(ch.isalpha() for ch in text) >= 5)


def read_request(path):
    name = os.path.basename(path)
    if not name.endswith(".json") or not REF.fullmatch(name[:-5]):
        raise Refused("a request is a file whose name is letters, digits and dashes, ending in .json")
    data = read_json(path, "request")
    if isinstance(data, list) or (isinstance(data, dict) and ("issues" in data or isinstance(data.get("issue"), list))):
        raise Refused("ONE REQUEST CHANGES ONE ISSUE. This request gives a list. A bulk close is a decision for a person, not a loop: this workflow has no way to do one")
    if not isinstance(data, dict) or set(data) != {"repository", "issue", "action", "reason", "note", "duplicate_of"}:
        raise Refused("the request must have exactly 'repository', 'issue', 'action', 'reason', 'note' and 'duplicate_of'")
    if not isinstance(data["repository"], str) or not REPOSITORY.fullmatch(data["repository"]):
        raise Refused("'repository' is written owner/name")
    number = data["issue"]
    if not isinstance(number, int) or isinstance(number, bool) or not 1 <= number <= 999999999:
        raise Refused("'issue' is the issue's number, a whole number. A title or an address is not accepted")
    action = data["action"]
    if not isinstance(action, str) or action not in REASONS:
        raise Refused("'action' is \"close\" or \"reopen\"")
    reason = data["reason"]
    allowed = REASONS[action]
    if reason is None or reason == "":
        raise Refused("NO REASON IS GIVEN. To %s an issue, 'reason' must be one of: %s. A state is a claim, and this workflow does not make one without a reason"
                      % (action, ", ".join(json.dumps(key) for key in allowed)))
    if not isinstance(reason, str) or reason not in allowed:
        other = "reopen" if action == "close" else "close"
        raise Refused("THE REASON %s IS NOT ONE OF THE REASONS TO %s AN ISSUE. They are: %s%s" % (
            quoted(reason, 40), action.upper(), ", ".join(json.dumps(key) for key in allowed),
            ". It is a reason to %s one" % other if isinstance(reason, str) and reason in REASONS[other] else ". A reason is written exactly as in that list"))
    rule = allowed[reason]
    note, other = data["note"], data["duplicate_of"]
    if rule["duplicate_of"]:
        if not isinstance(other, int) or isinstance(other, bool) or not 1 <= other <= 999999999:
            raise Refused("A CLOSE AS A DUPLICATE NAMES THE OTHER ISSUE: 'duplicate_of' must be that issue's number. It is not given")
        if other == number:
            raise Refused("A CLOSE AS A DUPLICATE NAMES ANOTHER ISSUE: 'duplicate_of' is this issue's own number")
    elif other is not None:
        raise Refused("'duplicate_of' is for the reason \"duplicate\". For the reason %s it is null, so that no request names an issue it has nothing to do with" % json.dumps(reason))
    if (note is None or note == "") and not rule["note"]:
        note = None
    elif note is None or note == "":
        raise Refused("THE REASON %s NEEDS A NOTE: %s. 'note' is empty. It is 10 to 500 characters on one line" % (json.dumps(reason), rule["needs"]))
    elif not good_note(note):
        raise Refused("'note' is 10 to 500 characters on one line, with no space at either end, no @, nothing that cannot be seen, no comment mark, and at least five letters. It is published on the issue")
    if note is not None:
        private = looks_private(note) or more_private(note)
        if private:
            raise Refused("THE NOTE HOLDS SOMETHING SHAPED LIKE A SECRET (%s). It would be published on the issue. Take it out" % private[0])
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    OWNER[0] = data["repository"].split("/", 1)[0]
    return {"name": name[:-5], "repository": data["repository"], "issue": number, "action": action, "reason": reason, "note": note, "duplicate_of": other if rule["duplicate_of"] else None,
            "source": name, "source_sha": sha}


def comment_text(request):
    """The comment that says the reason, and the mark it ends with. The mark is worked out from the repository, the
    issue, the action, the reason, the note and the other issue: the same request gives the same mark."""
    rule = REASONS[request["action"]][request["reason"]]
    says = rule["says"] % request["duplicate_of"] if rule["duplicate_of"] else rule["says"]
    mark = sha_of(canonical([request["repository"].lower(), request["issue"], request["action"], request["reason"], request["note"], request["duplicate_of"]]))[:16]
    visible = says + (" " + request["note"] if request["note"] else "")
    return visible, MARKER % mark, visible + "\n\n" + MARKER % mark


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
    whatever became of it, but one that GitHub plainly refused. A write whose outcome is not known is counted."""
    folder, count = os.path.join(state, "written"), 0
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return 0
    for name in names:
        try:
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                record = json.load(f)
            refused_plainly = isinstance(record["status"], str) and record["status"].startswith("GitHub refused it (")
            when = None if refused_plainly else parse(record["written_at"] or record["confirmed_at"])
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            when = None
        if when is not None and datetime.timedelta(0) <= now - when <= datetime.timedelta(minutes=BURST_MINUTES):
            count += 1
    return count


# ---------------------------------------------------------------- the audit log

AUDIT_HEAD = "# Audit log: issues closed and reopened\n"
AUDIT_INTRO = ("\nWritten by `participant/skills/github-close-reopen/state.py confirm`, one entry for each confirmation after which something was, or may have been,\n"
               "written at GitHub. A write that GitHub plainly refused, with the issue read back unchanged, has no entry.\n"
               "It is only added to. Each entry ends with a checksum of itself and of the entry before it: `state.py audit` checks them.\n"
               "The owner's name is left out of the repository, and the account is never named.\n")
AUDIT_FIELDS = ("time", "repository", "issue", "action", "reason", "note", "duplicate of", "outcome", "state read back", "reason read back", "comment id", "event id",
                "actor", "confirmed by", "preview fingerprint", "previous entry")


def read_audit(path):
    """(the entries, the checksum of the last one, problems). An audit log that is not there yet has no entries."""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except FileNotFoundError:
        return [], "none", []
    except (OSError, UnicodeDecodeError):
        return [], None, ["the audit log cannot be read"]
    if not text.startswith(AUDIT_HEAD + AUDIT_INTRO):
        return [], None, ["the file is not an audit log this tool wrote: it does not begin as one does"]
    entries, problems, last = [], [], "none"
    blocks = re.split(r"(?m)^## Entry ", text[len(AUDIT_HEAD + AUDIT_INTRO):])
    if blocks[0].strip():
        problems.append("there is text before the first entry")
    for number, block in enumerate(blocks[1:], 1):
        rows = block.rstrip("\n").split("\n")
        fields = dict(re.fullmatch(r"- ([a-z ]+): (.*)", row).groups() for row in rows[2:-1] if re.fullmatch(r"- ([a-z ]+): (.*)", row))
        tail = re.fullmatch(r"- entry checksum: ([0-9a-f]{64})", rows[-1])
        body = "## Entry " + "\n".join(rows[:-1]) + "\n"
        if rows[0] != str(number) or rows[1] != "" or tuple(fields) != AUDIT_FIELDS or len(rows) != len(AUDIT_FIELDS) + 3 or not tail:
            problems.append("entry %d is not laid out as an entry is, or the entries are not numbered in order" % number)
            break
        if fields["previous entry"] != last:
            problems.append("entry %d does not follow the entry before it: an entry was changed, removed or put in" % number)
        if hashlib.sha256(body.encode("utf-8")).hexdigest() != tail.group(1):
            problems.append("entry %d has been changed since it was written" % number)
        last = tail.group(1)
        entries.append(fields)
    return entries, last, problems


def audit_entry(number, previous, values):
    rows = ["## Entry %d" % number, ""] + ["- %s: %s" % (name, values[name] if name != "previous entry" else previous) for name in AUDIT_FIELDS]
    body = "\n".join(rows) + "\n"
    return body + "- entry checksum: %s\n" % hashlib.sha256(body.encode("utf-8")).hexdigest()


@contextlib.contextmanager
def one_at_a_time(path):
    """Holds the folder of the audit log while an entry is added, so that two runs adding at once do not each read the
    same log and one entry is lost. Where the system has no such hold (not macOS or Linux), there is none."""
    try:
        import fcntl
    except ImportError:
        yield
        return
    handle = os.open(os.path.dirname(os.path.abspath(path)), os.O_RDONLY)
    try:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield
    finally:
        os.close(handle)


def append_audit(path, values):
    """Adds one entry. The file is read whole, checked, and written whole with the entry added, with the folder held."""
    with one_at_a_time(path):
        return append_held(path, values)


def append_held(path, values):
    entries, last, problems = read_audit(path)
    if problems:
        raise OSError("; ".join(problems))
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except FileNotFoundError:
        text = AUDIT_HEAD + AUDIT_INTRO
    write_whole(path, text + "\n" + audit_entry(len(entries) + 1, last, values))
    return len(entries) + 1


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


def a_whole_number(value):
    return isinstance(value, int) and not isinstance(value, bool)


def read_issue(conn, repository, number, what="issue"):
    status, body = conn.get("/repos/%s/issues/%d" % (repository, number))
    if status in (404, 410):
        raise Refused("GitHub answered %d for %s %d. It does not exist in that repository, or was deleted" % (status, what, number))
    author = body.get("user") if status == 200 and isinstance(body, dict) else None
    ok = (isinstance(author, dict) and body.get("number") == number and a_whole_number(body.get("id")) and body.get("state") in ("open", "closed") and isinstance(body.get("locked"), bool)
          and a_whole_number(author.get("id")) and "state_reason" in body and (body["state_reason"] is None or isinstance(body["state_reason"], str)) and isinstance(body.get("title"), str))
    if not ok:
        raise Refused("GitHub's answer for %s %d could not be used (status %s): it does not give its state and the reason for it. Nothing is assumed" % (what, number, status))
    return {"number": number, "id": body["id"], "state": body["state"], "state_reason": body["state_reason"], "locked": body["locked"], "pull": "pull_request" in body,
            "title": body["title"], "title_sha": sha_of(body["title"])[:16], "author": author["id"]}


def read_pages(conn, path, what, params=None):
    """Everything GitHub lists at a path, a page at a time until a page is not full."""
    found = []
    for page in range(1, PAGES + 1):
        status, body = conn.get(path, dict(params or {}, per_page=str(PAGE), page=str(page)))
        if status != 200 or not isinstance(body, list) or not all(isinstance(row, dict) for row in body):
            raise Refused("GitHub did not give %s (status %s), so nothing is assumed about them" % (what, status))
        found += body
        if len(body) < PAGE:
            return found
    raise Refused("there are %d or more of %s, which is as many as this workflow reads. With some unread it could not say that nothing else is there. Do this one by hand" % (PAGE * PAGES, what))


def read_comments(conn, repository, number):
    """The issue's comments, oldest first: [{"id", "text", "by", "at"}]."""
    found = []
    for raw in read_pages(conn, "/repos/%s/issues/%d/comments" % (repository, number), "the issue's comments"):
        writer = raw.get("user") if isinstance(raw.get("user"), dict) else {"id": 0}          # GitHub may give no writer for a comment whose account is gone
        if not (a_whole_number(raw.get("id")) and isinstance(raw.get("body"), str) and a_whole_number(writer.get("id")) and isinstance(raw.get("created_at"), str)):
            raise Refused("GitHub's list of the issue's comments could not be read, so nothing is assumed about them")
        found.append({"id": raw["id"], "text": raw["body"], "by": writer["id"], "at": raw["created_at"]})
    if len(set(row["id"] for row in found)) != len(found):
        raise Refused("GitHub's list of the issue's comments names one comment twice: one was added or removed while the pages were being read. Preview again")
    return sorted(found, key=lambda row: row["id"])


def read_history(conn, repository, number):
    """What the issue's own history at GitHub says of its state and of pull requests: the times and ids of each close
    and reopen, the pull requests that refer to it, and how many links made by hand are still there."""
    changes, pulls, by_hand = [], {}, 0
    for raw in read_pages(conn, "/repos/%s/issues/%d/timeline" % (repository, number), "the issue's history"):
        kind = raw.get("event")
        if kind in ("closed", "reopened"):
            actor = raw.get("actor") if isinstance(raw.get("actor"), dict) else {}
            if not (a_whole_number(raw.get("id")) and isinstance(raw.get("created_at"), str)):
                raise Refused("GitHub's history of the issue could not be read, so nothing is assumed about it")
            changes.append({"id": raw["id"], "kind": kind, "at": raw["created_at"], "by": actor.get("id") if a_whole_number(actor.get("id")) else 0})
        elif kind == "connected":
            by_hand += 1
        elif kind == "disconnected":
            by_hand = max(by_hand - 1, 0)          # in the order they happened: an unlink before any link undoes nothing
        elif kind == "cross-referenced":
            source = raw.get("source") if isinstance(raw.get("source"), dict) else {}
            other = source.get("issue") if isinstance(source.get("issue"), dict) else {}
            home = other.get("repository") if isinstance(other.get("repository"), dict) else {}
            if "pull_request" in other and a_whole_number(other.get("number")) and other.get("state") in ("open", "closed"):
                same = not home or str(home.get("full_name", "")).lower() == repository.lower()
                closing = isinstance(other.get("body"), str) and re.search(CLOSING_WORD % number, other["body"]) is not None
                pulls[other["number"]] = {"number": other["number"], "open": other["state"] == "open", "same": same, "closing": closing}
    return {"changes": sorted(changes, key=lambda row: (row["at"], row["id"])), "pulls": [pulls[key] for key in sorted(pulls)], "by_hand": max(by_hand, 0)}


def read_all_issues(conn, repository):
    """Every issue and pull request of the repository, for the snapshot: [[number, state, reason, how many comments]]."""
    rows = []
    for raw in read_pages(conn, "/repos/%s/issues" % repository, "the repository's issues", {"state": "all"}):
        if not (a_whole_number(raw.get("number")) and raw.get("state") in ("open", "closed")):
            raise Refused("GitHub's list of the repository's issues could not be read, so the repository cannot be shown to be unchanged")
        rows.append([raw["number"], raw["state"], raw.get("state_reason"), raw.get("comments") if a_whole_number(raw.get("comments")) else None])
    return sorted(rows)


# ---------------------------------------------------------------- what a request means


def state_of(rows):
    return sha_of(canonical(rows))[:16]


def build_proposal(conn, request, allowlist_path, state):
    """The one place that decides what a request means. The preview shows its result; confirm compares with it.
    Returns (proposal, what was read)."""
    allowed, note = load_allowlist(allowlist_path)
    if request["repository"].lower() not in allowed:
        raise Refused("the repository %s is not on the sandbox allowlist (%s). This workflow writes only to a repository listed there" % (masked(request["repository"]), os.path.basename(allowlist_path)))
    me = read_me(conn)
    repository = read_repository(conn, request["repository"])
    if repository["archived"] or repository["disabled"]:
        raise Refused("the repository is archived or disabled. Nothing can be changed in it")
    number, action, reason = request["issue"], request["action"], request["reason"]
    rule = REASONS[action][reason]
    issue = read_issue(conn, request["repository"], number)
    if issue["pull"]:
        raise Refused("NUMBER %d IS A PULL REQUEST, NOT AN ISSUE. Closing a pull request throws away proposed work, and this workflow does not do it" % number)
    comments = read_comments(conn, request["repository"], number)
    history = read_history(conn, request["repository"], number)
    wanted = WANTED[action]
    visible, mark, text = comment_text(request)
    changes = history["changes"]
    last = changes[-1] if changes else None
    if last and (last["kind"] == "closed") != (issue["state"] == "closed"):
        raise Refused("GITHUB'S ANSWERS DO NOT AGREE: it gives issue %d as %s, and the last change in the issue's own history is \"%s\". One of the two is behind. Nothing is assumed, and nothing is offered: "
                      "wait a minute and preview again" % (number, issue["state"], last["kind"]))
    # The comment is posted before the state is changed. So when the last change of state is this account's own, and of the kind asked for, the comment of this request is
    # looked for from the change BEFORE that one. Otherwise it is looked for from the last change: an older comment belongs to an older close or reopen.
    own_last = last is not None and last["by"] == me["id"] and last["kind"] == ("closed" if wanted == "closed" else "reopened")
    since = (changes[-2]["at"] if len(changes) > 1 else "") if own_last else (last["at"] if last else "")
    mine = [row for row in comments if row["by"] == me["id"] and row["text"] == text and row["at"] >= since]
    if issue["state"] == wanted:
        if issue["state_reason"] == rule["github"] and (wanted == "closed" or mine):
            action_now = "present"
        elif wanted == "closed":
            raise Refused("A CONFLICTING CHANGE: issue %d is already closed, and GitHub gives its reason as %s. The request would close it as %s. This workflow does not change the reason of a closed issue: "
                          "a person decides which is right, reopens it with a reason, and closes it again" % (number, json.dumps(issue["state_reason"]), json.dumps(rule["github"])))
        else:
            raise Refused("ISSUE %d IS ALREADY OPEN. There is nothing to reopen, and no comment of this request is on it. Nothing is changed" % number)
    else:
        action_now = "change"
    if action == "reopen" and issue["state"] == "closed" and reason == "not fixed" and issue["state_reason"] != "completed":
        raise Refused("THE REASON \"not fixed\" IS FOR AN ISSUE THAT WAS CLOSED AS COMPLETED. GitHub gives this one's reason as %s. Use \"closed in error\" or \"new information\"" % json.dumps(issue["state_reason"]))
    other = None
    if rule["duplicate_of"]:
        other = read_issue(conn, request["repository"], request["duplicate_of"], "the issue it is said to duplicate, number")
        if other["pull"]:
            raise Refused("THE DUPLICATE NAMED, NUMBER %d, IS A PULL REQUEST. An issue is a duplicate of another issue" % other["number"])
        if other["state"] != "open" and action_now == "change":
            raise Refused("THE ISSUE NAMED AS THE ONE THIS DUPLICATES, NUMBER %d, IS CLOSED. Closing this one as its duplicate would leave nothing open that tracks the matter. Name an open issue" % other["number"])
        other = {"number": other["number"], "id": other["id"], "state": other["state"], "title_sha": other["title_sha"]}
    linked = [row for row in history["pulls"] if row["open"] and row["same"] and row["closing"]]
    if action == "close" and action_now == "change" and (linked or history["by_hand"]):
        raise Refused("ISSUE %d HAS A PULL REQUEST LINKED TO IT, so it is not closed by this workflow: %s. Work on it may be in flight. Merge or close that first, or close the issue by hand" % (
            number, "; ".join((["open pull request%s %s of this repository say%s that it closes this issue" % ("" if len(linked) == 1 else "s", ", ".join("#%d" % row["number"] for row in linked), "s" if len(linked) == 1 else "")] if linked else [])
                              + (["GitHub's history shows %s made by hand and not undone. It does not say to what, or whether that is still open" % plural(history["by_hand"], "link")] if history["by_hand"] else []))))
    writer = any(key in repository["may"] for key in ("admin", "maintain", "push", "triage"))
    author = issue["author"] == me["id"]
    if not (writer or author):
        raise Refused("this account may not %s this issue: it has no right to write in the repository (its rights there: %s) and did not open the issue" % (action, ", ".join(repository["may"]) or "none"))
    if issue["locked"] and not writer:
        raise Refused("the issue's conversation is locked, and this account may not comment on it")
    everything = read_all_issues(conn, request["repository"])
    proposal = {"request": request["name"], "source": request["source"], "source_sha": request["source_sha"], "allowlist": note, "account": me["id"],
                "repository": {"name": repository["name"], "id": repository["id"], "visibility": repository["visibility"]},
                "issue": {"number": number, "id": issue["id"], "title_sha": issue["title_sha"], "locked": issue["locked"]},
                "now": {"state": issue["state"], "reason": issue["state_reason"]}, "wanted": {"state": wanted, "reason": rule["github"]},
                "action": action, "why": reason, "note": request["note"], "duplicate_of": other, "comment": text, "comment_there": mine[0]["id"] if mine else None,
                "comments": {"count": len(comments), "code": state_of([[row["id"], row["text"], row["by"]] for row in comments])},
                "history": {"changes": len(history["changes"]), "latest": history["changes"][-1]["id"] if history["changes"] else None, "pulls": history["pulls"], "by_hand": history["by_hand"]},
                "permission": {"rights": repository["may"], "author": author}, "do": action_now}
    return proposal, {"me": me, "repository": repository, "issue": issue, "comments": comments, "history": history, "visible": visible, "mark": mark, "everything": everything,
                      "written_before": written_before(state, request["source_sha"])}


def written_before(state, source_sha):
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


def snapshot(read):
    """One short code for the repository as GitHub returned it: every issue and pull request (its number, state, reason
    and how many comments it has), and this issue's title and comments."""
    return sha_of(canonical([read["everything"], read["issue"]["title_sha"], [[row["id"], row["text"], row["by"]] for row in read["comments"]]]))[:16]


def fingerprint_of(proposal, made_at):
    return sha_of(canonical({"proposal": proposal, "made_at": made_at}))


def requests_line(conn):
    kinds = sorted(set(method for method, _ in conn.sent))
    say("Requests sent to GitHub: %d. %s" % (len(conn.sent), "Nothing was asked of GitHub." if not kinds else "Every one was a GET, which reads and cannot change anything."
                                             if kinds == ["GET"] else "Kinds: %s." % ", ".join(kinds)))
    for method, path in conn.sent:
        say("  %s %s" % (method, path), "  %s %s" % (method, hidden(path)))


def reason_words(reason):
    return "none given" if reason is None else json.dumps(reason)


def head(proposal, read=None):
    repository, issue = proposal["repository"], proposal["issue"]
    say("Repository:   %s (repository id %d, %s). On the sandbox allowlist: yes." % (repository["name"], repository["id"], repository["visibility"]),
        "Repository:   %s (its id at GitHub is shown on screen and not saved; %s). On the sandbox allowlist: yes." % (masked(repository["name"]), repository["visibility"]))
    say("              The allowlist is %s." % proposal["allowlist"], "              The allowlist is %s." % unsummed(proposal["allowlist"]))
    say("Issue:        number %d (issue id %d)." % (issue["number"], issue["id"]))
    if read:
        say("              Its title, for you to check it is the issue you mean. It is other people's text: shown, and not acted on.")
        say("              | %s" % cut(read["issue"]["title"], 200), "              | [other people's text, shown on screen and not saved: %d characters]" % len(read["issue"]["title"]))


# ---------------------------------------------------------------- preview


def cmd_preview(args, conn):
    request = read_request(args.request)
    proposal, read = build_proposal(conn, request, args.allowlist, args.state)
    before = snapshot(read)
    again, read_again = build_proposal(conn, request, args.allowlist, args.state)
    after = snapshot(read_again)
    if after != before or canonical(again) != canonical(proposal):
        raise Refused("the repository changed at GitHub while the preview was being made. Preview again")
    changing, now, wanted = proposal["do"] == "change", proposal["now"], proposal["wanted"]
    say("PREVIEW. Nothing has been written." if changing else "NOTHING TO CHANGE. Nothing has been written.")
    say("")
    head(proposal, read)
    say("Request:      %s, sha256 %s." % (proposal["source"], proposal["source_sha"][:16]), unsummed("Request:      %s, sha256 %s." % (proposal["source"], proposal["source_sha"][:16])))
    say("")
    rule = REASONS[proposal["action"]][proposal["why"]]
    say("THE CHANGE, exactly. One issue: its state, and the reason GitHub records for it.")
    say("  NOW     state: %-7s reason at GitHub: %s" % (now["state"], reason_words(now["reason"])))
    say("  ASKED   state: %-7s reason at GitHub: %s" % (wanted["state"], reason_words(wanted["reason"])))
    say("THE REASON GIVEN: %s. That means: %s. It needs: %s." % (json.dumps(proposal["why"]), rule["means"], rule["needs"]))
    if proposal["note"]:
        say("  The note, from the request: %s" % json.dumps(proposal["note"], ensure_ascii=False))
    if proposal["duplicate_of"]:
        say("  THE ISSUE IT DUPLICATES: number %d (issue id %d), which is %s." % (proposal["duplicate_of"]["number"], proposal["duplicate_of"]["id"], proposal["duplicate_of"]["state"]))
    say("  THE TOOL CANNOT KNOW THAT THE REASON IS TRUE. It checks that one was given, from the list, with what it needs.")
    say("")
    if not changing:
        say("THE ISSUE IS ALREADY %s, WITH THAT REASON%s. Nothing is offered, and nothing would be sent." % (
            wanted["state"].upper(), ", and the comment of this request is on it (comment id %d)" % proposal["comment_there"] if proposal["comment_there"] else ""))
    else:
        say("What would be sent to GitHub, in this order, and nothing else:")
        if proposal["comment_there"]:
            say("  1. NO COMMENT: the comment of this request is already on the issue (comment id %d), posted since the issue last changed state. It is not posted again." % proposal["comment_there"])
        else:
            say("  1. A NEW COMMENT on the issue, which anyone who can see the issue can read. Its text, exactly:")
            say("       | %s" % read["visible"])
            say("       | (and, where it does not show on the page, a mark by which this tool finds its own comment again: %s)" % read["mark"],
                "       | (and, where it does not show on the page, a mark by which this tool finds its own comment again. It is worked out from the request, owner's name included, and is not saved)")
        say("  2. THE ISSUE'S STATE: %s, with the reason %s." % (wanted["state"], json.dumps(wanted["reason"])))
        say("  Not changed: the issue's title, text, labels, assignees and milestone, and every other issue. GitHub tells the people watching the issue.")
    say("")
    may = proposal["permission"]
    say("Permission check, asked of GitHub: this account's rights in the repository: %s. It opened this issue: %s. To %s an issue, an account must be able to write in the repository or have opened the issue." % (
        ", ".join(may["rights"]) or "none", "yes" if may["author"] else "no", proposal["action"]))
    say("Duplicate check, made against the issue as GitHub returned it for this preview:")
    say("  Is the issue already in the state asked for: %s." % ("YES" if not changing else "no"))
    say("  Is the comment of this request already on it: %s." % ("YES, comment id %d" % proposal["comment_there"] if proposal["comment_there"] else "no"))
    say("  Finished writes of this same request file in this state folder's records: %d." % read["written_before"])
    say("  The issue's comments: %d. Times it has been closed or reopened before, by GitHub's history: %d." % (proposal["comments"]["count"], proposal["history"]["changes"]))
    pulls = proposal["history"]["pulls"]
    say("Linked pull requests, from GitHub's history of the issue: %d pull request%s refer%s to it%s. Links made by hand and not undone: %d." % (
        len(pulls), "" if len(pulls) == 1 else "s", "s" if len(pulls) == 1 else "",
        (": " + ", ".join("#%d (%s%s%s)" % (row["number"], "open" if row["open"] else "closed", ", with a closing word" if row["closing"] else ", no closing word", "" if row["same"] else ", another repository") for row in pulls)) if pulls else "",
        proposal["history"]["by_hand"]))
    say("Where GitHub cannot check: its request to change an issue has no 'only if it is still %s' condition. The confirmation reads the issue again before" % now["state"])
    say("  each write and stops if it is not what this preview saw. A link to a pull request that GitHub's history does not record is not seen.")
    say("")
    say("Snapshot of the repository, as GitHub returned it, before the preview: %s" % before)
    say("Snapshot of the repository, as GitHub returned it, after the preview:  %s" % after)
    say("The two are the same: a preview whose two reads differ is refused, and not shown. A snapshot is of every issue and pull request of the repository")
    say("  (its number, state, reason and how many comments it has: %d of them), and of this issue's title and comments." % len(read["everything"]))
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
    say("Nothing has been written. To make this change, a person who has read this preview confirms it by its fingerprint.")
    say("The fingerprint is a checksum, not a secret: that a person read this is a rule for whoever runs the tool, and is not checked by it.")
    return 0


# ---------------------------------------------------------------- confirm


def good_record(record):
    """Whether a saved preview's proposal, or a saved write, names things in the shapes this tool writes."""
    try:
        return (isinstance(record["repository"]["name"], str) and REPOSITORY.fullmatch(record["repository"]["name"]) is not None and a_whole_number(record["repository"]["id"])
                and a_whole_number(record["issue"]["number"]) and a_whole_number(record["issue"]["id"]) and a_whole_number(record["account"])
                and record["action"] in REASONS and record["why"] in REASONS[record["action"]] and record["wanted"] == {"state": WANTED[record["action"]], "reason": REASONS[record["action"]][record["why"]]["github"]}
                and isinstance(record["comment"], str) and (record["comment_there"] is None or a_whole_number(record["comment_there"])))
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
    if (before["repository"], before["issue"]["id"]) != (now["repository"], now["issue"]["id"]):
        said.append("the repository or the issue is not the one the preview found")
    if before["now"] != now["now"]:
        said.append("THE ISSUE'S STATE HAS CHANGED AT GITHUB SINCE THE PREVIEW: the preview saw it %s with the reason %s, and it is now %s with the reason %s" % (
            before["now"]["state"], reason_words(before["now"]["reason"]), now["now"]["state"], reason_words(now["now"]["reason"])))
    if before["issue"]["title_sha"] != now["issue"]["title_sha"]:
        said.append("THE ISSUE'S TITLE HAS CHANGED SINCE THE PREVIEW. The title is what you were shown to check that it is the issue you mean")
    if before["comments"] != now["comments"]:
        said.append("THE ISSUE'S COMMENTS HAVE CHANGED SINCE THE PREVIEW: it had %d then and has %d now, or one was edited. Somebody may have said why it should not be %s. Read them" % (
            before["comments"]["count"], now["comments"]["count"], "closed" if before["action"] == "close" else "reopened"))
    if before["history"] != now["history"]:
        said.append("the issue's history at GitHub is not what the preview saw: it has been closed or reopened, perhaps and back, or a pull request has been linked to it or changed")
    if before["duplicate_of"] != now["duplicate_of"]:
        said.append("the issue named as the one this duplicates is not as the preview saw it")
    if before["permission"] != now["permission"] or before["account"] != now["account"]:
        said.append("the account, or what it may do in the repository, is not what the preview showed")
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
    if not good_name(name):
        raise Refused("the confirming person's name must be short plain text, and not an email address")
    request = read_request(args.request)
    claim = claim_request(args.state, request["name"])
    try:
        return confirm_claimed(args, conn, request, code, name, claim)
    finally:
        release(claim)


def already_written(args, conn, code):
    try:
        with open(os.path.join(args.state, "written", code + ".json"), encoding="utf-8") as f:
            result = json.load(f)
        if not good_record(result) or result["status"] != "written":
            raise ValueError("not a record of a finished write")
    except (OSError, ValueError, KeyError, TypeError):
        raise Refused("the preview %s is marked as written, and this state folder's record of that write cannot be read. Nothing is sent. Preview again: it reads the issue" % code)
    say("ALREADY WRITTEN. Nothing is sent by this run.")
    say("")
    say("The preview %s was confirmed by %s and written at %s. A fingerprint is written once." % (code, json.dumps(shown_status(result["confirmed_by"])), shown_status(result["written_at"])))
    say("Issue:        number %d, in %s." % (result["issue"]["number"], result["repository"]["name"]), "Issue:        number %d, in %s." % (result["issue"]["number"], masked(result["repository"]["name"])))
    issue = read_issue(conn, result["repository"]["name"], result["issue"]["number"])
    still = (issue["state"], issue["state_reason"]) == (result["wanted"]["state"], result["wanted"]["reason"])
    say("")
    say("Read from GitHub now: the issue is %s, with the reason %s. Written then: %s, with the reason %s. Still so: %s" % (
        issue["state"], reason_words(issue["state_reason"]), result["wanted"]["state"], reason_words(result["wanted"]["reason"]),
        "yes" if still else "NO. It has been changed since, by someone else or by hand. This tool does not change it back"))
    say("")
    requests_line(conn)
    say("")
    say("NOTHING WAS SENT: no duplicate, repeated or conflicting change was made. %s" % ("The issue still has that state." if still else "THE ISSUE NO LONGER HAS THAT STATE: see above."))
    return 0 if still else 1


def confirm_claimed(args, conn, request, code, name, claim):
    preview_file, saved, made, status = read_preview_record(args.state, code)      # read AFTER the claim
    before = saved["proposal"]
    if before.get("request") != request["name"]:
        raise Refused("the preview %s was made for another request file. Make a new preview and read it" % code)
    if (before["source"], before["source_sha"]) != (request["source"], request["source_sha"]):
        raise Refused("the change is not the one that was previewed: the request is not the file the preview showed. Make a new preview and read it")
    if status == "written":
        return already_written(args, conn, code)
    if status != "open":
        raise Refused("the preview %s has been used (recorded as '%s'). A fingerprint is used once. Preview again: it reads the issue and shows what is left to do" % (code, shown_status(status)))
    confirmed = now_utc()
    now = confirmed + datetime.timedelta(minutes=args.pretend_minutes_later or 0)
    if args.pretend_minutes_later:
        say("TEST CLOCK: pretending it is %d minutes later than it is." % args.pretend_minutes_later)
    age = now - made
    if age < datetime.timedelta(0):
        raise Refused("the preview %s is dated later than the clock says it is now" % code)
    if age > datetime.timedelta(minutes=LIMIT_MINUTES):
        raise Refused("this preview is too old. It was made %d minutes ago and the limit is %d. Make a new preview and read it" % (age.total_seconds() // 60, LIMIT_MINUTES))
    if not args.audit:
        raise Refused("no audit log was named. A change of state is written in the audit log, and this workflow does not make one without it: give --audit")
    entries, last, problems = read_audit(args.audit)
    if problems:
        raise Refused("THE AUDIT LOG CANNOT BE ADDED TO: %s. Nothing is changed at GitHub while the record of changes is in doubt" % "; ".join(problems))
    folder = os.path.dirname(os.path.abspath(args.audit))
    if not os.access(folder, os.W_OK | os.X_OK) or (os.path.exists(args.audit) and not os.access(args.audit, os.W_OK)):
        raise Refused("THE AUDIT LOG CANNOT BE WRITTEN TO: this run may not write the file, or in its folder. Nothing is changed at GitHub that could not then be recorded")
    burst = recent_moves(args.state, confirmed)
    if burst >= BURST:
        raise Refused("THIS WOULD BE CHANGE NUMBER %d CONFIRMED FROM THIS STATE FOLDER IN %d MINUTES, and the limit is %d. A bulk close is a decision for a person, not a loop. "
                      "If each of these changes was looked at by a person, wait and confirm a new preview; if not, stop here" % (burst + 1, BURST_MINUTES, BURST))
    try:
        proposal, read = build_proposal(conn, request, args.allowlist, args.state)
    except Refused as gone:
        raise Refused("worked out again against GitHub, the request can no longer be made as previewed: %s. Make a new preview and read it" % gone, gone.theirs)
    differs = differences(before, proposal)
    if differs:
        raise Refused("the change is not the one that was previewed: %s. NOTHING WAS SENT. Make a new preview and read it" % "; ".join(differs))
    repository, number, me, wanted = proposal["repository"]["name"], proposal["issue"]["number"], read["me"], proposal["wanted"]

    say("CONFIRMATION for preview %s, given by: %s (the name given with the confirmation)." % (code, name))
    say("")
    head(proposal)
    say("")
    say("Checked in this run, before writing. The run stops at the first check that fails, so each line below was passed:")
    say("  the preview is %s old, and the limit is %d: ok" % (plural(int(age.total_seconds() // 60), "minute"), LIMIT_MINUTES))
    say("  what the saved preview holds still matches its fingerprint, and it is marked as not used: ok")
    say("  the audit log %s: ok" % ("has %s, and each follows the one before it and is unchanged" % plural(len(entries), "entry").replace("entrys", "entries") if os.path.exists(args.audit)
                                      else "IS NOT THERE YET, and its folder can be written in. This run starts it. If there was one before, it has been removed"))
    say("  changes confirmed from this state folder in the last %d minutes, by its own records: %d, and the limit is %d: ok" % (BURST_MINUTES, burst, BURST))
    say("  the request is the file the preview showed, and the repository is on the sandbox allowlist: ok")
    say("  the reason %s is one of the reasons to %s an issue, and what it needs was given: ok" % (json.dumps(proposal["why"]), proposal["action"]))
    say("  worked out again against GitHub, the issue is %s with the reason %s, as the preview showed, with the same title, comments and history: ok" % (proposal["now"]["state"], reason_words(proposal["now"]["reason"])))
    say("  this account may %s the issue: ok" % proposal["action"])

    result = {"fingerprint": saved["fingerprint"], "confirmed_by": name, "confirmed_at": stamp(confirmed), "preview_made_at": saved["made_at"], "source": proposal["source"], "source_sha": proposal["source_sha"],
              "repository": proposal["repository"], "issue": proposal["issue"], "account": me["id"], "action": proposal["action"], "why": proposal["why"], "note": proposal["note"],
              "duplicate_of": proposal["duplicate_of"], "was": proposal["now"], "wanted": wanted, "comment": proposal["comment"], "comment_there": proposal["comment_there"],
              "comment_id": proposal["comment_there"], "event_id": None, "read": None, "status": "sending", "written_at": None, "read_back": None, "audit_entry": None}
    written_file = os.path.join(args.state, "written", code + ".json")
    if not holds(claim):
        raise Refused("this run's claim on the request has been taken by another run, so it sends nothing")

    def unchanged(issue):
        return (issue["id"], issue["state"], issue["state_reason"], issue["title_sha"], issue["pull"]) == (proposal["issue"]["id"], proposal["now"]["state"], proposal["now"]["reason"], proposal["issue"]["title_sha"], False)

    try:
        issue = read_issue(conn, repository, number)                 # the last read before the first write
    except Refused as gone:
        raise Refused("just before the write: %s. Nothing was sent" % gone)
    if not unchanged(issue):
        raise Refused("just before the write, THE ISSUE WAS NOT AS THE PREVIEW FOUND IT: its state, its reason or its title has changed since this run began its checks. NOTHING WAS SENT. Make a new preview and read it")
    say("  read once more, just before the first write: the issue is still %s, with the same reason and title: ok" % proposal["now"]["state"])
    say("")
    saved["state"] = "writing"
    save_json(preview_file, saved)
    save_json(written_file, result)            # written down BEFORE the first request goes
    say("Confirmed at %s. The writes below are made by this same run of the command." % stamp(confirmed))
    say("")
    current = {"sent": False}
    known = set(row["id"] for row in read["history"]["changes"])
    try:
        stopped, posted = None, proposal["comment_there"] is not None
        if posted:
            say("Write 1 of 2 (the comment): NOT SENT. The comment of this request is already on the issue, comment id %d." % proposal["comment_there"])
        else:
            current["sent"] = True
            try:
                answered, answer = conn.write("POST", "/repos/%s/issues/%d/comments" % (repository, number), {"body": proposal["comment"]})
            except (OSError, TimeoutError) as err:
                answered, answer = None, None
                say("Write 1 of 2 (the comment): sent, and NO ANSWER came back (%s). It was not sent again, and nothing more is sent." % type(getattr(err, "reason", err)).__name__)
            if answered == 201:
                say("Write 1 of 2 (the comment): GitHub answered 201.")
            elif answered is not None:
                say("Write 1 of 2 (the comment): GitHub answered %d. Nothing more is sent." % answered)
            if answered != 201:
                stopped = (1, answered)
        if not stopped:
            issue = read_issue(conn, repository, number)             # read again between the two writes, and its comments with it
            others = [row["id"] for row in read_comments(conn, repository, number) if row["id"] not in [c["id"] for c in read["comments"]] and not (row["by"] == me["id"] and row["text"] == proposal["comment"])]
            if not unchanged(issue):
                say("Write 2 of 2 (the state): NOT SENT. Read just before it, the issue was no longer as the preview found it.")
                stopped = (2, "held")
            elif others:
                say("Write 2 of 2 (the state): NOT SENT. Read just before it, the issue had %s that the preview did not show. Somebody may have said why the change should not be made." % plural(len(others), "new comment"))
                stopped = (2, "held")
        if not stopped:
            current["sent"] = True
            try:
                answered, answer = conn.write("PATCH", "/repos/%s/issues/%d" % (repository, number), {"state": wanted["state"], "state_reason": wanted["reason"]})
            except (OSError, TimeoutError) as err:
                answered = None
                say("Write 2 of 2 (the state): sent, and NO ANSWER came back (%s). It was not sent again." % type(getattr(err, "reason", err)).__name__)
            if answered == 200:
                say("Write 2 of 2 (the state): GitHub answered 200.")
            elif answered is not None:
                say("Write 2 of 2 (the state): GitHub answered %d." % answered)
            if answered != 200:
                stopped = (2, answered)

        def look():
            issue = read_issue(conn, repository, number)
            comments = read_comments(conn, repository, number)
            history = read_history(conn, repository, number)
            return issue, comments, history

        def mine_of(comments):
            return [row for row in comments if row["by"] == me["id"] and row["text"] == proposal["comment"] and row["id"] not in [c["id"] for c in read["comments"] if c["id"] != proposal["comment_there"]]]

        issue, comments, history = look()
        for _ in range(READ_AGAIN):
            state_ok = (issue["state"], issue["state_reason"]) == (wanted["state"], wanted["reason"])
            settled = (state_ok and len(mine_of(comments)) == 1 and any(row["id"] not in known for row in history["changes"])) if not stopped else (stopped[1] in REFUSALS or stopped[1] == "held")
            if settled:
                break
            say("Reading the issue again in %d seconds, to see what it holds. Nothing is sent again." % PAUSE_SECONDS)
            pause()
            issue, comments, history = look()
        mine = mine_of(comments)
        new = [row for row in history["changes"] if row["id"] not in known]
        ours = [row for row in new if row["by"] == me["id"] and row["kind"] == ("closed" if wanted["state"] == "closed" else "reopened")]
        state_ok = (issue["state"], issue["state_reason"]) == (wanted["state"], wanted["reason"])
        result.update(comment_id=mine[0]["id"] if len(mine) == 1 else None, event_id=ours[0]["id"] if len(ours) == 1 and len(new) == 1 else None, read={"state": issue["state"], "reason": issue["state_reason"]})
        current["sent"] = False
        if stopped:
            at, answered = stopped
            was = (issue["state"], issue["state_reason"]) == (proposal["now"]["state"], proposal["now"]["reason"])
            if at == 1 and answered in REFUSALS and not mine and was:
                result["status"] = "GitHub refused it (%d) and nothing was written" % answered
                raise NotWritten("GitHub answered %d to the first write, the comment. Read back once afterwards, no comment of this request is on the issue and its state is as it was. "
                                 "That is taken to mean nothing was written, and no entry is made in the audit log. What GitHub said in refusing is not repeated here" % answered)
            result["status"] = "stopped at write %d of 2" % at
            words = "no answer came" if answered is None else "it was not sent, because the issue had changed" if answered == "held" else "GitHub answered %d" % answered
            raise NeedsLooking("the run stopped at write %d of 2 (%s). Read back afterwards: THE COMMENT OF THIS REQUEST IS %s; THE ISSUE IS %s, with the reason %s%s. %s" % (
                at, words, "ON THE ISSUE (comment id %d)" % mine[0]["id"] if len(mine) == 1 else "NOT ON THE ISSUE" if not mine else "ON THE ISSUE %d TIMES" % len(mine), issue["state"].upper(), reason_words(issue["state_reason"]),
                ", which is what was asked" if state_ok else ", which is NOT what was asked",
                "A COMMENT ON THE ISSUE SAYS IT WAS %s, AND IT WAS NOT. Preview the same request again: it finds that comment and offers the change of state alone. Or delete the comment by hand" % (
                    "CLOSED" if wanted["state"] == "closed" else "REOPENED") if mine and not state_ok else "Look at the issue, and preview again"))
        result.update(status="written", written_at=stamp(now_utc()))
        say("")
        say("Read back from GitHub after the writes:")
        checks = [("the issue's state is %s, and %s was asked" % (issue["state"], wanted["state"]), issue["state"] == wanted["state"]),
                  ("the reason GitHub gives is %s, and %s was asked" % (reason_words(issue["state_reason"]), reason_words(wanted["reason"])), issue["state_reason"] == wanted["reason"]),
                  ("the comment of this request is on the issue once%s" % (": comment id %d" % mine[0]["id"] if len(mine) == 1 else ": found %d times" % len(mine)), len(mine) == 1),
                  ("GitHub's history of the issue has one new change of state, of the kind asked, by this account%s" % (": event id %d" % ours[0]["id"] if len(ours) == 1 and len(new) == 1 else ": new changes %d, of which this account's %d" % (len(new), len(ours))),
                   len(new) == 1 and len(ours) == 1),
                  ("the issue's title is as the preview saw it, and it has no comment that was not there but this one", issue["title_sha"] == proposal["issue"]["title_sha"]
                   and sorted(row["id"] for row in comments) == sorted([row["id"] for row in read["comments"]] + [row["id"] for row in mine if row["id"] != proposal["comment_there"]]))]
        if wanted["state"] == "closed":
            linked_now = [row for row in history["pulls"] if row["open"] and row["same"] and row["closing"]]
            other_now = read_issue(conn, repository, proposal["duplicate_of"]["number"], "the issue it is said to duplicate, number") if proposal["duplicate_of"] else None
            checks.append(("nothing that would have stopped the close has appeared since the preview: no pull request is linked to the issue%s" % (", and the issue it duplicates is still open" if other_now else ""),
                           not linked_now and not history["by_hand"] and (other_now is None or (other_now["state"] == "open" and not other_now["pull"]))))
        for what, ok in checks:
            say("  %s: %s" % (what, "yes" if ok else "NO"))
        result["read_back"] = [[what, ok] for what, ok in checks]
        save_json(written_file, result)
        if not all(ok for _, ok in checks):
            result["status"] = "written, and NOT READ BACK AS ASKED"
            raise NeedsLooking("the writes were accepted, and the issue does not read back as asked. See the lines marked NO. Someone else may have changed the issue at the same moment")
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
            audit_and_finish(args, result)                     # what is and is not known is recorded, whatever stopped the run
            if isinstance(stopped_by, Refused):
                raise NeedsLooking("a write was sent, and a step after it could not be done: %s" % stopped_by)
        raise
    saved["state"] = "written"
    save_json(preview_file, saved)
    say("")
    audit_and_finish(args, result)
    save_json(written_file, result)
    say("")
    requests_line(conn)
    say("")
    if result["audit_entry"] is None:
        raise NeedsLooking("the issue was changed and reads back as asked, and THE AUDIT LOG ENTRY COULD NOT BE WRITTEN. Write it by hand from the result record above")
    say("ALL DONE: the issue is %s, with the reason %s, the comment says why, the audit log has entry %d, and the issue reads back as asked." % (wanted["state"], reason_words(wanted["reason"]), result["audit_entry"]))
    return 0


def audit_and_finish(args, result):
    """Adds the audit log's entry for a run that sent a write, whatever became of it, and shows the result record."""
    read = result["read"] or {"state": "not read back", "reason": None}
    values = {"time": result["written_at"] or result["confirmed_at"], "repository": masked(result["repository"]["name"]), "issue": str(result["issue"]["number"]), "action": result["action"],
              "reason": result["why"], "note": json.dumps(result["note"], ensure_ascii=False) if result["note"] else "none", "duplicate of": "#%d" % result["duplicate_of"]["number"] if result["duplicate_of"] else "none",
              "outcome": result["status"], "state read back": read["state"], "reason read back": reason_words(read["reason"]) if result["read"] else "not read back",
              "comment id": str(result["comment_id"]) if result["comment_id"] else "none", "event id": str(result["event_id"]) if result["event_id"] else "none",
              "actor": "%s, read from GitHub with the token (GET /user). The account's name and id are not saved" % ACCOUNT, "confirmed by": result["confirmed_by"], "preview fingerprint": result["fingerprint"][:12]}
    values = {name: scrub(value) for name, value in values.items()}
    try:
        result["audit_entry"] = append_audit(args.audit, values)
        say("AUDIT LOG: entry %d was added to %s." % (result["audit_entry"], os.path.basename(args.audit)))
    except (OSError, ValueError) as problem:
        result["audit_entry"] = None
        say("THE AUDIT LOG ENTRY COULD NOT BE WRITTEN (%s). The result record below holds what it would have held." % (problem if isinstance(problem, OSError) and "entry" in str(problem) else type(problem).__name__))
    say("")
    finish(args, result)


def result_lines(result):
    """(the lines shown, the lines saved)."""
    back, read = result["read_back"], result["read"]
    rows = [("Repository: %s (repository id %d)", result["repository"]["name"], result["repository"]["id"])]
    shown = [rows[0][0] % (rows[0][1], rows[0][2])]
    saved = ["Repository: %s (its id at GitHub is not saved: for a public repository it would lead to the owner's name)" % masked(rows[0][1])]
    rest = ["Issue: number %d (issue id %d)" % (result["issue"]["number"], result["issue"]["id"]),
            "Request: %s" % result["source"],
            "Action: %s. Reason: %s%s" % (result["action"], json.dumps(result["why"]), ", of #%d" % result["duplicate_of"]["number"] if result["duplicate_of"] else ""),
            "Note: %s" % (json.dumps(result["note"], ensure_ascii=False) if result["note"] else "none"),
            "Status: %s" % result["status"],
            "State before: %s, with the reason %s. State asked: %s, with the reason %s" % (result["was"]["state"], reason_words(result["was"]["reason"]), result["wanted"]["state"], reason_words(result["wanted"]["reason"])),
            "Identifier of what was created: %s" % ("comment id %d, the comment that says the reason%s" % (result["comment_id"], " (it was already on the issue, and was not posted again)" if result["comment_there"] else "") if result["comment_id"] else "no comment id"),
            "Identifier of what was changed: %s" % ("GitHub's event id %d, the change of state in the issue's own history" % result["event_id"] if result["event_id"] else "no event id was read"),
            "The read-back value: %s" % ("state %s, with the reason %s" % (read["state"], reason_words(read["reason"])) if read else "none: the issue was not read back"),
            "Written at: %s" % (result["written_at"] or "not written in full by this run"),
            "Confirmed by: %s, at %s" % (result["confirmed_by"], result["confirmed_at"]),
            "Account: %s, read from GitHub with the token" % ACCOUNT,
            "Preview: fingerprint %s, made %s" % (result["fingerprint"][:12], result["preview_made_at"]),
            "Audit log: %s" % ("entry %d" % result["audit_entry"] if result["audit_entry"] else "NO ENTRY WAS WRITTEN"),
            "Read back from GitHub after the writes: %s" % ("as asked: the state, the reason, the comment once and one new event" if back and all(ok for _, ok in back)
                                                             else ("not read back in full by this run" if not back else "NOT as asked. See the run's output")),
            "To reverse: %s" % ("reopen it with a request whose reason is \"closed in error\"" if result["action"] == "close" else "close it again with a request that gives a reason to close it")]
    return shown + rest, saved + rest


def finish(args, result):
    shown, saved = result_lines(result)
    say("RESULT RECORD")
    for one, two in zip(shown, saved):
        say("  " + one, "  " + two)
    if getattr(args, "result", None):
        PENDING["result"] = (args.result, scrub("\n".join(["# Result record: one GitHub issue closed or reopened", ""] + ["- " + line for line in saved]) + "\n"))
        say("")
        say("The result record is to be saved as Markdown where --result said, once this output has been searched for credentials.")


OWN_FILES = {      # how each kind of file this tool saves begins. A file that is there and begins otherwise is not written over
    "log": re.compile(rb"(PREVIEW\. Nothing has been written\.|NOTHING TO CHANGE\. Nothing has been written\.|CONFIRMATION for preview [0-9a-f]{12}, given by: |"
                      rb"ALREADY WRITTEN\. Nothing is sent by this run\.|TEST CLOCK: pretending it is |THE REASONS this workflow accepts|AUDIT LOG CHECK|\nREFUSED: |\nA PERSON NEEDS TO LOOK: )"),
    "result": re.compile(rb"# Result record: one GitHub issue closed or reopened\n"),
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
    folder, if it is the request or the allowlist, if two of them are one file, or if a file is
    already there that does not begin as this tool's own file of that kind begins."""
    places = [(kind, getattr(args, option, None), "--" + option) for kind, option in (("log", "log"), ("result", "result")) if getattr(args, option, None)]
    inputs = [path for path in (getattr(args, "request", None), getattr(args, "allowlist", None), getattr(args, "workflow", None)) if path]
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
    handle, tmp = tempfile.mkstemp(prefix=".state-", suffix=".tmp", dir=os.path.dirname(os.path.abspath(path)))      # a new file of this run's own, never one that was waiting there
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
    """Prints, and does not fail if the terminal cannot show a character or has gone away. What was sent to GitHub has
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


# ---------------------------------------------------------------- rules, and the audit check


def cmd_rules(args, conn):
    say("THE REASONS this workflow accepts, as the code holds them. A change of state without one of these is refused.")
    say("")
    for action, table in (("close", CLOSE_REASONS), ("reopen", REOPEN_REASONS)):
        say("To %s an issue:" % action)
        for name, rule in table.items():
            say("  %-18s %s." % (json.dumps(name), rule["means"]))
            say("  %-18s Needs: %s." % ("", rule["needs"]))
            say("  %-18s GitHub is told: state %s, reason %s. The comment begins: %s" % ("", WANTED[action], json.dumps(rule["github"]), json.dumps(rule["says"].replace("%d", "N"))))
        say("")
    say("A note is %d to %d characters on one line, with no @, nothing that cannot be seen, and nothing shaped like a secret." % (MIN_NOTE, MAX_NOTE))
    say("\"not fixed\" is only for an issue that GitHub says was closed as completed.")
    say("Refused always: no reason; a reason not in the list for that action; a pull request; more than one issue in a request; an issue already closed with")
    say("another reason; closing an issue that an open pull request of the repository says it closes, or that has a link made by hand.")
    return 0


def cmd_audit(args, conn):
    entries, last, problems = read_audit(args.audit)
    say("AUDIT LOG CHECK of %s. Nothing is written, and GitHub is not asked anything." % os.path.basename(args.audit))
    if not os.path.exists(args.audit):
        say("")
        say("RESULT: THERE IS NO AUDIT LOG AT THAT PLACE. If there was one, it has been removed or moved.")
        return 1
    say("")
    say("Entries: %d." % len(entries))
    for number, row in enumerate(entries, 1):
        say("  %d. %s  issue %s  %s as %s  outcome: %s  read back: %s, %s" % (number, row["time"], row["issue"], row["action"], json.dumps(row["reason"]), row["outcome"], row["state read back"], row["reason read back"]))
    say("")
    if problems:
        for row in problems:
            say("  PROBLEM: %s" % row)
        say("RESULT: THE AUDIT LOG IS NOT AS IT WAS WRITTEN.")
        return 1
    say("RESULT: each entry is as it was written, and each follows the one before it. This does not show that no entry was removed from the end, or that the whole file was not written again.")
    return 0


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
            return {"preview": cmd_preview, "confirm": cmd_confirm, "rules": cmd_rules, "audit": cmd_audit}[args.command](args, conn)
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
                raise NeedsLooking("a write was sent, and the run was then interrupted. The issue may have been changed")
            PENDING.clear()
            return refused("the run was interrupted before anything was sent")
        except Exception as failure:  # nothing may hide what was already sent
            if conn.wrote():
                raise NeedsLooking("a write was sent, and the program then failed (%s). The issue may have been changed" % type(failure).__name__)
            PENDING.clear()
            return refused("the program failed before anything was sent (%s)" % type(failure).__name__)
    except NeedsLooking as problem:
        say("")
        say("A PERSON NEEDS TO LOOK: %s." % problem)
        if args.command == "confirm":
            say("Do not confirm again with this fingerprint. Preview again: it reads the issue and shows what is left to do.")
        return 2


def person_present(stream):
    """True if the run was started from a terminal. It keeps out a program that has none. It does not prove who typed."""
    try:
        return bool(stream.isatty())
    except (AttributeError, ValueError):
        return False


def check_audit_place(path, args):
    """The audit log's place: a name ending in .md, in a folder that is there, not inside the tool's own folder or the
    state folder, not a link, and not a file this run reads or saves elsewhere."""
    full, own = os.path.realpath(path), os.path.realpath(os.path.dirname(os.path.abspath(__file__)))
    state = os.path.realpath(args.state) if getattr(args, "state", None) else None
    others = [value for value in (getattr(args, "request", None), getattr(args, "allowlist", None), getattr(args, "log", None), getattr(args, "result", None)) if value]
    problem = None
    if "\x00" in path or not path.endswith(".md"):
        problem = "its name does not end in .md"
    elif full.casefold() == own.casefold() or full.casefold().startswith(own.casefold() + os.sep):
        problem = "it is inside the tool's own folder"
    elif not os.path.isdir(os.path.dirname(os.path.abspath(path))):
        problem = "its folder is not there"
    elif os.path.islink(path) or os.path.isdir(path) or (os.path.exists(path) and (not os.path.isfile(path) or os.stat(path).st_nlink > 1)):
        problem = "it is a link, a folder, or a file with a second name"
    elif state and (full.casefold() == state.casefold() or full.casefold().startswith(state.casefold() + os.sep)):
        problem = "it is inside the state folder"
    elif any(same_file(path, other) for other in others):
        problem = "it is the request, the allowlist, or another file this run saves"
    if problem:
        raise Refused("--audit names a place this tool will not write: %s. Nothing was asked of GitHub" % problem)


class Nothing:
    """The connection of a command that asks GitHub nothing."""
    sent = []

    def wrote(self):
        return False


def main(argv=None):
    parser = argparse.ArgumentParser(description="Close or reopen one GitHub issue with a stated reason, after a preview and a confirmation, and record it.")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("preview", "confirm", "rules", "audit"):
        sub = commands.add_parser(command)
        sub.add_argument("--log", help="also save the output here, with the owner's name and other people's text left out")
        if command in ("preview", "confirm"):
            sub.add_argument("--source", choices=("live", "fake"), required=True)
            sub.add_argument("--state", required=True, help="the folder where previews and write records are kept")
            sub.add_argument("--request", required=True, help="the request file")
            sub.add_argument("--allowlist", required=True, help="the sandbox allowlist")
        if command in ("confirm", "audit"):
            sub.add_argument("--audit", required=command == "audit", help="the audit log, a Markdown file that is only added to")
        if command == "confirm":
            sub.add_argument("--fingerprint")
            sub.add_argument("--confirmed-by")
            sub.add_argument("--result", help="save the result record here, as Markdown")
            sub.add_argument("--pretend-minutes-later", type=whole_number, default=0, metavar="N", help="tests only")
    args = parser.parse_args(argv)
    del LINES[:]
    PENDING.clear()
    writes = args.command == "confirm"       # the one command that is given a way to write, whatever the source
    secrets, conn, fake, fake_path = [], Nothing(), None, None
    try:
        try:
            check_places(args)
            if getattr(args, "audit", None):
                check_audit_place(args.audit, args)
        except (OSError, ValueError):
            raise Refused("a place given for a file cannot be used: it names a file that cannot be read, or is not a path. Nothing was asked of GitHub")
        if args.command in ("rules", "audit"):
            code = run(args, conn)
        else:
            if args.source == "fake":
                import fake_github
                fake_path = os.path.join(args.state, "fake-github.json")
                try:
                    fake = fake_github.FakeGitHub.open(fake_path)
                except (OSError, ValueError):
                    raise Refused("the made-up GitHub's file in the state folder cannot be read. Nothing was done")
                conn = Connection(fake.get, fake.write if writes else None)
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
        say("Requests sent to GitHub: 0. This run was refused before any connection was made.")
    if fake is not None:
        try:
            fake.save(fake_path)
        except OSError:
            say("")
            say("THE MADE-UP GITHUB'S FILE COULD NOT BE SAVED in the state folder, so what this run did to it is lost.")
            code = code or 1
    text = "\n".join(shown for shown, _ in LINES)
    kept = scrub("\n".join(saved for _, saved in LINES if saved is not SKIP))
    if any(secret and secret in text + kept + "".join(pending[1] for pending in PENDING.values()) for secret in secrets):
        wrote = conn.wrote()
        show("STOPPED: the token was found in the output, so the output was not shown or saved.%s"
             % (" A WRITE WAS SENT TO GITHUB in this run. Preview again before doing anything else: it reads the issue." if wrote else ""))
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
