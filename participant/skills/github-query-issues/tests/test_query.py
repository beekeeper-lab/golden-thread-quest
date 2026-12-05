"""Tests for query.py, against the made-up GitHub. No network.

    python3 -B -m unittest discover -s tests -v        (from the skill's folder)
"""
import contextlib
import datetime
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, SKILL)
import fake_github  # noqa: E402
import query  # noqa: E402

FIXTURE = os.path.join(SKILL, "fixtures", "issues.json")
REPOSITORY = os.path.join(SKILL, "fixtures", "repository.json")
REAL_CONFIG = os.path.abspath(os.path.join(SKILL, "..", "..", "context", "github", "queries.yaml"))
OWNER, NAME = "acme-made-up", "sandbox"
HEAD = "format: github-saved-queries/1\npage_size: %d\nqueries:\n"
QUERIES = """  - name: everything
    purpose: 'Every issue of the repository.'
  - name: bugs
    purpose: 'Issues labelled bug, of either state.'
    label: 'bug'
  - name: sprint
    purpose: 'Issues in the milestone Sprint 1.'
    milestone: 'Sprint 1'
  - name: board
    purpose: 'Issues on project number 1.'
    project: '1'
  - name: mine
    purpose: 'Issues assigned to the token''s account.'
    assignee: '@me'
  - name: hers
    purpose: 'Issues assigned to a made-up colleague.'
    assignee: 'alice-made-up'
  - name: closed-bugs
    purpose: 'Closed issues labelled bug.'
    label: 'bug'
    state: closed
  - name: since
    purpose: 'Issues updated on or after a date given at run time.'
    updated_since: '{since}'
    parameters:
      since: date
  - name: fixed-date
    purpose: 'Issues updated on or after a date in this file.'
    updated_since: '2026-11-01'
  - name: nothing
    purpose: 'A label nobody uses, which matches nothing.'
    label: 'no-such-label'
  - name: no-such-project
    purpose: 'A project number the repository''s owner does not have.'
    project: '77'
  - name: stranger
    purpose: 'A login the made-up GitHub does not know.'
    assignee: 'nobody-made-up'
  - name: triage
    purpose: 'A label with a space in its name.'
    label: 'needs triage'
"""
with open(FIXTURE, encoding="utf-8") as _f:
    ISSUES = [issue for issue in json.load(_f)["issues"] if not issue["pull_request"]]


def count(test):
    return sum(1 for issue in ISSUES if test(issue))


class Case(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.work, self.out = os.path.join(self.root, "work"), os.path.join(self.root, "result.json")
        self.config = os.path.join(self.root, "queries.yaml")
        self.write_config()
        self._now = query.now_utc
        self.addCleanup(self.tidy_up)

    def tidy_up(self):
        query.now_utc = self._now
        shutil.rmtree(self.root, ignore_errors=True)

    def write_config(self, size=10, queries=QUERIES, head=HEAD):
        with open(self.config, "w", encoding="utf-8") as f:
            f.write((head % size if "%d" in head else head) + queries)

    def run_tool(self, name, *extra, faults=(), repository=REPOSITORY, config=None, source="fake"):
        argv = ["run", "--config", config or self.config, "--query", name, "--repository-file", repository, "--source", source, "--out", self.out, "--work", self.work]
        if source == "fake":
            argv += ["--fixture", FIXTURE]
        for fault in faults:
            argv += ["--fault", fault]
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = query.main(argv + list(extra))
        return code, buffer.getvalue()

    def result(self):
        with open(self.out, encoding="utf-8") as f:
            return json.load(f)

    def kept(self, name):
        return os.path.join(self.work, name + ".INCOMPLETE.json")

    def incomplete(self, name, words, *extra, faults=(), resumable=False):
        code, out = self.run_tool(name, *extra, faults=faults)
        self.assertEqual(code, 2, out)
        self.assertIn("RESULT: INCOMPLETE.", out)
        self.assertIn(words, out)
        self.assertNotIn("RESULT: COMPLETE", out)
        self.assertIn("Issues saved:        0", out)
        self.assertIn("THIS RUN FAILED. No result file was written", out)
        self.assertFalse(os.path.exists(self.out), "an incomplete run left a result file")
        self.assertEqual(os.path.exists(self.kept(name)), resumable, out)
        self.assertEqual([n for n in os.listdir(self.root) if n.endswith(".tmp")], [])
        return out


class Configuration(Case):
    def refused(self, words, **changes):
        self.write_config(**changes)
        code, out = self.run_tool("bugs")
        self.assertEqual(code, 1, out)
        self.assertIn("REFUSED: ", out)
        self.assertIn(words, out)
        self.assertIn("Nothing was asked of GitHub and no result was written.", out)
        self.assertFalse(os.path.exists(self.out))

    def one(self, text):
        return "  - name: bugs\n    purpose: 'Issues labelled bug, of either state.'\n" + text

    def test_the_real_configuration_is_read_and_covers_the_four_kinds(self):
        config = query.load_config(REAL_CONFIG)
        used = set(key for q in config["queries"] for key in q["filters"])
        for kind in ("label", "milestone", "project", "assignee"):
            self.assertIn(kind, used)
        for q in config["queries"]:
            self.assertTrue(query.NAME.fullmatch(q["name"]))
            self.assertGreaterEqual(len(q["purpose"]), 30)
        self.assertEqual(config["page_size"], 30)
        with open(REAL_CONFIG, encoding="utf-8") as f:
            self.assertNotIn("repo:", f.read().split("format:")[1])

    def test_the_real_configuration_is_what_yaml_itself_reads(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("no YAML library in this Python")
        with open(REAL_CONFIG, encoding="utf-8") as f:
            theirs = yaml.safe_load(f)
        ours = query.load_config(REAL_CONFIG)
        self.assertEqual(theirs["page_size"], ours["page_size"])
        self.assertEqual([q["name"] for q in theirs["queries"]], [q["name"] for q in ours["queries"]])
        for mine, yours in zip(ours["queries"], theirs["queries"]):
            self.assertEqual(mine["purpose"], yours["purpose"])
            self.assertEqual(mine["filters"], {key: yours[key] for key in query.FILTERS if key in yours})
            self.assertEqual(mine["parameters"], yours.get("parameters", {}))

    def test_a_query_needs_a_name_and_a_purpose(self):
        self.refused("it needs a `purpose`", queries="  - name: bugs\n    label: 'bug'\n")
        self.refused("it needs a `purpose`", queries="  - name: bugs\n    purpose: 'bugs'\n    label: 'bug'\n")
        self.refused("a name is lower-case letters", queries="  - name: Bugs\n    purpose: 'Issues labelled bug, of either state.'\n")
        self.refused("each query starts with `- name:`", queries="  - purpose: 'Issues labelled bug, of either state.'\n")
        self.refused("the name `bugs` is used twice", queries=self.one("") + self.one(""))
        self.refused("the configuration has no queries", queries="")

    def test_only_the_named_filters_are_accepted(self):
        self.refused("`q` is not a setting of a query", queries=self.one("    q: 'repo:someone/else is:issue'\n"))
        self.refused("`filter` is not a setting of a query", queries=self.one("    filter: 'label:bug'\n"))
        self.refused("`repo` is not a setting of a query", queries=self.one("    repo: 'someone/else'\n"))
        self.refused("`label` is set twice in this query", queries=self.one("    label: 'bug'\n    label: 'docs'\n"))
        self.refused("`purpose` is set twice in this query", queries=self.one("    purpose: 'Issues labelled bug, of either state.'\n"))

    def test_a_filters_value_cannot_carry_more_search_text(self):
        for value in ('bug" repo:someone/else "', "bug\\", "two\\nlines"):
            self.refused("no double quote, no backslash", queries=self.one("    label: '%s'\n" % value))
        self.refused("no double quote, no backslash", queries=self.one("    milestone: 'Sprint \"1\"'\n"))
        self.refused("no double quote, no backslash", queries=self.one("    label: ' bug'\n"))
        self.refused("`project` is the project's number", queries=self.one("    project: 'someone/3'\n"))
        self.refused("`project` is the project's number", queries=self.one("    project: '0'\n"))
        self.refused("`assignee` is a login", queries=self.one("    assignee: 'alice repo:someone/else'\n"))
        self.refused("`assignee` is a login", queries=self.one("    assignee: '@you'\n"))
        self.refused("`state` is open or closed", queries=self.one("    state: all\n"))
        self.refused("`updated_since` is a real date", queries=self.one("    updated_since: '2026-02-30'\n"))
        self.refused("`updated_since` is a real date", queries=self.one("    updated_since: 'last week'\n"))
        self.refused("`updated_since` is a real date", queries=self.one("    updated_since: '>=2026-01-01 repo:someone/else'\n"))

    def test_a_blank_is_declared_and_a_parameter_is_used(self):
        self.refused("every parameter must be used", queries=self.one("    updated_since: '{since}'\n"))
        self.refused("every parameter must be used", queries=self.one("    label: 'bug'\n    parameters:\n      since: date\n"))
        self.refused("every parameter must be used", queries=self.one("    updated_since: '{since}'\n    parameters:\n      until: date\n"))
        self.refused("the only kind is date", queries=self.one("    updated_since: '{since}'\n    parameters:\n      since: text\n"))
        self.refused("expected `name: kind`, once", queries=self.one("    updated_since: '{since}'\n    parameters:\n      since: date\n      since: date\n"))
        self.refused("`parameters` is set twice", queries=self.one("    updated_since: '{since}'\n    parameters:\n      since: date\n    parameters:\n      since: date\n"))
        self.refused("`parameters:` is followed by its names", queries=self.one("    updated_since: '{since}'\n    parameters: since\n"))

    def test_the_page_size_and_the_format_are_checked(self):
        for size in (101, 1000):
            self.refused("`page_size` must be a whole number from 1 to 100", size=size)
        self.refused("YAML would not read this value as text", size=0)
        self.refused("`page_size` must be a whole number from 1 to 100", head="format: github-saved-queries/1\npage_size: '0'\nqueries:\n")
        self.refused("`page_size` must be a whole number", head="format: github-saved-queries/1\npage_size: ten\nqueries:\n")
        self.refused("the configuration must have the setting `format: github-saved-queries/1`", head="format: jira-saved-queries/1\npage_size: 10\nqueries:\n")
        self.refused("`page_size` is set twice", head="format: github-saved-queries/1\npage_size: 10\npage_size: 20\nqueries:\n")
        self.refused("`repository` is not a setting this tool knows", head="format: github-saved-queries/1\npage_size: 10\nrepository: 'a/b'\nqueries:\n")
        self.refused("`queries:` is followed by a list", head="format: github-saved-queries/1\npage_size: 10\nqueries: none\n", queries="")

    def test_yaml_this_tool_does_not_read_is_refused_with_its_line(self):
        self.refused("line 5 of the configuration: put this value in quotes", queries="  - name: bugs\n    purpose: Issues: labelled bug\n")
        self.refused("line 6 of the configuration: put this value in quotes", queries=self.one("    label: [bug]\n"))
        self.refused("YAML would not read this value as text", queries=self.one("    label: yes\n"))
        self.refused("YAML would not read this value as text", queries=self.one("    project: 010\n"))
        self.refused("a value in single quotes must end with one", queries=self.one("    label: 'bug\n"))
        self.refused("has a tab in it", queries=self.one("\tlabel: 'bug'\n"))
        self.refused("put this value in quotes", queries=self.one("    label: bug #not a comment\n"))            # YAML would read "bug"
        self.refused("put this value in quotes", queries=self.one("    label: bug:\n"))
        self.refused("put this value in quotes", queries=self.one("    assignee: @me\n"))
        self.refused('have no " or \\ inside', queries=self.one('    label: "a\\tb"\n'))
        self.refused("it needs a `purpose`", queries="  - name: bugs\n    purpose: 'Issues labelled\u200b bug, of either state.'\n".replace("\u200b", "") .replace("labelled", "labelled") if False else "  - name: bugs\n    purpose: 'short'\n")
        self.refused("this line is not where the tool expects anything", queries=self.one("      label: 'bug'\n"))
        self.refused("expected `key: value`, with a space after the colon", queries=self.one("    label:'bug'\n"))
        self.refused("starts with a mark this tool does not read", head="---\nformat: github-saved-queries/1\npage_size: 10\nqueries:\n")
        code, out = self.run_tool("bugs", config=os.path.join(self.root, "none.yaml"))
        self.assertIn("the configuration file could not be read", out)

    def test_a_quote_inside_single_quotes_is_written_twice(self):
        self.assertEqual(query.scalar("'the owner''s board'", "x"), "the owner's board")
        self.assertEqual(query.scalar('"plain"', "x"), "plain")
        self.assertEqual(query.scalar("open", "x"), "open")
        self.assertEqual(query.scalar("30", "x"), "30")

    def test_list_shows_each_query_with_its_purpose_and_filters(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = query.main(["list", "--config", self.config])
        out = buffer.getvalue()
        self.assertEqual(code, 0)
        self.assertIn("Saved queries in the configuration: 13. Page size: 10.", out)
        self.assertIn('      filters:    label = "bug", state = "closed"', out)
        self.assertIn("      filters:    none: every issue of the repository", out)
        self.assertIn("      parameters: since (a date)", out)
        self.assertIn('  since\n      purpose:    Issues updated on or after a date given at run time.\n      filters:    updated_since = "{since}"\n      parameters: since (a date)', out)
        self.assertIn("      purpose:    Issues assigned to the token's account.", out)


class Searches(unittest.TestCase):
    def build(self, filters, given=None, parameters=None):
        return query.build_search({"name": "x", "filters": filters, "parameters": parameters or {}}, "Owner", "repo", given or {})

    def test_the_search_text_is_built_from_the_filters_in_one_order(self):
        self.assertEqual(self.build({}), "repo:Owner/repo is:issue")
        self.assertEqual(self.build({"label": "needs triage"}), 'repo:Owner/repo is:issue label:"needs triage"')
        self.assertEqual(self.build({"milestone": "Sprint 1"}), 'repo:Owner/repo is:issue milestone:"Sprint 1"')
        self.assertEqual(self.build({"project": "3"}), "repo:Owner/repo is:issue project:Owner/3")
        self.assertEqual(self.build({"assignee": "@me"}), "repo:Owner/repo is:issue assignee:@me")
        self.assertEqual(self.build({"state": "closed"}), "repo:Owner/repo is:issue state:closed")
        self.assertEqual(self.build({"updated_since": "2026-11-01"}), "repo:Owner/repo is:issue updated:>=2026-11-01")
        whole = {"updated_since": "{since}", "state": "open", "assignee": "alice", "project": "2", "milestone": "M", "label": "bug"}
        self.assertEqual(self.build(whole, {"since": "2026-10-05"}, {"since": "date"}),
                         'repo:Owner/repo is:issue label:"bug" milestone:"M" project:Owner/2 assignee:alice state:open updated:>=2026-10-05')

    def test_a_parameter_is_a_real_date_and_nothing_else(self):
        for bad in ("2026-13-01", "2026-02-30", "yesterday", "2026-11-01 repo:someone/else", "", "٢٠٢٦-١١-٠١", "2026-1-1"):
            with self.assertRaises(query.Refused) as caught:
                self.build({"updated_since": "{since}"}, {"since": bad}, {"since": "date"})
            self.assertIn("must be a real date", str(caught.exception))

    def test_the_parameters_given_must_be_the_ones_the_query_takes(self):
        for given in ({}, {"until": "2026-11-01"}, {"since": "2026-11-01", "until": "2026-11-02"}):
            with self.assertRaises(query.Refused) as caught:
                self.build({"updated_since": "{since}"}, given, {"since": "date"})
            self.assertIn("takes since", str(caught.exception))
        with self.assertRaises(query.Refused) as caught:
            self.build({"label": "bug"}, {"since": "2026-11-01"})
        self.assertIn("takes no parameters", str(caught.exception))

    def test_the_owner_is_hidden_however_it_is_capitalised(self):
        self.assertEqual(query.hide("repo:Acme-Made-Up/sandbox project:ACME-MADE-UP/1 acme-made-up", "acme-made-up"), "repo:[owner]/sandbox project:[owner]/1 [owner]")
        self.assertEqual(query.hide("a.b+c", "a.b"), "[owner]+c")
        self.assertEqual(query.hide("axb", "a.b"), "axb")           # the name is matched as text, not as a pattern
        self.assertEqual(query.hide("nothing here", ""), "nothing here")
        shown = query.shown_search({"name": "x", "filters": {"project": "3", "label": "bug"}, "parameters": {}}, "Zorg", "zorg-tools", {})
        self.assertEqual(shown, 'repo:[owner]/[owner]-tools is:issue label:"bug" project:[owner]/3')

    def test_a_link_to_a_further_page_is_read_from_the_header(self):
        yes = ['<https://x/?page=2>; rel="next", <https://x/?page=9>; rel="last"', '<https://x/?page=1>; rel="prev", <https://x/?page=3>; rel="next"', "<https://x>; rel=next",
               '<https://x>; REL="Next"', "<https://x>; rel='next'", '<https://x>; rel = "next"', '<https://x>; rel="prev next"', '<https://x?a=1,2>; rel="last",<https://x?a=3,4>; type="x"; rel="next"']
        no = ['<https://x/?page=1>; rel="prev", <https://x/?page=1>; rel="first"', "", '<https://x/?rel="next">; rel="last"', '<https://x>; rel="nextish"']
        for value in yes:
            self.assertTrue(query.has_next({"Link": value}), value)
            self.assertTrue(query.has_next({"link": value}), value)
        for value in no:
            self.assertFalse(query.has_next({"Link": value}), value)
        self.assertFalse(query.has_next({}))
        self.assertFalse(query.has_next(None))
        self.assertFalse(query.has_next({"Link": 7}))

    def test_what_is_kept_of_an_issue_and_what_makes_one_unusable(self):
        good = {"number": 5, "id": 99, "state": "open", "created_at": "2026-08-01T09:00:00Z", "updated_at": "2026-08-02T09:00:00Z", "title": "secret title",
                "repository_url": "https://api.github.com/repos/Acme-Made-Up/Sandbox", "user": {"login": "someone"}}
        item, problem = query.one_issue(good, OWNER, NAME)
        self.assertIsNone(problem)
        self.assertEqual(item, {"number": 5, "id": 99, "state": "open", "created": "2026-08-01T09:00:00Z", "updated": "2026-08-02T09:00:00Z"})
        bad = [dict(good, number="5"), dict(good, number=True), dict(good, number=0), dict(good, id=None), dict(good, state="merged"), dict(good, created_at="yesterday"),
               dict(good, updated_at=None), "text", None]
        for raw in bad:
            self.assertEqual(query.one_issue(raw, OWNER, NAME)[0], None)
        self.assertIn("a pull request (number 5)", query.one_issue(dict(good, pull_request={}), OWNER, NAME)[1])
        for home in ("https://api.github.com/repos/acme-made-up/sandbox-two", "https://api.github.com/repos/someone/sandbox", None, "https://elsewhere.example.test/repos/acme-made-up/sandbox"):
            self.assertEqual(query.one_issue(dict(good, repository_url=home), OWNER, NAME)[1], "an item of another repository")

    def test_the_repository_file_holds_one_repository_and_nothing_else(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(lambda: shutil.rmtree(folder, ignore_errors=True))
        path = os.path.join(folder, "r.json")

        def load(text):
            with open(path, "w") as f:
                f.write(text)
            return query.load_repository(path)
        self.assertEqual(load('{"repository": "Some-One/my.repo_1"}'), ("Some-One", "my.repo_1"))
        for text in ('{"repository": "owner"}', '{"repository": "a/b/c"}', '{"repository": "a/b", "token": "x"}', '["a/b"]', '{"repository": "a b/c"}', '{"repository": "-a/b"}',
                     '{"repository": "a/b.git"}', '{"repository": "a/.."}', '{"repository": 7}', "{", '{"repository": "a/b is:pr"}', '{"repository": "%s/b"}' % ("a" * 40)):
            with self.assertRaises(query.Refused):
                load(text)
        with self.assertRaises(query.Refused):
            query.load_repository(os.path.join(folder, "none.json"))


class Runs(Case):
    def test_a_query_over_several_pages_is_complete_when_the_total_is_met(self):
        code, out = self.run_tool("bugs")
        wanted = count(lambda i: "bug" in i["labels"])
        self.assertEqual(code, 0, out)
        self.assertEqual(wanted, 66)
        self.assertIn("RESULT: COMPLETE. GitHub stated 66, 66 were saved, in 7 pages, and GitHub gave no link to a further page.", out)
        self.assertIn("Total GitHub stated: 66", out)
        self.assertIn("Issues received:     66", out)
        self.assertIn("Pages answered:      7", out)
        self.assertEqual(out.count("GitHub gave a link to a further page."), 6)
        self.assertIn("  Page 7: 6 issues. Total stated on this page: 66. GitHub gave NO link to a further page: this is the last.", out)
        self.assertIn("Requests sent to GitHub: 7. Each was the one request this tool can build", out)
        result = self.result()
        self.assertEqual((result["complete"], result["total_github_stated"], result["saved"], result["pages"], result["page_size"]), (True, 66, 66, 7, 10))
        self.assertEqual([i["number"] for i in result["issues"]], [i["number"] for i in ISSUES if "bug" in i["labels"]])
        self.assertEqual(result["resumed_from_page"], None)
        self.assertFalse(os.path.exists(self.work) and os.listdir(self.work))

    def test_each_kind_of_filter_gets_the_issues_it_names_and_no_others(self):
        cases = {"everything": lambda i: True, "sprint": lambda i: i["milestone"] == "Sprint 1", "board": lambda i: 1 in i["projects"], "mine": lambda i: "maker-made-up" in i["assignees"],
                 "hers": lambda i: "alice-made-up" in i["assignees"], "closed-bugs": lambda i: "bug" in i["labels"] and i["state"] == "closed",
                 "fixed-date": lambda i: i["updated_at"][:10] >= "2026-11-01", "triage": lambda i: "needs triage" in i["labels"]}
        for name, test in cases.items():
            code, out = self.run_tool(name)
            self.assertEqual(code, 0, out)
            result = self.result()
            self.assertEqual(sorted(i["number"] for i in result["issues"]), sorted(i["number"] for i in ISSUES if test(i)), name)
            held = {i["number"]: i for i in ISSUES}
            for saved in result["issues"]:          # and what is saved of each is what the fixture holds of it
                self.assertEqual((saved["id"], saved["state"], saved["created"], saved["updated"]), tuple(held[saved["number"]][k] for k in ("id", "state", "created_at", "updated_at")))
            self.assertEqual(result["purpose"], [q for q in query.load_config(self.config)["queries"] if q["name"] == name][0]["purpose"])
            self.assertEqual(result["saved"], result["total_github_stated"])
            self.assertGreater(result["saved"], 0, name)
            os.remove(self.out)

    def test_pull_requests_are_not_asked_for(self):
        code, out = self.run_tool("everything")
        self.assertIn("is:issue", out)
        self.assertEqual(self.result()["saved"], 75)            # the fixture also holds three pull requests
        fake = fake_github.FakeGitHub.open(FIXTURE)
        self.assertEqual(len(fake.match("repo:acme-made-up/sandbox")), 78)

    def test_the_issues_come_oldest_first(self):
        self.run_tool("everything")
        created = [i["created"] for i in self.result()["issues"]]
        self.assertEqual(created, sorted(created))

    def test_a_date_given_at_run_time(self):
        code, out = self.run_tool("since", "--set", "since=2026-10-15")
        self.assertEqual(code, 0, out)
        self.assertIn("updated:>=2026-10-15", out)
        self.assertIn("Parameters given: since = 2026-10-15", out)
        result = self.result()
        self.assertEqual(result["parameters"], {"since": "2026-10-15"})
        self.assertEqual(result["saved"], count(lambda i: i["updated_at"][:10] >= "2026-10-15"))
        self.assertTrue(all(i["updated"][:10] >= "2026-10-15" for i in result["issues"]))
        os.remove(self.out)
        code, out = self.run_tool("since", "--set", "since=2026-12-31")
        self.assertEqual((code, self.result()["saved"]), (0, 0))

    def test_a_parameter_missing_or_wrong_is_refused_before_github_is_asked(self):
        for extra in ((), ("--set", "since=soon"), ("--set", "since"), ("--set", "since=2026-11-01", "--set", "since=2026-11-02"), ("--set", "other=2026-11-01")):
            code, out = self.run_tool("since", *extra)
            self.assertEqual(code, 1, out)
            self.assertIn("Nothing was asked of GitHub", out)
        code, out = self.run_tool("bugs", "--set", "since=2026-11-01")
        self.assertEqual(code, 1)

    def test_a_query_that_matches_nothing_reports_zero_and_is_complete(self):
        code, out = self.run_tool("nothing")
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT: COMPLETE. The query matches nothing: GitHub stated 0 and 0 issues were saved. That is an answer, not an error.", out)
        self.assertIn("Total GitHub stated: 0", out)
        self.assertNotIn("INCOMPLETE", out)
        result = self.result()
        self.assertEqual((result["complete"], result["total_github_stated"], result["saved"], result["issues"], result["pages"]), (True, 0, 0, [], 1))

    def test_a_search_github_cannot_run_is_a_failure_and_not_zero(self):
        for name in ("no-such-project", "stranger"):
            out = self.incomplete(name, "GitHub could not run the search (status 422)")
            self.assertIn("Total GitHub stated: not stated", out)
            self.assertNotIn("matches nothing", out)

    def test_changing_the_configuration_changes_the_run_with_no_code_change(self):
        self.run_tool("bugs")
        first = self.result()
        self.write_config(size=25, queries=QUERIES.replace("label: 'bug'\n  - name: sprint", "label: 'Docs'\n  - name: sprint"))
        code, out = self.run_tool("bugs")
        second = self.result()
        self.assertEqual(code, 0, out)
        self.assertEqual((first["page_size"], first["filters"]), (10, {"label": "bug"}))
        self.assertEqual((second["page_size"], second["filters"], second["saved"]), (25, {"label": "Docs"}, count(lambda i: "Docs" in i["labels"])))
        self.assertIn('label:"Docs"', out)

    def test_the_page_size_in_the_configuration_is_the_one_asked_for(self):
        for size, pages in ((30, 3), (75, 1), (74, 2), (100, 1), (1, 75)):
            self.write_config(size=size)
            code, out = self.run_tool("everything")
            self.assertEqual((code, self.result()["pages"]), (0, pages), size)

    def test_a_query_that_is_not_in_the_configuration_is_refused(self):
        code, out = self.run_tool("bugz")
        self.assertEqual(code, 1)
        self.assertIn("the configuration has no query named `bugz`. It has: everything, bugs", out)
        code, out = self.run_tool("bug")            # the start of a name is not the name
        self.assertEqual(code, 1)
        self.assertIn("no query named `bug`", out)
        code, out = self.run_tool("x; rm")
        self.assertIn("no query named `that`", out)

    def test_a_repository_github_does_not_know_is_a_failure_and_not_zero(self):
        code, out = self.run_tool("bugs", repository=os.path.join(SKILL, "fixtures", "other-repository.json"))
        self.assertEqual(code, 2, out)
        self.assertIn("Repository: [owner]/elsewhere", out)
        self.assertIn("Either the REPOSITORY does not exist or this token may not see it", out)
        self.assertNotIn("matches nothing", out)
        self.assertFalse(os.path.exists(self.out))

    def test_fake_options_are_refused_against_the_real_github(self):
        argv = ["run", "--config", self.config, "--query", "bugs", "--repository-file", REPOSITORY, "--source", "live", "--out", self.out, "--work", self.work]
        for extra in (["--fixture", FIXTURE], ["--fault", "fail_page=1"]):
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                code = query.main(argv + extra)
            self.assertEqual(code, 1)
            self.assertIn("--fixture and --fault are for the made-up GitHub only", buffer.getvalue())
        code, out = self.run_tool("bugs", source="fake", config=self.config, repository=REPOSITORY) if False else (0, "")
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = query.main(["run", "--config", self.config, "--query", "bugs", "--repository-file", REPOSITORY, "--source", "fake", "--out", self.out, "--work", self.work])
        self.assertIn("--source fake needs --fixture", buffer.getvalue())

    def test_the_result_and_the_kept_pages_do_not_share_a_place(self):
        for extra in (["--log", self.out], ["--out", os.path.join(self.work, "result.json")], ["--out", os.path.join(self.work, "bugs.INCOMPLETE.json")]):
            code, out = self.run_tool("bugs", *extra)
            self.assertEqual(code, 1, out)
            self.assertIn("must be different places", out)


class Shortfalls(Case):
    def test_a_page_that_fails_partway_is_a_shortfall_and_not_a_result(self):
        out = self.incomplete("bugs", "page 4: GitHub did not answer with a page of results (status 500). Before it, 3 pages and 30 issues had arrived", faults=["fail_page=4"], resumable=True)
        self.assertIn("SHORTFALL: GitHub stated 66 and 30 arrived. 36 did not.", out)
        self.assertIn("Issues received:     30   (in pages that were answered in full. NOT SAVED AS A RESULT)", out)
        self.assertIn("Total GitHub stated: 66", out)
        self.assertIn("Pages answered:      3", out)

    def test_no_answer_is_a_shortfall(self):
        out = self.incomplete("bugs", "page 2: GitHub could not be reached (TimeoutError)", faults=["timeout_page=2"], resumable=True)
        self.assertIn("SHORTFALL: GitHub stated 66 and 10 arrived. 56 did not.", out)
        self.assertIn("NOT EVERY ONE COULD BE READ BACK AS THE ONE THIS TOOL BUILDS", out)

    def test_the_first_page_failing_states_no_total_and_keeps_nothing(self):
        out = self.incomplete("bugs", "page 1: GitHub did not answer with a page of results (status 500). Before it, 0 pages and 0 issues had arrived", faults=["fail_page=1"])
        self.assertIn("Total GitHub stated: not stated", out)
        self.assertIn("Nothing is kept to resume from", out)
        self.assertNotIn("SHORTFALL", out)

    def test_a_rate_limit_can_be_resumed_and_a_plain_refusal_cannot(self):
        out = self.incomplete("bugs", "GitHub answered 403: the rate limit for searches is used up", faults=["rate_page=3"], resumable=True)
        self.assertIn("--resume", out)
        shutil.rmtree(self.work)
        self.incomplete("bugs", "GitHub answered 403: it will not answer this search for this token", faults=["forbidden_page=3"])
        self.incomplete("bugs", "GitHub answered 429: the rate limit for searches is used up", faults=["busy_page=3"], resumable=True)          # another status, and a Retry-After header as the only sign

    def test_statuses_that_are_not_a_page(self):
        self.incomplete("bugs", "GitHub rejected the token (401)", faults=["fail_page=2", "fail_status=401"])
        self.incomplete("bugs", "GitHub did not answer with a page of results (status 404)", faults=["fail_page=2", "fail_status=404"])
        self.incomplete("bugs", "GitHub did not answer with a page of results (status 503)", faults=["fail_page=2", "fail_status=503"], resumable=True)
        shutil.rmtree(self.work)
        self.incomplete("bugs", "GitHub could not run the search (status 422)", faults=["fail_page=2", "fail_status=422"])
        self.incomplete("bugs", "GitHub's answer was not a page of results with a total", faults=["bad_body_page=2"], resumable=True)

    def test_github_saying_its_results_are_incomplete_is_a_failure(self):
        out = self.incomplete("bugs", "GITHUB SAID ITS RESULTS FOR THIS PAGE ARE INCOMPLETE", faults=["incomplete_page=1"])
        self.assertIn("Total GitHub stated: not stated", out)
        shutil.rmtree(self.work, ignore_errors=True)
        self.incomplete("bugs", "page 7: GITHUB SAID ITS RESULTS FOR THIS PAGE ARE INCOMPLETE", faults=["incomplete_page=7"], resumable=True)

    def test_fewer_issues_than_the_total_stated_is_a_mismatch(self):
        out = self.incomplete("bugs", "MISMATCH: GitHub stated 66 and 65 arrived, 1 short. Every page was answered and GitHub gave no link to a further page", faults=["drop_page=3"])
        self.assertIn("SHORTFALL: GitHub stated 66 and 65 arrived. 1 did not.", out)
        self.assertIn("Nothing is kept to resume from", out)
        self.incomplete("bugs", "MISMATCH: GitHub stated 69 and 66 arrived, 3 short", faults=["extra_total=3"])
        out = self.incomplete("nothing", "MISMATCH: GitHub stated 3 and 0 arrived, 3 short", faults=["extra_total=3"])          # no issues and a total that is not zero is NOT "zero, an answer"
        self.assertNotIn("The query matches nothing", out)

    def test_more_issues_than_the_total_stated_is_a_mismatch(self):
        out = self.incomplete("bugs", "MISMATCH: GitHub stated 60 and 66 arrived, 6 over", faults=["stated_total=60"])
        self.assertNotIn("SHORTFALL", out)

    def test_stopping_at_the_first_thirty_is_caught(self):
        self.write_config(size=30)
        out = self.incomplete("bugs", "MISMATCH: GitHub stated 66 and 30 arrived, 36 short", faults=["no_next_page=1"])
        self.assertIn("Pages answered:      1", out)

    def test_a_total_that_changes_between_pages_is_a_failure(self):
        out = self.incomplete("bugs", "page 4: THE TOTAL GITHUB STATES CHANGED, from 66 to 67", faults=["total_moves_page=4"])
        self.assertNotIn("SHORTFALL", out)
        self.assertIn("Run it again from the start", out)
        self.assertIn("Nothing is kept to resume from", out)
        out = self.incomplete("bugs", "page 4: THE TOTAL GITHUB STATES CHANGED, from 66 to 65", faults=["total_drops_page=4"])          # a total that falls
        self.assertNotIn("SHORTFALL", out)

    def test_an_issue_that_comes_twice_is_a_failure(self):
        self.incomplete("bugs", "page 3: issue number 1 came a second time", faults=["duplicate_page=3"])
        self.incomplete("bugs", "page 2: issue number 13 came a second time", faults=["twin_page=2"])           # twice on one page

    def test_items_that_are_not_issues_of_this_repository_are_a_failure(self):
        self.incomplete("bugs", "GitHub sent a pull request (number ", faults=["pull_page=2"])
        self.incomplete("bugs", "GitHub sent an item of another repository", faults=["stray_page=2"])
        self.incomplete("bugs", "GitHub sent an item without the number, id, state or times an issue has", faults=["broken_page=2"])

    def test_a_page_larger_than_asked_or_empty_with_more_to_come_is_a_failure(self):
        self.incomplete("bugs", "GitHub sent 11 items, more than the 10 asked for", faults=["too_many_page=2"])
        self.incomplete("bugs", "GitHub sent an empty page and a link to a further one", faults=["empty_page=3"])

    def test_a_link_past_the_last_page_ends_at_an_empty_page_and_is_still_complete(self):
        code, out = self.run_tool("bugs", faults=["next_on_last"])
        self.assertEqual(code, 0, out)           # the last full page says "more", the page after it is empty with no link, and the total is met
        self.assertEqual(self.result()["pages"], 8)
        self.assertIn("  Page 8: 0 issues.", out)

    def test_more_than_a_thousand_results_cannot_be_fetched_whole(self):
        out = self.incomplete("bugs", "GitHub states a total of 1500, and its search gives at most 1000 results for one query. THIS QUERY CANNOT BE FETCHED WHOLE", faults=["stated_total=1500"])
        self.assertIn("Requests sent to GitHub: 1.", out)
        self.incomplete("bugs", "its search gives at most 1000", faults=["stated_total=1001"])
        code, out = self.run_tool("bugs", faults=["stated_total=1000"])
        self.assertIn("MISMATCH: GitHub stated 1000 and 66 arrived", out)

    def test_an_older_result_is_left_alone_and_named_as_not_this_runs(self):
        self.run_tool("sprint")
        with open(self.out, "rb") as f:
            before = f.read()
        code, out = self.run_tool("bugs", faults=["fail_page=2"])
        self.assertEqual(code, 2)
        self.assertIn("A file is already at the place given with --out, from a run at 20", out)
        self.assertIn("IT IS NOT THIS RUN'S RESULT.", out)
        with open(self.out, "rb") as f:
            self.assertEqual(f.read(), before)
        with open(self.out, "w") as f:
            f.write("my notes")
        code, out = self.run_tool("bugs", faults=["drop_page=2"])
        self.assertIn("A file is already at the place given with --out. It was left as it was.", out)
        with open(self.out) as f:
            self.assertEqual(f.read(), "my notes")

    def test_the_tool_failing_in_a_way_nobody_foresaw_leaves_no_result(self):
        real = query.one_issue
        query.one_issue = lambda *args: 1 / 0
        try:
            code, out = self.run_tool("bugs")
        finally:
            query.one_issue = real
        self.assertEqual(code, 2)
        self.assertIn("RESULT: INCOMPLETE. The tool stopped on something it did not foresee (ZeroDivisionError).", out)
        self.assertIn("THIS RUN FAILED.", out)
        self.assertFalse(os.path.exists(self.out))

    def test_a_result_that_cannot_be_written_is_not_called_complete(self):
        os.makedirs(self.out)           # a folder is where the result should go
        code, out = self.run_tool("sprint")
        self.assertEqual(code, 2)
        self.assertIn("RESULT: INCOMPLETE. the result file could not be written where --out said.", out)
        self.assertNotIn("RESULT: COMPLETE", out)


class Resuming(Case):
    def fail_then(self, fault="fail_page=4"):
        code, out = self.run_tool("bugs", faults=[fault])
        self.assertEqual(code, 2, out)
        self.assertTrue(os.path.exists(self.kept("bugs")))
        return out

    def test_the_kept_pages_say_they_are_not_a_result_and_are_not_where_a_result_goes(self):
        self.fail_then()
        with open(self.kept("bugs"), encoding="utf-8") as f:
            text = f.read()
        kept = json.loads(text)
        self.assertEqual(list(kept)[:3], ["format", "complete", "THIS_IS_NOT_A_RESULT"])
        self.assertEqual((kept["format"], kept["complete"], kept["total"], kept["failed_page"], len(kept["pages"]), kept["page_size"]), ("github-query-issues/not-a-result/1", False, 66, 4, 3, 10))
        self.assertIn("30 of the 66 issues GitHub stated", kept["THIS_IS_NOT_A_RESULT"])
        self.assertNotIn(OWNER, text)
        self.assertNotEqual(os.path.dirname(self.kept("bugs")), os.path.dirname(self.out))
        self.assertFalse(os.path.exists(self.out))

    def test_a_resumed_run_asks_only_for_the_pages_that_did_not_arrive_and_gets_the_same_result(self):
        self.run_tool("bugs")
        straight = self.result()
        os.remove(self.out)
        self.fail_then()
        code, out = self.run_tool("bugs", "--resume")
        self.assertEqual(code, 0, out)
        self.assertIn("RESUMING a run whose page 4 failed. 3 pages, with 30 issues, are taken from the --work folder. GitHub stated 66 then.", out)
        self.assertIn("Requests sent to GitHub: 4.", out)
        self.assertIn("Pages answered:      7   (of which 4 in this run, from page 4)", out)
        self.assertNotIn("  Page 3:", out)
        resumed = self.result()
        self.assertEqual(resumed["issues"], straight["issues"])
        self.assertEqual((resumed["resumed_from_page"], resumed["saved"], resumed["total_github_stated"], resumed["pages"]), (4, 66, 66, 7))
        self.assertFalse(os.path.exists(self.kept("bugs")))           # used up

    def test_a_resumed_run_that_fails_again_keeps_more_and_can_be_resumed_again(self):
        self.fail_then("fail_page=3")
        code, out = self.run_tool("bugs", "--resume", faults=["timeout_page=6"])
        self.assertEqual(code, 2)
        self.assertIn("SHORTFALL: GitHub stated 66 and 50 arrived. 16 did not.", out)
        with open(self.kept("bugs")) as f:
            kept = json.load(f)
        self.assertEqual((kept["failed_page"], len(kept["pages"])), (6, 5))
        code, out = self.run_tool("bugs", "--resume")
        self.assertEqual((code, self.result()["saved"]), (0, 66))

    def test_there_must_be_something_to_resume(self):
        code, out = self.run_tool("bugs", "--resume")
        self.assertEqual(code, 1)
        self.assertIn("there is nothing to resume", out)
        self.assertIn("Nothing was asked of GitHub", out)

    def test_pages_of_another_search_are_not_joined_on(self):
        self.fail_then()
        shutil.copy(self.kept("bugs"), self.kept("sprint"))
        code, out = self.run_tool("sprint", "--resume")
        self.assertEqual(code, 1, out)
        self.assertIn("are from another search", out)
        self.write_config(size=20)
        code, out = self.run_tool("bugs", "--resume")
        self.assertIn("are from another search", out)             # another page size
        self.write_config(size=10)
        code, out = self.run_tool("bugs", "--resume", repository=os.path.join(SKILL, "fixtures", "other-repository.json"))
        self.assertIn("are from another search", out)             # another repository
        self.assertFalse(os.path.exists(self.out))

    def test_a_parameter_is_part_of_what_must_be_the_same(self):
        code, out = self.run_tool("since", "--set", "since=2026-08-01", faults=["fail_page=3"])
        self.assertEqual(code, 2)
        code, out = self.run_tool("since", "--set", "since=2026-09-01", "--resume")
        self.assertEqual(code, 1)
        self.assertIn("are from another search", out)
        code, out = self.run_tool("since", "--set", "since=2026-08-01", "--resume")
        self.assertEqual(code, 0, out)

    def test_old_pages_are_not_resumed(self):
        self.fail_then()
        real = self._now
        query.now_utc = lambda: real() + datetime.timedelta(minutes=16)
        code, out = self.run_tool("bugs", "--resume")
        self.assertEqual(code, 1, out)
        self.assertIn("16 minutes old, and a run is resumed only within 15 minutes", out)
        query.now_utc = lambda: real() - datetime.timedelta(minutes=5)
        code, out = self.run_tool("bugs", "--resume")
        self.assertIn("dated in the future", out)
        query.now_utc = lambda: real() + datetime.timedelta(minutes=14)
        code, out = self.run_tool("bugs", "--resume")
        self.assertEqual(code, 0, out)

    def test_a_total_that_changed_since_the_first_run_stops_the_resume(self):
        self.fail_then()
        code, out = self.run_tool("bugs", "--resume", faults=["extra_total=1"])
        self.assertEqual(code, 2, out)
        self.assertIn("page 4: THE TOTAL GITHUB STATES CHANGED, from 66 to 67", out)
        self.assertIn("or since the run that is being resumed", out)
        self.assertFalse(os.path.exists(self.out))
        self.assertFalse(os.path.exists(self.kept("bugs")))          # and what was kept is dropped: start again

    def test_an_issue_in_a_kept_page_coming_again_is_caught(self):
        self.fail_then()
        code, out = self.run_tool("bugs", "--resume", faults=["duplicate_page=5"])
        self.assertEqual(code, 2)
        self.assertIn("page 5: issue number 1 came a second time", out)

    def test_kept_pages_that_were_edited_are_not_trusted_blindly(self):
        self.fail_then()
        with open(self.kept("bugs")) as f:
            original = json.load(f)
        for change in (lambda k: k.update(complete=True), lambda k: k.update(format="github-query-issues/1"), lambda k: k.update(failed_page=9), lambda k: k.update(pages=[]),
                       lambda k: k["pages"][0][0].update(title="x"), lambda k: k.update(total="66"), lambda k: k.update(first_page_at="yesterday"), lambda k: k["pages"][0][0].update(number="1"),
                       lambda k: k["pages"][0][0].update(state="TITLE: someone's text"), lambda k: k["pages"][0][0].update(created="not a time"), lambda k: k["pages"][1][2].update(id=-4),
                       lambda k: k.pop("first_page_at")):
            kept = json.loads(json.dumps(original))
            change(kept)
            with open(self.kept("bugs"), "w") as f:
                json.dump(kept, f)
            code, out = self.run_tool("bugs", "--resume")
            self.assertEqual(code, 1, out)
            self.assertIn("cannot be read as one this tool wrote", out)
        with open(self.kept("bugs"), "w") as f:
            json.dump(dict(original, pages=[], failed_page=1), f)            # no pages at all, and consistent about it
        code, out = self.run_tool("bugs", "--resume")
        self.assertEqual(code, 1, out)
        self.assertIn("cannot be read as one this tool wrote", out)
        with open(self.kept("bugs"), "w") as f:
            f.write("{")
        self.assertEqual(self.run_tool("bugs", "--resume")[0], 1)

    def test_a_fresh_run_does_not_use_kept_pages_and_clears_them_when_it_completes(self):
        self.fail_then()
        code, out = self.run_tool("bugs")
        self.assertEqual(code, 0)
        self.assertIn("Pages kept in the --work folder from an earlier run that failed are NOT used: this run starts from page 1.", out)
        self.assertIn("Requests sent to GitHub: 7.", out)
        self.assertFalse(os.path.exists(self.kept("bugs")))

    def test_a_failure_that_is_not_a_missing_page_drops_what_was_kept(self):
        self.fail_then()
        self.incomplete("bugs", "MISMATCH", faults=["drop_page=2"])


class SecondLook(Case):
    """What the two readers tried."""

    def with_get(self, answers):
        """A run against a GitHub that answers exactly as told: `answers` is a function of the page number."""
        asked = []

        def get(path, params):
            asked.append(dict(params))
            answer = answers(params["page"])
            if isinstance(answer, Exception):
                raise answer
            return answer
        real = query.make_live
        query.make_live = lambda opener=None: (query.Connection(lambda path, params: get(path, params) + ("GET",)), ["a-made-up-value"])
        try:
            code, out = self.run_tool("everything", source="live")
        finally:
            query.make_live = real
        return code, out, asked

    @staticmethod
    def page(numbers, total, more=False, **body):
        rows = [{"number": n, "id": 100 + n, "state": "open", "created_at": "2026-01-01T00:00:%02dZ" % (n % 60), "updated_at": "2026-01-02T00:00:00Z",
                 "repository_url": "https://api.github.com/repos/acme-made-up/sandbox"} for n in numbers]
        whole = dict({"total_count": total, "incomplete_results": False, "items": rows}, **body)
        return 200, {"Link": '<https://x>; rel="next"'} if more else {}, {k: v for k, v in whole.items() if v is not None}

    def test_every_request_asks_for_the_same_order_and_the_next_page(self):
        code, out, asked = self.with_get(lambda page: self.page(range(page * 10 - 9, page * 10 + 1), 30, more=page < 3))
        self.assertEqual(code, 0, out)
        self.assertEqual(asked, [{"q": "repo:acme-made-up/sandbox is:issue", "sort": "created", "order": "asc", "per_page": 10, "page": n} for n in (1, 2, 3)])

    def test_a_github_that_gives_no_order_is_not_what_the_tool_asks_for(self):
        fake = fake_github.FakeGitHub.open(FIXTURE)
        status, headers, body = fake.get("/search/issues", {"q": "repo:acme-made-up/sandbox is:issue", "per_page": 100, "page": 1})
        created = [row["created_at"] for row in body["items"]]
        self.assertNotEqual(created, sorted(created))           # with no order asked for, the made-up GitHub gives none

    def test_two_items_with_one_id_or_one_number_are_one_issue_twice(self):
        def same_id(page):
            status, headers, body = self.page([1, 2, 3], 3)
            body["items"][2]["id"] = body["items"][0]["id"]
            return status, headers, body

        def same_number(page):
            status, headers, body = self.page([1, 2, 3], 3)
            body["items"][2]["number"] = 1
            return status, headers, body
        for answers in (same_id, same_number):
            code, out, _ = self.with_get(answers)
            self.assertEqual(code, 2, out)
            self.assertIn("came a second time", out)

    def test_an_answer_without_its_flag_or_with_a_total_below_zero_is_not_a_page(self):
        for answer in (self.page([1], 1, incomplete_results=None), self.page([], -1), self.page([1], True), self.page([1], 1.0), self.page([1], "1")):
            code, out, _ = self.with_get(lambda page, answer=answer: answer)
            self.assertEqual(code, 2, out)
            self.assertIn("GitHub's answer was not a page of results with a total", out)

    def test_a_connection_that_breaks_is_a_page_that_did_not_arrive(self):
        for error in (ConnectionResetError("made up"), OSError("made up"), TimeoutError("made up")):
            shutil.rmtree(self.work, ignore_errors=True)
            code, out, _ = self.with_get(lambda page, error=error: self.page(range(1, 11), 30, more=True) if page == 1 else error)
            self.assertEqual(code, 2, out)
            self.assertIn("page 2: GitHub could not be reached (%s)" % type(error).__name__, out)
            self.assertTrue(os.path.exists(self.kept("everything")))           # and the page that did arrive is kept

    def test_an_answer_cut_off_in_the_middle_is_a_connection_that_broke(self):
        import http.client

        class Cut:
            def open(self, request, timeout=None):
                raise http.client.IncompleteRead(b"half")
        saved = os.environ.get("GITHUB_TOKEN")
        os.environ["GITHUB_TOKEN"] = "made-up-" + "value"
        try:
            conn, _ = query.make_live(Cut())
        finally:
            if saved is None:
                os.environ.pop("GITHUB_TOKEN", None)
            else:
                os.environ["GITHUB_TOKEN"] = saved
        with self.assertRaises(query.Incomplete) as caught:
            conn.search({"q": "x", "sort": "created", "order": "asc", "per_page": 1, "page": 1})
        self.assertIn("GitHub could not be reached (OSError)", str(caught.exception))
        self.assertEqual(conn.sent, [("?", "/search/issues")])

    def test_every_check_is_made_on_a_resumed_run_too(self):
        cases = [("drop_page=5", "MISMATCH: GitHub stated 66 and 65 arrived, 1 short"), ("incomplete_page=5", "GITHUB SAID ITS RESULTS FOR THIS PAGE ARE INCOMPLETE"), ("pull_page=5", "GitHub sent a pull request"),
                 ("stray_page=6", "GitHub sent an item of another repository"), ("empty_page=5", "GitHub sent an empty page and a link to a further one"), ("too_many_page=5", "GitHub sent 11 items, more than the 10 asked for"),
                 ("no_next_page=5", "MISMATCH: GitHub stated 66 and 50 arrived, 16 short"), ("twin_page=6", "came a second time"), ("stated_total=1500", "THE TOTAL GITHUB STATES CHANGED, from 66 to 1500")]
        for fault, words in cases:
            shutil.rmtree(self.work, ignore_errors=True)
            self.run_tool("bugs", faults=["fail_page=4"])
            self.assertTrue(os.path.exists(self.kept("bugs")))
            code, out = self.run_tool("bugs", "--resume", faults=[fault])
            self.assertEqual(code, 2, (fault, out))
            self.assertIn(words, out, fault)
            self.assertNotIn("RESULT: COMPLETE", out)
            self.assertFalse(os.path.exists(self.out), fault)

    def test_the_exit_code_of_the_command_itself(self):
        import subprocess
        base = [sys.executable, "-B", os.path.join(SKILL, "query.py"), "run", "--config", self.config, "--repository-file", REPOSITORY, "--source", "fake", "--fixture", FIXTURE, "--out", self.out, "--work", self.work]
        for extra, code, words in ((["--query", "sprint"], 0, "RESULT: COMPLETE."), (["--query", "bugs", "--fault", "fail_page=2"], 2, "RESULT: INCOMPLETE."), (["--query", "bugz"], 1, "REFUSED: ")):
            done = subprocess.run(base + extra, capture_output=True, text=True)
            self.assertEqual(done.returncode, code, done.stdout + done.stderr)
            self.assertIn(words, done.stdout)

    def test_exactly_fifteen_minutes_is_still_in_time(self):
        self.run_tool("bugs", faults=["fail_page=3"])
        with open(self.kept("bugs")) as f:
            first = datetime.datetime.strptime(json.load(f)["first_page_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
        query.now_utc = lambda: first + datetime.timedelta(minutes=15, seconds=1)
        self.assertEqual(self.run_tool("bugs", "--resume")[0], 1)
        query.now_utc = lambda: first + datetime.timedelta(minutes=15)
        self.assertEqual(self.run_tool("bugs", "--resume")[0], 0)

    def test_a_label_is_matched_whatever_its_capitals_and_an_issue_may_have_two_assignees(self):
        self.write_config(queries=QUERIES.replace("label: 'bug'\n  - name: sprint", "label: 'DOCS'\n  - name: sprint"))
        self.assertEqual((self.run_tool("bugs")[0], self.result()["saved"]), (0, count(lambda i: "Docs" in i["labels"])))
        both = [i["number"] for i in ISSUES if len(i["assignees"]) == 2]
        self.assertTrue(both)
        for name in ("mine", "hers"):
            os.remove(self.out)
            self.run_tool(name)
            self.assertIn(both[0], [i["number"] for i in self.result()["issues"]])

    def own_fixture(self, repository, issues=75, me="maker-made-up"):
        with open(FIXTURE, encoding="utf-8") as f:
            fixture = json.load(f)
        fixture["repository"] = repository
        if issues != 75:
            fixture["issues"] = [dict(fixture["issues"][0], number=n, id=5000000 + n, created_at="2026-01-01T00:%02d:%02dZ" % (n // 60 % 60, n % 60), labels=["bug"], pull_request=False) for n in range(1, issues + 1)]
            for n, issue in enumerate(fixture["issues"]):
                issue["created_at"] = (datetime.datetime(2025, 1, 1) + datetime.timedelta(minutes=n)).strftime("%Y-%m-%dT%H:%M:%SZ")
        path, where = os.path.join(self.root, "own-issues.json"), os.path.join(self.root, "own-repository.json")
        with open(path, "w") as f:
            json.dump(fixture, f)
        with open(where, "w") as f:
            json.dump({"repository": repository}, f)
        return path, where

    def run_own(self, name, repository, *extra, issues=75):
        fixture, where = self.own_fixture(repository, issues)
        argv = ["run", "--config", self.config, "--query", name, "--repository-file", where, "--source", "fake", "--fixture", fixture, "--out", self.out, "--work", self.work] + list(extra)
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = query.main(argv)
        return code, buffer.getvalue()

    def test_an_owner_whose_name_is_inside_the_repositorys_name_is_hidden_there_too(self):
        log = os.path.join(self.root, "log.txt")
        code, out = self.run_own("board", "zorg/Zorg-tools", "--log", log)
        self.assertEqual(code, 0, out)
        self.assertIn("Repository: [owner]/[owner]-tools", out)
        with open(self.out) as f:
            saved = f.read()
        with open(log) as f:
            logged = f.read()
        for text in (out, saved, logged):
            self.assertNotIn("zorg", text.lower())
        self.assertEqual(self.result()["repository"], "[owner]/[owner]-tools")

    def test_a_short_owner_name_does_not_spoil_the_words_and_numbers_of_the_output(self):
        for owner in ("e", "7", "it", "RESULT"):
            code, out = self.run_own("everything", owner + "/sandbox")
            self.assertEqual(code, 0, out)
            self.assertIn("RESULT: COMPLETE. GitHub stated 75, 75 were saved, in 8 pages", out)
            self.assertIn("Total GitHub stated: 75", out)
            self.assertIn("Repository: [owner]/sandbox", out)
            self.assertNotIn("[owner]5", out)
            self.assertEqual(out.count("[owner]"), 2)           # the repository line and the search line, and nowhere else
            os.remove(self.out)

    def test_the_resume_clock_runs_from_the_first_page_and_is_not_restarted_by_resuming(self):
        self.run_tool("bugs", faults=["rate_page=2"])
        with open(self.kept("bugs")) as f:
            kept = json.load(f)
        first = kept["first_page_at"]
        real = self._now
        query.now_utc = lambda: real() + datetime.timedelta(minutes=14)
        code, out = self.run_tool("bugs", "--resume", faults=["rate_page=3"])          # resumed in time, and fails again
        self.assertEqual(code, 2, out)
        with open(self.kept("bugs")) as f:
            again = json.load(f)
        self.assertEqual(again["first_page_at"], first)                 # the time of the FIRST page is carried, not replaced
        self.assertNotEqual(again["saved_at"], kept["saved_at"])
        self.assertEqual(len(again["pages"]), 2)
        query.now_utc = lambda: real() + datetime.timedelta(minutes=16)
        code, out = self.run_tool("bugs", "--resume")
        self.assertEqual(code, 1, out)
        self.assertIn("16 minutes old, and a run is resumed only within 15 minutes of its FIRST page, however often it has been resumed", out)
        self.assertFalse(os.path.exists(self.out))

    def test_a_joined_result_says_that_it_was_joined_and_when_its_first_page_was_read(self):
        self.run_tool("bugs", faults=["fail_page=4"])
        with open(self.kept("bugs")) as f:
            first = json.load(f)["first_page_at"]
        real = self._now
        query.now_utc = lambda: real() + datetime.timedelta(minutes=5)
        code, out = self.run_tool("bugs", "--resume")
        query.now_utc = real
        self.assertEqual(code, 0)
        self.assertNotEqual(self.result()["taken_at"], first)             # the result was finished five minutes after its first page was read, and says both
        self.assertIn("THIS RESULT WAS JOINED FROM TWO OR MORE RUNS. Pages 1 to 3 were read earlier, the first at %s; the rest now." % first, out)
        self.assertIn("The first of them was read at %s." % first, out)
        self.assertEqual(self.result()["first_page_at"], first)
        os.remove(self.out)
        code, out = self.run_tool("bugs")
        self.assertNotIn("JOINED", out)
        self.assertEqual(self.result()["first_page_at"][:10], self.result()["taken_at"][:10])

    def test_pages_from_the_made_up_github_are_not_joined_to_pages_from_the_real_one(self):
        self.run_tool("bugs", faults=["fail_page=3"])
        fake = fake_github.FakeGitHub.open(FIXTURE)
        real = query.make_live
        query.make_live = lambda opener=None: (query.Connection(lambda path, params: fake.get(path, params) + ("GET",)), ["a-made-up-value"])
        try:
            code, out = self.run_tool("bugs", "--resume", source="live")
        finally:
            query.make_live = real
        self.assertEqual(code, 1, out)
        self.assertIn("or they are from the made-up GitHub and this run is not", out)
        self.assertFalse(os.path.exists(self.out))

    def test_two_spellings_of_one_file_are_one_place(self):
        os.makedirs(self.work)
        for out in (os.path.join(self.root, "WORK", "BUGS.incomplete.JSON"), os.path.join(self.work.upper(), "x.json")):
            code, text = self.run_tool("bugs", "--out", out)
            self.assertEqual(code, 1, text)
            self.assertIn("must be different places", text)
        code, text = self.run_tool("bugs", "--log", os.path.join(self.work, "log.txt"))
        self.assertIn("neither --out nor --log may be inside --work", text)

    def test_a_run_does_not_write_over_the_files_it_reads(self):
        repository = os.path.join(self.root, "repository.json")
        shutil.copy(REPOSITORY, repository)
        for extra in (["--out", self.config], ["--log", self.config], ["--out", repository], ["--log", repository]):
            code, text = self.run_tool("sprint", *extra, repository=repository)
            self.assertEqual(code, 1, text)
            self.assertIn("this run would write over what it reads", text)
        with open(self.config) as f:
            self.assertIn("format: github-saved-queries/1", f.read())
        with open(repository) as f:
            self.assertIn("acme-made-up/sandbox", f.read())

    def test_a_refused_search_names_the_repository_as_a_possible_cause(self):
        out = self.incomplete("everything", "Either the REPOSITORY does not exist or this token may not see it", faults=["fail_page=1", "fail_status=422"])
        self.assertIn("check the repository file", out)

    def test_an_issue_in_another_state_than_the_one_asked_for_is_a_failure(self):
        self.incomplete("closed-bugs", "which is open, where only closed issues were asked for. The search and what it returned do not agree", faults=["state_page=2"])
        code, out = self.run_tool("bugs", faults=["state_page=2"])          # a query that asks for no state has nothing to hold the issue to
        self.assertEqual(code, 0, out)

    def test_a_page_past_the_first_thousand_results_is_not_asked_for(self):
        self.write_config(size=30)
        code, out = self.run_own("bugs", "acme-made-up/sandbox", issues=1000)
        self.assertEqual(code, 2, out)
        self.assertIn("page 34 would reach past the first 1000 results", out)
        self.assertIn("With a page size of 30, at most 990 results can be fetched", out)
        self.assertIn("Requests sent to GitHub: 33.", out)
        self.assertIn("SHORTFALL: GitHub stated 1000 and 990 arrived. 10 did not.", out)
        self.assertFalse(os.path.exists(self.out))
        self.assertFalse(os.path.exists(self.kept("bugs")))
        self.write_config(size=100)
        code, out = self.run_own("bugs", "acme-made-up/sandbox", issues=1000)
        self.assertEqual(code, 0, out)
        self.assertEqual((self.result()["saved"], self.result()["pages"]), (1000, 10))

    def test_a_link_header_sent_twice_is_read_whole(self):
        class Headers(dict):
            def get_all(self, name):
                return ['<https://x/?page=1>; rel="prev"', '<https://x/?page=3>; rel="next"'] if name == "Link" else None

        class Answer(Live.Answer):
            pass
        answer = Answer({"total_count": 0, "incomplete_results": False, "items": []})
        answer.headers = Headers({"Link": '<https://x/?page=1>; rel="prev"'})

        class Opener:
            def open(self, request, timeout=None):
                return answer
        saved = os.environ.get("GITHUB_TOKEN")
        os.environ["GITHUB_TOKEN"] = "made-up-" + "value"
        try:
            conn, _ = query.make_live(Opener())
        finally:
            if saved is None:
                os.environ.pop("GITHUB_TOKEN", None)
            else:
                os.environ["GITHUB_TOKEN"] = saved
        status, headers, body = conn.search({"q": "x", "sort": "created", "order": "asc", "per_page": 1, "page": 2})
        self.assertTrue(query.has_next(headers))

    def test_a_configuration_with_something_unseen_in_it_is_refused(self):
        for mark in ("\u2028", "\x85", "\x0c", "\u200b"):
            self.write_config(queries="  - name: bugs\n    purpose: 'Issues labelled bug, of either state.'\n    # a comment%s    state: closed\n    label: 'bug'\n" % mark)
            code, out = self.run_tool("bugs")
            self.assertEqual(code, 1, repr(mark))
            self.assertIn("line 6 of the configuration has a character that cannot be seen, or a line break of a kind this tool does not read", out)
        self.write_config(queries=QUERIES.replace("\n", "\r\n"), head=HEAD.replace("\n", "\r\n"))          # a file saved with Windows line ends is read
        self.assertEqual(self.run_tool("bugs")[0], 0)

    def test_a_plain_value_is_a_plain_word_or_a_whole_number(self):
        for value in ("0o14", ".inf", "1e3", "0x1F", "-5", "+5", "1_000", "2026-11-01", "12:30", "~x"):
            self.write_config(queries="  - name: bugs\n    purpose: 'Issues labelled bug, of either state.'\n    label: %s\n" % value)
            code, out = self.run_tool("bugs")
            self.assertEqual(code, 1, value)
            self.assertIn("Put it in quotes", out) if "put this value in quotes" not in out else None
        for value in ("bug", "Docs", "needs-triage", "v1.2"):
            self.assertEqual(query.scalar(value, "x"), value)


class Hidden(Case):
    def test_the_owners_name_is_in_nothing_shown_or_saved(self):
        log = os.path.join(self.root, "log.txt")
        loud = os.path.join(self.root, "loud.json")
        with open(loud, "w") as f:
            json.dump({"repository": "ACME-Made-Up/sandbox"}, f)
        for repository in (REPOSITORY, loud):
            for name, extra, faults in (("board", (), ()), ("bugs", (), ("fail_page=3",)), ("bugs", ("--resume",), ()), ("no-such-project", (), ()), ("bugz", (), ())):
                code, out = self.run_tool(name, "--log", log, *extra, faults=faults, repository=repository)
                with open(log, encoding="utf-8") as f:
                    saved = f.read()
                self.assertEqual(saved, out)
                texts = [out, saved]
                for path in (self.out, self.kept("bugs")):
                    if os.path.exists(path):
                        with open(path, encoding="utf-8") as f:
                            texts.append(f.read())
                for text in texts:
                    self.assertNotIn("acme-made-up", text.lower(), (name, repository))
                if name == "board":
                    self.assertIn("The search as sent: repo:[owner]/sandbox is:issue project:[owner]/1", out)
                    self.assertEqual(self.result()["repository"], "[owner]/sandbox")
                    self.assertEqual(self.result()["search_as_sent"], "repo:[owner]/sandbox is:issue project:[owner]/1")

    def test_titles_bodies_labels_and_logins_are_in_nothing_shown_or_saved(self):
        log = os.path.join(self.root, "log.txt")
        code, out = self.run_tool("hers", "--log", log)
        with open(self.out, encoding="utf-8") as f:
            saved = f.read()
        for theirs in ("Made-up issue", "Made-up body", "omar-made-up", "needs triage", "Sprint 2"):
            self.assertNotIn(theirs, out)
            self.assertNotIn(theirs, saved)
        self.assertEqual(set(self.result()["issues"][0]), {"number", "id", "state", "created", "updated"})


class Live(Case):
    def live(self, opener):
        saved = os.environ.get("GITHUB_TOKEN")
        os.environ["GITHUB_TOKEN"] = "made-up-" + "value-for-the-test"

        def restore():
            if saved is None:
                os.environ.pop("GITHUB_TOKEN", None)
            else:
                os.environ["GITHUB_TOKEN"] = saved
        self.addCleanup(restore)
        return query.make_live(opener)

    class Answer:
        status = 200

        def __init__(self, body, headers=None):
            self.body, self.headers = body, headers or {}

        def read(self):
            return json.dumps(self.body).encode("utf-8")

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def test_without_a_token_nothing_is_asked(self):
        saved = os.environ.pop("GITHUB_TOKEN", None)
        try:
            code, out = self.run_tool("bugs", source="live")
        finally:
            if saved is not None:
                os.environ["GITHUB_TOKEN"] = saved
        self.assertEqual(code, 1)
        self.assertIn("the environment variable GITHUB_TOKEN is not set", out)

    def test_the_one_request_is_a_get_of_the_search_with_the_token_in_a_header(self):
        seen = []

        class Opener:
            def open(inner, request, timeout=None):
                seen.append(request)
                return self.Answer({"total_count": 0, "incomplete_results": False, "items": []}, {"Link": ""})
        conn, secrets = self.live(Opener())
        status, headers, body = conn.search({"q": "repo:a/b is:issue", "sort": "created", "order": "asc", "per_page": 30, "page": 1})
        self.assertEqual((status, body["total_count"]), (200, 0))
        request = seen[0]
        self.assertEqual(request.get_method(), "GET")
        self.assertEqual(request.full_url, "https://api.github.com/search/issues?q=repo%3Aa%2Fb+is%3Aissue&sort=created&order=asc&per_page=30&page=1")
        self.assertEqual(request.get_header("Authorization"), "Bearer " + secrets[0])
        self.assertEqual(request.get_header("X-github-api-version"), "2022-11-28")
        self.assertEqual(request.get_header("Accept"), "application/vnd.github+json")
        self.assertNotIn(secrets[0], request.full_url)
        self.assertIsNone(request.data)
        self.assertEqual(conn.sent, [("GET", "/search/issues")])
        self.assertTrue(conn.only_searches())

    def test_the_live_sender_builds_no_other_request(self):
        conn, _ = self.live(object())
        for path, params in (("/repos/a/b/issues", {"q": "x", "sort": "created", "order": "asc", "per_page": 1, "page": 1}), ("/search/issues", {"q": "x"}),
                             ("/search/issues", {"q": "x", "sort": "created", "order": "asc", "per_page": 1, "page": 1, "extra": 1}), ("/search/code", {"q": "x", "sort": "created", "order": "asc", "per_page": 1, "page": 1})):
            with self.assertRaises(query.Refused):
                conn._get(path, params)

    def test_an_error_from_github_is_its_status_and_what_it_says_is_not_read(self):
        class Refusing:
            def open(inner, request, timeout=None):
                raise urllib.error.HTTPError(request.full_url, 403, "Forbidden", {"X-RateLimit-Remaining": "0"}, io.BytesIO(b'{"total_count": 5, "incomplete_results": false, "items": []}'))
        conn, _ = self.live(Refusing())
        status, headers, body = conn.search({"q": "x", "sort": "created", "order": "asc", "per_page": 1, "page": 1})
        self.assertEqual((status, body), (403, {}))
        self.assertEqual(query.header(headers, "x-ratelimit-remaining"), "0")

    def test_a_redirect_is_not_followed(self):
        self.assertIsNone(query.NoRedirect().redirect_request(None, None, 302, "Found", {}, "https://elsewhere.example.test/"))
        import urllib.request
        built, real = [], urllib.request.build_opener
        urllib.request.build_opener = lambda *handlers: built.append(handlers) or real(*handlers)
        try:
            self.live(None)
        finally:
            urllib.request.build_opener = real
        self.assertEqual(built, [(query.NoRedirect,)])

    def test_a_whole_live_run_through_a_stub_and_the_search_for_the_token(self):
        fake = fake_github.FakeGitHub.open(FIXTURE)
        real = query.make_live
        log = os.path.join(self.root, "live.txt")

        def stub(token):
            def get(path, params):
                status, headers, body = fake.get(path, params)
                return status, headers, body, "GET"
            return lambda opener=None: (query.Connection(get), [token])
        try:
            query.make_live = stub("a-made-up-value")
            code, out = self.run_tool("sprint", "--log", log, source="live")
            self.assertEqual(code, 0, out)
            self.assertIn("Asked of: the real GitHub", out)
            self.assertIn("  GET /search/issues  x2", out)
            self.assertTrue(out.rstrip().endswith("The output above was searched for the token: not found."))
            self.assertEqual(self.result()["source"], "live")
            os.remove(self.out)
            os.remove(log)
            query.make_live = stub("2026-08-01T09:07:00Z")            # a "token" that would be in the result file, and is not in the output
            code, out = self.run_tool("sprint", "--log", log, source="live")
            self.assertEqual(code, 2, out)
            self.assertIn("RESULT: INCOMPLETE. a credential was found in what would be shown or saved, so the result was not written.", out)
            self.assertFalse(os.path.exists(self.out))
            query.make_live = stub("Purpose: Issues")      # in the output only
            code, out = self.run_tool("sprint", "--log", log, source="live")
            self.assertEqual(code, 1, out)
            self.assertEqual(out.strip(), "STOPPED: a credential was found in the output, so the output was not shown or saved.")
        finally:
            query.make_live = real


if __name__ == "__main__":
    unittest.main()
