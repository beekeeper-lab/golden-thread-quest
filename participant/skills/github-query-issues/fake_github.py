#!/usr/bin/env python3
"""A made-up GitHub that answers one request: a search of one repository's issues. No network.
Everything in its fixture, every issue, label, milestone, project and login, is made up.

    GET /search/issues?q=...&sort=created&order=asc&per_page=N&page=K

It answers in the shape GitHub's published API describes: {"total_count", "incomplete_results", "items": [...]},
and a Link header with rel="next" when there is a further page. Each item has number, id, state, title, labels,
milestone, assignees, created_at, updated_at and repository_url, and a pull request has a `pull_request` part too.

IT READS THE SEARCH TEXT ITSELF, and gives only what the text asks for. It knows these qualifiers and no others:

    repo:OWNER/NAME   is:issue   label:"NAME"   milestone:"NAME"   project:OWNER/N   assignee:LOGIN or @me
    state:open|closed   updated:>=DATE

A qualifier it does not know, a repository other than its own, a project number or a login the fixture does not have, or a page that would reach past the
first 1000 results (page number times page size over 1000), is answered 422, as GitHub answers a search it cannot run. Without is:issue it gives pull requests too. A
label or milestone nobody has matches nothing: that is an answer, with a total of 0.

IT IS A MODEL, AND IT CAN BE WRONG ABOUT THE REAL GITHUB. What the real one does is shown by the real run.

Things it can be made to do, with --fault NAME=N on the tool's command line. N is a page number unless said.

    fail_page          answers that page with status 500 (or with the status given as fail_status)
    timeout_page       no answer comes for that page
    rate_page          answers that page 403, with the header that says the rate limit is used up
    busy_page          answers that page 429, with a Retry-After header and no other sign of a limit
    forbidden_page     answers that page 403, with no such header
    incomplete_page    that page says incomplete_results: true
    drop_page          one issue is left out of that page. The total stated is not changed
    extra_total        the total stated on every page is this much MORE than there is       (a number, not a page)
    stated_total       the total stated on every page is this number, whatever there is      (a number, not a page)
    total_moves_page   from that page on, the total stated is one more
    total_drops_page   from that page on, the total stated is one less
    duplicate_page     the first issue of that page is the first issue of page 1 again
    twin_page          the last issue of that page is its first issue again
    no_next_page       that page comes with no link to a further page, though there is one
    next_on_last       the last page comes with a link to a further page, which is empty
    empty_page         that page is empty, and still gives a link to a further page
    state_page         one issue of that page is given in the other state than it is in
    pull_page          one item of that page is a pull request
    stray_page         one item of that page belongs to another repository
    broken_page        one item of that page has no number
    too_many_page      that page holds one more item than was asked for
    bad_body_page      that page's answer is not a page of results at all
"""
import copy
import json
import re

API = "https://api.github.com"


class FakeGitHub:
    def __init__(self, fixture, faults=None):
        self.repository, self.me = fixture["repository"], fixture["me"]
        self.logins, self.projects = set(fixture["logins"]), set(fixture["projects"])
        self.issues = sorted(copy.deepcopy(fixture["issues"]), key=lambda issue: (issue["created_at"], issue["number"]))
        self.faults = dict(faults or {})
        self.asked = []             # every request received: the path and what was asked

    @classmethod
    def open(cls, path, faults=None):
        with open(path, encoding="utf-8") as f:
            return cls(json.load(f), faults)

    def match(self, text):
        """The issues a search text asks for, or None if the text cannot be run."""
        wanted, issue_only, repo = [], False, None
        for token in re.findall(r'[a-z]+:(?:"[^"]*"|\S+)', text):
            key, _, value = token.partition(":")
            value = value[1:-1] if value.startswith('"') else value
            if key == "repo":
                repo = value
            elif key == "is" and value == "issue":
                issue_only = True
            elif key == "label":
                wanted.append(lambda issue, value=value: value.lower() in [name.lower() for name in issue["labels"]])
            elif key == "milestone":
                wanted.append(lambda issue, value=value: (issue["milestone"] or "").lower() == value.lower())
            elif key == "project":
                owner, _, number = value.partition("/")
                if owner.lower() != self.repository.split("/")[0].lower() or not number.isdigit() or int(number) not in self.projects:
                    return None
                wanted.append(lambda issue, number=int(number): number in issue["projects"])
            elif key == "assignee":
                login = self.me if value == "@me" else value
                if login.lower() not in [name.lower() for name in self.logins]:
                    return None
                wanted.append(lambda issue, login=login: login.lower() in [name.lower() for name in issue["assignees"]])
            elif key == "state" and value in ("open", "closed"):
                wanted.append(lambda issue, value=value: issue["state"] == value)
            elif key == "updated" and re.fullmatch(r">=[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
                wanted.append(lambda issue, value=value[2:]: issue["updated_at"][:10] >= value)
            else:
                return None
        if re.sub(r'[a-z]+:(?:"[^"]*"|\S+)', "", text).strip() or repo is None:
            return None
        if repo.lower() != self.repository.lower():
            return None             # a repository that does not exist, or that the token may not see: the search is refused
        return [issue for issue in self.issues if all(test(issue) for test in wanted) and not (issue_only and issue.get("pull_request"))]

    def item(self, issue):
        row = {"number": issue["number"], "id": issue["id"], "state": issue["state"], "title": issue["title"], "created_at": issue["created_at"], "updated_at": issue["updated_at"],
               "labels": [{"name": name} for name in issue["labels"]], "milestone": {"title": issue["milestone"]} if issue["milestone"] else None,
               "assignees": [{"login": login} for login in issue["assignees"]], "user": {"login": issue["author"]}, "body": "Made-up body of issue %d." % issue["number"],
               "repository_url": "%s/repos/%s" % (API, self.repository)}
        if issue.get("pull_request"):
            row["pull_request"] = {"url": "%s/repos/%s/pulls/%d" % (API, self.repository, issue["number"])}
        return row

    def get(self, path, params=None):
        params = dict(params or {})
        self.asked.append((path, copy.deepcopy(params)))
        faults = self.faults
        if path != "/search/issues":
            return 404, {}, {"message": "Not Found"}
        page, size = int(params.get("page", 1)), int(params.get("per_page", 30))
        at = lambda name: faults.get(name) == page          # noqa: E731
        if at("timeout_page"):
            raise TimeoutError("made up")
        if at("fail_page"):
            return int(faults.get("fail_status", 500)), {}, {"message": "Made-up failure"}
        if at("rate_page"):
            return 403, {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1795000000"}, {"message": "Made-up rate limit"}
        if at("busy_page"):
            return 429, {"Retry-After": "60", "X-RateLimit-Remaining": "12"}, {"message": "Made-up secondary limit"}
        if at("forbidden_page"):
            return 403, {"X-RateLimit-Remaining": "17"}, {"message": "Made-up refusal"}
        if at("bad_body_page"):
            return 200, {}, {"message": "Made-up answer that is not a page"}
        found = self.match(params.get("q", ""))
        if found is None or params.get("sort", "best") not in ("created", "best") or page * size > 1000:
            return 422, {}, {"message": "Validation Failed"}
        if "sort" not in params:          # no order asked for: "best match", which is no order a run can rely on
            found = sorted(found, key=lambda issue: (issue["id"] * 7919) % 1009)
        elif params.get("order", "desc") != "asc":
            found = list(reversed(found))
        first = (page - 1) * size
        rows = [self.item(issue) for issue in found[first:first + size]]
        more = first + size < len(found)
        total = len(found) + int(faults.get("extra_total", 0))
        if "stated_total" in faults:
            total = int(faults["stated_total"])
        if "total_moves_page" in faults and page >= faults["total_moves_page"]:
            total += 1
        if "total_drops_page" in faults and page >= faults["total_drops_page"]:
            total -= 1
        if at("drop_page") and rows:
            del rows[len(rows) // 2]
        if at("duplicate_page") and rows:
            rows[0] = self.item(found[0])
        if at("twin_page") and len(rows) > 1:
            rows[-1] = copy.deepcopy(rows[0])
        if at("state_page") and rows:
            rows[0]["state"] = "closed" if rows[0]["state"] == "open" else "open"
        if at("pull_page") and rows:
            rows[-1]["pull_request"] = {"url": "made-up"}
        if at("stray_page") and rows:
            rows[-1]["repository_url"] = "%s/repos/someone-made-up/elsewhere" % API
        if at("broken_page") and rows:
            del rows[0]["number"]
        if at("too_many_page") and first + size < len(found):
            rows.append(self.item(found[first + size]))
        if at("empty_page"):
            rows, more = [], True
        if at("no_next_page"):
            more = False
        if faults.get("next_on_last") and not more and rows:
            more = True
        headers = {"X-RateLimit-Remaining": "29"}
        if more:
            headers["Link"] = '<%s/search/issues?page=%d>; rel="next", <%s/search/issues?page=%d>; rel="last"' % (API, page + 1, API, max(page + 1, -(-len(found) // size)))
        elif page > 1:
            headers["Link"] = '<%s/search/issues?page=%d>; rel="prev", <%s/search/issues?page=1>; rel="first"' % (API, page - 1, API)
        return 200, headers, {"total_count": total, "incomplete_results": bool(at("incomplete_page")), "items": rows}
