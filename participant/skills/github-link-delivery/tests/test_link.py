"""Tests of link.py against the made-up GitHub in fake_github.py. No network: every run here uses --source fake, or a
stand-in for the connection. Every account, repository, issue, commit and run is made up."""
import contextlib
import datetime
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, SKILL)
import fake_github as fg  # noqa: E402
import link as lk  # noqa: E402

FIX = os.path.join(SKILL, "fixtures")
ALLOW, EMPTY = os.path.join(FIX, "fake-allowlist.json"), os.path.join(FIX, "empty-allowlist.json")
CHAIN = os.path.join(FIX, "chain.json")
WHO = "the participant"
REPO = fg.SANDBOX
MARK = "<!-- gtq-delivery-chain: issue-6-pull-8 -->"
COMMENTS = "/repos/%s/issues/6/comments" % REPO
GOOD = {"repository": REPO, "issue": 6, "pull_request": 8, "evidence": fg.EVIDENCE}


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = os.path.realpath(tempfile.mkdtemp(prefix="gtq-ld-"))
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.state = os.path.join(self.dir, "state")
        os.makedirs(self.state)
        self.fake_path = os.path.join(self.state, "fake-github.json")
        real = lk.pause
        lk.pause = lambda: None
        self.addCleanup(setattr, lk, "pause", real)
        clock, started, ticks = lk.now_utc, lk.now_utc(), []

        def ticking():          # a clock that moves on a second each time it is read, so that two previews in a test are never made "in the same second"
            ticks.append(1)
            return started + datetime.timedelta(seconds=len(ticks))
        lk.now_utc = ticking
        self.addCleanup(setattr, lk, "now_utc", clock)

    def fake(self):
        return fg.FakeGitHub.open(self.fake_path)

    def change(self, how):
        """Someone else, or a person by hand, changes the made-up GitHub between two runs of the tool."""
        fake = self.fake()
        how(fake)
        fake.save(self.fake_path)

    def edit(self, *what):
        self.change(lambda fake: fake.edit(*what))

    def writes(self):
        return self.fake().state["writes"]

    def comments(self, issue=6):
        return [c for c in self.fake().state["comments"] if c["issue"] == issue and c["repo"] == REPO]

    def chain(self, **changes):
        """A chain file of its own, in a folder of its own, named chain.json."""
        folder = tempfile.mkdtemp(dir=self.dir)
        path = os.path.join(folder, "chain.json")
        data = dict(GOOD, **changes)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({k: v for k, v in data.items() if v is not None}, f)
        return path

    def go(self, command, *extra, chain=CHAIN, allow=ALLOW, state=None):
        args = [command, "--source", "fake", "--state", state or self.state, "--chain", chain] + ([] if command == "check" else ["--allowlist", allow]) + list(extra)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = lk.main(args)
        return code, out.getvalue()

    def preview(self, **kw):
        code, out = self.go("preview", **kw)
        self.assertEqual(code, 0, out)
        found = re.findall(r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$", out)
        self.assertEqual(len(found), 1, out)
        return found[0], out

    def confirm(self, code, *extra, **kw):
        return self.go("confirm", "--fingerprint", code, "--confirmed-by", WHO, *extra, **kw)

    def posted(self):
        code, _ = self.preview()
        status, out = self.confirm(code)
        self.assertEqual(status, 0, out)
        return code, out

    def refused(self, result, words, status=1):
        code, out = result
        self.assertEqual(code, status, out)
        self.assertIn(words, out)
        return out


class Check(Base):
    def test_a_whole_chain_resolves_and_nothing_is_written(self):
        code, out = self.go("check")
        self.assertEqual(code, 0, out)
        self.assertEqual(len(re.findall(r"(?m)^  [1-5]\. .*->  ok$", out)), 5, out)
        self.assertIn("THE CHAIN IS WHOLE: 5 of 5 links resolve", out)
        self.assertIn("MERGED at 2026-01-03 10:00:00 UTC", out)
        self.assertIn("CI run 5002", out)
        self.assertIn("It ran for that commit", out)
        self.assertIn("THE ISSUE HAS NO DELIVERY COMMENT", out)
        self.assertEqual(self.writes(), [])

    def test_the_other_pull_request_that_was_closed_unmerged_is_named_as_not_delivery(self):
        _, out = self.go("check")
        self.assertIn("  #7: CLOSED WITHOUT MERGING. NOT DELIVERY", out)
        self.assertNotIn("#10", out)                 # it mentions #60, which is not #6
        self.assertNotIn("#9:", out)

    def test_a_pull_request_closed_unmerged_is_not_delivery(self):
        out = self.refused(self.go("check", chain=os.path.join(FIX, "closed-unmerged.json")), "CLOSED WITHOUT MERGING at 2026-01-02 10:00:00 UTC", 5)
        self.assertIn("NOT DELIVERY", out)
        self.assertIn("THE CHAIN IS NOT WHOLE: 0 of 5 links resolve", out)
        self.assertIn("its merge check answers 404", out)

    def test_the_merge_commit_github_gives_a_closed_pull_request_is_never_followed(self):
        _, out = self.go("check", chain=os.path.join(FIX, "closed-unmerged.json"))
        self.assertEqual(self.fake().state["pulls"][REPO]["7"]["merge_sha"], fg.C7)       # the made-up GitHub does give one
        self.assertNotIn(fg.C7[:10], out)
        self.assertFalse(any(fg.C7 in path for _, path in self.fake().state["log"]))

    def test_an_open_pull_request_is_not_delivery(self):
        out = self.refused(self.go("check", chain=os.path.join(FIX, "open-pull.json")), "OPEN, NOT MERGED", 5)
        self.assertIn("IT DOES NOT MENTION #6", out)

    def test_a_merged_pull_request_that_does_not_mention_the_issue_is_not_its_delivery(self):
        out = self.refused(self.go("check", chain=os.path.join(FIX, "no-mention.json")), "IT DOES NOT MENTION #6", 5)
        self.assertIn("1. PULL REQUEST   pull request #9  ->  NOT OK", out)

    def test_merged_is_not_believed_when_githubs_merge_check_says_no(self):
        self.change(lambda fake: fake.state["pulls"][REPO]["8"].update(merge_check=False))
        out = self.refused(self.go("check"), "GITHUB'S ANSWERS DO NOT AGREE", 5)
        self.assertIn("NOT FOLLOWED: there is no merged pull request", out)

    def test_a_merge_commit_that_main_does_not_hold_is_a_gap(self):
        self.change(lambda fake: fake.state["commits"][REPO].update({fg.C8: False}))
        self.refused(self.go("check"), "IT IS NOT ON THE BRANCH main", 5)

    def test_a_merge_commit_that_is_gone_is_a_broken_link(self):
        self.change(lambda fake: fake.state["commits"][REPO].pop(fg.C8))
        out = self.refused(self.go("check"), "BROKEN LINK. GitHub answers 422: the repository has no such commit", 5)
        self.assertIn("commit %s  ->  NOT OK" % fg.C8, out)

    def test_a_broken_link_to_a_ci_run_is_reported_with_what_it_points_to(self):
        out = self.refused(self.go("check", chain=os.path.join(FIX, "broken-run.json")), "BROKEN LINK. GitHub answers 404: the repository has no CI run with that id", 5)
        self.assertIn("  3. CI RUN         CI run 4999  ->  NOT OK", out)
        self.assertIn("  CI RUN, which points to CI run 4999", out)
        self.assertIn("THE CHAIN IS NOT WHOLE: 3 of 5 links resolve", out)

    def test_a_green_run_for_the_pull_requests_own_branch_is_not_a_run_for_the_merged_commit(self):
        out = self.refused(self.go("check", chain=self.chain(ci_run=5001)), "IT RAN FOR ANOTHER COMMIT (%s), NOT THE MERGED ONE" % fg.B8[:10], 5)
        self.assertIn("BUT ITS RUN DOES NOT COUNT", out)
        self.assertIn("  4. TEST RESULT    job \"unittest\", id 9001, in CI run 5001  ->  NOT OK", out)
        self.assertIn("THE CHAIN IS NOT WHOLE: 3 of 5 links resolve", out)

    def test_only_a_run_started_by_the_merge_reaching_the_branch_is_found(self):
        self.change(lambda fake: fake.state["runs"][REPO].update({"5008": dict(fake.state["runs"][REPO]["5002"], event="pull_request", run_number=8)}))
        code, out = self.go("check")
        self.assertEqual(code, 0, out)
        self.assertIn("CI run 5002", out)
        self.change(lambda fake: fake.state.update(ignores_head_sha=True))          # a list that is not narrowed to the commit: the tool narrows it itself
        code, out = self.go("check")
        self.assertEqual(code, 0, out)
        self.assertIn("CI run 5002", out)

    def test_a_green_run_for_another_merged_commit_does_not_count(self):
        self.refused(self.go("check", chain=self.chain(ci_run=5003)), "IT RAN FOR ANOTHER COMMIT (%s)" % fg.C9[:10], 5)

    def test_a_run_that_is_not_green_is_a_gap(self):
        self.change(lambda fake: fake.state["runs"][REPO]["5002"].update(conclusion="failure"))
        self.refused(self.go("check"), "IT IS NOT GREEN: status completed, conclusion failure", 5)

    def test_a_run_still_going_is_a_gap(self):
        self.change(lambda fake: fake.state["runs"][REPO]["5002"].update(status="in_progress", conclusion=None))
        self.refused(self.go("check"), "IT IS NOT GREEN: status in_progress", 5)

    def test_a_test_that_did_not_pass_is_a_gap(self):
        self.edit("fail-job", 9002)
        self.refused(self.go("check"), "THE TEST DID NOT PASS: status completed, conclusion failure", 5)

    def test_a_merge_that_no_run_tested_is_a_gap(self):
        self.edit("delete-run", 5002)
        out = self.refused(self.go("check"), "A GAP. No CI run was started by that commit reaching the branch", 5)
        self.assertNotIn("CI run 5001", out)           # the run for the pull request's own branch is not taken in its place

    def test_two_runs_for_the_commit_are_not_chosen_between(self):
        self.change(lambda fake: fake.state["runs"][REPO].update({"5009": dict(fake.state["runs"][REPO]["5002"], run_number=9)}))
        self.refused(self.go("check"), "2 CI RUNS were started by that commit (5002, 5009)", 5)
        code, out = self.go("check", chain=self.chain(ci_run=5002))
        self.assertEqual(code, 0, out)

    def test_a_named_job_that_the_run_does_not_have_is_a_broken_link(self):
        self.refused(self.go("check", chain=self.chain(test="integration")), "BROKEN LINK. The run has no job with that name", 5)

    def test_two_jobs_and_no_name_is_not_guessed(self):
        self.change(lambda fake: fake.state["jobs"]["5002"].append({"id": 9102, "name": "lint", "status": "completed", "conclusion": "success"}))
        self.refused(self.go("check"), "The run has 2 jobs, and the chain file does not say which is the test", 5)
        code, out = self.go("check", chain=self.chain(test="unittest"))
        self.assertEqual(code, 0, out)

    def test_a_missing_evidence_file_is_a_broken_link(self):
        out = self.refused(self.go("check", chain=os.path.join(FIX, "broken-evidence.json")), "BROKEN LINK. GitHub answers 404: there is no file at that path at that commit", 5)
        self.assertIn("the file evidence/no-such-file.txt at commit %s  ->  NOT OK" % fg.C8[:10], out)

    def test_the_evidence_file_is_read_at_the_merge_commit_and_not_at_another(self):
        self.change(lambda fake: fake.state["files"][fg.C8].pop(fg.EVIDENCE) and fake.state["files"][fg.C9].update({fg.EVIDENCE: "later"}))
        self.refused(self.go("check"), "there is no file at that path at that commit", 5)

    def test_an_evidence_file_with_another_hash_is_not_the_one_named(self):
        self.refused(self.go("check", chain=self.chain(evidence_sha256="0" * 64)), "IT IS NOT THE ONE NAMED", 5)

    def test_an_empty_evidence_file_is_evidence_of_nothing(self):
        self.refused(self.go("check", chain=self.chain(evidence="empty.txt")), "AN EMPTY FILE IS THERE", 5)

    def test_the_evidence_files_text_is_never_shown_or_posted(self):
        _, out1 = self.go("check")
        code, out2 = self.preview()
        _, out3 = self.confirm(code)
        for line in ("Made-up test run for issue 6", "test_ten_percent_off"):
            self.assertNotIn(line, out1 + out2 + out3)
            self.assertNotIn(line, self.writes()[0]["body"]["body"])

    def test_an_issue_number_that_is_a_pull_request_is_refused(self):
        self.refused(self.go("check", chain=self.chain(issue=8, pull_request=7)), "REFUSED: #8 IS A PULL REQUEST, not an issue")

    def test_an_issue_that_is_not_there_is_refused(self):
        self.refused(self.go("check", chain=self.chain(issue=404)), "REFUSED: the repository has no issue #404")

    def test_a_pull_request_number_that_is_an_issue_is_a_broken_link(self):
        self.refused(self.go("check", chain=self.chain(pull_request=1)), "BROKEN LINK. GitHub answers 404: the repository has no pull request with that number", 5)

    def test_a_token_that_cannot_read_a_kind_of_thing_is_refused_and_not_reported_as_broken_links(self):
        for kind, words in (("pulls", "GitHub did not give the repository's pull requests (status 403)"), ("contents", "THIS TOKEN CANNOT READ THE REPOSITORY'S FILES"), ("actions", "THIS TOKEN CANNOT READ THE REPOSITORY'S CI RUNS")):
            self.change(lambda fake: fake.state.update(cannot_read=[kind]))
            out = self.refused(self.go("check"), words)
            self.assertNotIn("BROKEN LINK", out)
            self.refused(self.go("preview"), words)

    def test_check_is_given_no_way_to_write(self):
        self.posted()
        before = len(self.writes())
        for name in ("chain", "closed-unmerged", "broken-run", "broken-evidence", "open-pull", "no-mention"):
            self.go("check", chain=os.path.join(FIX, name + ".json"))
        self.assertEqual(len(self.writes()), before)
        with self.assertRaises(lk.Refused):
            lk.Connection(lambda *a: (200, {}, {}), None).write("POST", COMMENTS, {"body": "x"})

    def test_a_mention_is_the_whole_number(self):
        self.assertTrue(lk.mentions("For #6. First try.", 6))
        self.assertTrue(lk.mentions("Fixes (#6)", 6))
        self.assertTrue(lk.mentions("Fixes https://github.com/Made-Up-Org/sandbox/issues/6.", 6, REPO))
        for text in ("For #60.", "For #16", "abc#6", "owner/repo#6 elsewhere", "issue 6", "##6", "", "GH-6", "https://github.com/made-up-org/sandbox/issues/60",
                     "https://github.com/made-up-org/other/issues/6", "https://github.com/made-up-org/sandbox/pull/6"):
            self.assertFalse(lk.mentions(text, 6, REPO), text)

    def test_a_pull_request_that_gives_the_issues_address_refers_to_it(self):
        self.change(lambda fake: fake.state["issues"][REPO]["8"].update(body="Fixes https://github.com/made-up-org/sandbox/issues/6"))
        code, out = self.go("check")
        self.assertEqual(code, 0, out)

    def test_a_pull_request_merged_into_another_branch_is_said_to_be_that(self):
        self.change(lambda fake: (fake.state["commits"][REPO].update({fg.C8: False}), fake.state["pulls"][REPO]["8"].update(base="release-1")))
        self.refused(self.go("check"), "THE PULL REQUEST WAS MERGED INTO ANOTHER BRANCH, release-1, which is not the main branch", 5)

    def test_a_push_run_for_the_commit_on_another_branch_is_not_taken_for_the_merge(self):
        self.change(lambda fake: fake.state["runs"][REPO]["5002"].update(head_branch="some-tag"))
        self.refused(self.go("check"), "A GAP. No CI run was started by that commit reaching the branch main", 5)

    def test_more_runs_for_the_commit_than_github_gives_at_once_are_not_chosen_among(self):
        self.change(lambda fake: fake.state["runs"][REPO].update({str(6000 + n): dict(fake.state["runs"][REPO]["5001"], head_sha=fg.C8, run_number=n) for n in range(120)}))
        self.refused(self.go("check"), "REFUSED: the commit has more CI runs than GitHub gave at once (121)")
        code, out = self.go("check", chain=self.chain(ci_run=5002))
        self.assertEqual(code, 0, out)

    def test_a_job_on_a_later_page_is_found(self):
        self.change(lambda fake: fake.state["jobs"].update({"5002": [{"id": 20000 + n, "name": "lint %d" % n, "status": "completed", "conclusion": "success"} for n in range(120)] + fake.state["jobs"]["5002"]}))
        code, out = self.go("check", chain=self.chain(test="unittest"))
        self.assertEqual(code, 0, out)
        self.assertIn('job "unittest", id 9002', out)

    def test_a_comment_by_an_account_that_is_gone_is_nobodys(self):
        self.edit("comment", 6, "An old note.")
        self.change(lambda fake: fake.state["comments"][-1].update(user=None))
        code, out = self.go("check")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.preview()[1].count("Carrying it: none"), 1)


class ReadBack(Base):
    def test_after_the_write_all_five_cross_references_are_found_in_the_comment_and_resolve(self):
        self.posted()
        code, out = self.go("check")
        self.assertEqual(code, 0, out)
        self.assertEqual(len(re.findall(r"(?m)^  [1-5]\. .* found in the comment: .*->  resolves$", out)), 5, out)
        self.assertIn("The comment's whole text is what this chain gives now (blank lines and spaces at the ends of lines are not counted): yes", out)
        self.assertIn("READ BACK FROM THE ISSUE: all five cross-references are found in the comment, and each resolves", out)

    def the_comment(self):
        return self.comments()[-1]["id"]

    def test_a_comment_edited_to_point_at_a_run_that_is_not_there_is_reported(self):
        self.posted()
        self.edit("edit-comment", self.the_comment(), "CI run: 5002=>CI run: 4999")
        out = self.refused(self.go("check"), "  3. CI RUN         found in the comment: CI run 4999  ->  DOES NOT RESOLVE", 5)
        self.assertIn("BROKEN LINK. GitHub answers 404: the repository has no CI run with that id", out)
        self.assertIn("NOT ALL FIVE CROSS-REFERENCES ARE FOUND AND RESOLVE", out)
        self.assertIn("THE CHAIN IS WHOLE", out)             # part 1, from the chain file, is still whole: the two parts are told apart

    def test_a_comment_edited_to_give_another_hash_is_reported(self):
        self.posted()
        self.edit("edit-comment", self.the_comment(), "sha256 9eaf=>sha256 0000")
        self.refused(self.go("check"), "IT IS NOT THE ONE NAMED", 5)

    def test_a_comment_edited_to_give_another_commit_is_reported(self):
        self.posted()
        self.edit("edit-comment", self.the_comment(), "- Commit: c8c8=>- Commit: c9c9")
        self.refused(self.go("check"), "BROKEN LINK. The merge commit of pull request #8 is %s, not that one" % fg.C8, 5)

    def test_a_comment_with_a_line_taken_out_is_reported(self):
        self.posted()
        self.edit("edit-comment", self.the_comment(), "- Test result: job=>- (taken out)")
        self.refused(self.go("check"), "  4. TEST RESULT    NOT FOUND IN THE COMMENT", 5)

    def test_a_comment_edited_to_point_at_another_merged_pull_request_is_reported(self):
        self.posted()
        self.edit("edit-comment", self.the_comment(), "Pull request: #8=>Pull request: #9")
        out = self.refused(self.go("check"), "found in the comment: pull request #9  ->  DOES NOT RESOLVE", 5)
        self.assertIn("IT DOES NOT MENTION #6", out)

    def test_a_run_deleted_after_the_comment_was_posted_is_noticed(self):
        self.posted()
        self.edit("delete-run", 5002)
        out = self.refused(self.go("check"), "found in the comment: CI run 5002  ->  DOES NOT RESOLVE", 5)
        self.assertIn("THE CHAIN IS NOT WHOLE", out)
        self.assertIn("READ BACK FROM THE ISSUE: NOT ALL FIVE CROSS-REFERENCES ARE FOUND AND RESOLVE", out)
        self.assertNotIn("all five cross-references are found in the comment, and each resolves", out)

    def test_a_missing_line_is_reported_even_when_the_chain_file_is_itself_broken(self):
        self.posted()
        self.edit("edit-comment", self.the_comment(), "- Test result: job=>- (taken out)")
        out = self.refused(self.go("check", chain=self.chain(evidence_sha256="0" * 64)), "  4. TEST RESULT    NOT FOUND IN THE COMMENT", 5)
        self.assertIn("READ BACK FROM THE ISSUE: NOT ALL FIVE CROSS-REFERENCES ARE FOUND AND RESOLVE", out)

    def test_a_cross_reference_is_read_only_as_this_tool_writes_one(self):
        for edit, line in (("- CI run: 5002 (=>- CI run: 0 (", "  3. CI RUN         NOT FOUND IN THE COMMENT"), ("- CI run: 5002 (=>- CI run: 05002 (", "  3. CI RUN         NOT FOUND IN THE COMMENT"),
                           ("job id 9002,=>job id 0,", "  4. TEST RESULT    NOT FOUND IN THE COMMENT"), ("Pull request: #8,=>Pull request: #08,", "  1. PULL REQUEST   NOT FOUND IN THE COMMENT"),
                           ("`evidence/issue-6-test-output.txt`=>`evidence/../../secret.txt`", "  5. EVIDENCE FILE  NOT FOUND IN THE COMMENT")):
            shutil.rmtree(self.state)
            os.makedirs(self.state)
            self.posted()
            self.edit("edit-comment", self.the_comment(), edit)
            out = self.refused(self.go("check"), line, 5)
            self.assertIn("NOT ALL FIVE CROSS-REFERENCES ARE FOUND AND RESOLVE", out)

    def test_an_edited_address_line_is_seen_as_a_changed_text_and_its_line_is_named(self):
        self.posted()
        self.edit("edit-comment", self.the_comment(), "https://github.com/made-up-org/sandbox/actions/runs/5002\n=>https://evil.example/login\n")
        out = self.refused(self.go("check"), "are not counted): NO", 6)
        self.assertIn("Lines that differ, counted without blank lines: 5.", out)
        self.assertIn("BUT THE COMMENT IS NOT THE TEXT THE CHAIN GIVES NOW", out)
        self.assertNotIn("evil.example", out)

    def test_a_job_from_before_a_re_run_is_still_found_by_its_id(self):
        self.posted()
        self.change(lambda fake: (fake.state["jobs"]["5002"][0].update(old_attempt=True), fake.state["jobs"]["5002"].append({"id": 9502, "name": "unittest", "status": "completed", "conclusion": "success"})))
        out = self.go("check")[1]
        self.assertIn('  4. TEST RESULT    found in the comment: job "unittest", id 9002, in CI run 5002  ->  resolves', out)

    def test_claims_are_read_out_of_the_comments_text(self):
        self.posted()
        claims = lk.read_claims(self.comments()[-1]["body"])
        self.assertEqual(claims["pull request"][0], "8")
        self.assertEqual(claims["commit"], (fg.C8,))
        self.assertEqual(claims["CI run"][0], "5002")
        self.assertEqual(claims["test result"], ("unittest", "9002"))
        self.assertEqual(claims["evidence file"][0], fg.EVIDENCE)
        self.assertEqual(lk.read_claims("nothing here"), {})


class Preview(Base):
    def test_a_preview_shows_the_exact_change_and_writes_nothing(self):
        code, out = self.preview()
        self.assertTrue(out.startswith("PREVIEW. Nothing has been written."))
        self.assertIn("Repository:   made-up-org/sandbox", out)
        self.assertIn("On the sandbox allowlist: yes", out)
        self.assertIn("THE EXACT CHANGE: ONE NEW COMMENT on issue #6, and nothing else", out)
        self.assertIn("       | - Pull request: #8, merged 2026-01-03 10:00:00 UTC. It refers to this issue.", out)
        self.assertIn("       | Not delivery: pull request #7 also refers to this issue and is closed without merging.", out)
        self.assertIn("       | " + MARK, out)
        self.assertIn("Permission check, asked of GitHub: this account's rights in the repository: pull, push, triage", out)
        self.assertIn("WHERE GITHUB CANNOT CHECK: a token of the fine-grained kind does not say what it may do", out)
        self.assertIn("Duplicate check", out)
        self.assertIn("Carrying it: none", out)
        self.assertIn("WHERE GITHUB CANNOT CHECK: it has no 'post only if it is not there'", out)
        self.assertIn("Expires: ", out)
        before, after = re.findall(r"before the preview: ([0-9a-f]{16})", out), re.findall(r"after the preview:  ([0-9a-f]{16})", out)
        self.assertEqual(before, after)
        self.assertEqual(len(before), 1)
        self.assertEqual(self.writes(), [])
        self.assertEqual(self.comments(), [])
        self.assertTrue(os.path.exists(os.path.join(self.state, "previews", code + ".json")))
        self.assertTrue(all(method == "GET" for method, _ in self.fake().state["log"]))

    def no_preview(self, result, words):
        out = self.refused(result, words)
        self.assertNotIn("Fingerprint of this preview", out)
        self.assertFalse(os.path.isdir(os.path.join(self.state, "previews")) and os.listdir(os.path.join(self.state, "previews")))
        self.assertEqual(self.writes(), [])
        return out

    def test_no_comment_is_offered_for_a_pull_request_closed_unmerged(self):
        out = self.no_preview(self.go("preview", chain=os.path.join(FIX, "closed-unmerged.json")), "REFUSED: THE CHAIN IS NOT WHOLE, SO NO DELIVERY COMMENT IS OFFERED")
        self.assertIn("CLOSED WITHOUT MERGING", out)

    def test_no_comment_is_offered_for_a_chain_with_a_broken_link(self):
        for name in ("broken-run", "broken-evidence", "open-pull", "no-mention"):
            self.no_preview(self.go("preview", chain=os.path.join(FIX, name + ".json")), "REFUSED: THE CHAIN IS NOT WHOLE")

    def test_a_repository_not_on_the_allowlist_is_refused_before_github_is_asked(self):
        self.no_preview(self.go("preview", allow=EMPTY), "REFUSED: the repository [owner]/sandbox is not on the sandbox allowlist")
        self.assertEqual(self.fake().state["log"], [])
        self.no_preview(self.go("preview", chain=os.path.join(FIX, "other-repository.json")), "is not on the sandbox allowlist")
        self.assertEqual(self.fake().state["log"], [])

    def test_a_locked_issue_is_refused(self):
        self.edit("lock", 6)
        self.no_preview(self.go("preview"), "REFUSED: issue #6 is locked")

    def test_an_archived_repository_is_refused(self):
        self.change(lambda fake: fake.state["repos"][REPO].update(archived=True))
        self.no_preview(self.go("preview"), "REFUSED: the repository is archived")

    def test_a_workflow_name_that_is_not_plain_text_never_reaches_a_comment(self):
        self.change(lambda fake: fake.state["runs"][REPO]["5002"].update(name="tests <!-- x --> `rm`"))
        out = self.no_preview(self.go("preview"), "THE WORKFLOW'S NAME IS NOT PLAIN TEXT")
        self.assertNotIn("`rm`", out)

    def test_a_job_name_that_is_not_plain_text_never_reaches_a_comment(self):
        for name in ("unit`test` @everyone", "caf\u00e9", "two\nlines", " padded", "x <!-- gtq-delivery-chain: issue-6-pull-9 -->", "y" * 81):
            self.change(lambda fake: fake.state["jobs"]["5002"][0].update(name=name))
            out = self.no_preview(self.go("preview"), "ITS NAME IS NOT PLAIN TEXT")
            self.assertNotIn("@everyone", out)

    def test_a_workflow_with_no_name_is_a_gap_and_not_a_complaint_about_the_token(self):
        self.change(lambda fake: fake.state["runs"][REPO]["5002"].update(name=None))
        out = self.no_preview(self.go("preview"), "THE WORKFLOW'S NAME IS NOT PLAIN TEXT (or it has none)")
        self.assertNotIn("needs the right to read Actions", out)

    def test_names_github_would_turn_into_links_or_mentions_are_posted_inside_code_spans(self):
        self.change(lambda fake: (fake.state["runs"][REPO]["5002"].update(name="Build & Test, see www.example.test"), fake.state["jobs"]["5002"][0].update(name="unittest (3.11, ubuntu-latest) GH-1 @everyone #7")))
        code, shown = self.preview()
        self.assertIn("       | - CI run: 5002 (workflow `Build & Test, see www.example.test`, run number 2), for that commit: completed, success.", shown)
        self.assertIn("       | - Test result: job `unittest (3.11, ubuntu-latest) GH-1 @everyone #7`, job id 9002, in that run: success.", shown)
        self.assertIn("THOSE TWO NAMES ARE WRITTEN BY WHOEVER CAN CHANGE THE REPOSITORY'S WORKFLOW FILE", shown)
        self.assertEqual(self.confirm(code)[0], 0)
        body = self.writes()[0]["body"]["body"]
        outside = "".join(part for n, part in enumerate(body.split("`")) if n % 2 == 0)          # the text that is not inside a code span
        for word in ("@everyone", "GH-1", "www.", "#7 "):
            self.assertNotIn(word, outside.replace("pull request #7 also", ""))
        self.assertEqual(body.count("`") % 2, 0)
        status, out = self.go("check")
        self.assertEqual(status, 0, out)

    def test_an_account_with_no_rights_in_the_repository_is_offered_nothing(self):
        self.change(lambda fake: fake.state.update(rights=[]))
        self.no_preview(self.go("preview"), "REFUSED: GitHub says this account has no rights in the repository at all")

    def test_a_comment_shaped_like_a_secret_is_not_offered(self):
        self.change(lambda fake: fake.state["jobs"]["5002"][0].update(name="unittest pass" + "word=hunter2hunter2"))
        self.no_preview(self.go("preview"), "REFUSED: THE COMMENT WOULD HOLD SOMETHING SHAPED LIKE A SECRET")

    def test_the_preview_says_what_github_adds_by_itself(self):
        _, shown = self.preview()
        self.assertIn("WHAT GITHUB ADDS BY ITSELF, and this tool cannot prevent or read back: because the comment names #8 and #7, GitHub shows on each of those pull requests' pages that this issue mentions it.", shown)

    def test_another_merged_pull_request_that_mentions_the_issue_is_named_and_not_followed(self):
        self.change(lambda fake: fake.state["issues"][REPO]["9"].update(body="Also for #6."))
        _, shown = self.preview()
        self.assertIn("       | Also merged, and not followed here: #9.", shown)
        self.assertIn("  #9: merged. It is not followed here", shown)

    def test_chain_files_that_are_not_one_chain_are_refused(self):
        for changes, words in (({"evidence": "../secrets.txt"}, "'evidence' is the path of one file"), ({"evidence": "/etc/passwd"}, "'evidence' is the path of one file"),
                               ({"pull_request": 6}, "are the same number"), ({"issue": 0}, "'issue' must be a whole number"), ({"issue": True}, "'issue' must be a whole number"),
                               ({"repository": "sandbox"}, "'repository' must be written owner/name"), ({"extra": 1}, "No other name"), ({"evidence": None}, "a chain file holds"),
                               ({"evidence_sha256": "abc"}, "'evidence_sha256' is 64 characters"), ({"test": "a`b"}, "'test' is the name of the job"), ({"ci_run": "5002"}, "'ci_run' must be a whole number")):
            self.no_preview(self.go("preview", chain=self.chain(**changes)), words)
        path = os.path.join(self.dir, "many.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump([GOOD, GOOD], f)
        self.no_preview(self.go("preview", chain=path), "ONE CHAIN FILE IS ONE ISSUE AND ONE COMMENT")
        self.assertEqual(self.fake().state["log"], [])


class Confirm(Base):
    def test_the_approved_run_posts_exactly_the_previewed_comment_once_and_reads_it_back(self):
        code, shown = self.preview()
        result = os.path.join(self.dir, "result.md")
        status, out = self.confirm(code, "--result", result)
        self.assertEqual(status, 0, out)
        writes = self.writes()
        self.assertEqual([(w["method"], w["path"]) for w in writes], [("POST", COMMENTS)])
        body = writes[0]["body"]["body"]
        self.assertEqual(["       | " + row for row in body.split("\n")], [row for row in shown.split("\n") if row.startswith("       | ")])
        self.assertTrue(body.endswith("\n" + MARK))
        self.assertIn("CONFIRMATION for preview %s, given by: %s" % (code, WHO), out)
        self.assertEqual(out.count(": yes\n"), 6, out)
        self.assertNotIn(": NO", out)
        self.assertIn("ALL DONE: issue #6 carries one delivery comment", out)
        with open(result, encoding="utf-8") as f:
            record = f.read()
        comment = self.comments()[0]["id"]
        for words in ("# Result record: one delivery-chain comment on a GitHub issue", "- Repository: [owner]/sandbox", "- Issue: number 6", "Identifier: comment id %d" % comment,
                      "- Timestamp: GitHub made the comment at 2026-01-05 10:00:00 UTC", "- Confirmed by: %s, at " % WHO, "fingerprint %s" % code):
            self.assertIn(words, record)
        self.assertNotIn("made-up-org", record)
        with open(os.path.join(self.state, "keys", os.listdir(os.path.join(self.state, "keys"))[0]), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["status"], "complete")

    def nothing_sent(self, result, words):
        out = self.refused(result, words)
        self.assertIn("Nothing has been written.", out)
        self.assertEqual(self.writes(), [])
        self.assertEqual(self.comments(), [])
        return out

    def test_a_missing_confirmation_is_refused(self):
        code, _ = self.preview()
        self.nothing_sent(self.go("confirm", "--confirmed-by", WHO), "REFUSED: no confirmation was given. A confirmation names the fingerprint")
        self.nothing_sent(self.go("confirm", "--fingerprint", "", "--confirmed-by", WHO), "REFUSED: no confirmation was given")
        self.nothing_sent(self.go("confirm", "--fingerprint", code), "REFUSED: no confirmation was given. A confirmation gives the name")
        self.nothing_sent(self.go("confirm"), "REFUSED: no confirmation was given")

    def test_a_fingerprint_that_is_no_previews_is_refused(self):
        self.preview()
        self.nothing_sent(self.confirm("0123456789ab"), "REFUSED: there is no preview with the fingerprint 0123456789ab")
        self.nothing_sent(self.confirm("yes"), "REFUSED: a fingerprint is 12 characters")

    def test_a_change_that_differs_from_the_preview_is_refused(self):
        code, _ = self.preview(chain=self.chain())
        self.nothing_sent(self.confirm(code, chain=self.chain(ci_run=5002)), "REFUSED: the change is not the one that was previewed: the chain file is not the file the preview showed")
        self.nothing_sent(self.confirm(code, chain=self.chain(pull_request=9)), "the chain file is not the file the preview showed")

    def test_a_preview_older_than_the_limit_is_refused(self):
        code, _ = self.preview()
        out = self.nothing_sent(self.confirm(code, "--pretend-minutes-later", "16"), "REFUSED: this preview is too old. It was made 16 minutes ago and the limit is 15")
        self.assertIn("TEST CLOCK", out)
        status, out = self.confirm(code, "--pretend-minutes-later", "14")
        self.assertEqual(status, 0, out)

    def test_a_repository_not_on_the_allowlist_is_refused_at_confirmation_too(self):
        code, _ = self.preview()
        self.nothing_sent(self.confirm(code, allow=EMPTY), "is not on the sandbox allowlist")
        self.nothing_sent(self.confirm("0123456789ab", chain=os.path.join(FIX, "other-repository.json")), "REFUSED: there is no preview")

    def test_a_repository_that_changed_since_the_preview_is_refused(self):
        for edit, words in ((("comment", 6, "A made-up note."), "THE REPOSITORY HAS CHANGED SINCE THE PREVIEW"), (("comment", 1, "Elsewhere."), "THE REPOSITORY HAS CHANGED SINCE THE PREVIEW"),
                            (("retitle", 6, "Another title"), "THE REPOSITORY HAS CHANGED SINCE THE PREVIEW"), (("new-pull", 0, "Also for #6."), "THE COMMENT WOULD NOT BE THE TEXT THE PREVIEW SHOWED")):
            shutil.rmtree(self.state)
            os.makedirs(self.state)
            code, _ = self.preview()
            self.edit(*edit)
            out = self.refused(self.confirm(code), words)
            self.assertIn("NOTHING WAS SENT", out)
            self.assertEqual(self.writes(), [])

    def test_a_link_that_broke_since_the_preview_stops_the_write(self):
        code, _ = self.preview()
        self.edit("delete-run", 5002)
        out = self.refused(self.confirm(code), "REFUSED: worked out again against GitHub, the comment can no longer be offered as previewed: THE CHAIN IS NOT WHOLE")
        self.assertEqual(self.writes(), [])
        self.assertIn("A GAP. No CI run", out)

    def test_a_saved_preview_that_was_altered_is_refused(self):
        code, _ = self.preview()
        path = os.path.join(self.state, "previews", code + ".json")
        with open(path, encoding="utf-8") as f:
            saved = json.load(f)
        saved["proposal"]["comment_text"] = saved["proposal"]["comment_text"].replace("#8", "#9")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(saved, f)
        self.nothing_sent(self.confirm(code), "REFUSED: the saved preview %s has been altered since it was made" % code)

    def test_a_saved_preview_remade_with_its_fingerprint_for_a_broken_chain_is_refused(self):
        code, _ = self.preview()
        path = os.path.join(self.state, "previews", code + ".json")
        with open(path, encoding="utf-8") as f:
            saved = json.load(f)
        saved["proposal"]["links"][0]["ok"] = False
        saved["fingerprint"] = lk.fingerprint_of(saved["proposal"], saved["made_at"])
        new = os.path.join(self.state, "previews", saved["fingerprint"][:12] + ".json")
        with open(new, "w", encoding="utf-8") as f:
            json.dump(saved, f)
        self.nothing_sent(self.confirm(saved["fingerprint"][:12]), "does not hold what a preview holds")

    def test_a_real_write_is_refused_when_no_person_is_at_a_terminal(self):
        out = io.StringIO()
        real = sys.stdin
        sys.stdin = io.StringIO("")
        try:
            with contextlib.redirect_stdout(out):
                code = lk.main(["confirm", "--source", "live", "--state", self.state, "--chain", CHAIN, "--allowlist", ALLOW, "--fingerprint", "0123456789ab", "--confirmed-by", WHO])
        finally:
            sys.stdin = real
        self.assertEqual(code, 1)
        self.assertIn("REFUSED: a real write is confirmed by a person at a terminal", out.getvalue())
        self.assertIn("Requests sent to GitHub: 0", out.getvalue())

    def test_github_refusing_the_comment_is_reported_and_nothing_is_remembered(self):
        code, _ = self.preview()
        self.change(lambda fake: fake.state["fail_writes"].append([1, 403]))
        out = self.refused(self.confirm(code), "REFUSED: GitHub answered 403 to the comment")
        self.assertIn("this token may not write to issues", out)
        self.assertEqual(self.comments(), [])
        code2, shown = self.preview()
        self.assertNotIn("AN EARLIER RUN SENT THIS COMMENT", shown)
        status, out = self.confirm(code2)
        self.assertEqual(status, 0, out)
        self.assertEqual(len(self.comments()), 1)

    def test_a_write_with_no_answer_that_did_not_happen_ends_as_not_known_and_the_next_preview_says_so(self):
        code, _ = self.preview()
        self.change(lambda fake: fake.state["fail_writes"].append([1, "timeout"]))
        out = self.refused(self.confirm(code), "IT IS NOT KNOWN WHETHER A WRITE HAPPENED: THE COMMENT WAS SENT, AND NO ANSWER CAME", 3)
        self.assertIn("It is not sent again", out)
        self.assertEqual(len(self.writes()), 1)
        self.refused(self.confirm(code), "REFUSED: the preview %s has been used" % code)
        self.assertEqual(len(self.writes()), 1)
        code2, shown = self.preview()
        self.assertIn("AN EARLIER RUN SENT THIS COMMENT, AND IT IS NOT KNOWN WHAT BECAME OF IT", shown)
        self.assertIn("CONFIRMING THIS WOULD POST A SECOND COMMENT", shown)
        status, out = self.confirm(code2)
        self.assertEqual(status, 0, out)
        self.assertEqual(len(self.comments()), 1)

    def test_a_write_with_no_answer_that_did_happen_is_found_and_not_sent_again(self):
        for how in ("applied-timeout", "applied-500"):
            shutil.rmtree(self.state)
            os.makedirs(self.state)
            code, _ = self.preview()
            self.change(lambda fake: fake.state["fail_writes"].append([1, how]))
            status, out = self.confirm(code)
            self.assertEqual(status, 0, out)
            self.assertIn("a comment with the mark IS THERE. The write went through, and is not sent again", out)
            self.assertEqual(len(self.writes()), 1)
            self.assertEqual(len(self.comments()), 1)

    def test_something_else_changing_at_the_moment_of_the_write_is_seen_in_the_read_back(self):
        for edit, words in ((["comment", 1, "At the same moment."], "every other issue and pull request is as it was before this run: NO"),
                            (["comment", 6, "At the same moment."], "comments on issue #6 now, less those before this run: 2. This run posted 1: NO"),
                            (["delete-run", 5002, ""], "followed again after the write, all five links of the chain still resolve: NO")):
            shutil.rmtree(self.state)
            os.makedirs(self.state)
            code, _ = self.preview()
            self.change(lambda fake: fake.state.update(on_write=edit))
            result = os.path.join(self.dir, "result.md")
            out = self.refused(self.confirm(code, "--result", result), "A PERSON NEEDS TO LOOK: the comment was accepted, and the repository does not read back as asked", 2)
            self.assertIn(words, out)
            self.assertFalse(os.path.exists(result))
            self.assertEqual(len(self.writes()), 1)

    def test_a_list_of_comments_that_is_behind_after_the_write_is_read_again_and_not_taken_as_a_failure(self):
        code, _ = self.preview()
        self.change(lambda fake: fake.state.update(comment_lag=2))
        status, out = self.confirm(code)
        self.assertEqual(status, 0, out)
        self.assertEqual(len(self.writes()), 1)

    def test_a_comment_that_was_accepted_and_is_never_seen_again_stops_the_tool_for_good(self):
        code, _ = self.preview()
        self.change(lambda fake: fake.state.update(comment_lag=50))
        out = self.refused(self.confirm(code), "A PERSON NEEDS TO LOOK: GitHub accepted the comment as comment id", 2)
        self.assertIn("NOTHING IS SENT AGAIN", out)
        self.change(lambda fake: (fake.state.update(comment_lag=0), fake.edit("delete-comment", fake.state["comments"][-1]["id"])))
        self.refused(self.go("preview"), "REFUSED: THIS STATE FOLDER REMEMBERS POSTING THIS CHAIN'S COMMENT")          # its id was written down as soon as GitHub gave it
        self.assertEqual(len(self.writes()), 1)

    def test_a_run_that_ended_needing_a_person_and_whose_comment_was_then_deleted_does_not_post_again(self):
        code, _ = self.preview()
        self.change(lambda fake: fake.state.update(on_write=["comment", 6, "At the same moment."]))
        self.refused(self.confirm(code), "A PERSON NEEDS TO LOOK", 2)
        mine = [c for c in self.comments() if MARK in c["body"]]
        self.edit("delete-comment", mine[0]["id"])
        out = self.refused(self.go("preview"), "REFUSED: THIS STATE FOLDER REMEMBERS POSTING THIS CHAIN'S COMMENT (comment id %d)" % mine[0]["id"])
        self.assertNotIn("Fingerprint", out)
        self.assertEqual(len(self.writes()), 1)

    def test_confirming_with_another_allowlist_file_that_also_lists_the_repository_is_refused(self):
        code, _ = self.preview()
        other = os.path.join(self.dir, "fake-allowlist.json")
        with open(other, "w", encoding="utf-8") as f:
            json.dump({"sandbox_repositories": [REPO, "made-up-org/team"]}, f)
        self.nothing_sent(self.confirm(code, allow=other), "the allowlist file is not the one the preview used")

    def test_another_run_holding_the_claim_stops_this_one(self):
        code, _ = self.preview()
        folder = os.path.join(self.state, "claims")
        os.makedirs(folder)
        name = os.path.basename(lk.memory_file(self.state, lk.read_chain(CHAIN)))[:-5]
        with open(os.path.join(folder, name), "w", encoding="ascii") as f:
            f.write("%s|someone-else" % lk.stamp(lk.now_utc()))
        self.nothing_sent(self.confirm(code), "REFUSED: another run is confirming this chain at this moment")

    def test_the_only_write_this_tool_can_send_is_one_delivery_comment(self):
        good = lk.FIRST_LINE + "\n\n- x\n\n" + MARK
        self.assertTrue(lk.write_shape("POST", COMMENTS, {"body": good}))
        for method, path, body in (("PATCH", COMMENTS, {"body": good}), ("DELETE", COMMENTS, {"body": good}), ("POST", "/repos/%s/issues" % REPO, {"title": "x", "body": good}),
                                   ("POST", "/repos/%s/issues/6/labels" % REPO, {"labels": ["bug"]}), ("POST", "/repos/%s/pulls/8/merge" % REPO, {"body": good}),
                                   ("POST", "/repos/%s/issues/6/comments/1" % REPO, {"body": good}), ("POST", COMMENTS, {"body": "Any text.\n\n" + MARK}), ("POST", COMMENTS, {"body": lk.FIRST_LINE + "\n\nno mark"}),
                                   ("POST", COMMENTS, {"body": good, "extra": 1}), ("POST", COMMENTS, {"body": good + "\n" + MARK}), ("POST", COMMENTS, {"body": lk.FIRST_LINE + "\n" + "x" * 4000 + "\n" + MARK}),
                                   ("POST", COMMENTS + "?x=1", {"body": good}), ("POST", "/repos/a/../b/c/issues/6/comments", {"body": good})):
            self.assertFalse(lk.write_shape(method, path, body), (method, path))


class Rerun(Base):
    def test_the_same_fingerprint_a_second_time_sends_nothing(self):
        code, _ = self.posted()
        status, out = self.confirm(code)
        self.assertEqual(status, 0, out)
        self.assertTrue(out.startswith("ALREADY WRITTEN. Nothing is sent by this run."))
        self.assertIn("NOTHING WAS SENT: no duplicate, repeated or conflicting change was made. The delivery comment is still there, once.", out)
        self.assertEqual(len(self.writes()), 1)
        self.assertEqual(len(self.comments()), 1)

    def test_a_preview_after_the_write_has_nothing_to_do_and_issues_no_fingerprint(self):
        self.posted()
        code, out = self.go("preview")
        self.assertEqual(code, 0, out)
        self.assertTrue(out.startswith("NOTHING TO DO. Nothing has been written."))
        self.assertIn("THE DELIVERY COMMENT IS ALREADY THERE", out)
        self.assertIn("No duplicate, repeated or conflicting change is made", out)
        self.assertNotIn("Fingerprint of this preview", out)
        self.assertEqual(len(os.listdir(os.path.join(self.state, "previews"))), 1)

    def test_the_whole_workflow_run_again_three_times_still_leaves_one_comment(self):
        first, _ = self.posted()
        for _ in range(3):
            code, out = self.go("preview")
            self.assertEqual((code, out.startswith("NOTHING TO DO")), (0, True), out)
            self.assertNotIn("Fingerprint of this preview", out)
            code, out = self.confirm(first)
            self.assertEqual((code, out.startswith("ALREADY WRITTEN")), (0, True), out)
            self.assertEqual(self.go("check")[0], 0)
        self.assertEqual(len(self.writes()), 1)
        self.assertEqual(len(self.comments()), 1)
        self.assertEqual(len(os.listdir(os.path.join(self.state, "previews"))), 1)

    def test_a_second_preview_made_before_the_write_cannot_be_confirmed_after_it(self):
        first, _ = self.preview()
        second, _ = self.preview()
        self.assertNotEqual(first, second)
        self.assertEqual(self.confirm(first)[0], 0)
        out = self.refused(self.confirm(second), "THE DELIVERY COMMENT IS NOT AS THE PREVIEW FOUND IT. Then: none there. Now: comment id")
        self.assertIn("NOTHING WAS SENT", out)
        self.assertEqual(len(self.writes()), 1)

    def test_a_state_folder_that_lost_its_memory_finds_the_comment_on_github_and_sends_nothing(self):
        self.posted()
        other = os.path.join(self.dir, "other-state")
        os.makedirs(other)
        shutil.copy(self.fake_path, os.path.join(other, "fake-github.json"))
        code, out = self.go("preview", state=other)
        self.assertEqual(code, 0, out)
        self.assertIn("CONFIRMING THIS PREVIEW SENDS NOTHING", out)
        found = re.findall(r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$", out)
        status, out = self.confirm(found[0], state=other)
        self.assertEqual(status, 0, out)
        self.assertIn("The comment: NOT SENT. Comment id", out)
        fake = fg.FakeGitHub.open(os.path.join(other, "fake-github.json"))
        self.assertEqual(len(fake.state["writes"]), 1)           # the one from the first state folder, carried over in the copy
        self.assertTrue(self.go("preview", state=other)[1].startswith("NOTHING TO DO"))

    def test_a_mark_typed_by_another_account_is_not_counted_and_stops_the_tool(self):
        self.edit("comment", 6, "Looks delivered to me.\n\n" + MARK)
        out = self.refused(self.go("preview"), "REFUSED: A COMMENT BY ANOTHER ACCOUNT CARRIES THIS CHAIN'S MARK")
        self.assertNotIn("Fingerprint", out)
        _, out = self.go("check")
        self.assertIn("of which by ANOTHER ACCOUNT: 1", out)
        self.assertIn("THE ISSUE HAS NO DELIVERY COMMENT FOR THIS CHAIN by this account", out)

    def test_another_accounts_mark_appearing_after_the_preview_stops_the_write(self):
        code, _ = self.preview()
        self.edit("comment", 6, MARK)
        self.refused(self.confirm(code), "A COMMENT BY ANOTHER ACCOUNT CARRIES THIS CHAIN'S MARK")
        self.assertEqual(self.writes(), [])

    def test_a_delivery_comment_whose_mark_was_altered_is_not_joined_by_a_second_even_from_a_new_state_folder(self):
        self.posted()
        self.edit("edit-comment", self.comments()[0]["id"], "pull-8 -->=>pull-8  -->")
        other = os.path.join(self.dir, "other-state")
        os.makedirs(other)
        shutil.copy(self.fake_path, os.path.join(other, "fake-github.json"))
        out = self.refused(self.go("preview", state=other), "REFUSED: ANOTHER DELIVERY-CHAIN COMMENT BY THIS ACCOUNT IS ALREADY ON ISSUE #6")
        self.assertNotIn("Fingerprint", out)
        self.change(lambda fake: fake.state["comments"][-1].update(body=fake.state["comments"][-1]["body"].split("<!--")[0]))          # the mark taken off whole: the first line still tells
        shutil.copy(self.fake_path, os.path.join(other, "fake-github.json"))
        self.refused(self.go("preview", state=other), "REFUSED: ANOTHER DELIVERY-CHAIN COMMENT BY THIS ACCOUNT IS ALREADY ON ISSUE #6")

    def test_one_issue_does_not_get_a_second_delivery_comment_for_another_pull_request(self):
        self.posted()
        self.change(lambda fake: (fake.state["issues"][REPO]["9"].update(body="Also for #6."), fake.state["files"][fg.C9].update({fg.EVIDENCE: "made up"})))
        code, out = self.go("check", chain=os.path.join(FIX, "no-mention.json"))
        self.assertIn("THE CHAIN IS WHOLE", out)
        out = self.refused(self.go("preview", chain=os.path.join(FIX, "no-mention.json")), "REFUSED: ANOTHER DELIVERY-CHAIN COMMENT BY THIS ACCOUNT IS ALREADY ON ISSUE #6")
        self.assertIn("One issue carries one delivery comment from this tool", out)
        self.assertEqual(len(self.writes()), 1)

    def test_two_comments_of_this_account_with_the_mark_are_not_chosen_between(self):
        self.posted_code, _ = self.posted()
        self.edit("comment-mine", 6, self.comments()[0]["body"])
        self.refused(self.go("preview"), "REFUSED: 2 COMMENTS BY THIS ACCOUNT ON ISSUE #6 CARRY THIS CHAIN'S MARK")
        self.refused(self.confirm(self.posted_code), "THE DELIVERY COMMENT IS NOT AS THAT RUN LEFT IT")
        self.refused(self.go("check"), "2 COMMENTS BY THIS ACCOUNT CARRY THE MARK", 5)
        self.assertEqual(len(self.writes()), 1)

    def test_an_edited_delivery_comment_is_not_written_over_and_no_second_is_posted(self):
        self.posted()
        self.edit("edit-comment", self.comments()[0]["id"], "It refers to this issue.=>It refers to this issue. (edited by hand)")
        out = self.refused(self.go("preview"), "AND ITS TEXT IS NOT WHAT THE CHAIN GIVES NOW")
        self.assertIn("It is not written over, and no second one is posted", out)
        self.assertEqual(len(self.writes()), 1)

    def test_a_new_pull_request_that_refers_to_the_issue_makes_the_old_comment_out_of_date_and_is_not_papered_over(self):
        self.posted()
        self.edit("new-pull", 0, "A second try for #6.")
        self.refused(self.go("preview"), "AND ITS TEXT IS NOT WHAT THE CHAIN GIVES NOW")
        out = self.refused(self.go("check"), "are not counted): NO", 6)             # 6, not 5: every link still resolves, and the comment is out of date
        self.assertIn("#11: OPEN, NOT MERGED. NOT DELIVERY", out)
        self.assertIn("THE CHAIN IS WHOLE", out)
        self.assertEqual(len(re.findall(r"(?m)found in the comment: .*->  resolves$", out)), 5)
        self.assertIn("Lines that differ, counted without blank lines: 10. The comment has 11 lines, and the chain gives 11.", out)
        self.assertIn("all five cross-references are found and each resolves, BUT THE COMMENT IS NOT THE TEXT THE CHAIN GIVES NOW", out)
        self.assertEqual(len(self.writes()), 1)

    def test_a_deleted_delivery_comment_is_not_posted_again_without_a_person(self):
        self.posted()
        self.edit("delete-comment", self.comments()[0]["id"])
        out = self.refused(self.go("preview"), "REFUSED: THIS STATE FOLDER REMEMBERS POSTING THIS CHAIN'S COMMENT")
        self.assertIn("No second one is posted", out)
        self.assertEqual(len(self.writes()), 1)

    def test_a_record_of_the_chain_that_cannot_be_read_stops_the_tool(self):
        self.posted()
        folder = os.path.join(self.state, "keys")
        with open(os.path.join(folder, os.listdir(folder)[0]), "w", encoding="utf-8") as f:
            f.write("{not json")
        self.refused(self.go("preview"), "REFUSED: this state folder's record of the chain issue-6-pull-8 cannot be read")


class Saving(Base):
    def test_a_saved_log_leaves_the_owner_out_everywhere(self):
        log = os.path.join(self.dir, "preview.txt")
        code, out = self.go("preview", "--log", log)
        self.assertEqual(code, 0, out)
        self.assertIn("made-up-org", out)
        with open(log, encoding="utf-8") as f:
            saved = f.read()
        self.assertNotIn("made-up-org", saved)
        self.assertIn("https://github.com/[owner]/sandbox/actions/runs/5002", saved)
        self.assertIn("GET /repos/[owner]/sandbox/pulls/8/merge", saved)
        self.assertNotIn("600001", saved)
        self.assertNotIn("sha256 d4", saved)

    def test_no_saved_log_of_any_command_or_refusal_holds_the_owner(self):
        upper = self.chain(repository="Made-Up-ORG/Sandbox")
        code, _ = self.preview(chain=upper)
        runs = [("check", [], {"chain": upper}), ("preview", [], {"chain": upper}), ("confirm", ["--fingerprint", code, "--confirmed-by", WHO, "--result", os.path.join(self.dir, "r.md")], {"chain": upper}),
                ("confirm", ["--fingerprint", code, "--confirmed-by", WHO], {"chain": upper}), ("check", [], {"chain": upper}), ("preview", [], {"chain": upper, "allow": EMPTY}),
                ("check", [], {"chain": os.path.join(FIX, "closed-unmerged.json")}), ("preview", [], {"chain": os.path.join(FIX, "broken-run.json")})]
        for number, (command, extra, kw) in enumerate(runs):
            log = os.path.join(self.dir, "log-%d.txt" % number)
            self.go(command, "--log", log, *extra, **kw)
            with open(log, encoding="utf-8") as f:
                saved = f.read()
            self.assertNotIn("made-up-org", saved.lower(), (number, command))
            self.assertNotIn("600001", saved)
            self.assertNotIn("Made-up test run", saved)
        with open(os.path.join(self.dir, "r.md"), encoding="utf-8") as f:
            self.assertNotIn("made-up-org", f.read().lower())

    def test_a_log_is_not_saved_over_a_file_that_is_not_this_tools(self):
        log = os.path.join(self.dir, "notes.txt")
        with open(log, "w", encoding="utf-8") as f:
            f.write("my own notes\n")
        self.refused(self.go("check", "--log", log), "names a place this tool will not write")
        with open(log, encoding="utf-8") as f:
            self.assertEqual(f.read(), "my own notes\n")
        self.refused(self.go("check", "--log", os.path.join(SKILL, "x.txt")), "it is inside the tool's own folder")
        self.refused(self.go("check", "--log", os.path.join(self.dir, "x.md")), "its name does not end in .txt")
        self.assertEqual(self.fake().state["log"], [])

    def test_the_result_record_is_only_written_by_a_run_that_finished(self):
        code, _ = self.preview()
        result = os.path.join(self.dir, "result.md")
        self.change(lambda fake: fake.state["fail_writes"].append([1, "timeout"]))
        self.confirm(code, "--result", result)
        self.assertFalse(os.path.exists(result))


if __name__ == "__main__":
    unittest.main()
