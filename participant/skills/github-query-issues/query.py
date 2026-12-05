#!/usr/bin/env python3
"""Runs one saved query against a GitHub repository's issues, fetches EVERY page, and says whether what it saved is
all of it. IT ONLY READS.

    query.py list --config QUERIES.yaml
    query.py run  --config QUERIES.yaml --query NAME --repository-file FILE --source live|fake --out RESULT.json
                  --work DIR [--set NAME=VALUE ...] [--resume] [--log FILE] [--fixture FILE] [--fault NAME=N]

THE QUERIES ARE NOT IN THIS FILE. They are in the configuration file, each with a name and a purpose. Changing a
query, adding one, or changing the page size means editing that file and nothing here.

A QUERY IS NAMED FILTERS, NOT SEARCH TEXT. A saved query may set: `label`, `milestone`, `project`, `assignee`,
`state` and `updated_since`. This tool builds GitHub's search text from them, so a saved query cannot reach another
repository or ask for anything the file does not show:

    repo:OWNER/NAME is:issue [label:"..."] [milestone:"..."] [project:OWNER/N] [assignee:...] [state:...] [updated:>=DATE]

`project` is a project's NUMBER; the owner is taken from the repository. `assignee` is a login, or @me for the
account whose token it is. `state` is open or closed; left out, both are asked for. `updated_since` is a date, or a
blank written {name} and declared under `parameters`; its value is given with --set name=2026-11-01.

THE REPOSITORY IS NOT IN THE CONFIGURATION. It is in a small file of its own, {"repository": "owner/name"}, named
with --repository-file, so that the owner's name need not be in anything that is shared. THE OWNER'S NAME IS PUT
INTO THE REQUEST AND INTO NOTHING THIS TOOL SHOWS OR SAVES: where the repository or the search text is shown, in the
output, the log, the result, it is written [owner]. (The --work folder's file of kept pages holds a checksum of
the search text. Someone who guesses the owner's name could confirm the guess from it. Keep that folder private.)

WHAT A RUN DOES. It asks GitHub's search for the issues a page at a time, oldest first, until GitHub gives no link
to a further page. Every page states a total. The result file is written ONLY IF ALL OF THESE HOLD:
    every page was answered and readable, and none said its results were incomplete;
    the last page gave no link to a further page;
    every page stated the SAME total;
    no issue came twice;
    every item is an issue, not a pull request, and belongs to the repository asked for;
    the number of issues equals the total GitHub stated.
Otherwise the run is INCOMPLETE: no result file is written, and the exit code is 2.

HOW IT KNOWS PAGINATION ENDED. Not by a short page, and not by an empty one. It ended when a page comes with no
`rel="next"` link in its Link header: that is GitHub's word for "no more". The total is the second, independent
check on that word: if GitHub says "no more" and fewer issues arrived than it stated, that is a MISMATCH and a
failure, not a result.

NOTHING THAT LOOKS LIKE A RESULT IS LEFT BY AN INCOMPLETE RUN. Pages are gathered in memory. The result is written
to a temporary file beside the place it is going and moved there in one step, only at the end. If an OLDER result is
already at that place it is left as it was, and an INCOMPLETE run's output says it is older and is not this run's.
(A run that is REFUSED before GitHub is asked says only that no result was written: look at the file's own time.)

RESUMING. If a page FAILS (no answer, a server error, a rate limit) after at least one page was answered, the pages
that arrived are kept in the --work folder, in a file named NAME.INCOMPLETE.json whose first lines say it is not a
result. `run --resume` reads that file and asks again from the page that failed, and only if: it is for the same
query, sent the same way to the same GitHub (real or made-up), with the same page size; its FIRST page was read at
most 15 minutes ago, however often the run has been resumed since; and GitHub still states the same total. Then
every check above is made over all the pages together. A result joined this way says so, in capitals, and records
when its first page was read. THE KEPT FILE IS NOT PROTECTED: whoever can write in the --work folder can change it,
and what is checked is its shape. A page whose answer said "incomplete", or could not be read, is resumable too. A run that ends INCOMPLETE for any other reason
(a mismatch, an issue twice, a changed total) keeps nothing to resume: it must be run again from the start.

WHAT IS SAVED FOR EACH ISSUE, and nothing else: its number, its id, its state, and the times it was created and
last updated. Titles, bodies, labels and people are other people's text: this tool does not show or save them.

WHAT "COMPLETE" DOES NOT MEAN.
  - It does not mean nothing changed on GitHub while the pages were read. If one issue left the query and another
    joined it during the run, the total would be the same on every page and the number saved would equal it, with
    one issue missing and one extra, or one counted that should not be. A resumed run widens that window.
  - GitHub's search is an index. A new or just-changed issue can take a moment to appear in it or leave it.
  - Search gives at most 1000 results. A query that matches more is INCOMPLETE, always, and says so.
  - The total is GitHub's count of what the search matches for THIS token. Issues the token may not see are not in
    it, and nothing here can tell.

REQUESTS. One kind, built in one place:  GET /search/issues  with the search text, the order, the page size and the
page number. There is no code path that builds any other request. A search changes nothing on GitHub. ON THIS
COMPUTER the tool writes the files named with --out and --log and one file in --work; it refuses to write them over
each other, the configuration or the repository file.

WHAT THE TOOL CHECKS OF EACH ISSUE AGAINST THE QUERY: that it is an issue, of this repository, and, if the query asks
for a state, in that state. It cannot check the label, the milestone, the project or the assignee, because it does
not keep them: there it takes GitHub's word.

A PROJECT OR A LOGIN GITHUB DOES NOT KNOW. For a login GitHub refuses the search, and the run is INCOMPLETE. For a
project number that does not exist, or a project this token may not see, GitHub may answer with ZERO and no
complaint. So "the query matches nothing" for a project query means "nothing this token can see on a project of
that number", and cannot tell an empty board from one that is out of sight.

--fixture and --fault are for the made-up GitHub (--source fake) and are refused against the real one.
--log FILE saves the output.

For a live run the token comes from the environment variable GITHUB_TOKEN. It is not stored. The output is searched
for it before it is shown.

Exit codes: 0 complete, and the result was written (a query that matches nothing is complete, with zero issues);
1 refused before anything was asked of GitHub, or a credential was found in the output; 2 INCOMPLETE, no result
written. 2 is also what the tool ends with if it stops on something it did not foresee, and what a command line it
cannot read ends with, before anything is asked. The line to read is the one that begins RESULT: or REFUSED:.
"""
import argparse
import datetime
import hashlib
import http.client
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

FORMAT = "github-query-issues/1"
PARTIAL_FORMAT = "github-query-issues/not-a-result/1"
CONFIG_FORMAT = "github-saved-queries/1"
API = "https://api.github.com"
SEARCH_PATH = "/search/issues"
SEARCH_CAP = 1000              # GitHub's search gives no more results than this for one query
RESUME_MINUTES = 15
NOT_TEXT_IN_YAML = ("null", "~", "true", "false", "yes", "no", "on", "off", "y", "n")
NAME = re.compile(r"[a-z][a-z0-9-]{0,40}")
REPOSITORY = re.compile(r"([A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?)/([A-Za-z0-9._-]{1,100})")
LOGIN = re.compile(r"@me|[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?")
PLAIN = re.compile(r"[^\"\\\x00-\x1f\x7f]{1,100}")         # a label's or a milestone's name: one line, no double quote, no backslash
BLANK = re.compile(r"\{([a-z][a-z0-9-]{0,40})\}")
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
FILTERS = ("label", "milestone", "project", "assignee", "state", "updated_since")
KINDS = ("date",)
OWNER_MARK = "[owner]"
UNSEEN = re.compile("[\\x00-\\x1f\\x7f-\\xa0\\u00ad\\u034f\\u061c\\u115f\\u1160\\u200b-\\u200f\\u2028\\u2029\\u202a-\\u202e\\u2060-\\u2069\\u2800\\u3164\\ufeff\\U000e0000-\\U000e007f]")

LINES = []


class Refused(Exception):
    """Nothing was asked of GitHub. The message is the reason."""


class Incomplete(Exception):
    """GitHub was asked, and what came back is not known to be all of it. The message is the reason. `pages` holds the
    pages that had been answered in full by then; `total` what GitHub had stated; `failed_page` the page that failed,
    if the failure was a page not arriving, which is the one kind of failure a run can be resumed after."""

    def __init__(self, reason, pages=None, total=None, failed_page=None):
        Exception.__init__(self, reason)
        self.pages, self.total, self.failed_page = pages or [], total, failed_page


def say(text=""):
    LINES.append(text)


def shown(text, limit=60):
    """Text from a file name or a file's contents, made safe to print on one line."""
    return "".join("?" if UNSEEN.match(ch) else ch for ch in str(text))[:limit]


def plural(count, word):
    return "%d %s%s" % (count, word, "" if count == 1 else "s")


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)


def stamp(moment):
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- the configuration


def scalar(text, where):
    """The value after `key:`. Plain, or in single or double quotes. No escapes: a backslash in double quotes is refused."""
    text = text.strip()
    if text[:1] == "'":
        if len(text) < 2 or text[-1] != "'" or "'" in text[1:-1].replace("''", ""):
            raise Refused("%s: a value in single quotes must end with one, and a quote inside it is written twice" % where)
        return text[1:-1].replace("''", "'")
    if text[:1] == '"':
        if len(text) < 2 or text[-1] != '"' or '"' in text[1:-1] or "\\" in text:
            raise Refused('%s: a value in double quotes must end with one and have no " or \\ inside. Use single quotes' % where)
        return text[1:-1]
    if not text or text[0] in "[{&*!|>%@`#,-?:" or " #" in text or ": " in text or text.endswith(":"):
        raise Refused("%s: put this value in quotes" % where)
    if text.lower() in NOT_TEXT_IN_YAML or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_./-]*|[1-9][0-9]*", text):
        raise Refused("%s: YAML would not read this value as text, or might not. Put it in quotes" % where)
    return text


def split_key(body, where):
    """`key: value` or `key:`. A colon with text straight after it is not YAML's `key: value`."""
    key, colon, rest = body.partition(":")
    if not colon or rest[:1] not in ("", " "):
        raise Refused("%s: expected `key: value`, with a space after the colon" % where)
    return key, rest


def load_config(path):
    """The saved queries. Reads a small, strict part of YAML, and refuses anything else with the line it is on:

        format: github-saved-queries/1
        page_size: 30
        queries:
          - name: open-bugs
            purpose: 'What it is for'
            label: 'bug'
            state: open
            updated_since: '{since}'
            parameters:
              since: date
    """
    try:
        with open(path, encoding="utf-8") as f:
            raw = f.read()
    except (OSError, UnicodeDecodeError):
        raise Refused("the configuration file could not be read")
    if "\t" in raw:
        raise Refused("the configuration file has a tab in it. Indent with spaces")
    odd = [number for number, line in enumerate(raw.replace("\r\n", "\n").split("\n"), 1) if UNSEEN.search(line) or "\x0c" in line or "\r" in line]
    if odd:
        raise Refused("line %d of the configuration has a character that cannot be seen, or a line break of a kind this tool does not read. "
                      "Another reader could see lines there that this one does not. Take it out" % odd[0])
    if raw.startswith("﻿") or raw.lstrip().startswith(("---", "%")):
        raise Refused("the configuration file starts with a mark this tool does not read (---, % or a byte-order mark). Take it out")
    top, queries, section, current, in_parameters = {}, [], None, None, False
    for number, line in enumerate(raw.split("\n"), 1):
        where = "line %d of the configuration" % number
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        body = line.strip()
        if indent == 0:
            key, rest = split_key(body, where)
            if key in top:
                raise Refused("%s: `%s` is set twice" % (where, shown(key)))
            in_parameters, current = False, None
            if key == "queries":
                if rest.strip():
                    raise Refused("%s: `queries:` is followed by a list on the lines below it" % where)
                top[key], section = True, key
            elif key in ("format", "page_size"):
                top[key], section = scalar(rest, where), None
            else:
                raise Refused("%s: `%s` is not a setting this tool knows" % (where, shown(key)))
        elif section == "queries" and indent == 2 and body.startswith("- "):
            current, in_parameters = {"parameters": {}, "filters": {}, "line": number}, False
            queries.append(current)
            key, rest = split_key(body[2:], where)
            if key != "name":
                raise Refused("%s: each query starts with `- name:`" % where)
            current["name"] = scalar(rest, where)
        elif section == "queries" and current is not None and indent == 4:
            key, rest = split_key(body, where)
            if (key in current and key != "parameters") or key in current["filters"] or (key == "parameters" and current.get("has_parameters")):
                raise Refused("%s: `%s` is set twice in this query" % (where, shown(key)))
            if key == "parameters":
                if rest.strip():
                    raise Refused("%s: `parameters:` is followed by its names on the lines below it" % where)
                in_parameters = current["has_parameters"] = True
            elif key == "purpose":
                current[key], in_parameters = scalar(rest, where), False
            elif key in FILTERS:
                current["filters"][key], in_parameters = scalar(rest, where), False
            else:
                raise Refused("%s: `%s` is not a setting of a query. A query has a name, a purpose, and any of: %s" % (where, shown(key), ", ".join(FILTERS)))
        elif section == "queries" and current is not None and in_parameters and indent == 6:
            key, rest = split_key(body, where)
            if key in current["parameters"]:
                raise Refused("%s: expected `name: kind`, once" % where)
            current["parameters"][key] = scalar(rest, where)
        else:
            raise Refused("%s: this line is not where the tool expects anything" % where)
    if top.get("format") != CONFIG_FORMAT:
        raise Refused("the configuration must have the setting `format: %s`" % CONFIG_FORMAT)
    size = top.get("page_size", "")
    if not (re.fullmatch(r"[1-9][0-9]{0,2}", size) and 1 <= int(size) <= 100):
        raise Refused("`page_size` must be a whole number from 1 to 100")
    if not queries:
        raise Refused("the configuration has no queries")
    for query in queries:
        where = "the query that starts on line %d" % query["line"]
        if not NAME.fullmatch(query.get("name", "")):
            raise Refused("%s: a name is lower-case letters, digits and dashes, starting with a letter" % where)
        if sum(1 for q in queries if q.get("name") == query["name"]) > 1:
            raise Refused("%s: the name `%s` is used twice" % (where, query["name"]))
        if len(query.get("purpose", "").strip()) < 10 or UNSEEN.search(query["purpose"]):
            raise Refused("%s: it needs a `purpose`, in words, saying what the query is for" % where)
        check_filters(query["filters"], query["parameters"], where)
    return {"page_size": int(size), "queries": queries}


def check_filters(filters, parameters, where):
    for name, kind in parameters.items():
        if not NAME.fullmatch(name) or kind not in KINDS:
            raise Refused("%s: a parameter is `name: kind`, and the only kind is %s" % (where, ", ".join(KINDS)))
    for key in ("label", "milestone"):
        if key in filters and (not PLAIN.fullmatch(filters[key]) or UNSEEN.search(filters[key]) or filters[key] != filters[key].strip()):
            raise Refused("%s: `%s` is a name on one line, with no double quote, no backslash and no unseen character" % (where, key))
    if "project" in filters and not re.fullmatch(r"[1-9][0-9]{0,5}", filters["project"]):
        raise Refused("%s: `project` is the project's number, such as '3'. The owner is taken from the repository" % where)
    if "assignee" in filters and not LOGIN.fullmatch(filters["assignee"]):
        raise Refused("%s: `assignee` is a login, or @me for the account whose token it is" % where)
    if "state" in filters and filters["state"] not in ("open", "closed"):
        raise Refused("%s: `state` is open or closed. Leave it out to ask for both" % where)
    since = filters.get("updated_since")
    used = BLANK.fullmatch(since).group(1) if since is not None and BLANK.fullmatch(since) else None
    if since is not None and used is None and not real_date(since):
        raise Refused("%s: `updated_since` is a real date written as 2026-11-01, or a blank written {name}" % where)
    if sorted(parameters) != ([used] if used else []):
        raise Refused("%s: every parameter must be used as the {blank} of `updated_since`, and a {blank} must be declared under `parameters`" % where)


def real_date(value):
    try:
        if not isinstance(value, str) or not DATE.fullmatch(value):      # not \d: that takes digits of other scripts too
            return False
        datetime.date(int(value[:4]), int(value[5:7]), int(value[8:]))
        return True
    except ValueError:
        return False


def load_repository(path):
    """The repository a run is for: (owner, name). From a file of its own, so that it is in nothing that is shared."""
    try:
        if os.path.getsize(path) > 4096:
            raise ValueError
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        found = REPOSITORY.fullmatch(data["repository"]) if isinstance(data, dict) and set(data) == {"repository"} and isinstance(data["repository"], str) else None
    except (OSError, ValueError, KeyError, UnicodeDecodeError):
        found = None
    if not found or found.group(2).endswith(".git") or found.group(2) in (".", ".."):
        raise Refused("the repository file must hold exactly {\"repository\": \"owner/name\"}")
    return found.group(1), found.group(2)


def build_search(query, owner, name, given):
    """The search text as sent. `given` is {name: value} from --set."""
    filters = query["filters"]
    if sorted(given) != sorted(query["parameters"]):
        raise Refused("the query `%s` takes %s, and --set gave %s" % (
            query["name"], ", ".join(sorted(query["parameters"])) or "no parameters", ", ".join(shown(n, 30) for n in sorted(given)) or "none"))
    for key, value in given.items():
        if not real_date(value):
            raise Refused("the value for `%s` must be a real date written as 2026-11-01" % key)
    parts = ["repo:%s/%s" % (owner, name), "is:issue"]
    if "label" in filters:
        parts.append('label:"%s"' % filters["label"])
    if "milestone" in filters:
        parts.append('milestone:"%s"' % filters["milestone"])
    if "project" in filters:
        parts.append("project:%s/%s" % (owner, filters["project"]))
    if "assignee" in filters:
        parts.append("assignee:%s" % filters["assignee"])
    if "state" in filters:
        parts.append("state:%s" % filters["state"])
    if "updated_since" in filters:
        since = filters["updated_since"]
        parts.append("updated:>=%s" % (given[BLANK.fullmatch(since).group(1)] if BLANK.fullmatch(since) else since))
    return " ".join(parts)


def hide(text, owner):
    """A repository's name or a search text, with the owner's name written [owner], however it is capitalised. Used ONLY on
    those two things, which this tool builds. It is not run over the whole output: an owner named `e` or `7` would
    then be "found" inside ordinary words and numbers."""
    return re.sub(re.escape(owner), OWNER_MARK, text, flags=re.I) if owner else text


def shown_search(query, owner, name, given):
    """The search text as it is shown and saved: the owner written [owner], in the repository and in the project."""
    return build_search(query, OWNER_MARK, hide(name, owner), given)


# ---------------------------------------------------------------- the connection: one request, a read


class Connection:
    """Every request goes through `search` and is written down. There is no other method."""

    def __init__(self, get):
        self._get = get
        self.sent = []

    def search(self, params):
        try:
            answer = self._get(SEARCH_PATH, params)
        except (OSError, TimeoutError) as err:
            self.sent.append(("?", SEARCH_PATH))
            raise Incomplete("GitHub could not be reached (%s)" % type(getattr(err, "reason", err)).__name__)
        # A live answer carries, as its 4th part, the method of the request as it was built.
        self.sent.append((answer[3] if len(answer) == 4 else "GET (the made-up GitHub)", SEARCH_PATH))
        return answer[0], answer[1], answer[2]

    def only_searches(self):
        return all((method.split(" ")[0], path) == ("GET", SEARCH_PATH) for method, path in self.sent)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def make_live(opener=None):
    token = os.environ.get("GITHUB_TOKEN", "")
    if not token:
        raise Refused("the environment variable GITHUB_TOKEN is not set")
    opener = opener or urllib.request.build_opener(NoRedirect)

    def get(path, params):
        if path != SEARCH_PATH or set(params) != {"q", "sort", "order", "per_page", "page"}:
            raise Refused("this tool sends GET to one path only, the search, with the search text, the order, the page size and the page number")
        request = urllib.request.Request(API + path + "?" + urllib.parse.urlencode(params), method="GET")
        request.add_header("Authorization", "Bearer " + token)
        request.add_header("Accept", "application/vnd.github+json")
        request.add_header("X-GitHub-Api-Version", "2022-11-28")
        try:
            with opener.open(request, timeout=30) as response:
                status, headers, raw = response.status, dict(response.headers), response.read()
                links = response.headers.get_all("Link") if hasattr(response.headers, "get_all") else None
                if links and len(links) > 1:            # a header sent twice: every one of them is read
                    headers["Link"] = ", ".join(links)
        except urllib.error.HTTPError as err:
            status, headers, raw = err.code, dict(err.headers), b""          # what GitHub says in refusing is not read
            err.close()
        except http.client.HTTPException as err:
            raise OSError(type(err).__name__)
        try:
            parsed = json.loads(raw.decode("utf-8")) if raw.strip() else {}
        except (ValueError, RecursionError):
            parsed = {}
        return status, headers, parsed, request.get_method()

    return Connection(get), [token]


# ---------------------------------------------------------------- asking GitHub


def header(headers, name):
    for key, value in (headers or {}).items():
        if isinstance(key, str) and key.lower() == name:
            return value if isinstance(value, str) else ""
    return ""


def has_next(headers):
    """Whether GitHub gave a link to a further page: an entry of the Link header whose `rel` holds the word next, in any
    capitals, with either kind of quote or none. Read generously on purpose: taking a link for a further page costs one
    more request; missing one would end the pages early."""
    for part in re.split(r",(?=\s*<)", header(headers, "link")):
        for found in re.finditer(r";\s*rel\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^;,\s]+))", part, flags=re.I):
            if "next" in (found.group(1) or found.group(2) or found.group(3) or "").lower().split():
                return True
    return False


def one_issue(raw, owner, name):
    """What is kept of one issue, or a reason it cannot be used."""
    if not isinstance(raw, dict):
        return None, "an item that could not be read"
    number, ident, state = raw.get("number"), raw.get("id"), raw.get("state")
    whole = lambda value: isinstance(value, int) and not isinstance(value, bool) and value > 0       # noqa: E731
    if not whole(number) or not whole(ident) or state not in ("open", "closed") or not all(isinstance(raw.get(k), str) and TIME.fullmatch(raw[k]) for k in ("created_at", "updated_at")):
        return None, "an item without the number, id, state or times an issue has"
    if "pull_request" in raw:
        return None, "a pull request (number %d), where only issues were asked for" % number
    home = raw.get("repository_url")
    if not isinstance(home, str) or home.lower() != ("%s/repos/%s/%s" % (API, owner, name)).lower():
        return None, "an item of another repository"
    return {"number": number, "id": ident, "state": state, "created": raw["created_at"], "updated": raw["updated_at"]}, None


def fetch_pages(conn, search, owner, name, size, earlier=None, expected=None, state=None):
    """Every issue, page by page, oldest first. `earlier` is pages kept from a run that is being resumed, and `expected`
    the total it was stated. Returns (pages, total). Raises Incomplete unless GitHub's last page gives no link to another."""
    pages = [list(page) for page in (earlier or [])]
    seen = set()
    for page in pages:
        for item in page:
            seen |= {"id %d" % item["id"], "number %d" % item["number"]}
    total = expected
    limit = SEARCH_CAP // size + 2

    def stop(reason, resumable=False):
        got = "%s and %s had arrived" % (plural(len(pages), "page"), plural(sum(len(p) for p in pages), "issue"))
        return Incomplete("page %d: %s. Before it, %s" % (len(pages) + 1, reason, got), pages, total, len(pages) + 1 if resumable else None)

    while True:
        number = len(pages) + 1
        if number * size > SEARCH_CAP and total is not None:
            raise Incomplete("page %d would reach past the first %d results, which is as far as GitHub's search goes, and GitHub still gave a link to a further page. "
                             "With a page size of %d, at most %d results can be fetched. THIS QUERY CANNOT BE FETCHED WHOLE this way. Narrow it, or use a page size that divides %d"
                             % (number, SEARCH_CAP, size, (SEARCH_CAP // size) * size, SEARCH_CAP), pages, total)
        try:
            status, headers, body = conn.search({"q": search, "sort": "created", "order": "asc", "per_page": size, "page": number})
        except Incomplete as failure:
            raise stop(str(failure), resumable=True)
        if status == 401:
            raise stop("GitHub rejected the token (401). Check GITHUB_TOKEN")
        if status == 422:
            raise stop("GitHub could not run the search (status 422). Either the REPOSITORY does not exist or this token may not see it (check the repository file, and that the token "
                       "was given this repository); or a filter names something GitHub does not know or may not show, such as a login or a project; "
                       "or the page asked for is past the first %d results" % SEARCH_CAP)
        if status in (403, 429):
            limited = header(headers, "x-ratelimit-remaining") == "0" or header(headers, "retry-after") != ""
            raise stop("GitHub answered %d: %s" % (status, "the rate limit for searches is used up. Wait a minute, then run again with --resume" if limited
                                                    else "it will not answer this search for this token"), resumable=limited)
        if status != 200:
            raise stop("GitHub did not answer with a page of results (status %d)" % status, resumable=status >= 500)
        items = body.get("items") if isinstance(body, dict) else None
        stated = body.get("total_count") if isinstance(body, dict) else None
        if not isinstance(items, list) or not isinstance(stated, int) or isinstance(stated, bool) or stated < 0 or not isinstance(body.get("incomplete_results"), bool):
            raise stop("GitHub's answer was not a page of results with a total", resumable=True)
        if body["incomplete_results"]:
            raise stop("GITHUB SAID ITS RESULTS FOR THIS PAGE ARE INCOMPLETE: its search ran out of time. What it sent is not all there is", resumable=True)
        if total is None:
            total = stated
        elif stated != total:
            raise Incomplete("page %d: THE TOTAL GITHUB STATES CHANGED, from %d to %d: issues were opened, closed or changed while the pages were being read%s. "
                             "Which total the issues that arrived belong to cannot be told. Run it again from the start"
                             % (number, total, stated, ", or since the run that is being resumed" if earlier else ""), pages, total)
        if total > SEARCH_CAP:
            raise Incomplete("GitHub states a total of %d, and its search gives at most %d results for one query. THIS QUERY CANNOT BE FETCHED WHOLE this way. "
                             "Narrow it, for example with `updated_since`" % (total, SEARCH_CAP), pages, total)
        following = has_next(headers)
        if len(items) > size:
            raise stop("GitHub sent %d items, more than the %d asked for" % (len(items), size))
        if not items and following:
            raise stop("GitHub sent an empty page and a link to a further one")
        fresh, fresh_seen = [], set()          # nothing of a page is counted until the whole page has been judged
        for raw in items:
            item, problem = one_issue(raw, owner, name)
            if problem:
                raise stop("GitHub sent %s" % problem)
            if state and item["state"] != state:
                raise stop("GitHub sent issue number %d, which is %s, where only %s issues were asked for. The search and what it returned do not agree" % (item["number"], item["state"], state))
            marks = {"id %d" % item["id"], "number %d" % item["number"]}
            if marks & (seen | fresh_seen):
                raise stop("issue number %d came a second time, so another issue may have been pushed out of the pages" % item["number"])
            fresh_seen |= marks
            fresh.append(item)
        seen |= fresh_seen
        pages.append(fresh)
        say("  Page %d: %s. Total stated on this page: %d. %s" % (number, plural(len(fresh), "issue"), stated,
                                                                 "GitHub gave a link to a further page." if following else "GitHub gave NO link to a further page: this is the last."))
        if not following:
            return pages, total
        if len(pages) >= limit:
            raise Incomplete("stopped after %d pages, more than %d results at this page size could fill, and GitHub still gave a link to another" % (len(pages), SEARCH_CAP), pages, total)


# ---------------------------------------------------------------- files


def write_whole(path, data):
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=".query-", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1)
            f.write("\n")
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def older_result(path):
    """A sentence about a result file already at `path`, or None."""
    if not os.path.lexists(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            old = json.load(f)
        taken = old.get("taken_at") if isinstance(old, dict) and old.get("format") == FORMAT else None
    except (OSError, ValueError):
        taken = None
    return "A file is already at the place given with --out%s. It was left as it was. IT IS NOT THIS RUN'S RESULT." % (
        ", from a run at %s" % taken if isinstance(taken, str) and TIME.fullmatch(taken) else "")


def partial_path(work, query_name):
    return os.path.join(work, query_name + ".INCOMPLETE.json")


def sent_mark(search, size, source):
    """One short code for a search as sent, its page size, and whether it was sent to the real GitHub or the made-up one.
    The search text holds the owner's name, so the code is kept and the text is not."""
    return hashlib.sha256(("%s\n%d\n%s" % (source, size, search)).encode("utf-8")).hexdigest()


def kept_item(item):
    """Whether one issue in a file of kept pages has exactly the shape this tool saves."""
    whole = lambda value: isinstance(value, int) and not isinstance(value, bool) and value > 0       # noqa: E731
    return (isinstance(item, dict) and set(item) == {"number", "id", "state", "created", "updated"} and whole(item["number"]) and whole(item["id"]) and item["state"] in ("open", "closed")
            and all(isinstance(item[k], str) and TIME.fullmatch(item[k]) for k in ("created", "updated")))


def read_partial(path, search, size, source):
    """The pages kept from a run whose page failed: (pages, total, the page to ask for next, when the first page was
    read). Raises Refused if there is nothing that may be resumed. THE FILE IS NOT PROTECTED: whoever can write in the
    --work folder can change it. What is checked is that it has the shape this tool writes, and is for this search."""
    try:
        with open(path, encoding="utf-8") as f:
            kept = json.load(f)
        ok = (isinstance(kept, dict) and kept.get("format") == PARTIAL_FORMAT and kept.get("complete") is False and isinstance(kept["pages"], list) and kept["pages"]
              and all(isinstance(page, list) and all(kept_item(item) for item in page) for page in kept["pages"])
              and isinstance(kept["total"], int) and not isinstance(kept["total"], bool) and kept["failed_page"] == len(kept["pages"]) + 1)
        saved = datetime.datetime.strptime(kept["first_page_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc) if ok else None
    except FileNotFoundError:
        raise Refused("there is nothing to resume: the --work folder holds no pages kept from a run of this query whose page failed. Run it without --resume")
    except (OSError, ValueError, KeyError, TypeError):
        ok, saved = False, None
    if not ok:
        raise Refused("the file of kept pages in the --work folder cannot be read as one this tool wrote. Run the query without --resume")
    if kept.get("sent") != sent_mark(search, size, source):
        raise Refused("the pages kept in the --work folder are from another search: the query, its parameters, the repository or the page size is not the same, "
                      "or they are from the made-up GitHub and this run is not. Run it without --resume")
    age = now_utc() - saved
    if age < datetime.timedelta(0) or age > datetime.timedelta(minutes=RESUME_MINUTES):
        raise Refused("the first of the pages kept in the --work folder is %s, and a run is resumed only within %d minutes of its FIRST page, however often it has been resumed: "
                      "issues change, and old pages joined to new ones would not be one result. Run it without --resume"
                      % ("dated in the future" if age < datetime.timedelta(0) else "%d minutes old" % (age.total_seconds() // 60), RESUME_MINUTES))
    return kept["pages"], kept["total"], kept["failed_page"], kept["first_page_at"]


def drop_partial(path):
    try:
        os.unlink(path)
    except OSError:
        pass


# ---------------------------------------------------------------- the commands


def filters_text(query):
    return ", ".join("%s = %s" % (key, json.dumps(query["filters"][key], ensure_ascii=False)) for key in FILTERS if key in query["filters"]) or "none: every issue of the repository"


def cmd_list(config):
    say("Saved queries in the configuration: %d. Page size: %d." % (len(config["queries"]), config["page_size"]))
    for query in config["queries"]:
        say("")
        say("  %s" % query["name"])
        say("      purpose:    %s" % query["purpose"])
        say("      filters:    %s" % filters_text(query))
        if query["parameters"]:
            say("      parameters: %s" % ", ".join("%s (a %s)" % pair for pair in sorted(query["parameters"].items())))
    return 0


def cmd_run(args, config, conn, live, owner, name, secrets=()):
    query = next((q for q in config["queries"] if q["name"] == args.query), None)
    if query is None:
        raise Refused("the configuration has no query named `%s`. It has: %s" % (args.query if NAME.fullmatch(args.query) else "that", ", ".join(q["name"] for q in config["queries"])))
    given = {}
    for pair in args.set or []:
        key, equals, value = pair.partition("=")
        if not equals or key in given:
            raise Refused("--set takes name=value, once for each name")
        given[key] = value
    search = build_search(query, owner, name, given)
    fold = lambda path: os.path.realpath(path).casefold()       # noqa: E731   a disk may take two spellings of a name for one file
    places = [fold(p) for p in (args.out, getattr(args, "log", None), partial_path(args.work, query["name"])) if p]
    inside = lambda path: (fold(path) + os.sep).startswith(fold(args.work) + os.sep)       # noqa: E731
    reads = {fold(args.config), fold(args.repository_file)}
    clash = len(set(places)) != len(places) or inside(args.out) or (getattr(args, "log", None) and inside(args.log))
    if clash or set(places[:2 if getattr(args, "log", None) else 1]) & reads:
        args.log = None             # this refusal is not saved where the run was refused for
    if clash:
        raise Refused("--out, --log and the --work folder must be different places, and neither --out nor --log may be inside --work: a result does not go where unfinished pages are kept")
    if set(places[:2]) & reads:
        raise Refused("--out and --log must not name the configuration or the repository file: this run would write over what it reads")
    size, kept_file = config["page_size"], partial_path(args.work, query["name"])
    earlier, expected, start, source = None, None, 1, "live" if live else "fake"
    began = stamp(now_utc())
    if args.resume:
        earlier, expected, start, began = read_partial(kept_file, search, size, source)
    say("Query: %s" % query["name"])
    say("Purpose: %s" % query["purpose"])
    say("Filters, from the configuration: %s" % filters_text(query))
    if given:
        say("Parameters given: %s" % ", ".join("%s = %s" % pair for pair in sorted(given.items())))
    say("Asked of: %s" % ("the real GitHub" if live else "the made-up GitHub. No real GitHub was contacted"))
    say("Repository: %s/%s" % (OWNER_MARK, hide(name, owner)))
    say("The search as sent: %s" % shown_search(query, owner, name, given))
    say("Order: oldest first, by the time each issue was created. Page size asked for: %d" % size)
    if args.resume:
        say("RESUMING a run whose page %d failed. %s, with %s, are taken from the --work folder. GitHub stated %d then. The first of them was read at %s." % (
            start, plural(len(earlier), "page"), plural(sum(len(p) for p in earlier), "issue"), expected, began))
    elif os.path.exists(kept_file):
        say("Pages kept in the --work folder from an earlier run that failed are NOT used: this run starts from page 1.")
    say("")
    pages, total, failure, failed_page = [], None, None, None
    try:
        pages, total = fetch_pages(conn, search, owner, name, size, earlier, expected, query["filters"].get("state"))
        saved = sum(len(page) for page in pages)
        if saved != total:
            raise Incomplete("MISMATCH: GitHub stated %d and %d arrived, %d %s. Every page was answered and GitHub gave no link to a further page, "
                             "so the pages do not explain it" % (total, saved, abs(total - saved), "short" if saved < total else "over"), pages, total)
    except Incomplete as problem:
        failure, pages, total, failed_page = str(problem), problem.pages, problem.total, problem.failed_page
    arrived = sum(len(page) for page in pages)
    say("")
    say("Total GitHub stated: %s" % (total if total is not None else "not stated"))
    say("Issues received:     %d%s" % (arrived, "" if failure is None else "   (in pages that were answered in full. NOT SAVED AS A RESULT)"))
    say("Pages answered:      %d%s" % (len(pages), "   (of which %d in this run, from page %d)" % (len(pages) - len(earlier), start) if earlier else ""))
    if failure is None:
        result = {"format": FORMAT, "complete": True, "query": query["name"], "purpose": query["purpose"], "filters": query["filters"], "parameters": given,
                  "search_as_sent": shown_search(query, owner, name, given), "repository": "%s/%s" % (OWNER_MARK, hide(name, owner)), "source": "live" if live else "fake", "page_size": size,
                  "pages": len(pages), "resumed_from_page": start if earlier else None, "first_page_at": began, "total_github_stated": total, "saved": arrived, "taken_at": stamp(now_utc()),
                  "issues": [item for page in pages for item in page]}
        if any(secret and secret in "\n".join(LINES) + json.dumps(result) for secret in secrets):
            failure = "a credential was found in what would be shown or saved, so the result was not written"
        else:
            try:
                write_whole(args.out, result)
            except OSError:
                failure = "the result file could not be written where --out said"
    if failure is None:
        drop_partial(kept_file)
        say("Issues saved:        %d, in the file given with --out: %s" % (arrived, shown(os.path.basename(args.out))))
        say("")
        if total == 0:
            say("RESULT: COMPLETE. The query matches nothing: GitHub stated 0 and 0 issues were saved. That is an answer, not an error.")
        else:
            say("RESULT: COMPLETE. GitHub stated %d, %d were saved, in %s, and GitHub gave no link to a further page." % (total, arrived, plural(len(pages), "page")))
        if earlier:
            say("THIS RESULT WAS JOINED FROM TWO OR MORE RUNS. Pages 1 to %d were read earlier, the first at %s; the rest now. An issue that left or joined the" % (start - 1, began))
            say("query in between, with the total unchanged, would make this list wrong and every check here would still pass.")
        say("COMPLETE means: every page was answered, none said its results were incomplete, every page stated the same total,")
        say("no issue came twice, every item is an issue of this repository, and the number saved equals that total. It does not")
        say("mean nothing changed on GitHub during the run: one issue leaving the query while another joins it would leave every")
        say("one of those checks passing. Nor can it count an issue this token may not see.")
        return 0, owner
    say("Issues saved:        0")
    say("")
    say("RESULT: INCOMPLETE. %s." % failure)
    say("THIS RUN FAILED. No result file was written by it, so nothing of it can be taken for a whole result.")
    if total is not None and arrived < total and "CHANGED" not in failure:
        say("SHORTFALL: GitHub stated %d and %d arrived. %d did not." % (total, arrived, total - arrived))
    if failed_page and pages:
        try:
            write_whole(kept_file, {"format": PARTIAL_FORMAT, "complete": False,
                                    "THIS_IS_NOT_A_RESULT": "Pages kept from a run whose page %d failed. %d of the %d issues GitHub stated. Only `run --resume` reads this file." % (failed_page, arrived, total),
                                    "query": query["name"], "sent": sent_mark(search, size, source), "page_size": size, "total": total, "failed_page": failed_page, "reason": failure,
                                    "first_page_at": began, "saved_at": stamp(now_utc()), "pages": pages})
            say("The %s that did arrive are kept in the --work folder, in %s, which says in its first lines that it is not a result." % (plural(len(pages), "page"), os.path.basename(kept_file)))
            say("To go on from page %d, run the same command again with --resume, within %d minutes of the first page, which was read at %s." % (failed_page, RESUME_MINUTES, began))
        except OSError:
            say("The pages that did arrive could not be kept in the --work folder, so this run cannot be resumed.")
    else:
        drop_partial(kept_file)
        say("Nothing is kept to resume from. Run the query again from the start.")
    older = older_result(args.out)
    if older:
        say(older)
    return 2, owner


def requests_lines(conn):
    if conn.only_searches():
        say("Requests sent to GitHub: %d. Each was the one request this tool can build, a search, which changes nothing:" % len(conn.sent))
    else:
        say("Requests sent to GitHub: %d. NOT EVERY ONE COULD BE READ BACK AS THE ONE THIS TOOL BUILDS (a request that never got an answer is shown as ?):" % len(conn.sent))
    for method, path in sorted(set(conn.sent)):
        say("  %s %s  x%d" % (method, path, conn.sent.count((method, path))))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run a saved query over a GitHub repository's issues, every page of it, and say whether the result is whole. Reads only.")
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("list")
    sub.add_argument("--config", required=True)
    sub = commands.add_parser("run")
    sub.add_argument("--config", required=True)
    sub.add_argument("--query", required=True)
    sub.add_argument("--repository-file", required=True, help='a file that holds {"repository": "owner/name"}')
    sub.add_argument("--source", choices=("live", "fake"), required=True)
    sub.add_argument("--out", required=True, help="the result file to write, if the run is complete")
    sub.add_argument("--work", required=True, help="the folder where pages are kept if a page fails, for --resume")
    sub.add_argument("--set", action="append", metavar="NAME=VALUE", help="a value for a parameter of the query")
    sub.add_argument("--resume", action="store_true", help="go on from the page that failed in the run before")
    sub.add_argument("--fixture", help="with --source fake: the made-up GitHub's issues")
    sub.add_argument("--fault", action="append", metavar="NAME=N", help="with --source fake: make the made-up GitHub misbehave")
    sub.add_argument("--log", help="also save the output here")
    args = parser.parse_args(argv)
    del LINES[:]
    secrets, conn, code, owner = [], None, 0, ""
    try:
        config = load_config(args.config)
        if args.command == "list":
            code = cmd_list(config)
        else:
            owner, name = load_repository(args.repository_file)
            if args.source == "fake":
                if not args.fixture:
                    raise Refused("--source fake needs --fixture, the made-up GitHub's issues")
                import fake_github
                faults = {}
                for pair in args.fault or []:
                    key, _, value = pair.partition("=")
                    faults[key] = True if value in ("", "true") else int(value) if value.lstrip("-").isdigit() else value
                fake = fake_github.FakeGitHub.open(args.fixture, faults)
                conn = Connection(fake.get)
            else:
                if args.fixture or args.fault:
                    raise Refused("--fixture and --fault are for the made-up GitHub only")
                conn, secrets = make_live()
            code, owner = cmd_run(args, config, conn, args.source == "live", owner, name, secrets)
            say("")
            requests_lines(conn)
    except Refused as refusal:
        say("")
        say("REFUSED: %s." % refusal)
        say("Nothing was asked of GitHub and no result was written." if conn is None or not conn.sent else "No result was written.")
        code = 1
    except Exception as surprise:           # anything unforeseen. The result is written last, so none was written
        say("")
        say("RESULT: INCOMPLETE. The tool stopped on something it did not foresee (%s)." % type(surprise).__name__)
        say("THIS RUN FAILED. No result file was written by this run.")
        code = 2
    text = "\n".join(LINES)            # the owner's name is put into the request and into nothing that is said: see shown_search
    if any(secret and secret in text for secret in secrets):
        print("STOPPED: a credential was found in the output, so the output was not shown or saved.")
        return 1
    if secrets:
        text += "\n\nThe output above was searched for the token: not found."
    print(text)
    if getattr(args, "log", None):
        try:
            os.makedirs(os.path.dirname(os.path.abspath(args.log)), exist_ok=True)
            with open(args.log, "w", encoding="utf-8") as f:
                f.write(text + "\n")
        except OSError:
            print("\nTHE OUTPUT ABOVE COULD NOT BE SAVED where --log said. What it says stands.")
    return code


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.exit(main())
