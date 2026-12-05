#!/usr/bin/env python3
"""Maps each piece of local work to its GitHub repository and issue number, and accounts for every item in exactly one state.

    reconcile.py report --source live|fake --work WORK.json --rules RULES.json --allowlist ALLOWLIST.json
                        --as-of 2026-12-01T12:00:00Z --out REPORT.md [--state DIR]

IT ONLY READS GITHUB. Every request is a GET with no body. It follows no redirect. It changes nothing on GitHub and
it never rewrites the work file: a mapping that is wrong is for a person to correct.

THE WORK FILE is a person's list of local work, and where each piece is recorded as belonging:

    {"format": "github-local-work/1",
     "items": [{"id": "W-01", "repository": "shop", "number": 12, "checked_at": "2026-11-28T09:00:00Z"}]}

  `repository` is a repository's name WITHOUT its owner. The owner comes from the allowlist and is written [owner].
  `checked_at` is when the item was last checked against GitHub. It is what "stale" is measured from.

THE SEVEN STATES. Each item is given the FIRST of these that fits it, and no other:

    1 unmapped         the item records no repository and number, or one that cannot be read
    2 failed to fetch  GitHub could not be asked about it, or did not give the issue. This includes an item whose
                       repository is not on the allowlist: GitHub is not asked, and the repository is not named
    3 missing          GitHub answered that there is no such issue (404), or that it is gone (410)
    4 moved            GitHub answered with a redirect, as it does for an issue that was transferred
    5 closed           the issue is there, and it is closed
    6 stale            the issue is open, and the item's last check is MORE than the limit before --as-of (exactly the
                       limit is not stale), or has no readable time
    7 mapped           none of the above

  GitHub numbers pull requests with issues. A number that is a pull request is given a state like an issue, and the
  report says what it is. Two items may record the same issue: each is counted once, and each names the other.
  An item given an earlier state whose last check is also over the limit says so on its line.
  The order is the tool's own. "Mapped" is what is left: it is the state to trust least.

THE CHECK THAT COMES FIRST. Before anything is written, the tool checks that the items given a state are the items
of the work file, each once; that the counts sum to the number of items; and that each item's state is the one its
kept facts give (whether GitHub was asked, the status it answered with, open or closed, over the limit or not)
when the state is worked out a second time by a separate piece of the tool. If the check fails there is no report.
It checks the tool against itself. It cannot tell whether GitHub's answer was true, or whether a mapping is right.

A MOVED ISSUE. GitHub answers a request for a transferred issue with a redirect to its new address. This tool reads
that address and STOPS: it does not ask the new place anything. Any redirect for an issue is reported as "moved". If the new repository is on the allowlist, the
report names it (as [owner]/name) and the new number. If it is not, or GitHub gives the new place as a number and
not a name, the report says so and names nothing. The item is an exception until a person corrects the work file.

WHAT IS NEVER WRITTEN: an issue's title or text, a person, the owner's name, the name of a repository that is not on
the allowlist, or anything GitHub says in refusing. An error class is one of a fixed list of this program's own
words. Before a file is written, everything about to be written is searched for the token and the owner's name.

THREE FILES are written, the second and third beside the first and named after it:
    REPORT.md             the report
    REPORT.log.md         one numbered line for every request, with the kind of answer. Each exception cites its line
    REPORT.history.json   one row of counts for every time of asking (--as-of), for the trend

THE SAME WORK FILE, RULES, ANSWERS FROM GITHUB, --as-of AND HISTORY GIVE THE SAME REPORT, byte for byte. No clock is
read: the time is the one given with --as-of. A second run with the same --as-of replaces its own history row.

Exit codes: 0 the three files were written. 1 refused or stopped, and nothing was written.
"""
import argparse
import datetime
import hashlib
import http.client
import json
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

WORK_FORMAT = "github-local-work/1"
RULES_FORMAT = "github-reconciliation-rules/1"
HISTORY_FORMAT = "github-reconciliation-history/1"
API = "https://api.github.com"
API_VERSION = "2022-11-28"
FULL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/(?!\.\.?$)[A-Za-z0-9._-]{1,100}")
REPO_NAME = re.compile(r"(?!\.\.?$)[A-Za-z0-9._-]{1,100}")
ITEM_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,39}")
CREDENTIAL = re.compile(r"[A-Za-z0-9._~+/=-]{8,400}")
TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
MOVED_BY_NAME = re.compile(r"https://api\.github\.com/repos/([A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9._-]{1,100})/issues/([1-9][0-9]{0,8})")
MOVED_BY_ID = re.compile(r"https://api\.github\.com/repositories/[0-9]{1,12}/issues/([1-9][0-9]{0,8})")
TIMEOUT_SECONDS = 30
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
MAX_ITEMS = 500
TREND_ROWS = 5

STATES = ("unmapped", "failed to fetch", "missing", "moved", "closed", "stale", "mapped")
MEANING = {"unmapped": "The item records no repository and number, or one that cannot be read.",
           "failed to fetch": "GitHub could not be asked about it, or did not give the issue. Whether the issue is there, open or closed is not known.",
           "missing": "GitHub answered that there is no such issue, or that it is gone.",
           "moved": "GitHub answered with a redirect, as it does for an issue that was transferred. The redirect was not followed.",
           "closed": "The issue is there, and it is closed.",
           "stale": "The issue is open, and the item's last check is more than the limit before this report, or has no time that can be read.",
           "mapped": "None of the above: the issue is there and open, and the item was checked within the limit."}
# The error classes. Each is this program's own words: nothing GitHub says in refusing is read or repeated.
E_NOT_LISTED = "repository not on the allowlist (not asked)"
E_REPO = "the repository itself could not be read (%s)"
E_FORBIDDEN = "not permitted (403)"
E_RATE = "rate limited (429)"
E_SERVER = "server error (5xx)"
E_NO_ANSWER = "no answer (the request failed or timed out)"
E_NOT_ISSUE = "answered 200 with something that is not this issue"
E_OTHER = "unexpected status (%d)"
E_REPO_MOVED = "the repository itself answered with a redirect (not followed)"
REDIRECTS = (301, 302, 307, 308)
NEXT_LATER = "Run the report again later. Nothing is known about the item until then."
NEXT = {E_FORBIDDEN: "Check that the token may read this repository's issues. GitHub also answers 403 when too much was asked in a short time: if that is the cause, run the report again later.",
        E_RATE: NEXT_LATER, E_SERVER: NEXT_LATER, E_NO_ANSWER: NEXT_LATER,
        E_NOT_ISSUE: "Run the report again. If it happens again, the fault is in how this tool reads GitHub: tell whoever looks after it."}
NEXT_OTHER = "Run the report again. If the status is the same, it is not a passing fault: tell whoever looks after this tool."
SAFE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}")
OWN_HEADS = ("# Reconciliation report", "# Fetch log")

LINES = []


class Refused(Exception):
    """Nothing was written. The message is the reason."""


def say(text=""):
    LINES.append(text)


def a_count(value, least=0):
    return isinstance(value, int) and not isinstance(value, bool) and least <= value < 10 ** 9


def a_time(text):
    """A time written as 2026-12-01T12:00:00Z, or None."""
    if not isinstance(text, str) or not TIME.fullmatch(text):
        return None
    try:
        return datetime.datetime.strptime(text, TIME_FORMAT)
    except ValueError:
        return None


def no_repeats(pairs):
    found = {}
    for key, value in pairs:
        if key in found:
            raise ValueError("a name is there twice")
        found[key] = value
    return found


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f, object_pairs_hook=no_repeats)


def file_sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# ---------------------------------------------------------------- the connection: reads only


class Connection:
    """Every request goes through `get` and is written down. There is no other method."""

    def __init__(self, get):
        self._get = get
        self.sent = []

    def get(self, path):
        """(status, body, where a redirect points). A request that gets no answer gives status 0."""
        try:
            answer = self._get(path)
        except (OSError, TimeoutError):
            self.sent.append(("?", path, None))
            return 0, {}, None
        # A live answer carries, as its 4th and 5th parts, the method of the request as it was built and whether it had a body.
        method, body = (answer[3], answer[4]) if len(answer) == 5 else ("GET (asked of the made-up GitHub)", False)
        self.sent.append((method, path, body))
        return answer[0], answer[1], answer[2]

    def only_read(self):
        return all(method.startswith("GET") and body is False for method, _, body in self.sent if method != "?")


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

    def get(path):
        request = urllib.request.Request(API + path, method="GET")          # GET, and only GET. No body is ever attached
        request.add_header("Authorization", "Bearer %s" % token)      # in a header, never in the address
        request.add_header("Accept", "application/vnd.github+json")
        request.add_header("X-GitHub-Api-Version", API_VERSION)
        request.add_header("User-Agent", "github-reconciliation-report-skill")
        where = None
        try:
            with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
                status, raw = response.status, response.read()
        except urllib.error.HTTPError as err:
            status, raw = err.code, b""              # what GitHub says in refusing is not read
            if status in (301, 302, 307, 308):
                where = err.headers.get("Location") if err.headers is not None else None          # the one thing read from a redirect
            err.close()
        except (http.client.HTTPException, ValueError) as err:          # the error's own words are dropped: they can hold the header
            raise OSError(type(err).__name__) from None
        try:
            parsed = json.loads(raw.decode("utf-8")) if raw.strip() else {}
        except (ValueError, RecursionError):
            parsed = {}
        return status, parsed, where, request.get_method(), request.data is not None

    return Connection(get), [token]


def allowlist(path):
    """The repositories that may be read: {name, lower case: owner/name}. A name listed under two owners is refused."""
    try:
        listed = read_json(path)["sandbox_repositories"]
        ok = isinstance(listed, list) and all(isinstance(row, str) and FULL_NAME.fullmatch(row) for row in listed)
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        ok = False
    if not ok:
        raise Refused("the allowlist could not be read. It is a file with {\"sandbox_repositories\": [\"owner/name\"]}")
    found = {}
    for row in sorted(set(listed)):
        name = row.split("/", 1)[1].casefold()
        if name in found and found[name].casefold() != row.casefold():
            raise Refused("the allowlist has two repositories named %s, under different owners. The work file gives the name only, and this program does not choose" % row.split("/", 1)[1])
        found[name] = row
    return found


# ---------------------------------------------------------------- the inputs


def load_rules(path):
    try:
        data = read_json(path)
        ok = isinstance(data, dict) and set(data) <= {"format", "stale_after_days", "note"} and data["format"] == RULES_FORMAT and a_count(data["stale_after_days"], 1) and data["stale_after_days"] <= 3650
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        ok = False
    if not ok:
        raise Refused("the rules file cannot be read as rules of format %s. It holds stale_after_days, a whole number of days from 1 to 3650" % RULES_FORMAT)
    return data["stale_after_days"]


def load_work(path):
    """The items of the work file, in its order. The file must be a list this program can COUNT: each item has an
    identifier, and no identifier is there twice. What an item says about its repository and number may be anything:
    an item whose mapping cannot be read is still an item, and is counted as unmapped."""
    try:
        data = read_json(path)
        items = data["items"]
        ok = isinstance(data, dict) and data["format"] == WORK_FORMAT and isinstance(items, list) and all(isinstance(row, dict) for row in items)
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        ok = False
    if not ok:
        raise Refused("the work file cannot be read as work of format %s: {\"format\": ..., \"items\": [{\"id\": ..., \"repository\": ..., \"number\": ..., \"checked_at\": ...}]}" % WORK_FORMAT)
    if not items:
        raise Refused("the work file has no items, so there is nothing to account for")
    if len(items) > MAX_ITEMS:
        raise Refused("the work file has %d items, and this program asks GitHub about at most %d in one run" % (len(items), MAX_ITEMS))
    seen = set()
    for place, row in enumerate(items, 1):
        if not isinstance(row.get("id"), str) or not ITEM_ID.fullmatch(row["id"]):
            raise Refused("item %d of the work file has no identifier this program can write down (letters, digits, dots, hyphens and underscores, at most 40). "
                          "An item that cannot be named cannot be accounted for, so nothing is reported" % place)
        if row["id"].casefold() in seen:
            raise Refused("the identifier %s is in the work file twice. Two items under one name cannot each be counted once, so nothing is reported" % row["id"])
        seen.add(row["id"].casefold())
    return items


# ---------------------------------------------------------------- what is found for one item


def days_and_hours(seconds, exact=False):
    days, hours = int(seconds // 86400), int(seconds % 86400 // 3600)
    words = "%d day%s %d hour%s" % (days, "" if days == 1 else "s", hours, "" if hours == 1 else "s")
    if exact:          # within an hour of the limit, hours alone would read as "on the limit"
        minutes, rest = int(seconds % 3600 // 60), int(seconds % 60)
        words += " %d minute%s %d second%s" % (minutes, "" if minutes == 1 else "s", rest, "" if rest == 1 else "s")
    return words


def state_from_facts(f):
    """The state, worked out a second time, from the bare facts kept for an item: what the work file recorded, whether
    GitHub was asked, the status it answered with, and whether it said open or closed. Used only by the check."""
    if f["repository"] is None or f["number"] is None:
        return "unmapped"
    if not f["asked"]:
        return "failed to fetch"
    if f["status"] in REDIRECTS:
        return "moved"
    if f["status"] in (404, 410):
        return "missing"
    if f["status"] != 200 or f["issue_state"] not in ("open", "closed"):
        return "failed to fetch"
    if f["issue_state"] == "closed":
        return "closed"
    return "stale" if f["over"] else "mapped"


class Run:
    """One reconciliation: everything worked out from the work file, the rules, the allowlist and GitHub's answers."""

    def __init__(self, conn, items, limit_days, allowed, as_of):
        self.conn, self.items, self.limit_days, self.allowed, self.as_of = conn, items, limit_days, allowed, as_of
        self.log, self.repos, self.found = [], {}, []
        self.ages = {row["id"]: self.age(row) for row in items}          # every item's time is read before GitHub is asked anything
        for row in items:
            self.found.append(self.one(row))
        by_issue = {}
        for f in self.found:
            if f["repository"] is not None and f["number"] is not None and f["listed"]:
                by_issue.setdefault((f["repository"].casefold(), f["number"]), []).append(f["id"])
        for f in self.found:
            if f["repository"] is not None and f["number"] is not None and f["listed"]:
                f["shared_with"] = [other for other in by_issue[(f["repository"].casefold(), f["number"])] if other != f["id"]]

    def ask(self, path, shown):
        status, body, where = self.conn.get(path)
        self.log.append({"line": len(self.log) + 1, "path": shown, "status": status, "answer": None})
        return status, body, where, self.log[-1]

    def repo(self, name):
        """Whether a repository can be read at all, asked once: (owner/name or None, error class or None, log line, next action, whether GitHub refused)."""
        key = name.casefold()
        if key not in self.repos:
            full = self.allowed.get(key)
            if full is None:
                self.repos[key] = (None, E_NOT_LISTED, None, "Add the repository to the allowlist if it should be read, or correct the item. Running the report again will not change this.", False)
            else:
                status, body, _, entry = self.ask("/repos/%s" % full, "/repos/[owner]/%s" % full.split("/", 1)[1])
                if status == 401:
                    raise Refused("GitHub rejected the token (401). Check GITHUB_TOKEN. A token also stops working when it expires")
                good = status == 200 and isinstance(body, dict) and isinstance(body.get("full_name"), str) and body["full_name"].casefold() == full.casefold()
                if good:
                    entry["answer"] = "the repository"
                    self.repos[key] = (full, None, entry["line"], None, False)
                elif status in REDIRECTS:
                    entry["answer"] = "a redirect (%d), not followed" % status
                    self.repos[key] = (full, E_REPO_MOVED, entry["line"], "Check the repository's name on the allowlist: it may have been renamed or transferred. Running the report again will not change this.", False)
                else:
                    entry["answer"] = self.error_class(status)
                    what_next = NEXT_LATER if status == 0 or status == 429 or 500 <= status <= 599 else "Check the repository's name on the allowlist, and that the token may read it."
                    self.repos[key] = (full, E_REPO % self.error_class(status), entry["line"], what_next, status not in (0, 200))
        return self.repos[key]

    @staticmethod
    def error_class(status):
        if status == 0:
            return E_NO_ANSWER
        if status == 403:
            return E_FORBIDDEN
        if status == 429:
            return E_RATE
        if 500 <= status <= 599:
            return E_SERVER
        if status == 200:
            return E_NOT_ISSUE
        if status in (404, 410):
            return "not there (%d)" % status
        return E_OTHER % status

    def age(self, row):
        """How old the item's last check is: (seconds or None, the words for it)."""
        checked = a_time(row.get("checked_at"))
        if checked is None:
            return None, "unknown: the item has no time of last check that can be read"
        seconds = (self.as_of - checked).total_seconds()
        if seconds < 0:
            raise Refused("item %s was last checked at %s, which is AFTER the time this report is asked for (%s). The time given with --as-of is wrong, or the work file is, so nothing is reported"
                          % (row["id"], row["checked_at"], self.as_of.strftime(TIME_FORMAT)))
        limit = self.limit_days * 86400
        return seconds, days_and_hours(seconds, exact=limit < seconds < limit + 3600)

    def one(self, row):
        made = {"id": row["id"], "state": None, "repository": None, "number": None, "reason": None, "error_class": None, "next": None, "log": None, "also": [], "kind": None,
                "age": None, "age_words": None, "over": None, "shared_with": [], "listed": True, "asked": False, "status": None, "issue_state": None, "said_no": False}
        name, number = row.get("repository"), row.get("number")
        if name is None and number is None:
            return dict(made, state="unmapped", reason="The item records no repository and no issue number.", next="Find the issue this work belongs to, or open one, and record its repository and number in the work file.")
        if not isinstance(name, str) or not REPO_NAME.fullmatch(name) or not a_count(number, 1):
            what = ("a repository and no issue number" if isinstance(name, str) and REPO_NAME.fullmatch(name) and number is None else
                    "an issue number and no repository" if name is None and a_count(number, 1) else "a repository or a number that cannot be read as one (a name without its owner, and a whole number of 1 or more)")
            return dict(made, state="unmapped", reason="The item records %s." % what, next="Correct the item in the work file so that it gives a repository's name and a whole issue number.")
        made["repository"], made["number"] = name, number
        made["age"], made["age_words"] = self.ages[row["id"]]
        made["over"] = made["age"] is None or made["age"] > self.limit_days * 86400
        old = "Its last check is older than the limit (%s, limit %d days)." % (made["age_words"], self.limit_days) if made["age"] is not None else "It has no time of last check that can be read."
        unknown = [old + " Whether the issue is open is not known."] if made["over"] else []
        full, problem, line, what_next, said_no = self.repo(name)
        if problem:
            return dict(made, state="failed to fetch", error_class=problem, log=line, also=unknown, listed=full is not None, said_no=said_no,
                        reason="GitHub was not asked about this issue: %s." % ("its repository is not on the allowlist. The repository is not named in this report" if full is None else "its repository could not be read"),
                        next=what_next)
        short = full.split("/", 1)[1]
        made["repository"] = short
        status, body, where, entry = self.ask("/repos/%s/issues/%d" % (full, number), "/repos/[owner]/%s/issues/%d" % (short, number))
        made["log"], made["asked"], made["status"] = entry["line"], True, status
        if status == 401:
            raise Refused("GitHub rejected the token (401). Check GITHUB_TOKEN. A token also stops working when it expires")
        if status in REDIRECTS:
            entry["answer"] = "a redirect (%d), not followed" % status
            return dict(made, state="moved", also=unknown, **self.moved(where, short, number, status))
        if status in (404, 410):
            entry["answer"] = "not there (%d)" % status
            return dict(made, state="missing", also=unknown,
                        reason="GitHub answered %d: %s." % (status, "there is no issue with this number in the repository, or this token may not see it" if status == 404 else "the issue was deleted"),
                        next="Check the number in the work file. If the issue was deleted, record where the work belongs now.")
        here = "/repos/%s" % full.casefold()
        good = (status == 200 and isinstance(body, dict) and a_count(body.get("number"), 1) and body["number"] == number and body.get("state") in ("open", "closed")
                and isinstance(body.get("repository_url"), str) and body["repository_url"].casefold().endswith(here))
        if not good:
            cls = self.error_class(status)
            entry["answer"] = cls
            return dict(made, state="failed to fetch", error_class=cls, also=unknown, said_no=status not in (0, 200),
                        reason="GitHub %s." % ("answered, and the answer is not the issue that was asked for" if status == 200 else "gave no answer" if status == 0 else "did not give the issue"),
                        next=NEXT.get(cls, NEXT_OTHER))
        made["issue_state"] = body["state"]
        made["kind"] = "pull request" if "pull_request" in body else "issue"
        entry["answer"] = "%s, %s" % ("a pull request" if made["kind"] == "pull request" else "an issue", body["state"])
        if body["state"] == "closed":
            why = body.get("state_reason") if body.get("state_reason") in ("completed", "not_planned", "duplicate") else None
            merged = made["kind"] == "pull request" and isinstance(body.get("pull_request"), dict) and body["pull_request"].get("merged_at") is not None
            how = ("as merged" if merged else "without being merged") if made["kind"] == "pull request" else {"completed": "as completed", "not_planned": "as not planned", "duplicate": "as a duplicate", None: "with no reason recorded"}[why]
            return dict(made, state="closed", also=[old + " It would be stale if the issue were open."] if made["over"] else [], reason="The %s is closed, %s." % (made["kind"], how),
                        next="If the local work is finished, mark it so. If it is not, the issue was closed without it: reopen it, or record where the work belongs now.")
        if made["over"]:
            return dict(made, state="stale", reason="The issue is open, and the item was last checked more than %d days before this report." % self.limit_days if made["age"] is not None
                        else "The issue is open, and the item has no time of last check that can be read, so its age cannot be worked out.",
                        next="Look at the issue again, confirm the work still belongs to it, and record the time of that check in the work file.")
        return dict(made, state="mapped")

    def moved(self, where, short, number, status):
        """What a redirect says, without following it."""
        by_name = MOVED_BY_NAME.fullmatch(where) if isinstance(where, str) else None
        by_id = MOVED_BY_ID.fullmatch(where) if isinstance(where, str) else None
        lead = "GitHub answered with a redirect (%d), which is how it answers for an issue that was transferred.%s" % (status, " This status means a temporary redirect, so it may not be a transfer." if status in (302, 307) else "")
        next_words = "Open the issue in a browser to see where it lives now, confirm the work belongs there, and correct the item in the work file. This tool does not rewrite a mapping."
        listed = {full.casefold(): full for full in self.allowed.values()}
        if by_name and by_name.group(1).casefold() in listed:
            new = listed[by_name.group(1).casefold()].split("/", 1)[1]          # as the allowlist spells it, not as the redirect does
            new_number = int(by_name.group(2))
            if new.casefold() == short.casefold() and new_number == number:
                return {"reason": lead + " It points back to this same repository and number, so it does not say where the issue lives. It was not followed.", "next": next_words}
            return {"reason": lead + " It points to `[owner]/%s` number %d%s. That repository is on the allowlist, so it is named. It was not asked anything."
                              % (new, new_number, ", which is this same repository under another number" if new.casefold() == short.casefold() else ""),
                    "next": "Confirm that the work belongs to `[owner]/%s` #%d, and correct the item in the work file. This tool does not rewrite a mapping." % (new, new_number)}
        if by_name:
            return {"reason": lead + " It points to a repository that is NOT on the allowlist. It is not named here, and it was not asked anything.", "next": next_words}
        if by_id:
            return {"reason": lead + " It gives the new repository as a number and not a name, and the issue's new number as %d. Finding the name would take a request to the new place, which is not made."
                              % int(by_id.group(1)), "next": next_words}
        return {"reason": lead + " Where it points could not be read as the address of an issue. It is not written here.", "next": next_words}

    def counts(self):
        return [(state, sum(1 for f in self.found if f["state"] == state)) for state in STATES]

    def check(self):
        """The check that comes first. Returns what would make the report wrong, as words: an empty list if nothing."""
        wrong = []
        if [f["id"] for f in self.found] != [row["id"] for row in self.items]:
            wrong.append("the items given a state are not the items of the work file, each once and in order")
        if any(f["state"] not in STATES for f in self.found):
            wrong.append("an item has no state, or one that is not on the list")
        if sum(n for _, n in self.counts()) != len(self.items):
            wrong.append("the counts of the states do not sum to the number of items")
        for f in self.found:
            if f["state"] != state_from_facts(f):
                wrong.append("item %s is given a state that is not the one its kept facts give when worked out a second time" % f["id"])
            elif f["state"] == "mapped" and not (f["kind"] and f["log"] is not None and f["listed"]):
                wrong.append("mapped item %s has no repository and number that GitHub confirmed" % f["id"])
            elif f["state"] != "mapped" and not (f["reason"] and f["next"]):
                wrong.append("item %s is an exception with no reason or no next action" % f["id"])
            elif (f["state"] == "failed to fetch" and not f["error_class"]) or (f["state"] == "stale" and not f["age_words"]):
                wrong.append("item %s is failed with no error class, or stale with no age" % f["id"])
        return wrong

    def mark(self, *codes):
        """A short code for this run: the inputs and every answer's kind."""
        held = {"inputs": list(codes), "as_of": self.as_of.strftime(TIME_FORMAT), "log": [[e["path"], e["status"], e["answer"]] for e in self.log],
                "found": [[f["id"], f["state"], f["reason"]] for f in self.found]}
        return hashlib.sha256(json.dumps(held, sort_keys=True).encode("utf-8")).hexdigest()[:16]


# ---------------------------------------------------------------- writing


def load_history(path):
    if not os.path.lexists(path):
        return []
    try:
        data = read_json(path)
        rows = data["rows"]
        ok = (data["format"] == HISTORY_FORMAT and isinstance(rows, list) and all(isinstance(row, dict) and a_time(row["as_of"]) and a_count(row["total"]) and isinstance(row["run_mark"], str)
              and re.fullmatch(r"[0-9a-f]{16}", row["run_mark"]) and isinstance(row["work"], str) and re.fullmatch(r"[0-9a-f]{8}", row["work"])
              and isinstance(row["counts"], dict) and set(row["counts"]) == set(STATES) and all(a_count(n) for n in row["counts"].values())
              and isinstance(row["states"], dict) and len(row["states"]) == row["total"] and all(isinstance(k, str) and ITEM_ID.fullmatch(k) and v in STATES for k, v in row["states"].items())
              and all(sum(1 for v in row["states"].values() if v == state) == n for state, n in row["counts"].items())
              for row in rows) and len(set(row["as_of"] for row in rows)) == len(rows))
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        ok = False
    if not ok:
        raise Refused("the history file beside the report is there and cannot be read as a history of this program. It is not written over. Move it away, or name another report with --out")
    return rows


def shown_name(path):
    """A file's name, if it is safe to write into a report. A name is the one piece of free text a person hands this tool."""
    name = os.path.basename(path)
    return name if SAFE_NAME.fullmatch(name) else "(name not shown: it holds a character this report does not write)"


def write_log(run, name, mark, as_of, source):
    out = ["# Fetch log · run mark `%s`" % mark, "",
           "**Written by a tool. Do not edit this file.** Every request `%s` sent to %s for the report as of %s, in order. Each was built as a GET with no body." % ("reconcile.py", source, as_of),
           "A line gives the address with the owner written `[owner]`, the status, and what kind of answer came back, in this program's own words.",
           "No title, text or person is here, nothing GitHub said in refusing, and no address a redirect pointed to.", "",
           "| Line | Request | Status | The answer |", "|---|---|---|---|"]
    for e in run.log:
        out.append("| L%03d | `GET %s` | %s | %s |" % (e["line"], e["path"], "none" if e["status"] == 0 else str(e["status"]), e["answer"]))
    out += ["", "%d requests. The report beside this file is `%s`, and carries the same run mark." % (len(run.log), name)]
    return "\n".join(out) + "\n"


def write_report(run, mark, source, work_name, log_name, rows, previous, work_code):
    out = []
    w = out.append
    as_of, total, counts = run.as_of.strftime(TIME_FORMAT), len(run.items), run.counts()
    repos = sorted(set(found[0].split("/", 1)[1] for found in run.repos.values() if found[0]))
    w("# Reconciliation report · local work against GitHub")
    w("")
    w("**Written by a tool. Do not edit this file.** As of %s. Source: %s." % (as_of, source))
    w("Work file: `%s` (%d item%s, code `%s`). Repositories asked: %s. No title, no text and no person is in this report. Run mark: `%s`; the fetch log beside this report carries the same."
      % (work_name, total, "" if total == 1 else "s", work_code, ", ".join("`[owner]/%s`" % r for r in repos) or "none", mark))
    w("")
    w("## 1. The check that comes first")
    w("")
    w("- Items considered: **%d**. That is every item of the work file. Nothing else is counted, and nothing in the file is left out." % total)
    w("- Items given a state: **%d**. Each has exactly one." % len(run.found))
    w("- The counts of the states: %s = **%d**." % (" + ".join(str(n) for _, n in counts), sum(n for _, n in counts)))
    w("- **CHECK: %d = %d. PASSED.** The items given a state are the items of the work file, each once, and each item's state is the one its kept facts give when worked out a second time." % (sum(n for _, n in counts), total))
    w("  The facts kept for an item: what the work file records, whether GitHub was asked, the status it answered with, open or closed, and over the limit or not.")
    w("  This check is made before the report is written. If it failed there would be no report. It checks the tool against itself. It cannot tell whether GitHub's answer was true, or a mapping right.")
    w("")
    w("## 2. The count of each state")
    w("")
    w("An item is given the first state in this order that fits it, and no other.")
    w("")
    w("| | State | Items | What it means |")
    w("|---|---|---|---|")
    for place, (state, n) in enumerate(counts, 1):
        w("| %d | %s | **%d** | %s |" % (place, state, n, MEANING[state]))
    w("| | **All** | **%d** | |" % total)
    w("")
    w("**Seven states, where the quest this was built for names five.** `missing` is kept apart from `failed to fetch`, and `moved` from `closed`: each needs a different next action.")
    w("`mapped` is what is left when nothing else fits, so it is the state to trust least: see section 6.")
    also = [f for f in run.found if f["also"]]
    if also:
        w("")
        w("%d item%s given an earlier state %s also over the limit for stale. Each says so on its line below." % (len(also), "" if len(also) == 1 else "s", "is" if len(also) == 1 else "are"))
    w("")
    w("## 3. Mapped items: %d" % dict(counts)["mapped"])
    w("")
    mapped = [f for f in run.found if f["state"] == "mapped"]
    if mapped:
        w("| Item | Repository | Number | It is | Last checked | Log |")
        w("|---|---|---|---|---|---|")
        for f in mapped:
            w("| %s | `[owner]/%s` | #%d | an open %s | %s before this report | L%03d |" % (f["id"], f["repository"], f["number"], f["kind"], f["age_words"], f["log"]))
        w("")
        for f in mapped:
            if f["shared_with"]:
                w("- %s points to the same issue as %s. Each is counted once: two pieces of work may belong to one issue. If one is a copy of the other, the work file needs correcting."
                  % (f["id"], ", ".join(f["shared_with"])))
        if any(f["kind"] == "pull request" for f in mapped):
            w("- An item marked \"pull request\" points to a number that is a pull request, not an issue. GitHub numbers them together. It is counted by its state, like an issue.")
        w("- \"Mapped\" says the issue is there, open, and checked within the limit. It does not say the work belongs to it.")
    else:
        w("None.")
    w("")
    w("## 4. Every exception: %d" % (total - len(mapped)))
    for state in STATES[:-1]:
        rows_of = [f for f in run.found if f["state"] == state]
        w("")
        w("### %s: %d" % (state.capitalize(), len(rows_of)))
        w("")
        if not rows_of:
            w("None.")
        for f in rows_of:
            w("- **%s**%s" % (f["id"], "" if f["repository"] is None else " · recorded as `[owner]/%s` #%d" % (f["repository"], f["number"]) if f["listed"]
                              else " · recorded as number #%d of a repository that is not on the allowlist" % f["number"]))
            w("  - Reason: %s" % f["reason"])
            if state == "failed to fetch":
                w("  - Error class: **%s**.%s" % (f["error_class"], " What GitHub said in refusing is not repeated here." if f["said_no"] else ""))
            if state == "stale":
                w("  - Age: **%s**. Limit: **%d days**." % (f["age_words"], run.limit_days))
            if state == "closed" and f["kind"] == "pull request":
                w("  - It is a pull request, not an issue. GitHub numbers them together.")
            for words in f["also"]:
                w("  - Also: %s" % words)
            if f["shared_with"]:
                w("  - Also recorded by: %s." % ", ".join(f["shared_with"]))
            w("  - Next: %s" % f["next"])
            w("  - Log: %s." % ("line L%03d of `%s`" % (f["log"], log_name) if f["log"] is not None else "none. GitHub was not asked about this item"))
    w("")
    w("## 5. The trend")
    w("")
    w("One row for each time of asking kept in the history file beside this report. The last %d up to this one. A count that climbs is the thing to look at." % TREND_ROWS)
    w("The history belongs to this report's file name. A row with another work-file code was made from a different list, and its counts are not comparable.")
    w("")
    w("| As of | Work file code | Total | %s | Run mark |" % " | ".join(STATES))
    w("|---|---|---|%s---|" % ("---|" * len(STATES)))
    for row in rows:
        w("| %s | `%s` | %d | %s | `%s`%s |" % (row["as_of"], row["work"], row["total"], " | ".join(str(row["counts"][state]) for state in STATES), row["run_mark"], " (this report)" if row["as_of"] == as_of else ""))
    w("")
    if previous is None:
        w("Items whose state changed since the row before: there is no row before this one.")
    elif previous["work"] != work_code:
        w("Items whose state changed since the row before (%s): not compared. That row was made from a different work file." % previous["as_of"])
    else:
        changed = [(f["id"], previous["states"].get(f["id"]), f["state"]) for f in run.found if previous["states"].get(f["id"]) != f["state"]]
        if not changed:
            w("Items whose state changed since the row before (%s): none." % previous["as_of"])
        else:
            w("Items whose state changed since the row before (%s): %d." % (previous["as_of"], len(changed)))
            w("")
            for item, was, now in changed:
                w("- %s: %s, now %s." % (item, was or "not in that report", now))
    w("")
    w("## 6. What this report cannot tell")
    w("")
    w("- Whether a mapping is RIGHT. \"Mapped\" means the issue exists, is open, and was checked within the limit. It does not mean the work belongs to that issue.")
    w("  A record that points to the wrong open issue is \"mapped\". So is anything this tool does not test for. It is the easiest state to hide a problem in.")
    w("- Anything about an item whose fetch failed, beyond that it failed. A day with many failures hides what those items would have been.")
    w("- Whether a redirect was a transfer. Any redirect for an issue is reported as \"moved\". Where the issue lives now is named only if the redirect names a repository on the allowlist.")
    w("- Issues on GitHub that no item of the work file points to. Only the work file's items are considered.")
    w("- Whether a 404 means the issue never existed, was moved somewhere this token cannot see, or is hidden from this token.")
    w("- Whether a 403 means the token may not read the issue, or that too much was asked in a short time. GitHub uses it for both.")
    w("- Whether the times are true. Ages are measured from each item's recorded time of last check to the time given with --as-of. Neither is checked against a clock.")
    w("- Anything that changed on GitHub after the requests were sent.")
    return "\n".join(out) + "\n"


def same_file(a, b):
    try:
        if os.path.samefile(a, b):
            return True
    except OSError:
        pass
    a, b = (unicodedata.normalize("NFC", os.path.realpath(p)).casefold() for p in (a, b))
    return a == b


def places(args):
    """The three files this run writes. None may be a file this run reads, or a file that is there and is not this program's."""
    name = os.path.basename(args.out)
    if not SAFE_NAME.fullmatch(name) or not name.endswith(".md") or name.endswith(".log.md") or len(name) > 60:
        raise Refused("--out names the report. Its file name must end in .md (and not in .log.md), and hold only letters, digits, dots, hyphens and underscores, at most 60")
    base = args.out[:-3]
    log, history = base + ".log.md", base + ".history.json"
    for path in (args.out, log, history):
        if any(same_file(path, read) for read in (args.work, args.rules, args.allowlist)):
            raise Refused("--out names a file this run reads, or one beside it would be. The work file, the rules and the allowlist are never written over")
    for path, head in ((args.out, OWN_HEADS[0]), (log, OWN_HEADS[1])):
        if os.path.lexists(path):
            try:
                with open(path, encoding="utf-8") as f:
                    lines = f.read(400).split("\n")
                ok = not os.path.islink(path) and len(lines) > 2 and lines[0].startswith(head + " · ") and lines[1] == "" and lines[2].startswith("**Written by a tool. Do not edit this file.**")
            except (OSError, ValueError):
                ok = False
            if not ok:
                raise Refused("the file %s is there already and was not written by this program. It is not written over" % os.path.basename(path))
    folder = os.path.dirname(os.path.abspath(args.out))
    if not os.path.isdir(folder) or not os.access(folder, os.W_OK):
        raise Refused("the folder --out names is not there, or cannot be written to")
    return log, history


def write_all(files):
    """All of the files, or none: each is written beside its place first, then they are moved in. If a move fails, those already moved are put back as they were."""
    made, done = [], []
    try:
        for path, text in files:
            tmp = "%s.%d.tmp" % (path, os.getpid())
            with open(tmp, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            made.append((tmp, path))
        for tmp, path in made:
            old = None
            if os.path.lexists(path):
                with open(path, "rb") as f:
                    old = f.read()
            os.replace(tmp, path)
            done.append((path, old))
    except OSError as err:
        left = []
        for path, old in done:
            try:
                if old is None:
                    os.remove(path)
                else:
                    with open(path, "wb") as f:
                        f.write(old)
            except OSError:
                left.append(os.path.basename(path))
        for tmp, _ in made:
            try:
                os.remove(tmp)
            except OSError:
                pass
        raise Refused("a file could not be written where --out says (%s)%s" % (type(err).__name__, "" if not left else ". THESE COULD NOT BE PUT BACK AS THEY WERE: " + ", ".join(left)))


def whole_word(owner):
    return re.compile(r"(?i)(?<![A-Za-z0-9])%s(?![A-Za-z0-9])" % re.escape(owner))


def guard_owner(args, items, allowed):
    """Before GitHub is asked anything: the owner's name must not be in anything a person handed this run that the report will write."""
    try:
        with open(os.path.abspath(__file__), encoding="utf-8") as f:
            own_text = f.read()
    except OSError:
        own_text = ""
    for owner in sorted(set(full.split("/", 1)[0] for full in allowed.values())):
        found = whole_word(owner)
        if found.search(own_text):
            raise Refused("an owner on the allowlist has a name that is also a word of this report's own text, so the name cannot be kept out of the report. This tool cannot report on that owner's repositories")
        if any(found.search(full.split("/", 1)[1]) for full in allowed.values()):
            raise Refused("a repository on the allowlist has its owner's name in its own name, so the owner's name cannot be kept out of the report")
        if any(found.search(row["id"]) for row in items):
            raise Refused("an item's identifier holds the name of a repository's owner, which this report never writes. Change the identifier in the work file")
        if found.search(os.path.basename(args.work)) or found.search(os.path.basename(args.out)):
            raise Refused("the name of the work file or of --out holds the name of a repository's owner, which this report never writes. Rename the file")


def cmd_report(args, conn, source):
    """Everything worked out, and nothing written: the three files as (path, text)."""
    as_of = a_time(args.as_of)
    if as_of is None:
        raise Refused("--as-of is the time the report is asked for, written as 2026-12-01T12:00:00Z")
    log_path, history_path = places(args)
    limit, allowed, items = load_rules(args.rules), allowlist(args.allowlist), load_work(args.work)
    history = load_history(history_path)
    guard_owner(args, items, allowed)
    run = Run(conn, items, limit, allowed, as_of)
    wrong = run.check()
    if wrong:
        raise Refused("THE CHECK THAT COMES FIRST FAILED: %s. This is a fault in the tool, not in the work file. No report is written" % "; ".join(wrong))
    if not conn.only_read():
        raise Refused("a request was sent that was not a plain GET. No report is written")
    work_sha = file_sha(args.work)
    mark = run.mark(work_sha, file_sha(args.rules), file_sha(args.allowlist))
    stamp = as_of.strftime(TIME_FORMAT)
    row = {"as_of": stamp, "total": len(items), "counts": dict(run.counts()), "run_mark": mark, "work": work_sha[:8], "states": {f["id"]: f["state"] for f in run.found}}
    history = sorted([r for r in history if r["as_of"] != stamp] + [row], key=lambda r: r["as_of"])
    upto = [r for r in history if r["as_of"] <= stamp]
    report = write_report(run, mark, source, shown_name(args.work), os.path.basename(log_path), upto[-TREND_ROWS:], upto[-2] if len(upto) > 1 else None, work_sha[:8])
    log = write_log(run, os.path.basename(args.out), mark, stamp, source.split(";")[0])

    counts = run.counts()
    say("RECONCILED the work file against GitHub. GitHub was only read, and the work file was not changed.")
    say("As of %s. Source: %s. Limit for stale: %d days." % (stamp, source, limit))
    say("CHECK: %s = %d, and the work file has %d items. PASSED." % (" + ".join(str(n) for _, n in counts), sum(n for _, n in counts), len(items)))
    for state, n in counts:
        say("  %-16s %d" % (state, n))
    say("Requests sent to GitHub: %d. Each was built as a GET with no body: this tool builds no other kind. No redirect was followed." % len(conn.sent))
    say("Run mark: %s" % mark)
    say("sha256 of the report:  %s" % hashlib.sha256(report.encode("utf-8")).hexdigest())
    say("sha256 of the log:     %s" % hashlib.sha256(log.encode("utf-8")).hexdigest())
    say("Written: %s, %s, %s" % (os.path.basename(args.out), os.path.basename(log_path), os.path.basename(history_path)))
    return [(args.out, report), (log_path, log), (history_path, json.dumps({"format": HISTORY_FORMAT, "rows": history}, indent=1, sort_keys=True) + "\n")]


def main(argv=None):
    parser = argparse.ArgumentParser(description="Map local work to GitHub issues and account for every item in one state. Reads only.")
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("report")
    sub.add_argument("--source", choices=("live", "fake"), required=True)
    sub.add_argument("--work", required=True, help="the list of local work")
    sub.add_argument("--rules", required=True, help="the rules file: the limit for stale, in days")
    sub.add_argument("--allowlist", required=True)
    sub.add_argument("--as-of", required=True, metavar="TIME", help="the time the report is asked for, as 2026-12-01T12:00:00Z. Ages are measured to it. No clock is read")
    sub.add_argument("--out", required=True, help="the report to write. Its log and history are written beside it")
    sub.add_argument("--state", help="with --source fake: the folder that holds the made-up GitHub")
    args = parser.parse_args(argv)
    del LINES[:]
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    secrets, code, conn = [], 0, None
    try:
        if args.source == "fake":
            if not args.state:
                raise Refused("--source fake needs --state, the folder that holds the made-up GitHub")
            import fake_github
            conn, source = Connection(fake_github.FakeGitHub.open(args.state).get), "the made-up GitHub; every item here is made up"
        else:
            conn, secrets = make_live()
            source = "GitHub"
        files = cmd_report(args, conn, source)
        # Everything about to be written or printed is searched BEFORE any file is written.
        held = "\n".join(LINES) + "".join(text for _, text in files)
        try:
            owners = sorted(set(full.split("/", 1)[0] for full in allowlist(args.allowlist).values()))
        except Refused:
            owners = []
        if any(secret and secret in held for secret in secrets):
            print("STOPPED: the token was found in what was about to be written. Nothing was written. Tell whoever looks after this tool.")
            return 1
        if any(whole_word(owner).search(held) for owner in owners):
            print("STOPPED: a repository owner's name was found in what was about to be written. Nothing was written. Tell whoever looks after this tool.")
            return 1
        write_all(files)
    except Refused as refusal:
        del LINES[:]
        say("REFUSED: %s." % refusal)
        say("Nothing was written. Nothing was changed on GitHub: this command can only read.")
        say("Requests sent to GitHub before this refusal: %d." % (len(conn.sent) if conn is not None else 0))
        code = 1
        if any(secret and secret in "\n".join(LINES) for secret in secrets):
            print("REFUSED. The reason is not shown, because it held the token.")
            return 1
    print("\n".join(LINES))
    return code


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.exit(main())
