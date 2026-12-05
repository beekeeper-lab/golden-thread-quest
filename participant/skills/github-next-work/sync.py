#!/usr/bin/env python3
"""Copies the issues of one GitHub repository into a local file, for `rank.py` to rank. IT ONLY READS GITHUB.

    sync.py copy --source live|fake --repository NAME --allowlist FILE --out RECORDS.json [--log FILE]

THERE IS NO WAY TO WRITE TO GITHUB IN THIS FILE. Every request is made by one function, and that function sends GET
and nothing else. No code here builds a POST, PATCH, PUT or DELETE. What the output says about the requests is read
back from each request as it was built: its method, and whether it carried a body.

THE REPOSITORY MUST BE ON THE ALLOWLIST: a file with {"sandbox_repositories": ["owner/name"]}. --repository gives
the NAME ONLY, without the owner, and the owner is taken from the one allowlist entry with that name. So the owner's
name is on no command line, and it is in nothing this program prints or saves: the repository is written
[owner]/name. A repository that is not listed is not read.

What is copied for each issue AND pull request, open and closed, and nothing else:

    number             the issue's number in the repository
    title              cut to 100 characters. KEPT IN THE LOCAL FILE ONLY, for a person to read on screen. The
                       ranking never reads it
    state, state_reason  `state` (open or closed) and `state_reason` (completed, not_planned, reopened, duplicate,
                       or none). Any other value is kept as none
    pull, pull_merged  whether GitHub's answer has `pull_request` (GitHub lists pull requests among issues), and for
                       a pull request whether `pull_request.merged_at` is set
    native_blocked     GitHub's own count of what blocks the issue, from `issue_dependencies_summary`: `blocked_by`
                       and `total_blocked_by`. Kept as two numbers. Which issues they are is not in this answer and
                       is not asked for. Not known when GitHub's answer does not carry the field
    created_at, updated_at   rewritten in UTC to the second
    labels             the NAMES of the labels, cut to 50 characters, with every character that is not a letter a to
                       z, a digit, a space or one of . _ / ( ) ' : - replaced by a question mark. Labels whose name
                       has nothing left are counted
    assignees          NOT the people. Two facts from `assignees`: whether the token's own account is among them,
                       and how many others are. The account ids are compared and then dropped
    milestone          from `milestone`: its number, its `state` and its `due_on`. Not its title
    reactions          from `reactions`: the count of +1 and the total
    comments           how many comments the issue has. Kept and not used
    blocked_by         issue numbers read from lines of the text (`body`) that BEGIN with the words "Blocked by":
                       "Blocked by: #12", "Blocked by #3, #4 and #5", or the address of an issue or pull request of
                       the same repository. A line that begins so and holds anything else is COUNTED
                       (`blocked_by_unreadable`), so that the ranking can be cautious: "Blocked by: the vendor", or
                       an issue of another repository (owner/name#12), which cannot be looked up here. "Blocked by:
                       none" names no blocker and is not counted. NOT SEEN: the words in the middle of a sentence
                       ("this is still blocked by the vendor"), other words ("waiting on", "blokced by"), and
                       anything inside an HTML comment

NOT COPIED: the text of an issue (it is read for "Blocked by" lines and dropped), comments, people's names or ids,
milestone titles, the owner of the repository.

`copied_at` is when the copy was taken, by this computer's clock, in UTC. It is one time for the whole file.

A SNAPSHOT is one short code worked out from what GitHub returned about each of the repository's issues and pull
requests: its state and the reason for it, its title and its text (as checksums), its labels, who it is assigned to,
its milestone, its reactions, how many comments it has, when it was made and last changed, whether it is locked,
whether it is a pull request and when that was merged, and GitHub's own count of what blocks it. It leaves out
what GitHub may give differently from one answer to the next with nothing changed, such as an address with a
short-lived signature. THE FIRST REAL RUN SHOWED THAT IT MUST: a snapshot of everything GitHub returned differed
between two listings of a repository nobody had touched. They are listed twice: the records are made from the first listing, and the second is compared with it.
If the two differ, it is listed again, up to four times in all, until two listings in a row agree, and the records
are made from those two. The output says how many listings it took and where the earlier one differed. If no two in
a row agree, NOTHING IS SAVED: a ranking made from such a copy would not know it was already out of date. This copy
cannot be the cause: it sends only reads. The snapshot is saved in the records, so a later copy can be compared.

WHY IT LISTS AGAIN, AND CROSS-CHECKS. The first real runs, on 2026-12-02, were refused: the first listing of a run
held the repository's five issues and NONE of its three pull requests, with no error, and the listing a moment later
held all eight. So the list of pull requests is also asked for by itself, and the copy is refused if the list of
issues leaves one of them out. A token that may not read pull requests cannot make that check, and the output says so.

WHAT A SNAPSHOT CAN AND CANNOT SHOW. It covers the things listed above, for every issue and pull request this token
can see. It does not cover the words of comments, code, branches or another repository. Two equal snapshots show
that two listings agree.

--pretend-now TIME is for tests, and is refused against the real GitHub: it sets the clock `copied_at` is taken from.
--log FILE saves the output, also when the run is refused (but not when it is refused for its file names). The
output holds no title, no text, no person and no owner. --out must end in .json and --log in .txt, and --out is not
written over unless it is already a records file of this format.

For a live run the token comes from the environment variable GITHUB_TOKEN. It is not stored. It is sent in a header,
never in an address. The output is searched for it before it is shown. It needs to read issues, and to read pull
requests for the cross-check. It needs no right to write anything.

Exit codes: 0 the records were written; 1 refused and nothing written, or the token was found in the output, in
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
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

FORMAT = "github-next-work/1"
API = "https://api.github.com"
API_VERSION = "2022-11-28"
FULL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/(?!\.\.?$)[A-Za-z0-9._-]{1,100}")
REPO_NAME = re.compile(r"(?!\.\.?$)[A-Za-z0-9._-]{1,100}")
BLOCK_LINE = re.compile(r"[\s>*_~`#+-]*blocked[\s_*-]*by\b[\s*_`]*:?[\s*_`]*(.*)", re.I)      # the words at the start of the line, then the list
NOT_ANY = re.compile(r"(?:none|n/?a|nothing|nobody|no ?one|-+|\u2014|)", re.I)
HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
REASONS = ("completed", "not_planned", "reopened", "duplicate")
NUMBER = re.compile(r"#([1-9][0-9]{0,8})")
CREDENTIAL = re.compile(r"[A-Za-z0-9._~+/=-]{8,400}")
SAFE = re.compile(r"[^A-Za-z0-9 ._/()':-]")
PAGE, PAGES = 100, 10
MAX_BLOCKERS = 20
MAX_LISTINGS = 4               # the repository is listed until two listings in a row agree, and at most this many times
PAUSE_SECONDS = 2
TIMEOUT_SECONDS = 30
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"

LINES = []


class Refused(Exception):
    """Nothing was written. The message is the reason."""


def say(text=""):
    LINES.append(text)


def pause():
    time.sleep(PAUSE_SECONDS)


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


def word(text, limit=50):
    """A name someone chose in the repository (a label, a reason), made safe for a Markdown file: cut short, and every
    character that is not a letter, a digit, a space or one of . _ / ( ) ' : - replaced by a question mark."""
    cleaned = SAFE.sub("?", clean_line(text, limit)).strip()
    return cleaned if cleaned.replace("?", "").strip() else None


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0, tzinfo=None)


def in_utc(value):
    """One of GitHub's times, rewritten in UTC to the second, or None if it cannot be read."""
    for shape in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S.%f%z"):
        try:
            return datetime.datetime.strptime(value, shape).astimezone(datetime.timezone.utc).strftime(TIME_FORMAT)
        except (TypeError, ValueError, OverflowError):
            pass
    return None


def a_count(value, least=0):
    return isinstance(value, int) and not isinstance(value, bool) and least <= value < 10 ** 9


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
            raise Refused("could not reach GitHub (%s)" % type(getattr(err, "reason", err)).__name__)
        # A live answer carries, as its 3rd and 4th parts, the method of the request as it was built and whether it had a body.
        method, body = (answer[2], answer[3]) if len(answer) == 4 else ("GET (asked of the made-up GitHub)", False)
        self.sent.append((method, path, body))
        return answer[0], answer[1]

    def only_read(self):
        return bool(self.sent) and all(method.startswith("GET") and body is False for method, _, body in self.sent)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def default_opener():
    """What sends a real request: it follows no redirect, so the header with the token goes to GitHub only."""
    return urllib.request.build_opener(NoRedirect)


def make_live(opener=None):
    token = os.environ.get("GITHUB_TOKEN", "")
    if not token:
        raise Refused("the environment variable GITHUB_TOKEN is not set")
    if not CREDENTIAL.fullmatch(token):         # a stray space, quote or line ending would break the header, and the error would show the value
        raise Refused("the environment variable GITHUB_TOKEN holds a character that a token never has, such as a space, a quote or a line ending. Set it again")
    opener = opener or default_opener()

    def get(path, params=None):
        url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
        request = urllib.request.Request(url, method="GET")          # GET, and only GET. No body is ever attached
        request.add_header("Authorization", "Bearer %s" % token)      # in a header, never in the address
        request.add_header("Accept", "application/vnd.github+json")
        request.add_header("X-GitHub-Api-Version", API_VERSION)
        request.add_header("User-Agent", "github-next-work-skill")
        try:
            with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
                status, raw = response.status, response.read()
        except urllib.error.HTTPError as err:
            status, raw = err.code, b""              # what GitHub says in refusing is not read
            err.close()
        except (http.client.HTTPException, ValueError) as err:          # the error's own words are dropped: they can hold the header
            raise OSError(type(err).__name__) from None
        try:
            parsed = json.loads(raw.decode("utf-8")) if raw.strip() else {}
        except (ValueError, RecursionError):
            parsed = {}
        return status, parsed, request.get_method(), request.data is not None

    return Connection(get), [token]


# ---------------------------------------------------------------- reading GitHub


def full_name(path, name):
    """The owner/name of the one allowlist entry with this name. The owner's name goes no further than the requests."""
    try:
        with open(path, encoding="utf-8") as f:
            listed = json.load(f)["sandbox_repositories"]
        ok = isinstance(listed, list) and all(isinstance(row, str) and FULL_NAME.fullmatch(row) for row in listed)
    except (OSError, ValueError, KeyError, TypeError):
        ok = False
    if not ok:
        raise Refused("the allowlist could not be read. It is a file with {\"sandbox_repositories\": [\"owner/name\"]}")
    found = sorted(set(row for row in listed if row.split("/", 1)[1].casefold() == name.casefold()))
    if not found:
        raise Refused("no repository named %s is on the allowlist, so it is not read" % name)
    if len(found) > 1:
        raise Refused("the allowlist has %d repositories named %s, under different owners. This program is given the name only, and does not choose" % (len(found), name))
    return found[0]


def read_me(conn):
    status, body = conn.get("/user")
    if status == 401:
        raise Refused("GitHub rejected the token (401). Check GITHUB_TOKEN. A token also stops working when it expires")
    if status != 200 or not isinstance(body, dict) or not a_count(body.get("id"), 1):
        raise Refused("GitHub did not say which account this token belongs to (status %d), so \"mine\" cannot be told from \"someone else's\"" % status)
    return body["id"]


def read_repo(conn, full):
    status, body = conn.get("/repos/%s" % full)
    if status in (401, 403, 404):
        raise Refused("GitHub answered %d for the repository. It does not exist, or this token may not see it" % status)
    if status in (301, 302, 307, 308):
        raise Refused("GitHub redirected the request: the repository was renamed or moved, and this program does not follow it")
    if status != 200 or not isinstance(body, dict) or not isinstance(body.get("full_name"), str) or body["full_name"].casefold() != full.casefold() or not isinstance(body.get("has_issues"), bool):
        raise Refused("GitHub's answer for the repository could not be used (status %d)" % status)
    if not body["has_issues"]:
        raise Refused("the repository has issues switched off. It has no next issue")


def read_listing(conn, full):
    """Every issue and pull request of the repository as GitHub returns them now, OPEN AND CLOSED, and one short code for all."""
    rows = []
    for page in range(1, PAGES + 2):
        status, body = conn.get("/repos/%s/issues" % full, {"state": "all", "sort": "created", "direction": "asc", "per_page": str(PAGE), "page": str(page)})
        if status != 200 or not isinstance(body, list) or not all(isinstance(row, dict) and a_count(row.get("number"), 1) and row.get("state") in ("open", "closed") for row in body):
            raise Refused("GitHub did not give the repository's issues in a shape that can be used (status %d). Nothing is copied" % status)
        if not body:                 # read until a page comes back empty: a server that gives fewer than was asked for at a time is still read whole
            break
        rows += body
    else:
        raise Refused("the repository has more than %d pages of issues and pull requests, which is as many as this program reads. With some unread the copy would not be whole. Nothing is copied" % PAGES)
    if len(set(row["number"] for row in rows)) != len(rows):
        raise Refused("GitHub's listing gave one issue twice: the list changed while it was being read. Nothing is copied. Copy again")
    kept = {row["number"]: essence(row) for row in rows}
    code = hashlib.sha256(json.dumps(sorted(kept.items()), sort_keys=True, ensure_ascii=True).encode("utf-8")).hexdigest()[:16]
    return rows, code, kept


def essence(row):
    """What a snapshot holds of one issue: everything about it that a person could change in the repository, and
    nothing that GitHub may give differently from one answer to the next without anything having changed (an
    address with a short-lived signature, for one). Texts and titles are held as checksums."""
    def digest(value):
        return hashlib.sha256(value.encode("utf-8", "backslashreplace")).hexdigest()[:16] if isinstance(value, str) else None
    stone, likes, pull, summary = row.get("milestone"), row.get("reactions"), row.get("pull_request"), row.get("issue_dependencies_summary")
    return {"state": row.get("state"), "state_reason": row.get("state_reason"), "title": digest(row.get("title")), "body": digest(row.get("body")),
            "labels": sorted(str(label.get("name") if isinstance(label, dict) else label) for label in row.get("labels") or [] if isinstance(label, (dict, str))),
            "assignees": sorted(str(a.get("id")) for a in row.get("assignees") or [] if isinstance(a, dict)),
            "milestone": [stone.get("number"), stone.get("state"), stone.get("due_on")] if isinstance(stone, dict) else None,
            "reactions": [likes.get("+1"), likes.get("total_count")] if isinstance(likes, dict) else None, "comments": row.get("comments"), "created_at": row.get("created_at"),
            "updated_at": row.get("updated_at"), "locked": row.get("locked"), "pull_request": "pull_request" in row, "merged_at": pull.get("merged_at") if isinstance(pull, dict) else None,
            "blocked_by": [summary.get("blocked_by"), summary.get("total_blocked_by")] if isinstance(summary, dict) else None}


def differences(one, two):
    """Where two listings differ, by issue number and by the NAME of what differs. No value is given."""
    said = []
    for number in sorted(set(one) | set(two)):
        if number not in one or number not in two:
            said.append("#%d is in only one of the two" % number)
        elif one[number] != two[number]:
            said.append("#%d: %s" % (number, ", ".join(sorted(key for key in one[number] if one[number][key] != two[number].get(key)))))
    return "; ".join(said[:8]) + (" and %d more" % (len(said) - 8) if len(said) > 8 else "")


def read_pull_numbers(conn, full):
    """The numbers of the repository's pull requests, open and closed, asked for by themselves. None if this token may
    not read them."""
    found = []
    for page in range(1, PAGES + 2):
        status, body = conn.get("/repos/%s/pulls" % full, {"state": "all", "per_page": str(PAGE), "page": str(page)})
        if status in (403, 404):
            return None
        if status != 200 or not isinstance(body, list) or not all(isinstance(row, dict) and a_count(row.get("number"), 1) for row in body):
            raise Refused("GitHub did not give the repository's pull requests in a shape that can be used (status %d). Nothing is copied" % status)
        if not body:
            return sorted(set(found))
        found += [row["number"] for row in body]
    raise Refused("the repository has more than %d pages of pull requests, which is as many as this program reads. Nothing is copied" % PAGES)


def blockers_in(text, full):
    """The issue numbers named by "Blocked by" lines of a text, and how many such lines could not be read whole.

    A line counts when it BEGINS with the two words "blocked by", in any capitals, after any list mark, quote mark or
    emphasis. Characters that cannot be seen are taken out first, so a hidden character cannot hide the words. What
    is inside an HTML comment is not read. After the words, and a colon if there is one, the line is a list: numbers
    of this repository (#12) or addresses of its issues and pull requests, with commas, semicolons or "and" between.
    A line whose list says none ("none", "n/a", "nothing", "-") names no blocker and is not counted at all. Anything
    else in the list makes the line one that could not be read whole: it is counted, and the numbers that could be
    read on it are still kept."""
    found, unreadable = [], 0
    address = re.compile(r"https://github\.com/%s/(?:issues|pull)/([1-9][0-9]{0,8})(?:[/#?][^\s,;]*)?" % re.escape(full), re.I)
    text = HTML_COMMENT.sub(" ", text if isinstance(text, str) else "")
    for line in text.splitlines():
        line = "".join(ch for ch in line if not (unicodedata.category(ch) in ("Cf", "Cc") and ch != "\t"))
        match = BLOCK_LINE.fullmatch(line)
        if not match:
            continue
        rest = match.group(1).strip().rstrip(".").strip()
        if NOT_ANY.fullmatch(rest):
            continue
        bad = False
        for token in re.split(r"(?:[\s,;]+|\band\b)+", rest, flags=re.I):
            token = token.rstrip(".")
            number = NUMBER.fullmatch(token) or address.fullmatch(token)
            if number:
                found.append(int(number.group(1)))
            elif token:
                bad = True
        unreadable += bad
    named = sorted(set(found))
    if len(named) > MAX_BLOCKERS:
        named, unreadable = named[:MAX_BLOCKERS], unreadable + len(named) - MAX_BLOCKERS
    return named, min(unreadable, 1000)


def record_of(row, me, full):
    """One issue as it is kept."""
    number, unread = row["number"], []
    created = in_utc(row.get("created_at"))
    if created is None:
        raise Refused("GitHub's answer for #%d gives no time it was made that can be read. Nothing is copied" % number)
    who = row.get("assignees")
    if not isinstance(who, list) or not all(isinstance(a, dict) and a_count(a.get("id"), 1) for a in who):
        raise Refused("GitHub's answer about who #%d is assigned to could not be read, so it is not known whose it is. Nothing is copied" % number)
    labels = row.get("labels")
    if not isinstance(labels, list) or not all(isinstance(label, (dict, str)) for label in labels):
        raise Refused("GitHub's answer about the labels of #%d could not be read, so it is not known whether it is marked as blocked. Nothing is copied" % number)
    if not isinstance(row.get("body"), (str, type(None))):
        raise Refused("GitHub did not give the text of #%d in a shape that can be read, so it is not known whether it says it is blocked. Nothing is copied" % number)
    names = [word(label.get("name") if isinstance(label, dict) else label) for label in labels]
    stone = row.get("milestone")
    if stone is None:
        milestone = None
    elif isinstance(stone, dict) and a_count(stone.get("number"), 1) and stone.get("state") in ("open", "closed") and (stone.get("due_on") is None or in_utc(stone["due_on"])):
        milestone = {"number": stone["number"], "state": stone["state"], "due_on": in_utc(stone["due_on"]) if stone.get("due_on") else None}
    else:
        milestone = None
        unread.append("milestone")
    likes = row.get("reactions")
    if isinstance(likes, dict) and a_count(likes.get("+1")) and a_count(likes.get("total_count")):
        reactions = {"plus_one": likes["+1"], "total": likes["total_count"]}
    else:
        reactions = None
        unread.append("reactions")
    blocked_by, unreadable = blockers_in(row.get("body"), full)
    pull = row.get("pull_request") if "pull_request" in row else None
    summary = row.get("issue_dependencies_summary")
    if summary is None:
        native = None                               # GitHub's answer did not carry it: not known, and not guessed
    elif isinstance(summary, dict) and a_count(summary.get("blocked_by")) and a_count(summary.get("total_blocked_by")):
        native = {"open": summary["blocked_by"], "total": summary["total_blocked_by"]}
    else:
        native = None
        unread.append("dependencies")
    ids = set(a["id"] for a in who)
    return {"number": number, "title": clean_line(row.get("title"), 100), "state": row["state"], "state_reason": row["state_reason"] if row.get("state_reason") in REASONS else None,
            "pull": "pull_request" in row, "pull_merged": (isinstance(pull, dict) and in_utc(pull.get("merged_at")) is not None) if "pull_request" in row else None, "native_blocked": native, "created_at": created, "updated_at": in_utc(row.get("updated_at")), "labels": sorted(set(n for n in names if n)),
            "labels_unnamed": sum(1 for n in names if not n), "assignees": {"me": me in ids, "others": len(ids - {me})}, "milestone": milestone, "reactions": reactions,
            "comments": row["comments"] if a_count(row.get("comments")) else None, "blocked_by": blocked_by, "blocked_by_unreadable": unreadable, "unread": sorted(unread)}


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
        raise Refused("the records could not be written where --out says (%s). GitHub had been read by then, and nothing was changed there" % type(err).__name__)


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
    if same_file(args.out, args.allowlist) or (args.log and same_file(args.log, args.allowlist)):
        raise Refused("--out or --log names the allowlist. It is never written over")
    if args.log and os.path.lexists(args.log):
        try:
            with open(args.log, encoding="utf-8") as f:
                ok = f.read(40).startswith(("COPIED from GitHub", "\nREFUSED: "))
        except (OSError, ValueError):
            ok = False
        if not ok:
            raise Refused("--log names a file that is there already and is not a log of this program. It is not written over")
    if os.path.lexists(args.out):
        try:
            with open(args.out, encoding="utf-8") as f:
                ok = json.load(f).get("format") == FORMAT
        except (OSError, ValueError, AttributeError, RecursionError):
            ok = False
        if not ok:
            raise Refused("--out names a file that is there already and is not a records file of this format. It is not written over")


# ---------------------------------------------------------------- copy


def cmd_copy(args, conn, clock, owner):
    if not REPO_NAME.fullmatch(args.repository):
        raise Refused("the repository is given by its name only, without the owner: letters, digits, dots, hyphens and underscores")
    full = full_name(args.allowlist, args.repository)
    owner.append(full.split("/", 1)[0])
    name = full.split("/", 1)[1]
    me = read_me(conn)
    read_repo(conn, full)
    listings = []
    for attempt in range(1, MAX_LISTINGS + 1):          # until two listings in a row agree
        if attempt > 2:
            pause()
        listings.append(read_listing(conn, full))
        if attempt >= 2 and listings[-1][1] == listings[-2][1]:
            break
    else:
        raise Refused("THE REPOSITORY'S ISSUES WERE LISTED %d TIMES AND NO TWO LISTINGS IN A ROW AGREE (%s). The last two differ here: %s. This copy sends only reads, so it was not this copy: something is "
                      "changing the repository, or GitHub's answers are not settled. A ranking made from a copy that was already out of date would not say so, so nothing is saved. Copy again"
                      % (MAX_LISTINGS, ", ".join(code for _, code, _ in listings), differences(listings[-2][2], listings[-1][2])))
    rows, first, held = listings[-1]
    second = listings[-2][1]
    copied_at = clock().strftime(TIME_FORMAT)
    records = sorted((record_of(row, me, full) for row in rows), key=lambda r: r["number"])
    pulls = read_pull_numbers(conn, full)
    left_out = [n for n in pulls or [] if n not in held or not held[n]["pull_request"]]
    if left_out:
        raise Refused("THE LIST OF ISSUES LEAVES OUT %s, WHICH THE LIST OF PULL REQUESTS, ASKED FOR BY ITSELF, GIVES. GitHub lists pull requests among issues, and a list without them would make an issue "
                      "that waits for one look as if its blocker could not be found. Nothing is saved. Copy again" % ", ".join("#%d" % n for n in left_out))
    data = {"format": FORMAT, "repository": {"name": name}, "copied_at": copied_at, "snapshot": first, "listings": len(listings), "issues": records,
            "note": "Copied by sync.py. Titles are kept for a person to read on screen and are never read by the ranking. No texts, no people, no owner."}
    save_json(args.out, data)

    live = [r for r in records if r["state"] == "open" and not r["pull"]]
    say("COPIED from GitHub into a local file. GitHub was only read.")
    say("")
    say("Repository: [owner]/%s (the owner's name is on the allowlist and is not printed or saved)" % name)
    say("Copied at:  %s, by this computer's clock%s" % (copied_at, " (a made-up time, set by --pretend-now)" if args.pretend_now else ""))
    say("In the copy: %d (%d open issues, %d closed issues, %d pull requests)" % (len(records), len(live), sum(1 for r in records if r["state"] == "closed" and not r["pull"]), sum(1 for r in records if r["pull"])))
    say("  open issues with no milestone: %d. With a milestone that has no due date: %d. With no label: %d. Assigned to nobody: %d"
        % (sum(1 for r in live if r["milestone"] is None and "milestone" not in r["unread"]), sum(1 for r in live if r["milestone"] and r["milestone"]["due_on"] is None),
           sum(1 for r in live if not r["labels"]), sum(1 for r in live if not r["assignees"]["me"] and not r["assignees"]["others"])))
    say("  open issues whose text names a blocker: %d. With a \"blocked by\" line that could not be read: %d"
        % (sum(1 for r in live if r["blocked_by"]), sum(1 for r in live if r["blocked_by_unreadable"])))
    unread = sorted(set(u for r in records for u in r["unread"]))
    if unread:
        say("COULD NOT BE READ for %d of them, and recorded as not known: %s" % (sum(1 for r in records if r["unread"]), ", ".join(unread)))
    say("NOT copied: the texts, comments, people's names or ids, milestone titles. Titles are in the local file and are not in this output.")
    say("")
    if len(listings) > 2:
        say("IT TOOK %d LISTINGS TO GET TWO IN A ROW THAT AGREE. The earlier ones: %s." % (len(listings), ", ".join(code for _, code, _ in listings[:-2])))
        say("  Listing %d differed from listing %d here: %s." % (len(listings) - 2, len(listings) - 1, differences(listings[-3][2], listings[-2][2])))
        say("  Either the repository was changed at that moment, or GitHub's earlier answer was not whole. This copy sends only reads, so it was not this copy.")
        say("  THE RECORDS ARE OF THE LAST TWO LISTINGS, WHICH AGREE.")
    say("Snapshot of the repository's issues, listing %d:  %s" % (len(listings) - 1, second))
    say("Snapshot of the repository's issues, listing %d: %s" % (len(listings), first))
    say("The two are the same: the two listings agree, so no change to an issue or a pull request shows between them. (Had no two in a row agreed, nothing would have been saved.)")
    if pulls is None:
        say("NOT CROSS-CHECKED: this token may not read the list of pull requests, so it is not known that the list of issues holds every pull request.")
    else:
        say("Cross-check: the list of pull requests, asked for by itself, gives %d, and every one is in the copy as a pull request." % len(pulls))
    if conn.only_read():
        say("Requests sent to GitHub: %d. Every one was a GET with no body, which reads and cannot change anything." % len(conn.sent))
        say("  (%s)" % ("That is read back from each request as it was built, not assumed." if not any(m.endswith(")") for m, _, _ in conn.sent)
                         else "This is the made-up GitHub. For the real one the line above is read back from each request as built."))
    else:
        say("Requests sent to GitHub: %d. NOT EVERY ONE WAS A PLAIN GET: %s" % (len(conn.sent), ", ".join(sorted(set("%s%s" % (m, " with a body" if b else "") for m, _, b in conn.sent)))))
    shown = ["%s %s" % (method.split(" ")[0], path.replace(full, "{repository}")) for method, path, _ in conn.sent]
    for line in sorted(set(shown)):
        say("  %s  x%d" % (line, shown.count(line)))
    say("")
    say("Records written to the file given with --out: %s" % os.path.basename(args.out))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Copy a GitHub repository's issues into a local file. Reads only.")
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("copy")
    sub.add_argument("--source", choices=("live", "fake"), required=True)
    sub.add_argument("--repository", required=True, help="the repository's name, WITHOUT the owner")
    sub.add_argument("--allowlist", required=True)
    sub.add_argument("--out", required=True, help="the records file to write")
    sub.add_argument("--state", help="with --source fake: the folder that holds the made-up GitHub")
    sub.add_argument("--pretend-now", metavar="TIME", help="tests only, made-up GitHub only: the clock value for copied_at, as 2026-12-01T08:00:00Z")
    sub.add_argument("--log", help="also save the output here")
    args = parser.parse_args(argv)
    del LINES[:]
    secrets, code, log, places_refused, conn, owner = [], 0, args.log, True, None, []
    try:
        check_places(args)
        places_refused = False
        clock = now_utc
        if args.pretend_now:
            if args.source != "fake":
                raise Refused("--pretend-now is for the made-up GitHub only. A real copy is stamped with the real time")
            try:
                fixed = datetime.datetime.strptime(args.pretend_now, TIME_FORMAT)
            except ValueError:
                raise Refused("--pretend-now is a time such as 2026-12-01T08:00:00Z")
            clock = lambda: fixed  # noqa: E731
        if args.source == "fake":
            if not args.state:
                raise Refused("--source fake needs --state, the folder that holds the made-up GitHub")
            import fake_github
            fake = fake_github.FakeGitHub.open(args.state)
            conn = Connection(fake.get)
        else:
            conn, secrets = make_live()
        code = cmd_copy(args, conn, clock, owner)
    except Refused as refusal:
        if places_refused:
            log = None                              # a run refused for its file names writes to none of them
        say("")
        say("REFUSED: %s." % refusal)
        say("No records were written. Nothing was changed on GitHub: this command can only read.")
        say("Requests sent to GitHub before this refusal: %d." % (len(conn.sent) if conn is not None else 0))
        code = 1
    text = "\n".join(LINES)
    if any(secret and secret in text for secret in secrets):
        print("STOPPED: the token was found in the output, so the output was not shown or saved.")
        return 1
    if args.source == "live" and owner and re.search(r"(?i)(?<![A-Za-z0-9-])%s(?![A-Za-z0-9-])" % re.escape(owner[0]), text):
        print("STOPPED: the repository owner's name was found in the output, so the output was not shown or saved. The records, if written, are as they should be.")
        return 1
    if secrets:
        text += "\n\nThe output above was searched for the token: not found."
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
