"""Tests of state.py against the made-up GitHub in fake_github.py. No network: every run here uses --source fake, or
a stand-in for the connection. Every account, repository and issue is made up."""
import contextlib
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
import state as s  # noqa: E402

FIX = os.path.join(SKILL, "fixtures")
ALLOW = os.path.join(FIX, "fake-allowlist.json")
WHO = "the participant"
REPO = fg.SANDBOX
BASE = {"repository": REPO, "issue": 2, "action": "close", "reason": "not planned", "note": "Out of scope for the made-up release.", "duplicate_of": None}
REOPEN = dict(BASE, action="reopen", reason="closed in error", note="It was closed by a made-up mistake.")


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = os.path.realpath(tempfile.mkdtemp(prefix="gtq-cr-"))
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.fresh()
        self.audit = os.path.join(self.dir, "audit-log.md")
        real = s.pause
        s.pause = lambda: None
        self.addCleanup(setattr, s, "pause", real)

    def fresh(self):
        self.state = os.path.join(self.dir, "state")
        shutil.rmtree(self.state, ignore_errors=True)
        os.makedirs(self.state)
        self.fake_path = os.path.join(self.state, "fake-github.json")
        for name in ("audit-log.md",):
            if os.path.exists(os.path.join(self.dir, name)):
                os.remove(os.path.join(self.dir, name))

    def fake(self):
        return fg.FakeGitHub.open(self.fake_path)

    def tell(self, **knobs):
        fake = self.fake()
        for name, value in knobs.items():
            setattr(fake, name, value)
        fake.save(self.fake_path)

    def edit(self, *what):
        fake = self.fake()
        fake.edit(*what)
        fake.save(self.fake_path)

    def issue(self, number=2):
        return self.fake().issues[REPO][str(number)]

    def comments(self, number=2):
        return [c for c in self.fake().comments if (c["repo"], c["issue"]) == (REPO, number)]

    def writes(self):
        return [(row["method"], row["path"], row["body"]) for row in self.fake().writes]

    def request(self, data, name="request.json"):
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        return path

    def run_s(self, *argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            try:
                code = s.main(list(argv))
            except SystemExit as stop:
                code = stop.code
        return code, buf.getvalue()

    def preview(self, request, *more, allow=ALLOW):
        return self.run_s("preview", "--source", "fake", "--request", request, "--allowlist", allow, "--state", self.state, *more)

    def confirm(self, request, code, *more, who=WHO, allow=ALLOW, audit=True):
        argv = ["confirm", "--source", "fake", "--request", request, "--allowlist", allow, "--state", self.state]
        argv += ["--audit", self.audit] if audit else []
        argv += ["--fingerprint", code] if code is not None else []
        argv += ["--confirmed-by", who] if who is not None else []
        return self.run_s(*argv, *more)

    def previewed(self, request, *more):
        code, out = self.preview(request, *more)
        self.assertEqual(code, 0, out)
        return re.search(r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$", out).group(1)

    def done(self, data, name="request.json"):
        path = self.request(data, name)
        code = self.previewed(path)
        status, out = self.confirm(path, code)
        self.assertEqual(status, 0, out)
        return path, code, out

    def refused(self, result, words, wrote=0):
        code, out = result
        self.assertEqual(code, 1, out)
        self.assertIn("REFUSED: ", out)
        self.assertIn(words, out)
        self.assertIn("Nothing has been written.", out)
        self.assertEqual(len(self.writes()), wrote, out)
        return out

    def record(self, kind, code):
        with open(os.path.join(self.state, kind, code + ".json"), encoding="utf-8") as f:
            return json.load(f)

    def log(self):
        with open(self.audit, encoding="utf-8") as f:
            return f.read()


class AReasonIsRequired(Base):
    """Criteria 1 and 2."""

    def test_no_reason_and_a_reason_that_is_not_on_the_list(self):
        for reason in (None, ""):
            out = self.refused(self.preview(self.request(dict(BASE, reason=reason))), "NO REASON IS GIVEN. To close an issue, 'reason' must be one of: \"completed\", \"not planned\", \"duplicate\". A state is a claim")
        for reason in ("stale", "done", "Completed", "not_planned", "wontfix", " completed", 7, True, ["completed"]):
            self.refused(self.preview(self.request(dict(BASE, reason=reason))), "IS NOT ONE OF THE REASONS TO CLOSE AN ISSUE. They are: \"completed\", \"not planned\", \"duplicate\"")
        self.refused(self.preview(self.request(dict(BASE, reason="closed in error"))), "THE REASON \"closed in error\" IS NOT ONE OF THE REASONS TO CLOSE AN ISSUE. They are: \"completed\", \"not planned\", \"duplicate\". It is a reason to reopen one")
        self.refused(self.preview(self.request(dict(REOPEN, reason=None))), "NO REASON IS GIVEN. To reopen an issue, 'reason' must be one of: \"not fixed\", \"closed in error\", \"new information\"")
        self.refused(self.preview(self.request(dict(REOPEN, reason="completed"))), "IS NOT ONE OF THE REASONS TO REOPEN AN ISSUE. They are: \"not fixed\", \"closed in error\", \"new information\". It is a reason to close one")
        self.assertEqual(self.fake().log, [])          # refused before anything was asked of GitHub
        del out

    def test_each_reason_needs_what_it_needs(self):
        for reason in ("completed", "not planned"):
            for note in (None, ""):
                self.refused(self.preview(self.request(dict(BASE, reason=reason, note=note))), "THE REASON %s NEEDS A NOTE" % json.dumps(reason))
        for reason in ("not fixed", "closed in error", "new information"):
            self.refused(self.preview(self.request(dict(REOPEN, reason=reason, note=None))), "THE REASON %s NEEDS A NOTE" % json.dumps(reason))
        for note in ("too short", "x" * 501, "two\nlines of a note", " a space at the start", "ask @alice-made-up about it", "bell" + chr(7) + " in the note", "zero" + chr(0x200b) + "width in it", "a <!-- mark --> in it", 12345678901):
            self.refused(self.preview(self.request(dict(BASE, note=note))), "'note' is 10 to 500 characters on one line")
        for note in ("x" * 10, "x" * 500):
            self.assertEqual(self.preview(self.request(dict(BASE, note=note)))[0], 0)
        out = self.refused(self.preview(self.request(dict(BASE, note="The pass" + "word: hunter2222 was in it"))), "THE NOTE HOLDS SOMETHING SHAPED LIKE A SECRET")
        self.assertNotIn("hunter2222", out)

    def test_a_duplicate_names_the_other_issue(self):
        dup = dict(BASE, issue=1, reason="duplicate", note=None, duplicate_of=2)
        for other in (None, "2", 0, -1, 2.0, True, [2]):
            self.refused(self.preview(self.request(dict(dup, duplicate_of=other))), "A CLOSE AS A DUPLICATE NAMES THE OTHER ISSUE: 'duplicate_of' must be that issue's number")
        self.refused(self.preview(self.request(dict(dup, duplicate_of=1))), "A CLOSE AS A DUPLICATE NAMES ANOTHER ISSUE: 'duplicate_of' is this issue's own number")
        self.refused(self.preview(self.request(dict(BASE, duplicate_of=1))), "'duplicate_of' is for the reason \"duplicate\". For the reason \"not planned\" it is null")
        self.assertEqual(self.fake().log, [])
        self.refused(self.preview(self.request(dict(dup, duplicate_of=99))), "GitHub answered 404 for the issue it is said to duplicate, number 99")
        self.refused(self.preview(self.request(dict(dup, duplicate_of=6))), "THE DUPLICATE NAMED, NUMBER 6, IS A PULL REQUEST")
        self.refused(self.preview(self.request(dict(dup, duplicate_of=3))), "THE ISSUE NAMED AS THE ONE THIS DUPLICATES, NUMBER 3, IS CLOSED")
        code, out = self.preview(self.request(dup))
        self.assertEqual(code, 0, out)
        self.assertIn("  THE ISSUE IT DUPLICATES: number 2 (issue id 700002), which is open.", out)
        self.assertIn("       | Closed as a duplicate of #2.\n", out)
        self.assertIn("  ASKED   state: closed  reason at GitHub: \"duplicate\"", out)
        code, out = self.preview(self.request(dict(dup, note="The same made-up report, filed twice.")))
        self.assertIn("       | Closed as a duplicate of #2. The same made-up report, filed twice.\n", out)

    def test_a_request_is_one_issue_in_one_repository_and_nothing_else(self):
        self.refused(self.preview(os.path.join(FIX, "bulk.json")), "ONE REQUEST CHANGES ONE ISSUE")
        self.refused(self.preview(self.request(dict(BASE, issue=[1, 2]))), "ONE REQUEST CHANGES ONE ISSUE")
        self.refused(self.preview(self.request(dict(BASE, issues=[1, 2]))), "ONE REQUEST CHANGES ONE ISSUE")
        for change, words in ((dict(issue="2"), "'issue' is the issue's number"), (dict(issue=0), "'issue' is the issue's number"), (dict(issue=True), "'issue' is the issue's number"),
                              (dict(action="delete"), "'action' is \"close\" or \"reopen\""), (dict(action="CLOSE"), "'action' is"), (dict(repository="sandbox"), "'repository' is written owner/name"),
                              (dict(repository="made-up-org/sandbox/issues"), "'repository' is written owner/name"), (dict(labels=["x"]), "the request must have exactly"), (dict(state_reason="completed"), "the request must have exactly")):
            self.refused(self.preview(self.request(dict(BASE, **change))), words)
        partial = {k: v for k, v in BASE.items() if k != "note"}
        self.refused(self.preview(self.request(partial)), "the request must have exactly")
        twice = os.path.join(self.dir, "twice.json")
        with open(twice, "w", encoding="utf-8") as f:
            f.write('{"repository": "made-up-org/sandbox", "issue": 1, "issue": 2, "action": "close", "reason": "completed", "note": "A made-up note here.", "duplicate_of": null}')
        self.refused(self.preview(twice), "the file gives the name \"issue\" twice in one place")
        self.assertEqual(self.fake().log, [])

    def test_the_rules_command_prints_the_list_the_code_uses(self):
        code, out = self.run_s("rules")
        self.assertEqual(code, 0)
        for name, rule in list(s.CLOSE_REASONS.items()) + list(s.REOPEN_REASONS.items()):
            self.assertIn("  %-18s %s." % (json.dumps(name), rule["means"]), out)
            self.assertIn("Needs: %s." % rule["needs"], out)
        self.assertEqual(list(s.CLOSE_REASONS), ["completed", "not planned", "duplicate"])
        self.assertEqual(list(s.REOPEN_REASONS), ["not fixed", "closed in error", "new information"])
        self.assertEqual([row["github"] for row in s.CLOSE_REASONS.values()], ["completed", "not_planned", "duplicate"])
        self.assertEqual({row["github"] for row in s.REOPEN_REASONS.values()}, {"reopened"})


class ThePreview(Base):
    def test_it_shows_the_repository_the_exact_change_and_the_checks_and_writes_nothing(self):
        log = os.path.join(self.dir, "p.txt")
        code, out = self.preview(self.request(BASE), "--log", log)
        self.assertEqual(code, 0, out)
        for words in ("PREVIEW. Nothing has been written.", "Repository:   made-up-org/sandbox (repository id 600001, private). On the sandbox allowlist: yes.",
                      "Issue:        number 2 (issue id 700002).", "              | Made-up issue 2", "  NOW     state: open    reason at GitHub: none given", "  ASKED   state: closed  reason at GitHub: \"not_planned\"",
                      "THE REASON GIVEN: \"not planned\". That means: it will not be done. It needs: a note saying why.", "  The note, from the request: \"Out of scope for the made-up release.\"",
                      "  1. A NEW COMMENT on the issue", "       | Closed as not planned. Out of scope for the made-up release.\n", "  2. THE ISSUE'S STATE: closed, with the reason \"not_planned\".",
                      "Permission check, asked of GitHub: this account's rights in the repository: pull, push, triage. It opened this issue: yes.",
                      "  Is the issue already in the state asked for: no.", "  Is the comment of this request already on it: no.", "  Finished writes of this same request file in this state folder's records: 0.",
                      "Linked pull requests, from GitHub's history of the issue: 0 pull requests refer to it. Links made by hand and not undone: 0.",
                      "Where GitHub cannot check: its request to change an issue has no 'only if it is still open' condition.",
                      "Requests sent to GitHub: 12. Every one was a GET, which reads and cannot change anything.", "(15 minutes after it was made)"):
            self.assertIn(words, out)
        before, after = re.findall(r"Snapshot of the repository, as GitHub returned it, (?:before|after) the preview: +([0-9a-f]{16})", out)
        self.assertEqual(before, after)
        fake = self.fake()
        self.assertEqual(fake.writes, [])
        self.assertEqual({row[0] for row in fake.log}, {"GET"})
        self.assertEqual((fake.issues, fake.comments, fake.events), (fg.FakeGitHub().issues, fg.FakeGitHub().comments, fg.FakeGitHub().events))
        with open(log, encoding="utf-8") as f:
            text = f.read()
        for private in ("made-up-org", "Made-up issue 2", "maker-made-up", "sha256 f", "sha256 c", "600001", "close-reopen request", "code "):
            self.assertNotIn(private, text)
        for words in ("Repository:   [owner]/sandbox (its id at GitHub is shown on screen and not saved; private).", "  GET /repos/[owner]/sandbox/issues/2/timeline", "              | [other people's text, shown on screen and not saved: 15 characters]",
                      "sha256 [shown on screen and not saved: the file holds the owner's name]"):
            self.assertIn(words, text)

    def test_nothing_to_change_and_a_conflicting_change(self):
        code, out = self.preview(self.request(dict(BASE, issue=4)))
        self.assertEqual(code, 0, out)
        self.assertTrue(out.startswith("NOTHING TO CHANGE. Nothing has been written."))
        self.assertIn("THE ISSUE IS ALREADY CLOSED, WITH THAT REASON. Nothing is offered, and nothing would be sent.", out)
        self.assertNotIn("Fingerprint of this preview", out)
        self.refused(self.preview(self.request(dict(BASE, issue=3))), "A CONFLICTING CHANGE: issue 3 is already closed, and GitHub gives its reason as \"completed\". The request would close it as \"not_planned\"")
        self.refused(self.preview(self.request(dict(BASE, issue=11, reason="completed"))), "A CONFLICTING CHANGE: issue 11 is already closed, and GitHub gives its reason as \"duplicate\"")
        self.refused(self.preview(self.request(REOPEN)), "ISSUE 2 IS ALREADY OPEN. There is nothing to reopen")
        self.refused(self.preview(self.request(dict(REOPEN, issue=4, reason="not fixed", note="It still happens in the made-up build."))), "THE REASON \"not fixed\" IS FOR AN ISSUE THAT WAS CLOSED AS COMPLETED. GitHub gives this one's reason as \"not_planned\"")
        self.assertEqual(self.preview(self.request(dict(REOPEN, issue=3, reason="not fixed", note="It still happens in the made-up build.")))[0], 0)

    def test_a_pull_request_is_not_closed(self):
        self.refused(self.preview(self.request(dict(BASE, issue=6))), "NUMBER 6 IS A PULL REQUEST, NOT AN ISSUE")
        self.refused(self.preview(self.request(dict(BASE, issue=99))), "GitHub answered 404 for issue 99")

    def test_an_issue_with_a_linked_pull_request_is_not_closed(self):
        self.refused(self.preview(os.path.join(FIX, "linked-pull.json")), "ISSUE 5 HAS A PULL REQUEST LINKED TO IT, so it is not closed by this workflow: open pull request #6 of this repository says that it closes this issue")
        self.refused(self.preview(self.request(dict(BASE, issue=10))), "ISSUE 10 HAS A PULL REQUEST LINKED TO IT, so it is not closed by this workflow: GitHub's history shows 1 link made by hand and not undone")
        code, out = self.preview(self.request(dict(BASE, issue=7)))          # a closed pull request that says it closes it, and an open one that only mentions it
        self.assertEqual(code, 0, out)
        self.assertIn("2 pull requests refer to it: #8 (closed, with a closing word), #9 (open, no closing word). Links made by hand and not undone: 0.", out)
        self.edit("unlink", 10)
        self.assertEqual(self.preview(self.request(dict(BASE, issue=10)))[0], 0)
        self.edit("close-pull", 6)
        self.assertEqual(self.preview(os.path.join(FIX, "linked-pull.json"))[0], 0)
        for text, linked in (("closes #2", True), ("Resolved #2.", True), ("fix: #2", True), ("Fixes made-up-org/sandbox#2", True), ("fixes #20", False), ("prefixes #2", False), ("closes #12 and mentions #2", False), ("See #2", False)):
            self.fresh()
            self.tell()
            self.edit("open-pull", 2, text)
            code, out = self.preview(self.request(BASE))
            self.assertEqual(code, 1 if linked else 0, (text, out))
        self.fresh()
        self.tell()
        self.edit("open-pull", 4, "Fixes #4")          # it does not stand in the way of a reopen
        self.assertEqual(self.preview(self.request(dict(REOPEN, issue=4)))[0], 0)

    def test_the_account_must_be_allowed(self):
        self.tell(rights=["pull"])
        self.assertEqual(self.preview(self.request(BASE))[0], 0)          # it opened issue 2
        self.refused(self.preview(self.request(dict(BASE, issue=1, note="Out of scope for the made-up release."))), "this account may not close this issue: it has no right to write in the repository (its rights there: pull) and did not open the issue")
        self.tell(rights=["pull", "triage"])
        self.assertEqual(self.preview(self.request(dict(BASE, issue=1)))[0], 0)
        self.tell(rights=["pull"])
        self.edit("lock", 2)
        self.refused(self.preview(self.request(BASE)), "the issue's conversation is locked, and this account may not comment on it")
        fake = self.fake()
        fake.repos[REPO]["archived"] = True
        fake.save(self.fake_path)
        self.refused(self.preview(self.request(BASE)), "the repository is archived or disabled")

    def test_a_repository_that_changes_while_the_preview_is_made_is_refused(self):
        self.tell(on_read=[[2, ["comment", 1, "A made-up comment on another issue"]]])
        self.refused(self.preview(self.request(BASE)), "the repository changed at GitHub while the preview was being made")
        self.tell(on_read=[[2, ["close", 12, "completed"]]])
        self.refused(self.preview(self.request(BASE)), "the repository changed at GitHub while the preview was being made")


class OnlyTheSandbox(Base):
    def test_a_repository_that_is_not_on_the_allowlist(self):
        self.refused(self.preview(os.path.join(FIX, "other-repository.json")), "the repository [owner]/team is not on the sandbox allowlist (fake-allowlist.json). This workflow writes only to a repository listed there")
        self.assertEqual(self.fake().log, [])          # refused before GitHub was asked anything
        self.refused(self.preview(self.request(BASE), allow=os.path.join(FIX, "empty-allowlist.json")), "is not on the sandbox allowlist (empty-allowlist.json)")
        for wrong in ({"repositories": [REPO]}, [REPO], {"sandbox_repositories": REPO}, {"sandbox_repositories": ["sandbox"]}):
            self.refused(self.preview(self.request(BASE), allow=self.request(wrong, "allow.json")), "the sandbox allowlist must hold a list of repositories named sandbox_repositories")
        self.assertEqual(self.preview(self.request(dict(BASE, repository="Made-Up-Org/Sandbox")))[0], 0)          # GitHub's names ignore capitals

    def test_the_two_writes_and_no_other(self):
        issue = "/repos/%s/issues/2" % REPO
        good = [("POST", issue + "/comments", {"body": "Closed as not planned. A note."}), ("PATCH", issue, {"state": "closed", "state_reason": "completed"}), ("PATCH", issue, {"state": "closed", "state_reason": "not_planned"}),
                ("PATCH", issue, {"state": "closed", "state_reason": "duplicate"}), ("PATCH", issue, {"state": "open", "state_reason": "reopened"})]
        bad = [("PATCH", issue, {"state": "closed"}), ("PATCH", issue, {"state": "closed", "state_reason": None}), ("PATCH", issue, {"state": "closed", "state_reason": "reopened"}), ("PATCH", issue, {"state": "open", "state_reason": "completed"}),
               ("PATCH", issue, {"state": "closed", "state_reason": "completed", "title": "x"}), ("PATCH", issue, {"title": "x"}), ("PATCH", issue, {"state": "closed", "state_reason": "completed", "labels": []}),
               ("PATCH", issue + "/comments/1", {"body": "x"}), ("PATCH", "/repos/%s" % REPO, {"archived": True}), ("POST", issue, {"body": "x"}), ("POST", "/repos/%s/issues" % REPO, {"title": "x"}),
               ("POST", issue + "/comments", {"body": ""}), ("POST", issue + "/comments", {"body": "x", "extra": 1}), ("POST", issue + "/labels", {"labels": ["x"]}), ("POST", issue + "/comments", {"body": "x" * 800}),
               ("DELETE", issue, {}), ("DELETE", issue + "/comments/1", {}), ("PUT", issue + "/lock", {}), ("PATCH", issue, None), ("GET", issue, {})]
        for row in good:
            self.assertTrue(s.write_shape(*row), row)
        for row in bad:
            self.assertFalse(s.write_shape(*row), row)
        sent = []
        conn = s.Connection(None, lambda *row: sent.append(row) or (200, {}, {}))
        for row in bad:
            if row[0] != "GET":
                with self.assertRaises(s.Refused):
                    conn.write(*row)
        self.assertEqual(sent, [])
        with self.assertRaises(s.Refused) as no:
            s.Connection(None, None).write(*good[0])
        self.assertIn("this command has no way to write", str(no.exception))

    def test_preview_is_given_no_way_to_write(self):
        seen, real = {}, s.Connection

        def spy(get, write):
            seen["write"] = write
            return real(get, write)
        s.Connection = spy
        self.addCleanup(setattr, s, "Connection", real)
        self.preview(self.request(BASE))
        self.assertIsNone(seen["write"])
        self.confirm(self.request(BASE), "0" * 12)
        self.assertIsNotNone(seen["write"])


class TheConfirmation(Base):
    def test_an_approved_close_and_an_approved_reopen(self):
        result = os.path.join(self.dir, "r.md")
        path = self.request(BASE)
        code = self.previewed(path)
        status, out = self.confirm(path, code, "--result", result)
        self.assertEqual(status, 0, out)
        text = "Closed as not planned. Out of scope for the made-up release.\n\n<!-- close-reopen request %s -->" % s.sha_of(s.canonical([REPO, 2, "close", "not planned", BASE["note"], None]))[:16]
        self.assertEqual(self.writes(), [("POST", "/repos/%s/issues/2/comments" % REPO, {"body": text}), ("PATCH", "/repos/%s/issues/2" % REPO, {"state": "closed", "state_reason": "not_planned"})])
        self.assertEqual((self.issue()["state"], self.issue()["state_reason"]), ("closed", "not_planned"))
        mine = self.comments()
        self.assertEqual([(c["user"], c["body"]) for c in mine], [(fg.ME, text)])
        for words in ("CONFIRMATION for preview %s, given by: %s (the name given with the confirmation)." % (code, WHO), "  the audit log IS NOT THERE YET, and its folder can be written in. This run starts it.",
                      "  read once more, just before the first write: the issue is still open, with the same reason and title: ok", "The writes below are made by this same run of the command.",
                      "Write 1 of 2 (the comment): GitHub answered 201.", "Write 2 of 2 (the state): GitHub answered 200.", "  the issue's state is closed, and closed was asked: yes",
                      "  the reason GitHub gives is \"not_planned\", and \"not_planned\" was asked: yes", "  the comment of this request is on the issue once: comment id %d: yes" % mine[0]["id"],
                      "  GitHub's history of the issue has one new change of state, of the kind asked, by this account: event id ", "AUDIT LOG: entry 1 was added to audit-log.md.",
                      "ALL DONE: the issue is closed, with the reason \"not_planned\", the comment says why, the audit log has entry 1, and the issue reads back as asked."):
            self.assertIn(words, out)
        self.assertNotIn(": NO", out)
        with open(result, encoding="utf-8") as f:
            saved = f.read()
        event = [e for e in self.fake().events if e["issue"] == 2][-1]["id"]
        for words in ("# Result record: one GitHub issue closed or reopened\n\n- Repository: [owner]/sandbox (its id at GitHub is not saved: for a public repository it would lead to the owner's name)\n- Issue: number 2 (issue id 700002)\n", "- Action: close. Reason: \"not planned\"",
                      "- Status: written", "- Identifier of what was created: comment id %d, the comment that says the reason" % mine[0]["id"], "- Identifier of what was changed: GitHub's event id %d" % event,
                      "- The read-back value: state closed, with the reason \"not_planned\"", "- Confirmed by: %s, at " % WHO, "- Account: [the token's account], read from GitHub with the token", "- Audit log: entry 1"):
            self.assertIn(words, saved)
        self.assertNotIn("made-up-org", saved)
        self.assertEqual(self.record("previews", code)["state"], "written")
        reopen = self.request(REOPEN, "reopen.json")
        code2 = self.previewed(reopen)
        status, out = self.confirm(reopen, code2)
        self.assertEqual(status, 0, out)
        self.assertEqual((self.issue()["state"], self.issue()["state_reason"]), ("open", "reopened"))
        self.assertEqual(self.writes()[2][2]["body"].split("\n")[0], "Reopened: it was closed in error. It was closed by a made-up mistake.")
        self.assertEqual(self.writes()[3], ("PATCH", "/repos/%s/issues/2" % REPO, {"state": "open", "state_reason": "reopened"}))
        self.assertIn("ALL DONE: the issue is open, with the reason \"reopened\", the comment says why, the audit log has entry 2", out)
        log = self.log()
        self.assertNotIn("made-up-org", log)
        self.assertNotIn("maker-made-up", log)
        for words in ("## Entry 1\n\n- time: ", "- repository: [owner]/sandbox\n- issue: 2\n- action: close\n- reason: not planned\n- note: \"Out of scope for the made-up release.\"\n- duplicate of: none\n- outcome: written\n- state read back: closed\n- reason read back: \"not_planned\"\n- comment id: %d\n- event id: %d\n" % (mine[0]["id"], event),
                      "- actor: [the token's account], read from GitHub with the token (GET /user). The account's name and id are not saved\n- confirmed by: the participant\n- preview fingerprint: %s\n- previous entry: none\n- entry checksum: " % code,
                      "## Entry 2\n", "- action: reopen\n- reason: closed in error\n", "- state read back: open\n- reason read back: \"reopened\"\n"):
            self.assertIn(words, log)
        first = re.findall(r"- entry checksum: ([0-9a-f]{64})", log)
        self.assertEqual(len(first), 2)
        self.assertIn("- previous entry: %s\n" % first[0], log)

    def test_the_other_two_reasons_to_close(self):
        path, code, out = self.done(dict(BASE, issue=1, reason="completed", note="Done in the made-up change of last week."))
        self.assertEqual(self.writes()[-1][2], {"state": "closed", "state_reason": "completed"})
        self.assertEqual(self.writes()[-2][2]["body"].split("\n")[0], "Closed as completed. Done in the made-up change of last week.")
        self.fresh()
        path, code, out = self.done(dict(BASE, issue=1, reason="duplicate", note=None, duplicate_of=2))
        self.assertEqual(self.writes()[-1][2], {"state": "closed", "state_reason": "duplicate"})
        self.assertEqual(self.writes()[-2][2]["body"].split("\n")[0], "Closed as a duplicate of #2.")
        self.assertIn("- reason: duplicate\n- note: none\n- duplicate of: #2\n", self.log())
        self.fresh()
        self.tell(no_duplicate=True)          # a GitHub that does not know the reason: the comment is posted and the close is refused
        path = self.request(dict(BASE, issue=1, reason="duplicate", note=None, duplicate_of=2))
        status, out = self.confirm(path, self.previewed(path))
        self.assertEqual(status, 2, out)
        self.assertIn("Write 2 of 2 (the state): GitHub answered 422.", out)
        self.assertIn("A COMMENT ON THE ISSUE SAYS IT WAS CLOSED, AND IT WAS NOT.", out)
        self.assertEqual(self.issue(1)["state"], "open")

    def test_the_four_refusals_with_nothing_written(self):
        path = self.request(BASE)
        code = self.previewed(path)
        self.refused(self.confirm(path, None), "no confirmation was given. A confirmation names the fingerprint of the preview it approves, and there is no way to write without one")
        self.refused(self.confirm(path, code, who=None), "no confirmation was given. A confirmation gives the name of the person confirming")
        self.refused(self.confirm(path, code, who="someone@example.com"), "the confirming person's name must be short plain text")
        for bad in ("abc", "g" * 12, code + "0"):
            self.refused(self.confirm(path, bad), "a fingerprint is 12 characters")
        self.refused(self.confirm(path, "0" * 12), "there is no preview with the fingerprint 000000000000")
        asked = len(self.fake().log)
        changed = self.request(dict(BASE, reason="completed", note="Done in the made-up change of last week."))
        self.refused(self.confirm(changed, code), "the change is not the one that was previewed: the request is not the file the preview showed")
        self.assertEqual(len(self.fake().log), asked)
        self.refused(self.confirm(self.request(BASE, "other.json"), code), "the preview %s was made for another request file" % code)
        self.request(BASE)
        self.refused(self.confirm(path, code, "--pretend-minutes-later", "16"), "this preview is too old. It was made 16 minutes ago and the limit is 15")
        self.refused(self.confirm(path, code, allow=os.path.join(FIX, "empty-allowlist.json")), "is not on the sandbox allowlist (empty-allowlist.json)")
        same = self.request({"sandbox_repositories": [REPO, fg.TEAM]}, "allow.json")
        self.refused(self.confirm(path, code, allow=same), "the change is not the one that was previewed: the allowlist file is not the one the preview used")
        self.refused(self.confirm(path, code, audit=False), "no audit log was named")
        self.assertEqual(self.issue()["state"], "open")
        self.assertEqual(self.comments(), [])
        self.assertFalse(os.path.exists(self.audit))
        status, out = self.confirm(path, code, "--pretend-minutes-later", "15")
        self.assertEqual(status, 0, out)

    def test_an_altered_preview_a_claim_and_three_changes_in_ten_minutes(self):
        path = self.request(BASE)
        code = self.previewed(path)
        file = os.path.join(self.state, "previews", code + ".json")
        good = self.record("previews", code)
        for change, words in ((lambda d: d["proposal"]["wanted"].update(reason="completed"), "has been altered since it was made"), (lambda d: d.update(made_at="2026-01-01 00:00:00 UTC"), "has been altered"),
                              (lambda d: d.update(state="used up"), "has been used (recorded as 'used up')"), (lambda d: d.pop("state"), "cannot be read")):
            data = json.loads(json.dumps(good))
            change(data)
            with open(file, "w", encoding="utf-8") as f:
                json.dump(data, f)
            self.refused(self.confirm(path, code), words)
        with open(file, "w", encoding="utf-8") as f:
            json.dump(good, f)
        os.makedirs(os.path.join(self.state, "claims"), exist_ok=True)
        with open(os.path.join(self.state, "claims", "request"), "w", encoding="ascii") as f:
            f.write("%s|someone-else" % s.stamp(s.now_utc()))
        self.refused(self.confirm(path, code), "another run is confirming this request at this moment")
        os.remove(os.path.join(self.state, "claims", "request"))
        self.assertEqual(self.confirm(path, code)[0], 0)
        self.done(REOPEN, "b.json")
        self.done(dict(BASE, note="Out of scope, for the second made-up time."), "c.json")
        last = self.request(dict(REOPEN, note="Reopened once more, by made-up mistake."), "d.json")
        code = self.previewed(last)
        self.refused(self.confirm(last, code), "THIS WOULD BE CHANGE NUMBER 4 CONFIRMED FROM THIS STATE FOLDER IN 10 MINUTES, and the limit is 3. A bulk close is a decision for a person, not a loop", wrote=6)


class TheIssueMoved(Base):
    def stale(self, data, edit, words):
        self.fresh()
        path = self.request(data)
        code = self.previewed(path)
        self.edit(*edit)
        out = self.refused(self.confirm(path, code), words)
        self.assertTrue("the change is not the one that was previewed" in out or "can no longer be made as previewed" in out, out)
        self.assertEqual(self.record("previews", code)["state"], "open")
        self.assertFalse(os.path.exists(self.audit))
        return out

    def test_what_changed_at_github_since_the_preview_stops_the_change(self):
        self.stale(BASE, ("close", 2, "not_planned"), "THE ISSUE'S STATE HAS CHANGED AT GITHUB SINCE THE PREVIEW: the preview saw it open with the reason none given, and it is now closed with the reason \"not_planned\"")
        self.stale(BASE, ("close", 2, "completed"), "can no longer be made as previewed: A CONFLICTING CHANGE: issue 2 is already closed, and GitHub gives its reason as \"completed\"")
        self.stale(BASE, ("comment", 2, "Please do not close this, it still happens."), "THE ISSUE'S COMMENTS HAVE CHANGED SINCE THE PREVIEW: it had 0 then and has 1 now, or one was edited. Somebody may have said why it should not be closed. Read them")
        self.stale(BASE, ("title", 2, "Made-up issue 2, renamed"), "THE ISSUE'S TITLE HAS CHANGED SINCE THE PREVIEW")
        self.stale(BASE, ("open-pull", 2, "Fixes #2"), "can no longer be made as previewed: ISSUE 2 HAS A PULL REQUEST LINKED TO IT")
        self.stale(BASE, ("link", 2), "ISSUE 2 HAS A PULL REQUEST LINKED TO IT")
        self.stale(dict(BASE, issue=1, reason="duplicate", note=None, duplicate_of=2), ("close", 2, "completed"), "THE ISSUE NAMED AS THE ONE THIS DUPLICATES, NUMBER 2, IS CLOSED")
        self.stale(dict(REOPEN, issue=4), ("reopen", 4), "ISSUE 4 IS ALREADY OPEN")
        self.fresh()
        path = self.request(BASE)
        code = self.previewed(path)
        self.edit("close", 2, "not_planned")
        self.edit("reopen", 2)          # closed and reopened since: the state is the same, and the history is not
        self.refused(self.confirm(path, code), "the issue's history at GitHub is not what the preview saw")
        self.fresh()
        code = self.previewed(path)
        self.edit("comment", 1, "A made-up comment on another issue")          # another issue's comment does not stop it
        self.assertEqual(self.confirm(path, code)[0], 0)

    def test_a_change_after_the_runs_checks_is_caught_by_a_later_read(self):
        path = self.request(BASE)
        code = self.previewed(path)
        self.tell(on_read=[[1, ["close", 2, "completed"]]])          # after the run's first read of the issue, the issue's own list no longer agrees
        self.refused(self.confirm(path, code), "GITHUB'S ANSWERS DO NOT AGREE: it gives issue 2 as open, and the last change in the issue's own history is \"closed\"")
        self.fresh()
        code = self.previewed(path)
        self.tell(on_read=[[2, ["title", 2, "Renamed at the last moment"]]])          # after the last read before the first write, so the read between the two writes sees it
        status, out = self.confirm(path, code)
        self.assertEqual(status, 2, out)
        self.assertIn("Write 2 of 2 (the state): NOT SENT. Read just before it, the issue was no longer as the preview found it.", out)
        self.assertIn("A COMMENT ON THE ISSUE SAYS IT WAS CLOSED, AND IT WAS NOT.", out)
        self.assertEqual(self.issue()["state"], "open")
        self.assertEqual(len(self.writes()), 1)
        self.assertIn("- outcome: stopped at write 2 of 2\n- state read back: open\n", self.log())


class WritesThatGoWrong(Base):
    def go(self, fail, data=BASE, lag=0, **knobs):
        self.fresh()
        path = self.request(data)
        code = self.previewed(path)
        self.tell(fail_writes=fail, lag=lag, **knobs)
        status, out = self.confirm(path, code, "--result", os.path.join(self.dir, "r.md"))
        return path, code, status, out

    def test_github_refuses_the_comment(self):
        for answer in (403, 404, 422):
            path, code, status, out = self.go([[1, answer]])
            self.assertEqual(status, 1, out)
            self.assertIn("Write 1 of 2 (the comment): GitHub answered %d. Nothing more is sent." % answer, out)
            self.assertIn("REFUSED: GitHub answered %d to the first write, the comment. Read back once afterwards, no comment of this request is on the issue and its state is as it was" % answer, out)
            self.assertEqual(len(self.writes()), 1)
            self.assertEqual(self.record("written", code)["status"], "GitHub refused it (%d) and nothing was written" % answer)
            self.assertFalse(os.path.exists(self.audit))          # no write was made, so there is nothing to record
            self.assertFalse(os.path.exists(os.path.join(self.dir, "r.md")))

    def test_the_comment_is_posted_and_the_state_is_refused_and_a_rerun_does_not_post_it_twice(self):
        path, code, status, out = self.go([[2, 422]])
        self.assertEqual(status, 2, out)
        comment = self.comments()[0]["id"]
        self.assertIn("A PERSON NEEDS TO LOOK: the run stopped at write 2 of 2 (GitHub answered 422). Read back afterwards: THE COMMENT OF THIS REQUEST IS ON THE ISSUE (comment id %d); THE ISSUE IS OPEN, with the reason none given, which is NOT what was asked. "
                      "A COMMENT ON THE ISSUE SAYS IT WAS CLOSED, AND IT WAS NOT. Preview the same request again" % comment, out)
        self.assertIn("- outcome: stopped at write 2 of 2\n- state read back: open\n- reason read back: none given\n- comment id: %d\n- event id: none\n" % comment, self.log())
        self.refused(self.confirm(path, code), "the preview %s has been used (recorded as 'stopped part way')" % code, wrote=2)
        status, out = self.preview(path)
        self.assertEqual(status, 0, out)
        self.assertIn("  1. NO COMMENT: the comment of this request is already on the issue (comment id %d), posted since the issue last changed state. It is not posted again." % comment, out)
        self.assertIn("  Is the comment of this request already on it: YES, comment id %d." % comment, out)
        code2 = re.search(r"Fingerprint of this preview: ([0-9a-f]{12})", out).group(1)
        status, out = self.confirm(path, code2)
        self.assertEqual(status, 0, out)
        self.assertIn("Write 1 of 2 (the comment): NOT SENT. The comment of this request is already on the issue, comment id %d." % comment, out)
        self.assertEqual([w[0] for w in self.writes()], ["POST", "PATCH", "PATCH"])
        self.assertEqual(len(self.comments()), 1)
        self.assertEqual(self.issue()["state"], "closed")
        self.assertIn("(it was already on the issue, and was not posted again)", out)
        self.assertEqual(len(re.findall(r"(?m)^## Entry ", self.log())), 2)

    def test_the_same_request_after_the_issue_was_reopened_posts_a_new_comment(self):
        path, code, out = self.done(BASE)
        self.done(REOPEN, "reopen.json")
        code2 = self.previewed(path)          # the first close's comment is from before the issue last changed state, so it is not taken for this one's
        status, out = self.confirm(path, code2)
        self.assertEqual(status, 0, out)
        self.assertEqual(len([c for c in self.comments() if c["body"].startswith("Closed as not planned.")]), 2)

    def test_no_answer(self):
        path, code, status, out = self.go([[1, "timeout"]])
        self.assertEqual(status, 2, out)
        self.assertIn("Write 1 of 2 (the comment): sent, and NO ANSWER came back (TimeoutError). It was not sent again, and nothing more is sent.", out)
        self.assertIn("THE COMMENT OF THIS REQUEST IS NOT ON THE ISSUE; THE ISSUE IS OPEN", out)
        self.assertEqual(len(self.writes()), 1)
        path, code, status, out = self.go([[1, "applied-timeout"]])
        self.assertEqual(status, 2, out)
        self.assertIn("THE COMMENT OF THIS REQUEST IS ON THE ISSUE (comment id ", out)
        self.assertEqual(len(self.writes()), 1)
        path, code, status, out = self.go([[2, "timeout"]])
        self.assertEqual(status, 2, out)
        self.assertIn("the run stopped at write 2 of 2 (no answer came)", out)
        path, code, status, out = self.go([[2, "applied-timeout"]])
        self.assertEqual(status, 2, out)
        self.assertIn("THE ISSUE IS CLOSED, with the reason \"not_planned\", which is what was asked", out)
        self.assertIn("- outcome: stopped at write 2 of 2\n- state read back: closed\n", self.log())

    def test_an_answer_that_is_neither_yes_nor_a_plain_no(self):
        for fail in ([[1, 500]], [[2, 500]], [[2, "applied-500"]], [[1, 429]]):
            path, code, status, out = self.go(fail)
            self.assertEqual(status, 2, (fail, out))
            self.assertNotIn("ALL DONE", out)
            self.assertTrue(os.path.exists(self.audit), fail)

    def test_a_read_that_lags_and_a_change_that_leaves_no_event(self):
        path, code, status, out = self.go([], lag=2)
        self.assertEqual(status, 0, out)
        self.assertEqual(len(self.writes()), 2)
        path, code, status, out = self.go([], no_event=True)
        self.assertEqual(status, 2, out)
        self.assertIn("GitHub's history of the issue has one new change of state, of the kind asked, by this account: new changes 0, of which this account's 0: NO", out)
        self.assertIn("- event id: none\n", self.log())

    def test_someone_else_changes_the_issue_at_the_moment_of_the_write(self):
        path = self.request(BASE)
        code = self.previewed(path)
        self.tell(on_write=["comment", 2, "A made-up comment at that very moment"])
        status, out = self.confirm(path, code)
        self.assertEqual(status, 2, out)
        self.assertIn("Write 2 of 2 (the state): NOT SENT. Read just before it, the issue had 1 new comment that the preview did not show.", out)
        self.assertIn("A COMMENT ON THE ISSUE SAYS IT WAS CLOSED, AND IT WAS NOT.", out)
        self.assertEqual(self.issue()["state"], "open")
        self.assertEqual([w[0] for w in self.writes()], ["POST"])

    def test_an_audit_log_that_cannot_be_trusted_stops_the_change(self):
        path = self.request(BASE)
        code = self.previewed(path)
        with open(self.audit, "w", encoding="utf-8") as f:
            f.write("My own notes.\n")
        self.refused(self.confirm(path, code), "THE AUDIT LOG CANNOT BE ADDED TO: the file is not an audit log this tool wrote")
        os.remove(self.audit)
        self.assertEqual(self.confirm(path, code)[0], 0)
        good = self.log()
        reopen = self.request(REOPEN, "reopen.json")
        code = self.previewed(reopen)
        for change, words in ((lambda t: t.replace("- reason: not planned", "- reason: completed"), "entry 1 has been changed since it was written"), (lambda t: t.replace("- issue: 2", "- issue: 3"), "entry 1 has been changed"),
                              (lambda t: t + "\n## Entry 2\n\n- time: now\n", "entry 2 is not laid out as an entry is"), (lambda t: t.replace("## Entry 1", "## Entry 7"), "entry 1 is not laid out as an entry is, or the entries are not numbered in order")):
            with open(self.audit, "w", encoding="utf-8") as f:
                f.write(change(good))
            self.refused(self.confirm(reopen, code), "THE AUDIT LOG CANNOT BE ADDED TO: " + words, wrote=2)
            status, out = self.run_s("audit", "--audit", self.audit)
            self.assertEqual(status, 1)
            self.assertIn("RESULT: THE AUDIT LOG IS NOT AS IT WAS WRITTEN.", out)
        with open(self.audit, "w", encoding="utf-8") as f:
            f.write(good)
        self.assertEqual(self.confirm(reopen, code)[0], 0)
        both = self.log()
        status, out = self.run_s("audit", "--audit", self.audit)
        self.assertEqual(status, 0, out)
        self.assertIn("Entries: 2.", out)
        self.assertIn("RESULT: each entry is as it was written, and each follows the one before it.", out)
        first, second = both.split("## Entry 2")
        with open(self.audit, "w", encoding="utf-8") as f:          # the first entry taken out, and the second put in its place
            f.write(first.split("## Entry 1")[0] + "## Entry 1" + second)
        status, out = self.run_s("audit", "--audit", self.audit)
        self.assertEqual(status, 1)
        self.assertIn("entry 1 does not follow the entry before it", out)

    def test_an_audit_entry_that_cannot_be_written_after_the_change_is_said(self):
        path = self.request(BASE)
        code = self.previewed(path)
        real = s.append_audit
        s.append_audit = lambda path, values: (_ for _ in ()).throw(OSError("made up"))
        self.addCleanup(setattr, s, "append_audit", real)
        status, out = self.confirm(path, code)
        self.assertEqual(status, 2, out)
        self.assertIn("A PERSON NEEDS TO LOOK: the issue was changed and reads back as asked, and THE AUDIT LOG ENTRY COULD NOT BE WRITTEN.", out)
        self.assertIn("Audit log: NO ENTRY WAS WRITTEN", out)


class RunningItAgain(Base):
    def test_the_same_fingerprint_and_the_same_request_again(self):
        path, code, out = self.done(BASE)
        first = self.writes()
        status, out = self.confirm(path, code)
        self.assertEqual(status, 0, out)
        self.assertTrue(out.startswith("ALREADY WRITTEN. Nothing is sent by this run."))
        self.assertIn("Read from GitHub now: the issue is closed, with the reason \"not_planned\". Written then: closed, with the reason \"not_planned\". Still so: yes", out)
        self.assertIn("NOTHING WAS SENT: no duplicate, repeated or conflicting change was made. The issue still has that state.", out)
        self.assertIn("Requests sent to GitHub: 1. Every one was a GET", out)
        status, out = self.preview(path)
        self.assertEqual(status, 0, out)
        self.assertTrue(out.startswith("NOTHING TO CHANGE. Nothing has been written."))
        self.assertIn("  Finished writes of this same request file in this state folder's records: 1.", out)
        self.assertEqual(self.writes(), first)
        self.assertEqual(len(re.findall(r"(?m)^## Entry ", self.log())), 1)
        self.edit("reopen", 2)
        status, out = self.confirm(path, code)
        self.assertEqual(status, 1, out)
        self.assertIn("Still so: NO. It has been changed since, by someone else or by hand. This tool does not change it back", out)
        self.assertEqual(self.writes(), first)
        os.remove(os.path.join(self.state, "written", code + ".json"))
        self.refused(self.confirm(path, code), "is marked as written, and this state folder's record of that write cannot be read. Nothing is sent", wrote=2)


class TheRealConnection(Base):
    def setUp(self):
        Base.setUp(self)
        self.old = os.environ.pop("GITHUB_TOKEN", None)
        self.addCleanup(lambda: os.environ.__setitem__("GITHUB_TOKEN", self.old) if self.old is not None else os.environ.pop("GITHUB_TOKEN", None))

    def test_a_real_write_needs_the_variable_and_a_person_at_a_terminal(self):
        argv = ["--source", "live", "--request", self.request(BASE), "--allowlist", ALLOW, "--state", self.state]
        code, out = self.run_s("preview", *argv)
        self.assertEqual(code, 1)
        self.assertIn("REFUSED: the environment variable GITHUB_TOKEN is not set", out)
        self.assertIn("Requests sent to GitHub: 0. This run was refused before any connection was made.", out)
        real = s.person_present
        self.addCleanup(setattr, s, "person_present", real)
        s.person_present = lambda stream: False
        code, out = self.run_s("confirm", *argv, "--audit", self.audit, "--fingerprint", "0" * 12, "--confirmed-by", WHO)
        self.assertIn("REFUSED: a real write is confirmed by a person at a terminal, and this run was not started from one", out)

    def test_the_token_goes_in_a_header_and_only_the_two_writes_are_sent(self):
        os.environ["GITHUB_TOKEN"] = "made-up-value-0001"
        seen, given = [], []

        class Answer:
            status, headers = 200, {}

            def read(self):
                return b'{"id": 1}'

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        class Opener:
            def open(self, request, timeout=None):
                seen.append((request.get_method(), request.full_url, dict(request.header_items()), request.data, timeout))
                return Answer()
        conn, secrets = s.make_live(True, Opener())
        self.assertEqual(secrets, ["made-up-value-0001"])
        conn.get("/user")
        conn.write("POST", "/repos/%s/issues/2/comments" % REPO, {"body": "Closed as not planned. A note."})
        conn.write("PATCH", "/repos/%s/issues/2" % REPO, {"state": "closed", "state_reason": "not_planned"})
        self.assertEqual([(m, url) for m, url, _, _, _ in seen], [("GET", "https://api.github.com/user"), ("POST", "https://api.github.com/repos/%s/issues/2/comments" % REPO), ("PATCH", "https://api.github.com/repos/%s/issues/2" % REPO)])
        for _, url, headers, _, timeout in seen:
            self.assertNotIn("made-up-value", url)
            self.assertEqual(headers["Authorization"], "Bearer " + secrets[0])
            self.assertEqual(timeout, 30)
        self.assertEqual(json.loads(seen[2][3]), {"state": "closed", "state_reason": "not_planned"})
        for bad in (("PATCH", "/repos/%s/issues/2" % REPO, {"title": "x"}), ("DELETE", "/repos/%s/issues/2" % REPO, {}), ("PATCH", "/repos/%s" % REPO, {"archived": True})):
            with self.assertRaises(s.Refused):
                conn.write(*bad)
            with self.assertRaises(s.Refused):
                conn._write(*bad)
        self.assertEqual(len(seen), 3)
        reader, _ = s.make_live(False, Opener())
        with self.assertRaises(s.Refused):
            reader.write("PATCH", "/repos/%s/issues/2" % REPO, {"state": "open", "state_reason": "reopened"})
        real = s.urllib.request.build_opener

        def build(*handlers):
            given.extend(handlers)
            return real(*handlers)
        s.urllib.request.build_opener = build
        self.addCleanup(setattr, s.urllib.request, "build_opener", real)
        s.make_live(False)
        self.assertEqual(given, [s.NoRedirect])

    def test_output_that_holds_the_token_is_not_shown_or_saved(self):
        real = s.make_live
        fake = self.fake()
        s.make_live = lambda may_write, opener=None: (s.Connection(fake.get, None), ["Made-up issue 2"])
        self.addCleanup(setattr, s, "make_live", real)
        log = os.path.join(self.dir, "p.txt")
        code, out = self.run_s("preview", "--source", "live", "--request", self.request(BASE), "--allowlist", ALLOW, "--state", self.state, "--log", log)
        self.assertEqual(code, 1)
        self.assertEqual(out.strip(), "STOPPED: the token was found in the output, so the output was not shown or saved.")
        self.assertFalse(os.path.exists(log))

    def test_a_limit_or_a_redirect_from_github(self):
        conn = s.Connection(lambda path, params=None: (403, {"X-RateLimit-Remaining": "0"}, {}), None)
        with self.assertRaises(s.Refused) as no:
            conn.get("/user")
        self.assertIn("GitHub is limiting how many requests this token may make (status 403)", str(no.exception))
        conn = s.Connection(lambda path, params=None: (301, {}, {}), None)
        with self.assertRaises(s.Refused) as no:
            conn.get("/repos/a/b")
        self.assertIn("GitHub redirected a request", str(no.exception))
        self.assertEqual((s.masked("octo-made-up/sandbox"), s.masked("someone/someone.github.io"), s.hidden("/repos/octo-made-up/sandbox/issues/2")),
                         ("[owner]/sandbox", "[owner]/[a name that holds the owner's name]", "/repos/[owner]/sandbox/issues/2"))


class WhereFilesMayBeSaved(Base):
    def test_places_that_are_refused_before_anything_is_asked_of_github(self):
        path = self.request(BASE)
        own = os.path.join(self.dir, "mine.txt")
        with open(own, "w", encoding="utf-8") as f:
            f.write("My own notes.\n")
        for place, words in ((os.path.join(self.dir, "p.md"), "its name does not end in .txt"), (os.path.join(SKILL, "p.txt"), "it is inside the tool's own folder"), (os.path.join(self.state, "p.txt"), "it is inside the state folder"),
                             (own, "a file is already there, and it does not begin as this tool's own file of that kind begins")):
            self.refused(self.preview(path, "--log", place), "--log names a place this tool will not write: %s. Nothing was asked of GitHub" % words)
        code = self.previewed(path)
        for place, words in ((os.path.join(self.dir, "a.txt"), "its name does not end in .md"), (os.path.join(SKILL, "a.md"), "it is inside the tool's own folder"), (os.path.join(self.state, "a.md"), "it is inside the state folder"),
                             (path[:-5] + ".md", None), (os.path.join(self.dir, "no", "a.md"), "its folder is not there")):
            argv = ["confirm", "--source", "fake", "--request", path, "--allowlist", ALLOW, "--state", self.state, "--audit", place, "--fingerprint", code, "--confirmed-by", WHO]
            status, out = self.run_s(*argv)
            if words:
                self.assertEqual(status, 1, place)
                self.assertIn("--audit names a place this tool will not write: %s. Nothing was asked of GitHub" % words, out)
        self.assertEqual(self.fake().log[-1][0], "GET")
        self.assertEqual(self.issue()["state"], "closed" if os.path.exists(path[:-5] + ".md") else "open")


class GapsFoundByPlantingBugs(Base):
    """Each of these was added because a bug planted in a copy of the tool was not noticed by the tests above."""

    def after(self, method, then):
        """The made-up GitHub does a write and answers as usual, and then something else is true: `then` is given the made-up GitHub."""
        real = fg.FakeGitHub.apply

        def apply(fake, verb, path, body):
            answer = real(fake, verb, path, body)
            if verb == method:
                then(fake)
            return answer
        fg.FakeGitHub.apply = apply
        self.addCleanup(setattr, fg.FakeGitHub, "apply", real)

    def went(self, words):
        path = self.request(BASE)
        code = self.previewed(path)
        status, out = self.confirm(path, code)
        self.assertEqual(status, 2, out)
        self.assertIn(words, out)
        self.assertIn("A PERSON NEEDS TO LOOK: the writes were accepted, and the issue does not read back as asked.", out)
        self.assertIn("- outcome: written, and NOT READ BACK AS ASKED\n", self.log())
        return out

    def test_a_state_that_does_not_read_back(self):
        self.after("PATCH", lambda fake: fake.issues[REPO]["2"].update(state="open"))
        out = self.went("  the issue's state is open, and closed was asked: NO")
        self.assertIn("  the reason GitHub gives is \"not_planned\", and \"not_planned\" was asked: yes", out)

    def test_a_reason_that_does_not_read_back(self):
        self.after("PATCH", lambda fake: fake.issues[REPO]["2"].update(state_reason="completed"))
        out = self.went("  the reason GitHub gives is \"completed\", and \"not_planned\" was asked: NO")
        self.assertIn("  the issue's state is closed, and closed was asked: yes", out)

    def test_a_comment_that_does_not_read_back(self):
        def gone(fake):
            fake.comments = [c for c in fake.comments if (c["repo"], c["issue"]) != (REPO, 2)]
        self.after("PATCH", gone)
        out = self.went("  the comment of this request is on the issue once: found 0 times: NO")
        self.assertIn("  the issue's state is closed, and closed was asked: yes", out)

    def test_a_title_that_changes_at_the_moment_of_the_second_write(self):
        self.after("PATCH", lambda fake: fake.issues[REPO]["2"].update(title="Renamed at that very moment"))
        out = self.went("  the issue's title is as the preview saw it, and it has no comment that was not there but this one: NO")
        self.assertIn("  the comment of this request is on the issue once: comment id", out)

    def test_a_change_between_the_runs_checks_and_its_last_read_stops_it_before_anything_is_sent(self):
        path = self.request(BASE)
        code = self.previewed(path)
        self.tell(on_read=[[1, ["title", 2, "Renamed at the last moment"]]])          # after the run's first read of the issue: its checks do not read the title again, and its last read before the write does
        self.refused(self.confirm(path, code), "just before the write, THE ISSUE WAS NOT AS THE PREVIEW FOUND IT")
        self.assertEqual(self.comments(), [])
        self.assertFalse(os.path.exists(self.audit))

    def test_a_refused_comment_that_is_on_the_issue_all_the_same(self):
        path = self.request(BASE)
        code = self.previewed(path)
        self.tell(fail_writes=[[1, "applied-403"]])
        status, out = self.confirm(path, code)
        self.assertEqual(status, 2, out)
        self.assertIn("A PERSON NEEDS TO LOOK: the run stopped at write 1 of 2 (GitHub answered 403). Read back afterwards: THE COMMENT OF THIS REQUEST IS ON THE ISSUE (comment id", out)
        self.assertIn("A COMMENT ON THE ISSUE SAYS IT WAS CLOSED, AND IT WAS NOT.", out)
        self.assertEqual(len(self.writes()), 1)
        self.assertIn("- outcome: stopped at write 1 of 2\n", self.log())

    def test_someone_elses_comment_with_the_same_words_is_not_taken_for_this_requests(self):
        path = self.request(BASE)
        self.edit("comment", 2, s.comment_text(BASE)[2])
        status, out = self.preview(path)
        self.assertEqual(status, 0, out)
        self.assertIn("  Is the comment of this request already on it: no.", out)
        self.assertIn("  1. A NEW COMMENT on the issue", out)
        code = re.search(r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$", out).group(1)
        self.assertEqual(self.confirm(path, code)[0], 0)
        self.assertEqual(sorted(c["user"] for c in self.comments()), [fg.ME, fg.ALICE])

    def test_rights_that_change_after_the_preview(self):
        path = self.request(BASE)
        code = self.previewed(path)
        self.tell(rights=["pull", "triage"])          # still enough to close, and not what the preview showed
        self.refused(self.confirm(path, code), "the account, or what it may do in the repository, is not what the preview showed")

    def test_the_issue_it_duplicates_is_renamed_after_the_preview(self):
        path = self.request(dict(BASE, issue=1, reason="duplicate", note=None, duplicate_of=2))
        code = self.previewed(path)
        self.edit("title", 2, "Made-up issue 2, now about something else")          # still open, and no longer what the preview compared it with
        self.refused(self.confirm(path, code), "the issue named as the one this duplicates is not as the preview saw it")

    def test_a_preview_dated_in_the_future(self):
        path = self.request(BASE)
        code = self.previewed(path)
        saved = self.record("previews", code)
        saved["made_at"] = "2099-01-01 00:00:00 UTC"
        saved["fingerprint"] = s.fingerprint_of(saved["proposal"], saved["made_at"])
        later = saved["fingerprint"][:12]
        with open(os.path.join(self.state, "previews", later + ".json"), "w", encoding="utf-8") as f:
            json.dump(saved, f)
        self.refused(self.confirm(path, later), "the preview %s is dated later than the clock says it is now" % later)

    def test_a_record_of_a_write_that_does_not_say_written(self):
        path, code, out = self.done(BASE)
        record = self.record("written", code)
        record["status"] = "sent, and NOT READ BACK"
        with open(os.path.join(self.state, "written", code + ".json"), "w", encoding="utf-8") as f:
            json.dump(record, f)
        self.refused(self.confirm(path, code), "this state folder's record of that write cannot be read", wrote=2)

    def test_an_audit_entry_with_a_field_renamed_and_its_checksum_made_to_fit(self):
        self.done(BASE)
        head, entry = self.log().split("## Entry 1")
        rows = ("## Entry 1" + entry).rstrip("\n").split("\n")[:-1]
        rows = [row.replace("- reason: ", "- reasons: ") for row in rows]
        body = "\n".join(rows) + "\n"
        import hashlib
        forged = head + body + "- entry checksum: %s\n" % hashlib.sha256(body.encode("utf-8")).hexdigest()
        with open(self.audit, "w", encoding="utf-8") as f:
            f.write(forged)
        status, out = self.run_s("audit", "--audit", self.audit)
        self.assertEqual(status, 1, out)
        self.assertIn("entry 1 is not laid out as an entry is", out)
        with self.assertRaises(OSError):          # and nothing is added to it, by the function that adds, whoever calls it
            s.append_audit(self.audit, {name: "x" for name in s.AUDIT_FIELDS})
        with open(self.audit, encoding="utf-8") as f:
            self.assertEqual(f.read(), forged)


class FoundByTheIndependentReaders(Base):
    """Each of these was added because an independent reader of the tool showed the fault it now tests for."""

    def test_the_same_reopen_previewed_again_is_nothing_to_change(self):
        self.edit("close", 2, "not_planned")
        path, code, out = self.done(REOPEN)
        status, out = self.preview(path)
        self.assertEqual(status, 0, out)
        self.assertTrue(out.startswith("NOTHING TO CHANGE. Nothing has been written."), out)
        self.assertNotIn("Fingerprint of this preview", out)
        self.assertEqual(len(self.writes()), 2)

    def test_after_a_close_the_preview_says_its_comment_is_there(self):
        path, code, out = self.done(BASE)
        status, out = self.preview(path)
        self.assertEqual(status, 0, out)
        self.assertIn("  Is the comment of this request already on it: YES, comment id %d." % self.comments()[0]["id"], out)

    def test_answers_that_do_not_agree_are_not_built_on(self):
        path = self.request(BASE)
        code = self.previewed(path)
        self.tell(lag=60)          # after the next write, the issue goes on reading as it was, and its history does not
        status, out = self.confirm(path, code)
        self.assertEqual(status, 2, out)
        self.refused(self.preview(path), "GITHUB'S ANSWERS DO NOT AGREE: it gives issue 2 as open, and the last change in the issue's own history is \"closed\"", wrote=2)
        self.assertEqual(len(self.comments()), 1)

    def test_a_link_made_as_the_change_is_written_is_seen_in_the_read_back(self):
        path = self.request(BASE)
        code = self.previewed(path)
        self.tell(on_read=[[3, ["link", 2]]])          # after the read between the two writes
        status, out = self.confirm(path, code)
        self.assertEqual(status, 2, out)
        self.assertIn("  nothing that would have stopped the close has appeared since the preview: no pull request is linked to the issue: NO", out)
        self.assertIn("- outcome: written, and NOT READ BACK AS ASKED\n", self.log())

    def test_the_issue_it_duplicates_is_closed_as_the_change_is_written(self):
        path = self.request(dict(BASE, issue=1, reason="duplicate", note=None, duplicate_of=2))
        code = self.previewed(path)
        self.tell(on_read=[[3, ["close", 2, "completed"]]])
        status, out = self.confirm(path, code)
        self.assertEqual(status, 2, out)
        self.assertIn("no pull request is linked to the issue, and the issue it duplicates is still open: NO", out)

    def test_an_approved_close_says_nothing_has_appeared_that_would_have_stopped_it(self):
        path, code, out = self.done(BASE)
        self.assertIn("  nothing that would have stopped the close has appeared since the preview: no pull request is linked to the issue: yes", out)

    def test_the_ways_a_pull_request_says_it_closes_an_issue(self):
        for text, stops in (("Fixes https://github.com/made-up-org/sandbox/issues/2", True), ("closes GH-2", True), ("Resolved: #2", True), ("Fix made-up-org/sandbox#2.", True), ("fixes #2", True),
                            ("Fixes #20", False), ("See #2", False), ("prefixes #2", False), ("Fixes https://github.com/made-up-org/sandbox/issues/21", False)):
            self.fresh()
            self.edit("open-pull", 2, text)
            status, out = self.preview(self.request(BASE))
            self.assertEqual(status, 1 if stops else 0, text + out)
            self.assertEqual("ISSUE 2 HAS A PULL REQUEST LINKED TO IT" in out, stops, text)

    def test_links_made_by_hand_are_counted_in_the_order_they_happened(self):
        self.edit("unlink", 2)
        self.edit("link", 2)
        self.refused(self.preview(self.request(BASE)), "GitHub's history shows 1 link made by hand and not undone")

    def test_an_audit_log_that_cannot_be_written_stops_the_change_before_anything_is_sent(self):
        folder = os.path.join(self.dir, "locked")
        os.makedirs(folder)
        self.audit = os.path.join(folder, "audit-log.md")
        path = self.request(BASE)
        code = self.previewed(path)
        os.chmod(folder, 0o555)
        self.addCleanup(os.chmod, folder, 0o755)
        self.refused(self.confirm(path, code), "THE AUDIT LOG CANNOT BE WRITTEN TO")

    def test_an_audit_log_that_is_not_there(self):
        status, out = self.run_s("audit", "--audit", self.audit)
        self.assertEqual(status, 1, out)
        self.assertIn("RESULT: THERE IS NO AUDIT LOG AT THAT PLACE.", out)

    def test_the_owners_name_in_a_files_name_or_a_note_is_not_saved(self):
        allow = self.request({"sandbox_repositories": [REPO]}, "made-up-org-allowlist.json")
        path = self.request(dict(BASE, note="Agreed with Made-Up-Org, the made-up owner."), "made-up-org-close.json")
        log, result = os.path.join(self.dir, "p.txt"), os.path.join(self.dir, "r.md")
        status, out = self.preview(path, "--log", log, allow=allow)
        self.assertEqual(status, 0, out)
        code = re.search(r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$", out).group(1)
        status, out = self.confirm(path, code, "--log", os.path.join(self.dir, "c.txt"), "--result", result, allow=allow)
        self.assertEqual(status, 0, out)
        status, out = self.confirm(path, code, "--log", os.path.join(self.dir, "again.txt"), allow=allow)
        self.assertEqual(status, 0, out)
        for name in ("p.txt", "c.txt", "again.txt", "r.md", "audit-log.md"):
            with open(os.path.join(self.dir, name), encoding="utf-8") as f:
                text = f.read()
            self.assertNotIn("made-up-org", text.lower(), name)
            self.assertNotRegex(text, r"sha256 [0-9a-f]", name)
            self.assertIn("[owner]", text, name)
        self.assertIn("Made-Up-Org", self.comments()[0]["body"])          # what is published is the note as it was written

    def test_the_name_given_with_the_confirmation_is_the_one_recorded(self):
        path = self.request(BASE)
        code = self.previewed(path)
        result = os.path.join(self.dir, "r.md")
        status, out = self.confirm(path, code, "--result", result, who="a made-up reviewer")
        self.assertEqual(status, 0, out)
        self.assertIn("- confirmed by: a made-up reviewer\n", self.log())
        with open(result, encoding="utf-8") as f:
            self.assertIn("- Confirmed by: a made-up reviewer, at 2", f.read())

    def test_the_ids_recorded_are_those_of_this_runs_comment_and_this_runs_change(self):
        path, code, out = self.done(dict(BASE, issue=1, reason="completed", note="Done in the made-up change of last week."))
        newest = max(c["id"] for c in self.comments(1))
        self.assertEqual(len(self.comments(1)), 3)
        self.assertIn("- comment id: %d\n" % newest, self.log())
        self.fresh()
        path, code, out = self.done(dict(REOPEN, issue=3))
        events = [e["id"] for e in self.fake().events if (e["repo"], e["issue"]) == (REPO, 3) and e["event"] in ("closed", "reopened")]
        self.assertEqual(len(events), 2)
        self.assertIn("- event id: %d\n" % max(events), self.log())

    def test_small_things(self):
        self.refused(self.preview(self.request(dict(BASE, action=["close"]))), "'action' is \"close\" or \"reopen\"")
        self.refused(self.preview(self.request(dict(BASE, note=".........."))), "at least five letters")
        self.refused(self.preview(self.request(dict(BASE, note="Ask \uff20someone about this one."))), "'note' is 10 to 500 characters")
        self.refused(self.preview(self.request(dict(BASE, repository="made-up-org/.."))), "'repository'")
        self.assertFalse(s.write_shape("PATCH", "/repos/a/../issues/1", {"state": "closed", "state_reason": "completed"}))
        status, out = self.preview(self.request(dict(BASE, issue=1, reason="duplicate", note="", duplicate_of=2)))
        self.assertEqual(status, 0, out)


if __name__ == "__main__":
    unittest.main()
