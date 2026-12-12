"""Tests of verify.py against the made-up Trello in fake_trello.py. No network: every run here uses --source fake,
or a stand-in for the connection. Every member, board and token is made up."""
import contextlib
import io
import os
import re
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, SKILL)
import fake_trello as ft  # noqa: E402
import verify as v  # noqa: E402

FIX = os.path.join(SKILL, "fixtures")
EXPECTED = os.path.join(FIX, "expected.json")
EVERY = os.path.join(FIX, "expected-all.json")


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = os.path.realpath(tempfile.mkdtemp(prefix="gtq-vc-"))
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.state = os.path.join(self.dir, "state")
        os.makedirs(self.state)
        self.fake_path = os.path.join(self.state, "fake-trello.json")

    def fake(self):
        return ft.FakeTrello.open(self.fake_path)

    def tell(self, **knobs):
        fake = self.fake()
        for name, value in knobs.items():
            setattr(fake, name, value)
        fake.save(self.fake_path)

    def run_v(self, *argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            try:
                code = v.main(list(argv))
            except SystemExit as stop:
                code = stop.code
        return code, buf.getvalue()

    def check(self, *more, expected=EXPECTED):
        return self.run_v("check", "--source", "fake", "--state", self.state, "--expected", expected, *more)

    def probe(self, board, *more):
        return self.run_v("probe", "--source", "fake", "--state", self.state, "--board", board, *more)

    def sent(self):
        return [tuple(row) for row in self.fake().log]

    def in_days(self, days, hours=1):
        import datetime
        return (v.now_utc() + datetime.timedelta(days=days, hours=hours)).strftime("%Y-%m-%dT%H:%M:%S.000Z")

    def unusable(self, result, words, asked=None):
        code, out = result
        self.assertEqual(code, 1, out)
        self.assertIn("RESULT: NOT USABLE. " + words, out)
        self.assertNotIn("RESULT: USABLE", out)
        if asked is not None:
            self.assertEqual([path for _, path in self.sent()], asked)
        return out


class TheCheck(Base):
    def test_a_connection_that_is_just_what_it_should_be(self):
        code, out = self.check(expected=EVERY)
        self.assertEqual(code, 0, out)          # a token for every board, when every board of the member is expected: noted, and not a warning
        self.assertIn("  NOTED, AND NOT A WARNING: the token is for every board of the member, not only the boards this connection is meant for.", out)
        self.tell(for_board=ft.SANDBOX)
        code, out = self.check()
        self.assertEqual(code, 0, out)
        self.assertNotIn("NOTED, AND NOT A WARNING", out)
        for words in ("TRELLO CONNECTION CHECK. It only reads.", "THE MEMBER THIS CONNECTION ACTS AS, read from Trello (GET /members/me), not typed in:",
                      "  member id %s, username checker_made_up, name Made-up Checker" % ft.ME,
                      "  Scope, boards:                      read: yes  write: no   for 1 named by id", "  Scope, the member's account:        read: yes  write: no ",
                      "  Made: 2026-06-01T00:00:00.000Z.", "  Expires: 2027-06-01T00:00:00.000Z. DAYS UNTIL IT EXPIRES: ",
                      "  PERMISSIONS THE TOKEN HAS AND, FOR A CONNECTION WHOSE PURPOSE IS TO READ, SHOULD NOT NEED:\n    none",
                      "THE BOARDS THIS MEMBER IS A MEMBER OF, by id (GET /members/me/boards). Names are not asked for. 1 board:",
                      "  This is Trello's list of the member's own boards. A board the member can see only because a workspace shows it, or because it is public, is not in it.", "  board id %s   open     EXPECTED" % ft.SANDBOX,
                      "  board id %s   READ. Open lists: 3." % ft.SANDBOX,
                      "ONLY READ OPERATIONS WERE ISSUED. Requests sent to Trello: 4. Every one was a GET, which reads and cannot change anything.",
                      "  GET /members/me\n  GET /tokens/[the token]\n  GET /members/me/boards\n  GET /boards/%s/lists" % ft.SANDBOX,
                      "RESULT: USABLE. The member was read, the token may read, it does not expire within 14 days, and each expected board was read."):
            self.assertIn(words, out)
        self.assertNotIn("WARNING", out)

    def test_the_made_up_trello_received_only_reads_and_what_the_tool_lists_is_what_it_received(self):
        code, out = self.check()
        listed = re.findall(r"(?m)^  (GET|PUT|POST|DELETE|PATCH) (.+)$", out)
        self.assertEqual(listed, self.sent())
        self.assertEqual({method for method, _ in self.sent()}, {"GET"})
        self.probe(ft.PRIVATE)
        self.probe(ft.SANDBOX)
        self.assertEqual({method for method, _ in self.sent()}, {"GET"})
        self.assertEqual(len(self.sent()), 4 + 1 + 3)

    def test_the_tool_has_no_way_to_send_anything_but_a_get(self):
        with open(v.__file__, encoding="utf-8") as f:
            source = f.read()
        self.assertEqual(re.findall(r"method=\"?([A-Za-z]+)", source), ["GET"])
        for word in ('"PUT"', '"POST"', '"DELETE"', '"PATCH"', "data=", ".write(", "subprocess", "os.system", "eval(", "exec("):
            self.assertNotIn(word, source.replace("f.write(text)", ""), word)
        self.assertEqual([name for name in dir(v.Connection) if not name.startswith("_")], ["get", "token"])
        conn = v.Connection(lambda path, params=None: (200, {}, {}), "/tokens/x")
        self.assertFalse(hasattr(conn, "write") or hasattr(conn, "put") or hasattr(conn, "post"))

    def test_no_name_or_text_of_a_board_list_or_card_is_asked_for(self):
        real, asked = ft.FakeTrello.get, []

        def get(fake, path, params=None):
            asked.append((path, dict(params or {})))
            return real(fake, path, params)
        ft.FakeTrello.get = get
        self.addCleanup(setattr, ft.FakeTrello, "get", real)
        self.check()
        self.probe(ft.SANDBOX)
        fields = {path: params.get("fields") for path, params in asked}
        self.assertEqual(fields.pop("/members/me"), "username,fullName")          # shown on screen for the person to check, and not saved
        self.assertEqual(fields.pop(ft.TOKEN_PATH), "permissions,dateExpires,dateCreated,idMember")
        self.assertEqual(set(fields.values()), {"closed"})          # of boards, lists and cards, only whether each is closed
        self.assertEqual(len(asked), 4 + 3)

    def test_account_details_are_shown_and_not_saved(self):
        log = os.path.join(self.dir, "c.txt")
        code, out = self.check("--log", log)
        with open(log, encoding="utf-8") as f:
            text = f.read()
        for private in (ft.ME, "checker_made_up", "Made-up Checker", "Made-up sandbox board"):
            self.assertNotIn(private, text)
        self.assertIn("  member id [an account's id: shown on screen and not saved], code %s. Username and name: shown on screen and not saved." % v.sha_of(ft.ME)[:12], text)
        self.assertNotIn("Made-up sandbox board", out)          # a board's name is not even asked for
        self.assertIn("board id %s" % ft.SANDBOX, text)
        self.assertIn("This run used the made-up Trello: there is no key or token to search for.", text)

    def test_the_token_that_expires_next_week(self):
        when = self.in_days(6)
        self.tell(expires=when, for_board=ft.SANDBOX)
        code, out = self.check()
        self.assertEqual(code, 4, out)          # a code of its own
        self.assertIn("EXIT CODE 4, NOT 3: one of the warnings is that THE TOKEN EXPIRES SOON.", out)
        self.assertIn("  Expires: %s. DAYS UNTIL IT EXPIRES: 6 (whole days, counted from now, " % when, out)
        self.assertIn("RESULT: USABLE, WITH 1 WARNING. It works today. Each of these should be looked at:", out)
        self.assertIn("  1. THE TOKEN EXPIRES IN 6 DAYS, at %s. That is within the 14 days this check warns at. After that every read will be refused, not answered with an empty board" % when, out)
        for days, warned in ((13, True), (14, False), (15, False), (1, True), (0, True)):
            self.tell(expires=self.in_days(days))
            code, out = self.check()
            self.assertEqual(code, 4 if warned else 0, (days, out))
            self.assertIn("DAYS UNTIL IT EXPIRES: %d " % days, out)
        self.assertIn("THE TOKEN EXPIRES IN LESS THAN A DAY", out)
        self.tell(expires=self.in_days(20))
        self.assertEqual(self.check()[0], 0)
        self.assertEqual(self.check("--warn-days", "30")[0], 4)
        code, out = self.check("--warn-days", "0")
        self.assertEqual(code, 2)
        self.assertIn("REFUSED: --warn-days is at least 1", out)
        code, out = self.check("--pretend-days-later", "10")
        self.assertEqual(code, 4, out)
        self.tell(board_write=True, expires=self.in_days(3))          # with other warnings too, it is still 4
        both, said = self.check()
        self.assertEqual(both, 4, said)
        self.assertIn("RESULT: USABLE, WITH 2 WARNINGS.", said)
        self.tell(board_write=False)
        self.assertIn("TEST CLOCK: pretending it is 10 days later than it is.", out)
        self.assertIn("DAYS UNTIL IT EXPIRES: 10 ", out)

    def test_a_token_that_has_expired_or_was_revoked_is_not_usable_and_nothing_is_called_empty(self):
        self.tell(expires=self.in_days(-1))
        out = self.unusable(self.check(), "THE TOKEN EXPIRED at ", ["/members/me", "/tokens/[the token]"])
        self.assertIn("THAT IS IN THE PAST.", out)
        self.assertNotIn("Open lists", out)
        self.tell(expires=self.in_days(30))
        out = self.unusable(self.check("--pretend-days-later", "31"), "THE TOKEN EXPIRED at ")
        self.tell(revoked=True)
        out = self.unusable(self.check(), "TRELLO REJECTED THE KEY OR THE TOKEN (401). The token has expired, has been revoked, or is not the right one. Nothing else was asked")
        self.assertNotIn("THE BOARDS THIS MEMBER IS A MEMBER OF", out)
        self.assertNotIn("empty", out.lower().replace("not answered with an empty board", ""))
        code, out = self.probe(ft.SANDBOX)
        self.assertEqual(code, 1)
        self.assertIn("RESULT: INACCESSIBLE. Trello answered 401. NOTHING WAS READ.", out)
        self.assertIn("A token that has expired or been revoked gives the same answer for every board: run `check` to tell that apart.", out)

    def test_a_token_that_never_expires_is_a_warning_not_a_pass(self):
        self.tell(expires="never", for_board=ft.SANDBOX)
        code, out = self.check()
        self.assertEqual(code, 3, out)
        self.assertIn("  Expires: NEVER. Trello gives no expiry for this token.", out)
        self.assertIn("  1. THE TOKEN NEVER EXPIRES. If it leaks, it works until someone revokes it by hand.", out)

    def test_scope_broader_than_needed(self):
        self.tell(for_board=ft.SANDBOX, board_write=True)
        code, out = self.check()
        self.assertEqual(code, 3, out)
        self.assertIn("  Scope, boards:                      read: yes  write: YES", out)
        self.assertIn("    - write on boards. A connection that only reads needs a token made with read scope alone", out)
        self.assertIn("  1. THE TOKEN'S SCOPE IS BROADER THAN NEEDED: it has write on boards.", out)
        code, out = self.check("--purpose", "write")
        self.assertEqual(code, 0, out)          # a connection meant to write needs it
        self.assertIn("FOR A CONNECTION WHOSE PURPOSE IS TO WRITE, SHOULD NOT NEED:\n    none", out)
        self.tell(account_write=True)
        code, out = self.check("--purpose", "write")
        self.assertEqual(code, 3, out)
        self.assertIn("THE TOKEN'S SCOPE IS BROADER THAN NEEDED: it has write on the member's account (Trello's \"account\" scope)", out)
        self.tell(account_write=False, org_write=True)
        code, out = self.check("--purpose", "write")
        self.assertEqual(code, 3, out)
        self.assertIn("  1. THE TOKEN'S SCOPE IS BROADER THAN NEEDED: it has write on organisations (workspaces).", out)
        self.tell(org_write=False, board_write=False, for_board="*")
        code, out = self.check(expected=EVERY)
        self.assertEqual(code, 0, out)
        self.assertNotIn("THE CONNECTION REACHES", out)
        code, out = self.check()
        self.assertEqual(code, 3, out)
        self.assertIn("  1. THE CONNECTION REACHES 3 BOARDS THE EXPECTED FILE DOES NOT LIST. A job using it could read them.", out)
        self.assertIn("  board id %s   closed   not on the expected list" % ft.OLD, out)
        self.tell(hidden=[ft.EMPTY, ft.OLD])
        self.assertIn("THE CONNECTION REACHES 1 BOARD THE EXPECTED FILE DOES NOT LIST. A job using it could read it.", self.check()[1])

    def test_a_token_that_may_not_read_or_belongs_to_someone_else(self):
        self.tell(board_read=False)
        self.unusable(self.check(), "THE TOKEN MAY NOT READ BOARDS", ["/members/me", "/tokens/[the token]"])
        self.tell(board_read=True, names_member=ft.OTHER)
        self.unusable(self.check(), "THE TOKEN'S OWN RECORD NAMES ANOTHER MEMBER than the one the connection acts as")
        self.tell(names_member=ft.ME, expires="soon")
        self.unusable(self.check(), "Trello gave the token's expiry in a form that could not be read")
        for value in ("", 0, 1767225600, False, "2027-01-01", "2027-01-01T00:00:00+01:00"):
            self.tell(record={"dateExpires": value})
            self.unusable(self.check(), "Trello gave the token's expiry in a form that could not be read")
        for value in ("2030-13-01T00:00:00.000Z", "2030-02-30T00:00:00.000Z"):
            self.tell(record={"dateExpires": value})
            self.unusable(self.check(), "Trello gave the token's expiry as a date that does not exist")

    def test_a_token_record_with_something_left_out_or_in_another_shape_is_not_read_as_good_news(self):
        self.tell(for_board=ft.SANDBOX, record={"dateExpires": "(absent)"})
        out = self.unusable(self.check(), "the token's own record does not say whose it is, or does not say when it expires. A record with the expiry left out is not taken to mean that it never expires")
        self.assertNotIn("NEVER", out)
        self.tell(record={"idMember": "(absent)"})
        self.unusable(self.check(), "the token's own record does not say whose it is")
        board = {"idModel": ft.SANDBOX, "modelType": "Board", "read": True, "write": False}
        for rows in ([dict(board, write=1)], [dict(board, write="true")], [dict(board, write=None)], [{k: v for k, v in board.items() if k != "write"}], [dict(board, read="yes")],
                     [{k: v for k, v in board.items() if k != "modelType"}], [dict(board, idModel=None)], {"Board": board}, [], [None], "read,write", None):
            self.tell(record={"permissions": rows})
            self.unusable(self.check(), "Trello did not say what this token may do in a form that could be read (status 200)")
        self.tell(record={"permissions": [board]})
        self.assertEqual(self.check()[0], 0)
        for kind in ("board", "Enterprise", ""):          # a permission of a kind the tool does not know, that may write
            self.tell(record={"permissions": [board, {"idModel": "*", "modelType": kind, "read": True, "write": True}]})
            code, out = self.check()
            self.assertEqual(code, 3, (kind, out))
            self.assertIn("  Scope, 1 permission of a kind this tool does not know. Write among them: YES", out)
            self.assertIn("THE TOKEN'S SCOPE IS BROADER THAN NEEDED: it has write on something of a kind this tool does not know", out)
        self.tell(record={"permissions": [board, {"idModel": "*", "modelType": "Enterprise", "read": True, "write": False}]})
        self.assertEqual(self.check()[0], 0)
        self.tell(record={"permissions": [board, dict(board, write=True)]})          # two rows that disagree: the one that may write counts
        self.assertEqual(self.check()[0], 3)

    def test_the_days_left_with_the_clock_held_still(self):
        import datetime
        fixed = datetime.datetime(2026, 12, 1, 9, 30, 0)
        real = v.now_utc
        v.now_utc = lambda: fixed
        self.addCleanup(setattr, v, "now_utc", real)
        self.tell(for_board=ft.SANDBOX)

        def at(**delta):
            self.tell(expires=(fixed + datetime.timedelta(**delta)).strftime("%Y-%m-%dT%H:%M:%S.000Z"))
            return self.check()
        for delta, code, words in ((dict(days=13, hours=23, minutes=59, seconds=59), 4, "DAYS UNTIL IT EXPIRES: 13 "), (dict(days=14), 0, "DAYS UNTIL IT EXPIRES: 14 "), (dict(days=14, seconds=1), 0, "DAYS UNTIL IT EXPIRES: 14 "),
                                   (dict(hours=12), 4, "THE TOKEN EXPIRES IN LESS THAN A DAY"), (dict(days=1), 4, "THE TOKEN EXPIRES IN 1 DAY,"), (dict(days=1, hours=23), 4, "DAYS UNTIL IT EXPIRES: 1 "),
                                   (dict(seconds=1), 4, "DAYS UNTIL IT EXPIRES: 0 "), (dict(seconds=0), 1, "THE TOKEN EXPIRED at 2026-12-01T09:30:00.000Z"), (dict(seconds=-1), 1, "THAT IS IN THE PAST")):
            got, out = at(**delta)
            self.assertEqual(got, code, (delta, out))
            self.assertIn(words, out)
        self.assertIn("counted from now, 2026-12-01 09:30:00 UTC", at(days=20)[1])
        v.now_utc = real
        now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
        self.assertLess(abs((v.now_utc() - now).total_seconds()), 5)          # the clock read is UTC, which is what Trello's times are in

    def test_an_expected_board_that_cannot_be_read_is_inaccessible_not_empty(self):
        out = self.unusable(self.check(expected=os.path.join(FIX, "expected-with-private.json")), "THE EXPECTED BOARD %s IS NOT AMONG THE BOARDS THIS MEMBER IS A MEMBER OF. It is not reported as empty: it was not read" % ft.PRIVATE)
        self.assertIn("  board id %s   READ. Open lists: 3." % ft.SANDBOX, out)
        self.tell(hidden=[ft.SANDBOX])
        self.unusable(self.check(), "THE EXPECTED BOARD %s IS NOT AMONG THE BOARDS THIS MEMBER IS A MEMBER OF" % ft.SANDBOX)
        self.tell(hidden=[], fail=[["/boards/%s/lists" % ft.SANDBOX, 401]])
        out = self.unusable(self.check(), "THE EXPECTED BOARD %s IS INACCESSIBLE: Trello answered 401 to a read of it. It is not reported as empty: nothing was read" % ft.SANDBOX)
        self.assertNotIn("Open lists: 0", out)
        self.tell(fail=[["/boards/%s/lists" % ft.SANDBOX, "timeout"]])
        self.unusable(self.check(), "THE EXPECTED BOARD %s COULD NOT BE READ: Trello answered nothing to a read of it. It is not reported as empty" % ft.SANDBOX)
        self.tell(fail=[["/boards/%s/lists" % ft.SANDBOX, 500]])
        self.unusable(self.check(), "THE EXPECTED BOARD %s COULD NOT BE READ: Trello answered 500" % ft.SANDBOX)
        for status in (403, 404):
            self.tell(fail=[["/boards/%s/lists" % ft.SANDBOX, status]])
            self.unusable(self.check(), "THE EXPECTED BOARD %s IS INACCESSIBLE: Trello answered %d" % (ft.SANDBOX, status))
        self.tell(fail=[])
        code, out = self.check(expected=os.path.join(self.dir, "e.json"))
        self.assertEqual(code, 2)
        self.assertIn("REFUSED: there is no sandbox allowlist at the path given", out)

    def test_a_board_that_is_really_empty_is_read_and_said_to_have_none(self):
        import json
        path = os.path.join(self.dir, "e.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"sandbox_boards": [ft.EMPTY]}, f)
        self.tell(for_board=ft.EMPTY)
        code, out = self.check(expected=path)
        self.assertEqual(code, 0, out)
        self.assertIn("  board id %s   READ. Open lists: 0. It was read, and it has none." % ft.EMPTY, out)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"sandbox_boards": []}, f)
        code, out = self.check(expected=path)
        self.assertEqual(code, 2)
        self.assertIn("REFUSED: the expected file lists no board, so there is nothing this connection is meant to reach", out)
        self.assertIn("Requests sent to Trello: 0.", out)

    def test_trello_not_reached_or_answering_oddly_is_not_usable_and_says_why(self):
        self.tell(fail=[["/members/me", "timeout"]])
        self.unusable(self.check(), "Trello could not be reached (TimeoutError), so nothing could be checked. This says nothing about the token", ["/members/me"])
        self.tell(fail=[["/members/me", 500]])
        self.unusable(self.check(), "Trello did not say which member this connection acts as (status 500)")
        self.tell(fail=[["/tokens/", 500]])
        self.unusable(self.check(), "Trello did not say what this token may do in a form that could be read (status 500)")
        self.tell(fail=[["/tokens/", "timeout"]])
        self.unusable(self.check(), "Trello could not be reached when the token's own record was asked for (TimeoutError), so what the token may do could not be checked")
        self.tell(fail=[["/tokens/", 401]])
        self.unusable(self.check(), "TRELLO REJECTED THE TOKEN when its own record was asked for (401)")
        self.tell(fail=[["/members/me/boards", 500]])
        self.unusable(self.check(), "Trello did not give the member's boards (status 500). That is NOT the same as the member having no boards")
        self.tell(fail=[], hidden=[ft.SANDBOX, ft.EMPTY, ft.TEAM, ft.OLD])
        code, out = self.check()
        self.assertIn("  NONE. Trello answered with an empty list: this member is a member of no board at all.", out)
        self.assertEqual(code, 1)

    def test_something_unforeseen_is_not_a_result(self):
        real = v.read_member
        v.read_member = lambda conn: 1 / 0
        self.addCleanup(setattr, v, "read_member", real)
        code, out = self.check()
        self.assertEqual(code, 2)
        self.assertIn("RESULT: COULD NOT BE CHECKED. The program failed (ZeroDivisionError). Nothing here is to be relied on.", out)


class TheProbe(Base):
    def test_inaccessible_is_never_empty(self):
        for board, status in ((ft.PRIVATE, 401), (ft.NOWHERE, 404)):
            code, out = self.probe(board)
            self.assertEqual(code, 1, out)
            self.assertIn("RESULT: INACCESSIBLE. Trello answered %d. NOTHING WAS READ." % status, out)
            self.assertIn("  THIS IS NOT AN EMPTY BOARD. No list and no card was read, so none is counted, and no count of 0 is given.", out)
            self.assertIn("  Trello does not say whether the board does not exist or this token may not see it, and this tool does not guess.", out)
            self.assertNotIn("Open lists", out)
            self.assertNotIn("REACHABLE", out)
            self.assertEqual(self.sent()[-1], ("GET", "/boards/%s" % board))
        self.tell(fail=[["/boards/%s" % ft.SANDBOX, 403]])
        code, out = self.probe(ft.SANDBOX)
        self.assertIn("RESULT: INACCESSIBLE. Trello answered 403.", out)

    def test_reachable_and_reachable_and_empty(self):
        code, out = self.probe(ft.SANDBOX)
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT: REACHABLE. Trello answered 200. The board is open. Open lists: 3. Open cards: 4.", out)
        self.assertNotIn("EMPTY", out)
        code, out = self.probe(ft.EMPTY)
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT: REACHABLE, AND EMPTY. Trello answered 200. The board is open. Open lists: 0. Open cards: 0.", out)
        self.assertIn("  IT WAS READ, AND THERE IS NOTHING ON IT.", out)
        code, out = self.probe(ft.OLD)
        self.assertIn("RESULT: REACHABLE. Trello answered 200. The board is closed. Open lists: 1. Open cards: 0.", out)

    def test_neither_known(self):
        for what, words in ((500, "Trello answered 500, which says neither that the board was read nor that it may not be"), (429, "Trello answered 429"), ("timeout", "No answer came from Trello (TimeoutError)")):
            self.tell(fail=[["/boards/%s" % ft.SANDBOX, what]])
            code, out = self.probe(ft.SANDBOX)
            self.assertEqual(code, 2, out)
            self.assertIn("RESULT: COULD NOT BE CHECKED. " + words, out)
            self.assertNotIn("INACCESSIBLE", out)
            self.assertNotIn("REACHABLE", out)
        self.tell(fail=[["/boards/%s/cards" % ft.SANDBOX, 500]])
        code, out = self.probe(ft.SANDBOX)
        self.assertEqual(code, 2, out)
        self.assertIn("RESULT: COULD NOT BE CHECKED. Trello answered 200 for the board, and 200 for its lists and 500 for its cards. Whether it is empty is not known.", out)
        self.tell(fail=[["/boards/%s/lists" % ft.EMPTY, 500]])
        code, out = self.probe(ft.EMPTY)
        self.assertEqual(code, 2, out)
        self.assertNotIn("AND EMPTY", out)
        self.tell(fail=[])
        real = ft.FakeTrello.get
        for part, body in (("lists", {}), ("lists", None), ("lists", [None]), ("cards", {}), ("cards", "nothing")):          # 200, and not a list: not counted as none
            ft.FakeTrello.get = lambda fake, path, params=None, part=part, body=body: (200, {}, body) if path.endswith("/" + part) else real(fake, path, params)
            code, out = self.probe(ft.SANDBOX)
            ft.FakeTrello.get = real
            self.assertEqual(code, 2, (part, body, out))
            self.assertNotIn("EMPTY", out)

    def test_a_board_is_named_by_its_id(self):
        for bad in ("Made-up sandbox board", "82b0", ft.SANDBOX.upper(), ft.SANDBOX + "/lists", ""):
            code, out = self.probe(bad)
            self.assertEqual(code, 2)          # a refusal is not "inaccessible": nothing was asked
            self.assertNotIn("INACCESSIBLE", out)
            self.assertIn("REFUSED: --board is a board's id: 24 characters, each 0 to 9 or a to f", out)
        self.assertEqual(self.sent(), [])


class TheRealConnection(Base):
    def setUp(self):
        Base.setUp(self)
        self.old = {name: os.environ.pop(name, None) for name in ("TRELLO_API_KEY", "TRELLO_API_TOKEN")}
        self.addCleanup(self.put_back)

    def put_back(self):
        for name, value in self.old.items():
            os.environ.pop(name, None)
            if value is not None:
                os.environ[name] = value

    def opener(self, seen, token_record=None, fail=None, raw=None, only=""):
        self.timeouts = []
        class Answer:
            def __init__(self, body):
                self.status, self.body = 200, body

            def read(self, most=-1):
                return self.body if most < 0 else self.body[:most]

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        class Opener:
            def open(inner, request, timeout=None):
                self.timeouts.append(timeout)
                seen.append((request.get_method(), request.full_url, dict(request.header_items()), request.data))
                if fail is not None:
                    raise fail(request.full_url)
                import json
                url = request.full_url
                if "/tokens/" in url:
                    body = token_record or {"idMember": ft.ME, "dateExpires": None, "permissions": [{"idModel": "*", "modelType": "Board", "read": True, "write": True}]}
                elif url.endswith("/members/me?fields=username%2CfullName"):
                    body = {"id": ft.ME, "username": "checker_made_up", "fullName": "Made-up Checker"}
                elif "/members/me/boards" in url:
                    body = [{"id": ft.SANDBOX, "closed": False}]
                elif re.search(r"/boards/[0-9a-f]{24}\?", url):
                    body = {"id": re.search(r"/boards/([0-9a-f]{24})\?", url).group(1), "closed": False}
                else:
                    body = [{"id": ft.tid("a", 1), "closed": False}]
                return Answer(json.dumps(body).encode("utf-8") if raw is None or only not in url else raw)
        return Opener()

    def test_the_two_variables_are_needed(self):
        code, out = self.run_v("check", "--source", "live", "--expected", EXPECTED)
        self.assertEqual(code, 2)
        self.assertIn("REFUSED: the environment variable TRELLO_API_KEY is not set", out)
        self.assertIn("Requests sent to Trello: 0.", out)
        os.environ["TRELLO_API_KEY"] = "made-up-key-0001"
        for token in (None, ""):
            if token is not None:
                os.environ["TRELLO_API_TOKEN"] = token
            code, out = self.run_v("probe", "--source", "live", "--board", ft.SANDBOX)
            self.assertEqual(code, 2)
            self.assertIn("REFUSED: the environment variable TRELLO_API_TOKEN is not set", out)
            self.assertNotIn("INACCESSIBLE", out)

    def test_every_request_is_a_get_with_the_key_and_token_in_a_header(self):
        os.environ["TRELLO_API_KEY"], os.environ["TRELLO_API_TOKEN"] = "made-up-key-0001", "made-up-token-0002"
        seen = []
        real = v.make_live
        v.make_live = lambda opener=None: real(self.opener(seen))
        self.addCleanup(setattr, v, "make_live", real)
        log = os.path.join(self.dir, "c.txt")
        code, out = self.run_v("check", "--source", "live", "--expected", EXPECTED, "--log", log)
        self.assertEqual(code, 3, out)
        self.assertEqual([method for method, _, _, _ in seen], ["GET"] * 4)
        self.assertTrue(all(data is None for _, _, _, data in seen))
        self.assertEqual(self.timeouts, [30] * 4)
        pair = ("made-up-key-0001", "made-up-token-0002")
        for _, url, headers, _ in seen:
            self.assertEqual(headers["Authorization"], 'OAuth oauth_consumer_key="%s", oauth_%s="%s"' % (pair[0], "token", pair[1]))
            self.assertNotIn(pair[0], url)
        holding = [url for _, url, _, _ in seen if pair[1] in url]
        self.assertEqual(len(holding), 1)          # the one address Trello's API puts the token in
        self.assertTrue(holding[0].startswith("https://api.trello.com/1/tokens/"))
        with open(log, encoding="utf-8") as f:
            text = f.read()
        for where in (out, text):
            self.assertNotIn(pair[0], where)
            self.assertNotIn(pair[1], where)
            self.assertIn("  GET /tokens/[the token]", where)
            self.assertIn("SEARCHED FOR THE KEY AND THE TOKEN: the ", where)
            self.assertIn("and the 3 addresses this run built other than the one that reads the token's own record. NEITHER WAS FOUND. Each was looked for whole, and as every run of 12 characters in it.", where)
        self.assertIn("  Expires: NEVER.", out)

    def test_output_or_an_address_that_holds_the_key_or_the_token_is_not_shown_or_saved(self):
        seen = []
        log = os.path.join(self.dir, "c.txt")
        cases = (("TRELLO_API_KEY", "checker_made_up"), ("TRELLO_API_TOKEN", "fields=closed"),          # a "secret" that is in the output; one that is in an address
                 ("TRELLO_API_TOKEN", "xxxxxxxxxxxxxxxxxxxxMade-up Checkerxxxxxxxxxxxxxxxxxxxx"))          # one of which only a piece is in the output
        for name, value in cases:
            self.put_back()
            os.environ["TRELLO_API_KEY"], os.environ["TRELLO_API_TOKEN"] = "made-up-key-0001", "made-up-token-0002"
            os.environ[name] = value
            real = v.make_live
            v.make_live = lambda opener=None, real=real: real(self.opener(seen))
            code, out = self.run_v("check", "--source", "live", "--expected", EXPECTED, "--log", log)
            v.make_live = real
            self.assertEqual(code, 2, out)
            self.assertEqual(out.strip(), "STOPPED: the key or the token was found in the output, or in an address this run built, so nothing was shown or saved.")
            self.assertFalse(os.path.exists(log))

    def test_a_redirect_is_not_followed(self):
        self.assertIsNone(v.NoRedirect().redirect_request(None, None, 302, "Found", {}, "https://example.invalid/"))
        os.environ["TRELLO_API_KEY"], os.environ["TRELLO_API_TOKEN"] = "made-up-key-0001", "made-up-token-0002"
        real, given = v.urllib.request.build_opener, []

        def build(*handlers):
            given.extend(handlers)
            return real(*handlers)
        v.urllib.request.build_opener = build
        self.addCleanup(setattr, v.urllib.request, "build_opener", real)
        v.make_live()
        self.assertEqual(given, [v.NoRedirect])          # the connection that is really used is built with it

    def live(self, command, *more, **stub):
        os.environ["TRELLO_API_KEY"], os.environ["TRELLO_API_TOKEN"] = "made-up-key-0001", "made-up-token-0002"
        seen, real = [], v.make_live
        v.make_live = lambda opener=None: real(self.opener(seen, **stub))
        self.addCleanup(setattr, v, "make_live", real)
        result = self.run_v(command, "--source", "live", *more)
        v.make_live = real
        return result + (seen,)

    def test_what_the_real_connection_does_with_a_refusal_an_error_and_an_answer_it_cannot_read(self):
        import urllib.error

        def refusal(status):
            return lambda url: urllib.error.HTTPError(url, status, "made up", {}, io.BytesIO(b'{"message": "the token made-up-token-0002 is not valid"}'))
        for status in (401, 403, 404):
            code, out, seen = self.live("probe", "--board", ft.SANDBOX, fail=refusal(status))
            self.assertEqual(code, 1, out)
            self.assertIn("RESULT: INACCESSIBLE. Trello answered %d. NOTHING WAS READ." % status, out)
            self.assertNotIn("Open lists", out)
            self.assertNotIn("is not valid", out)          # what Trello says in refusing is not read
            self.assertEqual([method for method, _, _, _ in seen], ["GET"])
        for status in (400, 429, 500, 302):
            code, out, seen = self.live("probe", "--board", ft.SANDBOX, fail=refusal(status))
            self.assertEqual(code, 2, out)
            self.assertIn("RESULT: COULD NOT BE CHECKED. Trello answered %d" % status, out)
        code, out, seen = self.live("probe", "--board", ft.SANDBOX, fail=lambda url: urllib.error.URLError("made up, for %s" % url))
        self.assertEqual(code, 2, out)
        self.assertIn("RESULT: COULD NOT BE CHECKED. No answer came from Trello (str).", out)
        self.assertNotIn("api.trello.com", out)
        code, out, seen = self.live("check", "--expected", EXPECTED, fail=refusal(401))
        self.assertEqual(code, 1, out)
        self.assertIn("RESULT: NOT USABLE. TRELLO REJECTED THE KEY OR THE TOKEN (401).", out)
        self.assertEqual(len(seen), 1)
        for raw in (b"", b"not json", b"<html>Sign in</html>", b"[]", b"{}", b"null", b'{"id": "another", "closed": false}'):          # 200, and not an answer about this board
            code, out, seen = self.live("probe", "--board", ft.SANDBOX, raw=raw)
            self.assertEqual(code, 2, (raw, out))
            self.assertNotIn("REACHABLE", out)
            self.assertNotIn("INACCESSIBLE", out)
            code, out, seen = self.live("check", "--expected", EXPECTED, raw=raw)
            self.assertEqual(code, 1, (raw, out))
            self.assertIn("RESULT: NOT USABLE. Trello did not say which member this connection acts as (status 200)", out)

    def test_one_answer_that_cannot_be_read_among_good_ones_is_not_counted_as_nothing(self):
        code, out, seen = self.live("probe", "--board", ft.SANDBOX)
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT: REACHABLE. Trello answered 200. The board is open. Open lists: 1. Open cards: 1.", out)
        for raw in (b"not json", b"", b"<html>Sign in</html>", b"{}", b"null"):
            for part in ("/lists", "/cards"):
                code, out, seen = self.live("probe", "--board", ft.SANDBOX, raw=raw, only=part)
                self.assertEqual(code, 2, (raw, part, out))
                self.assertNotIn("EMPTY", out)
                self.assertNotIn("Open lists: 0", out)
            code, out, seen = self.live("check", "--expected", EXPECTED, raw=raw, only="/lists")
            self.assertEqual(code, 1, (raw, out))
            self.assertIn("RESULT: NOT USABLE. THE EXPECTED BOARD %s COULD NOT BE READ: Trello answered 200 to a read of it. It is not reported as empty" % ft.SANDBOX, out)
            self.assertNotIn("Open lists: 0", out)
            code, out, seen = self.live("check", "--expected", EXPECTED, raw=raw, only="/members/me/boards")
            self.assertEqual(code, 1, (raw, out))
            self.assertIn("Trello did not give the member's boards (status 200). That is NOT the same as the member having no boards", out)
        other = ('{"id": "%s", "closed": false}' % ft.TEAM).encode("ascii")          # an answer about another board
        code, out, seen = self.live("probe", "--board", ft.SANDBOX, raw=other, only="/boards/%s?" % ft.SANDBOX)
        self.assertEqual(code, 2, out)
        self.assertNotIn("REACHABLE", out)

    def test_an_answer_too_long_to_be_one_of_trellos_is_not_read(self):
        real = v.MAX_ANSWER
        v.MAX_ANSWER = 10
        self.addCleanup(setattr, v, "MAX_ANSWER", real)
        code, out, seen = self.live("probe", "--board", ft.SANDBOX)
        self.assertEqual(code, 2, out)
        self.assertIn("RESULT: COULD NOT BE CHECKED. Trello answered 0", out)


class WhereTheLogMayGo(Base):
    def test_places_that_are_refused_before_anything_is_asked(self):
        own = os.path.join(self.dir, "mine.txt")
        with open(own, "w", encoding="utf-8") as f:
            f.write("My own notes.\n")
        for place, words in ((os.path.join(self.dir, "c.md"), "its name does not end in .txt"), (os.path.join(SKILL, "c.txt"), "it is inside the tool's own folder"),
                             (os.path.join(self.dir, "no", "c.txt"), "its folder is not there"), (own, "a file is already there, and it does not begin as this tool's own file begins")):
            code, out = self.check("--log", place)
            self.assertEqual(code, 2, place)
            self.assertIn("REFUSED: --log names a place this tool will not write: %s. Nothing was asked of Trello" % words, out)
        self.assertEqual(self.sent(), [])
        with open(own, encoding="utf-8") as f:
            self.assertEqual(f.read(), "My own notes.\n")
        log = os.path.join(self.dir, "c.txt")
        self.check("--log", log)
        self.probe(ft.PRIVATE, "--log", log)          # its own log may be written over
        with open(log, encoding="utf-8") as f:
            self.assertTrue(f.read().startswith("TRELLO BOARD PROBE. It only reads."))
        code, out = self.run_v("check", "--source", "fake", "--expected", EXPECTED)
        self.assertIn("REFUSED: --source fake needs --state", out)
        for kind in ("link", "hard"):
            place = os.path.join(self.dir, kind + ".txt")
            (os.symlink if kind == "link" else os.link)(log, place)
            code, out = self.check("--log", place)
            self.assertIn("it is a link, a folder, or a file with a second name", out)
            os.remove(place)


if __name__ == "__main__":
    unittest.main()
