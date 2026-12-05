#!/usr/bin/env python3
"""Makes ONE GitHub issue with its labels and one comment, in three steps, so that an interruption between steps is
resumed and never repeated. Each write has a KEY. The key is stored on the issue, and a rerun looks for it first.

    write.py preview --source live|fake --request REQUEST.json --allowlist FILE --state DIR
    write.py confirm --source live|fake --request REQUEST.json --allowlist FILE --state DIR \\
                     --fingerprint CODE --confirmed-by NAME [--result FILE.md] [--stop-after issue|labels]

A REQUEST names one repository, a key, and what the issue is to hold:

    {"repository": "owner/name", "key": "pdf-export-test-1", "title": "Export report as PDF",
     "body": "What is wanted, in a few lines.", "labels": ["enhancement", "documentation"],
     "comment": "First note on this issue."}

THE KEY is 3 to 40 characters: small letters, digits and hyphens. The same key always means the same write.
  ON GITHUB it is the last line of the issue's text, as a mark that does not show on the page:
      <!-- gtq-write-key: pdf-export-test-1 -->
  The comment ends with the same kind of mark. A mark is found wherever it stands in the text, so it survives an
  edit of the text around it.
  LOCALLY, in the state folder, a small record says which issue number a key became, and names a step whose write
  is about to leave or has left and has not been seen on GitHub since. That is written BEFORE the write is sent.
  IT IS A HINT. What GitHub holds is what is believed. The record changes what is done in four cases: a mark has
  been taken off an issue; a write went out and its result was never seen; the record and GitHub name different
  issues; the record cannot be read. In the last two the tool stops.

THE THREE STEPS, and when each counts as done:
  1. the issue     POST the title and the text with the mark.   Done: exactly one issue of the repository,
                                                                opened by this account, carries the mark
  2. the labels    POST the labels the issue does not have.     Done: every label asked for is on the issue
  3. the comment   POST the comment with its mark.              Done: exactly one comment on the issue,
                                                                posted by this account, carries the mark
  A label must already exist in the repository: this tool never makes one. Labels are only added, never taken off.

HOW THE STATE OF EACH STEP IS FOUND. Not by GitHub's search, which can be minutes behind. The tool lists every issue
of the repository, open and closed, and reads each one's text for the mark. Then it reads the comments of the one
issue found. It does this at every preview, again at every confirmation, and again before each step. A title or a
text is the request's if it differs only in line ends, spaces at the ends of lines, and blank lines.

preview   finds what is there, and shows each step as ALREADY THERE or TO DO. It writes nothing. It issues a
          fingerprint of exactly what it showed, good for 15 minutes. If every step is there and this state folder
          has a record that the whole write was read back, it says NOTHING TO DO and issues no fingerprint. If
          every step is there and it has no such record, it offers a confirmation that sends nothing, reads
          everything back, and writes the result record.

confirm   does the steps marked TO DO of one preview, named by its fingerprint, and only if at that moment the
          saved preview is unaltered and at most 15 minutes old, the request is the file the preview showed, the
          repository is on the sandbox allowlist, and GitHub, read again, is as the preview showed. Before each
          step it reads again whether that step is done. After the last, it reads everything back.

WHEN IT CANNOT TELL, IT STOPS. It never sends a write a second time in one run.
  * A write was sent and NO ANSWER came. The tool reads GitHub up to four times over six seconds. If the step's
    result is there, it carries on. If not, it stops with exit code 3: IT IS NOT KNOWN WHETHER THE WRITE HAPPENED.
    The local record already names the step. A later preview reads GitHub afresh. If it then shows no issue (or
    no comment) with the key, the preview offers that step again, and says in capitals that the earlier request
    may have gone through and may yet appear, and that confirming could make a second one. A person decides. The
    same holds for a run that was killed as its write left. A preview made before such a write is refused after.
  * TWO comments of this account on the issue carry the key. Both are named, and nothing is offered.
  * The local record and GitHub name different issues, or the local record cannot be read. Nothing is offered.
  * TWO issues carry the key. Both are named, and nothing is offered.
  * The local record names an issue, and that issue no longer carries the mark, or is not there. Nothing is
    offered: the mark is put back by hand, or another key is used.
  * The key is on an issue this account did not open, on a pull request, or on a closed issue. Nothing is offered.
  * The issue that carries the key has ANOTHER TITLE OR TEXT than the request. It was edited, or the request was.
    The issue is not written over and no second one is made. Nothing is offered until the two agree.
  * An OPEN issue with the SAME TITLE and no key is there. It may be an earlier attempt, or someone else's. Nothing
    is offered.
  * The list of issues cannot be read whole, or has 1000 or more.

--stop-after issue|labels makes the run STOP ON PURPOSE once that step is done and read back. It is how an
interruption is made for a record, where a real failure cannot be arranged. The run ends with exit code 4 and says
that it was stopped on purpose. Nothing is wrong with what it wrote.

WHAT THIS CANNOT DO. GITHUB HAS NO "CREATE ONLY IF IT IS NOT THERE". Between the last list and the POST there is a
moment in which another run, with another state folder, could create the same key. Two runs with the same state
folder cannot: a request is claimed by one run at a time. Anyone who can edit the issue can take the mark off, and
then only the local record knows of it. A list of issues can be behind for a moment after a create: that is why a
lost answer is read for several times, and why the result is "not known" and not "not created". An answer from
GitHub that plainly refuses a write (a 4xx) is believed: nothing is taken to have been written. One state folder
asks for at most 3 new issues in 10 minutes; finishing an issue that is already there is not counted.
WHAT IS NOT ENFORCED. Anyone who can write in the state folder can make, re-open or re-date a saved preview: the
fingerprint is a checksum, not a secret. That a PERSON read the preview is a rule for whoever runs this. The
confirmer's name is words given to the tool. The allowlist is the file named on the command line.

THE OWNER'S NAME. A repository is written owner/name, and the owner is usually a person. What this tool SAVES (with
--log and --result) gives the repository as [owner]/name, leaves out its id, and gives the account as "[the token's
account]". The request, the allowlist and the state folder hold the owner's name: keep them where Git does not look.
The words of the issue and the comment are the request's own, and ARE saved. They are published on GitHub.

--pretend-minutes-later N (confirm) is for tests: it moves "now" forward. It can only make a preview older.

For a live run the token comes from the environment variable GITHUB_TOKEN. It is not stored. It is sent in a header,
never in an address. The output is searched for it before it is shown or saved.

Exit codes: 0 done, or nothing to do; 1 refused, nothing written by this run; 2 a person needs to look (a write
was sent and something after it is not as asked); 3 a write was sent and it is not known whether it happened;
4 stopped on purpose by --stop-after, after a step that was done and read back. A command line this tool cannot
read ends with 2, from the argument parser, with nothing sent.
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
BURST = 3
BURST_MINUTES = 10
PAGE = 100                 # how many comments, events or issues are asked for at once
PAGES = 10                 # and how many times. More than PAGE * PAGES of any of them is refused
REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,60}")
REPOSITORY = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/(?!\.\.?$)[A-Za-z0-9._-]{1,100}")
TIME_FORMAT = "%Y-%m-%d %H:%M:%S UTC"
ISSUE_PATH = r"/repos/[A-Za-z0-9][A-Za-z0-9-]{0,38}/(?!\.\.?/)[A-Za-z0-9._-]{1,100}/issues/[1-9][0-9]{0,8}"
REFUSALS = (400, 401, 403, 404, 410, 422)   # answers that mean GitHub did not take the write. Any other failure is not taken to mean that
UNSEEN = re.compile("[\\x00-\\x1f\\x7f-\\xa0\\u00ad\\u034f\\u061c\\u115f\\u1160\\u2000-\\u200f\\u2028\\u2029\\u202a-\\u202e\\u205f-\\u2069\\u2800\\u3000\\u3164\\ufeff\\ud800-\\udfff\\U000e0000-\\U000e007f]")
MARKUP = re.compile(r"[|`<>\[\]]")       # characters that mean something to a Markdown page. Shown as a question mark
ACCOUNT = "[the token's account]"
NOT_SAVED = "[shown on screen and not saved: %d characters]"
READ_AGAIN = 3
PAUSE_SECONDS = 2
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
        """One of the three writes. Returns (GitHub's status, its answer). Raises OSError or TimeoutError if no answer came."""
        if self._write is None:
            raise Refused("this command has no way to write")
        if not write_shape(method, path, body):
            raise Refused("the only writes this workflow sends are one new issue, labels for that issue, and one comment on it")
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
        request.add_header("User-Agent", "github-idempotent-write-skill")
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
            raise Refused("the only writes this workflow sends are one new issue, labels for that issue, and one comment on it")
        return send(method, path, None, body)

    return Connection(get, write if may_write else None), [token]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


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


def read_me(conn):
    status, body = conn.get("/user")
    if status == 401:
        raise Refused("GitHub rejected the token (401). Check GITHUB_TOKEN. A token also stops working when it expires")
    if status != 200 or not isinstance(body, dict) or not isinstance(body.get("login"), str) or not isinstance(body.get("id"), int) or isinstance(body.get("id"), bool):
        raise Refused("GitHub did not say which account this token belongs to (status %d). A token that is not a person's, such as an app's, has no account, and this workflow needs one" % status)
    return {"login": body["login"], "id": body["id"]}


def a_whole_number(value):
    return isinstance(value, int) and not isinstance(value, bool)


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


def fingerprint_of(proposal, made_at):
    return sha_of(canonical({"proposal": proposal, "made_at": made_at}))


def requests_line(conn):
    kinds = sorted(set(method for method, _ in conn.sent))
    say("Requests sent to GitHub: %d. %s" % (len(conn.sent), "Nothing was asked of GitHub." if not kinds else "Every one was a GET, which reads and cannot change anything."
                                             if kinds == ["GET"] else "Kinds: %s." % ", ".join(kinds)))
    for method, path in conn.sent:
        say("  %s %s" % (method, path), "  %s %s" % (method, hidden(path)))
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


def person_present(stream):
    """True if the run was started from a terminal. It keeps out a program that has none. It does not prove who typed."""
    try:
        return bool(stream.isatty())
    except (AttributeError, ValueError):
        return False


class Nothing:
    """The connection of a command that asks GitHub nothing."""
    sent = []

    def wrote(self):
        return False


# ================================================================ this tool's own part

KEY = re.compile(r"[a-z0-9][a-z0-9-]{1,38}[a-z0-9]")
ISSUE_MARK = "<!-- gtq-write-key: %s -->"
COMMENT_MARK = "<!-- gtq-write-key: %s comment -->"
MAX_TITLE, MAX_BODY, MAX_COMMENT, MAX_LABELS, MAX_LABEL = 200, 4000, 2000, 10, 50
STEPS = ("issue", "labels", "comment")
OWN_FILES = {      # how each kind of file this tool saves begins. A file that is there and begins otherwise is not written over
    "log": re.compile(rb"(PREVIEW\. Nothing has been written\.|NOTHING TO DO\. Nothing has been written\.|CONFIRMATION for preview [0-9a-f]{12}, given by: |"
                      rb"ALREADY WRITTEN\. Nothing is sent by this run\.|TEST CLOCK: pretending it is |\nREFUSED: |\nA PERSON NEEDS TO LOOK: |\nIT IS NOT KNOWN )"),
    "result": re.compile(rb"# Result record: one GitHub issue made in steps\n"),
}


def scrub(text):
    """What is saved, with the owner's name taken out wherever it stands, inside a longer word too: in a file's name, in a title."""
    if not OWNER[0] or not isinstance(text, str):
        return text
    return re.sub("(?i)" + re.escape(OWNER[0]), "[owner]", text)


def plain(text):
    """Text for comparing: line ends made one kind, and spaces at the ends of lines and blank lines left out. GitHub, or a person putting a mark back by hand, may change those, and nothing a reader sees differs."""
    return "\n".join(row.rstrip() for row in (text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n") if row.strip())


def first_difference(there, asked):
    """Where two texts first differ, in words a person can act on. No text of the issue is quoted: it may be someone's edit."""
    a, b = plain(there).split("\n"), plain(asked).split("\n")
    for number, (one, two) in enumerate(zip(a, b), 1):
        if one != two:
            return "they differ first at line %d (the issue has %d lines there, the request %d)" % (number, len(a), len(b))
    return "the issue has %d lines and the request has %d" % (len(a), len(b))


class Unknown(NeedsLooking):
    """A write was sent, no answer came, and reading GitHub afterwards did not settle whether it happened."""


class StoppedOnPurpose(Exception):
    """--stop-after: the run was told to stop once a step was done and read back."""


def write_shape(method, path, body):
    """Whether a write is one of the three this workflow sends, and nothing else."""
    if method != "POST" or not isinstance(path, str) or not isinstance(body, dict):
        return False
    if re.fullmatch(ISSUE_PATH.rsplit("/", 1)[0], path):                       # /repos/owner/name/issues
        return set(body) == {"title", "body"} and isinstance(body["title"], str) and isinstance(body["body"], str) and re.search(r"<!-- gtq-write-key: [a-z0-9-]{3,40} -->\Z", body["body"]) is not None
    if re.fullmatch(ISSUE_PATH + "/labels", path):
        return set(body) == {"labels"} and isinstance(body["labels"], list) and 0 < len(body["labels"]) <= MAX_LABELS and all(isinstance(row, str) and row for row in body["labels"])
    if re.fullmatch(ISSUE_PATH + "/comments", path):
        return set(body) == {"body"} and isinstance(body["body"], str) and re.search(r"<!-- gtq-write-key: [a-z0-9-]{3,40} comment -->\Z", body["body"]) is not None
    return False


def good_text(value, most, lines):
    """Text of the request that will be published: within its length, with nothing unseen, no mark of this tool's kind, and no @."""
    return (isinstance(value, str) and len(value) <= most and value == value.strip() and "<!--" not in value and "-->" not in value and "@" not in unicodedata.normalize("NFKC", value)
            and not any(unseen(ch) and not (lines and ch in "\n\t") for ch in value) and (lines or "\n" not in value))


def read_request(path):
    name = os.path.basename(path)
    if not name.endswith(".json") or not REF.fullmatch(name[:-5]):
        raise Refused("the request file's name must be letters, digits, hyphens and underscores, ending .json")
    data = read_json(path, "request file")
    if isinstance(data, list) or (isinstance(data, dict) and ("issues" in data or isinstance(data.get("key"), list))):
        raise Refused("ONE REQUEST MAKES ONE ISSUE. This request gives a list. Making many issues is a decision for a person, not a loop")
    if not isinstance(data, dict) or set(data) != {"repository", "key", "title", "body", "labels", "comment"}:
        raise Refused("a request holds exactly: repository, key, title, body, labels, comment")
    if not isinstance(data["repository"], str) or not REPOSITORY.fullmatch(data["repository"]):
        raise Refused("'repository' must be written owner/name")
    if not isinstance(data["key"], str) or not KEY.fullmatch(data["key"]):
        raise Refused("'key' is 3 to 40 characters: small letters, digits and hyphens, beginning and ending with a letter or a digit")
    if not good_text(data["title"], MAX_TITLE, False) or not data["title"] or MARKUP.search(data["title"]):
        raise Refused("'title' is 1 to %d characters on one line, with no space at either end, no @, nothing that cannot be seen, and none of | ` < > [ ]" % MAX_TITLE)
    if not good_text(data["body"], MAX_BODY, True):
        raise Refused("'body' is text of at most %d characters, with no space at either end, no @, nothing that cannot be seen and no comment mark. It may be empty" % MAX_BODY)
    if not good_text(data["comment"], MAX_COMMENT, True) or not data["comment"]:
        raise Refused("'comment' is text of 1 to %d characters, with no space at either end, no @, nothing that cannot be seen and no comment mark" % MAX_COMMENT)
    labels = data["labels"]
    if not isinstance(labels, list) or len(labels) > MAX_LABELS or not all(isinstance(row, str) and 0 < len(row) <= MAX_LABEL and row == row.strip() and not any(unseen(ch) for ch in row) and "," not in row for row in labels):
        raise Refused("'labels' is a list of at most %d names of labels, each 1 to %d characters" % (MAX_LABELS, MAX_LABEL))
    if len(set(row.lower() for row in labels)) != len(labels):
        raise Refused("'labels' names the same label twice")
    for what in ("title", "body", "comment"):
        private = looks_private(data[what]) or more_private(data[what])
        if private:
            raise Refused("THE %s HOLDS SOMETHING SHAPED LIKE A SECRET (%s). It would be published on GitHub. Take it out" % (what.upper(), private[0]))
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    OWNER[0] = data["repository"].split("/", 1)[0]
    mark = ISSUE_MARK % data["key"]
    return {"name": name[:-5], "repository": data["repository"], "key": data["key"], "title": data["title"], "labels": list(labels),
            "issue_text": (data["body"] + "\n\n" + mark) if data["body"] else mark, "comment_text": data["comment"] + "\n\n" + COMMENT_MARK % data["key"],
            "source": name, "source_sha": sha}


def key_file(state, request):
    return os.path.join(state, "keys", "%s-%s.json" % (sha_of(request["repository"].lower())[:12], request["key"]))


def read_key_record(state, request):
    """What this state folder remembers of a key: a hint, never the truth. None if it remembers nothing."""
    try:
        with open(key_file(state, request), encoding="utf-8") as f:
            record = json.load(f)
        if not isinstance(record, dict) or record.get("key") != request["key"] or record.get("status") not in ("issue made", "not known", "complete") \
                or not (record.get("issue") is None or a_whole_number(record["issue"])) or not isinstance(record.get("runs"), list) or record.get("pending") not in (None,) + STEPS:
            raise ValueError
        return record
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        raise Refused("this state folder's record of the key %s cannot be read. It is the only memory of an issue whose mark was removed, or of a write with no answer. "
                      "Nothing is offered: look at the repository by hand" % request["key"])


def save_key_record(state, request, status, issue, code, pending=None):
    """`pending` names a step whose write is about to be sent, or was sent and has not been seen on GitHub since. It is
    written BEFORE the request leaves, so that a run killed in that moment still leaves word that a write may have happened."""
    record = None
    try:
        record = read_key_record(state, request)
    except Refused:
        pass
    record = record or {"key": request["key"], "issue": None, "status": status, "runs": [], "pending": None}
    record.update(status=status or record["status"], issue=issue if issue is not None else record["issue"], pending=pending)
    if code not in record["runs"]:
        record["runs"].append(code)
    save_json(key_file(state, request), record)
    return record


def clear_key_record(state, request, code):
    """After GitHub plainly refused the request to make the issue, and none was found: nothing is pending, and nothing is remembered that was not there before."""
    try:
        record = read_key_record(state, request)
    except Refused:
        return
    if record and record["issue"] is None:
        try:
            os.remove(key_file(state, request))
        except OSError:
            pass
    elif record:
        save_key_record(state, request, record["status"], record["issue"], code)


def text_of(value):
    """Text as GitHub returned it, with its line ends made plain. GitHub gives null for an empty text."""
    return (value or "").replace("\r\n", "\n").replace("\r", "\n") if isinstance(value, (str, type(None))) else None


def read_repo(conn, name):
    status, body = conn.get("/repos/%s" % name)
    if status == 401:
        raise Refused("GitHub rejected the token (401). Check GITHUB_TOKEN. A token also stops working when it expires")
    if status in (403, 404):
        raise Refused("GitHub answered %d for the repository. It does not exist, or this token may not see it" % status)
    may = body.get("permissions") if status == 200 and isinstance(body, dict) else None
    if not (isinstance(may, dict) and isinstance(body.get("full_name"), str) and body["full_name"].lower() == name.lower() and isinstance(body.get("private"), bool)
            and isinstance(body.get("archived"), bool) and a_whole_number(body.get("id")) and isinstance(body.get("has_issues"), bool)):
        raise Refused("GitHub's answer for the repository could not be used (status %d): it does not give its visibility, whether it has issues, and what this account may do there. Nothing is assumed" % status)
    return {"name": body["full_name"], "id": body["id"], "visibility": "private" if body["private"] else "public", "archived": body["archived"] or body.get("disabled") is True,
            "has_issues": body["has_issues"], "may": sorted(key for key in ("admin", "maintain", "push", "triage", "pull") if may.get(key) is True)}


def read_everything(conn, repository):
    """Every issue and pull request of the repository, open and closed, as GitHub lists them. Refused if the list is not whole."""
    found = []
    for raw in read_pages(conn, "/repos/%s/issues" % repository, "the repository's issues", {"state": "all"}):
        author = raw.get("user") if isinstance(raw.get("user"), dict) else {}
        body = text_of(raw.get("body"))
        if not (a_whole_number(raw.get("number")) and a_whole_number(raw.get("id")) and raw.get("state") in ("open", "closed") and isinstance(raw.get("title"), str) and body is not None
                and a_whole_number(author.get("id")) and isinstance(raw.get("labels"), list) and a_whole_number(raw.get("comments"))):
            raise Refused("GitHub's list of the repository's issues holds one that could not be read, so nothing is assumed about the list")
        found.append({"number": raw["number"], "id": raw["id"], "state": raw["state"], "title": raw["title"], "body": body, "by": author["id"], "pull": "pull_request" in raw,
                      "labels": sorted(row.get("name") if isinstance(row, dict) else row for row in raw["labels"]), "comments": raw["comments"]})
    if len(set(row["number"] for row in found)) != len(found):
        raise Refused("GitHub's list of the repository's issues gives one number twice: the list changed while it was read. Preview again")
    return sorted(found, key=lambda row: row["number"])


def read_one(conn, repository, number):
    status, raw = conn.get("/repos/%s/issues/%d" % (repository, number))
    if status in (404, 410):
        return None
    author = raw.get("user") if status == 200 and isinstance(raw, dict) and isinstance(raw.get("user"), dict) else {}
    body = text_of(raw.get("body")) if isinstance(raw, dict) else None
    if not (status == 200 and raw.get("number") == number and a_whole_number(raw.get("id")) and raw.get("state") in ("open", "closed") and isinstance(raw.get("title"), str) and body is not None
            and a_whole_number(author.get("id")) and isinstance(raw.get("labels"), list)):
        raise Refused("GitHub's answer for issue %d could not be used (status %s). Nothing is assumed" % (number, status))
    return {"number": number, "id": raw["id"], "state": raw["state"], "title": raw["title"], "body": body, "by": author["id"], "pull": "pull_request" in raw,
            "labels": sorted(row.get("name") if isinstance(row, dict) else row for row in raw["labels"])}


def read_marked_comments(conn, repository, number, key):
    """The comments on an issue that carry the key's mark: (id, whose, text)."""
    found = []
    for raw in read_pages(conn, "/repos/%s/issues/%d/comments" % (repository, number), "the issue's comments"):
        writer = raw.get("user") if isinstance(raw.get("user"), dict) else {}
        body = text_of(raw.get("body"))
        if not (a_whole_number(raw.get("id")) and body is not None and a_whole_number(writer.get("id"))):
            raise Refused("a comment on the issue could not be read, so nothing is assumed about its comments")
        if COMMENT_MARK % key in body:
            found.append({"id": raw["id"], "by": writer["id"], "text": body})
    return found


def carries(issue, key):
    return ISSUE_MARK % key in issue["body"]


def survey(conn, request, allowlist_path, state):
    """What is there now, and so what is left to do. Reads only. Returns (proposal, read). Raises Refused where it cannot tell."""
    allowed, allow_text = load_allowlist(allowlist_path)
    if request["repository"].lower() not in allowed:
        raise Refused("the repository %s is not on the sandbox allowlist (%s). This workflow writes only to a repository listed there" % (masked(request["repository"]), os.path.basename(allowlist_path)))
    memory = read_key_record(state, request)
    me = read_me(conn)
    repo = read_repo(conn, request["repository"])
    if repo["archived"] or not repo["has_issues"]:
        raise Refused("the repository is archived, or has no issues: nothing can be written to it")
    key, everything = request["key"], read_everything(conn, request["repository"])
    known = sorted(row["name"] for row in read_pages(conn, "/repos/%s/labels" % request["repository"], "the repository's labels") if isinstance(row.get("name"), str))
    absent = [row for row in request["labels"] if row not in known]
    if absent:
        near = [row for row in absent if row.lower() in [name.lower() for name in known]]
        raise Refused("THE LABEL%s %s %s NOT IN THE REPOSITORY%s. This workflow never makes a label: make it by hand, or take it out of the request"
                      % ("" if len(absent) == 1 else "S", ", ".join(json.dumps(row) for row in absent), "IS" if len(absent) == 1 else "ARE",
                         ". (A label is there in other capitals: write it exactly as the repository does)" if near else ""))
    writer = any(word in repo["may"] for word in ("admin", "maintain", "push", "triage"))
    if request["labels"] and not writer:
        raise Refused("this account may not put labels on an issue in this repository (its rights there: %s). Putting on a label needs the right to triage or to write" % (", ".join(repo["may"]) or "none"))
    with_key = [row for row in everything if carries(row, key)]
    if len(with_key) > 1:
        raise Refused("%d ISSUES CARRY THE KEY %s: numbers %s. A key means one write, so something made it twice. This workflow does not choose between them, and makes no other. "
                      "A person takes the mark off all but one, by hand" % (len(with_key), key, ", ".join("#%d" % row["number"] for row in with_key)))
    found = with_key[0] if with_key else None
    remembered = memory["issue"] if memory else None
    if found is None and remembered is not None:
        there = read_one(conn, request["repository"], remembered)
        if there and carries(there, key):
            raise Refused("GITHUB'S ANSWERS DO NOT AGREE: issue #%d carries the key %s when it is read alone, and the list of the repository's issues, read a moment before, does not show it. "
                          "The list is behind, as it can be just after an issue is made. Nothing is offered while that is so: wait a minute and preview again" % (remembered, key))
        raise Refused("THIS STATE FOLDER REMEMBERS THAT THE KEY %s BECAME ISSUE #%d, AND %s. No second issue is made. %s" % (
            key, remembered, "THAT ISSUE NO LONGER CARRIES THE MARK" if there else "THAT ISSUE IS NOT THERE NOW",
            "Its text was edited and the mark was taken off. Put the last line back by hand (%s), or use another key for a new issue" % (ISSUE_MARK % key) if there
            else "It was deleted, or moved to another repository. If a new issue is wanted, use another key"))
    if found is not None and remembered is not None and remembered != found["number"]:
        raise Refused("THE KEY %s IS ON ISSUE #%d, AND THIS STATE FOLDER REMEMBERS IT AS ISSUE #%d. One of the two is wrong, and this workflow does not choose" % (key, found["number"], remembered))
    if found is None:
        twins = [row for row in everything if row["state"] == "open" and not row["pull"] and row["title"] == request["title"] and "<!-- gtq-write-key: " not in row["body"]]      # one with another key is another write
        if twins:
            raise Refused("AN OPEN ISSUE WITH THIS TITLE AND NO KEY IS ALREADY THERE: %s. It may be an earlier attempt at this write, or someone else's issue. This workflow cannot tell, so it makes no other. "
                          "If it is this write, put the mark on it by hand as its last line (%s). If it is not, change the title or close that one" % (", ".join("#%d" % row["number"] for row in twins), ISSUE_MARK % key))
        steps = {"issue": "to do", "labels": sorted(request["labels"]), "comment": "to do"}
        issue, marked = None, []
    else:
        if found["pull"]:
            raise Refused("THE KEY %s IS ON #%d, WHICH IS A PULL REQUEST. This workflow writes to issues it made, and it did not make that" % (key, found["number"]))
        if found["by"] != me["id"]:
            raise Refused("THE KEY %s IS ON ISSUE #%d, WHICH THIS ACCOUNT DID NOT OPEN. Anyone can type a mark into an issue. This workflow adds to an issue only if this account made it" % (key, found["number"]))
        if found["state"] != "open":
            raise Refused("THE KEY %s IS ON ISSUE #%d, WHICH IS CLOSED. Somebody closed it since it was made. This workflow does not write to a closed issue, and makes no other" % (key, found["number"]))
        differs = [what for what, same in (("title", found["title"] == request["title"]), ("text", plain(found["body"]) == plain(request["issue_text"]))) if not same]
        if differs:
            raise Refused("THE KEY %s IS ON ISSUE #%d, AND ITS %s NOT WHAT THE REQUEST ASKS. The issue was edited after it was made, or the request was changed. The key was found, so no second issue is made. "
                          "The issue is not written over either. A person makes the two agree, and previews again%s" % (key, found["number"], " AND ITS ".join(differs).upper() + (" IS" if len(differs) == 1 else " ARE"),
                                                                                                                      ". In the text, %s. Spaces at the ends of lines, and blank lines, are not counted" % first_difference(found["body"], request["issue_text"])
                                                                                                                      if "text" in differs else ""))
        marked = read_marked_comments(conn, request["repository"], found["number"], key)
        mine = [row for row in marked if row["by"] == me["id"]]
        if len(mine) > 1:
            raise Refused("%d COMMENTS ON ISSUE #%d CARRY THE KEY: ids %s. The comment was posted more than once. This workflow does not choose between them, and posts no other" % (
                len(mine), found["number"], ", ".join(str(row["id"]) for row in mine)))
        steps = {"issue": "there", "labels": sorted(row for row in request["labels"] if row not in found["labels"]), "comment": "there" if mine else "to do"}
        issue = {"number": found["number"], "id": found["id"], "labels": found["labels"], "comment": mine[0]["id"] if mine else None, "comment_as_asked": bool(mine) and plain(mine[0]["text"]) == plain(request["comment_text"])}
    snapshot = sha_of(canonical([[row["number"], row["state"], sha_of(row["title"])[:12], sha_of(row["body"])[:12], row["labels"], row["comments"]] for row in everything] + [known]))[:16]
    proposal = {"repository": {"name": repo["name"], "id": repo["id"], "visibility": repo["visibility"]}, "account": me["id"], "key": key, "request": request["name"], "source": request["source"],
                "source_sha": request["source_sha"], "allowlist": allow_text, "title": request["title"], "issue_text": request["issue_text"], "comment_text": request["comment_text"], "labels": sorted(request["labels"]),
                "steps": steps, "issue": issue, "remembered": memory["status"] if memory else None, "pending": memory["pending"] if memory else None, "may": repo["may"], "snapshot": snapshot}
    return proposal, {"everything": everything, "found": found, "others_marked": [row for row in marked if row["by"] != me["id"]], "repo": repo}


def to_do(steps):
    return [name for name in STEPS if (steps[name] == "to do" if name != "labels" else bool(steps[name]))]


def head(proposal):
    repo = proposal["repository"]
    say("Repository:   %s (repository id %d, %s). On the sandbox allowlist: yes." % (repo["name"], repo["id"], repo["visibility"]),
        "Repository:   %s (its id at GitHub is shown on screen and not saved; %s). On the sandbox allowlist: yes." % (masked(repo["name"]), repo["visibility"]))
    say("              The allowlist is %s." % proposal["allowlist"], "              The allowlist is %s." % unsummed(proposal["allowlist"]))
    say("Key:          %s" % proposal["key"])


def quoted_block(text):
    for row in text.split("\n"):
        say("       | %s" % row)


def show_steps(proposal):
    steps, issue = proposal["steps"], proposal["issue"]
    say("THE THREE STEPS of this write, and what GitHub shows of each now:")
    if steps["issue"] == "there":
        say("  1. THE ISSUE      ALREADY THERE: issue #%d (issue id %d) carries the key, this account opened it, and its title and text are what the request asks. It is not made again." % (issue["number"], issue["id"]))
    else:
        say("  1. THE ISSUE      TO DO. A NEW ISSUE would be made, which anyone who can see the repository can read. Its title, exactly:")
        quoted_block(proposal["title"])
        say("     Its text, exactly. The last line is the key's mark, which does not show on the page:")
        quoted_block(proposal["issue_text"])
    wanted, missing = proposal["labels"], steps["labels"]
    if not wanted:
        say("  2. THE LABELS     NONE ASKED FOR. Nothing would be sent.")
    elif not missing:
        say("  2. THE LABELS     ALREADY THERE: %s. Nothing would be sent." % ", ".join(json.dumps(row) for row in wanted))
    else:
        say("  2. THE LABELS     TO DO: %s would be put on the issue%s. Each is a label the repository already has." % (
            ", ".join(json.dumps(row) for row in missing), "" if len(missing) == len(wanted) else ". Already on it, and not sent: %s" % ", ".join(json.dumps(row) for row in wanted if row not in missing)))
    if steps["comment"] == "there":
        say("  3. THE COMMENT    ALREADY THERE: comment id %d carries the key, and this account posted it%s. It is not posted again." % (
            issue["comment"], "" if issue["comment_as_asked"] else ". ITS TEXT IS NOT WHAT THE REQUEST ASKS: it was edited, and it is left as it is"))
    else:
        say("  3. THE COMMENT    TO DO. ONE COMMENT would be posted on the issue. Its text, exactly, with its mark as the last line:")
        quoted_block(proposal["comment_text"])
    say("  Not changed: any other issue, any label already on the issue, the issue's state, assignees and milestone. GitHub tells the people watching the repository.")


def cmd_preview(args, conn):
    request = read_request(args.request)
    proposal, read = survey(conn, request, args.allowlist, args.state)
    again, _ = survey(conn, request, args.allowlist, args.state)
    if canonical(again) != canonical(proposal):
        raise Refused("THE REPOSITORY CHANGED WHILE THE PREVIEW WAS BEING MADE: two readings, one after the other, do not agree. Someone else is writing to it. Preview again")
    left = to_do(proposal["steps"])
    record_only = not left and proposal["remembered"] in ("issue made", "not known")      # every step is there, and this state folder never read the whole write back
    made_at = stamp(now_utc())
    fingerprint = fingerprint_of(proposal, made_at)
    record = os.path.join(args.state, "previews", fingerprint[:12] + ".json")
    if (left or record_only) and os.path.exists(record):
        raise Refused("a preview of exactly this was made in this same second. Wait a second and preview again")
    say("PREVIEW. Nothing has been written." if left or record_only else "NOTHING TO DO. Nothing has been written.")
    say("")
    head(proposal)
    say("Request:      %s, sha256 %s." % (request["source"], request["source_sha"][:16]), "Request:      %s, sha256 [shown on screen and not saved: the file holds the owner's name]." % request["source"])
    say("")
    pending = proposal["pending"]
    if pending == "issue" and proposal["steps"]["issue"] == "to do":
        say("AN EARLIER RUN SENT THE REQUEST TO MAKE THIS ISSUE, AND IT IS NOT KNOWN WHAT BECAME OF IT: no answer came, or the run was stopped at that moment.")
        say("  THE WHOLE LIST OF ISSUES, READ JUST NOW, SHOWS NONE WITH THIS KEY. It is offered again below.")
        say("  IF THAT EARLIER REQUEST DID GO THROUGH AND IS ONLY SLOW TO APPEAR, CONFIRMING THIS WOULD MAKE A SECOND ISSUE.")
        say("  Look at the repository's issues in a browser first. If in doubt, wait and preview again.")
        say("")
    elif pending == "comment" and proposal["steps"]["comment"] == "to do":
        say("AN EARLIER RUN SENT THE COMMENT, AND IT IS NOT KNOWN WHAT BECAME OF IT: no answer came, or the run was stopped at that moment.")
        say("  THE ISSUE'S COMMENTS, READ JUST NOW, SHOW NONE WITH THIS KEY. It is offered again below.")
        say("  IF THAT EARLIER COMMENT DID GO THROUGH AND IS ONLY SLOW TO APPEAR, CONFIRMING THIS WOULD POST A SECOND COMMENT.")
        say("  Look at the issue in a browser first. If in doubt, wait and preview again.")
        say("")
    elif pending == "labels" and proposal["steps"]["labels"]:
        say("An earlier run sent the labels, and it is not known what became of them. They are offered again below. Putting a label on twice does no harm: it is on the issue once.")
        say("")
    show_steps(proposal)
    say("")
    if record_only:
        say("EVERY STEP IS ALREADY THERE, AND THIS STATE FOLDER HAS NO RECORD THAT THE WHOLE WRITE WAS READ BACK: an earlier run stopped before its last read, or its last read did not agree.")
        say("  CONFIRMING THIS PREVIEW SENDS NOTHING. It reads everything back, and if it is all as asked it writes the result record.")
        say("")
    elif not left:
        say("EVERY STEP IS ALREADY THERE. The write with this key is complete. Nothing is offered, and nothing would be sent.")
        say("")
    say("How the steps were found: by reading the repository's whole list of issues, %d of them, open and closed, for the key's mark, and then that issue and its comments. Not by GitHub's search." % len(read["everything"])
        if read["found"] else "How the steps were found: by reading the repository's whole list of issues, %d of them, open and closed, for the key's mark. None carries it. Not by GitHub's search." % len(read["everything"]))
    say("Permission check, asked of GitHub: this account's rights in the repository: %s. To open an issue it must be able to see the repository; to put on a label it must be able to triage or write." % (", ".join(proposal["may"]) or "none"))
    say("Duplicate check, made against the repository as GitHub returned it for this preview:")
    say("  Issues that carry this key: %s." % ("one, #%d" % read["found"]["number"] if read["found"] else "none"))
    say("  Open issues with this title and no key: none. (One would have stopped this preview.)")
    say("  What this state folder remembers of the key: %s%s." % ({None: "nothing", "issue made": "the issue was made", "not known": "THE REQUEST TO MAKE THE ISSUE WAS SENT, AND IT IS NOT KNOWN WHAT BECAME OF IT",
                                                                    "complete": "the write was completed"}[proposal["remembered"]],
                                                                   "; and THE %s WAS SENT, AND IT IS NOT KNOWN WHAT BECAME OF IT" % {"labels": "REQUEST FOR THE LABELS", "comment": "COMMENT"}[pending] if pending in ("labels", "comment") else ""))
    if read["others_marked"]:
        say("  A comment by another account carries the key's mark (%s). It is not counted: only this account's comment is this write's." % ", ".join("comment id %d" % row["id"] for row in read["others_marked"]))
    say("Where GitHub cannot check: it has no 'create only if it is not there'. Another run, with another state folder, could make the same key between this list and the write.")
    say("  The confirmation lists the issues again just before it writes. A list can also be a moment behind a write: that is why a lost answer ends as \"not known\".")
    say("")
    say("Snapshot of the repository, as GitHub returned it, before the preview: %s" % proposal["snapshot"])
    say("Snapshot of the repository, as GitHub returned it, after the preview:  %s" % again["snapshot"])
    say("The two are the same: a preview whose two reads differ is refused, and not shown. A snapshot is of every issue and pull request (its number, state, title, text,")
    say("  labels and how many comments it has) and of the repository's labels.")
    requests_line(conn)
    if not left and not record_only:
        return 0
    save_json(record, {"fingerprint": fingerprint, "made_at": made_at, "proposal": proposal, "state": "open"})
    say("")
    say("Fingerprint of this preview: %s" % fingerprint[:12])
    say("Made:    %s" % made_at)
    say("Expires: %s (%d minutes after it was made)" % (stamp(parse(made_at) + datetime.timedelta(minutes=LIMIT_MINUTES)), LIMIT_MINUTES))
    say("")
    say("Nothing has been written. To %s, a person who has read this preview confirms it by its fingerprint." % ("do the steps marked TO DO" if left else "have everything read back and the result record written, with nothing sent"))
    say("The fingerprint is a checksum, not a secret: that a person read this is a rule for whoever runs the tool, and is not checked by it.")
    return 0


def good_record(proposal):
    try:
        return (isinstance(proposal["repository"]["name"], str) and REPOSITORY.fullmatch(proposal["repository"]["name"]) is not None and a_whole_number(proposal["account"])
                and KEY.fullmatch(proposal["key"]) is not None and set(proposal["steps"]) == set(STEPS) and proposal["steps"]["issue"] in ("to do", "there") and proposal["steps"]["comment"] in ("to do", "there")
                and isinstance(proposal["steps"]["labels"], list) and (proposal["issue"] is None) == (proposal["steps"]["issue"] == "to do")
                and write_shape("POST", "/repos/%s/issues" % proposal["repository"]["name"], {"title": proposal["title"], "body": proposal["issue_text"]}))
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
    if before["source_sha"] != now["source_sha"] or before["source"] != now["source"]:
        return ["the request is not the file the preview showed"]
    if before["allowlist"] != now["allowlist"]:
        return ["the allowlist file is not the one the preview used"]
    said = []
    if before["repository"] != now["repository"] or before["account"] != now["account"]:
        said.append("the repository or the account is not the one the preview found")
    if before["steps"] != now["steps"] or before["issue"] != now["issue"]:
        said.append("THE STEPS ARE NOT AS THE PREVIEW SHOWED. Then: %s. Now: %s. Something was written to the repository since the preview, by another run or by hand" % (steps_words(before), steps_words(now)))
    if (before["remembered"], before["pending"]) != (now["remembered"], now["pending"]):
        said.append("THIS STATE FOLDER'S RECORD OF THE KEY HAS CHANGED SINCE THE PREVIEW: another run wrote for this key, or sent a write whose outcome is not known. This preview did not show that")
    if not said and before["snapshot"] != now["snapshot"]:
        said.append("THE REPOSITORY HAS CHANGED SINCE THE PREVIEW: an issue was made, edited, labelled or commented on, or a label was changed. It may be this write, made elsewhere. Read it")
    if not said and canonical(before) != canonical(now):
        said.append("what the preview showed is no longer what a preview would show")
    return said


def steps_words(proposal):
    steps = proposal["steps"]
    return "issue %s, labels to add %s, comment %s" % (steps["issue"] if steps["issue"] == "to do" else "#%d there" % proposal["issue"]["number"], ", ".join(steps["labels"]) or "none", steps["comment"])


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
    claim = claim_request(args.state, os.path.basename(key_file(args.state, request))[:-5])      # one run at a time for a key in a repository, whatever the request file is called
    try:
        return confirm_claimed(args, conn, request, code, name, claim)
    finally:
        release(claim)


def recent_runs(state, now):
    """How many confirmations from this state folder sent the request to MAKE AN ISSUE in the last BURST_MINUTES, by its own
    records. Finishing an issue that is already there is not counted: resuming one write is not making many."""
    folder, count = os.path.join(state, "runs"), 0
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return 0
    for name in names:
        if not name.endswith(".json"):          # a file left half written by a run that was killed
            continue
        try:
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                record = json.load(f)
            when = parse(record["confirmed_at"]) if record.get("asked_for_an_issue") else None
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            when = now
        if when is not None and datetime.timedelta(0) <= now - when <= datetime.timedelta(minutes=BURST_MINUTES):
            count += 1
    return count


def already_written(args, conn, request, code):
    try:
        with open(os.path.join(args.state, "runs", code + ".json"), encoding="utf-8") as f:
            result = json.load(f)
        if result.get("status") != "complete" or not a_whole_number(result["issue"]["number"]):
            raise ValueError
    except (OSError, ValueError, KeyError, TypeError):
        raise Refused("the preview %s is marked as written, and this state folder's record of that run cannot be read. Nothing is sent. Preview again: it reads the repository" % code)
    say("ALREADY WRITTEN. Nothing is sent by this run.")
    say("")
    say("The preview %s was confirmed by %s and finished at %s. A fingerprint is written once." % (code, json.dumps(shown_status(result["confirmed_by"])), shown_status(result["finished_at"])))
    proposal, read = survey(conn, request, args.allowlist, args.state)
    left = to_do(proposal["steps"])
    say("Read from GitHub now: issue #%d carries the key %s. Steps still to do: %s." % (proposal["issue"]["number"], request["key"], ", ".join(left) or "none") if proposal["issue"]
        else "Read from GitHub now: NO ISSUE CARRIES THE KEY %s." % request["key"])
    say("")
    requests_line(conn)
    say("")
    say("NOTHING WAS SENT: no duplicate, repeated or conflicting change was made. %s" % ("The write is still complete." if proposal["issue"] and not left else "THE WRITE IS NO LONGER COMPLETE: see above. Preview again."))
    return 0 if proposal["issue"] and not left else 1


def settle(look, done, what):
    """After a write with no usable answer: read up to READ_AGAIN + 1 times, with a pause between, for the step's result. The write is never sent again."""
    for attempt in range(READ_AGAIN + 1):
        seen = look()
        if done(seen):
            say("     Read %d time%s afterwards: %s IS THERE. The write went through, and is not sent again." % (attempt + 1, "" if attempt == 0 else "s", what))
            return seen
        if attempt < READ_AGAIN:
            pause()
    say("     Read %d times over %d seconds afterwards: %s is not there." % (READ_AGAIN + 1, READ_AGAIN * PAUSE_SECONDS, what))
    return None


def send(conn, path, body):
    """One write. Returns (status, answer), or (None, None) if no answer came. It is sent once."""
    try:
        return conn.write("POST", path, body)
    except (OSError, TimeoutError):
        return None, None


def confirm_claimed(args, conn, request, code, name, claim):
    preview_file, saved, made, status = read_preview_record(args.state, code)      # read AFTER the claim
    before = saved["proposal"]
    if before.get("request") != request["name"]:
        raise Refused("the preview %s was made for another request file. Make a new preview and read it" % code)
    if (before["source"], before["source_sha"]) != (request["source"], request["source_sha"]):
        raise Refused("the change is not the one that was previewed: the request is not the file the preview showed. Make a new preview and read it")
    if status == "written":
        return already_written(args, conn, request, code)
    if status != "open":
        raise Refused("the preview %s has been used (recorded as '%s'). A fingerprint is used once. Preview again: it reads the repository and shows what is left to do" % (code, shown_status(status)))
    confirmed = now_utc()
    now = confirmed + datetime.timedelta(minutes=args.pretend_minutes_later or 0)
    if args.pretend_minutes_later:
        say("TEST CLOCK: pretending it is %d minutes later than it is." % args.pretend_minutes_later)
    age = now - made
    if age < datetime.timedelta(0):
        raise Refused("the preview %s is dated later than the clock says it is now" % code)
    if age > datetime.timedelta(minutes=LIMIT_MINUTES):
        raise Refused("this preview is too old. It was made %d minutes ago and the limit is %d. Make a new preview and read it" % (age.total_seconds() // 60, LIMIT_MINUTES))
    burst = recent_runs(args.state, confirmed)
    if burst >= BURST and before["steps"]["issue"] == "to do":
        raise Refused("THIS WOULD BE ISSUE NUMBER %d ASKED FOR FROM THIS STATE FOLDER IN %d MINUTES, and the limit is %d. Making many issues is a decision for a person, not a loop. "
                      "If each was looked at by a person, wait and confirm a new preview; if not, stop here" % (burst + 1, BURST_MINUTES, BURST))
    try:
        proposal, read = survey(conn, request, args.allowlist, args.state)
    except Refused as gone:
        raise Refused("worked out again against GitHub, the request can no longer be made as previewed: %s. Make a new preview and read it" % gone)
    differs = differences(before, proposal)
    if differs:
        raise Refused("the change is not the one that was previewed: %s. NOTHING WAS SENT. Make a new preview and read it" % "; ".join(differs))
    repository, key, me = proposal["repository"]["name"], request["key"], proposal["account"]
    steps = proposal["steps"]
    say("CONFIRMATION for preview %s, given by: %s (the name given with the confirmation)." % (code, name))
    say("")
    head(proposal)
    say("")
    say("Checked in this run, before writing. The run stops at the first check that fails, so each line below was passed:")
    say("  the preview is %d minutes old, and the limit is %d: ok" % (age.total_seconds() // 60, LIMIT_MINUTES))
    say("  what the saved preview holds still matches its fingerprint, and it is marked as not used: ok")
    say("  issues asked for from this state folder in the last %d minutes, by its own records: %d, and the limit is %d%s: ok" % (BURST_MINUTES, burst, BURST, "" if steps["issue"] == "to do" else ". This run asks for none"))
    say("  the request is the file the preview showed, and the repository is on the sandbox allowlist: ok")
    say("  the whole list of issues was read again, for the key: %s, as the preview showed: ok" % ("issue #%d carries it" % proposal["issue"]["number"] if proposal["issue"] else "none carries it"))
    say("  the steps to do are the ones the preview showed (%s), and the repository's snapshot is the preview's: ok" % (", ".join(to_do(steps)) or "none: only the read-back and the record"))
    say("")
    if not holds(claim):
        raise Refused("this run's claim on the request was taken by another run. Nothing was sent")
    result = {"fingerprint": saved["fingerprint"], "key": key, "repository": proposal["repository"], "source": request["source"], "confirmed_by": name, "confirmed_at": stamp(confirmed),
              "preview_made_at": saved["made_at"], "status": "confirming", "sent": False, "issue": {"number": proposal["issue"]["number"], "id": proposal["issue"]["id"]} if proposal["issue"] else None,
              "steps": {}, "finished_at": None, "labels": proposal["labels"], "asked_for_an_issue": False}
    run_file = os.path.join(args.state, "runs", code + ".json")
    saved["state"] = "writing"
    save_json(preview_file, saved)
    save_json(run_file, result)            # written down BEFORE the first request goes
    say("Confirmed at %s. The writes below are made by this same run of the command." % stamp(confirmed))
    say("")
    issues_path = "/repos/%s/issues" % repository

    def stop_here(step):
        if args.stop_after == step:
            raise StoppedOnPurpose(step)

    def find_issue():
        mine = [row for row in read_everything(conn, repository) if carries(row, key)]
        if len(mine) > 1:
            raise NeedsLooking("%d issues carry the key now: %s. This run sent the request to make one, once. Nothing more is sent" % (len(mine), ", ".join("#%d" % row["number"] for row in mine)))
        if mine and (mine[0]["by"] != me or mine[0]["pull"]):
            raise NeedsLooking("an issue with the key has appeared, #%d, and this account did not open it. This run sent the request to make one, once, and got no answer. Nothing more is sent" % mine[0]["number"])
        return mine[0] if mine else None

    try:
        # ---- step 1
        if steps["issue"] == "there":
            issue = {"number": proposal["issue"]["number"], "id": proposal["issue"]["id"]}
            result["steps"]["issue"] = "already there before this run"
            say("Step 1 of 3 (the issue): NOT SENT. Issue #%d already carries the key." % issue["number"])
        else:
            result.update(sent=True, asked_for_an_issue=True)
            save_json(run_file, result)
            save_key_record(args.state, request, "not known", None, code, pending="issue")          # BEFORE the request leaves: whatever stops this run now, the next one is told
            answered, answer = send(conn, issues_path, {"title": request["title"], "body": request["issue_text"]})
            if answered == 201 and isinstance(answer, dict) and a_whole_number(answer.get("number")) and a_whole_number(answer.get("id")):
                issue = {"number": answer["number"], "id": answer["id"]}
                say("Step 1 of 3 (the issue): GitHub answered 201. It made issue #%d (issue id %d)." % (issue["number"], issue["id"]))
            else:
                say("Step 1 of 3 (the issue): %s It is not sent again." % ("sent, and NO ANSWER came back." if answered is None else "GitHub answered %d%s." % (answered, "" if answered != 201 else ", and its answer does not say which issue it made")))
                seen = settle(find_issue, lambda row: row is not None, "an issue with the key")
                if seen is None and answered in REFUSALS:
                    result["status"] = "GitHub refused it (%d) and nothing was written" % answered
                    clear_key_record(args.state, request, code)
                    raise NotWritten("GitHub answered %d to the request to make the issue. Read back afterwards, %d times over %d seconds, no issue carries the key. That is taken to mean nothing was written. "
                                     "What GitHub said in refusing is not repeated here" % (answered, READ_AGAIN + 1, READ_AGAIN * PAUSE_SECONDS))
                if seen is None:
                    result["status"] = "not known whether the issue was made"
                    raise Unknown("THE REQUEST TO MAKE THE ISSUE WAS SENT, AND %s. Read %d times over %d seconds afterwards, no issue carries the key. It may still appear. "
                                  "DO NOT RUN THIS AGAIN YET. Look at the repository's issues in a browser for the title. Then preview: it reads the whole list again, and says what it finds"
                                  % ("NO ANSWER CAME" if answered is None else "GITHUB'S ANSWER (%d) DOES NOT SAY WHETHER IT WAS MADE" % answered, READ_AGAIN + 1, READ_AGAIN * PAUSE_SECONDS))
                issue = {"number": seen["number"], "id": seen["id"]}
            result["issue"] = issue
            result["steps"]["issue"] = "made by this run"
            save_key_record(args.state, request, "issue made", issue["number"], code)
            save_json(run_file, result)
            made_now = read_one(conn, repository, issue["number"])
            if not (made_now and carries(made_now, key) and made_now["by"] == me and made_now["title"] == request["title"] and plain(made_now["body"]) == plain(request["issue_text"])):
                raise NeedsLooking("issue #%d was made, and read back it is not what was sent: its title, its text or its mark differs, or it is not this account's. Nothing more is sent" % issue["number"])
            say("     Read back: issue #%d carries the key, and its title and text are what was sent." % issue["number"])
        save_key_record(args.state, request, "issue made", issue["number"], code)          # the hint is kept whichever run found or made the issue
        stop_here("issue")
        issue_path = "%s/%d" % (issues_path, issue["number"])
        # ---- step 2
        now_issue = read_one(conn, repository, issue["number"])
        if not (now_issue and carries(now_issue, key) and now_issue["state"] == "open"):
            raise NeedsLooking("read just before the labels, issue #%d is closed, gone, or no longer carries the key. Nothing more is sent" % issue["number"])
        missing = sorted(row for row in request["labels"] if row not in now_issue["labels"])
        if not request["labels"]:
            result["steps"]["labels"] = "none asked for"
            say("Step 2 of 3 (the labels): NOT SENT. The request asks for none.")
        elif not missing:
            result["steps"]["labels"] = "already there before this run: %s" % ", ".join(request["labels"])
            say("Step 2 of 3 (the labels): NOT SENT. Read just before it, the issue already has %s." % ", ".join(json.dumps(row) for row in sorted(request["labels"])))
        else:
            result["sent"] = True
            save_json(run_file, result)
            save_key_record(args.state, request, "issue made", issue["number"], code, pending="labels")
            answered, _ = send(conn, issue_path + "/labels", {"labels": missing})
            has_all = lambda row: row is not None and all(name in row["labels"] for name in request["labels"])      # noqa: E731
            if answered == 200:
                say("Step 2 of 3 (the labels): GitHub answered 200. Sent: %s." % ", ".join(json.dumps(row) for row in missing))
                if not has_all(read_one(conn, repository, issue["number"])):
                    raise NeedsLooking("GitHub accepted the labels, and read back the issue does not have them all. Preview again: it shows which are missing")
            else:
                say("Step 2 of 3 (the labels): %s It is not sent again." % ("sent, and NO ANSWER came back." if answered is None else "GitHub answered %d." % answered))
                if settle(lambda: read_one(conn, repository, issue["number"]), has_all, "every label asked for") is None:
                    result["status"] = "stopped at the labels"
                    if read_one(conn, repository, issue["number"]) is None:
                        raise NeedsLooking("ISSUE #%d WAS MADE BY THIS WRITE, AND IT IS NOT THERE NOW: it was deleted, or moved. Nothing more is sent, and no other issue is made" % issue["number"])
                    kind = Unknown if answered is None or answered not in REFUSALS else NeedsLooking
                    raise kind("ISSUE #%d IS MADE, AND ITS LABELS ARE NOT ALL ON IT (%s). The comment was not sent. THE ISSUE IS NOT MADE AGAIN: preview the same request, and it offers the labels and the comment alone"
                               % (issue["number"], "no answer came to the request that adds them" if answered is None else "GitHub answered %d to the request that adds them" % answered))
            result["steps"]["labels"] = "added by this run: %s" % ", ".join(missing)
            save_key_record(args.state, request, "issue made", issue["number"], code)
            say("     Read back: the issue has every label asked for.")
        save_json(run_file, result)
        stop_here("labels")
        # ---- step 3
        mine_of = lambda rows: [row for row in rows if row["by"] == me]      # noqa: E731
        there = mine_of(read_marked_comments(conn, repository, issue["number"], key))
        if len(there) > 1:
            raise NeedsLooking("read just before the comment, %d comments on issue #%d carry the key. Nothing more is sent" % (len(there), issue["number"]))
        if there:
            comment_id = there[0]["id"]
            result["steps"]["comment"] = "already there before this run: comment id %d" % comment_id
            say("Step 3 of 3 (the comment): NOT SENT. Read just before it, comment id %d already carries the key." % comment_id)
        else:
            result["sent"] = True
            save_json(run_file, result)
            save_key_record(args.state, request, "issue made", issue["number"], code, pending="comment")
            answered, _ = send(conn, issue_path + "/comments", {"body": request["comment_text"]})
            look = lambda: mine_of(read_marked_comments(conn, repository, issue["number"], key))      # noqa: E731
            if answered == 201:
                say("Step 3 of 3 (the comment): GitHub answered 201.")
                seen = look()
                if len(seen) != 1:
                    raise NeedsLooking("GitHub accepted the comment, and read back %d comments on the issue carry the key, not one. Preview again" % len(seen))
            else:
                say("Step 3 of 3 (the comment): %s It is not sent again." % ("sent, and NO ANSWER came back." if answered is None else "GitHub answered %d." % answered))
                seen = settle(look, lambda rows: len(rows) >= 1, "a comment with the key")
                if seen is None:
                    result["status"] = "stopped at the comment"
                    kind = Unknown if answered is None or answered not in REFUSALS else NeedsLooking
                    raise kind("ISSUE #%d IS MADE AND HAS ITS LABELS, AND ITS COMMENT IS NOT ON IT (%s). NOTHING IS MADE AGAIN: preview the same request, and it offers the comment alone. "
                               "If no answer came, the comment may still appear: the preview looks for it first"
                               % (issue["number"], "no answer came to the request that posts it" if answered is None else "GitHub answered %d to the request that posts it" % answered))
                if len(seen) != 1:
                    raise NeedsLooking("%d comments on issue #%d carry the key. This run sent the comment once. Nothing more is sent" % (len(seen), issue["number"]))
            comment_id = seen[0]["id"]
            save_key_record(args.state, request, "issue made", issue["number"], code)
            result["steps"]["comment"] = "posted by this run: comment id %d" % comment_id
            say("     Read back: one comment on the issue carries the key: comment id %d." % comment_id)
        result["comment_id"] = comment_id
        # ---- everything, read back
        everything = read_everything(conn, repository)
        for _ in range(READ_AGAIN):          # a list can be a moment behind an issue that was just made
            if any(row["number"] == issue["number"] for row in everything):
                break
            pause()
            everything = read_everything(conn, repository)
        with_key = [row for row in everything if carries(row, key)]
        final = read_one(conn, repository, issue["number"])
        comments = mine_of(read_marked_comments(conn, repository, issue["number"], key))
        before_run = set(row["number"] for row in read["everything"])
        new = sorted(row["number"] for row in everything if row["number"] not in before_run)
        new_mine = [row["number"] for row in everything if row["number"] not in before_run and row["by"] == me and row["title"] == request["title"]]
        expected_new = [issue["number"]] if steps["issue"] == "to do" else []
        checks = [("exactly one issue of the repository carries the key: #%s" % ", #".join(str(row["number"]) for row in with_key), len(with_key) == 1 and with_key[0]["number"] == issue["number"]),
                  ("issues in the list now that were not there before this run: %s. Of those, opened by this account with this title: %s. This run made %d"
                   % (", ".join("#%d" % n for n in new) or "none", ", ".join("#%d" % n for n in new_mine) or "none", len(expected_new)), new_mine == expected_new),
                  ("the issue is open, this account's, and its title and text are what the request asks", bool(final) and final["state"] == "open" and final["by"] == me and final["title"] == request["title"] and plain(final["body"]) == plain(request["issue_text"])),
                  ("the issue has every label asked for: %s" % (", ".join(json.dumps(row) for row in sorted(request["labels"])) or "none asked"), bool(final) and all(row in final["labels"] for row in request["labels"])),
                  ("exactly one comment on the issue carries the key, and its text is what the request asks: comment id %s" % ", ".join(str(row["id"]) for row in comments), len(comments) == 1 and plain(comments[0]["text"]) == plain(request["comment_text"]) or
                   (len(comments) == 1 and steps["comment"] == "there"))]
        say("")
        say("Read back from GitHub after the last step:")
        for what, ok in checks:
            say("  %s: %s" % (what, "yes" if ok else "NO"))
        result.update(read_back=[[what, ok] for what, ok in checks], finished_at=stamp(now_utc()))
        if not all(ok for _, ok in checks):
            result["status"] = "written, and NOT READ BACK AS ASKED"
            raise NeedsLooking("the steps were accepted, and the repository does not read back as asked. See the lines marked NO. Someone else may have written to it at the same moment")
        result["status"] = "complete"
    except StoppedOnPurpose as stopped:
        result.update(status="stopped on purpose after the %s" % stopped, finished_at=stamp(now_utc()))
        saved["state"] = "stopped part way"
        save_json(run_file, result)
        save_json(preview_file, saved)
        say("")
        say("STOPPED ON PURPOSE after step %d of 3 (the %s), by --stop-after. THIS IS AN INTERRUPTION MADE FOR THE RECORD, NOT A FAILURE." % (STEPS.index(str(stopped)) + 1, stopped))
        say("  Done and read back: %s. NOT DONE: %s." % (", ".join("the %s" % s for s in STEPS[:STEPS.index(str(stopped)) + 1]), ", ".join("the %s" % s for s in STEPS[STEPS.index(str(stopped)) + 1:])))
        say("  Issue #%d carries the key %s. Preview the same request again: it finds that issue and offers only what is not done." % (result["issue"]["number"], key))
        say("")
        requests_line(conn)
        return 4
    except BaseException:
        if result["status"] == "confirming":
            result["status"] = "sent, and NOT READ BACK" if result["sent"] else "stopped before anything was sent"
        saved["state"] = "stopped part way" if result["sent"] else "open"
        result["finished_at"] = stamp(now_utc())
        try:
            save_json(run_file, result)
            save_json(preview_file, saved)
        except OSError:
            pass
        raise
    saved["state"] = "written"
    save_json(preview_file, saved)
    save_json(run_file, result)
    record = save_key_record(args.state, request, "complete", issue["number"], code)
    say("")
    finish(args, result, record)
    say("")
    requests_line(conn)
    say("")
    say("ALL DONE: issue #%d carries the key %s, has its labels and its one comment, and the repository reads back as asked." % (issue["number"], key))
    return 0


def finish(args, result, record):
    steps = result["steps"]
    shown = ["Repository: %s (repository id %d)" % (result["repository"]["name"], result["repository"]["id"])]
    saved = ["Repository: %s (its id at GitHub is not saved: for a public repository it would lead to the owner's name)" % masked(result["repository"]["name"])]
    rest = ["Issue: number %d (issue id %d)" % (result["issue"]["number"], result["issue"]["id"]),
            "Key: %s, stored as the last line of the issue's text and of the comment" % result["key"],
            "Request: %s" % result["source"],
            "Status: %s" % result["status"],
            "Step 1, the issue: %s. Identifier: issue id %d" % (steps["issue"], result["issue"]["id"]),
            "Step 2, the labels: %s. The read-back value: the issue has %s" % (steps["labels"], ", ".join(json.dumps(row) for row in result["labels"]) or "no label asked for"),
            "Step 3, the comment: %s" % steps["comment"],
            "Identifier of the comment: comment id %d" % result["comment_id"],
            "Finished at: %s" % result["finished_at"],
            "Confirmed by: %s, at %s" % (result["confirmed_by"], result["confirmed_at"]),
            "Account: %s, read from GitHub with the token" % ACCOUNT,
            "Preview: fingerprint %s, made %s" % (result["fingerprint"][:12], result["preview_made_at"]),
            "Every confirmation that sent a write for this key, by this state folder's record, in order: %s" % ", ".join(record["runs"]),
            "Read back from GitHub after the last step: as asked: one issue with the key, its title and text, its labels, and one comment with the key",
            "To reverse: close the issue by hand. GitHub does not let an issue be deleted with a token of this kind"]
    say("RESULT RECORD")
    for one, two in zip(shown + rest, saved + rest):
        say("  " + one, "  " + two)
    if getattr(args, "result", None):
        PENDING["result"] = (args.result, scrub("\n".join(["# Result record: one GitHub issue made in steps", ""] + ["- " + line for line in saved + rest]) + "\n"))
        say("")
        say("The result record is to be saved as Markdown where --result said, once this output has been searched for credentials.")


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
                raise Unknown("A WRITE WAS SENT, AND THE RUN WAS THEN INTERRUPTED. What it wrote was not read back. Preview again: it reads the repository and shows what is there")
            PENDING.clear()
            return refused("the run was interrupted before anything was sent")
        except Exception as failure:  # nothing may hide what was already sent
            if conn.wrote():
                raise NeedsLooking("a write was sent, and the program then failed (%s). Preview again: it reads the repository and shows what is there" % type(failure).__name__)
            PENDING.clear()
            return refused("the program failed before anything was sent (%s)" % type(failure).__name__)
    except Unknown as problem:
        PENDING.clear()
        say("")
        say("IT IS NOT KNOWN WHETHER A WRITE HAPPENED: %s." % problem)
        say("")
        requests_line(conn)
        return 3
    except NeedsLooking as problem:
        PENDING.clear()
        say("")
        say("A PERSON NEEDS TO LOOK: %s." % problem)
        say("Do not confirm again with this fingerprint. Preview again: it reads the repository and shows what is left to do.")
        say("")
        requests_line(conn)
        return 2


def main(argv=None):
    parser = argparse.ArgumentParser(description="Make one GitHub issue with its labels and a comment in steps, so that an interruption is resumed and not repeated.", allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("preview", "confirm"):
        sub = commands.add_parser(command, allow_abbrev=False)
        sub.add_argument("--log", help="also save the output here, with the owner's name left out")
        sub.add_argument("--source", choices=("live", "fake"), required=True)
        sub.add_argument("--state", required=True, help="the folder where previews, runs and the record of each key are kept")
        sub.add_argument("--request", required=True, help="the request file")
        sub.add_argument("--allowlist", required=True, help="the sandbox allowlist")
        if command == "confirm":
            sub.add_argument("--fingerprint")
            sub.add_argument("--confirmed-by")
            sub.add_argument("--result", help="save the result record here, as Markdown")
            sub.add_argument("--stop-after", choices=("issue", "labels"), help="stop on purpose once this step is done and read back")
            sub.add_argument("--pretend-minutes-later", type=whole_number, default=0, metavar="N", help="tests only")
    args = parser.parse_args(argv)
    del LINES[:]
    PENDING.clear()
    writes = args.command == "confirm"       # the one command that is given a way to write, whatever the source
    secrets, conn, fake, fake_path = [], Nothing(), None, None
    try:
        try:
            check_places(args)
        except (OSError, ValueError):
            raise Refused("a place given for a file cannot be used: it names a file that cannot be read, or is not a path. Nothing was asked of GitHub")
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
             % (" A WRITE WAS SENT TO GITHUB in this run. Preview again before doing anything else: it reads the repository." if wrote else ""))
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
