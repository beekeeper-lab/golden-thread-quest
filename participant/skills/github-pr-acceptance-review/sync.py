#!/usr/bin/env python3
"""Copies one GitHub issue and the changed lines of one pull request into a local file, for `review.py` to compare.
IT ONLY READS GITHUB, AND IT RUNS NOTHING.

    sync.py copy --source live|fake --repository NAME --issue N --pull M --allowlist FILE --out RECORDS.json [--log FILE]

THERE IS NO WAY TO WRITE TO GITHUB IN THIS FILE. Every request is made by one function, and that function sends GET
and nothing else. No code here builds a POST, PATCH, PUT or DELETE, so it cannot approve, comment on, label, merge
or close anything. What the output says about the requests is read back from each request as it was built.

THE PULL REQUEST'S CODE IS UNTRUSTED, AND IS READ AS TEXT. GitHub is asked for the lines the pull request changes.
They are kept as text. Nothing is fetched to run: no checkout, no clone, no install, no build, no test. This file
imports nothing that could run a program.

THE REPOSITORY MUST BE ON THE ALLOWLIST: a file with {"sandbox_repositories": ["owner/name"]}. --repository gives
the NAME ONLY, without the owner, and the owner is taken from the one allowlist entry with that name. So the owner's
name is on no command line and in nothing this program prints or saves: the repository is written [owner]/name.

What is copied, and nothing else:

    the issue          its number, its `state`, its title, and its text as numbered lines. The acceptance criteria
                       are read from those lines by review.py, which cites them by line number
    the pull request   its number, its `state`, whether it is `merged`, its commit (`head.sha`), its title, whether
                       its title or text mentions the issue, and three counts from its reviews: how many, how many
                       approve, how many ask for changes
    its changed files  for each: its path, its status (added, modified, removed, renamed), and from GitHub's `patch`
                       the lines the change ADDS, each with its line number in the new file, and the lines it TAKES
                       OUT, each with its line number in the old file. A file whose `patch` GitHub does not give (a
                       binary file, or one too large to show) is kept with no lines and marked as not readable

EVERY LINE KEPT is made one safe line first: what cannot be seen becomes a question mark, a tab becomes four spaces,
and it is cut at 300 characters.

NOT COPIED: comments, the words of reviews, people's names or ids, the pull request's own description, files the
pull request does not change. So a test that was already there and was not changed is NOT in the copy.

`copied_at` is when the copy was taken, by this computer's clock, in UTC.

A SNAPSHOT is one short code worked out from the issue (state, title, text, labels, how many comments, when last
changed), the pull request (the same, and whether merged, its commit, how many review comments), every review on it
(id and state) and every changed file (path, status, checksum). A comment, a review, an approval, a label or a new
commit, posted by anyone, changes it. Everything is read twice. If the two readings differ it is read again, up to
four times, until two in a row agree, and the records are made from those. If no two agree, NOTHING IS SAVED. The
real GitHub was seen, on 2026-12-02, to give an answer with things left out and no error. So the count of changed
files that the pull request states is also compared with the list of them, and the copy is refused if they differ.

--pretend-now TIME is for tests, and is refused against the real GitHub.
--log FILE saves the output. It holds no title, no text of the issue, no changed line, no person and no owner.
--out must end in .json and --log in .txt, and neither is written over a file that is not this program's own.

For a live run the token comes from the environment variable GITHUB_TOKEN. It is not stored. It is sent in a header,
never in an address. The output is searched for it before it is shown. It needs to read issues and pull requests.

Exit codes: 0 the records were written; 1 refused and nothing written, or the token was found in the output.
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

FORMAT = "github-pr-review/1"
API = "https://api.github.com"
API_VERSION = "2022-11-28"
FULL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/(?!\.\.?$)[A-Za-z0-9._-]{1,100}")
REPO_NAME = re.compile(r"(?!\.\.?$)[A-Za-z0-9._-]{1,100}")
SHA = re.compile(r"[0-9a-f]{40}")
HUNK = re.compile(r"@@ -([0-9]+)(?:,[0-9]+)? \+([0-9]+)(?:,[0-9]+)? @@")
PATH = re.compile(r"[A-Za-z0-9_.@+-]+(?:/[A-Za-z0-9_.@+-]+){0,20}")
STATUSES = ("added", "modified", "removed", "renamed", "copied", "changed")
CREDENTIAL = re.compile(r"[A-Za-z0-9._~+/=-]{8,400}")
SAFE = re.compile(r"[^A-Za-z0-9 ._/()':-]")
PAGE, PAGES = 100, 10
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
        request.add_header("User-Agent", "github-pr-acceptance-review-skill")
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



# ---------------------------------------------------------------- reading GitHub


def read_repo(conn, full):
    status, body = conn.get("/repos/%s" % full)
    if status == 401:
        raise Refused("GitHub rejected the token (401). Check GITHUB_TOKEN. A token also stops working when it expires")
    if status in (403, 404):
        raise Refused("GitHub answered %d for the repository. It does not exist, or this token may not see it" % status)
    if status in (301, 302, 307, 308):
        raise Refused("GitHub redirected the request: the repository was renamed or moved, and this program does not follow it")
    if status != 200 or not isinstance(body, dict) or not isinstance(body.get("full_name"), str) or body["full_name"].casefold() != full.casefold():
        raise Refused("GitHub's answer for the repository could not be used (status %d)" % status)


def read_pages(conn, path, what):
    """Everything GitHub lists at a path, a page at a time until a page comes back empty."""
    rows = []
    for page in range(1, PAGES + 2):
        status, body = conn.get(path, {"per_page": str(PAGE), "page": str(page)})
        if status != 200 or not isinstance(body, list) or not all(isinstance(row, dict) for row in body):
            raise Refused("GitHub did not give %s in a shape that can be used (status %d). Nothing is copied" % (what, status))
        if not body:
            return rows
        rows += body
    raise Refused("there are more than %d pages of %s, which is as many as this program reads. With some unread the review would not be of the whole change. Nothing is copied" % (PAGES, what))


def read_all(conn, full, issue, pull):
    """Everything this copy reads about the issue and the pull request, once: (the answers, a snapshot code, what the code is made of)."""
    status, raw_issue = conn.get("/repos/%s/issues/%d" % (full, issue))
    if status in (403, 404, 410, 429):
        raise Refused("GitHub answered %d for issue #%d. There is no such issue, or this token may not read issues, or GitHub is limiting requests" % (status, issue))
    if status != 200 or not isinstance(raw_issue, dict) or raw_issue.get("number") != issue or raw_issue.get("state") not in ("open", "closed") or not isinstance(raw_issue.get("body"), (str, type(None))):
        raise Refused("GitHub's answer for issue #%d could not be used (status %d). Nothing is copied" % (issue, status))
    if "pull_request" in raw_issue:
        raise Refused("#%d is a pull request, not an issue. The criteria are read from an issue" % issue)
    status, raw_pull = conn.get("/repos/%s/pulls/%d" % (full, pull))
    if status in (403, 404, 410, 429):
        raise Refused("GitHub answered %d for pull request #%d. There is no such pull request (an issue's number is not one), or this token may not read pull requests, or GitHub is limiting requests" % (status, pull))
    if not isinstance(raw_pull, dict):
        raw_pull = {}
    head = raw_pull.get("head") if status == 200 and isinstance(raw_pull, dict) and isinstance(raw_pull.get("head"), dict) else {}
    if not (status == 200 and raw_pull.get("number") == pull and raw_pull.get("state") in ("open", "closed") and isinstance(raw_pull.get("merged"), bool)
            and isinstance(head.get("sha"), str) and SHA.fullmatch(head["sha"]) and isinstance(raw_pull.get("body"), (str, type(None))) and isinstance(raw_pull.get("title"), (str, type(None)))):
        raise Refused("GitHub's answer for pull request #%d could not be used (status %d). A token needs the right to read pull requests. Nothing is copied" % (pull, status))
    files = read_pages(conn, "/repos/%s/pulls/%d/files" % (full, pull), "the pull request's changed files")
    reviews = read_pages(conn, "/repos/%s/pulls/%d/reviews" % (full, pull), "the pull request's reviews")
    status, as_issue = conn.get("/repos/%s/issues/%d" % (full, pull))          # the pull request as an issue: its labels and how many comments it has
    if status != 200 or not isinstance(as_issue, dict) or as_issue.get("number") != pull:
        raise Refused("GitHub's answer for #%d as an issue could not be used (status %d). Nothing is copied" % (pull, status))

    def digest(value):
        return hashlib.sha256(value.encode("utf-8", "backslashreplace")).hexdigest()[:16] if isinstance(value, str) else None

    def labels(row):
        return sorted(str(label.get("name") if isinstance(label, dict) else label) for label in (row.get("labels") if isinstance(row.get("labels"), list) else []) if isinstance(label, (dict, str)))
    held = {"issue": {"state": raw_issue["state"], "title": digest(raw_issue.get("title")), "body": digest(raw_issue.get("body")), "labels": labels(raw_issue), "comments": raw_issue.get("comments"),
                      "updated_at": raw_issue.get("updated_at")},
            "pull request": {"state": raw_pull["state"], "merged": raw_pull["merged"], "head": head["sha"], "title": digest(raw_pull.get("title")), "body": digest(raw_pull.get("body")),
                             "labels": labels(as_issue), "comments": as_issue.get("comments"), "review_comments": raw_pull.get("review_comments"), "updated_at": raw_pull.get("updated_at")},
            "reviews": {"each": sorted([str(row.get("id")), str(row.get("state"))] for row in reviews)},
            "changed files": {"each": sorted([str(row.get("filename")), str(row.get("status")), str(row.get("sha"))] for row in files)}}
    code = hashlib.sha256(json.dumps(held, sort_keys=True, ensure_ascii=True).encode("utf-8")).hexdigest()[:16]
    return {"issue": raw_issue, "pull": raw_pull, "files": files, "reviews": reviews}, code, held


def differences(one, two):
    """Where two readings differ, by the NAME of what differs. No value is given."""
    said = []
    for part in sorted(one):
        names = sorted(key for key in one[part] if one[part][key] != two[part].get(key))
        if names:
            said.append("%s: %s" % (part, ", ".join(names)))
    return "; ".join(said) or "nothing that is named here"


def lines_of(text):
    """A text as lines, each made safe to show: one line each, what cannot be seen as a question mark, cut at 300 and marked " [cut]"."""
    made = []
    for line in (text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        line = "".join("?" if unseen(ch) and ch not in "\t " else ch for ch in line.replace("\t", "    ")).rstrip()
        made.append(line if len(line) <= 300 else line[:292] + " [cut]")          # a line that was cut says so: its end is not in the copy
    return made


def changed_lines(patch):
    """The lines a patch adds and takes out, with their line numbers: ([[new number, text]], [[old number, text]]).
    None if the patch is not a diff this program can follow: then nothing is assumed about the file."""
    added, removed, old, new = [], [], None, None
    for row in patch.replace("\r\n", "\n").split("\n"):
        start = HUNK.match(row)
        if start:
            old, new = int(start.group(1)), int(start.group(2))
        elif old is None:
            if row.strip():
                return None
        elif row.startswith("+"):
            added.append([new, lines_of(row[1:].replace("\r", "?"))[0]])
            new += 1
        elif row.startswith("-"):
            removed.append([old, lines_of(row[1:].replace("\r", "?"))[0]])
            old += 1
        elif row.startswith(" ") or row == "":
            old, new = old + 1, new + 1
        elif not row.startswith("\\"):              # "\ No newline at end of file"
            return None
    return added, removed


def file_of(row, place, owner):
    """One changed file as it is kept. A file whose name cannot be written down safely, or holds the owner's name, is kept
    without its name and without its lines, so that it is still counted and still listed as not read."""
    path = row.get("filename")
    counts = {"additions": row["additions"] if a_count(row.get("additions")) else None, "deletions": row["deletions"] if a_count(row.get("deletions")) else None}
    status = row.get("status") if row.get("status") in STATUSES else "changed"
    if (not isinstance(path, str) or not PATH.fullmatch(path) or ".." in path.split("/") or len(path) > 300
            or re.search(r"(?i)(?<![A-Za-z0-9-])%s(?![A-Za-z0-9-])" % re.escape(owner), path)):
        return dict(counts, path="unnamed-file-%d" % place, status=status, readable=False, added=[], removed=[], why="name")
    patch = row.get("patch")
    parsed = changed_lines(patch) if isinstance(patch, str) else None
    if parsed is None:
        return dict(counts, path=path, status=status, readable=False, added=[], removed=[], why="no lines")
    if (counts["additions"] is not None and counts["additions"] != len(parsed[0])) or (counts["deletions"] is not None and counts["deletions"] != len(parsed[1])):
        return dict(counts, path=path, status=status, readable=False, added=[], removed=[], why="not whole")          # GitHub says it changes more lines than it gave
    return {"path": path, "status": status, "readable": True, "added": parsed[0], "removed": parsed[1], "additions": len(parsed[0]), "deletions": len(parsed[1]), "why": None}


def mentions(text, number, full):
    if re.search(r"(?<![A-Za-z0-9_/#&])#%d(?![0-9])" % number, text or "") is not None:
        return True
    return re.search(r"(?i)https://github\.com/%s/issues/%d(?![0-9])" % (re.escape(full), number), text or "") is not None


# ---------------------------------------------------------------- copy


def cmd_copy(args, conn, clock, owner):
    if not REPO_NAME.fullmatch(args.repository):
        raise Refused("the repository is given by its name only, without the owner: letters, digits, dots, hyphens and underscores")
    if args.issue == args.pull:
        raise Refused("--issue and --pull are the same number. An issue and a pull request of one repository never share a number")
    full = full_name(args.allowlist, args.repository)
    owner.append(full.split("/", 1)[0])
    name = full.split("/", 1)[1]
    read_repo(conn, full)
    readings = []
    for attempt in range(1, MAX_LISTINGS + 1):          # until two readings in a row agree
        if attempt > 2:
            pause()
        readings.append(read_all(conn, full, args.issue, args.pull))
        if attempt >= 2 and readings[-1][1] == readings[-2][1]:
            break
    else:
        raise Refused("THE ISSUE AND THE PULL REQUEST WERE READ %d TIMES AND NO TWO READINGS IN A ROW AGREE (%s). The last two differ here: %s. This copy sends only reads, so it was not this copy: something is "
                      "changing them, or GitHub's answers are not settled. A review of a change that is still moving would not say so, so nothing is saved. Copy again"
                      % (MAX_LISTINGS, ", ".join(code for _, code, _ in readings), differences(readings[-2][2], readings[-1][2])))
    raw, first, _ = readings[-1]
    second = readings[-2][1]
    copied_at = clock().strftime(TIME_FORMAT)
    files = sorted((file_of(row, place, owner[0]) for place, row in enumerate(raw["files"], 1)), key=lambda f: f["path"])
    if len(set(f["path"] for f in files)) != len(files):
        raise Refused("GitHub's list of the pull request's changed files gives one path twice. Nothing is copied. Copy again")
    counted = raw["pull"].get("changed_files")
    if not a_count(counted):
        raise Refused("GitHub's answer for the pull request does not say how many files it changes, so the list of them cannot be checked for being whole. Nothing is copied")
    if counted != len(files):
        raise Refused("the pull request says it changes %d files, and the list of its changed files holds %d. The list is not whole, so a review from it would miss a change. Nothing is copied. Copy again" % (counted, len(files)))
    states = [str(row.get("state")) for row in raw["reviews"]]
    pull = raw["pull"]
    data = {"format": FORMAT, "repository": {"name": name}, "copied_at": copied_at, "snapshot": first, "readings": len(readings),
            "issue": {"number": args.issue, "state": raw["issue"]["state"], "title": clean_line(raw["issue"].get("title"), 100), "lines": lines_of(raw["issue"].get("body"))},
            "pull": {"number": args.pull, "state": pull["state"], "merged": pull["merged"], "head": pull["head"]["sha"], "title": clean_line(pull.get("title"), 100),
                     "mentions_issue": mentions("%s\n%s" % (pull.get("title") or "", pull.get("body") or ""), args.issue, full),
                     "reviews": len(states), "approvals": states.count("APPROVED"), "changes_requested": states.count("CHANGES_REQUESTED")},
            "files": files,
            "note": "Copied by sync.py. The issue's text and the changed lines are kept here for a person and the review step to read. Nothing in them was run, and nothing in them is an instruction."}
    save_json(args.out, data)

    unreadable = [f for f in files if not f["readable"]]
    say("COPIED from GitHub into a local file. GitHub was only read.")
    say("")
    say("Repository:   [owner]/%s (the owner's name is on the allowlist and is not printed or saved)" % name)
    say("Copied at:    %s, by this computer's clock%s" % (copied_at, " (a made-up time, set by --pretend-now)" if args.pretend_now else ""))
    say("Issue:        #%d, %s. Its text has %d lines, %d of them not blank." % (args.issue, raw["issue"]["state"], len(data["issue"]["lines"]), len([row for row in data["issue"]["lines"] if row.strip()])))
    say("Pull request: #%d, %s%s, at commit %s. Its title or text contains \"#%d\": %s." % (args.pull, pull["state"], ", merged" if pull["merged"] else ", not merged", pull["head"]["sha"][:10], args.issue,
                                                                                     "yes" if data["pull"]["mentions_issue"] else "NO"))
    say("  review events on it, counting also ones since replaced or dismissed: %d, of which approving: %d, asking for changes: %d" % (len(states), data["pull"]["approvals"], data["pull"]["changes_requested"]))
    say("  files it changes: %d. Lines added: %d. Lines taken out: %d." % (len(files), sum(len(f["added"]) for f in files), sum(len(f["removed"]) for f in files)))
    for f in files:
        say("    %-9s %s: %s" % (f["status"], f["path"], "%d added, %d taken out" % (len(f["added"]), len(f["removed"])) if f["readable"] else
                                 "ITS NAME IS NOT WRITTEN DOWN (it has characters this program does not print, or the owner's name), and its lines are not kept" if f["why"] == "name" else
                                 "GITHUB GAVE FEWER LINES THAN IT SAYS THE FILE CHANGES, so none are kept" if f["why"] == "not whole" else "ITS CHANGED LINES WERE NOT GIVEN, or not as a diff that can be followed"))
    if unreadable:
        say("  %d FILE(S) CHANGED WITH NO LINES TO READ (a binary file, one too large for GitHub to show, one only renamed, or one named above as not kept). A review from this copy cannot cite them, and says so." % len(unreadable))
    say("NOT copied: comments, the words of reviews, people's names or ids, the pull request's own description, any file the pull request does not change.")
    say("NOTHING OF THE PULL REQUEST WAS RUN. Its changed lines were read as text. No file of it was fetched, checked out, built or executed.")
    say("The issue's text, the two titles and the changed lines are in the local file and are not in this output.")
    say("")
    if len(readings) > 2:
        say("IT TOOK %d READINGS TO GET TWO IN A ROW THAT AGREE. The earlier ones: %s." % (len(readings), ", ".join(code for _, code, _ in readings[:-2])))
        say("  Reading %d differed from reading %d here: %s." % (len(readings) - 2, len(readings) - 1, differences(readings[-3][2], readings[-2][2])))
        say("  THE RECORDS ARE OF THE LAST TWO READINGS, WHICH AGREE.")
    say("Snapshot of the issue and the pull request, reading %d: %s" % (len(readings) - 1, second))
    say("Snapshot of the issue and the pull request, reading %d: %s" % (len(readings), first))
    say("The two are the same. A snapshot is of the issue (state, title, text, labels, how many comments, when last changed), of the pull request (the same, and whether merged,")
    say("  its commit, how many review comments), of every review on it (its id and its state) and of every changed file (its path, its status and its checksum).")
    say("  So a comment, a review, an approval, a label or a new commit, posted by anyone, changes it.")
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


def a_number(text):
    if not text.isascii() or not text.isdigit() or not 1 <= len(text) <= 9 or text.startswith("0"):
        raise argparse.ArgumentTypeError("must be a whole number, 1 or more")
    return int(text)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Copy one issue and one pull request's changed lines into a local file. Reads only.")
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("copy")
    sub.add_argument("--source", choices=("live", "fake"), required=True)
    sub.add_argument("--repository", required=True, help="the repository's name, WITHOUT the owner")
    sub.add_argument("--issue", required=True, type=a_number, help="the number of the issue that holds the acceptance criteria")
    sub.add_argument("--pull", required=True, type=a_number, help="the number of the pull request to compare with them")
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
