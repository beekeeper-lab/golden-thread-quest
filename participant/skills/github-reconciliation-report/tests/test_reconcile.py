"""Tests for the reconciliation report. Everything runs against the made-up GitHub, or a made-up opener. No network.

    python3 -B -m unittest discover -s tests -v        (from the skill's folder)

What a test expects is written by hand, from the rules. It is not worked out by calling the tool.
"""
import contextlib
import email.message
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import fake_github          # noqa: E402
import reconcile            # noqa: E402

AS_OF = "2026-12-01T12:00:00Z"
OWN_WORDS = {"repository not on the allowlist (not asked)", "not permitted (403)", "rate limited (429)", "server error (5xx)", "no answer (the request failed or timed out)",
             "answered 200 with something that is not this issue"}


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="reconcile-test-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.gh, self.ctx = os.path.join(self.dir, "gh"), os.path.join(self.dir, "ctx")
        with contextlib.redirect_stdout(io.StringIO()):
            fake_github.main(["fixture", "--state", self.gh, "--out-dir", self.ctx])
        self.fakes = []
        real_open = fake_github.FakeGitHub.open

        def remembering(folder):
            made = real_open(folder)
            self.fakes.append(made)
            return made
        fake_github.FakeGitHub.open = remembering
        self.addCleanup(setattr, fake_github.FakeGitHub, "open", real_open)

    def path(self, name):
        return os.path.join(self.ctx, name)

    def read(self, name):
        with open(self.path(name), encoding="utf-8") as f:
            return f.read()

    def run_tool(self, as_of=AS_OF, out="report.md", work="work-demo.json", rules="rules.json", allow="allowlist-demo.json", source="fake"):
        argv = ["report", "--source", source, "--work", self.path(work), "--rules", self.path(rules), "--allowlist", self.path(allow), "--as-of", as_of, "--out", self.path(out)]
        if source == "fake":
            argv += ["--state", self.gh]
        caught = io.StringIO()
        with contextlib.redirect_stdout(caught):
            code = reconcile.main(argv)
        return code, caught.getvalue()

    def work(self, items, name="work.json"):
        with open(self.path(name), "w", encoding="utf-8") as f:
            json.dump({"format": "github-local-work/1", "items": items}, f)
        return name

    def github(self, change):
        """Change what the made-up GitHub holds."""
        held = fake_github.state()
        change(held["repos"])
        fake_github.build(self.gh, held)

    def one(self, item, answer=None, as_of=AS_OF):
        """A report for one item, on shop #50 unless the item says otherwise: (code, output, report)."""
        if answer is not None:
            self.github(lambda repos: repos["made-up-org/shop"]["issues"].__setitem__("50", answer))
        row = {"id": "X-1", "repository": "shop", "number": 50, "checked_at": "2026-11-30T12:00:00Z"}
        row.update(item)
        row = {k: v for k, v in row.items() if v is not fake_github.ABSENT}
        code, out = self.run_tool(work=self.work([row]), as_of=as_of)
        return code, out, self.read("report.md") if code == 0 else ""

    def nothing_written(self):
        return not any(os.path.exists(self.path(n)) for n in ("report.md", "report.log.md", "report.history.json"))


def states_in(report):
    """{item: state} as the REPORT shows them: read from the mapped table and from the heading each exception is under."""
    found, under = {}, None
    for line in report.splitlines():
        head = re.fullmatch(r"### (.+): [0-9]+", line)
        if line.startswith("## "):
            under = "mapped" if line.startswith("## 3. Mapped items") else None
        if head:
            under = head.group(1).lower()
        row = re.match(r"\| ([A-Za-z0-9._-]+) \| `\[owner\]/", line)
        item = re.fullmatch(r"- \*\*([A-Za-z0-9._-]+)\*\*.*", line)
        if under == "mapped" and row:
            assert row.group(1) not in found
            found[row.group(1)] = "mapped"
        if under not in (None, "mapped") and item:
            assert item.group(1) not in found
            found[item.group(1)] = under
    return found


def block(report, item):
    """The lines of one exception."""
    lines = report.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("- **%s**" % item))
    end = next((i for i in range(start + 1, len(lines)) if not lines[i].startswith("  ")), len(lines))
    return "\n".join(lines[start:end])


class FixtureTests(Base):
    def test_every_item_gets_the_state_written_by_hand_and_no_other(self):
        code, _ = self.run_tool()
        self.assertEqual(code, 0)
        self.assertEqual(states_in(self.read("report.md")), {row[0]: row[5] for row in fake_github.FIXTURE})
        self.assertEqual(len(fake_github.FIXTURE), 24)

    def test_the_counts_are_the_hand_written_ones_and_sum_to_the_total(self):
        _, out = self.run_tool()
        report = self.read("report.md")
        by_hand = {"unmapped": 3, "failed to fetch": 6, "missing": 2, "moved": 3, "closed": 2, "stale": 2, "mapped": 6}
        for place, (state, n) in enumerate(by_hand.items(), 1):
            self.assertIn("| %d | %s | **%d** |" % (place, state, n), report)
        self.assertEqual(sum(by_hand.values()), 24)
        self.assertIn("- The counts of the states: 3 + 6 + 2 + 3 + 2 + 2 + 6 = **24**.", report)
        self.assertIn("- **CHECK: 24 = 24. PASSED.**", report)
        self.assertIn("CHECK: 3 + 6 + 2 + 3 + 2 + 2 + 6 = 24, and the work file has 24 items. PASSED.", out)
        self.assertIn("| | **All** | **24** | |", report)

    def test_the_check_is_the_first_section_of_the_report(self):
        self.run_tool()
        heads = [line for line in self.read("report.md").splitlines() if line.startswith("## ")]
        self.assertEqual(heads[0], "## 1. The check that comes first")

    def test_the_same_input_gives_the_same_three_files(self):
        self.run_tool()
        first = [self.read(n) for n in ("report.md", "report.log.md", "report.history.json")]
        _, out1 = self.run_tool()
        second = [self.read(n) for n in ("report.md", "report.log.md", "report.history.json")]
        self.assertEqual(first, second)
        _, out2 = self.run_tool()
        self.assertEqual(out1, out2)

    def test_github_is_only_read_and_no_redirect_is_followed(self):
        before = fake_github.state_sha(self.gh)
        self.run_tool()
        self.assertEqual(fake_github.state_sha(self.gh), before)
        asked = self.fakes[-1].received
        self.assertEqual(len(asked), 22)          # 2 repositories + 20 items that record a place on the allowlist
        self.assertNotIn("/repos/made-up-org/tools/issues/7", asked)          # where W-18 was transferred to
        self.assertFalse([p for p in asked if "archive" in p or "repositories" in p])
        self.assertEqual(sorted(set(asked) - {"/repos/made-up-org/shop", "/repos/made-up-org/tools"}),
                         sorted("/repos/made-up-org/%s/issues/%d" % (r[1], r[2]) for r in fake_github.FIXTURE if r[4] is not None and r[0] != "W-06"))

    def test_nothing_private_is_written(self):
        _, out = self.run_tool()
        for text in (out, self.read("report.md"), self.read("report.log.md"), self.read("report.history.json")):
            self.assertNotIn(fake_github.MARKER, text)
            self.assertNotIn("made-up-org", text)
            self.assertNotIn("Harbour", text)
            self.assertNotIn("424242", text)          # the number GitHub gave for the repository an issue moved to

    def test_each_mapped_item_shows_its_repository_and_number(self):
        self.run_tool()
        report = self.read("report.md")
        for item, repo, number in (("W-01", "shop", 1), ("W-02", "shop", 2), ("W-03", "tools", 1), ("W-04", "shop", 3), ("W-05", "shop", 4), ("W-06", "shop", 1)):
            self.assertRegex(report, r"(?m)^\| %s \| `\[owner\]/%s` \| #%d \| an open (issue|pull request) \| " % (item, repo, number))
        self.assertIn("| W-04 | `[owner]/shop` | #3 | an open pull request |", report)
        self.assertIn("- W-01 points to the same issue as W-06.", report)

    def test_each_exception_has_a_reason_a_next_action_and_its_log_line(self):
        self.run_tool()
        report, log = self.read("report.md"), self.read("report.log.md")
        for row in fake_github.FIXTURE:
            if row[5] == "mapped":
                continue
            lines = block(report, row[0])
            self.assertRegex(lines, r"(?m)^  - Reason: \S.{20,}")
            self.assertRegex(lines, r"(?m)^  - Next: \S.{20,}")
            cited = re.search(r"  - Log: line (L[0-9]{3}) of `report.log.md`\.", lines)
            if row[4] is None:
                self.assertIn("  - Log: none. GitHub was not asked about this item.", lines)
            else:
                self.assertRegex(log, r"(?m)^\| %s \| `GET /repos/\[owner\]/%s/issues/%d` \|" % (cited.group(1), row[1], row[2]))

    def test_each_failed_item_names_an_error_class_in_the_tools_own_words(self):
        self.run_tool()
        report = self.read("report.md")
        by_hand = {"W-10": "server error (5xx)", "W-11": "rate limited (429)", "W-12": "not permitted (403)", "W-13": "no answer (the request failed or timed out)",
                   "W-14": "answered 200 with something that is not this issue", "W-15": "repository not on the allowlist (not asked)"}
        for item, words in by_hand.items():
            self.assertIn("  - Error class: **%s**." % words, block(report, item))
            self.assertIn(words, OWN_WORDS)

    def test_a_stale_item_names_its_age_and_the_limit(self):
        self.run_tool()
        report = self.read("report.md")
        self.assertIn("  - Age: **21 days 0 hours**. Limit: **14 days**.", block(report, "W-23"))
        self.assertIn("  - Age: **unknown: the item has no time of last check that can be read**. Limit: **14 days**.", block(report, "W-24"))

    def test_an_item_that_fits_a_later_state_too_says_so(self):
        self.run_tool()
        report = self.read("report.md")
        self.assertIn("  - Also: Its last check is older than the limit (61 days 3 hours, limit 14 days). It would be stale if the issue were open.", block(report, "W-22"))
        self.assertIn("  - Also: Its last check is older than the limit (30 days 3 hours, limit 14 days). Whether the issue is open is not known.", block(report, "W-12"))
        self.assertIn("(42 days 3 hours, limit 14 days). Whether the issue is open is not known.", block(report, "W-20"))
        self.assertIn("3 items given an earlier state are also over the limit for stale.", report)
        self.assertNotIn("Also:", block(report, "W-21"))

    def test_the_fixture_file_says_what_is_expected(self):
        text = self.read("fixture.md")
        for row in fake_github.FIXTURE:
            self.assertRegex(text, r"(?m)^\| %s \| .* \| \*\*%s\*\* \| " % (row[0], row[5]))
        self.assertNotIn("made-up-org", text)


class MovedTests(Base):
    def test_a_move_to_a_repository_on_the_allowlist_is_named_and_not_asked(self):
        self.run_tool()
        lines = block(self.read("report.md"), "W-18")
        self.assertIn("It points to `[owner]/tools` number 7.", lines)
        self.assertIn("This tool does not rewrite a mapping.", lines)
        with open(self.path("work-demo.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), fake_github.work_file())          # the work file is as it was

    def test_a_move_to_a_repository_off_the_allowlist_is_not_named(self):
        self.run_tool()
        lines = block(self.read("report.md"), "W-19")
        self.assertIn("It points to a repository that is NOT on the allowlist. It is not named here", lines)
        self.assertNotIn("archive", lines)
        self.assertNotRegex(lines, r"number [0-9]|#3\b")

    def test_a_move_given_as_a_number_names_no_repository(self):
        self.run_tool()
        lines = block(self.read("report.md"), "W-20")
        self.assertIn("gives the new repository as a number and not a name, and the issue's new number as 9.", lines)

    def test_a_redirect_that_is_not_the_address_of_an_issue_is_not_written(self):
        for where in ("https://elsewhere.example/repos/made-up-org/tools/issues/7", "https://api.github.com.elsewhere.example/repos/made-up-org/tools/issues/7",
                      "https://api.github.com/repos/made-up-org/tools/issues/7?x=`ZQXJ-PRIVATE`", "/repos/made-up-org/tools/issues/7", "", None, 7):
            code, out, report = self.one({}, {"answer": "redirect", "status": 302, "location": where})
            self.assertEqual(code, 0)
            self.assertEqual(states_in(report), {"X-1": "moved"})
            self.assertIn("Where it points could not be read as the address of an issue. It is not written here.", report)
            self.assertNotIn("elsewhere", report + out + self.read("report.log.md"))
            self.assertNotIn("tools", report)

    def test_each_redirect_status_is_moved(self):
        for status in (301, 302, 307, 308):
            code, _, report = self.one({}, {"answer": "redirect", "status": status, "location": "https://api.github.com/repos/made-up-org/tools/issues/7"})
            self.assertEqual(states_in(report), {"X-1": "moved"})
            self.assertIn("| L002 | `GET /repos/[owner]/shop/issues/50` | %d | a redirect (%d), not followed |" % (status, status), self.read("report.log.md"))

    def test_a_move_inside_the_same_repository_says_so(self):
        _, _, report = self.one({}, {"answer": "redirect", "status": 301, "location": "https://api.github.com/repos/Made-Up-Org/SHOP/issues/51"})
        self.assertIn("It points to `[owner]/shop` number 51, which is this same repository under another number.", report)
        _, _, report = self.one({}, {"answer": "redirect", "status": 301, "location": "https://api.github.com/repos/made-up-org/shop/issues/50"})
        self.assertEqual(states_in(report), {"X-1": "moved"})
        self.assertIn("It points back to this same repository and number, so it does not say where the issue lives.", report)
        self.assertNotIn("under another number", report)

    def test_a_temporary_redirect_is_said_to_be_one(self):
        for status, said in ((301, False), (308, False), (302, True), (307, True)):
            _, _, report = self.one({}, {"answer": "redirect", "status": status, "location": "https://api.github.com/repos/made-up-org/tools/issues/7"})
            self.assertEqual("This status means a temporary redirect, so it may not be a transfer." in report, said)
            self.assertIn("GitHub answered with a redirect (%d), which is how it answers for an issue that was transferred." % status, report)

    def test_a_repository_that_answers_with_a_redirect_is_not_followed_and_says_what_to_check(self):
        self.github(lambda repos: repos["made-up-org/tools"].__setitem__("answer", {"answer": "status", "status": 301}))
        self.run_tool()
        lines = block(self.read("report.md"), "W-03")
        self.assertIn("  - Error class: **the repository itself answered with a redirect (not followed)**.", lines)
        self.assertIn("it may have been renamed or transferred. Running the report again will not change this.", lines)
        self.assertEqual([p for p in self.fakes[-1].received if "/tools/issues/" in p], [])


class StateTests(Base):
    def test_exactly_on_the_limit_is_mapped_and_one_second_over_is_stale(self):
        _, _, report = self.one({"checked_at": "2026-11-17T12:00:00Z"}, {"answer": "issue", "state": "open"})
        self.assertEqual(states_in(report), {"X-1": "mapped"})
        _, _, report = self.one({"checked_at": "2026-11-17T11:59:59Z"}, {"answer": "issue", "state": "open"})
        self.assertEqual(states_in(report), {"X-1": "stale"})
        self.assertIn("  - Age: **14 days 0 hours 0 minutes 1 second**. Limit: **14 days**.", report)
        _, _, report = self.one({"checked_at": "2026-11-17T11:30:00Z"}, {"answer": "issue", "state": "open"})
        self.assertIn("  - Age: **14 days 0 hours 30 minutes 0 seconds**. Limit: **14 days**.", report)

    def test_the_limit_comes_from_the_rules_file(self):
        with open(self.path("rules-3.json"), "w", encoding="utf-8") as f:
            json.dump({"format": "github-reconciliation-rules/1", "stale_after_days": 3}, f)
        self.github(lambda repos: repos["made-up-org/shop"]["issues"].__setitem__("50", {"answer": "issue", "state": "open"}))
        name = self.work([{"id": "X-1", "repository": "shop", "number": 50, "checked_at": "2026-11-27T12:00:00Z"}])
        self.run_tool(work=name, rules="rules-3.json")
        self.assertIn("  - Age: **4 days 0 hours**. Limit: **3 days**.", self.read("report.md"))
        self.run_tool(work=name)
        self.assertEqual(states_in(self.read("report.md")), {"X-1": "mapped"})

    def test_a_time_of_last_check_that_cannot_be_read_is_stale_not_fresh(self):
        for value in ("yesterday", "2026-11-30", "2026-11-30T12:00:00+01:00", "2026-13-40T12:00:00Z", 1764500000, None, ""):
            _, _, report = self.one({"checked_at": value}, {"answer": "issue", "state": "open"})
            self.assertEqual(states_in(report), {"X-1": "stale"}, value)
            self.assertIn("Age: **unknown", report)

    def test_what_cannot_be_read_as_a_mapping_is_unmapped_and_github_is_not_asked(self):
        bad = [{"repository": "shop", "number": 0}, {"repository": "shop", "number": -4}, {"repository": "shop", "number": True}, {"repository": "shop", "number": 3.0},
               {"repository": "made-up-org/shop", "number": 1}, {"repository": "sh op", "number": 1}, {"repository": "", "number": 1}, {"repository": 7, "number": 1},
               {"repository": fake_github.ABSENT, "number": 1}, {"repository": "..", "number": 1}, {"repository": ["shop"], "number": 1}, {"repository": "shop", "number": [1]},
               {"repository": "shop", "number": 10 ** 12}]
        for item in bad:
            code, _, report = self.one(item)
            self.assertEqual(code, 0)
            self.assertEqual(states_in(report), {"X-1": "unmapped"}, item)
            self.assertEqual(self.fakes[-1].received, [])
        self.assertIn("The item records an issue number and no repository.", self.one({"repository": fake_github.ABSENT, "number": 1})[2])

    def test_the_repository_name_is_matched_without_regard_to_capitals(self):
        _, _, report = self.one({"repository": "SHOP", "number": 1})
        self.assertIn("| X-1 | `[owner]/shop` | #1 | an open issue |", report)

    def test_closed_says_how(self):
        for answer, words in (({"state_reason": "completed"}, "The issue is closed, as completed."), ({"state_reason": "not_planned"}, "The issue is closed, as not planned."),
                              ({"state_reason": "duplicate"}, "The issue is closed, as a duplicate."), ({}, "The issue is closed, with no reason recorded."),
                              ({"state_reason": "ZQXJ-PRIVATE words"}, "The issue is closed, with no reason recorded."),
                              ({"pull_request": True, "merged_at": "2026-11-01T00:00:00Z"}, "The pull request is closed, as merged."),
                              ({"pull_request": True}, "The pull request is closed, without being merged.")):
            _, _, report = self.one({}, dict(answer, answer="issue", state="closed"))
            self.assertEqual(states_in(report), {"X-1": "closed"})
            self.assertIn("  - Reason: %s" % words, report)
            self.assertNotIn("ZQXJ", report)

    def test_an_answer_that_is_not_this_issue_is_failed_not_mapped(self):
        for answer in ({"answer": "wrong"}, {"answer": "issue", "state": "locked"}, {"answer": "issue", "state": "open", "drop": "number"}, {"answer": "issue", "state": "open", "drop": "state"},
                       {"answer": "issue", "state": "open", "repository_url": "https://api.github.com/repos/made-up-org/archive"}, {"answer": "issue", "state": "open", "drop": "repository_url"},
                       {"answer": "issue", "state": "open", "repository_url": 7}, {"answer": "issue", "state": "open", "number": "50"}):
            _, _, report = self.one({}, answer)
            self.assertEqual(states_in(report), {"X-1": "failed to fetch"}, answer)
            self.assertIn("  - Error class: **answered 200 with something that is not this issue**.\n", report)          # and no word of a refusal: GitHub did not refuse
            self.assertIn("  - Next: Run the report again. If it happens again, the fault is in how this tool reads GitHub", report)

    def test_true_is_not_taken_as_issue_number_one(self):
        self.github(lambda repos: repos["made-up-org/shop"]["issues"].__setitem__("1", {"answer": "issue", "state": "open", "number": True}))
        _, _, report = self.one({"number": 1})
        self.assertEqual(states_in(report), {"X-1": "failed to fetch"})

    def test_a_refusal_says_what_to_check_and_not_only_to_run_again(self):
        _, _, report = self.one({}, {"answer": "status", "status": 403})
        self.assertIn("  - Error class: **not permitted (403)**. What GitHub said in refusing is not repeated here.", report)
        self.assertIn("  - Next: Check that the token may read this repository's issues. GitHub also answers 403 when too much was asked", report)
        _, _, report = self.one({}, {"answer": "none"})
        self.assertIn("  - Error class: **no answer (the request failed or timed out)**.\n", report)

    def test_a_repository_off_the_allowlist_is_not_named_anywhere(self):
        name = self.work([{"id": "X-1", "repository": "hidden-project", "number": 5, "checked_at": "2026-11-30T12:00:00Z"}, {"id": "X-2", "repository": "Hidden-Project", "number": 5}])
        code, out = self.run_tool(work=name)
        self.assertEqual(code, 0)
        for text in (out, self.read("report.md"), self.read("report.log.md"), self.read("report.history.json")):
            self.assertNotIn("hidden-project", text.lower())
        report = self.read("report.md")
        self.assertIn("- **X-1** · recorded as number #5 of a repository that is not on the allowlist", report)
        self.assertNotIn("Also recorded by", report)          # two items off the allowlist are not said to share an issue: nothing is known of them
        self.assertEqual(self.fakes[-1].received, [])

    def test_other_statuses_are_failed_with_the_status_and_nothing_else(self):
        for status, words in ((502, "server error (5xx)"), (599, "server error (5xx)"), (418, "unexpected status (418)"), (204, "unexpected status (204)"), (400, "unexpected status (400)")):
            _, _, report = self.one({}, {"answer": "status", "status": status})
            self.assertEqual(states_in(report), {"X-1": "failed to fetch"})
            self.assertIn("  - Error class: **%s**." % words, report)

    def test_missing_404_and_410(self):
        _, _, report = self.one({"number": 9999})
        self.assertEqual(states_in(report), {"X-1": "missing"})
        self.assertIn("GitHub answered 404: there is no issue with this number in the repository, or this token may not see it.", report)

    def test_a_repository_that_cannot_be_read_fails_its_items_and_they_are_not_asked(self):
        for answer, words in (({"answer": "status", "status": 404}, "the repository itself could not be read (not there (404))"),
                              ({"answer": "status", "status": 500}, "the repository itself could not be read (server error (5xx))"),
                              ({"answer": "none"}, "the repository itself could not be read (no answer (the request failed or timed out))")):
            self.github(lambda repos: repos["made-up-org/tools"].__setitem__("answer", answer))
            code, _ = self.run_tool()
            report = self.read("report.md")
            self.assertEqual(code, 0)
            for item in ("W-03", "W-12", "W-17", "W-20", "W-22"):
                self.assertEqual(states_in(report)[item], "failed to fetch")
                self.assertIn("  - Error class: **%s**." % words, block(report, item))
            self.assertEqual([p for p in self.fakes[-1].received if "/tools/issues/" in p], [])
            self.assertIn("- The counts of the states: 3 + 10 + 1 + 2 + 1 + 2 + 5 = **24**.", report)

    def test_a_rejected_token_stops_the_run_and_nothing_is_written(self):
        self.github(lambda repos: repos["made-up-org/shop"]["issues"].__setitem__("2", {"answer": "status", "status": 401}))
        code, out = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("REFUSED: GitHub rejected the token (401).", out)
        self.assertTrue(self.nothing_written())

    def test_two_items_on_one_issue_in_different_states_each_name_the_other(self):
        self.github(lambda repos: repos["made-up-org/shop"]["issues"].__setitem__("50", {"answer": "issue", "state": "open"}))
        name = self.work([{"id": "A", "repository": "shop", "number": 50, "checked_at": "2026-11-30T12:00:00Z"}, {"id": "B", "repository": "Shop", "number": 50, "checked_at": "2026-10-30T12:00:00Z"}])
        self.run_tool(work=name)
        report = self.read("report.md")
        self.assertEqual(states_in(report), {"A": "mapped", "B": "stale"})
        self.assertIn("- A points to the same issue as B.", report)
        self.assertIn("  - Also recorded by: A.", block(report, "B"))


class RefusalTests(Base):
    def refused(self, words, **kwargs):
        code, out = self.run_tool(**kwargs)
        self.assertEqual(code, 1, out)
        self.assertIn("REFUSED: ", out)
        self.assertIn(words, out)
        self.assertIn("Nothing was written.", out)
        self.assertTrue(self.nothing_written())
        return out

    def test_an_identifier_there_twice_is_refused_before_github_is_asked(self):
        name = self.work([{"id": "W-1", "repository": "shop", "number": 1}, {"id": "w-1", "repository": "shop", "number": 2}])
        out = self.refused("is in the work file twice", work=name)
        self.assertIn("Requests sent to GitHub before this refusal: 0.", out)

    def test_an_item_that_cannot_be_named_is_refused(self):
        for bad in (None, "", 7, "a b", "x|y", "`x`", "<b>", "a" * 41, "-x", "é"):
            self.refused("has no identifier this program can write down", work=self.work([{"id": bad, "repository": "shop", "number": 1}]))
        self.refused("has no identifier", work=self.work([{"repository": "shop", "number": 1}]))

    def test_a_work_file_that_cannot_be_read_is_refused(self):
        for text in ("", "[]", "{}", '{"format": "github-local-work/2", "items": []}', '{"format": "github-local-work/1", "items": {}}', '{"format": "github-local-work/1", "items": ["W-1"]}',
                     '{"format": "github-local-work/1", "items": [], "items": []}', "not json"):
            with open(self.path("bad.json"), "w", encoding="utf-8") as f:
                f.write(text)
            self.refused("the work file cannot be read", work="bad.json")
        self.refused("the work file has no items", work=self.work([]))
        self.refused("the work file cannot be read", work="no-such-file.json")
        self.refused("at most 500", work=self.work([{"id": "I%d" % n} for n in range(501)]))

    def test_a_last_check_after_the_time_of_asking_is_refused_before_github_is_asked(self):
        late = "2026-12-01T12:00:01Z"
        for items in ([{"id": "W-1", "repository": "shop", "number": 1, "checked_at": late}], [{"id": "W-1", "checked_at": late}],
                      [{"id": "W-1", "repository": "shop", "number": 1, "checked_at": "2026-11-30T12:00:00Z"}, {"id": "W-2", "repository": "shop", "number": 2, "checked_at": late}]):
            out = self.refused("which is AFTER the time this report is asked for", work=self.work(items))
            self.assertIn("Requests sent to GitHub before this refusal: 0.", out)

    def test_a_file_name_with_markup_is_not_written_into_the_report(self):
        for bad in ("r x.md", "r`x`.md", "r\n# Injected.md", "é.md", "r.txt", "a" * 70 + ".md"):
            self.refused("--out names the report. Its file name must end in .md", out=bad)
        odd = "w `x` [l](y) ZQXJ.json"
        shutil.copy(self.path("work-demo.json"), self.path(odd))
        code, out = self.run_tool(work=odd)
        self.assertEqual(code, 0)
        self.assertIn("Work file: `(name not shown: it holds a character this report does not write)` (24 items", self.read("report.md"))
        self.assertNotIn("ZQXJ", self.read("report.md") + out)

    def test_a_move_that_fails_puts_back_what_was_already_moved(self):
        for existing in (False, True):
            if existing:
                self.run_tool(as_of="2026-11-30T12:00:00Z")
            before = {n: self.read(n) for n in ("report.md", "report.log.md", "report.history.json")} if existing else None
            real, calls = os.replace, []

            def fails_second(a, b):
                calls.append(b)
                if len(calls) == 2:
                    raise OSError("no room")
                return real(a, b)
            os.replace = fails_second
            try:
                code, out = self.run_tool()
            finally:
                os.replace = real
            self.assertEqual(code, 1)
            self.assertIn("REFUSED: a file could not be written where --out says (OSError).", out)
            if existing:
                self.assertEqual({n: self.read(n) for n in before}, before)
            else:
                self.assertTrue(self.nothing_written())
            self.assertEqual([n for n in os.listdir(self.ctx) if n.endswith(".tmp")], [])

    def test_a_folder_that_cannot_be_written_is_refused_before_github_is_asked(self):
        out = self.refused("the folder --out names is not there, or cannot be written to", out=os.path.join("no-such-folder", "report.md"))
        self.assertIn("Requests sent to GitHub before this refusal: 0.", out)

    def test_the_time_of_asking_must_be_written_exactly(self):
        for bad in ("now", "2026-12-01", "2026-12-01T12:00:00", "2026-12-01 12:00:00Z", "2026-02-30T12:00:00Z"):
            self.refused("--as-of is the time the report is asked for", as_of=bad)

    def test_rules_that_cannot_be_read_are_refused(self):
        for text in ("{}", '{"format": "github-reconciliation-rules/1"}', '{"format": "github-reconciliation-rules/1", "stale_after_days": 0}',
                     '{"format": "github-reconciliation-rules/1", "stale_after_days": "14"}', '{"format": "github-reconciliation-rules/1", "stale_after_days": 14.5}',
                     '{"format": "github-reconciliation-rules/1", "stale_after_days": true}', '{"format": "github-reconciliation-rules/1", "stale_after_days": 14, "mapped_if": "always"}',
                     '{"format": "github-reconciliation-rules/1", "stale_after_days": 99999}'):
            with open(self.path("bad-rules.json"), "w", encoding="utf-8") as f:
                f.write(text)
            self.refused("the rules file cannot be read", rules="bad-rules.json")

    def test_an_allowlist_that_cannot_be_read_is_refused(self):
        for text in ("{}", '{"sandbox_repositories": "made-up-org/shop"}', '{"sandbox_repositories": ["shop"]}', '{"sandbox_repositories": ["made-up-org/shop/extra"]}'):
            with open(self.path("bad-allow.json"), "w", encoding="utf-8") as f:
                f.write(text)
            self.refused("the allowlist could not be read", allow="bad-allow.json")
        with open(self.path("two.json"), "w", encoding="utf-8") as f:
            json.dump({"sandbox_repositories": ["made-up-org/shop", "another-org/Shop"]}, f)
        self.refused("two repositories named", allow="two.json")

    def test_a_file_this_run_reads_is_never_written_over(self):
        before = self.read("work-demo.json")
        code, out = self.run_tool(out="work-demo.json")
        self.assertEqual(code, 1)
        shutil.copy(self.path("work-demo.json"), self.path("w.md"))
        code, out = self.run_tool(work="w.md", out="w.md")
        self.assertEqual(code, 1)
        self.assertIn("never written over", out)
        shutil.copy(self.path("rules.json"), self.path("r.history.json"))
        code, out = self.run_tool(rules="r.history.json", out="r.md")
        self.assertEqual(code, 1)
        self.assertIn("never written over", out)
        self.assertEqual(self.read("work-demo.json"), before)
        code, out = self.run_tool(out="x.log.md")
        self.assertEqual(code, 1)

    def test_a_file_that_is_not_the_tools_is_not_written_over(self):
        for name, text in (("report.md", "# My notes\n"), ("report.log.md", "# My notes\n"), ("report.history.json", '{"mine": true}\n'), ("report.history.json", ""),
                           ("report.md", "# Reconciliation report: my own hand-written notes\n\nKeep these.\n"), ("report.md", "# Reconciliation report · local work against GitHub\n\nMy notes.\n"),
                           ("report.log.md", "# Fetch log of my own\n\n**Written by a tool. Do not edit this file.**\n")):
            with open(self.path(name), "w", encoding="utf-8") as f:
                f.write(text)
            code, out = self.run_tool()
            self.assertEqual(code, 1, name)
            self.assertIn("not written over", out)
            self.assertEqual(self.read(name), text)
            os.remove(self.path(name))
            self.assertTrue(self.nothing_written())

    def test_a_failed_check_writes_no_report(self):
        real = reconcile.Run.one

        def loses_one(run, row):
            made = real(run, row)
            return dict(made, state="mapped") if row["id"] == "W-07" else made          # an unmapped item called mapped
        reconcile.Run.one = loses_one
        self.addCleanup(setattr, reconcile.Run, "one", real)
        self.refused("THE CHECK THAT COMES FIRST FAILED")

    def test_the_check_notices_an_item_lost_or_counted_twice_or_given_no_state(self):
        conn = reconcile.Connection(fake_github.FakeGitHub.open(self.gh).get)
        items = reconcile.load_work(self.path("work-demo.json"))
        run = reconcile.Run(conn, items, 14, reconcile.allowlist(self.path("allowlist-demo.json")), reconcile.a_time(AS_OF))
        self.assertEqual(run.check(), [])
        kept = list(run.found)
        for change in (lambda: run.found.pop(), lambda: run.found.append(dict(run.found[0])), lambda: run.found.__setitem__(3, dict(run.found[3], state=None)),
                       lambda: run.found.__setitem__(3, dict(run.found[3], state="fine")), lambda: run.found.reverse(), lambda: run.found.__setitem__(22, dict(run.found[22], state="mapped")),
                       lambda: run.found.__setitem__(0, dict(run.found[0], state="stale")), lambda: run.found.__setitem__(9, dict(run.found[9], next="")),
                       # a state that is on the list and is wrong for the item: each of these once passed the check
                       lambda: run.found.__setitem__(0, dict(run.found[0], state="closed")), lambda: run.found.__setitem__(15, dict(run.found[15], state="moved")),
                       lambda: run.found.__setitem__(17, dict(run.found[17], state="missing")), lambda: run.found.__setitem__(22, dict(run.found[22], state="closed")),
                       lambda: run.found.__setitem__(20, dict(run.found[20], state="mapped")), lambda: run.found.__setitem__(9, dict(run.found[9], state="missing")),
                       lambda: run.found.__setitem__(6, dict(run.found[6], state="failed to fetch")), lambda: run.found.__setitem__(9, dict(run.found[9], error_class=None))):
            run.found = list(kept)
            change()
            self.assertTrue(run.check(), change)


class HistoryTests(Base):
    def test_each_time_of_asking_adds_a_row_and_the_same_time_replaces_its_own(self):
        self.run_tool(as_of="2026-11-30T12:00:00Z")
        self.run_tool(as_of="2026-12-01T00:00:00Z")
        self.run_tool()
        self.run_tool()
        rows = json.loads(self.read("report.history.json"))["rows"]
        self.assertEqual([r["as_of"] for r in rows], ["2026-11-30T12:00:00Z", "2026-12-01T00:00:00Z", AS_OF])
        self.assertTrue(all(sum(r["counts"].values()) == r["total"] == 24 for r in rows))
        # a day earlier W-05 is 13 days old, and W-23 is 20: nothing crosses the limit, so the counts are the same
        report = self.read("report.md")
        self.assertRegex(report, r"\| 2026-11-30T12:00:00Z \| `[0-9a-f]{8}` \| 24 \| 3 \| 6 \| 2 \| 3 \| 2 \| 2 \| 6 \| `[0-9a-f]{16}` \|")
        self.assertRegex(report, r"\| 2026-12-01T12:00:00Z \| `[0-9a-f]{8}` \| 24 \| 3 \| 6 \| 2 \| 3 \| 2 \| 2 \| 6 \| `[0-9a-f]{16}` \(this report\) \|")
        self.assertIn("|---|---|---|---|---|---|---|---|---|---|---|\n| 2026-11-30", report)
        self.assertIn("Items whose state changed since the row before (2026-12-01T00:00:00Z): none.", report)

    def test_the_trend_shows_a_count_that_changed(self):
        self.run_tool()
        self.run_tool(as_of="2026-12-02T12:00:00Z")          # a day later W-05 is 15 days old: stale
        report = self.read("report.md")
        self.assertRegex(report, r"\| 2026-12-01T12:00:00Z \| `[0-9a-f]{8}` \| 24 \| 3 \| 6 \| 2 \| 3 \| 2 \| 2 \| 6 \|")
        self.assertRegex(report, r"\| 2026-12-02T12:00:00Z \| `[0-9a-f]{8}` \| 24 \| 3 \| 6 \| 2 \| 3 \| 2 \| 3 \| 5 \| `[0-9a-f]{16}` \(this report\)")
        self.assertIn("Items whose state changed since the row before (2026-12-01T12:00:00Z): 1.\n\n- W-05: mapped, now stale.\n", report)

    def test_the_first_report_and_a_report_from_another_list_compare_nothing(self):
        self.run_tool()
        self.assertIn("Items whose state changed since the row before: there is no row before this one.", self.read("report.md"))
        name = self.work([{"id": "W-01", "repository": "shop", "number": 1, "checked_at": "2026-11-30T09:00:00Z"}])
        self.run_tool(work=name, as_of="2026-12-02T12:00:00Z")
        report = self.read("report.md")
        self.assertIn("Items whose state changed since the row before (2026-12-01T12:00:00Z): not compared. That row was made from a different work file.", report)
        codes = re.findall(r"(?m)^\| 2026-12-0[12]T12:00:00Z \| `([0-9a-f]{8})` \| ([0-9]+) \|", report)
        self.assertEqual([total for _, total in codes], ["24", "1"])
        self.assertNotEqual(codes[0][0], codes[1][0])

    def test_only_the_last_five_rows_up_to_this_report_are_shown(self):
        for day in range(2, 10):
            self.run_tool(as_of="2026-12-0%dT12:00:00Z" % day)
        self.run_tool(as_of="2026-12-07T12:00:00Z")          # an earlier report asked for again: later rows are kept and not shown
        report = self.read("report.md")
        self.assertEqual(re.findall(r"(?m)^\| (2026-12-[0-9]{2})T", report), ["2026-12-03", "2026-12-04", "2026-12-05", "2026-12-06", "2026-12-07"])
        self.assertEqual(len(json.loads(self.read("report.history.json"))["rows"]), 8)

    def test_a_history_that_was_changed_by_hand_is_refused(self):
        self.run_tool()
        kept = self.read("report.history.json")

        def more(row):
            row["counts"]["mapped"] += 1

        def swapped(row):          # still sums to the total
            row["counts"]["mapped"] += 1
            row["counts"]["stale"] -= 1

        def relabelled(row):
            row["states"]["W-01"] = "done"

        def lost(row):
            del row["states"]["W-01"]
        for change in (more, swapped, relabelled, lost, lambda row: row.__setitem__("work", "x"), lambda row: row.__setitem__("total", 25)):
            held = json.loads(kept)
            change(held["rows"][0])
            with open(self.path("report.history.json"), "w", encoding="utf-8") as f:
                json.dump(held, f)
            code, out = self.run_tool()
            self.assertEqual(code, 1)
            self.assertIn("the history file beside the report is there and cannot be read", out)

    def test_the_log_and_the_report_carry_the_same_mark_and_the_mark_follows_the_answers(self):
        _, out = self.run_tool()
        mark = re.search(r"Run mark: ([0-9a-f]{16})", out).group(1)
        self.assertIn("Run mark: `%s`" % mark, self.read("report.md"))
        self.assertIn("# Fetch log · run mark `%s`" % mark, self.read("report.log.md"))
        self.github(lambda repos: repos["made-up-org/shop"]["issues"].__setitem__("2", {"answer": "issue", "state": "closed"}))
        _, out = self.run_tool()
        self.assertNotEqual(re.search(r"Run mark: ([0-9a-f]{16})", out).group(1), mark)


class Answer:
    def __init__(self, status, body):
        self.status, self.body = status, body

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class Refusal(io.BytesIO):
    """What GitHub says in refusing. It remembers whether anything read it."""
    was_read = False

    def read(self, *args):
        Refusal.was_read = True
        return super().read(*args)


class MadeUpOpener:
    """Stands where the real sender of requests stands. It keeps every request it is given, and answers from the made-up GitHub."""

    def __init__(self, folder):
        self.fake, self.requests = fake_github.FakeGitHub.open(folder), []

    def open(self, request, timeout=None):
        self.requests.append((request.get_method(), request.full_url, request.data, dict(request.header_items()), timeout))
        status, body, where = self.fake.get(request.full_url[len("https://api.github.com"):])
        if status == 200:
            return Answer(200, json.dumps(body).encode("utf-8"))
        headers = email.message.Message()
        if where is not None:
            headers["Location"] = str(where)
        raise urllib.error.HTTPError(request.full_url, status, "refused", headers, Refusal(json.dumps(body).encode("utf-8")))


class LiveTests(Base):
    VALUE = "made-up-value-0123456789"

    def setUp(self):
        super().setUp()
        self.opener = MadeUpOpener(self.gh)
        real = self.real_opener = reconcile.default_opener
        reconcile.default_opener = lambda: self.opener
        self.addCleanup(setattr, reconcile, "default_opener", real)
        old = os.environ.get("GITHUB_TOKEN")
        os.environ["GITHUB_TOKEN"] = self.VALUE
        self.addCleanup(lambda: os.environ.pop("GITHUB_TOKEN", None) if old is None else os.environ.__setitem__("GITHUB_TOKEN", old))

    def test_the_real_path_gives_the_same_states_and_sends_only_gets(self):
        code, out = self.run_tool(source="live")
        self.assertEqual(code, 0, out)
        self.assertEqual(states_in(self.read("report.md")), {row[0]: row[5] for row in fake_github.FIXTURE})
        self.assertEqual(len(self.opener.requests), 22)
        for method, url, data, headers, timeout in self.opener.requests:
            self.assertEqual(method, "GET")
            self.assertIsNone(data)
            self.assertTrue(url.startswith("https://api.github.com/repos/made-up-org/"))
            self.assertNotIn(self.VALUE, url)
            self.assertEqual(headers["Authorization"], "Bearer %s" % self.VALUE)
            self.assertEqual(timeout, 30)
        self.assertIn("Requests sent to GitHub: 22. Each was built as a GET with no body", out)
        for text in (out, self.read("report.md"), self.read("report.log.md"), self.read("report.history.json")):
            self.assertNotIn(self.VALUE, text)
            self.assertNotIn("made-up-org", text)
            self.assertNotIn(fake_github.MARKER, text)
        self.assertIn("Source: GitHub.", self.read("report.md"))

    def test_what_github_says_in_refusing_is_never_read(self):
        Refusal.was_read = False
        self.run_tool(source="live")
        self.assertFalse(Refusal.was_read)

    def test_a_request_that_was_not_a_plain_get_stops_the_report(self):
        for method, body in (("POST", False), ("GET", True), ("DELETE", False)):
            fake = fake_github.FakeGitHub.open(self.gh)
            real = reconcile.make_live
            reconcile.make_live = lambda: (reconcile.Connection(lambda path: fake.get(path) + (method, body)), [])
            self.addCleanup(setattr, reconcile, "make_live", real)
            code, out = self.run_tool(source="live")
            reconcile.make_live = real
            self.assertEqual(code, 1)
            self.assertIn("a request was sent that was not a plain GET", out)
            self.assertTrue(self.nothing_written())

    def test_the_real_sender_follows_no_redirect(self):
        opener = self.real_opener()
        self.assertTrue(any(isinstance(h, reconcile.NoRedirect) for h in opener.handlers))
        self.assertIsNone(reconcile.NoRedirect().redirect_request(None, None, 301, "moved", {}, "https://elsewhere.example/"))

    def test_without_a_token_or_with_a_broken_one_nothing_is_sent(self):
        for value in ("", "has a space", "line\nbreak", "quote\"d", "short"):
            os.environ["GITHUB_TOKEN"] = value
            code, out = self.run_tool(source="live")
            self.assertEqual(code, 1)
            self.assertIn("GITHUB_TOKEN", out)
            self.assertEqual(self.opener.requests, [])
            if value:
                self.assertNotIn(value, out)

    def test_an_owner_name_that_would_be_written_stops_the_output(self):
        self.github(lambda repos: None)
        name = self.work([{"id": "made-up-org", "repository": "shop", "number": 1, "checked_at": "2026-11-30T12:00:00Z"}])
        code, out = self.run_tool(source="live", work=name)
        self.assertEqual(code, 1)
        self.assertIn("REFUSED: an item's identifier holds the name of a repository's owner", out)
        self.assertEqual(self.opener.requests, [])
        self.assertTrue(self.nothing_written())

    def test_an_owner_name_in_a_file_name_is_refused_before_anything_is_sent(self):
        shutil.copy(self.path("work-demo.json"), self.path("made-up-org-work.json"))
        for kwargs in ({"work": "made-up-org-work.json"}, {"out": "made-up-org-report.md"}, {"out": "Made-Up-Org.md"}):
            code, out = self.run_tool(source="live", **kwargs)
            self.assertEqual(code, 1)
            self.assertIn("holds the name of a repository's owner", out)
            self.assertEqual(self.opener.requests, [])
            self.assertFalse([n for n in os.listdir(self.ctx) if n.lower().startswith("made-up-org") and n != "made-up-org-work.json"])

    def test_an_owner_whose_name_the_report_itself_uses_is_refused(self):
        for listed, words in ((["report/shop"], "is also a word of this report's own text"), (["GitHub/shop"], "is also a word of this report's own text"),
                              (["made-up-org/made-up-org"], "has its owner's name in its own name"), (["made-up-org/made-up-org-tools"], "has its owner's name in its own name")):
            with open(self.path("odd-allow.json"), "w", encoding="utf-8") as f:
                json.dump({"sandbox_repositories": listed}, f)
            code, out = self.run_tool(source="live", allow="odd-allow.json")
            self.assertEqual(code, 1)
            self.assertIn(words, out)
            self.assertEqual(self.opener.requests, [])

    def test_the_last_search_stops_before_any_file_is_written(self):
        real = reconcile.guard_owner
        reconcile.guard_owner = lambda *args: None          # as if the first guard had missed it
        self.addCleanup(setattr, reconcile, "guard_owner", real)
        name = self.work([{"id": "made-up-org", "repository": "shop", "number": 1, "checked_at": "2026-11-30T12:00:00Z"}])
        code, out = self.run_tool(source="live", work=name)
        self.assertEqual(code, 1)
        self.assertTrue(out.startswith("STOPPED: a repository owner's name was found in what was about to be written. Nothing was written."))
        self.assertTrue(self.nothing_written())

    def test_the_token_in_what_would_be_written_stops_the_output(self):
        name = self.work([{"id": self.VALUE, "repository": "shop", "number": 1, "checked_at": "2026-11-30T12:00:00Z"}])
        code, out = self.run_tool(source="live", work=name)
        self.assertEqual(code, 1)
        self.assertTrue(out.startswith("STOPPED: the token was found in what was about to be written. Nothing was written."))
        self.assertNotIn(self.VALUE, out)
        self.assertTrue(self.nothing_written())

    def test_an_error_while_sending_is_no_answer_and_its_words_are_dropped(self):
        def breaks(request, timeout=None):
            raise OSError("could not reach https://api.github.com with Bearer %s" % self.VALUE)
        self.opener.open = breaks
        code, out = self.run_tool(source="live")
        self.assertEqual(code, 0)
        report = self.read("report.md")
        self.assertIn("the repository itself could not be read (no answer (the request failed or timed out))", report)
        self.assertNotIn(self.VALUE, out + report + self.read("report.log.md"))
        self.assertIn("- The counts of the states: 3 + 21 + 0 + 0 + 0 + 0 + 0 = **24**.", report)


if __name__ == "__main__":
    unittest.main()
