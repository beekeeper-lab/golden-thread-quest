"""Tests of write.py against the made-up GitHub in fake_github.py. No network: every run here uses --source fake, or a
stand-in for the connection. Every account, repository and issue is made up."""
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
import write as w  # noqa: E402

FIX = os.path.join(SKILL, "fixtures")
ALLOW = os.path.join(FIX, "fake-allowlist.json")
WHO = "the participant"
REPO = fg.SANDBOX
with open(os.path.join(FIX, "request.json"), encoding="utf-8") as f:
    BASE = json.load(f)
KEY = BASE["key"]
MARK = "<!-- gtq-write-key: %s -->" % KEY
TEXT = BASE["body"] + "\n\n" + MARK
NOTE = BASE["comment"] + "\n\n<!-- gtq-write-key: %s comment -->" % KEY
ISSUES, LABELS, COMMENTS = "/repos/%s/issues" % REPO, "/repos/%s/issues/4/labels" % REPO, "/repos/%s/issues/4/comments" % REPO
THREE = [("POST", ISSUES, {"title": BASE["title"], "body": TEXT}), ("POST", LABELS, {"labels": ["documentation", "enhancement"]}), ("POST", COMMENTS, {"body": NOTE})]


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = os.path.realpath(tempfile.mkdtemp(prefix="gtq-iw-"))
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.fresh()
        real = w.pause
        w.pause = lambda: None
        self.addCleanup(setattr, w, "pause", real)
        clock, started = w.now_utc, w.now_utc()
        ticks = []

        def ticking():          # a clock that moves on a second each time it is read, so that two previews in a test are never made "in the same second"
            ticks.append(1)
            return started + __import__("datetime").timedelta(seconds=len(ticks))
        w.now_utc = ticking
        self.addCleanup(setattr, w, "now_utc", clock)

    def fresh(self):
        self.state = os.path.join(self.dir, "state")
        shutil.rmtree(self.state, ignore_errors=True)
        os.makedirs(self.state)
        self.fake_path = os.path.join(self.state, "fake-github.json")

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

    def issues(self):
        return self.fake().issues[REPO]

    def with_key(self):
        return sorted(int(n) for n, row in self.issues().items() if MARK in (row["body"] or ""))

    def comments(self, number=4):
        return [c for c in self.fake().comments if (c["repo"], c["issue"]) == (REPO, number)]

    def writes(self):
        return [(row["method"], row["path"], row["body"]) for row in self.fake().writes]

    def request(self, data=BASE, name="request.json"):
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        return path

    def run_w(self, *argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            try:
                code = w.main(list(argv))
            except SystemExit as stop:
                code = stop.code
        return code, buf.getvalue()

    def preview(self, request, *more, allow=ALLOW):
        return self.run_w("preview", "--source", "fake", "--request", request, "--allowlist", allow, "--state", self.state, *more)

    def confirm(self, request, code, *more, who=WHO, allow=ALLOW):
        argv = ["confirm", "--source", "fake", "--request", request, "--allowlist", allow, "--state", self.state]
        argv += ["--fingerprint", code] if code is not None else []
        argv += ["--confirmed-by", who] if who is not None else []
        return self.run_w(*argv, *more)

    def previewed(self, request, *more):
        code, out = self.preview(request, *more)
        self.assertEqual(code, 0, out)
        found = re.search(r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$", out)
        self.assertIsNotNone(found, out)
        return found.group(1)

    def go(self, *more, data=BASE):
        """Preview and confirm. Returns (the request's path, the fingerprint, the exit code, the output)."""
        path = self.request(data)
        code = self.previewed(path)
        status, out = self.confirm(path, code, *more)
        return path, code, status, out

    def refused(self, result, words, wrote=0):
        code, out = result
        self.assertEqual(code, 1, out)
        self.assertIn("REFUSED: ", out)
        self.assertIn(words, out)
        self.assertIn("Nothing has been written.", out)
        self.assertEqual(len(self.writes()), wrote, out)
        return out

    def record(self, kind, name):
        with open(os.path.join(self.state, kind, name + ".json"), encoding="utf-8") as f:
            return json.load(f)

    def key_record(self):
        folder = os.path.join(self.state, "keys")
        names = os.listdir(folder) if os.path.isdir(folder) else []
        self.assertLessEqual(len(names), 1)
        return self.record("keys", names[0][:-5]) if names else None


class TheRequest(Base):
    def test_what_a_request_must_hold(self):
        for change, words in (({"key": "A"}, "'key' is 3 to 40 characters"), ({"key": "Pdf-Export"}, "'key' is 3 to 40"), ({"key": "-pdf-export"}, "'key' is 3 to 40"), ({"key": "pdf export"}, "'key' is 3 to 40"),
                              ({"key": "a" * 41}, "'key' is 3 to 40"), ({"key": 7}, "'key' is 3 to 40"), ({"key": "pdf --> x"}, "'key' is 3 to 40"),
                              ({"title": ""}, "'title' is 1 to 200"), ({"title": "x" * 201}, "'title' is 1 to 200"), ({"title": "two\nlines"}, "'title' is 1 to 200"), ({"title": "Ask @someone"}, "'title' is 1 to 200"),
                              ({"title": "a [link]"}, "'title' is 1 to 200"), ({"title": " padded"}, "'title' is 1 to 200"), ({"title": "hid​den"}, "'title' is 1 to 200"),
                              ({"body": "x" * 4001}, "'body' is text of at most 4000"), ({"body": "a <!-- gtq-write-key: other-key --> b"}, "'body' is text"), ({"body": "ask @team"}, "'body' is text"), ({"body": None}, "'body' is text"),
                              ({"comment": ""}, "'comment' is text of 1 to 2000"), ({"comment": "see -->"}, "'comment' is text"), ({"comment": "x" * 2001}, "'comment' is text"),
                              ({"labels": "bug"}, "'labels' is a list"), ({"labels": ["bug", 3]}, "'labels' is a list"), ({"labels": ["a,b"]}, "'labels' is a list"), ({"labels": ["x"] * 11}, "'labels' is a list"),
                              ({"labels": ["bug", "Bug"]}, "'labels' names the same label twice"), ({"repository": "sandbox"}, "'repository' must be written owner/name"),
                              ({"body": "the pass" + "word: hunter2hunter2"}, "THE BODY HOLDS SOMETHING SHAPED LIKE A SECRET"), ({"comment": "to" + "ken=abcdef0123456789abcdef"}, "THE COMMENT HOLDS SOMETHING SHAPED LIKE A SECRET")):
            self.refused(self.preview(self.request(dict(BASE, **change))), words)
        self.refused(self.preview(self.request(dict(BASE, extra=1))), "a request holds exactly: repository, key, title, body, labels, comment")
        self.refused(self.preview(self.request({k: v for k, v in BASE.items() if k != "comment"})), "a request holds exactly")
        self.refused(self.preview(os.path.join(FIX, "bulk.json")), "ONE REQUEST MAKES ONE ISSUE")
        self.refused(self.preview(self.request(name="my request.json")), "the request file's name must be")
        self.refused(self.preview(os.path.join(self.dir, "none.json")), "there is no request file")
        with open(os.path.join(self.dir, "twice.json"), "w") as f:
            f.write('{"repository": "made-up-org/team", "repository": "made-up-org/sandbox", "key": "abc", "title": "t", "body": "", "labels": [], "comment": "c"}')
        self.refused(self.preview(os.path.join(self.dir, "twice.json")), "gives the name \"repository\" twice")
        self.assertEqual(self.fake().log, [])          # every one of these was refused before the made-up GitHub was asked anything

    def test_an_empty_body_is_the_mark_alone_and_no_labels_sends_no_labels(self):
        path, code, status, out = self.go(data=dict(BASE, body="", labels=[]))
        self.assertEqual(status, 0, out)
        self.assertEqual(self.writes(), [("POST", ISSUES, {"title": BASE["title"], "body": MARK}), ("POST", COMMENTS, {"body": NOTE})])
        self.assertIn("Step 2 of 3 (the labels): NOT SENT. The request asks for none.", out)


class ThePreview(Base):
    def test_it_shows_the_repository_the_steps_and_the_checks_and_writes_nothing(self):
        path = self.request()
        log = os.path.join(self.dir, "p.txt")
        code, out = self.preview(path, "--log", log)
        self.assertEqual(code, 0, out)
        for words in ("PREVIEW. Nothing has been written.", "Repository:   made-up-org/sandbox (repository id 600001, private). On the sandbox allowlist: yes.", "Key:          " + KEY,
                      "  1. THE ISSUE      TO DO. A NEW ISSUE would be made", "       | Export the made-up report as PDF", "       | A made-up request.\n       | It has two lines.\n       | \n       | " + MARK,
                      "  2. THE LABELS     TO DO: \"documentation\", \"enhancement\" would be put on the issue.", "  3. THE COMMENT    TO DO. ONE COMMENT would be posted",
                      "       | A made-up first note on this issue.", "Permission check, asked of GitHub: this account's rights in the repository: pull, push, triage.",
                      "  Issues that carry this key: none.", "  What this state folder remembers of the key: nothing.", "Where GitHub cannot check: it has no 'create only if it is not there'.",
                      "Requests sent to GitHub: 8. Every one was a GET", "whole list of issues, 3 of them"):
            self.assertIn(words, out)
        before, after = re.findall(r"Snapshot of the repository, as GitHub returned it, (?:before|after) the preview: +([0-9a-f]{16})", out)
        self.assertEqual(before, after)
        fake = self.fake()
        self.assertEqual(fake.writes, [])
        self.assertEqual({row[0] for row in fake.log}, {"GET"})
        self.assertEqual((fake.issues, fake.comments), (fg.FakeGitHub().issues, fg.FakeGitHub().comments))
        with open(log, encoding="utf-8") as f:
            saved = f.read()
        for private in ("made-up-org", "600001", "maker-made-up", "9001"):
            self.assertNotIn(private, saved)
        self.assertNotRegex(saved, r"sha256 [0-9a-f]{8}")          # neither the request's checksum nor the allowlist's
        self.assertRegex(out, r"Request:      request\.json, sha256 [0-9a-f]{16}\.")
        for words in ("Repository:   [owner]/sandbox (its id at GitHub is shown on screen and not saved; private).", "  GET /repos/[owner]/sandbox/issues", "       | " + MARK):
            self.assertIn(words, saved)
        self.assertIsNone(self.key_record())

    def test_preview_is_given_no_way_to_write(self):
        seen = []
        real = w.cmd_preview

        def spy(args, conn):
            seen.append(conn._write)
            return real(args, conn)
        w.cmd_preview = spy
        self.addCleanup(setattr, w, "cmd_preview", real)
        self.preview(self.request())
        self.assertEqual(seen, [None])
        conn = w.Connection(lambda *a: (200, {}, {}), None)
        with self.assertRaises(w.Refused):
            conn.write("POST", ISSUES, {"title": "t", "body": MARK})

    def test_the_only_writes_are_the_three(self):
        good = [("POST", ISSUES, {"title": "t", "body": "x\n\n" + MARK}), ("POST", LABELS, {"labels": ["bug"]}), ("POST", COMMENTS, {"body": NOTE})]
        for method, path, body in good:
            self.assertTrue(w.write_shape(method, path, body), path)
        for method, path, body in (("PATCH", ISSUES + "/4", {"state": "closed"}), ("DELETE", LABELS, {"labels": ["bug"]}), ("PUT", LABELS, {"labels": ["bug"]}), ("POST", ISSUES, {"title": "t", "body": "no mark"}),
                                   ("POST", ISSUES, {"title": "t", "body": MARK, "labels": ["bug"]}), ("POST", ISSUES, {"title": "t", "body": MARK + "\nmore"}), ("POST", LABELS, {"labels": []}),
                                   ("POST", LABELS, {"labels": ["a"] * 11}), ("POST", COMMENTS, {"body": "no mark"}), ("POST", COMMENTS, {"body": MARK}), ("POST", "/repos/a/../issues", {"title": "t", "body": MARK}),
                                   ("POST", ISSUES + "?x=1", {"title": "t", "body": MARK}), ("POST", "/repos/%s/pulls" % REPO, {"title": "t", "body": MARK}), ("POST", "/repos/%s/labels" % REPO, {"name": "new"}),
                                   ("POST", ISSUES + "/4/comments/1", {"body": NOTE}), ("POST", ISSUES, None)):
            self.assertFalse(w.write_shape(method, path, body), (method, path))
        conn = w.Connection(lambda *a: (200, {}, {}), lambda *a: (201, {}, {}))
        with self.assertRaises(w.Refused):
            conn.write("PATCH", ISSUES + "/4", {"state": "closed"})
        self.assertEqual(conn.sent, [])

    def test_a_repository_that_is_not_on_the_allowlist(self):
        self.refused(self.preview(os.path.join(FIX, "other-repository.json")), "the repository [owner]/team is not on the sandbox allowlist (fake-allowlist.json)")
        self.refused(self.preview(self.request(), allow=os.path.join(FIX, "empty-allowlist.json")), "is not on the sandbox allowlist (empty-allowlist.json)")
        self.assertEqual(self.fake().log, [])
        self.refused(self.preview(self.request(), allow=self.request({"sandbox": [REPO]}, "allow.json")), "the sandbox allowlist must hold a list")
        self.assertEqual(self.preview(self.request(dict(BASE, repository="Made-Up-Org/Sandbox")))[0], 0)

    def test_a_label_the_repository_does_not_have_and_rights_that_do_not_reach(self):
        self.refused(self.preview(os.path.join(FIX, "no-such-label.json")), "THE LABEL \"urgent\" IS NOT IN THE REPOSITORY. This workflow never makes a label")
        out = self.refused(self.preview(self.request(dict(BASE, labels=["Bug", "nope"]))), "THE LABELS \"Bug\", \"nope\" ARE NOT IN THE REPOSITORY")
        self.assertIn("A label is there in other capitals", out)
        self.tell(rights=["pull"])
        self.refused(self.preview(self.request()), "this account may not put labels on an issue in this repository (its rights there: pull)")
        self.assertEqual(self.preview(self.request(dict(BASE, labels=[])))[0], 0)          # with no label asked for, reading is enough to open an issue
        fake = self.fake()
        fake.repos[REPO]["archived"] = True
        fake.save(self.fake_path)
        self.refused(self.preview(self.request()), "the repository is archived, or has no issues")

    def test_a_repository_that_changes_while_the_preview_is_made(self):
        real, calls = w.survey, []

        def twice(conn, request, allowlist, state):
            calls.append(1)
            if len(calls) == 2:
                conn._get.__self__.edit("new-issue", 0, "Another made-up issue")          # the made-up GitHub this run is talking to
            return real(conn, request, allowlist, state)
        w.survey = twice
        self.addCleanup(setattr, w, "survey", real)
        self.refused(self.preview(self.request()), "THE REPOSITORY CHANGED WHILE THE PREVIEW WAS BEING MADE")


class TheWholeWrite(Base):
    def test_three_steps_in_order_and_everything_read_back(self):
        result = os.path.join(self.dir, "r.md")
        path, code, status, out = self.go("--result", result, "--log", os.path.join(self.dir, "c.txt"))
        self.assertEqual(status, 0, out)
        self.assertEqual(self.writes(), THREE)
        issue = self.issues()["4"]
        self.assertEqual((issue["title"], issue["body"], issue["labels"], issue["state"], issue["user"]), (BASE["title"], TEXT, ["documentation", "enhancement"], "open", fg.ME))
        self.assertEqual([c["body"] for c in self.comments()], [NOTE])
        comment = self.comments()[0]["id"]
        for words in ("CONFIRMATION for preview %s, given by: the participant" % code, "Step 1 of 3 (the issue): GitHub answered 201. It made issue #4 (issue id %d)." % issue["id"],
                      "Step 2 of 3 (the labels): GitHub answered 200. Sent: \"documentation\", \"enhancement\".", "Step 3 of 3 (the comment): GitHub answered 201.",
                      "  exactly one issue of the repository carries the key: #4: yes", "  issues in the list now that were not there before this run: #4. Of those, opened by this account with this title: #4. This run made 1: yes",
                      "  the issue has every label asked for: \"documentation\", \"enhancement\": yes", "comment id %d: yes" % comment,
                      "ALL DONE: issue #4 carries the key %s, has its labels and its one comment" % KEY, "Requests sent to GitHub: 15. Kinds: GET, POST."):
            self.assertIn(words, out)
        self.assertNotIn(": NO", out)
        with open(result, encoding="utf-8") as f:
            text = f.read()
        self.assertTrue(text.startswith("# Result record: one GitHub issue made in steps\n\n- Repository: [owner]/sandbox (its id at GitHub is not saved"), text)
        for words in ("- Issue: number 4 (issue id %d)\n" % issue["id"], "- Key: %s, stored as the last line" % KEY, "- Status: complete\n", "- Step 1, the issue: made by this run. Identifier: issue id %d\n" % issue["id"],
                      "- Step 2, the labels: added by this run: documentation, enhancement. The read-back value: the issue has \"documentation\", \"enhancement\"\n",
                      "- Step 3, the comment: posted by this run: comment id %d\n" % comment, "- Identifier of the comment: comment id %d\n" % comment, "- Confirmed by: the participant, at 2",
                      "- Preview: fingerprint %s, made 2" % code, "- Every confirmation that sent a write for this key, by this state folder's record, in order: %s\n" % code):
            self.assertIn(words, text)
        for name in ("c.txt", "r.md"):
            with open(os.path.join(self.dir, name), encoding="utf-8") as f:
                saved = f.read()
            for private in ("made-up-org", "600001", "maker-made-up", "9001"):
                self.assertNotIn(private, saved, name)
        self.assertEqual(self.key_record(), {"key": KEY, "issue": 4, "status": "complete", "runs": [code], "pending": None})
        self.assertEqual(self.record("previews", code)["state"], "written")
        self.assertEqual(self.record("runs", code)["status"], "complete")

    def test_the_same_fingerprint_and_the_same_request_again_change_nothing(self):
        path, code, status, out = self.go()
        once = self.writes()
        status, out = self.confirm(path, code)
        self.assertEqual(status, 0, out)
        self.assertIn("ALREADY WRITTEN. Nothing is sent by this run.", out)
        self.assertIn("NOTHING WAS SENT: no duplicate, repeated or conflicting change was made. The write is still complete.", out)
        status, out = self.preview(path)
        self.assertEqual(status, 0, out)
        self.assertTrue(out.startswith("NOTHING TO DO. Nothing has been written."), out)
        self.assertNotIn("Fingerprint of this preview", out)
        for words in ("  1. THE ISSUE      ALREADY THERE: issue #4", "  2. THE LABELS     ALREADY THERE: \"documentation\", \"enhancement\". Nothing would be sent.", "  3. THE COMMENT    ALREADY THERE: comment id",
                      "EVERY STEP IS ALREADY THERE.", "  What this state folder remembers of the key: the write was completed."):
            self.assertIn(words, out)
        self.assertEqual(self.writes(), once)
        self.assertEqual(self.with_key(), [4])
        self.edit("unlabel", 4, "enhancement")          # afterwards someone takes a label off
        status, out = self.confirm(path, code)
        self.assertEqual(status, 1, out)
        self.assertIn("Steps still to do: labels.", out)
        self.assertIn("THE WRITE IS NO LONGER COMPLETE", out)
        self.assertEqual(self.writes(), once)

    def test_a_new_state_folder_finds_the_issue_by_its_key_alone(self):
        path, code, status, out = self.go("--stop-after", "issue")
        self.assertEqual(status, 4, out)
        saved = self.fake().state
        self.fresh()                                     # every local record is gone: only GitHub knows
        fg.FakeGitHub(saved).save(self.fake_path)
        code2 = self.previewed(path)
        status, out = self.confirm(path, code2)
        self.assertEqual(status, 0, out)
        self.assertEqual(self.with_key(), [4])
        self.assertEqual([row[1] for row in self.writes()], [ISSUES, LABELS, COMMENTS])


class Interrupted(Base):
    def test_stopped_after_the_issue_then_only_the_missing_steps(self):
        path, code, status, out = self.go("--stop-after", "issue")
        self.assertEqual(status, 4, out)
        for words in ("Step 1 of 3 (the issue): GitHub answered 201. It made issue #4", "STOPPED ON PURPOSE after step 1 of 3 (the issue), by --stop-after. THIS IS AN INTERRUPTION MADE FOR THE RECORD, NOT A FAILURE.",
                      "  Done and read back: the issue. NOT DONE: the labels, the comment."):
            self.assertIn(words, out)
        self.assertNotIn("ALL DONE", out)
        self.assertEqual(self.writes(), THREE[:1])
        self.assertEqual((self.issues()["4"]["labels"], self.comments()), ([], []))
        self.assertEqual(self.key_record(), {"key": KEY, "issue": 4, "status": "issue made", "runs": [code], "pending": None})
        self.refused(self.confirm(path, code), "the preview %s has been used (recorded as 'stopped part way')" % code, wrote=1)
        status, out = self.preview(path)
        for words in ("  1. THE ISSUE      ALREADY THERE: issue #4", "  2. THE LABELS     TO DO: \"documentation\", \"enhancement\"", "  3. THE COMMENT    TO DO.", "  Issues that carry this key: one, #4.",
                      "  What this state folder remembers of the key: the issue was made."):
            self.assertIn(words, out)
        code2 = re.search(r"Fingerprint of this preview: ([0-9a-f]{12})", out).group(1)
        result = os.path.join(self.dir, "r.md")
        status, out = self.confirm(path, code2, "--result", result)
        self.assertEqual(status, 0, out)
        self.assertIn("Step 1 of 3 (the issue): NOT SENT. Issue #4 already carries the key.", out)
        self.assertIn("  issues in the list now that were not there before this run: none. Of those, opened by this account with this title: none. This run made 0: yes", out)
        self.assertEqual(self.writes(), THREE)
        self.assertEqual(self.with_key(), [4])
        self.assertEqual(len(self.issues()), 4)
        with open(result, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("- Step 1, the issue: already there before this run. Identifier: issue id", text)
        self.assertIn("in order: %s, %s\n" % (code, code2), text)

    def test_stopped_after_the_labels_then_only_the_comment(self):
        path, code, status, out = self.go("--stop-after", "labels")
        self.assertEqual(status, 4, out)
        self.assertIn("STOPPED ON PURPOSE after step 2 of 3 (the labels)", out)
        self.assertEqual(self.writes(), THREE[:2])
        code2 = self.previewed(path)
        status, out = self.confirm(path, code2)
        self.assertEqual(status, 0, out)
        self.assertIn("Step 2 of 3 (the labels): NOT SENT. Read just before it, the issue already has \"documentation\", \"enhancement\".", out)
        self.assertEqual(self.writes(), THREE)

    def test_one_label_is_there_and_the_other_is_sent_alone(self):
        path, code, status, out = self.go("--stop-after", "issue")
        self.edit("label", 4, "enhancement")
        self.edit("label", 4, "question")          # and one nobody asked for, which is left alone
        status, out = self.preview(path)
        self.assertIn("  2. THE LABELS     TO DO: \"documentation\" would be put on the issue. Already on it, and not sent: \"enhancement\".", out)
        code2 = re.search(r"Fingerprint of this preview: ([0-9a-f]{12})", out).group(1)
        self.assertEqual(self.confirm(path, code2)[0], 0)
        self.assertEqual(self.writes()[1], ("POST", LABELS, {"labels": ["documentation"]}))
        self.assertEqual(self.issues()["4"]["labels"], ["documentation", "enhancement", "question"])

    def test_every_way_a_step_can_fail_is_resumed_without_a_second_issue(self):
        for which, how, exit_code in ((2, 403, 2), (2, 500, 3), (2, "timeout", 3), (3, 403, 2), (3, 500, 3), (3, "timeout", 3), (2, "applied-timeout", 0), (2, "applied-500", 0), (3, "applied-timeout", 0), (3, "applied-500", 0)):
            self.fresh()
            path = self.request()
            code = self.previewed(path)
            self.tell(fail_writes=[[which, how]])
            status, out = self.confirm(path, code)
            self.assertEqual(status, exit_code, (which, how, out))
            self.assertEqual(self.with_key(), [4], (which, how))
            if exit_code:
                self.assertIn("ISSUE #4 IS MADE", out)
                self.assertIn("IT IS NOT KNOWN WHETHER A WRITE HAPPENED:" if exit_code == 3 else "A PERSON NEEDS TO LOOK:", out)
                self.assertNotIn("ALL DONE", out)
                code2 = self.previewed(path)
                status, out = self.confirm(path, code2)
                self.assertEqual(status, 0, (which, how, out))
            else:
                self.assertIn("IS THERE. The write went through, and is not sent again.", out)
            self.assertEqual(self.with_key(), [4], (which, how))
            self.assertEqual(len(self.issues()), 4, (which, how))
            self.assertEqual((self.issues()["4"]["labels"], [c["body"] for c in self.comments()]), (["documentation", "enhancement"], [NOTE]), (which, how))
            self.assertEqual(sum(1 for row in self.writes() if row[1] == ISSUES), 1, (which, how))

    def test_the_issue_is_refused_by_github(self):
        for answer in (403, 404, 422):
            self.fresh()
            path = self.request()
            code = self.previewed(path)
            self.tell(fail_writes=[[1, answer]])
            status, out = self.confirm(path, code)
            self.assertEqual(status, 1, out)
            self.assertIn("REFUSED: GitHub answered %d to the request to make the issue. Read back afterwards, 4 times over 6 seconds, no issue carries the key." % answer, out)
            self.assertEqual((len(self.writes()), self.with_key()), (1, []))
            self.assertIsNone(self.key_record())


class NotKnown(Base):
    def lost(self, how):
        path = self.request()
        code = self.previewed(path)
        self.tell(fail_writes=[[1, how]])
        status, out = self.confirm(path, code)
        return path, code, status, out

    def test_no_answer_and_nothing_appears(self):
        for how in ("timeout", 500, 502):
            self.fresh()
            path, code, status, out = self.lost(how)
            self.assertEqual(status, 3, out)
            self.assertIn("IT IS NOT KNOWN WHETHER A WRITE HAPPENED: THE REQUEST TO MAKE THE ISSUE WAS SENT, AND %s." % ("NO ANSWER CAME" if how == "timeout" else "GITHUB'S ANSWER (%d) DOES NOT SAY WHETHER IT WAS MADE" % how), out)
            self.assertIn("Read 4 times over 6 seconds afterwards: an issue with the key is not there.", out)
            self.assertIn("DO NOT RUN THIS AGAIN YET.", out)
            self.assertEqual(len(self.writes()), 1)          # sent once, and not again
            self.assertEqual(self.key_record(), {"key": KEY, "issue": None, "status": "not known", "runs": [code], "pending": "issue"})
            self.refused(self.confirm(path, code), "has been used (recorded as 'stopped part way')", wrote=1)
            status, out = self.preview(path)
            self.assertEqual(status, 0, out)
            self.assertIn("AN EARLIER RUN SENT THE REQUEST TO MAKE THIS ISSUE, AND IT IS NOT KNOWN WHAT BECAME OF IT", out)
            self.assertIn("  THE WHOLE LIST OF ISSUES, READ JUST NOW, SHOWS NONE WITH THIS KEY.", out)
            self.assertIn("CONFIRMING THIS WOULD MAKE A SECOND ISSUE.", out)
            self.assertIn("  What this state folder remembers of the key: THE REQUEST TO MAKE THE ISSUE WAS SENT, AND IT IS NOT KNOWN WHAT BECAME OF IT.", out)

    def test_no_answer_and_the_issue_was_made(self):
        for how in ("applied-timeout", "applied-500"):
            self.fresh()
            path, code, status, out = self.lost(how)
            self.assertEqual(status, 0, out)
            self.assertIn("It is not sent again.", out)
            self.assertIn("     Read 1 time afterwards: an issue with the key IS THERE. The write went through, and is not sent again.", out)
            self.assertEqual([row[1] for row in self.writes()], [ISSUES, LABELS, COMMENTS])
            self.assertEqual(self.with_key(), [4])

    def test_no_answer_the_issue_was_made_and_the_list_is_behind(self):
        path = self.request()
        code = self.previewed(path)
        self.tell(fail_writes=[[1, "applied-timeout"]], list_lag=3)          # the run's own reading before the write, and the two after it, do not show the new issue
        status, out = self.confirm(path, code)
        self.assertEqual(status, 0, out)
        self.assertIn("     Read 3 times afterwards: an issue with the key IS THERE.", out)
        self.assertEqual(self.with_key(), [4])
        self.fresh()
        code = self.previewed(path)
        self.tell(fail_writes=[[1, "applied-timeout"]], list_lag=9)          # behind for longer than the tool waits
        status, out = self.confirm(path, code)
        self.assertEqual(status, 3, out)
        self.assertEqual(self.with_key(), [4])          # it IS there: the tool could not see it, said it did not know, and sent nothing more
        self.assertEqual(len(self.writes()), 1)
        self.tell(list_lag=0)
        status, out = self.preview(path)                 # later, the list has caught up: the issue is found, and is not made again
        self.assertIn("  1. THE ISSUE      ALREADY THERE: issue #4", out)
        code2 = re.search(r"Fingerprint of this preview: ([0-9a-f]{12})", out).group(1)
        self.assertEqual(self.confirm(path, code2)[0], 0)
        self.assertEqual((self.with_key(), len(self.issues())), ([4], 4))

    def test_the_run_is_killed_after_a_write(self):
        real = w.read_one

        def killed(*args):
            raise KeyboardInterrupt
        path = self.request()
        code = self.previewed(path)
        w.read_one = killed
        self.addCleanup(setattr, w, "read_one", real)
        status, out = self.confirm(path, code)
        self.assertEqual(status, 3, out)
        self.assertIn("A WRITE WAS SENT, AND THE RUN WAS THEN INTERRUPTED.", out)
        w.read_one = real
        self.assertEqual(self.key_record()["issue"], 4)          # written down as soon as GitHub answered, before anything else
        code2 = self.previewed(path)
        self.assertEqual(self.confirm(path, code2)[0], 0)
        self.assertEqual((self.with_key(), len(self.issues())), ([4], 4))


class WhenItCannotTell(Base):
    def made(self):
        path, code, status, out = self.go("--stop-after", "issue")
        self.assertEqual(status, 4, out)
        return path

    def test_two_issues_carry_the_key(self):
        path = self.made()
        self.edit("copy", 4)
        self.refused(self.preview(path), "2 ISSUES CARRY THE KEY %s: numbers #4, #5." % KEY, wrote=1)

    def test_the_mark_was_taken_off_or_the_issue_is_gone(self):
        path = self.made()
        self.edit("unmark", 4)
        out = self.refused(self.preview(path), "THIS STATE FOLDER REMEMBERS THAT THE KEY %s BECAME ISSUE #4, AND THAT ISSUE NO LONGER CARRIES THE MARK. No second issue is made." % KEY, wrote=1)
        self.assertIn("Put the last line back by hand (%s)" % MARK, out)
        self.edit("delete", 4)
        self.refused(self.preview(path), "BECAME ISSUE #4, AND THAT ISSUE IS NOT THERE NOW. No second issue is made.", wrote=1)
        self.assertEqual(len(self.issues()), 3)

    def test_the_mark_was_taken_off_and_there_is_no_local_record(self):
        path = self.made()
        self.edit("unmark", 4)
        shutil.rmtree(os.path.join(self.state, "keys"))
        self.refused(self.preview(path), "AN OPEN ISSUE WITH THIS TITLE AND NO KEY IS ALREADY THERE: #4.", wrote=1)

    def test_an_open_issue_with_the_same_title_and_no_key(self):
        path = self.request()
        self.edit("new-issue", 0, BASE["title"])
        out = self.refused(self.preview(path), "AN OPEN ISSUE WITH THIS TITLE AND NO KEY IS ALREADY THERE: #4. It may be an earlier attempt at this write, or someone else's issue.")
        self.edit("close", 4)          # a closed one does not stand in the way
        self.assertEqual(self.preview(path)[0], 0)

    def test_the_key_is_on_an_issue_that_is_not_this_writes(self):
        path = self.request()
        self.edit("retext", 1, "Typed in by someone else.\n\n" + MARK)          # issue 1 is alice's
        self.refused(self.preview(path), "THE KEY %s IS ON ISSUE #1, WHICH THIS ACCOUNT DID NOT OPEN." % KEY)
        self.edit("retext", 1, "Made-up text of number 1.")
        self.edit("retext", 3, MARK)                                             # number 3 is a pull request
        self.refused(self.preview(path), "THE KEY %s IS ON #3, WHICH IS A PULL REQUEST." % KEY)
        self.edit("retext", 3, "x")
        self.edit("retext", 2, TEXT)                                             # issue 2 is the account's, and closed
        self.edit("retitle", 2, BASE["title"])
        self.refused(self.preview(path), "THE KEY %s IS ON ISSUE #2, WHICH IS CLOSED." % KEY)

    def test_the_key_survives_an_edit_and_the_issue_is_not_made_again(self):
        path = self.made()
        self.edit("add-text", 4, "A line somebody added by hand.")
        self.refused(self.preview(path), "THE KEY %s IS ON ISSUE #4, AND ITS TEXT IS NOT WHAT THE REQUEST ASKS." % KEY, wrote=1)
        self.edit("retitle", 4, "Export the made-up report as PDF, please")
        out = self.refused(self.preview(path), "THE KEY %s IS ON ISSUE #4, AND ITS TITLE AND ITS TEXT ARE NOT WHAT THE REQUEST ASKS." % KEY, wrote=1)
        self.assertIn("The key was found, so no second issue is made. The issue is not written over either.", out)
        edited = dict(BASE, title="Export the made-up report as PDF, please", body="A line somebody added by hand.\n\n" + BASE["body"])
        code = self.previewed(self.request(edited))          # the request is made to agree with the issue: the rest is then done, on the same issue
        status, out = self.confirm(path, code)
        self.assertEqual(status, 0, out)
        self.assertEqual((self.with_key(), len(self.issues())), ([4], 4))
        self.assertEqual(self.issues()["4"]["body"], "A line somebody added by hand.\n\n" + TEXT)          # not written over

    def test_the_local_record_and_github_disagree_or_the_record_cannot_be_read(self):
        path = self.made()
        name = os.listdir(os.path.join(self.state, "keys"))[0]
        record = self.key_record()
        with open(os.path.join(self.state, "keys", name), "w") as f:
            json.dump(dict(record, issue=2), f)
        self.refused(self.preview(path), "THE KEY %s IS ON ISSUE #4, AND THIS STATE FOLDER REMEMBERS IT AS ISSUE #2." % KEY, wrote=1)
        with open(os.path.join(self.state, "keys", name), "w") as f:
            f.write("{not json")
        self.refused(self.preview(path), "this state folder's record of the key %s cannot be read." % KEY, wrote=1)

    def test_comments_that_carry_the_key(self):
        path, code, status, out = self.go()
        mine = self.comments()[0]["id"]
        self.edit("comment", 4, "Someone else's.\n\n<!-- gtq-write-key: %s comment -->" % KEY)
        status, out = self.preview(path)
        self.assertEqual(status, 0, out)
        self.assertIn("  A comment by another account carries the key's mark (comment id %d). It is not counted" % self.comments()[1]["id"], out)
        self.assertIn("  3. THE COMMENT    ALREADY THERE: comment id %d carries the key, and this account posted it. It is not posted again." % mine, out)
        self.edit("edit-comment", mine, "Edited by hand.")
        status, out = self.preview(path)
        self.assertIn("comment id %d carries the key, and this account posted it. ITS TEXT IS NOT WHAT THE REQUEST ASKS: it was edited, and it is left as it is." % mine, out)
        fake = self.fake()
        fake.comments.append({"id": 800999, "repo": REPO, "issue": 4, "user": fg.ME, "body": NOTE})
        fake.save(self.fake_path)
        self.refused(self.preview(path), "2 COMMENTS ON ISSUE #4 CARRY THE KEY: ids %d, 800999." % mine, wrote=3)

    def test_a_list_that_cannot_be_read_whole(self):
        fake = self.fake()
        for n in range(4, 1004):
            fake.issues[REPO][str(n)] = {"id": 700000 + n, "title": "Made-up issue %d" % n, "state": "closed", "user": fg.ALICE, "pull": False, "body": "x", "labels": []}
        fake.save(self.fake_path)
        self.refused(self.preview(self.request()), "there are 1000 or more of the repository's issues, which is as many as this workflow reads")
        self.fresh()
        fake = self.fake()
        fake.issues[REPO]["2"]["body"] = 7
        fake.save(self.fake_path)
        self.refused(self.preview(self.request()), "GitHub's list of the repository's issues holds one that could not be read")

    def test_the_key_is_found_on_the_second_page_of_a_long_list(self):
        fake = self.fake()
        for n in range(4, 180):
            fake.issues[REPO][str(n)] = {"id": 700000 + n, "title": "Made-up issue %d" % n, "state": "closed", "user": fg.ALICE, "pull": False, "body": "x", "labels": []}
        fake.issues[REPO]["180"] = {"id": 700180, "title": BASE["title"], "state": "open", "user": fg.ME, "pull": False, "body": TEXT, "labels": []}
        fake.save(self.fake_path)
        status, out = self.preview(self.request())
        self.assertIn("  1. THE ISSUE      ALREADY THERE: issue #180", out)


class TheConfirmation(Base):
    def test_the_four_refusals_with_nothing_written(self):
        path = self.request()
        code = self.previewed(path)
        self.refused(self.confirm(path, None), "no confirmation was given. A confirmation names the fingerprint of the preview it approves, and there is no way to write without one")
        self.refused(self.confirm(path, code, who=None), "no confirmation was given. A confirmation gives the name of the person confirming")
        self.refused(self.confirm(path, code, who="someone@example.com"), "the confirming person's name must be short plain text")
        for bad in ("abc", "g" * 12, code + "0"):
            self.refused(self.confirm(path, bad), "a fingerprint is 12 characters")
        self.refused(self.confirm(path, "0" * 12), "there is no preview with the fingerprint 000000000000")
        asked = len(self.fake().log)
        changed = self.request(dict(BASE, comment="Another made-up note."))
        self.refused(self.confirm(changed, code), "the change is not the one that was previewed: the request is not the file the preview showed")
        self.assertEqual(len(self.fake().log), asked)
        self.refused(self.confirm(self.request(BASE, "other.json"), code), "the preview %s was made for another request file" % code)
        self.request()
        self.refused(self.confirm(path, code, "--pretend-minutes-later", "16"), "this preview is too old. It was made 16 minutes ago and the limit is 15")
        self.refused(self.confirm(path, code, allow=os.path.join(FIX, "empty-allowlist.json")), "is not on the sandbox allowlist (empty-allowlist.json)")
        same = self.request({"sandbox_repositories": [REPO, fg.TEAM]}, "allow.json")
        self.refused(self.confirm(path, code, allow=same), "the change is not the one that was previewed: the allowlist file is not the one the preview used")
        self.assertEqual((self.with_key(), len(self.issues())), ([], 3))
        self.assertFalse(os.path.isdir(os.path.join(self.state, "runs")))
        status, out = self.confirm(path, code, "--pretend-minutes-later", "14")          # 14, not 15: a second may pass between the preview and this line
        self.assertEqual(status, 0, out)
        self.assertEqual(run_names(self.state), [code + ".json"])

    def test_what_changed_at_github_since_the_preview_stops_the_write(self):
        for edit, words in ((("new-issue", 0, "Another made-up issue"), "THE REPOSITORY HAS CHANGED SINCE THE PREVIEW"), (("comment", 1, "A made-up comment"), "THE REPOSITORY HAS CHANGED SINCE THE PREVIEW"),
                            (("new-issue", 0, BASE["title"]), "AN OPEN ISSUE WITH THIS TITLE AND NO KEY IS ALREADY THERE"), (("drop-label", 0, "enhancement"), "THE LABEL \"enhancement\" IS NOT IN THE REPOSITORY"),
                            (("retext", 2, TEXT), "THE KEY %s IS ON ISSUE #2" % KEY)):
            self.fresh()
            path = self.request()
            code = self.previewed(path)
            self.edit(*edit)
            self.refused(self.confirm(path, code), words)
        self.fresh()
        path, code, status, out = self.go("--stop-after", "issue")
        code2 = self.previewed(path)
        self.edit("label", 4, "documentation")          # one of the labels is put on by hand after the second preview
        self.refused(self.confirm(path, code2), "THE STEPS ARE NOT AS THE PREVIEW SHOWED. Then: issue #4 there, labels to add documentation, enhancement, comment to do. Now: issue #4 there, labels to add enhancement, comment to do", wrote=1)

    def test_what_changes_during_the_run_is_caught_before_the_next_step(self):
        path = self.request()
        code = self.previewed(path)
        self.tell(on_write=["close", 2])                                  # harmless: another issue
        self.assertEqual(self.confirm(path, code)[0], 0)
        self.fresh()
        code = self.previewed(path)
        self.tell(fail_writes=[], on_write=None)
        real = w.read_one
        seen = []

        def then_closed(conn, repository, number):
            seen.append(number)
            if len(seen) == 2:                                            # after the issue is read back, and before the labels
                self.edit_live(conn, "close", 4)
            return real(conn, repository, number)
        w.read_one = then_closed
        self.addCleanup(setattr, w, "read_one", real)
        status, out = self.confirm(path, code)
        self.assertEqual(status, 2, out)
        self.assertIn("A PERSON NEEDS TO LOOK: read just before the labels, issue #4 is closed, gone, or no longer carries the key. Nothing more is sent.", out)
        self.assertEqual(len(self.writes()), 1)

    def edit_live(self, conn, *what):
        conn._get.__self__.edit(*what)          # the made-up GitHub this run is talking to

    def test_an_altered_preview_a_claim_and_too_many_writes(self):
        path = self.request()
        code = self.previewed(path)
        saved = self.record("previews", code)
        saved["proposal"]["steps"]["labels"] = []
        with open(os.path.join(self.state, "previews", code + ".json"), "w") as f:
            json.dump(saved, f)
        self.refused(self.confirm(path, code), "the saved preview %s has been altered since it was made" % code)
        os.remove(os.path.join(self.state, "previews", code + ".json"))
        code = self.previewed(path)
        os.makedirs(os.path.join(self.state, "claims"), exist_ok=True)
        claim = os.path.join(self.state, "claims", w.sha_of(REPO.lower())[:12] + "-" + KEY)          # the claim is on the key in the repository, whatever the request file is called
        with open(claim, "w") as f:
            f.write("%s|someone-else" % w.stamp(w.now_utc()))
        self.refused(self.confirm(path, code), "another run is confirming this request at this moment")
        self.refused(self.confirm(self.request(BASE, "other-name.json"), self.previewed(self.request(BASE, "other-name.json"))), "another run is confirming this request at this moment")
        os.remove(claim)
        for n in range(1, 4):
            data = dict(BASE, key="made-up-key-%d" % n, title="Made-up title %d" % n)
            p = self.request(data, "r%d.json" % n)
            self.assertEqual(self.confirm(p, self.previewed(p))[0], 0)
        p = self.request(dict(BASE, key="made-up-key-4", title="Made-up title 4"), "r4.json")
        self.refused(self.confirm(p, self.previewed(p)), "THIS WOULD BE ISSUE NUMBER 4 ASKED FOR FROM THIS STATE FOLDER IN 10 MINUTES, and the limit is 3.", wrote=9)

    def test_two_previews_in_one_second_are_not_one_fingerprint_for_two_things(self):
        import datetime
        real = w.now_utc
        w.now_utc = lambda: datetime.datetime(2026, 12, 1, 12, 0, 0)
        self.addCleanup(setattr, w, "now_utc", real)
        path = self.request()
        self.previewed(path)
        out = self.refused(self.preview(path), "a preview of exactly this was made in this same second. Wait a second and preview again")
        self.assertNotIn("PREVIEW. Nothing has been written.", out)

    def test_a_real_write_needs_a_person_at_a_terminal_and_a_token(self):
        os.environ.pop("GITHUB_TOKEN", None)
        code, out = self.run_w("preview", "--source", "live", "--request", self.request(), "--allowlist", ALLOW, "--state", self.state)
        self.assertEqual(code, 1)
        self.assertIn("the environment variable GITHUB_TOKEN is not set", out)
        code, out = self.run_w("confirm", "--source", "live", "--request", self.request(), "--allowlist", ALLOW, "--state", self.state, "--fingerprint", "0" * 12, "--confirmed-by", WHO)
        self.assertEqual(code, 1)
        self.assertIn("a real write is confirmed by a person at a terminal", out)

    def test_places_that_are_refused_before_anything_is_asked(self):
        path = self.request()
        for option, place, words in (("--log", os.path.join(self.dir, "p.md"), "its name does not end in .txt"), ("--log", os.path.join(self.state, "p.txt"), "it is inside the state folder"),
                                     ("--log", os.path.join(SKILL, "p.txt"), "it is inside the tool's own folder"), ("--log", os.path.join(self.dir, "none", "p.txt"), "its folder is not there")):
            code, out = self.preview(path, option, place)
            self.assertEqual(code, 1, out)
            self.assertIn(words, out)
            self.assertFalse(os.path.exists(place))
        mine = os.path.join(self.dir, "notes.txt")
        with open(mine, "w") as f:
            f.write("My own notes.\n")
        code, out = self.preview(path, "--log", mine)
        self.assertIn("a file is already there, and it does not begin as this tool's own file of that kind begins", out)
        with open(mine) as f:
            self.assertEqual(f.read(), "My own notes.\n")
        self.assertEqual(self.fake_path and os.path.exists(self.fake_path), False)


class GapsFoundByPlantingBugs(Base):
    """Each of these was added because a bug planted in a copy of the tool was not noticed by the tests above."""

    def after(self, ending, then):
        """The made-up GitHub does a write to a path with this ending and answers as usual, and then something else is true."""
        real = fg.FakeGitHub.apply

        def apply(fake, path, body):
            answer = real(fake, path, body)
            if path.endswith(ending):
                then(fake)
            return answer
        fg.FakeGitHub.apply = apply
        self.addCleanup(setattr, fg.FakeGitHub, "apply", real)

    def test_an_issue_that_is_not_what_was_sent(self):
        self.after("/issues", lambda fake: fake.issues[REPO]["4"].update(title="Something else"))
        path, code, status, out = self.go()
        self.assertEqual(status, 2, out)
        self.assertIn("A PERSON NEEDS TO LOOK: issue #4 was made, and read back it is not what was sent", out)
        self.assertEqual(len(self.writes()), 1)

    def test_the_comment_is_there_by_the_time_its_step_comes(self):
        self.after("/labels", lambda fake: fake.comments.append({"id": 800777, "repo": REPO, "issue": 4, "user": fg.ME, "body": NOTE}))
        path, code, status, out = self.go()
        self.assertEqual(status, 0, out)
        self.assertIn("Step 3 of 3 (the comment): NOT SENT. Read just before it, comment id 800777 already carries the key.", out)
        self.assertEqual([row[1] for row in self.writes()], [ISSUES, LABELS])
        self.assertEqual(len(self.comments()), 1)

    def test_two_comments_are_there_by_the_time_its_step_comes(self):
        self.after("/labels", lambda fake: fake.comments.extend({"id": 800770 + n, "repo": REPO, "issue": 4, "user": fg.ME, "body": NOTE} for n in (1, 2)))
        path, code, status, out = self.go()
        self.assertEqual(status, 2, out)
        self.assertIn("A PERSON NEEDS TO LOOK: read just before the comment, 2 comments on issue #4 carry the key. Nothing more is sent.", out)
        self.assertEqual(len(self.writes()), 2)

    def went(self, then, words):
        self.fresh()
        self.after("/comments", then)
        path, code, status, out = self.go()
        self.assertEqual(status, 2, out)
        self.assertIn(words, out)
        self.assertIn("A PERSON NEEDS TO LOOK: the steps were accepted, and the repository does not read back as asked.", out)
        self.assertNotIn("ALL DONE", out)
        self.assertEqual(self.record("runs", code)["status"], "written, and NOT READ BACK AS ASKED")
        return out

    def test_someone_elses_new_issue_at_that_moment_is_not_this_writes_failure(self):
        self.after("/comments", lambda fake: fake.edit("new-issue", 0, "Opened by someone at that very moment"))
        result = os.path.join(self.dir, "r.md")
        path, code, status, out = self.go("--result", result)
        self.assertEqual(status, 0, out)
        self.assertIn("  issues in the list now that were not there before this run: #4, #5. Of those, opened by this account with this title: #4. This run made 1: yes", out)
        self.assertTrue(os.path.exists(result))

    def test_the_last_read_back_sees_a_second_issue_of_this_accounts_with_the_title(self):
        out = self.went(lambda fake: fake.edit("new-issue-mine", 0, BASE["title"]), "Of those, opened by this account with this title: #4, #5. This run made 1: NO")
        self.assertIn("  exactly one issue of the repository carries the key: #4: yes", out)

    def test_the_last_read_back_sees_a_second_issue_with_the_key(self):
        out = self.went(lambda fake: fake.edit("copy", 4), "  exactly one issue of the repository carries the key: #4, #5: NO")

    def test_the_last_read_back_sees_a_label_that_is_gone(self):
        out = self.went(lambda fake: fake.edit("unlabel", 4, "enhancement"), "  the issue has every label asked for: \"documentation\", \"enhancement\": NO")
        self.assertIn("  exactly one issue of the repository carries the key: #4: yes", out)
        self.assertIn("This run made 1: yes", out)


class FoundByTheIndependentReaders(Base):
    """Each of these was added because an independent reader of the tool showed the fault it now tests for."""

    def break_once(self, name, when, error):
        """The tool's own function `name` raises `error` the `when`-th time it is called, and works before and after."""
        real, calls = getattr(w, name), []

        def broken(*args, **kwargs):
            calls.append(1)
            if len(calls) == when:
                raise error
            return real(*args, **kwargs)
        setattr(w, name, broken)
        self.addCleanup(setattr, w, name, real)
        return lambda: setattr(w, name, real)

    def test_word_is_left_before_the_request_to_make_the_issue_leaves(self):
        for error, exit_code in ((KeyboardInterrupt(), 3), (OSError("the network is down"), 2)):
            self.fresh()
            path = self.request()
            code = self.previewed(path)
            unused = self.previewed_later(path)
            mend = self.break_once("read_one", 1, error)          # the issue is made, and the first read after it never comes back
            self.tell(list_lag=20)                                 # and the list of issues does not show the new issue
            status, out = self.confirm(path, code)
            mend()
            self.assertEqual(status, exit_code, out)
            self.assertEqual(self.with_key(), [4])
            record = self.key_record()
            self.assertEqual((record["status"], record["issue"], record["pending"], record["runs"]), ("issue made", 4, None, [code]))          # written as soon as GitHub answered, before anything was read
            self.refused(self.confirm(path, unused), "GITHUB'S ANSWERS DO NOT AGREE", wrote=1)          # a preview made before it cannot be used to make a second
            status, out = self.preview(path)
            self.assertEqual(status, 1, out)
            self.assertIn("GITHUB'S ANSWERS DO NOT AGREE: issue #4 carries the key %s when it is read alone, and the list of the repository's issues, read a moment before, does not show it." % KEY, out)
            self.tell(list_lag=0)
            code2 = self.previewed(path)
            self.assertEqual(self.confirm(path, code2)[0], 0)
            self.assertEqual((self.with_key(), len(self.issues())), ([4], 4))

    def previewed_later(self, path):
        return self.previewed(path)          # the tests' clock has moved on, so this is another preview of the same thing

    def test_a_run_killed_as_it_sends_the_request_to_make_the_issue(self):
        path = self.request()
        code = self.previewed(path)
        unused = self.previewed(path)
        real = fg.FakeGitHub.write

        def killed(fake, method, path_, body=None):
            real(fake, method, path_, body)
            raise KeyboardInterrupt
        fg.FakeGitHub.write = killed
        self.addCleanup(setattr, fg.FakeGitHub, "write", real)
        status, out = self.confirm(path, code)
        fg.FakeGitHub.write = real
        self.assertEqual(status, 3, out)
        self.assertIn("IT IS NOT KNOWN WHETHER A WRITE HAPPENED: A WRITE WAS SENT, AND THE RUN WAS THEN INTERRUPTED.", out)
        self.assertEqual(self.key_record(), {"key": KEY, "issue": None, "status": "not known", "runs": [code], "pending": "issue"})
        self.tell(list_lag=5)                                  # the issue is there, and the list does not show it yet
        self.refused(self.confirm(path, unused), "THIS STATE FOLDER'S RECORD OF THE KEY HAS CHANGED SINCE THE PREVIEW: another run wrote for this key, or sent a write whose outcome is not known", wrote=1)
        self.assertEqual(self.with_key(), [4])                 # the preview made before the kill could not be used to make a second issue
        fake = self.fake()
        del fake.issues[REPO]["4"]                             # and suppose it did not go through
        fake.save(self.fake_path)
        status, out = self.preview(path)
        self.assertEqual(status, 0, out)
        self.assertIn("AN EARLIER RUN SENT THE REQUEST TO MAKE THIS ISSUE, AND IT IS NOT KNOWN WHAT BECAME OF IT: no answer came, or the run was stopped at that moment.", out)

    def test_a_comment_whose_answer_never_came_is_warned_of(self):
        path = self.request()
        code = self.previewed(path)
        self.tell(fail_writes=[[3, "timeout"]])
        status, out = self.confirm(path, code)
        self.assertEqual(status, 3, out)
        self.assertEqual((self.key_record()["pending"], self.key_record()["status"]), ("comment", "issue made"))
        status, out = self.preview(path)
        self.assertIn("AN EARLIER RUN SENT THE COMMENT, AND IT IS NOT KNOWN WHAT BECAME OF IT", out)
        self.assertIn("CONFIRMING THIS WOULD POST A SECOND COMMENT.", out)
        self.assertIn("; and THE COMMENT WAS SENT, AND IT IS NOT KNOWN WHAT BECAME OF IT.", out)
        self.fresh()
        code = self.previewed(path)
        self.tell(fail_writes=[[2, "timeout"]])
        self.assertEqual(self.confirm(path, code)[0], 3)
        self.assertEqual(self.key_record()["pending"], "labels")
        status, out = self.preview(path)
        self.assertIn("An earlier run sent the labels, and it is not known what became of them.", out)
        self.assertEqual(self.confirm(path, re.search(r"Fingerprint of this preview: ([0-9a-f]{12})", out).group(1))[0], 0)
        self.assertEqual(self.key_record()["pending"], None)

    def test_a_write_that_is_all_there_and_was_never_read_back_can_still_be_recorded(self):
        path = self.request()
        code = self.previewed(path)
        mend = self.break_once("read_everything", 2, KeyboardInterrupt())          # the run is stopped as it begins its last read-back
        result = os.path.join(self.dir, "r.md")
        status, out = self.confirm(path, code, "--result", result)
        mend()
        self.assertEqual(status, 3, out)
        self.assertFalse(os.path.exists(result))
        self.assertEqual(len(self.writes()), 3)
        status, out = self.preview(path)
        self.assertEqual(status, 0, out)
        self.assertTrue(out.startswith("PREVIEW. Nothing has been written."), out)
        self.assertIn("EVERY STEP IS ALREADY THERE, AND THIS STATE FOLDER HAS NO RECORD THAT THE WHOLE WRITE WAS READ BACK", out)
        self.assertIn("  CONFIRMING THIS PREVIEW SENDS NOTHING.", out)
        code2 = re.search(r"Fingerprint of this preview: ([0-9a-f]{12})", out).group(1)
        status, out = self.confirm(path, code2, "--result", result)
        self.assertEqual(status, 0, out)
        for words in ("Step 1 of 3 (the issue): NOT SENT.", "Step 2 of 3 (the labels): NOT SENT.", "Step 3 of 3 (the comment): NOT SENT.", "(none: only the read-back and the record)", "ALL DONE: issue #4"):
            self.assertIn(words, out)
        self.assertEqual(len(self.writes()), 3)
        self.assertTrue(os.path.exists(result))
        self.assertEqual(self.key_record()["status"], "complete")
        status, out = self.preview(path)
        self.assertTrue(out.startswith("NOTHING TO DO."), out)
        self.assertNotIn("Fingerprint of this preview", out)

    def test_spaces_at_line_ends_and_line_ends_of_another_kind_are_not_an_edit(self):
        path, code, status, out = self.go("--stop-after", "issue")
        for body in (TEXT + "\n", TEXT.replace("\n", "\r\n"), TEXT.replace("\n", "\r"), TEXT.replace("made-up request.", "made-up request.  "), "\n" + TEXT, TEXT.replace("\n\n" + MARK, "\n\n\n" + MARK + "  \n"), TEXT.replace("\n\n" + MARK, "\n" + MARK)):
            fake = self.fake()
            fake.issues[REPO]["4"]["body"] = body
            fake.save(self.fake_path)
            status, out = self.preview(path)
            self.assertEqual(status, 0, repr(body) + out)
            self.assertIn("  1. THE ISSUE      ALREADY THERE: issue #4", out)
        fake = self.fake()
        fake.issues[REPO]["4"]["body"] = TEXT.replace("It has two lines.", "It has three lines.")
        fake.save(self.fake_path)
        out = self.refused(self.preview(path), "AND ITS TEXT IS NOT WHAT THE REQUEST ASKS.", wrote=1)
        self.assertIn("In the text, they differ first at line 2 (the issue has 3 lines there, the request 3). Spaces at the ends of lines, and blank lines, are not counted.", out)
        self.assertNotIn("three lines", out)          # the edit itself is not quoted

    def test_an_issue_that_github_stores_with_a_line_end_added_is_still_this_writes(self):
        real = fg.FakeGitHub.apply

        def apply(fake, path, body):
            answer = real(fake, path, body)
            if path.endswith("/issues"):
                fake.issues[REPO]["4"]["body"] += "\n"
            return answer
        fg.FakeGitHub.apply = apply
        self.addCleanup(setattr, fg.FakeGitHub, "apply", real)
        path, code, status, out = self.go()
        self.assertEqual(status, 0, out)

    def test_an_open_issue_with_the_same_title_and_another_key_is_another_write(self):
        path, code, status, out = self.go()
        other = self.request(dict(BASE, key="pdf-export-test-2"), "second.json")
        status, out = self.preview(other)
        self.assertEqual(status, 0, out)
        self.assertIn("  1. THE ISSUE      TO DO.", out)

    def test_resuming_one_write_is_not_making_many(self):
        path = self.request()
        for n in range(4):
            code = self.previewed(path)
            self.tell(fail_writes=[[1 if n else 2, 500]])
            self.assertEqual(self.confirm(path, code)[0], 3, n)
        with open(os.path.join(self.state, "runs", "half-written.json.123.tmp"), "w") as f:
            f.write("{")                                 # a file left by a run that was killed as it saved
        code = self.previewed(path)
        status, out = self.confirm(path, code)
        self.assertEqual(status, 0, out)
        self.assertIn("issues asked for from this state folder in the last 10 minutes, by its own records: 1, and the limit is 3. This run asks for none: ok", out)
        self.assertEqual((self.with_key(), len(self.issues())), ([4], 4))

    def test_the_issue_is_deleted_as_its_labels_are_sent(self):
        path = self.request()
        code = self.previewed(path)
        self.tell(fail_writes=[[2, 404]])
        real = fg.FakeGitHub.write

        def gone(fake, method, path_, body=None):
            if path_.endswith("/labels"):
                del fake.issues[REPO]["4"]
            return real(fake, method, path_, body)
        fg.FakeGitHub.write = gone
        self.addCleanup(setattr, fg.FakeGitHub, "write", real)
        status, out = self.confirm(path, code)
        self.assertEqual(status, 2, out)
        self.assertIn("ISSUE #4 WAS MADE BY THIS WRITE, AND IT IS NOT THERE NOW", out)
        self.assertNotIn("it offers the labels and the comment alone", out)

    def test_the_owners_name_inside_a_longer_word_is_not_saved(self):
        allow = self.request({"sandbox_repositories": [REPO]}, "made-up-orgs-allow.json")
        path = self.request(dict(BASE, title="What made-up-orgs want from Made-Up-Org2"), "xmade-up-org2.json")
        log = os.path.join(self.dir, "p.txt")
        code, out = self.preview(path, "--log", log, allow=allow)
        self.assertEqual(code, 0, out)
        with open(log, encoding="utf-8") as f:
            saved = f.read()
        self.assertNotIn("made-up-org", saved.lower())
        self.assertIn("       | What [owner]s want from [owner]2", saved)
        self.assertIn("       | What made-up-orgs want from Made-Up-Org2", out)          # on screen it is as it will be published

    def test_a_tab_in_the_text_is_accepted(self):
        self.assertEqual(self.preview(self.request(dict(BASE, body="A line.\n\tAn indented line.")))[0], 0)
        self.refused(self.preview(self.request(dict(BASE, title="A\ttitle"))), "'title' is 1 to 200")


    def test_a_refusal_after_a_write_is_never_reported_as_nothing_written(self):
        path = self.request()
        code = self.previewed(path)
        real = fg.FakeGitHub.write

        def gone(fake, method, path_, body=None):
            answer = real(fake, method, path_, body)
            if path_.endswith("/labels"):
                fake.repos[REPO]["archived"] = True          # after the labels, every read of the repository would refuse a new write; and the issue is closed
                fake.issues[REPO]["4"]["state"] = "closed"
            return answer
        fg.FakeGitHub.write = gone
        self.addCleanup(setattr, fg.FakeGitHub, "write", real)
        status, out = self.confirm(path, code)
        self.assertEqual(status, 2, out)
        self.assertIn("A PERSON NEEDS TO LOOK:", out)
        self.assertNotIn("REFUSED:", out)
        self.assertNotIn("Nothing has been written.", out)
        fg.FakeGitHub.write = real
        self.fresh()                                           # and a reading that cannot be used, after the issue is made: in itself a refusal
        code = self.previewed(path)
        real_get = fg.FakeGitHub.get

        def unreadable(fake, path_, params=None):
            if path_.endswith("/comments") and fake.writes:
                return 500, {}, {}
            return real_get(fake, path_, params)
        fg.FakeGitHub.get = unreadable
        self.addCleanup(setattr, fg.FakeGitHub, "get", real_get)
        status, out = self.confirm(path, code)
        fg.FakeGitHub.get = real_get
        self.assertEqual(status, 2, out)
        self.assertIn("A PERSON NEEDS TO LOOK: a write was sent, and a step after it could not be done: GitHub did not give the issue's comments", out)
        self.assertNotIn("REFUSED:", out)
        self.assertNotIn("Nothing has been written.", out)
        self.assertEqual(len(self.writes()), 2)
        for failure, words in (((429, {"retry-after": "5"}, {}), "after a write was sent, a read was refused"), (OSError("down"), "after a write was sent, a read failed")):
            def get(path_, params=None, failure=failure):
                if isinstance(failure, Exception):
                    raise failure
                return failure
            conn = w.Connection(get, lambda *a: (201, {}, {}))
            conn.write("POST", ISSUES, {"title": "t", "body": MARK})
            with self.assertRaises(w.NeedsLooking) as caught:
                conn.get("/user")
            self.assertIn(words, str(caught.exception))
            fresh = w.Connection(get, None)
            with self.assertRaises(w.Refused) as caught:          # with nothing sent, the same failure is a plain refusal
                fresh.get("/user")
            self.assertNotIsInstance(caught.exception, w.NeedsLooking)
        with self.assertRaises(w.Refused) as caught:
            w.Connection(lambda *a: (302, {}, {}), None).get("/user")
        self.assertIn("redirected", str(caught.exception))

    def test_a_key_is_not_taken_for_a_longer_key_or_for_another_keys_comment(self):
        longer = "<!-- gtq-write-key: %s0 -->" % KEY
        fake = self.fake()
        fake.issues[REPO]["4"] = {"id": 700004, "title": "Another made-up title", "state": "open", "user": fg.ME, "pull": False, "body": "x\n\n" + longer, "labels": []}
        fake.save(self.fake_path)
        path, code, status, out = self.go("--stop-after", "labels")
        self.assertEqual(status, 4, out)
        self.assertEqual(self.with_key(), [5])
        fake = self.fake()
        fake.comments.append({"id": 800900, "repo": REPO, "issue": 5, "user": fg.ME, "body": "Another write's.\n\n<!-- gtq-write-key: %s0 comment -->" % KEY})
        fake.save(self.fake_path)
        status, out = self.preview(path)
        self.assertIn("  3. THE COMMENT    TO DO.", out)

    def test_an_issue_with_the_key_that_appears_after_a_lost_answer_must_be_this_accounts_and_the_only_one(self):
        for who, words in ((fg.ALICE, "an issue with the key has appeared, #4, and this account did not open it"), (None, "2 issues carry the key now: #4, #5")):
            self.fresh()
            path = self.request()
            code = self.previewed(path)
            real = fg.FakeGitHub.write

            def lost(fake, method, path_, body=None, who=who):
                real(fake, method, path_, body)
                if who:
                    fake.issues[REPO]["4"]["user"] = who
                else:
                    fake.edit("copy", 4)
                raise TimeoutError("made up")
            fg.FakeGitHub.write = lost
            try:
                status, out = self.confirm(path, code)
            finally:
                fg.FakeGitHub.write = real
            self.assertEqual(status, 2, out)
            self.assertIn(words, out)
            self.assertEqual(len(self.writes()), 1)

    def test_the_list_of_requests_the_tool_prints_is_the_list_the_made_up_github_received(self):
        path = self.request()
        code = self.previewed(path)
        seen = len(self.fake().log)
        status, out = self.confirm(path, code)
        received = ["  %s %s" % (method, path_) for method, path_ in self.fake().log[seen:]]
        printed = out.split("Requests sent to GitHub: ")[-1].split("\n")[1:1 + len(received) + 1]
        self.assertEqual(printed[:len(received)], received)
        self.assertEqual(printed[len(received)], "")
        self.assertIn("Requests sent to GitHub: %d. Kinds: GET, POST." % len(received), out)
        self.assertEqual(sum(1 for row in received if row.startswith("  POST")), 3)

    def test_word_is_on_disk_before_each_request_leaves(self):
        path = self.request()
        code = self.previewed(path)
        seen = []
        real = fg.FakeGitHub.write

        def look(fake, method, path_, body=None):
            seen.append((self.record("previews", code)["state"], self.record("runs", code)["sent"], self.key_record()["pending"]))
            return real(fake, method, path_, body)
        fg.FakeGitHub.write = look
        self.addCleanup(setattr, fg.FakeGitHub, "write", real)
        self.assertEqual(self.confirm(path, code)[0], 0)
        self.assertEqual(seen, [("writing", True, "issue"), ("writing", True, "labels"), ("writing", True, "comment")])
        self.assertEqual(self.key_record()["pending"], None)

    def test_a_run_whose_claim_was_taken_does_not_write(self):
        path = self.request()
        code = self.previewed(path)
        real = w.holds
        w.holds = lambda claim: False
        self.addCleanup(setattr, w, "holds", real)
        self.refused(self.confirm(path, code), "this run's claim on the request was taken by another run. Nothing was sent")

    def test_a_preview_dated_in_the_future_and_a_repository_that_answers_under_another_name(self):
        path = self.request()
        code = self.previewed(path)
        saved = self.record("previews", code)
        saved["made_at"] = "2099-01-01 00:00:00 UTC"
        saved["fingerprint"] = w.fingerprint_of(saved["proposal"], saved["made_at"])
        later = saved["fingerprint"][:12]
        with open(os.path.join(self.state, "previews", later + ".json"), "w", encoding="utf-8") as f:
            json.dump(saved, f)
        self.refused(self.confirm(path, later), "the preview %s is dated later than the clock says it is now" % later)
        real = fg.FakeGitHub.get

        def renamed(fake, path_, params=None):
            status, headers, body = real(fake, path_, params)
            if path_ == "/repos/%s" % REPO:
                body = dict(body, full_name="made-up-org/moved")
            return status, headers, body
        fg.FakeGitHub.get = renamed
        self.addCleanup(setattr, fg.FakeGitHub, "get", real)
        self.refused(self.preview(path), "GitHub's answer for the repository could not be used")

    def test_what_the_result_record_says_of_each_step(self):
        path, code, status, out = self.go("--stop-after", "issue")
        self.edit("label", 4, "enhancement")
        result = os.path.join(self.dir, "r.md")
        code2 = self.previewed(path)
        status, out = self.confirm(path, code2, "--result", result)
        self.assertEqual(status, 0, out)
        with open(result, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("- Step 2, the labels: added by this run: documentation. The read-back value: the issue has \"documentation\", \"enhancement\"\n", text)
        confirmed = re.search(r"Confirmed at ([0-9: -]+ UTC)\.", out).group(1)
        finished = re.search(r"(?m)^- Finished at: (.+)$", text).group(1)
        self.assertGreater(finished, confirmed)          # the tests' clock moves on a second at each reading
        self.assertIn("- Confirmed by: the participant, at %s\n" % confirmed, text)

    def test_the_last_read_back_compares_the_comments_text_and_the_new_issues_text(self):
        real = fg.FakeGitHub.apply

        def apply(fake, path_, body, which=[]):
            answer = real(fake, path_, body)
            if path_.endswith(which[0]):
                which[1](fake)
            return answer
        fg.FakeGitHub.apply = lambda fake, path_, body: apply(fake, path_, body)
        self.addCleanup(setattr, fg.FakeGitHub, "apply", real)
        apply.__defaults__[0][:] = ["/comments", lambda fake: fake.comments[-1].update(body="Something else.\n\n<!-- gtq-write-key: %s comment -->" % KEY)]
        path, code, status, out = self.go()
        self.assertEqual(status, 2, out)
        self.assertIn("exactly one comment on the issue carries the key, and its text is what the request asks: comment id", out)
        self.assertRegex(out, r"its text is what the request asks: comment id [0-9]+: NO")
        self.fresh()
        apply.__defaults__[0][:] = ["/issues", lambda fake: fake.issues[REPO]["4"].update(body="Something else.\n\n" + MARK)]
        path, code, status, out = self.go()
        self.assertEqual(status, 2, out)
        self.assertIn("issue #4 was made, and read back it is not what was sent", out)

    def test_a_twin_with_labels_still_stops_a_new_issue_and_a_repository_named_after_its_owner_is_masked(self):
        self.edit("new-issue", 0, BASE["title"])
        self.edit("label", 4, "bug")
        self.refused(self.preview(self.request()), "AN OPEN ISSUE WITH THIS TITLE AND NO KEY IS ALREADY THERE: #4.")
        self.assertEqual(w.masked("someone/someone.github.io"), "[owner]/[a name that holds the owner's name]")
        self.assertEqual(w.masked("Someone/tools"), "[owner]/tools")
        w.OWNER[0] = "Someone"
        self.addCleanup(w.OWNER.__setitem__, 0, None)
        self.assertEqual(w.scrub("By someone, for SOMEONE's tools and someones."), "By [owner], for [owner]'s tools and [owner]s.")


def run_names(state):
    return sorted(os.listdir(os.path.join(state, "runs")))


class TheRealConnection(Base):
    def test_the_token_goes_in_a_header_and_only_the_three_writes_are_sent(self):
        sent = []

        class Answer:
            status, headers = 201, {}

            def read(self):
                return b'{"number": 4, "id": 700004}'

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        class Opener:
            def open(self, request, timeout=None):
                sent.append((request.get_method(), request.full_url, dict(request.header_items()), request.data, timeout))
                return Answer()
        os.environ["GITHUB_TOKEN"] = "made-up-value-for-a-test-0123456789"
        self.addCleanup(os.environ.pop, "GITHUB_TOKEN", None)
        conn, secrets = w.make_live(True, Opener())
        self.assertEqual(secrets, ["made-up-value-for-a-test-0123456789"])
        conn.get("/user")
        conn.write("POST", ISSUES, {"title": "t", "body": MARK})
        with self.assertRaises(w.Refused):
            conn.write("PATCH", ISSUES + "/4", {"state": "closed"})
        self.assertEqual([(row[0], row[1]) for row in sent], [("GET", "https://api.github.com/user"), ("POST", "https://api.github.com" + ISSUES)])
        for method, url, headers, data, timeout in sent:
            self.assertEqual(headers["Authorization"], "Bearer made-up-value-for-a-test-0123456789")
            self.assertNotIn("made-up-value", url)
            self.assertEqual(timeout, 30)
        reader, _ = w.make_live(False, Opener())
        with self.assertRaises(w.Refused):
            reader.write("POST", ISSUES, {"title": "t", "body": MARK})
        self.assertEqual(len(sent), 2)

    def test_output_that_holds_the_token_is_not_shown_or_saved(self):
        real = w.make_live
        fake = self.fake()
        w.make_live = lambda writes: (w.Connection(fake.get, None), ["Export the made-up report"])          # a "token" that the preview is sure to print
        self.addCleanup(setattr, w, "make_live", real)
        log = os.path.join(self.dir, "p.txt")
        code, out = self.run_w("preview", "--source", "live", "--request", self.request(), "--allowlist", ALLOW, "--state", self.state, "--log", log)
        self.assertEqual(code, 1)
        self.assertEqual(out.strip(), "STOPPED: the token was found in the output, so the output was not shown or saved.")
        self.assertFalse(os.path.exists(log))


if __name__ == "__main__":
    unittest.main()
