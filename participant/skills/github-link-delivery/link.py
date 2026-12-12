#!/usr/bin/env python3
"""Checks that a GitHub issue leads to what delivered it, and posts that chain on the issue as ONE comment.

    link.py check   --source live|fake --chain CHAIN.json --state DIR
    link.py preview --source live|fake --chain CHAIN.json --allowlist FILE --state DIR
    link.py confirm --source live|fake --chain CHAIN.json --allowlist FILE --state DIR \\
                    --fingerprint CODE --confirmed-by NAME [--result FILE.md]

A CHAIN FILE names one issue, the pull request said to have delivered it, and the evidence file:

    {"repository": "owner/name", "issue": 6, "pull_request": 8, "evidence": "evidence/issue-6-test-output.txt"}

  It may also name "ci_run" (a run's id), "test" (the job's name) and "evidence_sha256". What it does not name is found.

THE CHAIN has five links, each followed from the one before and each read from GitHub:
  1. the pull request   It must be MERGED. That is told three ways, and all must agree: the pull request reads
                        merged; GitHub's own merge check (GET .../pulls/N/merge) answers 204; and its merge commit
                        is on the main branch. It must also mention the issue (#6) in its title or text.
                        A pull request that is CLOSED WITHOUT MERGING, or still open, IS NOT DELIVERY. A closed
                        pull request can still carry a "merge commit" at GitHub: that field alone is never believed.
  2. the commit         The pull request's merge commit. It must exist, and the main branch must hold it.
  3. the CI run         Named, or found: the one run that the commit reaching the branch started (event "push").
                        It must be FOR THAT COMMIT, completed, with the conclusion success. A green run for another
                        commit, such as the pull request's own branch, says nothing about what was merged.
  4. the test result    One job of that run, completed, with the conclusion success.
  5. the evidence file  A file at that path AS IT STOOD AT THAT COMMIT. It is read and hashed (sha256). It is
                        pointed to by its path and its hash. ITS TEXT IS NEVER COPIED into the comment or a log.

check     follows the chain from the chain file (part 1), lists every OTHER pull request that mentions the issue
          with its state, then reads the issue back (part 2): it finds the delivery comment THIS ACCOUNT posted,
          reads each cross-reference OUT OF THE COMMENT'S TEXT, and follows those. A link that does not resolve
          is reported with what it points to. The lines with addresses are compared, not followed. It has no way
          to write.

preview   offers the comment ONLY IF ALL FIVE LINKS RESOLVE. It shows the repository, the exact text, the
          permission check, the duplicate check and what GitHub cannot check, and a snapshot of the repository
          before and after. It writes nothing. It issues a fingerprint of exactly what it showed, good for 15
          minutes. If the comment is already there, by this account, with exactly this text: NOTHING TO DO.

confirm   posts the comment of one preview, named by its fingerprint, and only if at that moment the saved preview
          is unaltered and at most 15 minutes old, the chain file is the file the preview showed, the repository
          is on the sandbox allowlist, and GitHub, read again, gives the same chain and the same text. Then it
          reads everything back.

THE COMMENT ends with a mark that does not show on the page: <!-- gtq-delivery-chain: issue-6-pull-8 -->.
A rerun reads every comment on the issue for that mark. It counts a comment only if THIS ACCOUNT posted it.
  * ANOTHER delivery-chain comment by this account (for another pull request, or with its mark altered): REFUSED.
    One issue carries one delivery comment from this tool.
  * One, with exactly the text the chain gives now: nothing to do.
  * One, with another text (it was edited, or the repository changed): REFUSED. Not written over, no second one.
  * One by ANOTHER ACCOUNT: REFUSED. Anyone can type a mark. A person looks.
  * Two or more: REFUSED.
  * None, and this state folder remembers a comment's id: REFUSED. It was deleted. A person decides.
  * A write was sent and NO ANSWER came: the issue is read up to four times over six seconds. If the comment is
    there, the run carries on. If not, it stops with exit code 3: IT IS NOT KNOWN WHETHER IT WAS POSTED. The
    next preview says so in capitals before it offers the comment again.

WHAT THIS CANNOT DO. GitHub has no "post only if it is not there": another run with another state folder could post
the same comment between the last read and the write. A state folder that was lost cannot know of a comment that
was deleted, or one whose first line and mark were both edited away. Because the comment names pull requests by
number, GITHUB ITSELF shows on each of those pull requests that the issue mentions it: that is not this tool's
write, and it cannot be read back by it. Only #6 or the issue's address IN A PULL REQUEST'S TITLE OR TEXT counts as
referring to the issue: a link made only in GitHub's sidebar, or in a commit message, is not read. A merge that was
later REVERTED still reads as on the branch. Only a CI run started by the commit reaching the main branch is found by
itself: a repository whose tests run only on pull requests has a gap, unless a run for the merge commit is named.
The comment's last lines list the other pull requests that mention the issue, so a new one makes the comment OUT OF
DATE: `check` then ends with exit code 6, the links still resolving, and no second comment is offered. A fine-grained token does not say what it may do, so whether
the token may comment is shown only by the write. The comment states what was true WHEN IT WAS POSTED: a run can be
deleted later, and a branch rewritten. `check` is how that is noticed. A green job shows that the job passed, not
that it tested the fix: what the test covers is for a person to read.
WHAT IS NOT ENFORCED. Anyone who can write in the state folder can make, re-open or re-date a saved preview: the
fingerprint is a checksum, not a secret. That a PERSON read the preview is a rule for whoever runs this. The
confirmer's name is words given to the tool. The allowlist is the file named on the command line.

THE OWNER'S NAME. What this tool SAVES (with --log and --result) gives the repository as [owner]/name and leaves out
its id. The chain file, the allowlist and the state folder hold the owner's name: keep them where Git does not look.

--pretend-minutes-later N (confirm) is for tests: it moves "now" forward. It can only make a preview older.

For a live run the token comes from the environment variable GITHUB_TOKEN. It is not stored. It is sent in a header,
never in an address. The output is searched for it before it is shown or saved. It needs to READ issues, pull
requests, contents and Actions, and to WRITE issues (a comment on an issue is an issue write).

Exit codes: 0 done, whole, or nothing to do; 1 refused, nothing written by this run; 2 a person needs to look;
3 a write was sent and it is not known whether it happened; 5 (check) the chain is not whole, or the comment's
cross-references do not all resolve; 6 (check) every link resolves and the comment is not the text the chain gives now.
The exit code of `check` says nothing about whether a comment is on the issue: before the write it is 0 with none.
"""
import argparse
import base64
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
        """The one write. Returns (GitHub's status, its answer). Raises OSError or TimeoutError if no answer came."""
        if self._write is None:
            raise Refused("this command has no way to write")
        if not write_shape(method, path, body):
            raise Refused("the only write this workflow sends is one delivery-chain comment on an issue")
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
        request.add_header("User-Agent", "github-link-delivery-skill")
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
            raise Refused("the only write this workflow sends is one delivery-chain comment on an issue")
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
        if os.path.getsize(path) > MAX_JSON:    # noqa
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
                raise Refused("there is a claim on this chain that cannot be read, or is dated in the future. If no run is confirming it, remove the file "
                              "%s from the claims folder of the state folder by hand, and preview again" % json.dumps(name))
            if now_utc() - since <= datetime.timedelta(minutes=CLAIM_MINUTES):
                raise Refused("another run is confirming this chain at this moment (its claim was made at %s). If no run is, that "
                              "run was killed: wait until %d minutes after that time, then preview again" % (stamp(since), CLAIM_MINUTES))
            try:
                os.remove(path)
            except OSError:
                pass
    raise Refused("another run took this chain at the same moment")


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
            problem = "it is the chain file, the allowlist, or another file this run saves"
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

KEY_MARK = "<!-- gtq-delivery-chain: %s -->"
ANY_MARK = re.compile(r"<!-- gtq-delivery-chain: issue-[0-9]{1,9}-pull-[0-9]{1,9} -->")
FIRST_LINE = "Delivery chain for this issue. Each line below was read from GitHub before this comment was posted."
SHA = re.compile(r"[0-9a-f]{40}")
SHA256 = re.compile(r"[0-9a-f]{64}")
SAFE_NAME = re.compile(r"(?!.*(?:<!--|-->))[!-_a-~](?:[ -_a-~]{0,78}[!-_a-~])?")       # a workflow's or a job's name, as it may go into a comment: letters, digits, spaces and signs of the plain keyboard, and no backtick. It is shown inside a code span, where GitHub links and mentions nothing
EVIDENCE = re.compile(r"(?!.*\.\.)[A-Za-z0-9_-][A-Za-z0-9._-]*(?:/[A-Za-z0-9_-][A-Za-z0-9._-]*){0,8}")
GITHUB_TIME = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2})T([0-9]{2}:[0-9]{2}:[0-9]{2})Z")
MAX_EVIDENCE = 1024 * 1024
MAX_COMMENT = 3000
GAP_CODE, STALE_CODE = 5, 6
OWN_FILES = {      # how each kind of file this tool saves begins. A file that is there and begins otherwise is not written over
    "log": re.compile(rb"(LINK CHECK\. Reads only\. Nothing has been written\.|PREVIEW\. Nothing has been written\.|NOTHING TO DO\. Nothing has been written\.|CONFIRMATION for preview [0-9a-f]{12}, given by: |"
                      rb"ALREADY WRITTEN\. Nothing is sent by this run\.|TEST CLOCK: pretending it is |\nREFUSED: |\nA PERSON NEEDS TO LOOK: |\nIT IS NOT KNOWN )"),
    "result": re.compile(rb"# Result record: one delivery-chain comment on a GitHub issue\n"),
}
LINKS = ("pull request", "commit", "CI run", "test result", "evidence file")


def scrub(text):
    """What is saved, with the owner's name taken out wherever it stands, inside a longer word too: in an address, in a file's name."""
    if not OWNER[0] or not isinstance(text, str):
        return text
    return re.sub("(?i)" + re.escape(OWNER[0]), "[owner]", text)


def plain(text):
    """Text for comparing: line ends made one kind, and spaces at the ends of lines and blank lines left out."""
    return "\n".join(row.rstrip() for row in (text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n") if row.strip())


class Unknown(NeedsLooking):
    """A write was sent, no answer came, and reading GitHub afterwards did not settle whether it happened."""


def write_shape(method, path, body):
    """Whether a write is the one this workflow sends: one comment on an issue, beginning as a delivery chain begins and ending with a chain's mark."""
    return (method == "POST" and isinstance(path, str) and isinstance(body, dict) and re.fullmatch(ISSUE_PATH + "/comments", path) is not None and set(body) == {"body"}
            and isinstance(body["body"], str) and body["body"].startswith(FIRST_LINE + "\n") and len(body["body"]) <= MAX_COMMENT
            and re.search(r"\n<!-- gtq-delivery-chain: issue-[0-9]{1,9}-pull-[0-9]{1,9} -->\Z", body["body"]) is not None and len(ANY_MARK.findall(body["body"])) == 1)


def positive(value):
    return a_whole_number(value) and 0 < value < 10 ** 12


def read_chain(path):
    """The chain file: which issue, which pull request, and where the evidence file is. The CI run and the test may be named, or are found."""
    name = os.path.basename(path)
    if not name.endswith(".json") or not REF.fullmatch(name[:-5]):
        raise Refused("the chain file's name must be letters, digits, hyphens and underscores, ending .json")
    data = read_json(path, "chain file")
    if isinstance(data, list) or (isinstance(data, dict) and isinstance(data.get("issue"), list)):
        raise Refused("ONE CHAIN FILE IS ONE ISSUE AND ONE COMMENT. This one gives a list. Commenting on many issues is a decision for a person, not a loop")
    needed, may = {"repository", "issue", "pull_request", "evidence"}, {"ci_run", "test", "evidence_sha256"}
    if not isinstance(data, dict) or not needed <= set(data) or not set(data) <= needed | may:
        raise Refused("a chain file holds: repository, issue, pull_request, evidence; and it may hold ci_run, test, evidence_sha256. No other name")
    if not isinstance(data["repository"], str) or not REPOSITORY.fullmatch(data["repository"]):
        raise Refused("'repository' must be written owner/name")
    for what in ("issue", "pull_request") + (("ci_run",) if "ci_run" in data else ()):
        if not positive(data[what]) or (what != "ci_run" and data[what] >= 10 ** 9):
            raise Refused("'%s' must be a whole number, 1 or more" % what)
    if data["issue"] == data["pull_request"]:
        raise Refused("'issue' and 'pull_request' are the same number. An issue and a pull request of one repository never share a number")
    if not isinstance(data["evidence"], str) or len(data["evidence"]) > 200 or not EVIDENCE.fullmatch(data["evidence"]):
        raise Refused("'evidence' is the path of one file in the repository, written with letters, digits, dots, hyphens, underscores and /, and no '..'")
    if "test" in data and (not isinstance(data["test"], str) or not SAFE_NAME.fullmatch(data["test"])):
        raise Refused("'test' is the name of the job that ran the test: 1 to 80 characters of the plain keyboard, with no backtick and no space at either end")
    if "evidence_sha256" in data and (not isinstance(data["evidence_sha256"], str) or not SHA256.fullmatch(data["evidence_sha256"])):
        raise Refused("'evidence_sha256' is 64 characters, each 0 to 9 or a to f")
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    OWNER[0] = data["repository"].split("/", 1)[0]
    return {"name": name[:-5], "source": name, "source_sha": sha, "repository": data["repository"], "issue": data["issue"], "key": "issue-%d-pull-%d" % (data["issue"], data["pull_request"]),
            "want": {"pull_request": data["pull_request"], "evidence": data["evidence"], "ci_run": data.get("ci_run"), "test": data.get("test"), "evidence_sha256": data.get("evidence_sha256")}}


def memory_file(state, chain):
    return os.path.join(state, "keys", "%s-%s.json" % (sha_of(chain["repository"].lower())[:12], chain["key"]))


def read_memory(state, chain):
    """What this state folder remembers of a chain's comment: a hint, never the truth. None if it remembers nothing."""
    try:
        with open(memory_file(state, chain), encoding="utf-8") as f:
            record = json.load(f)
        if not isinstance(record, dict) or record.get("key") != chain["key"] or record.get("status") not in ("sent", "complete") or not isinstance(record.get("runs"), list) \
                or not (record.get("comment") is None or a_whole_number(record["comment"])):
            raise ValueError
        return record
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        raise Refused("this state folder's record of the chain %s cannot be read. It is the only memory of a comment that was sent with no answer, or was deleted since. "
                      "Nothing is offered: look at the issue by hand" % chain["key"])


def save_memory(state, chain, status, comment, code):
    """Written BEFORE the comment leaves, with the status "sent", so that a run killed in that moment still leaves word that a write may have happened."""
    record = None
    try:
        record = read_memory(state, chain)
    except Refused:
        pass
    record = record or {"key": chain["key"], "comment": None, "status": status, "runs": []}
    record.update(status=status, comment=comment if comment is not None else record["comment"])
    if code not in record["runs"]:
        record["runs"].append(code)
    save_json(memory_file(state, chain), record)
    return record


def forget(state, chain):
    """After GitHub plainly refused the comment and none was found: nothing is remembered that was not there before."""
    try:
        record = read_memory(state, chain)
        if record and record["comment"] is None:
            os.remove(memory_file(state, chain))
    except (Refused, OSError):
        pass


def text_of(value):
    """Text as GitHub returned it, with its line ends made plain. GitHub gives null for an empty text."""
    return (value or "").replace("\r\n", "\n").replace("\r", "\n") if isinstance(value, (str, type(None))) else None


def when(value):
    """A time as GitHub writes it, in this tool's way of writing a time. None if it is not one."""
    found = GITHUB_TIME.fullmatch(value) if isinstance(value, str) else None
    return "%s %s UTC" % (found.group(1), found.group(2)) if found else None


def read_repo(conn, name):
    status, body = conn.get("/repos/%s" % name)
    if status == 401:
        raise Refused("GitHub rejected the token (401). Check GITHUB_TOKEN. A token also stops working when it expires")
    if status in (403, 404):
        raise Refused("GitHub answered %d for the repository. It does not exist, or this token may not see it" % status)
    may = body.get("permissions") if status == 200 and isinstance(body, dict) else None
    if not (isinstance(may, dict) and isinstance(body.get("full_name"), str) and body["full_name"].lower() == name.lower() and isinstance(body.get("private"), bool) and isinstance(body.get("archived"), bool)
            and a_whole_number(body.get("id")) and isinstance(body.get("has_issues"), bool) and isinstance(body.get("default_branch"), str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,99}", body["default_branch"])
            and ".." not in body["default_branch"]):
        raise Refused("GitHub's answer for the repository could not be used (status %d): it does not give its visibility, its main branch, whether it has issues, and what this account may do there. Nothing is assumed" % status)
    return {"name": body["full_name"], "id": body["id"], "visibility": "private" if body["private"] else "public", "archived": body["archived"] or body.get("disabled") is True, "branch": body["default_branch"],
            "has_issues": body["has_issues"], "may": sorted(key for key in ("admin", "maintain", "push", "triage", "pull") if may.get(key) is True)}


def read_everything(conn, repository):
    """Every issue and pull request of the repository, open and closed, as GitHub lists them. Refused if the list is not whole."""
    found = []
    for raw in read_pages(conn, "/repos/%s/issues" % repository, "the repository's issues", {"state": "all"}):
        body = text_of(raw.get("body"))
        if not (a_whole_number(raw.get("number")) and raw.get("state") in ("open", "closed") and isinstance(raw.get("title"), str) and body is not None
                and isinstance(raw.get("labels"), list) and a_whole_number(raw.get("comments"))):
            raise Refused("GitHub's list of the repository's issues holds one that could not be read, so nothing is assumed about the list")
        found.append({"number": raw["number"], "state": raw["state"], "title": raw["title"], "body": body, "pull": "pull_request" in raw,
                      "labels": sorted(str(row.get("name") if isinstance(row, dict) else row) for row in raw["labels"]), "comments": raw["comments"]})
    if len(set(row["number"] for row in found)) != len(found):
        raise Refused("GitHub's list of the repository's issues gives one number twice: the list changed while it was read. Try again")
    return sorted(found, key=lambda row: row["number"])


def read_issue(conn, repository, number):
    status, raw = conn.get("/repos/%s/issues/%d" % (repository, number))
    if status in (404, 410):
        return None
    if not (status == 200 and isinstance(raw, dict) and raw.get("number") == number and raw.get("state") in ("open", "closed") and isinstance(raw.get("title"), str)):
        raise Refused("GitHub's answer for issue %d could not be used (status %s). Nothing is assumed" % (number, status))
    return {"number": number, "state": raw["state"], "pull": "pull_request" in raw, "locked": raw.get("locked") is True}


def read_comments(conn, repository, number):
    """Every comment on the issue: id, whose, text, when made."""
    found = []
    for raw in read_pages(conn, "/repos/%s/issues/%d/comments" % (repository, number), "the issue's comments"):
        writer = raw.get("user") if isinstance(raw.get("user"), dict) else {}
        body = text_of(raw.get("body"))
        if not (a_whole_number(raw.get("id")) and body is not None and (raw.get("user") is None or a_whole_number(writer.get("id")))):
            raise Refused("a comment on the issue could not be read, so nothing is assumed about its comments")
        found.append({"id": raw["id"], "by": writer.get("id", 0), "text": body, "made": when(raw.get("created_at"))})          # an account that is gone: nobody's, and so not this account's
    return found


def mentions(text, number, repository=None):
    """Whether a text names an issue: as #6 (and not #60 or a#6), or by the issue's own address in this repository."""
    if re.search(r"(?<![A-Za-z0-9_/#&])#%d(?![0-9])" % number, text or "") is not None:
        return True
    return repository is not None and re.search(r"(?i)https://github\.com/%s/issues/%d(?![0-9])" % (re.escape(repository), number), text or "") is not None


def short(sha):
    return sha[:10]


def follow(conn, repo, issue, want):
    """Follows the chain from a pull request to its commit, CI run, test and evidence file, reading each from GitHub. Returns
    five links, in order. A link that does not resolve is returned with ok False and the reason: it is not an error here."""
    name, branch, number = repo["name"], repo["branch"], want["pull_request"]
    links = []

    def add(ok, points_to, said, **held):
        links.append(dict(held, link=LINKS[len(links)], ok=bool(ok), points_to=points_to, said=said))

    # ---- 1. the pull request, and whether it was MERGED and not only opened
    sha = None
    status, raw = conn.get("/repos/%s/pulls/%d" % (name, number))
    if status in (404, 410):
        add(False, "pull request #%d" % number, "BROKEN LINK. GitHub answers %d: the repository has no pull request with that number. (An issue's number is not a pull request's.)" % status)
    else:
        if not (status == 200 and isinstance(raw, dict) and raw.get("number") == number and raw.get("state") in ("open", "closed") and isinstance(raw.get("merged"), bool)
                and isinstance(raw.get("title"), str) and text_of(raw.get("body")) is not None):
            raise Refused("GitHub's answer for pull request %d could not be used (status %s). Nothing is assumed about it" % (number, status))
        merged_at, closed_at, merge_sha = when(raw.get("merged_at")), when(raw.get("closed_at")), raw.get("merge_commit_sha")
        refers = mentions(raw["title"] + "\n" + text_of(raw["body"]), issue, name)
        said_refers = "It refers to issue #%d." % issue if refers else "IT DOES NOT MENTION #%d: nothing in its title or text ties it to this issue. (Only the title and the text are read, for #%d or the issue's address.)" % (issue, issue)
        base = raw["base"].get("ref") if isinstance(raw.get("base"), dict) and isinstance(raw["base"].get("ref"), str) else None
        into = "" if base in (None, branch) else " THE PULL REQUEST WAS MERGED INTO ANOTHER BRANCH, %s, which is not the main branch." % clean_line(base, 60)
        asked, _ = conn.get("/repos/%s/pulls/%d/merge" % (name, number))          # GitHub's own yes or no: 204 merged, 404 not
        if raw["merged"]:
            agree = asked == 204 and merged_at is not None and isinstance(merge_sha, str) and SHA.fullmatch(merge_sha) is not None
            if agree:
                sha = merge_sha
            add(agree and refers, "pull request #%d" % number,
                ("MERGED at %s. GitHub says so twice: the pull request reads merged, and its merge check answers 204. %s" % (merged_at, said_refers)) if agree else
                "GITHUB'S ANSWERS DO NOT AGREE: the pull request reads merged, and its merge check answers %s, or it gives no time or no commit. Nothing is taken as merged." % asked,
                number=number, state="merged", merged_at=merged_at)
        elif raw["state"] == "closed":
            add(False, "pull request #%d" % number, "CLOSED WITHOUT MERGING%s (its merge check answers %s). NOT DELIVERY: nothing of it reached the branch %s. %s"
                % (" at %s" % closed_at if closed_at else "", asked, branch, said_refers), number=number, state="closed without merging")
        else:
            add(False, "pull request #%d" % number, "OPEN, NOT MERGED (its merge check answers %s). NOT DELIVERY YET. %s" % (asked, said_refers), number=number, state="open")

    # ---- 2. the commit: the pull request's merge commit, which must be on the main branch
    if sha is None:
        into = ""
    if sha is None:
        add(False, "the merge commit of pull request #%d" % number, "NOT FOLLOWED: there is no merged pull request, so there is no merge commit to look for.")
    elif want.get("commit") and want["commit"] != sha:
        add(False, "commit %s" % want["commit"], "BROKEN LINK. The merge commit of pull request #%d is %s, not that one." % (number, sha), sha=want["commit"])
        sha = None
    else:
        status, raw = conn.get("/repos/%s/commits/%s" % (name, sha))
        there = status == 200 and isinstance(raw, dict) and raw.get("sha") == sha
        on_branch = False
        if there:
            status2, cmp = conn.get("/repos/%s/compare/%s...%s" % (name, sha, urllib.parse.quote(branch, safe="")))
            on_branch = status2 == 200 and isinstance(cmp, dict) and cmp.get("status") in ("ahead", "identical") and cmp.get("behind_by") == 0
        add(there and on_branch, "commit %s" % sha, "BROKEN LINK. GitHub answers %s: the repository has no such commit." % status if not there else
            "Found, and it is on the branch %s: comparing the two, the branch holds everything the commit holds." % branch if on_branch else
            "Found, and IT IS NOT ON THE BRANCH %s: the branch does not hold it.%s" % (branch, into or " It was taken out since."), sha=sha, branch=branch)

    # ---- 3. the CI run, which must be FOR THAT COMMIT, finished, and green
    run = None
    if want.get("ci_run"):
        status, raw = conn.get("/repos/%s/actions/runs/%d" % (name, want["ci_run"]))
        if status in (404, 410):
            add(False, "CI run %d" % want["ci_run"], "BROKEN LINK. GitHub answers %d: the repository has no CI run with that id." % status)
        elif status != 200 or not good_run(raw) or raw["id"] != want["ci_run"]:
            raise Refused("GitHub's answer for CI run %d could not be used (status %s). A token needs the right to read Actions. Nothing is assumed about the run" % (want["ci_run"], status))
        else:
            run = raw
    elif sha is None:
        add(False, "a CI run for the merge commit", "NOT FOLLOWED: there is no merge commit, so there is no run to look for.")
    else:
        status, raw = conn.get("/repos/%s/actions/runs" % name, {"head_sha": sha, "per_page": str(PAGE)})
        rows = raw.get("workflow_runs") if status == 200 and isinstance(raw, dict) else None
        if not isinstance(rows, list) or not all(good_run(row) for row in rows):
            raise Refused("GitHub did not give the CI runs for the commit (status %s). A token needs the right to read Actions. Nothing is assumed about them" % status)
        if a_whole_number(raw.get("total_count")) and raw["total_count"] > len(rows):
            raise Refused("the commit has more CI runs than GitHub gave at once (%d). This tool does not choose among runs it has not all read: name one in the chain file as ci_run" % raw["total_count"])
        rows = [row for row in rows if row["head_sha"] == sha and row["event"] == "push" and row.get("head_branch") == branch]
        if len(rows) == 1:
            run = rows[0]
        else:
            add(False, "a CI run for commit %s" % sha, "A GAP. No CI run was started by that commit reaching the branch %s: the fix was merged and nothing tested the merge. (A run made for the pull request's own branch is not one.)" % branch if not rows else
                "%d CI RUNS were started by that commit (%s). This tool does not choose: name one in the chain file as ci_run." % (len(rows), ", ".join(str(row["id"]) for row in rows)))
    if run is not None:
        for_commit = sha is not None and run["head_sha"] == sha
        green = run["status"] == "completed" and run["conclusion"] == "success"
        safe = isinstance(run["name"], str) and SAFE_NAME.fullmatch(run["name"]) is not None
        add(for_commit and green and safe, "CI run %d" % run["id"],
            ("Found: workflow %s, run number %d. " % (json.dumps(run["name"]) if safe else "(a name that is not plain text, and is not shown)", run["run_number"]))
            + ("It ran for that commit. " if for_commit else "IT RAN FOR ANOTHER COMMIT (%s), NOT THE MERGED ONE: it says nothing about what was merged. " % short(run["head_sha"]) if sha else "There is no merged commit to tie it to. ")
            + ("It is completed, with the conclusion success." if green else "IT IS NOT GREEN: status %s, conclusion %s." % (clean_line(str(run["status"]), 30), clean_line(str(run["conclusion"]), 30)))
            + ("" if safe else " THE WORKFLOW'S NAME IS NOT PLAIN TEXT (or it has none), so it cannot go into a comment."), id=run["id"], name=run["name"] if safe else None, number=run["run_number"])

    # ---- 4. the test result: one job of that run
    if run is None:
        add(False, "the test's job in the CI run", "NOT FOLLOWED: there is no CI run to look in.")
    else:
        jobs = []
        for page in range(1, PAGES + 1):          # every job, a page at a time. When a job's id is asked for, the jobs of every attempt: a re-run gives a job a new id
            status, raw = conn.get("/repos/%s/actions/runs/%d/jobs" % (name, run["id"]), {"per_page": str(PAGE), "page": str(page), "filter": "all" if want.get("job_id") else "latest"})
            rows = raw.get("jobs") if status == 200 and isinstance(raw, dict) else None
            if not isinstance(rows, list) or not all(isinstance(row, dict) and positive(row.get("id")) and isinstance(row.get("name"), str) for row in rows):
                raise Refused("GitHub did not give the jobs of CI run %d (status %s). Nothing is assumed about them" % (run["id"], status))
            jobs += rows
            if len(rows) < PAGE:
                break
        else:
            raise Refused("CI run %d has %d jobs or more, which is as many as this tool reads. With some unread it could not say that a job is not there" % (run["id"], PAGE * PAGES))
        named = want.get("test")
        mine = [row for row in jobs if row["name"] == named] if named else jobs
        if want.get("job_id"):
            mine = [row for row in mine if row["id"] == want["job_id"]]
        if len(mine) != 1:
            add(False, "job %s in CI run %d" % (json.dumps(named) if named else "(the only one)", run["id"]),
                ("BROKEN LINK. The run has no job with that name%s." % (" and id" if want.get("job_id") else "")) if not mine else "The run has %d jobs, and the chain file does not say which is the test: name it as test." % len(mine))
        else:
            job = mine[0]
            green = job.get("status") == "completed" and job.get("conclusion") == "success"
            safe = SAFE_NAME.fullmatch(job["name"]) is not None
            add(green and safe and links[2]["ok"], "job %s, id %d, in CI run %d" % (json.dumps(job["name"]) if safe else "(a name that is not plain text)", job["id"], run["id"]),
                ("Found. It is completed, with the conclusion success." if green else "Found, and THE TEST DID NOT PASS: status %s, conclusion %s." % (clean_line(str(job.get("status")), 30), clean_line(str(job.get("conclusion")), 30)))
                + ("" if links[2]["ok"] else " BUT ITS RUN DOES NOT COUNT (see the CI run above), so neither does this.") + ("" if safe else " ITS NAME IS NOT PLAIN TEXT, so it cannot go into a comment."),
                id=job["id"], name=job["name"] if safe else None, run=run["id"])

    # ---- 5. the evidence file, as it stood at that commit
    path = want["evidence"]
    if sha is None:
        add(False, "the file %s at the merge commit" % path, "NOT FOLLOWED: there is no merge commit to read the file at.")
    else:
        status, raw = conn.get("/repos/%s/contents/%s" % (name, urllib.parse.quote(path)), {"ref": sha})
        if status in (404, 410):
            add(False, "the file %s at commit %s" % (path, short(sha)), "BROKEN LINK. GitHub answers %d: there is no file at that path at that commit." % status)
        else:
            data = None
            if status == 200 and isinstance(raw, dict) and raw.get("type") == "file" and raw.get("encoding") == "base64" and isinstance(raw.get("content"), str) and a_whole_number(raw.get("size")) and raw["size"] <= MAX_EVIDENCE:
                try:
                    data = base64.b64decode(raw["content"], validate=False)
                except ValueError:
                    data = None
            if data is None or len(data) != raw["size"]:
                add(False, "the file %s at commit %s" % (path, short(sha)), "IT COULD NOT BE READ AS A FILE (status %s): it is a folder, a link, larger than %d bytes, or GitHub's answer was not whole." % (status, MAX_EVIDENCE))
            else:
                digest = hashlib.sha256(data).hexdigest()
                expected = want.get("evidence_sha256")
                same = expected in (None, digest)
                add(same and len(data) > 0, "the file %s at commit %s" % (path, short(sha)),
                    "AN EMPTY FILE IS THERE: it is evidence of nothing." if not data else
                    "Found: %d bytes, sha256 %s. Read from GitHub and hashed here; its text is not copied anywhere." % (len(data), digest) if same else
                    "BROKEN LINK. A file is there, and IT IS NOT THE ONE NAMED: its sha256 is %s, and the one named is %s." % (digest, expected), path=path, sha256=digest, size=len(data))
    return links


def good_run(row):
    return (isinstance(row, dict) and positive(row.get("id")) and isinstance(row.get("head_sha"), str) and SHA.fullmatch(row["head_sha"]) is not None and isinstance(row.get("event"), str)
            and isinstance(row.get("name"), (str, type(None))) and a_whole_number(row.get("run_number")) and isinstance(row.get("status"), (str, type(None))) and isinstance(row.get("conclusion"), (str, type(None))))


def other_pulls(conn, repo, issue, number):
    """Every OTHER pull request of the repository that mentions the issue, with its state: (number, state words, delivery or not)."""
    found = []
    for raw in read_pages(conn, "/repos/%s/pulls" % repo["name"], "the repository's pull requests", {"state": "all"}):
        if not (a_whole_number(raw.get("number")) and raw.get("state") in ("open", "closed") and isinstance(raw.get("title"), str) and text_of(raw.get("body")) is not None):
            raise Refused("GitHub's list of the repository's pull requests holds one that could not be read, so nothing is assumed about the list")
        if raw["number"] != number and mentions(raw["title"] + "\n" + text_of(raw["body"]), issue, repo["name"]):
            merged = when(raw.get("merged_at"))
            found.append([raw["number"], "merged" if merged else "open, not merged" if raw["state"] == "open" else "closed without merging"])
    return sorted(found)


def may_read(conn, repo):
    """Before a 404 is believed: the token can read the repository's files and its CI runs. Where a token may not read a
    kind of thing, GitHub can answer 404 for one that is there, and that must not be reported as a broken link."""
    for what, path, params, good in (("files", "/repos/%s/contents" % repo["name"], {"ref": repo["branch"]}, lambda body: isinstance(body, list)),
                                     ("CI runs", "/repos/%s/actions/runs" % repo["name"], {"per_page": "1"}, lambda body: isinstance(body, dict) and isinstance(body.get("workflow_runs"), list))):
        status, body = conn.get(path, params)
        if status != 200 or not good(body):
            raise Refused("THIS TOKEN CANNOT READ THE REPOSITORY'S %s (GitHub answered %s). Until it can, a link to one could not be told from a broken link, so nothing is reported. "
                          "A fine-grained token needs the right to read Contents, Actions and Pull requests, as well as Issues" % (what.upper(), status))


def address(repo, rest):
    return "https://github.com/%s/%s" % (repo["name"], rest)


def comment_text(repo, issue, links, others, key):
    """The one comment, exactly. It holds identifiers, states, a path and a hash. It holds no text of the issue, of a pull
    request or of the evidence file. The workflow's and the job's names are GitHub's, and are plain text or the chain is not whole."""
    pull, commit, run, job, file = links
    rows = [FIRST_LINE, "",
            "- Pull request: #%d, merged %s. It refers to this issue." % (pull["number"], pull["merged_at"]),
            "- Commit: %s, the merge commit of #%d, on the branch %s." % (commit["sha"], pull["number"], commit["branch"]),
            "- CI run: %d (workflow `%s`, run number %d), for that commit: completed, success." % (run["id"], run["name"], run["number"]),
            "  %s" % address(repo, "actions/runs/%d" % run["id"]),
            "- Test result: job `%s`, job id %d, in that run: success." % (job["name"], job["id"]),
            "  %s" % address(repo, "actions/runs/%d/job/%d" % (run["id"], job["id"])),
            "- Evidence file: `%s` at that commit, sha256 %s, %d bytes." % (file["path"], file["sha256"], file["size"]),
            "  %s" % address(repo, "blob/%s/%s" % (commit["sha"], file["path"])), ""]
    not_delivery = [row for row in others if row[1] != "merged"]
    if not_delivery:
        rows += ["Not delivery: %s." % "; ".join("pull request #%d also refers to this issue and is %s" % (n, state) for n, state in not_delivery), ""]
    also = [row for row in others if row[1] == "merged"]
    if also:
        rows += ["Also merged, and not followed here: %s." % ", ".join("#%d" % n for n, _ in also), ""]
    return "\n".join(rows + [KEY_MARK % key])


CLAIMS = (("pull request", r"^- Pull request: #([1-9][0-9]{0,8}), merged ([0-9-]{10} [0-9:]{8} UTC)\."),          # a number is read only as GitHub writes one: no 0, no 05002
          ("commit", r"^- Commit: ([0-9a-f]{40}), "),
          ("CI run", r"^- CI run: ([1-9][0-9]{0,11}) \(workflow `([^`\n]{1,80})`, run number ([1-9][0-9]{0,8})\)"),
          ("test result", r"^- Test result: job `([^`\n]{1,80})`, job id ([1-9][0-9]{0,11}),"),
          ("evidence file", r"^- Evidence file: `([^`\s]{1,200})` at that commit, sha256 ([0-9a-f]{64}), ([0-9]{1,7}) bytes\."))


def read_claims(text):
    """The cross-references a delivery comment holds, read out of its text: {link: what it says}. A link whose line is not found is left out."""
    found = {}
    for link, shape in CLAIMS:
        rows = re.findall(shape, text, re.M)
        if len(rows) == 1:
            found[link] = rows[0] if isinstance(rows[0], tuple) else (rows[0],)
    if "evidence file" in found and not EVIDENCE.fullmatch(found["evidence file"][0]):
        del found["evidence file"]          # a path this tool would never have written is not a cross-reference it can follow
    if "test result" in found and not SAFE_NAME.fullmatch(found["test result"][0]):
        del found["test result"]
    return found


def look(conn, chain):
    """Everything the three commands read first. Reads only."""
    me = read_me(conn)
    repo = read_repo(conn, chain["repository"])
    issue = read_issue(conn, repo["name"], chain["issue"])
    if issue is None:
        raise Refused("the repository has no issue #%d" % chain["issue"])
    if issue["pull"]:
        raise Refused("#%d IS A PULL REQUEST, not an issue. A chain starts at an issue" % chain["issue"])
    others = other_pulls(conn, repo, chain["issue"], chain["want"]["pull_request"])       # first: it also shows that the token may read pull requests
    may_read(conn, repo)
    links = follow(conn, repo, chain["issue"], chain["want"])
    comments = read_comments(conn, repo["name"], chain["issue"])
    return {"me": me, "repo": repo, "issue": issue, "links": links, "others": others, "comments": comments, "marked": [row for row in comments if KEY_MARK % chain["key"] in row["text"]]}


def show_links(links):
    for number, link in enumerate(links, 1):
        say("  %d. %-14s %s  ->  %s" % (number, link["link"].upper(), link["points_to"], "ok" if link["ok"] else "NOT OK"))
        say("       %s" % link["said"])


def show_others(seen, chain):
    others = seen["others"]
    say("Other pull requests that refer to issue #%d, found by reading every pull request of the repository, open and closed:%s" % (chain["issue"], "" if others else " none."))
    for number, state in others:
        say("  #%d: %s." % (number, "merged. It is not followed here: a chain follows one pull request" if state == "merged" else state.upper() + ". NOT DELIVERY"))


def head(seen, chain, allow_text=None):
    repo = seen["repo"]
    say("Repository:   %s (repository id %d, %s)%s" % (repo["name"], repo["id"], repo["visibility"], ". On the sandbox allowlist: yes." if allow_text else "."),
        "Repository:   %s (its id at GitHub is shown on screen and not saved; %s)%s" % (masked(repo["name"]), repo["visibility"], ". On the sandbox allowlist: yes." if allow_text else "."))
    if allow_text:
        say("              The allowlist is %s." % allow_text, "              The allowlist is %s." % unsummed(allow_text))
    say("Issue:        #%d, %s. It is an issue, and not a pull request." % (chain["issue"], seen["issue"]["state"]))
    say("Chain file:   %s, sha256 %s." % (chain["source"], chain["source_sha"][:16]), "Chain file:   %s, sha256 [shown on screen and not saved: the file holds the owner's name]." % chain["source"])


def cmd_check(args, conn):
    """Reads the chain from both ends and reports. Never writes: this command is given no way to."""
    chain = read_chain(args.chain)
    seen = look(conn, chain)
    links = seen["links"]
    say("LINK CHECK. Reads only. Nothing has been written.")
    say("")
    head(seen, chain)
    say("")
    say("PART 1. THE CHAIN AS THE CHAIN FILE GIVES IT: issue #%d, delivered by pull request #%d, with the evidence file %s." % (chain["issue"], chain["want"]["pull_request"], chain["want"]["evidence"]))
    say("Each link is followed from the one before it, and read from GitHub:")
    show_links(links)
    gaps = [link for link in links if not link["ok"]]
    say("")
    show_others(seen, chain)
    say("")
    if gaps:
        say("THE CHAIN IS NOT WHOLE: %d of 5 links resolve. NOT DELIVERY. Each link that does not:" % (5 - len(gaps)))
        for link in gaps:
            say("  %s, which points to %s" % (link["link"].upper(), link["points_to"]))
    else:
        say("THE CHAIN IS WHOLE: 5 of 5 links resolve, the pull request is merged, and the CI run was for the merged commit.")
    say("")
    say("PART 2. THE ISSUE, READ BACK: its comments, read for this chain's delivery comment (key %s)." % chain["key"])
    marked, mine = seen["marked"], [row for row in seen["marked"] if row["by"] == seen["me"]["id"]]
    say("  Comments on issue #%d: %d. Carrying this chain's mark: %d%s." % (chain["issue"], len(seen["comments"]), len(marked), "" if len(mine) == len(marked) else ", of which by ANOTHER ACCOUNT: %d" % (len(marked) - len(mine))))
    back_ok, exact = True, True
    if not mine:
        say("  THE ISSUE HAS NO DELIVERY COMMENT FOR THIS CHAIN by this account. Read from the issue alone, nothing leads to the pull request, the commit, the CI run, the test or the evidence.")
        say("  (Only a comment THIS ACCOUNT posted is read back. Another account's is counted above and not followed: anyone can type a mark.)")
        back_ok = None
    elif len(mine) > 1:
        say("  %d COMMENTS BY THIS ACCOUNT CARRY THE MARK: ids %s. One was wanted. A person looks." % (len(mine), ", ".join(str(row["id"]) for row in mine)))
        back_ok = False
    else:
        comment = mine[0]
        claims = read_claims(comment["text"])
        say("  The delivery comment is comment id %d, by this account%s. Each cross-reference in it, found and then read from GitHub:" % (comment["id"], ", made %s" % comment["made"] if comment["made"] else ""))
        want = {"pull_request": int(claims["pull request"][0]) if "pull request" in claims else chain["want"]["pull_request"],
                "commit": claims["commit"][0] if "commit" in claims else None,
                "ci_run": int(claims["CI run"][0]) if "CI run" in claims else None,
                "test": claims["test result"][0] if "test result" in claims else None,
                "job_id": int(claims["test result"][1]) if "test result" in claims else None,
                "evidence": claims["evidence file"][0] if "evidence file" in claims else chain["want"]["evidence"],
                "evidence_sha256": claims["evidence file"][1] if "evidence file" in claims else None}
        back = follow(conn, seen["repo"], chain["issue"], want)
        for number, link in enumerate(back, 1):
            if link["link"] not in claims:
                say("  %d. %-14s NOT FOUND IN THE COMMENT: it has no line for this link that can be read, or more than one." % (number, link["link"].upper()))
                back_ok = False
                continue
            there = links[number - 1]
            same = not there["ok"] or all(link.get(key) == there.get(key) for key in ("number", "sha", "id", "path", "sha256"))
            say("  %d. %-14s found in the comment: %s  ->  %s" % (number, link["link"].upper(), link["points_to"],
                                                                 "DOES NOT RESOLVE" if not link["ok"] else "resolves" if same else "resolves, BUT IT IS NOT WHAT THE CHAIN FILE GIVES"))
            if not link["ok"]:
                say("       %s" % link["said"])
            back_ok = back_ok and link["ok"] and same
        asked = comment_text(seen["repo"], chain["issue"], links, seen["others"], chain["key"]) if not gaps else None
        if asked is not None:
            exact = plain(comment["text"]) == plain(asked)
            say("  The comment's whole text is what this chain gives now (blank lines and spaces at the ends of lines are not counted): %s" % ("yes" if exact else "NO"))
            if not exact:
                has, gives = plain(comment["text"]).split("\n"), plain(asked).split("\n")
                differ = [str(n + 1) for n in range(max(len(has), len(gives))) if n >= len(has) or n >= len(gives) or has[n] != gives[n]]
                say("    Lines that differ, counted without blank lines: %s. The comment has %d lines, and the chain gives %d." % (", ".join(differ), len(has), len(gives)))
                say("    It was edited, or the repository has changed since it was posted: a new pull request that mentions the issue changes the last lines. A line with an address is not followed: it is only compared.")
        say("  READ BACK FROM THE ISSUE: %s" % ("NOT ALL FIVE CROSS-REFERENCES ARE FOUND AND RESOLVE. See the lines above." if not back_ok else
                                               "all five cross-references are found in the comment, and each resolves to an artifact that exists." if exact else
                                               "all five cross-references are found and each resolves, BUT THE COMMENT IS NOT THE TEXT THE CHAIN GIVES NOW. It is out of date, or was edited. A person reads it."))
    say("")
    requests_line(conn)
    return GAP_CODE if gaps or back_ok is False else 0 if exact else STALE_CODE


def survey(conn, chain, allowlist_path, state):
    """What is there now, and so whether the one comment is to do. Reads only. Returns (proposal, seen). Raises Refused where the
    chain is not whole, or where it cannot tell."""
    allowed, allow_text = load_allowlist(allowlist_path)
    if chain["repository"].lower() not in allowed:
        raise Refused("the repository %s is not on the sandbox allowlist (%s). This workflow writes only to a repository listed there" % (masked(chain["repository"]), os.path.basename(allowlist_path)))
    memory = read_memory(state, chain)
    seen = look(conn, chain)
    repo, key, me = seen["repo"], chain["key"], seen["me"]["id"]
    if repo["archived"] or not repo["has_issues"]:
        raise Refused("the repository is archived, or has no issues: nothing can be written to it")
    if seen["issue"]["locked"]:
        raise Refused("issue #%d is locked: comments on it are limited, and this workflow does not write to a locked issue" % chain["issue"])
    gaps = [link for link in seen["links"] if not link["ok"]]
    if gaps:
        raise Refused("THE CHAIN IS NOT WHOLE, SO NO DELIVERY COMMENT IS OFFERED. %d of 5 links resolve. Where it breaks: %s. A link to something that is not there, or to a pull request that was not merged, is a gap and not a link. "
                      "Run the check for the whole report" % (5 - len(gaps), " | ".join("%s (%s): %s" % (link["link"].upper(), link["points_to"], link["said"].rstrip(".")) for link in gaps if not link["said"].startswith("NOT FOLLOWED"))))
    text = comment_text(repo, chain["issue"], seen["links"], seen["others"], key)
    private = looks_private("\n".join(row for row in text.split("\n") if "sha256" not in row and not row.startswith("- Commit: ") and "/blob/" not in row)) or more_private(text)
    if private or len(text) > MAX_COMMENT:
        raise Refused("THE COMMENT WOULD HOLD SOMETHING SHAPED LIKE A SECRET (%s), or is longer than %d characters. It would be published on the issue. Nothing is offered" % (private[0] if private else "nothing found", MAX_COMMENT))
    if not repo["may"]:
        raise Refused("GitHub says this account has no rights in the repository at all. Nothing is offered")
    theirs = [row for row in seen["marked"] if row["by"] != me]
    mine = [row for row in seen["marked"] if row["by"] == me]
    other = [row for row in seen["comments"] if row["by"] == me and row not in mine and (row["text"].startswith(FIRST_LINE[:30]) or "gtq-delivery-chain" in row["text"])]
    if other:
        raise Refused("ANOTHER DELIVERY-CHAIN COMMENT BY THIS ACCOUNT IS ALREADY ON ISSUE #%d: comment id %s. It is for another pull request, or its mark was altered. One issue carries one delivery comment from this tool: "
                      "two would each claim to be the chain. No other is posted. A person reads that comment, and removes it by hand if this one is to replace it" % (chain["issue"], ", ".join(str(row["id"]) for row in other)))
    if theirs:
        raise Refused("A COMMENT BY ANOTHER ACCOUNT CARRIES THIS CHAIN'S MARK: comment id %s on issue #%d. Anyone who can comment can type a mark. This workflow does not count it as its own, and does not post beside it: "
                      "a person looks at that comment first" % (", ".join(str(row["id"]) for row in theirs), chain["issue"]))
    if len(mine) > 1:
        raise Refused("%d COMMENTS BY THIS ACCOUNT ON ISSUE #%d CARRY THIS CHAIN'S MARK: ids %s. The comment was posted more than once. This workflow does not choose between them, and posts no other" % (
            len(mine), chain["issue"], ", ".join(str(row["id"]) for row in mine)))
    remembered = memory["comment"] if memory else None
    if mine:
        if remembered is not None and remembered != mine[0]["id"]:
            raise Refused("THE MARK IS ON COMMENT ID %d, AND THIS STATE FOLDER REMEMBERS POSTING COMMENT ID %d. One of the two is wrong, and this workflow does not choose" % (mine[0]["id"], remembered))
        if plain(mine[0]["text"]) != plain(text):
            raise Refused("THE DELIVERY COMMENT IS ALREADY ON ISSUE #%d (comment id %d), AND ITS TEXT IS NOT WHAT THE CHAIN GIVES NOW. It was edited, or the repository has changed since it was posted. "
                          "It is not written over, and no second one is posted. A person reads the two: the check shows which cross-reference differs" % (chain["issue"], mine[0]["id"]))
        step, comment = "there", mine[0]["id"]
    else:
        if memory and (memory["status"] == "complete" or remembered is not None):
            raise Refused("THIS STATE FOLDER REMEMBERS POSTING THIS CHAIN'S COMMENT (comment id %s), AND IT IS NOT ON ISSUE #%d NOW. It was deleted, or its mark was taken off. No second one is posted. "
                          "If a new one is wanted, a person says so by removing that record from the keys folder of the state folder by hand" % (remembered, chain["issue"]))
        step, comment = "to do", None
    everything = read_everything(conn, repo["name"])
    snapshot = sha_of(canonical([[row["number"], row["state"], sha_of(row["title"])[:12], sha_of(row["body"])[:12], row["labels"], row["comments"]] for row in everything]
                                + [[row["id"], sha_of(row["text"])[:12]] for row in seen["comments"]]))[:16]
    proposal = {"repository": {"name": repo["name"], "id": repo["id"], "visibility": repo["visibility"]}, "account": me, "key": key, "issue": chain["issue"], "chain": chain["name"], "source": chain["source"],
                "source_sha": chain["source_sha"], "allowlist": allow_text, "comment_text": text, "step": step, "comment": comment, "links": seen["links"], "others": seen["others"],
                "remembered": memory["status"] if memory else None, "may": repo["may"], "snapshot": snapshot}
    seen["everything"] = everything
    return proposal, seen


def quoted_block(text):
    for row in text.split("\n"):
        say("       | %s" % row)


def cmd_preview(args, conn):
    chain = read_chain(args.chain)
    proposal, seen = survey(conn, chain, args.allowlist, args.state)
    again, _ = survey(conn, chain, args.allowlist, args.state)
    if canonical(again) != canonical(proposal):
        raise Refused("THE REPOSITORY CHANGED WHILE THE PREVIEW WAS BEING MADE: two readings, one after the other, do not agree. Someone else is writing to it. Preview again")
    to_do = proposal["step"] == "to do"
    record_only = not to_do and proposal["remembered"] != "complete"      # the comment is there, and this state folder never read it back and recorded it
    made_at = stamp(now_utc())
    fingerprint = fingerprint_of(proposal, made_at)
    record = os.path.join(args.state, "previews", fingerprint[:12] + ".json")
    if (to_do or record_only) and os.path.exists(record):
        raise Refused("a preview of exactly this was made in this same second. Wait a second and preview again")
    say("PREVIEW. Nothing has been written." if to_do or record_only else "NOTHING TO DO. Nothing has been written.")
    say("")
    head(seen, chain, proposal["allowlist"])
    say("Key:          %s (one delivery comment for this issue and this pull request)" % proposal["key"])
    say("")
    say("THE CHAIN, each link followed from the one before it and read from GitHub for this preview. All five resolve, or there would be no preview:")
    show_links(proposal["links"])
    say("")
    show_others(seen, chain)
    say("")
    if to_do and proposal["remembered"] == "sent":
        say("AN EARLIER RUN SENT THIS COMMENT, AND IT IS NOT KNOWN WHAT BECAME OF IT: no answer came, or the run was stopped at that moment.")
        say("  THE ISSUE'S COMMENTS, READ JUST NOW, SHOW NONE WITH THIS CHAIN'S MARK. It is offered again below.")
        say("  IF THAT EARLIER COMMENT DID GO THROUGH AND IS ONLY SLOW TO APPEAR, CONFIRMING THIS WOULD POST A SECOND COMMENT.")
        say("  Look at the issue in a browser first. If in doubt, wait and preview again.")
        say("")
    if to_do:
        say("THE EXACT CHANGE: ONE NEW COMMENT on issue #%d, and nothing else. Anyone who can see the repository can read it, and GitHub tells the people watching the issue." % chain["issue"])
        say("Its text, exactly. The last line is the chain's mark, which does not show on the page:")
        quoted_block(proposal["comment_text"])
        say("What the text holds: numbers, a commit, a path, a hash, times and states, all read from GitHub; and two names GitHub gave, the workflow's and the job's.")
        say("  THOSE TWO NAMES ARE WRITTEN BY WHOEVER CAN CHANGE THE REPOSITORY'S WORKFLOW FILE. READ THEM. They are shown between ` marks, where GitHub makes no link and tells nobody.")
        say("  It holds no text of the issue, of a pull request or of the evidence file. The evidence file is pointed to by its path and its sha256, and is not copied.")
        say("Not changed by this tool: the issue's title, text, state, labels and assignees; every other comment; the title, text and state of every pull request; every commit, CI run and file.")
        say("WHAT GITHUB ADDS BY ITSELF, and this tool cannot prevent or read back: because the comment names %s, GitHub shows on each of those pull requests' pages that this issue mentions it."
            % " and ".join("#%d" % n for n in [proposal["links"][0]["number"]] + [row[0] for row in proposal["others"]]))
        say("  That line on a pull request's page is the cross-reference being made. It is not a comment, and it goes away if the comment is deleted.")
    elif record_only:
        say("THE DELIVERY COMMENT IS ALREADY THERE: comment id %d on issue #%d carries the mark, this account posted it, and its text is exactly what the chain gives now. It is not posted again." % (proposal["comment"], chain["issue"]))
        say("  THIS STATE FOLDER HAS NO RECORD THAT IT WAS READ BACK: an earlier run stopped before its last read, or it was posted from another state folder.")
        say("  CONFIRMING THIS PREVIEW SENDS NOTHING. It reads the comment back, and writes the result record.")
    else:
        say("THE DELIVERY COMMENT IS ALREADY THERE: comment id %d on issue #%d carries the mark, this account posted it, and its text is exactly what the chain gives now." % (proposal["comment"], chain["issue"]))
        say("  Nothing is offered, and nothing would be sent. No duplicate, repeated or conflicting change is made.")
    say("")
    say("Permission check, asked of GitHub: this account's rights in the repository: %s. A comment needs the right to see the repository, and an issue that is not locked: it is not. With no rights, or a locked issue, nothing is offered." % ", ".join(proposal["may"]))
    say("  WHERE GITHUB CANNOT CHECK: a token of the fine-grained kind does not say what it may do. Whether THIS TOKEN may write a comment is shown only by the write itself: a refusal is reported, and nothing is written.")
    say("  Any other comment by this account that begins as a delivery chain begins, or carries a chain's mark for another pull request: none. (One would have stopped this preview.)")
    say("Duplicate check, made against the issue as GitHub returned it for this preview: its %s read whole for the mark. Carrying it: %s." % (
        plural(len(seen["comments"]), "comment").replace("1 comment", "one comment") + (" was" if len(seen["comments"]) == 1 else " were"), "comment id %d, by this account" % proposal["comment"] if proposal["comment"] else "none"))
    say("  What this state folder remembers of this chain's comment: %s." % {None: "nothing", "sent": "IT WAS SENT, AND IT IS NOT KNOWN WHAT BECAME OF IT", "complete": "it was posted and read back"}[proposal["remembered"]])
    say("  WHERE GITHUB CANNOT CHECK: it has no 'post only if it is not there'. Another run, with another state folder, could post the same comment between this read and the write.")
    say("  The confirmation reads the comments again just before it writes. Two runs with this state folder cannot both write: one at a time holds a claim.")
    say("")
    say("Snapshot of the repository, as GitHub returned it, before the preview: %s" % proposal["snapshot"])
    say("Snapshot of the repository, as GitHub returned it, after the preview:  %s" % again["snapshot"])
    say("The two are the same: a preview whose two reads differ is refused, and not shown. A snapshot is of every issue and pull request (its number, state, title, text,")
    say("  labels and how many comments it has) and of every comment on issue #%d (its id and its text)." % chain["issue"])
    requests_line(conn)
    if not to_do and not record_only:
        return 0
    save_json(record, {"fingerprint": fingerprint, "made_at": made_at, "proposal": proposal, "state": "open"})
    say("")
    say("Fingerprint of this preview: %s" % fingerprint[:12])
    say("Made:    %s" % made_at)
    say("Expires: %s (%d minutes after it was made)" % (stamp(parse(made_at) + datetime.timedelta(minutes=LIMIT_MINUTES)), LIMIT_MINUTES))
    say("")
    say("Nothing has been written. To %s, a person who has read this preview confirms it by its fingerprint." % ("post the comment" if to_do else "have the comment read back and the result record written, with nothing sent"))
    say("The fingerprint is a checksum, not a secret: that a person read this is a rule for whoever runs the tool, and is not checked by it.")
    return 0


def good_record(proposal):
    try:
        return (isinstance(proposal["repository"]["name"], str) and REPOSITORY.fullmatch(proposal["repository"]["name"]) is not None and a_whole_number(proposal["account"]) and positive(proposal["issue"])
                and proposal["step"] in ("to do", "there") and (proposal["comment"] is None) == (proposal["step"] == "to do") and isinstance(proposal["links"], list) and len(proposal["links"]) == 5
                and all(link["ok"] is True for link in proposal["links"]) and KEY_MARK % proposal["key"] in proposal["comment_text"]
                and write_shape("POST", "/repos/%s/issues/%d/comments" % (proposal["repository"]["name"], proposal["issue"]), {"body": proposal["comment_text"]}))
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
        return ["the chain file is not the file the preview showed"]
    if before["allowlist"] != now["allowlist"]:
        return ["the allowlist file is not the one the preview used"]
    said = []
    if before["repository"] != now["repository"] or before["account"] != now["account"]:
        said.append("the repository or the account is not the one the preview found")
    if before["comment_text"] != now["comment_text"]:
        said.append("THE COMMENT WOULD NOT BE THE TEXT THE PREVIEW SHOWED: a link of the chain, or a pull request that refers to the issue, has changed on GitHub since")
    if (before["step"], before["comment"]) != (now["step"], now["comment"]):
        said.append("THE DELIVERY COMMENT IS NOT AS THE PREVIEW FOUND IT. Then: %s. Now: %s. It was posted or removed since the preview, by another run or by hand" % (
            "comment id %s there" % before["comment"] if before["comment"] else "none there", "comment id %s there" % now["comment"] if now["comment"] else "none there"))
    if before["remembered"] != now["remembered"]:
        said.append("THIS STATE FOLDER'S RECORD OF THE CHAIN HAS CHANGED SINCE THE PREVIEW: another run sent this comment, and this preview did not show that")
    if not said and before["snapshot"] != now["snapshot"]:
        said.append("THE REPOSITORY HAS CHANGED SINCE THE PREVIEW: an issue or a pull request was made, edited, labelled or commented on. Read it")
    if not said and canonical(before) != canonical(now):
        said.append("what the preview showed is no longer what a preview would show")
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
    chain = read_chain(args.chain)
    claim = claim_request(args.state, os.path.basename(memory_file(args.state, chain))[:-5])      # one run at a time for a chain in a repository, whatever the chain file is called
    try:
        return confirm_claimed(args, conn, chain, code, name, claim)
    finally:
        release(claim)


def mine_marked(conn, repository, issue, key, me):
    return [row for row in read_comments(conn, repository, issue) if KEY_MARK % key in row["text"] and row["by"] == me]


def already_written(args, conn, chain, code):
    try:
        with open(os.path.join(args.state, "runs", code + ".json"), encoding="utf-8") as f:
            result = json.load(f)
        if result.get("status") != "complete" or not a_whole_number(result["comment_id"]):
            raise ValueError
    except (OSError, ValueError, KeyError, TypeError):
        raise Refused("the preview %s is marked as written, and this state folder's record of that run cannot be read. Nothing is sent. Preview again: it reads the issue" % code)
    say("ALREADY WRITTEN. Nothing is sent by this run.")
    say("")
    say("The preview %s was confirmed by %s and finished at %s. A fingerprint is written once." % (code, json.dumps(shown_status(result["confirmed_by"])), shown_status(result["finished_at"])))
    me = read_me(conn)["id"]
    repo = read_repo(conn, chain["repository"])
    there = mine_marked(conn, repo["name"], chain["issue"], chain["key"], me)
    same = len(there) == 1 and there[0]["id"] == result["comment_id"] and plain(there[0]["text"]) == plain(result["comment_text"])
    say("Read from GitHub now: comments by this account on issue #%d that carry the chain's mark: %d%s." % (chain["issue"], len(there), ", comment id %s" % ", ".join(str(row["id"]) for row in there) if there else ""))
    say("  It is the comment that run posted, with the text it posted: %s" % ("yes" if same else "NO"))
    say("")
    requests_line(conn)
    say("")
    say("NOTHING WAS SENT: no duplicate, repeated or conflicting change was made. %s" % ("The delivery comment is still there, once." if same else "THE DELIVERY COMMENT IS NOT AS THAT RUN LEFT IT: see above. Run the check, and preview again."))
    return 0 if same else 1


def confirm_claimed(args, conn, chain, code, name, claim):
    preview_file, saved, made, status = read_preview_record(args.state, code)      # read AFTER the claim
    before = saved["proposal"]
    if before.get("chain") != chain["name"]:
        raise Refused("the preview %s was made for another chain file. Make a new preview and read it" % code)
    if (before["source"], before["source_sha"]) != (chain["source"], chain["source_sha"]):
        raise Refused("the change is not the one that was previewed: the chain file is not the file the preview showed. Make a new preview and read it")
    if status == "written":
        return already_written(args, conn, chain, code)
    if status != "open":
        raise Refused("the preview %s has been used (recorded as '%s'). A fingerprint is used once. Preview again: it reads the issue and shows whether the comment is there" % (code, shown_status(status)))
    confirmed = now_utc()
    now = confirmed + datetime.timedelta(minutes=args.pretend_minutes_later or 0)
    if args.pretend_minutes_later:
        say("TEST CLOCK: pretending it is %d minutes later than it is." % args.pretend_minutes_later)
    age = now - made
    if age < datetime.timedelta(0):
        raise Refused("the preview %s is dated later than the clock says it is now" % code)
    if age > datetime.timedelta(minutes=LIMIT_MINUTES):
        raise Refused("this preview is too old. It was made %d minutes ago and the limit is %d. Make a new preview and read it" % (age.total_seconds() // 60, LIMIT_MINUTES))
    try:
        proposal, seen = survey(conn, chain, args.allowlist, args.state)
    except Refused as gone:
        raise Refused("worked out again against GitHub, the comment can no longer be offered as previewed: %s. Make a new preview and read it" % gone)
    differs = differences(before, proposal)
    if differs:
        raise Refused("the change is not the one that was previewed: %s. NOTHING WAS SENT. Make a new preview and read it" % "; ".join(differs))
    repository, key, me, issue = proposal["repository"]["name"], chain["key"], proposal["account"], chain["issue"]
    say("CONFIRMATION for preview %s, given by: %s (the name given with the confirmation)." % (code, name))
    say("")
    head(seen, chain, proposal["allowlist"])
    say("")
    say("Checked in this run, before writing. The run stops at the first check that fails, so each line below was passed:")
    say("  the preview is %d minutes old, and the limit is %d: ok" % (age.total_seconds() // 60, LIMIT_MINUTES))
    say("  what the saved preview holds still matches its fingerprint, and it is marked as not used: ok")
    say("  the chain file is the file the preview showed, and the repository is on the sandbox allowlist: ok")
    say("  the chain was followed again from GitHub, and all five links resolve as the preview showed: ok")
    say("  the issue's comments were read again for the mark: %s, as the preview showed: ok" % ("comment id %d carries it" % proposal["comment"] if proposal["comment"] else "none carries it"))
    say("  the comment would be exactly the text the preview showed, and the repository's snapshot is the preview's: ok")
    say("")
    if not holds(claim):
        raise Refused("this run's claim on the chain was taken by another run. Nothing was sent")
    result = {"fingerprint": saved["fingerprint"], "key": key, "repository": proposal["repository"], "issue": issue, "source": chain["source"], "confirmed_by": name, "confirmed_at": stamp(confirmed),
              "preview_made_at": saved["made_at"], "status": "confirming", "sent": False, "comment_id": proposal["comment"], "comment_text": proposal["comment_text"], "step": None, "finished_at": None, "made": None}
    run_file = os.path.join(args.state, "runs", code + ".json")
    saved["state"] = "writing"
    save_json(preview_file, saved)
    save_json(run_file, result)            # written down BEFORE the request goes
    say("Confirmed at %s. The write below is made by this same run of the command." % stamp(confirmed))
    say("")
    look_now = lambda: mine_marked(conn, repository, issue, key, me)      # noqa: E731
    try:
        if proposal["step"] == "there":
            comment_id = proposal["comment"]
            result["step"] = "already there before this run"
            say("The comment: NOT SENT. Comment id %d already carries the chain's mark." % comment_id)
        else:
            result["sent"] = True
            save_json(run_file, result)
            save_memory(args.state, chain, "sent", None, code)          # BEFORE the request leaves: whatever stops this run now, the next one is told
            try:
                answered, answer = conn.write("POST", "/repos/%s/issues/%d/comments" % (repository, issue), {"body": proposal["comment_text"]})
            except (OSError, TimeoutError):
                answered, answer = None, None
            if answered == 201 and isinstance(answer, dict) and a_whole_number(answer.get("id")):
                say("The comment: GitHub answered 201. It made comment id %d on issue #%d." % (answer["id"], issue))
                save_memory(args.state, chain, "sent", answer["id"], code)
                there = look_now()
                for _ in range(READ_AGAIN):          # a list can be a moment behind a comment that was just made
                    if there:
                        break
                    pause()
                    there = look_now()
                if len(there) != 1 or there[0]["id"] != answer["id"]:
                    raise NeedsLooking("GitHub accepted the comment as comment id %d, and read back %d times, %d comments by this account on the issue carry the mark, not that one alone. NOTHING IS SENT AGAIN. Run the check"
                                       % (answer["id"], READ_AGAIN + 1, len(there)))
            else:
                say("The comment: %s It is not sent again." % ("sent, and NO ANSWER came back." if answered is None else "GitHub answered %d%s." % (answered, "" if answered != 201 else ", and its answer does not say which comment it made")))
                there = None
                for attempt in range(READ_AGAIN + 1):
                    there = look_now()
                    if there:
                        say("     Read %d time%s afterwards: a comment with the mark IS THERE. The write went through, and is not sent again." % (attempt + 1, "" if attempt == 0 else "s"))
                        break
                    if attempt < READ_AGAIN:
                        pause()
                if not there:
                    say("     Read %d times over %d seconds afterwards: a comment with the mark is not there." % (READ_AGAIN + 1, READ_AGAIN * PAUSE_SECONDS))
                    if answered in REFUSALS:
                        result["status"] = "GitHub refused it (%d) and nothing was written" % answered
                        forget(args.state, chain)
                        raise NotWritten("GitHub answered %d to the comment. Read back afterwards, %d times over %d seconds, no comment carries the mark. That is taken to mean nothing was written. "
                                         "A 403 or a 404 here most often means that this token may not write to issues. What GitHub said in refusing is not repeated here" % (answered, READ_AGAIN + 1, READ_AGAIN * PAUSE_SECONDS))
                    result["status"] = "not known whether the comment was posted"
                    raise Unknown("THE COMMENT WAS SENT, AND %s. Read %d times over %d seconds afterwards, no comment carries the mark. It may still appear. DO NOT RUN THIS AGAIN YET. "
                                  "Look at the issue in a browser. Then preview: it reads the comments again, and says what it finds"
                                  % ("NO ANSWER CAME" if answered is None else "GITHUB'S ANSWER (%d) DOES NOT SAY WHETHER IT WAS POSTED" % answered, READ_AGAIN + 1, READ_AGAIN * PAUSE_SECONDS))
                if len(there) != 1:
                    raise NeedsLooking("%d comments by this account on issue #%d carry the mark. This run sent the comment once. Nothing more is sent" % (len(there), issue))
            comment_id = there[0]["id"]
            result["step"] = "posted by this run"
            save_memory(args.state, chain, "sent", comment_id, code)
        result["comment_id"] = comment_id
        save_json(run_file, result)
        # ---- everything, read back
        there = look_now()
        after = read_everything(conn, repository)
        others_same = [row for row in after if row["number"] != issue] == [row for row in seen["everything"] if row["number"] != issue]
        was = [row for row in seen["everything"] if row["number"] == issue]
        is_now = [row for row in after if row["number"] == issue]
        added = (is_now[0]["comments"] - was[0]["comments"]) if was and is_now else None
        same_issue = bool(was) and bool(is_now) and dict(was[0], comments=0) == dict(is_now[0], comments=0)
        expected = 1 if proposal["step"] == "to do" else 0
        back = follow(conn, seen["repo"], issue, chain["want"])
        checks = [("exactly one comment by this account on issue #%d carries the chain's mark: comment id %s" % (issue, ", ".join(str(row["id"]) for row in there) or "none"), len(there) == 1 and there[0]["id"] == comment_id),
                  ("its text is exactly the text the preview showed", len(there) == 1 and plain(there[0]["text"]) == plain(proposal["comment_text"])),
                  ("comments on issue #%d now, less those before this run: %s. This run posted %d" % (issue, added, expected), added == expected),
                  ("the issue's title, text, state and labels are as they were", same_issue),
                  ("every other issue and pull request is as it was before this run", others_same),
                  ("followed again after the write, all five links of the chain still resolve", all(link["ok"] for link in back))]
        say("")
        say("Read back from GitHub after the write:")
        for what, ok in checks:
            say("  %s: %s" % (what, "yes" if ok else "NO"))
        result.update(read_back=[[what, ok] for what, ok in checks], finished_at=stamp(now_utc()), made=there[0]["made"] if len(there) == 1 else None)
        if not all(ok for _, ok in checks):
            result["status"] = "written, and NOT READ BACK AS ASKED"
            raise NeedsLooking("the comment was accepted, and the repository does not read back as asked. See the lines marked NO. Someone else may have written to it at the same moment")
        result["status"] = "complete"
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
    record = save_memory(args.state, chain, "complete", comment_id, code)
    say("")
    finish(args, result, record, proposal)
    say("")
    requests_line(conn)
    say("")
    say("ALL DONE: issue #%d carries one delivery comment, comment id %d, and from it the pull request, the commit, the CI run, the test and the evidence file can each be found." % (issue, comment_id))
    return 0


def finish(args, result, record, proposal):
    pull, commit, run, job, file = proposal["links"]
    shown = ["Repository: %s (repository id %d)" % (result["repository"]["name"], result["repository"]["id"])]
    saved = ["Repository: %s (its id at GitHub is not saved: for a public repository it would lead to the owner's name)" % masked(result["repository"]["name"])]
    rest = ["Issue: number %d" % result["issue"],
            "What was created: one comment on that issue. Identifier: comment id %d" % result["comment_id"],
            "How: %s" % result["step"],
            "Key: %s, stored as the last line of the comment" % result["key"],
            "The chain the comment gives: pull request #%d (merged %s) -> commit %s -> CI run %d -> job id %d -> %s (sha256 %s)" % (
                pull["number"], pull["merged_at"], commit["sha"], run["id"], job["id"], file["path"], file["sha256"]),
            "Timestamp: GitHub made the comment at %s. This run finished reading it back at %s" % (result["made"] or "(GitHub gave no time)", result["finished_at"]),
            "Confirmed by: %s, at %s" % (result["confirmed_by"], result["confirmed_at"]),
            "Account: %s, read from GitHub with the token" % ACCOUNT,
            "Preview: fingerprint %s, made %s" % (result["fingerprint"][:12], result["preview_made_at"]),
            "Chain file: %s" % result["source"],
            "Status: %s" % result["status"],
            "Every confirmation that sent this comment, by this state folder's record, in order: %s" % ", ".join(record["runs"]),
            "Read back from GitHub after the write: as asked: one comment with the mark, its text the preview's, nothing else changed, and all five links resolve",
            "To reverse: delete the comment by hand on the issue's page. Nothing else was changed"]
    say("RESULT RECORD")
    for one, two in zip(shown + rest, saved + rest):
        say("  " + one, "  " + two)
    if getattr(args, "result", None):
        PENDING["result"] = (args.result, scrub("\n".join(["# Result record: one delivery-chain comment on a GitHub issue", ""] + ["- " + line for line in saved + rest]) + "\n"))
        say("")
        say("The result record is to be saved as Markdown where --result said, once this output has been searched for credentials.")


def run(args, conn):
    """One command, start to finish. Returns the exit code; what it said is in LINES."""
    try:
        try:
            return {"check": cmd_check, "preview": cmd_preview, "confirm": cmd_confirm}[args.command](args, conn)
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
                raise Unknown("A WRITE WAS SENT, AND THE RUN WAS THEN INTERRUPTED. What it wrote was not read back. Preview again: it reads the issue and shows what is there")
            PENDING.clear()
            return refused("the run was interrupted before anything was sent")
        except Exception as failure:  # nothing may hide what was already sent
            if conn.wrote():
                raise NeedsLooking("a write was sent, and the program then failed (%s). Preview again: it reads the issue and shows what is there" % type(failure).__name__)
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
        say("Do not confirm again with this fingerprint. Run the check, and preview again: both read the issue and show what is there.")
        say("")
        requests_line(conn)
        return 2


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check an issue's delivery chain, and post it on the issue as one comment after a preview and a confirmation.", allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("check", "preview", "confirm"):
        sub = commands.add_parser(command, allow_abbrev=False)
        sub.add_argument("--log", help="also save the output here, with the owner's name left out")
        sub.add_argument("--source", choices=("live", "fake"), required=True)
        sub.add_argument("--state", required=True, help="the folder where previews, runs and the record of each chain are kept")
        sub.add_argument("--chain", required=True, help="the chain file")
        if command != "check":
            sub.add_argument("--allowlist", required=True, help="the sandbox allowlist")
        if command == "confirm":
            sub.add_argument("--fingerprint")
            sub.add_argument("--confirmed-by")
            sub.add_argument("--result", help="save the result record here, as Markdown")
            sub.add_argument("--pretend-minutes-later", type=whole_number, default=0, metavar="N", help="tests only")
    args = parser.parse_args(argv)
    args.request = args.chain          # the name the shared part knows an input file by
    del LINES[:]
    PENDING.clear()
    OWNER[0] = None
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
             % (" A WRITE WAS SENT TO GITHUB in this run. Run the check before doing anything else: it reads the issue." if wrote else ""))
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
