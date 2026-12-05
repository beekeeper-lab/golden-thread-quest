"""Tests of update.py against the made-up Trello in fake_trello.py. No network: every run here uses --source fake, or
a stand-in for the connection. Every board, card, label and person is made up."""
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
import fake_trello as ft  # noqa: E402
import update as u  # noqa: E402

FIX = os.path.join(SKILL, "fixtures")
ALLOW = os.path.join(FIX, "fake-allowlist.json")
C1, C2, C3 = (ft.tid("c", n) for n in (1, 2, 3))
WHO = "the pilot participant"


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = os.path.realpath(tempfile.mkdtemp(prefix="gtq-uc-"))
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.state = os.path.join(self.dir, "state")
        os.makedirs(self.state)
        self.fake_path = os.path.join(self.state, "fake-trello.json")
        real_pause = u.pause
        u.pause = lambda: None
        self.addCleanup(setattr, u, "pause", real_pause)

    def fresh(self):
        """The made-up Trello and the state folder as they are at the start."""
        shutil.rmtree(self.state)
        os.makedirs(self.state)

    def fake(self):
        return ft.FakeTrello.open(self.fake_path)

    def tell(self, **knobs):
        fake = self.fake()
        for name, value in knobs.items():
            setattr(fake, name, value)
        fake.save(self.fake_path)

    def edit(self, *what):
        fake = self.fake()
        fake.edit(*what)
        fake.save(self.fake_path)

    def card(self, card_id=C2):
        return self.fake().cards[card_id]

    def writes(self):
        return [(row["method"], row["path"], row["body"]) for row in self.fake().writes]

    def request(self, data, name="request.json"):
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        return path

    def run_u(self, *argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            try:
                code = u.main(list(argv))
            except SystemExit as stop:
                code = stop.code
        return code, buf.getvalue()

    def preview(self, request, *more, allow=ALLOW):
        return self.run_u("preview", "--source", "fake", "--request", request, "--allowlist", allow, "--state", self.state, *more)

    def confirm(self, request, code, *more, who=WHO, allow=ALLOW):
        argv = ["confirm", "--source", "fake", "--request", request, "--allowlist", allow, "--state", self.state]
        argv += ["--fingerprint", code] if code is not None else []
        argv += ["--confirmed-by", who] if who is not None else []
        return self.run_u(*argv, *more)

    def previewed(self, request, *more):
        code, out = self.preview(request, *more)
        self.assertEqual(code, 0, out)
        return re.search(r"^Fingerprint of this preview: ([0-9a-f]{12})$", out, re.M).group(1)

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


THREE = {"card": "fakeC002", "set": {"name": "Made-up card 2, renamed", "due": "2026-12-15T17:00:00Z"}, "add_labels": ["feature"]}
FIVE = os.path.join(FIX, "all-five.json")


class ThePreview(Base):
    def test_it_shows_the_old_and_the_new_value_of_each_field_and_writes_nothing(self):
        code, out = self.preview(FIVE)
        self.assertEqual(code, 0, out)
        self.assertTrue(out.startswith("PREVIEW. Nothing has been written."))
        for words in ("Board:        board id %s. On the sandbox allowlist: yes." % ft.SANDBOX, "              Its name: Made-up sandbox board",
                      "List:         list id %s." % ft.TODO, "              Its name: To do", "Card:         card id %s (short link fakeC001)." % C1, "              | Made-up card 1",
                      "THE CHANGES, exactly. 7 changes to this one card, and nothing else.",
                      "CHANGE 1. THE NAME (the card's title).", "       | Made-up card 1\n  NEW  | Made-up card 1, renamed",
                      "CHANGE 2. THE DESCRIPTION.", "       | Made-up description of card 1.", "       | A new made-up description.\n       | With a second line.",
                      "CHANGE 3. THE DUE DATE.\n  OLD  2026-12-01T09:00:00Z\n  NEW  none (the due date is cleared)",
                      "CHANGE 4. THE LABEL \"urgent\" (label id %s) is ADDED.\n  OLD  not on the card\n  NEW  on the card" % ft.URGENT,
                      "CHANGE 5. THE LABEL \"bug\" (label id %s) is REMOVED.\n  OLD  on the card\n  NEW  not on the card" % ft.BUG,
                      "CHANGE 6. A MEMBER is ADDED: bob_made_up (member id %s).\n  OLD  not on the card\n  NEW  on the card" % ft.BOB,
                      "CHANGE 7. A MEMBER is REMOVED: maker_made_up (member id %s).\n  OLD  on the card\n  NEW  not on the card" % ft.ME,
                      "  one request that sets the name, the description, the due date together", "  4 requests, one for each label or member",
                      "Write scope for this board: yes. Read: yes. It expires: 2027-01-01T00:00:00.000Z.",
                      "Permission check, asked of Trello: the token's member is on this board as: normal.",
                      "  Does the card already have a value asked for: no, each of the 7 changes differs from what the card has.",
                      "  Finished writes of this same request file in this state folder's records: 0.",
                      "  Other open cards on the board whose title is the new name: 0.", "  Cards read from the board: 7, of which archived: 1.",
                      "Where Trello cannot check: its request to change a card has no 'only if it still has the old value' condition.",
                      "Requests sent to Trello: 18. Every one was a GET, which reads and cannot change anything.", "Expires: ", "(15 minutes after it was made)", "Nothing has been written. To make these changes"):
            self.assertIn(words, out)
        before, after = re.findall(r"Snapshot of the board, as Trello returned it, (?:before|after) the preview: +([0-9a-f]{16})", out)
        self.assertEqual(before, after)
        fake = self.fake()
        self.assertEqual(fake.writes, [])
        self.assertEqual({row[0] for row in fake.log}, {"GET"})
        self.assertEqual(fake.cards, ft.FakeTrello().cards)
        code12 = re.search(r"Fingerprint of this preview: ([0-9a-f]{12})", out).group(1)
        saved = self.record("previews", code12)
        self.assertEqual(saved["state"], "open")
        self.assertEqual(u.fingerprint_of(saved["proposal"], saved["made_at"])[:12], code12)
        self.assertEqual([c["old"] for c in saved["proposal"]["changes"]], ["Made-up card 1", "Made-up description of card 1.", "2026-12-01T09:00:00Z", False, True, False, True])

    def test_what_is_saved_holds_no_text_of_other_people_no_username_and_no_account_id(self):
        log, result = os.path.join(self.dir, "p.txt"), os.path.join(self.dir, "r.md")
        code = self.previewed(FIVE, "--log", log)
        clog = os.path.join(self.dir, "c.txt")
        self.assertEqual(self.confirm(FIVE, code, "--log", clog, "--result", result)[0], 0)
        for path in (log, clog, result):
            with open(path, encoding="utf-8") as f:
                text = f.read()
            for private in ("Made-up card 1\n", "Made-up description", "A new made-up description", "second line", "Made-up sandbox board", "To do", "bob_made_up", "maker_made_up", ft.ME, ft.BOB, ft.ALICE):
                self.assertNotIn(private, text, path)
        with open(log, encoding="utf-8") as f:
            text = f.read()
        for words in ("  OLD  [other people's text, shown on screen and not saved: 14 characters, code %s]" % u.sha_of("Made-up card 1")[:12],
                      "  NEW  | \"Made-up card 1, renamed\"    (from the request; 23 characters, code %s)" % u.sha_of("Made-up card 1, renamed")[:12],
                      "  NEW  [the request's text, shown on screen and not saved: 46 characters, code ", "CHANGE 6. A MEMBER is ADDED: [an account: shown on screen and not saved].",
                      "it belongs to member id [an account's id: shown on screen and not saved]"):
            self.assertIn(words, text)
        with open(clog, encoding="utf-8") as f:
            self.assertIn("  DELETE /cards/%s/idMembers/[an account's id]" % C1, f.read())
        with open(result, encoding="utf-8") as f:
            text = f.read()
        self.assertTrue(text.startswith("# Result record: fields of one Trello card changed\n\n- Board id: %s, on the sandbox allowlist\n- List id: %s\n- Card id: %s (short link fakeC001)\n" % (ft.SANDBOX, ft.TODO, C1)))
        self.assertIn("Identifier of what was changed: the member's id, which is an account: shown on screen and not saved", text)

    def test_a_card_that_already_has_every_value_is_nothing_to_change(self):
        self.tell()
        self.edit("name", "fakeC002", THREE["set"]["name"])
        self.edit("due", "fakeC002", "2026-12-15T17:00:00.000Z")
        self.edit("add-label", "fakeC002", "feature")
        code, out = self.preview(self.request(THREE))
        self.assertEqual(code, 0, out)
        self.assertTrue(out.startswith("NOTHING TO CHANGE. Nothing has been written."))
        self.assertIn("THE CARD ALREADY HAS EVERY VALUE THE REQUEST ASKS FOR.", out)
        self.assertIn("No fingerprint is issued, because there is nothing to confirm, and nothing was sent.", out)
        self.assertNotIn("Fingerprint of this preview", out)
        self.assertEqual(os.listdir(self.state), ["fake-trello.json"])

    def test_a_card_that_has_some_of_the_values_is_refused_and_says_which(self):
        self.tell()
        self.edit("add-label", "fakeC002", "feature")
        self.refused(self.preview(self.request(THREE)), "THE CARD ALREADY HAS 1 OF THE 3 VALUES ASKED FOR: the label \"feature\", added. A change that is already so is not sent again. Take it out")

    def test_old_text_that_is_too_long_to_show_says_how_much_is_not_shown(self):
        self.tell()
        self.edit("name", "fakeC002", "N" * 260)
        self.edit("desc", "fakeC002", "short\n" + "D" * 250 + "HIDDEN TAIL\n" + "\n".join("line %d" % n for n in range(50)))
        code, out = self.preview(self.request({"card": "fakeC002", "set": {"name": "A new name", "description": "A new description"}}))
        self.assertEqual(code, 0, out)
        self.assertIn("              | %s  (60 MORE CHARACTERS ARE NOT SHOWN)" % ("N" * 200), out)
        self.assertIn("       | %s  (60 MORE CHARACTERS ARE NOT SHOWN)" % ("N" * 200), out)
        self.assertIn("       | %s  (61 MORE CHARACTERS ARE NOT SHOWN)" % ("D" * 200), out)
        self.assertIn("       | (12 MORE LINES ARE NOT SHOWN)", out)
        self.assertNotIn("HIDDEN TAIL", out)
        self.assertIn("  OLD  (260 characters, code %s)" % u.sha_of("N" * 260)[:12], out)

    def test_a_state_folder_that_cannot_be_used_is_a_refusal_in_words(self):
        blocked = os.path.join(self.dir, "a-file")
        with open(blocked, "w", encoding="utf-8") as f:
            f.write("not a folder")
        code, out = self.run_u("preview", "--source", "fake", "--request", self.request(THREE), "--allowlist", ALLOW, "--state", blocked)
        self.assertNotEqual(code, 0)
        self.assertNotIn("Traceback", out)

    def test_a_new_name_that_another_card_has_is_pointed_out(self):
        code, out = self.preview(os.path.join(FIX, "shared-title.json"))
        self.assertEqual(code, 0)
        self.assertIn("  Other open cards on the board whose title is the new name: 2. THE CARD WOULD SHARE ITS TITLE WITH ANOTHER.", out)
        code, out = self.preview(os.path.join(FIX, "due-only.json"))
        self.assertNotIn("whose title is the new name", out)

    def test_a_board_that_changes_while_the_preview_is_made_is_refused(self):
        self.tell(on_read=[[2, ["name", "fakeC003", "Changed meanwhile"]]])          # after the card is read the second time, and before the board's cards are
        self.refused(self.preview(os.path.join(FIX, "due-only.json")), "the board changed in Trello while the preview was being made")
        self.tell(on_read=[[2, ["desc", "fakeC001", "Another card changed"]]])
        self.refused(self.preview(os.path.join(FIX, "due-only.json")), "the board changed in Trello while the preview was being made")
        self.tell(on_read=[[2, ["due", "fakeC003", "2026-12-21T12:30:00.000Z"]]])
        self.refused(self.preview(os.path.join(FIX, "due-only.json")), "the board changed in Trello while the preview was being made")
        code, out = self.preview(os.path.join(FIX, "due-only.json"))
        self.assertEqual(code, 0, out)
        self.assertIn("  OLD  2026-12-21T12:30:00Z", out)
        self.tell(on_cards_read=["rename-list", "-", "To do::Later"])          # a list of the board renamed: the snapshot is of the lists too
        self.refused(self.preview(os.path.join(FIX, "due-only.json")), "the board changed in Trello while the preview was being made")


class WhatARequestMayAsk(Base):
    def test_anything_but_the_five_fields_is_refused_and_named(self):
        for key, what in sorted(u.NOT_SUPPORTED.items()):
            out = self.refused(self.preview(self.request({"card": "fakeC002", "set": {"name": "A new name"}, key: "x"})), "UNSUPPORTED: the request has \"%s\", which would change %s." % (key, what))
            self.assertIn("This workflow changes a card's name, description, due date, labels and members, and nothing else", out)
        self.refused(self.preview(self.request({"card": "fakeC002", "set": {"name": "A new name"}, "anything": 1})), "UNSUPPORTED: the request has \"anything\". This workflow changes")
        for key in ("dueComplete", "idList", "closed", "pos", "start", "desc", "cover", "anything"):
            self.refused(self.preview(self.request({"card": "fakeC002", "set": {key: "x"}})), "UNSUPPORTED FIELD: 'set' names \"%s\"" % key)
        self.refused(self.preview(os.path.join(FIX, "unsupported-list.json")), "UNSUPPORTED: the request has \"idList\", which would change the card's list")
        self.refused(self.preview(os.path.join(FIX, "unsupported-field.json")), "UNSUPPORTED FIELD: 'set' names \"dueComplete\", which would change the \"due complete\" tick")
        self.assertEqual({row[0] for row in self.fake().log}, set())          # refused before anything was asked of Trello

    def test_one_request_changes_one_card(self):
        self.refused(self.preview(os.path.join(FIX, "bulk.json")), "ONE REQUEST CHANGES ONE CARD")
        self.refused(self.preview(self.request({"cards": ["fakeC001", "fakeC002"], "set": {"due": "none"}})), "ONE REQUEST CHANGES ONE CARD")
        self.refused(self.preview(self.request({"card": ["fakeC001"], "set": {"due": "none"}})), "ONE REQUEST CHANGES ONE CARD")

    def test_values_that_are_refused(self):
        far = "%d-01-01T00:00:00Z" % (u.now_utc().year + 6)
        cases = [({"set": {"name": ""}}, "'name' is 1 to 200 characters"), ({"set": {"name": "x" * 201}}, "'name' is 1 to 200"), ({"set": {"name": "two\nlines"}}, "'name' is 1 to 200"),
                 ({"set": {"name": " space"}}, "'name' is 1 to 200"), ({"set": {"name": "a | b"}}, "'name' is 1 to 200"), ({"set": {"name": "a `b`"}}, "'name' is 1 to 200"),
                 ({"set": {"name": "zero" + chr(0x200b) + "width"}}, "'name' is 1 to 200"), ({"set": {"name": 7}}, "'name' is 1 to 200"),
                 ({"set": {"description": "x" * 2001}}, "'description' is text of at most 2000"), ({"set": {"description": "bell" + chr(7)}}, "'description' is text of at most 2000"), ({"set": {"description": None}}, "'description' is text"),
                 ({"set": {"due": "tomorrow"}}, "'due' is \"none\", or an exact date and time in UTC"), ({"set": {"due": "2026-12-15"}}, "'due' is \"none\", or"), ({"set": {"due": "2026-12-15T17:00:00+01:00"}}, "'due' is \"none\", or"),
                 ({"set": {"due": None}}, "'due' is \"none\", or"), ({"set": {"due": "2026-02-30T10:00:00Z"}}, "'due' is not a date that exists"),
                 ({"set": {"due": "2019-12-31T23:59:59Z"}}, "'due' is in the year 2019"), ({"set": {"due": far}}, "A due date before 2020 or after"),
                 ({"set": "name"}, "'set' holds the fields to set"), ({}, "the request asks for no change"), ({"set": {}, "add_labels": []}, "the request asks for no change"),
                 ({"add_labels": "bug"}, "'add_labels' is a list of at most 10 label names"), ({"add_labels": ["x"] * 11}, "'add_labels' is a list of at most 10"), ({"add_labels": ["bug", "bug"]}, "'add_labels' names the same thing twice"),
                 ({"add_labels": [""]}, "'add_labels' is a list"), ({"add_labels": ["a|b"]}, "'add_labels' is a list"), ({"add_labels": ["bug"], "remove_labels": ["bug"]}, "the request both adds and removes the same label"),
                 ({"add_members": ["Bob_Made_Up"]}, "'add_members' is a list of at most 10 usernames"), ({"add_members": ["someone@example.com"]}, "'add_members' is a list"),
                 ({"add_members": ["bob_made_up"], "remove_members": ["bob_made_up"]}, "the request both adds and removes the same member")]
        for more, words in cases:
            self.refused(self.preview(self.request(dict({"card": "fakeC002"}, **more))), words)
        for card in ("Made-up card 2", "", "fakeC00", 12, None):
            self.refused(self.preview(self.request({"card": card, "set": {"due": "none"}})), "'card' is the card's id (24 characters) or its short link (8 characters)")
        self.refused(self.preview(self.request({"set": {"due": "none"}})), "the request must name one card")
        self.refused(self.preview(self.request(THREE, "my request.json")), "a request is a file whose name is letters, digits and dashes")
        self.refused(self.preview(os.path.join(self.dir, "none.json")), "there is no request at the path given")
        self.assertEqual(self.fake().log, [])

    def test_values_that_are_accepted(self):
        edge = "%d-12-31T23:59:59Z" % (u.now_utc().year + 5)
        for more in ({"set": {"name": "x" * 200}}, {"set": {"description": "x" * 2000}}, {"set": {"description": "one\ntwo"}}, {"set": {"due": "2020-01-01T00:00:00Z"}}, {"set": {"due": edge}},
                     {"add_labels": ["urgent"]}, {"add_members": ["bob_made_up"]}, {"set": {"name": "Café (the new one), part 2"}}):
            code, out = self.preview(self.request(dict({"card": "fakeC002"}, **more)))
            self.assertEqual(code, 0, out)
        code, out = self.preview(self.request({"card": "fakeC001", "set": {"description": ""}}))
        self.assertIn("  NEW  (0 characters, code %s)  It is empty." % u.sha_of("")[:12], out)
        code, out = self.preview(self.request({"card": C2, "set": {"due": "2026-12-15T17:00:00Z"}}))
        self.assertIn("  OLD  none\n  NEW  2026-12-15T17:00:00Z", out)

    def test_a_label_must_be_one_label_of_the_board_and_a_member_one_of_its_members(self):
        self.refused(self.preview(os.path.join(FIX, "new-label.json")), "THE LABEL \"brand new\" IS NOT ON THE BOARD. A label is matched by its exact name, and this tool never makes one")
        self.refused(self.preview(self.request({"card": "fakeC002", "add_labels": ["Bug"]})), "THE LABEL \"Bug\" IS NOT ON THE BOARD")
        self.refused(self.preview(self.request({"card": "fakeC002", "add_labels": ["twin"]})), "THE LABEL \"twin\" IS THE NAME OF 2 LABELS ON THE BOARD, so it is not one label")
        out = self.refused(self.preview(os.path.join(FIX, "stranger.json")), "A MEMBER TO ADD IS NOT ON THE BOARD'S OWN LIST OF MEMBERS. A person is matched by their exact username, and this tool never invites anyone")
        self.assertIn("  The username asked for: carol_made_up", out)
        log = os.path.join(self.dir, "p.txt")
        self.preview(os.path.join(FIX, "stranger.json"), "--log", log)
        with open(log, encoding="utf-8") as f:
            self.assertNotIn("carol_made_up", f.read())
        self.refused(self.preview(self.request({"card": "fakeC002", "remove_members": ["nobody_here"]})), "A MEMBER TO REMOVE IS NOT ON THE BOARD'S OWN LIST OF MEMBERS")
        for part in ("bob", "bob_made", "bob_made_up_"):          # a username is matched whole
            self.refused(self.preview(self.request({"card": "fakeC002", "add_members": [part]})), "A MEMBER TO ADD IS NOT ON THE BOARD'S OWN LIST OF MEMBERS")


class WhereItMayWrite(Base):
    def test_only_a_board_on_the_allowlist(self):
        self.refused(self.preview(os.path.join(FIX, "other-board.json")), "is on the board %s, which is not on the sandbox allowlist (fake-allowlist.json). This workflow writes only to a board listed there" % ft.TEAM)
        self.refused(self.preview(self.request(THREE), allow=os.path.join(FIX, "empty-allowlist.json")), "which is not on the sandbox allowlist (empty-allowlist.json)")
        for wrong in ({"boards": [ft.SANDBOX]}, [ft.SANDBOX], {"sandbox_boards": ft.SANDBOX}, {"sandbox_boards": ["Made-up sandbox board"]}):
            bad = self.request(wrong, "allow.json")
            self.refused(self.preview(self.request(THREE), allow=bad), "the sandbox allowlist must hold a list of board ids named sandbox_boards")
        twice = os.path.join(self.dir, "twice.json")
        with open(twice, "w", encoding="utf-8") as f:
            f.write('{"card": "fakeC006", "set": {"due": "none"}, "card": "fakeC002"}')
        self.refused(self.preview(twice), "the file gives the name \"card\" twice in one place")          # a name given twice: which one was meant is not guessed
        self.refused(self.preview(self.request(THREE), allow=os.path.join(self.dir, "no.json")), "there is no sandbox allowlist at the path given")

    def test_cards_and_boards_it_will_not_change(self):
        self.refused(self.preview(self.request({"card": "fakeC006", "set": {"due": "none"}})), "the card fakeC006 is archived. An archived card is not changed")
        self.refused(self.preview(self.request({"card": "fakeC007", "set": {"name": "A new name"}})), "the card fakeC007 is in an archived list")
        self.refused(self.preview(self.request({"card": "fakeC099", "set": {"due": "none"}})), "Trello answered 404 for the card \"fakeC099\"")
        fake = self.fake()
        fake.boards[ft.SANDBOX]["closed"] = True
        fake.save(self.fake_path)
        self.refused(self.preview(self.request(THREE)), "is on a closed board. Nothing is changed on it")

    def test_the_token_must_be_able_to_write_and_its_member_to_change_a_card(self):
        self.tell(read_only=True)
        self.refused(self.preview(self.request(THREE)), "this token may not write to this board. A change sent with it would be refused by Trello")
        self.tell(read_only=False, observer=True)
        self.refused(self.preview(self.request(THREE)), "the token's member is an observer of the board, and only an ordinary member or an admin may change a card")
        self.tell(observer=False, expires="2020-01-01T00:00:00.000Z")
        self.refused(self.preview(self.request(THREE)), "this token expired at 2020-01-01T00:00:00.000Z")
        self.tell(expires="2027-01-01T00:00:00.000Z", token_board=ft.TEAM)
        self.refused(self.preview(self.request(THREE)), "this token may not write to this board")
        self.tell(token_board=ft.SANDBOX)
        self.assertEqual(self.preview(self.request(THREE))[0], 0)
        self.tell(token_board="*", token_member=ft.ALICE)
        self.refused(self.preview(self.request(THREE)), "Trello did not say what this token may do (status 200), so it is not assumed that it may write")
        self.tell(token_member=ft.ME, deactivated=True)
        self.refused(self.preview(self.request(THREE)), "the token's member is not an active member of the board")

    def test_the_five_writes_and_no_other(self):
        card = "/cards/%s" % C1
        good = [("PUT", card, {"name": "x"}), ("PUT", card, {"desc": ""}), ("PUT", card, {"due": None}), ("PUT", card, {"due": "2026-12-15T17:00:00.000Z"}), ("PUT", card, {"name": "x", "desc": "y", "due": None}),
                ("POST", card + "/idLabels", {"value": ft.BUG}), ("POST", card + "/idMembers", {"value": ft.BOB}), ("DELETE", card + "/idLabels/" + ft.BUG, None), ("DELETE", card + "/idMembers/" + ft.BOB, None)]
        bad = [("PUT", card, {}), ("PUT", card, {"idList": ft.DOING}), ("PUT", card, {"name": "x", "closed": True}), ("PUT", card, {"name": "x", "pos": "top"}), ("PUT", card, {"due": "soon"}), ("PUT", card, {"name": 5}),
               ("PUT", card, {"dueComplete": True}), ("PUT", card, None), ("PUT", "/cards/fakeC001", {"name": "x"}), ("PUT", "/boards/%s" % ft.SANDBOX, {"name": "x"}), ("PUT", card + "/idLabels", {"value": ft.BUG}),
               ("POST", card, {"name": "x"}), ("POST", "/cards", {"name": "x"}), ("POST", card + "/idLabels", {"value": "bug"}), ("POST", card + "/idLabels", {"value": ft.BUG, "color": "red"}),
               ("POST", card + "/actions/comments", {"text": "x"}), ("POST", card + "/idChecklists", {"value": ft.BUG}), ("DELETE", card, None), ("DELETE", card + "/idLabels/" + ft.BUG, {}),
               ("DELETE", card + "/idLabels", None), ("DELETE", "/labels/" + ft.BUG, None), ("PATCH", card, {"name": "x"}), ("GET", card, None)]
        for row in good:
            self.assertTrue(u.write_shape(*row), row)
        for row in bad:
            self.assertFalse(u.write_shape(*row), row)
        sent = []
        conn = u.Connection(None, lambda *row: sent.append(row) or (200, {}, {}), "/tokens/x")
        for row in bad:
            if row[0] != "GET":
                with self.assertRaises(u.Refused):
                    conn.write(*row)
        self.assertEqual(sent, [])
        with self.assertRaises(u.Refused) as no:
            u.Connection(None, None, "/tokens/x").write(*good[0])
        self.assertIn("this command has no way to write", str(no.exception))

    def test_preview_is_given_no_way_to_write(self):
        seen = {}
        real = u.Connection

        def spy(get, write, token_path):
            seen["write"] = write
            return real(get, write, token_path)
        u.Connection = spy
        self.addCleanup(setattr, u, "Connection", real)
        self.preview(self.request(THREE))
        self.assertIsNone(seen["write"])
        self.confirm(self.request(THREE), "0" * 12)
        self.assertIsNotNone(seen["write"])


class TheConfirmation(Base):
    def test_a_confirmed_preview_is_written_once_and_read_back(self):
        request, result = self.request(THREE), os.path.join(self.dir, "r.md")
        code = self.previewed(request)
        status, out = self.confirm(request, code, "--result", result)
        self.assertEqual(status, 0, out)
        self.assertEqual(self.writes(), [("PUT", "/cards/%s" % C2, {"name": "Made-up card 2, renamed", "due": "2026-12-15T17:00:00.000Z"}), ("POST", "/cards/%s/idLabels" % C2, {"value": ft.FEATURE})])
        card = self.card()
        self.assertEqual((card["name"], card["due"], card["idLabels"], card["desc"], card["idMembers"], card["idList"], card["closed"]),
                         ("Made-up card 2, renamed", "2026-12-15T17:00:00.000Z", [ft.FEATURE], "", [], ft.TODO, False))
        for words in ("CONFIRMATION for preview %s, given by: %s (the name given with the confirmation)." % (code, WHO), "  the preview is 0 minutes old, and the limit is 15: ok",
                      "each thing to be changed (3) still has the old value the preview showed, and the card is in the same list: ok",
                      "  read once more, just before the first write: each field to be changed still has the old value", "The writes below are made by this same run of the command.",
                      "Write 1 of 2 (the name, the due date): Trello answered 200.", "Write 2 of 2 (the label \"feature\", added): Trello answered 200.",
                      "  the name: the card now has text of 23 characters, code %s: yes" % u.sha_of("Made-up card 2, renamed")[:12], "  the due date: the card now has 2026-12-15T17:00:00Z: yes",
                      "  the label \"feature\", added: it is now on the card: yes", "what this request does not touch (description) is as it was just before the write: yes",
                      "  the card's other labels and members are as they were just before the write: yes", "  the card is in the same list, on the same board, and is not archived: yes",
                      "ALL DONE: 3 changes written, once each, and the card reads back as asked."):
            self.assertIn(words, out)
        self.assertNotIn(": NO", out)
        with open(result, encoding="utf-8") as f:
            text = f.read()
        for words in ("- Board id: %s, on the sandbox allowlist" % ft.SANDBOX, "- List id: %s" % ft.TODO, "- Card id: %s (short link fakeC002)" % C2, "- Status: written",
                      "- Change 1, the name: old value text of 14 characters, code %s; new value \"Made-up card 2, renamed\". written, and read back." % u.sha_of("Made-up card 2")[:12],
                      "- Change 2, the due date: old value none; new value 2026-12-15T17:00:00Z. written, and read back. Identifier of what was changed: the value read back from the card after the writes, 2026-12-15T17:00:00Z",
                      "- Change 3, the label \"feature\": added. Old: not on the card; new: on the card. written, and read back. Identifier of what was changed: label id %s; the value read back from the card after the writes, on the card" % ft.FEATURE,
                      "- Confirmed by: %s, at " % WHO, "- Preview: fingerprint %s, made " % code, "- To reverse: the old value of every field, in full, is in this state folder's record written/%s.json" % code):
            self.assertIn(words, text)
        self.assertRegex(text, r"- Written at: [0-9]{4}-[0-9]{2}-[0-9]{2} [0-9:]{8} UTC")
        written = self.record("written", code)
        self.assertEqual((written["status"], written["outcome"], [c["old"] for c in written["changes"]]), ("written", ["written, and read back"] * 3, ["Made-up card 2", None, False]))
        self.assertEqual(self.record("previews", code)["state"], "written")
        self.assertEqual(os.listdir(os.path.join(self.state, "claims")), [])

    def test_the_writes_go_in_a_fixed_order_and_the_record_of_them_is_made_before_the_first_goes(self):
        code = self.previewed(FIVE)
        real, seen = ft.FakeTrello.write, []

        def write(fake, method, path, body=None):
            seen.append(self.record("written", code)["status"] if os.path.exists(os.path.join(self.state, "written", code + ".json")) else "NO RECORD YET")
            return real(fake, method, path, body)
        ft.FakeTrello.write = write
        self.addCleanup(setattr, ft.FakeTrello, "write", real)
        self.assertEqual(self.confirm(FIVE, code)[0], 0)
        self.assertEqual(seen, ["sending"] * 5)
        self.assertEqual([(m, p) for m, p, _ in self.writes()], [("PUT", "/cards/%s" % C1), ("POST", "/cards/%s/idLabels" % C1), ("DELETE", "/cards/%s/idLabels/%s" % (C1, ft.BUG)),
                                                                 ("POST", "/cards/%s/idMembers" % C1), ("DELETE", "/cards/%s/idMembers/%s" % (C1, ft.ME))])
        self.assertEqual(self.writes()[1][2], {"value": ft.URGENT})
        self.assertEqual(self.writes()[3][2], {"value": ft.BOB})

    def test_the_result_record_gives_what_was_read_and_not_what_was_asked(self):
        path = self.request({"card": "fakeC003", "set": {"due": "2027-01-10T09:00:00Z"}})
        code = self.previewed(path)
        self.tell(lag=9)
        result = os.path.join(self.dir, "r.md")
        status, out = self.confirm(path, code, "--result", result)
        self.assertEqual(status, 2, out)
        with open(result, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("new value 2027-01-10T09:00:00Z. sent, Trello answered 200, and NOT READ BACK AS ASKED. Identifier of what was changed: the value read back from the card after the writes, 2026-12-20T12:30:00Z", text)
        self.assertNotIn("after the writes, 2027-01-10", text)

    def test_the_four_refusals_with_nothing_written(self):
        request = self.request(THREE)
        code = self.previewed(request)
        self.refused(self.confirm(request, None), "no confirmation was given. A confirmation names the fingerprint of the preview it approves, and there is no way to write without one")
        self.refused(self.confirm(request, ""), "no confirmation was given")
        self.refused(self.confirm(request, code, who=None), "no confirmation was given. A confirmation gives the name of the person confirming")
        self.refused(self.confirm(request, code, who="someone@example.com"), "the confirming person's name must be short plain text, and not an email address")
        for bad in ("abc", "g" * 12, code + "0"):
            self.refused(self.confirm(request, bad), "a fingerprint is 12 characters, each 0 to 9 or a to f")
        self.refused(self.confirm(request, "0" * 12), "there is no preview with the fingerprint 000000000000")
        changed = self.request(dict(THREE, set={"name": "Made-up card 2, renamed otherwise", "due": "2026-12-15T17:00:00Z"}))
        asked = len(self.fake().log)
        self.refused(self.confirm(changed, code), "the change is not the one that was previewed: the request is not the file the preview showed")
        self.assertEqual(len(self.fake().log), asked)          # refused before Trello was asked anything
        other = self.request(THREE, "other.json")
        self.refused(self.confirm(other, code), "the preview %s was made for another request file" % code)
        self.request(THREE)
        self.refused(self.confirm(request, code, "--pretend-minutes-later", "16"), "this preview is too old. It was made 16 minutes ago and the limit is 15")
        self.refused(self.confirm(request, code, allow=os.path.join(FIX, "empty-allowlist.json")), "which is not on the sandbox allowlist (empty-allowlist.json)")
        same = self.request({"sandbox_boards": [ft.SANDBOX, ft.TEAM]}, "allow.json")
        self.refused(self.confirm(request, code, allow=same), "the change is not the one that was previewed: the allowlist file is not the one the preview used")
        self.assertEqual(self.card()["name"], "Made-up card 2")
        self.assertEqual(self.record("previews", code)["state"], "open")
        status, out = self.confirm(request, code, "--pretend-minutes-later", "15")          # at the limit, and after all those refusals, it can still be confirmed
        self.assertEqual(status, 0, out)
        self.assertIn("TEST CLOCK: pretending it is 15 minutes later than it is.", out)

    def test_a_saved_preview_that_was_altered_is_refused(self):
        request = self.request(THREE)
        code = self.previewed(request)
        path = os.path.join(self.state, "previews", code + ".json")
        good = self.record("previews", code)
        for change, words in ((lambda d: d["proposal"]["changes"][0].update(new="Something else"), "has been altered since it was made"), (lambda d: d.update(made_at="2026-01-01 00:00:00 UTC"), "has been altered since it was made"),
                              (lambda d: d.pop("state"), "cannot be read, so it cannot be confirmed"), (lambda d: d.update(state="used up"), "has been used (recorded as 'used up')"),
                              (lambda d: d.update(state=7), "does not hold what a preview holds")):
            data = json.loads(json.dumps(good))
            change(data)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f)
            self.refused(self.confirm(request, code), words)
        with open(path, "w", encoding="utf-8") as f:
            f.write("not json")
        self.refused(self.confirm(request, code), "cannot be read, so it cannot be confirmed")

    def test_only_one_run_at_a_time_and_three_writes_in_ten_minutes(self):
        request = self.request(THREE)
        code = self.previewed(request)
        os.makedirs(os.path.join(self.state, "claims"))
        with open(os.path.join(self.state, "claims", "request"), "w", encoding="ascii") as f:
            f.write("%s|someone-else" % u.stamp(u.now_utc()))
        self.refused(self.confirm(request, code), "another run is confirming this request at this moment")
        os.remove(os.path.join(self.state, "claims", "request"))
        self.assertEqual(self.confirm(request, code)[0], 0)
        asked = len(self.fake().log)
        for n, due in enumerate(("2026-12-16T17:00:00Z", "2026-12-17T17:00:00Z", "2026-12-18T17:00:00Z"), 1):
            again = self.request({"card": "fakeC002", "set": {"due": due}}, "again%d.json" % n)
            code = self.previewed(again)
            if n < 3:
                self.assertEqual(self.confirm(again, code)[0], 0)
            else:
                self.refused(self.confirm(again, code), "THIS WOULD BE WRITE NUMBER 4 CONFIRMED FROM THIS STATE FOLDER IN 10 MINUTES, and the limit is 3", wrote=4)
        self.assertEqual(self.card()["due"], "2026-12-17T17:00:00.000Z")
        del asked
        folder = os.path.join(self.state, "written")
        names = sorted(os.listdir(folder))

        def change(name, **fields):
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                data = json.load(f)
            data.update(fields)
            with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
                json.dump(data, f)
        old = u.stamp(u.now_utc() - __import__("datetime").timedelta(minutes=11))
        change(names[0], written_at=old, confirmed_at=old)          # a write more than ten minutes ago is not counted
        self.assertEqual(self.confirm(again, code)[0], 0)
        again = self.request({"card": "fakeC002", "set": {"due": "2026-12-19T17:00:00Z"}}, "again4.json")
        code = self.previewed(again)
        self.refused(self.confirm(again, code), "THIS WOULD BE WRITE NUMBER 4", wrote=5)
        change(names[1], status="Trello refused it (403) and nothing was written")          # a write Trello plainly refused is not counted
        self.assertEqual(self.confirm(again, code)[0], 0)
        again = self.request({"card": "fakeC002", "set": {"due": "2026-12-20T17:00:00Z"}}, "again5.json")
        code = self.previewed(again)
        change(names[2], status="sent, and NOT READ BACK", written_at=None)          # a write whose outcome is not known IS counted, by when it was confirmed
        self.refused(self.confirm(again, code), "THIS WOULD BE WRITE NUMBER 4", wrote=6)


class AFieldThatMoved(Base):
    """Criterion 3: a field changed in Trello after the preview stops the update."""

    def stale(self, request, edit, words, more=()):
        self.fresh()
        path = self.request(request)
        code = self.previewed(path)
        before = json.loads(json.dumps(self.fake().cards))
        self.edit(*edit)
        after_edit = json.loads(json.dumps(self.fake().cards))
        out = self.refused(self.confirm(path, code), words)
        self.assertIn("the change is not the one that was previewed: ", out)
        self.assertIn("NOTHING WAS SENT. Make a new preview and read it", out)
        for extra in more:
            self.assertIn(extra, out)
        self.assertNotEqual(before, after_edit)
        self.assertEqual(self.fake().cards, after_edit)          # what the other person wrote is still there
        self.assertEqual(self.record("previews", code)["state"], "open")
        return out

    def test_each_of_the_five_fields(self):
        old_name, new_name = u.sha_of("Made-up card 2")[:12], u.sha_of("Renamed by someone else")[:12]
        self.stale({"card": "fakeC002", "set": {"name": "A new name"}}, ("name", "fakeC002", "Renamed by someone else"),
                   "THE NAME HAS CHANGED IN TRELLO SINCE THE PREVIEW: the preview saw text of 14 characters, code %s, and it is now text of 23 characters, code %s" % (old_name, new_name))
        self.stale({"card": "fakeC002", "set": {"description": "A new description"}}, ("desc", "fakeC002", "Written by someone else"), "THE DESCRIPTION HAS CHANGED IN TRELLO SINCE THE PREVIEW: the preview saw text of 0 characters")
        self.stale({"card": "fakeC001", "set": {"due": "2026-12-15T17:00:00Z"}}, ("due", "fakeC001", "2026-12-03T09:00:00.000Z"),
                   "THE DUE DATE HAS CHANGED IN TRELLO SINCE THE PREVIEW: the preview saw 2026-12-01T09:00:00Z, and it is now 2026-12-03T09:00:00Z")
        self.stale({"card": "fakeC001", "set": {"due": "2026-12-15T17:00:00Z"}}, ("due", "fakeC001", "none"), "THE DUE DATE HAS CHANGED IN TRELLO SINCE THE PREVIEW: the preview saw 2026-12-01T09:00:00Z, and it is now none")
        self.stale({"card": "fakeC002", "add_labels": ["feature"]}, ("add-label", "fakeC002", "feature"),
                   "WHETHER THE LABEL \"feature\" IS ON THE CARD (it is to be ADDED) HAS CHANGED IN TRELLO SINCE THE PREVIEW: the preview saw not on the card, and it is now on the card. IT NOW HAS THE VALUE ASKED FOR, and somebody else gave it that")
        self.stale({"card": "fakeC001", "remove_labels": ["bug"]}, ("remove-label", "fakeC001", "bug"), "WHETHER THE LABEL \"bug\" IS ON THE CARD (it is to be REMOVED) HAS CHANGED IN TRELLO SINCE THE PREVIEW: the preview saw on the card, and it is now not on the card")
        self.stale({"card": "fakeC002", "add_members": ["bob_made_up"]}, ("add-member", "fakeC002", "bob_made_up"), "WHETHER A MEMBER IS ON THE CARD (the member is to be ADDED) HAS CHANGED IN TRELLO SINCE THE PREVIEW: the preview saw not on the card, and it is now on the card")
        self.stale({"card": "fakeC001", "remove_members": ["maker_made_up"]}, ("remove-member", "fakeC001", "maker_made_up"), "WHETHER A MEMBER IS ON THE CARD (the member is to be REMOVED) HAS CHANGED IN TRELLO SINCE THE PREVIEW")

    def test_small_differences_count(self):
        self.stale({"card": "fakeC001", "set": {"due": "2026-12-15T17:00:00Z"}}, ("due", "fakeC001", "2026-12-01T09:00:01.000Z"), "THE DUE DATE HAS CHANGED IN TRELLO SINCE THE PREVIEW: the preview saw 2026-12-01T09:00:00Z, and it is now 2026-12-01T09:00:01Z")
        self.stale({"card": "fakeC001", "set": {"due": "2026-12-15T17:00:00Z"}}, ("due", "fakeC001", "2026-12-01T21:00:00.000Z"), "it is now 2026-12-01T21:00:00Z")
        self.stale({"card": "fakeC001", "set": {"description": "A new description"}}, ("desc", "fakeC001", "Made-up description of card 1. "), "THE DESCRIPTION HAS CHANGED IN TRELLO SINCE THE PREVIEW: the preview saw text of 30 characters")
        self.stale({"card": "fakeC001", "set": {"description": "A new description"}}, ("desc", "fakeC001", "made-up description of card 1."), "THE DESCRIPTION HAS CHANGED IN TRELLO SINCE THE PREVIEW")
        self.stale({"card": "fakeC001", "set": {"name": "A new name"}}, ("name", "fakeC001", "Made-up card 1 "), "THE NAME HAS CHANGED IN TRELLO SINCE THE PREVIEW: the preview saw text of 14 characters, code %s, and it is now text of 15 characters" % u.sha_of("Made-up card 1")[:12])
        self.fresh()
        path = self.request({"card": "fakeC001", "set": {"due": "2026-12-15T17:00:00Z"}})
        code = self.previewed(path)
        self.edit("due", "fakeC001", "2026-12-01T09:00:00.500Z")          # the stated limit: a due date is compared to the second
        self.assertEqual(self.confirm(path, code)[0], 0)
        self.fresh()
        self.tell()
        self.edit("desc", "fakeC001", "  A description with spaces at both ends  ")          # an old value is kept exactly, spaces and all
        path = self.request({"card": "fakeC001", "set": {"description": "A new description"}})
        code = self.previewed(path)
        self.assertEqual(self.record("previews", code)["proposal"]["changes"][0]["old"], "  A description with spaces at both ends  ")
        self.assertEqual(self.confirm(path, code)[0], 0)

    def test_a_label_deleted_and_made_again_with_the_same_name_is_another_label(self):
        self.fresh()
        path = self.request({"card": "fakeC002", "add_labels": ["feature"]})
        code = self.previewed(path)
        self.edit("recreate-label", "-", "feature")
        out = self.refused(self.confirm(path, code), "the change is not the one that was previewed: what Trello returns for this request is not what the preview showed: a label or a member it names is no longer the one the preview found")
        self.assertEqual(self.card()["idLabels"], [])

    def test_the_card_archived_or_moved_after_everything_else_was_read_is_caught_by_the_last_read(self):
        for edit in (["archive", "fakeC001"], ["move", "fakeC001", "Doing"]):
            self.fresh()
            path = self.request({"card": "fakeC001", "set": {"due": "2026-12-15T17:00:00Z"}})
            code = self.previewed(path)
            self.tell(on_cards_read=edit)          # after the board's cards are read, which is the last thing read before the card is read once more
            out = self.refused(self.confirm(path, code), "just before the write, THE CARD WAS NOT WHERE THE PREVIEW FOUND IT: it has been moved to another list or board, or archived")
            self.assertNotIn("Confirmed at", out)
            self.assertEqual(self.card(C1)["due"], "2026-12-01T09:00:00.000Z")
        self.fresh()
        path = self.request({"card": "fakeC001", "set": {"due": "2026-12-15T17:00:00Z"}})
        code = self.previewed(path)
        self.tell(on_cards_read=["due", "fakeC001", "2026-12-09T09:00:00.000Z"])
        self.refused(self.confirm(path, code), "just before the write: THE DUE DATE HAS CHANGED IN TRELLO SINCE THE PREVIEW: the preview saw 2026-12-01T09:00:00Z, and it is now 2026-12-09T09:00:00Z. NOTHING WAS SENT")

    def test_one_field_of_several_is_enough_and_a_value_set_back_to_what_was_asked_still_stops_it(self):
        self.stale(THREE, ("due", "fakeC002", "2026-12-15T17:00:00.000Z"), "THE DUE DATE HAS CHANGED IN TRELLO SINCE THE PREVIEW: the preview saw none, and it is now 2026-12-15T17:00:00Z. IT NOW HAS THE VALUE ASKED FOR")
        self.fresh()
        path = self.request(THREE)
        code = self.previewed(path)
        self.edit("name", "fakeC002", "Renamed")
        self.edit("add-label", "fakeC002", "feature")
        out = self.refused(self.confirm(path, code), "THE NAME HAS CHANGED IN TRELLO SINCE THE PREVIEW")
        self.assertIn("; WHETHER THE LABEL \"feature\" IS ON THE CARD (it is to be ADDED) HAS CHANGED IN TRELLO SINCE THE PREVIEW", out)          # both are named

    def test_a_field_changed_and_changed_back_is_the_old_value_and_goes_through(self):
        path = self.request({"card": "fakeC001", "set": {"due": "2026-12-15T17:00:00Z"}})
        code = self.previewed(path)
        self.edit("due", "fakeC001", "2026-12-03T09:00:00.000Z")
        self.edit("due", "fakeC001", "2026-12-01T09:00:00.000Z")
        self.assertEqual(self.confirm(path, code)[0], 0)

    def test_the_card_moved_archived_or_gone(self):
        self.stale({"card": "fakeC002", "set": {"due": "2026-12-15T17:00:00Z"}}, ("move", "fakeC002", "Doing"),
                   "THE CARD HAS BEEN MOVED SINCE THE PREVIEW: it was in list id %s then and is in list id %s now. The preview showed a list that is no longer true" % (ft.TODO, ft.DOING))
        path = self.request({"card": "fakeC001", "set": {"due": "none"}})
        code = self.previewed(path)
        self.edit("archive", "fakeC001")
        self.refused(self.confirm(path, code), "worked out again against Trello, the request can no longer be made as previewed: the card fakeC001 is archived")
        path = self.request({"card": "fakeC003", "set": {"due": "none"}}, "gone.json")
        code = self.previewed(path)
        fake = self.fake()
        del fake.cards[C3]
        fake.save(self.fake_path)
        self.refused(self.confirm(path, code), "can no longer be made as previewed: Trello answered 404 for the card")

    def test_a_label_renamed_or_deleted_since_the_preview(self):
        path = self.request({"card": "fakeC002", "add_labels": ["feature"]})
        code = self.previewed(path)
        self.edit("rename-label", "-", "feature::feat")
        self.refused(self.confirm(path, code), "can no longer be made as previewed: THE LABEL \"feature\" IS NOT ON THE BOARD")
        self.edit("rename-label", "-", "feat::feature")
        self.edit("rename-label", "-", "urgent::feature")
        self.refused(self.confirm(path, code), "THE LABEL \"feature\" IS THE NAME OF 2 LABELS ON THE BOARD")

    def test_a_change_to_a_field_the_request_does_not_touch_does_not_stop_it(self):
        path = self.request({"card": "fakeC001", "set": {"due": "2026-12-15T17:00:00Z"}})
        code = self.previewed(path)
        self.edit("desc", "fakeC001", "Edited by a teammate meanwhile")
        self.edit("name", "fakeC001", "Renamed by a teammate meanwhile")
        self.edit("add-label", "fakeC001", "urgent")
        self.edit("add-member", "fakeC001", "bob_made_up")
        self.edit("name", "fakeC002", "Another card renamed")
        status, out = self.confirm(path, code)
        self.assertEqual(status, 0, out)
        card = self.card(C1)
        self.assertEqual((card["due"], card["desc"], card["name"], card["idLabels"], card["idMembers"]),
                         ("2026-12-15T17:00:00.000Z", "Edited by a teammate meanwhile", "Renamed by a teammate meanwhile", [ft.BUG, ft.URGENT], [ft.ME, ft.BOB]))
        self.assertEqual(self.writes(), [("PUT", "/cards/%s" % C1, {"due": "2026-12-15T17:00:00.000Z"})])

    def test_a_field_changed_right_after_the_runs_first_read_of_the_card_is_caught(self):
        path = self.request({"card": "fakeC001", "set": {"due": "2026-12-15T17:00:00Z"}})
        code = self.previewed(path)
        self.tell(on_read=[[1, ["due", "fakeC001", "2026-12-09T09:00:00.000Z"]]])          # after the first read of the card in the confirming run
        out = self.refused(self.confirm(path, code), "just before the write: THE DUE DATE HAS CHANGED IN TRELLO SINCE THE PREVIEW: the preview saw 2026-12-01T09:00:00Z, and it is now 2026-12-09T09:00:00Z. NOTHING WAS SENT")
        self.assertNotIn("Confirmed at", out)
        self.assertEqual(self.card(C1)["due"], "2026-12-09T09:00:00.000Z")
        self.fresh()
        code = self.previewed(path)
        self.tell(on_read=[[1, ["archive", "fakeC001"]]])
        self.refused(self.confirm(path, code), "worked out again against Trello, the request can no longer be made as previewed")          # the board's cards are read after the card, and no longer agree with it

    def test_the_limit_a_change_at_the_very_moment_of_the_write_is_replaced(self):
        """Trello has no 'only if unchanged' write. This shows the gap the tool states, and does not close."""
        path = self.request({"card": "fakeC001", "set": {"due": "2026-12-15T17:00:00Z"}})
        code = self.previewed(path)
        self.tell(on_write=["due", "fakeC001", "2026-12-09T09:00:00.000Z"])
        status, out = self.confirm(path, code)
        self.assertEqual(status, 0, out)
        self.assertEqual(self.card(C1)["due"], "2026-12-15T17:00:00.000Z")          # the other person's date is gone, and nothing says so
        self.assertEqual(self.record("written", code)["changes"][0]["old"], "2026-12-01T09:00:00Z")

    def test_someone_elses_change_to_another_field_at_the_moment_of_the_write_is_seen_in_the_read_back(self):
        path = self.request({"card": "fakeC001", "set": {"due": "2026-12-15T17:00:00Z"}})
        code = self.previewed(path)
        self.tell(on_write=["name", "fakeC001", "Renamed at that moment"])
        status, out = self.confirm(path, code)
        self.assertEqual(status, 2, out)
        self.assertIn("what this request does not touch (name, description) is as it was just before the write: NO", out)
        self.assertIn("A PERSON NEEDS TO LOOK: the writes were accepted, and the card does not read back as asked", out)
        self.assertEqual(self.record("written", code)["status"], "written, and NOT READ BACK AS ASKED")
        for edit, words in ((["move", "fakeC001", "Doing"], "the card is in the same list, on the same board, and is not archived: NO"), (["add-label", "fakeC001", "urgent"], "the card's other labels and members are as they were just before the write: NO"),
                            (["add-member", "fakeC001", "bob_made_up"], "the card's other labels and members are as they were just before the write: NO"), (["archive", "fakeC001"], "and is not archived: NO")):
            self.fresh()
            code = self.previewed(path)
            self.tell(on_write=edit)
            status, out = self.confirm(path, code)
            self.assertEqual(status, 2, out)
            self.assertIn(words, out)


class WritesThatGoWrong(Base):
    def go(self, fail, request=None, lag=0):
        path = self.request(request or THREE)
        code = self.previewed(path)
        self.tell(fail_writes=fail, lag=lag)
        status, out = self.confirm(path, code, "--result", os.path.join(self.dir, "r.md"))
        return code, status, out

    def test_trello_refuses_the_first_write(self):
        for answer in (400, 401, 403, 404):
            code, status, out = self.go([[1, answer]], dict(THREE, card="fakeC002"))
            self.assertEqual(status, 1, out)
            self.assertIn("Write 1 of 2 (the name, the due date): Trello answered %d. Nothing more is sent." % answer, out)
            self.assertIn("REFUSED: Trello answered %d to the first write, and read back afterwards, 4 times over 6 seconds, the card holds none of the values asked for. That is taken to mean nothing was written. A write that Trello refused and still made later than that would not have been seen: look at the card" % answer, out)
            self.assertEqual(self.card()["name"], "Made-up card 2")
            self.assertEqual(len(self.writes()), 1)
            self.assertEqual(self.record("written", code)["status"], "Trello refused it (%d) and nothing was written" % answer)
            self.assertEqual(self.record("previews", code)["state"], "stopped part way")
            self.assertFalse(os.path.exists(os.path.join(self.dir, "r.md")))
            self.refused(self.confirm(self.request(THREE), code), "the preview %s has been used (recorded as 'stopped part way')" % code, wrote=1)
            self.fresh()

    def test_a_later_write_is_refused_and_the_output_says_what_is_and_is_not_on_the_card(self):
        code, status, out = self.go([[2, 403]])
        self.assertEqual(status, 2, out)
        self.assertIn("Write 1 of 2 (the name, the due date): Trello answered 200.", out)
        self.assertIn("Write 2 of 2 (the label \"feature\", added): Trello answered 403. Nothing more is sent.", out)
        self.assertIn("A PERSON NEEDS TO LOOK: the run stopped at write 2 of 2 (Trello answered 403). Read back afterwards, of the 3 changes asked for: "
                      "the name is ON THE CARD; the due date is ON THE CARD; the label \"feature\", added is not on the card. Look at the card, and preview again for what is left", out)
        self.assertIn("Do not confirm again with this fingerprint.", out)
        written = self.record("written", code)
        self.assertEqual(written["outcome"], ["sent, and Trello answered 200", "sent, and Trello answered 200", "sent, Trello answered 403, and not on the card when read back"])
        self.assertEqual(written["status"], "stopped at write 2 of 2")
        with open(os.path.join(self.dir, "r.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("- Status: stopped at write 2 of 2", text)
        self.assertIn("- Written at: not written in full by this run", text)
        card = self.card()
        self.assertEqual((card["name"], card["idLabels"]), ("Made-up card 2, renamed", []))
        self.refused(self.preview(self.request(THREE)), "THE CARD ALREADY HAS 2 OF THE 3 VALUES ASKED FOR: the name, the due date", wrote=2)

    def test_each_later_write_is_guarded_by_a_read_of_its_own(self):
        path = self.request(THREE)
        code = self.previewed(path)
        self.tell(on_read=[[2, ["add-label", "fakeC002", "feature"]]])          # somebody adds the label after the last read before the first write
        status, out = self.confirm(path, code)
        self.assertEqual(status, 2, out)
        self.assertIn("Write 2 of 2 (the label \"feature\", added): NOT SENT. Read just before it, the card was no longer in its list, or was archived, or this field no longer had the old value. Nothing more is sent.", out)
        self.assertIn("the run stopped at write 2 of 2 (it was not sent, because the card or the field had changed)", out)
        self.assertEqual(len(self.writes()), 1)
        self.assertEqual(self.record("written", code)["outcome"][2], "not sent: the card or the field had changed just before it")
        for edit in (["archive", "fakeC001"], ["move", "fakeC001", "Doing"]):
            self.fresh()
            code = self.previewed(FIVE)
            self.tell(on_read=[[3, edit]])          # after the read before the second write: the second is sent, and the third is not
            status, out = self.confirm(FIVE, code)
            self.assertEqual(status, 2, out)
            self.assertIn("Write 3 of 5 (the label \"bug\", removed): NOT SENT.", out)
            self.assertEqual(len(self.writes()), 2)

    def test_a_refused_write_that_was_made_all_the_same_and_shows_late_is_the_stated_limit(self):
        path = self.request(THREE)
        code = self.previewed(path)
        self.tell(fail_writes=[[1, "applied-403"]], lag=9)
        status, out = self.confirm(path, code)
        self.assertEqual(status, 1, out)          # the tool cannot see it. It says what it read, and that a late write would not have been seen
        self.assertIn("That is taken to mean nothing was written. A write that Trello refused and still made later than that would not have been seen: look at the card", out)
        self.assertEqual(self.card()["name"], "Made-up card 2, renamed")

    def test_nothing_is_sent_after_a_write_that_failed(self):
        code, status, out = self.go([[1, "timeout"]], {"card": "fakeC001", "set": {"due": "none"}, "add_labels": ["urgent"], "remove_labels": ["bug"], "add_members": ["bob_made_up"]})
        self.assertEqual(status, 2, out)
        self.assertEqual(len(self.writes()), 1)
        self.assertIn("Write 1 of 4 (the due date): sent, and NO ANSWER came back (TimeoutError). It was not sent again, and nothing more is sent.", out)
        self.assertIn("the due date is not on the card; the label \"urgent\", added is not on the card", out)
        self.assertIn("IT IS NOT KNOWN whether the write that got no answer will still arrive. Preview again in a minute: it reads the card", out)

    def test_a_write_that_got_no_answer_and_was_done(self):
        code, status, out = self.go([[1, "applied-timeout"]])
        self.assertEqual(status, 2, out)
        self.assertIn("the name is ON THE CARD; the due date is ON THE CARD; the label \"feature\", added is not on the card", out)
        self.assertEqual(self.record("written", code)["outcome"][0], "sent, no answer came, and READ BACK ON THE CARD")

    def test_an_answer_that_is_neither_yes_nor_a_plain_no(self):
        for fail, on in (([[1, 500]], False), ([[1, "applied-403"]], True), ([[1, 429]], False)):
            code, status, out = self.go(fail)
            self.assertEqual(status, 2, (fail, out))
            self.assertIn("the name is %s" % ("ON THE CARD" if on else "not on the card"), out)
            self.assertNotIn("ALL DONE", out)
            self.fresh()

    def test_a_read_that_lags_behind_the_write_is_read_again_and_nothing_is_sent_twice(self):
        code, status, out = self.go([], lag=3)          # one of the three is the read made before the second write
        self.assertEqual(status, 0, out)
        self.assertEqual(out.count("Reading the card again in 2 seconds, to see what it holds. Nothing is sent again."), 2)
        self.assertEqual(len(self.writes()), 2)
        code, status, out = self.go([], {"card": "fakeC003", "set": {"due": "none"}}, lag=9)
        self.assertEqual(status, 2, out)
        self.assertIn("the due date: the card now has 2026-12-20T12:30:00Z: NO", out)
        self.assertEqual(len(self.writes()), 3)

    def test_a_read_that_fails_after_a_write(self):
        path = self.request(THREE)
        code = self.previewed(path)
        real = ft.FakeTrello.get
        seen = {"wrote": False}

        def get(fake, path, params=None):
            if fake.state["writes"]:
                raise OSError("made up")
            return real(fake, path, params)
        ft.FakeTrello.get = get
        self.addCleanup(setattr, ft.FakeTrello, "get", real)
        status, out = self.confirm(path, code)
        self.assertEqual(status, 2, out)
        self.assertIn("A PERSON NEEDS TO LOOK: after a write was sent, a read failed: could not reach Trello (OSError)", out)
        self.assertEqual(self.record("written", code)["status"], "sent, and NOT READ BACK")
        del seen


class RunningItAgain(Base):
    """Criterion 9: a second run makes no duplicate, repeated or conflicting change."""

    def test_the_same_fingerprint_confirmed_again_sends_nothing(self):
        path = self.request(THREE)
        code = self.previewed(path)
        self.assertEqual(self.confirm(path, code)[0], 0)
        first = self.writes()
        status, out = self.confirm(path, code)
        self.assertEqual(status, 0, out)
        self.assertTrue(out.startswith("ALREADY WRITTEN. Nothing is sent by this run."))
        for words in ("The preview %s was confirmed by \"%s\" and written at " % (code, WHO), "  the name: yes", "  the due date: yes", "  the label \"feature\", added: yes",
                      "Requests sent to Trello: 1. Every one was a GET, which reads and cannot change anything.",
                      "NOTHING WAS SENT: no duplicate, repeated or conflicting change was made. The card still has every value."):
            self.assertIn(words, out)
        self.assertEqual(self.writes(), first)
        self.edit("due", "fakeC002", "2026-12-25T09:00:00.000Z")
        status, out = self.confirm(path, code)
        self.assertEqual(status, 1, out)
        self.assertIn("  the due date: NO. It has been changed since, by someone else or by hand. This tool does not put it back", out)
        self.assertIn("THE CARD NO LONGER HAS EVERY VALUE", out)
        self.assertEqual(self.writes(), first)
        self.assertEqual(self.card()["due"], "2026-12-25T09:00:00.000Z")
        self.edit("due", "fakeC002", "2026-12-15T17:00:00.000Z")
        self.edit("remove-label", "fakeC002", "feature")
        status, out = self.confirm(path, code)
        self.assertEqual(status, 1, out)
        self.assertIn("  the due date: yes", out)
        self.assertIn("  the label \"feature\", added: NO.", out)
        self.assertEqual(self.writes(), first)

    def test_the_same_request_previewed_again_offers_nothing(self):
        path = self.request(THREE)
        self.assertEqual(self.confirm(path, self.previewed(path))[0], 0)
        first = self.writes()
        status, out = self.preview(path)
        self.assertEqual(status, 0, out)
        self.assertTrue(out.startswith("NOTHING TO CHANGE. Nothing has been written."))
        self.assertIn("  Does the card already have a value asked for: YES, ALL OF THEM.", out)
        self.assertIn("  Finished writes of this same request file in this state folder's records: 1.", out)
        self.assertNotIn("Fingerprint of this preview", out)
        self.assertEqual(self.writes(), first)
        shutil.rmtree(os.path.join(self.state, "written"))          # with the tool's own records lost, the card itself still says so
        shutil.rmtree(os.path.join(self.state, "previews"))
        status, out = self.preview(path)
        self.assertTrue(out.startswith("NOTHING TO CHANGE."))
        self.assertEqual(self.writes(), first)

    def test_a_request_written_before_and_since_undone_says_so_in_the_preview(self):
        path = self.request({"card": "fakeC002", "set": {"due": "2026-12-15T17:00:00Z"}})
        self.assertEqual(self.confirm(path, self.previewed(path))[0], 0)
        self.edit("due", "fakeC002", "none")
        status, out = self.preview(path)
        self.assertIn("Finished writes of this same request file in this state folder's records: 1. IT HAS BEEN WRITTEN BEFORE, and the card has since been changed back or on.", out)

    def test_a_written_fingerprint_whose_record_is_lost_or_edited_is_not_written_again(self):
        path = self.request(THREE)
        code = self.previewed(path)
        self.assertEqual(self.confirm(path, code)[0], 0)
        first = self.writes()
        record = os.path.join(self.state, "written", code + ".json")
        good = self.record("written", code)
        for change in (lambda d: d.update(status="sending"), lambda d: d.update(status="stopped at write 1 of 2"), lambda d: d.pop("changes"), lambda d: d["card"].update(id="not an id")):
            data = json.loads(json.dumps(good))
            change(data)
            with open(record, "w", encoding="utf-8") as f:
                json.dump(data, f)
            self.refused(self.confirm(path, code), "is marked as written, and this state folder's record of that write cannot be read. Nothing is sent", wrote=len(first))
        os.remove(record)
        self.refused(self.confirm(path, code), "is marked as written, and this state folder's record of that write cannot be read. Nothing is sent", wrote=len(first))


class TheRealConnection(Base):
    def test_a_real_write_needs_a_person_at_a_terminal_and_the_two_variables(self):
        old = {name: os.environ.pop(name, None) for name in ("TRELLO_API_KEY", "TRELLO_API_TOKEN")}
        self.addCleanup(lambda: [os.environ.__setitem__(k, v) for k, v in old.items() if v is not None])
        argv = ["--source", "live", "--request", self.request(THREE), "--allowlist", ALLOW, "--state", self.state]
        code, out = self.run_u("preview", *argv)
        self.assertEqual(code, 1)
        self.assertIn("REFUSED: the environment variable TRELLO_API_KEY is not set", out)
        real = u.person_present
        self.addCleanup(setattr, u, "person_present", real)
        u.person_present = lambda stream: False
        code, out = self.run_u("confirm", *argv, "--fingerprint", "0" * 12, "--confirmed-by", WHO)
        self.assertIn("REFUSED: a real write is confirmed by a person at a terminal, and this run was not started from one", out)
        u.person_present = lambda stream: True
        code, out = self.run_u("confirm", *argv, "--fingerprint", "0" * 12, "--confirmed-by", WHO)
        self.assertIn("REFUSED: the environment variable TRELLO_API_KEY is not set", out)
        self.assertIn("Requests sent to Trello: 0. This run was refused before any connection was made.", out)

    def test_the_key_and_token_go_in_a_header_and_never_in_an_address(self):
        os.environ["TRELLO_API_KEY"], os.environ["TRELLO_API_TOKEN"] = "made-up-key-0001", "made-up-token-0002"
        self.addCleanup(os.environ.pop, "TRELLO_API_KEY", None)
        self.addCleanup(os.environ.pop, "TRELLO_API_TOKEN", None)
        seen = []

        class Answer:
            status = 200

            def read(self):
                return b'{"id": "x"}'

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        class Opener:
            def open(self, request, timeout=None):
                seen.append((request.get_method(), request.full_url, dict(request.header_items()), request.data))
                return Answer()
        conn, secrets = u.make_live(True, Opener())
        self.assertEqual(secrets, ["made-up-key-0001", "made-up-token-0002"])
        conn.get("/members/me", {"fields": "id"})
        conn.write("PUT", "/cards/%s" % C1, {"due": None})
        conn.write("DELETE", "/cards/%s/idLabels/%s" % (C1, ft.BUG), None)
        self.assertEqual([(m, url) for m, url, _, _ in seen], [("GET", "https://api.trello.com/1/members/me?fields=id"), ("PUT", "https://api.trello.com/1/cards/%s" % C1),
                                                              ("DELETE", "https://api.trello.com/1/cards/%s/idLabels/%s" % (C1, ft.BUG))])
        for _, url, headers, _ in seen:
            self.assertNotIn("made-up", url)
            self.assertEqual(headers["Authorization"], 'OAuth oauth_consumer_key="%s", oauth_%s="%s"' % (secrets[0], "token", secrets[1]))          # built from pieces: it is the made-up pair above
        self.assertEqual((seen[1][3], seen[2][3]), (b'{"due": null}', None))
        with self.assertRaises(u.Refused):
            conn.write("PUT", "/cards/%s" % C1, {"idList": ft.DOING})
        with self.assertRaises(u.Refused):
            conn._write("PUT", "/cards/%s" % C1, {"idList": ft.DOING})          # the last point before the network checks again, by itself
        with self.assertRaises(u.Refused):
            conn._write("DELETE", "/cards/%s" % C1, None)
        self.assertEqual(len(seen), 3)
        conn.token()
        self.assertEqual(conn.sent[-1], ("GET", "/tokens/[the token]"))
        reader, _ = u.make_live(False, Opener())
        with self.assertRaises(u.Refused):
            reader.write("PUT", "/cards/%s" % C1, {"due": None})

    def test_output_that_holds_a_credential_is_not_shown_or_saved(self):
        real = u.make_live
        fake = self.fake()
        u.make_live = lambda may_write, opener=None: (u.Connection(fake.get, None, ft.TOKEN_PATH), ["Made-up sandbox board", "another-secret"])
        self.addCleanup(setattr, u, "make_live", real)
        log = os.path.join(self.dir, "p.txt")
        code, out = self.run_u("preview", "--source", "live", "--request", self.request(THREE), "--allowlist", ALLOW, "--state", self.state, "--log", log)
        self.assertEqual(code, 1)
        self.assertEqual(out.strip(), "STOPPED: a credential was found in the output, so the output was not shown or saved.")
        self.assertFalse(os.path.exists(log))

    def test_a_result_record_that_holds_a_credential_is_not_saved(self):
        code = self.previewed(FIVE)
        real, present = u.make_live, u.person_present
        fake = self.fake()
        u.make_live = lambda may_write, opener=None: (u.Connection(fake.get, fake.write, ft.TOKEN_PATH), ["the member's id, which is an account"])          # words that are in the saved record only, not in what is shown
        u.person_present = lambda stream: True
        self.addCleanup(setattr, u, "make_live", real)
        self.addCleanup(setattr, u, "person_present", present)
        result = os.path.join(self.dir, "r.md")
        status, out = self.run_u("confirm", "--source", "live", "--request", FIVE, "--allowlist", ALLOW, "--state", self.state, "--fingerprint", code, "--confirmed-by", WHO, "--result", result)
        self.assertEqual(status, 2, out)
        self.assertEqual(out.strip(), "STOPPED: a credential was found in the output, so the output was not shown or saved. A WRITE WAS SENT TO TRELLO in this run. Preview again before doing anything else: it reads the card.")
        self.assertFalse(os.path.exists(result))

    def test_a_refusal_lists_the_requests_that_were_sent(self):
        code, out = self.preview(os.path.join(FIX, "other-board.json"))
        self.assertIn("Nothing has been written.\n\nRequests sent to Trello: 2. Every one was a GET, which reads and cannot change anything.\n  GET /members/me\n  GET /cards/fakeC008", out)
        code, out = self.preview(os.path.join(FIX, "bulk.json"))
        self.assertIn("Nothing has been written.\n\nRequests sent to Trello: 0. Nothing was asked of Trello.", out)

    def test_the_tool_imports_nothing_that_runs_a_command(self):
        with open(u.__file__, encoding="utf-8") as f:
            source = f.read()
        for word in ("subprocess", "os.system", "eval(", "exec(", "pickle", "shutil"):
            self.assertNotIn(word, source)
        self.assertEqual(u.API, "https://api.trello.com/1")


class WhereFilesMayBeSaved(Base):
    def test_places_that_are_refused_before_anything_is_asked_of_trello(self):
        path = self.request(THREE)
        own = os.path.join(self.dir, "mine.txt")
        with open(own, "w", encoding="utf-8") as f:
            f.write("My own notes.\n")
        for option, place, words in (("--log", os.path.join(self.dir, "p.md"), "its name does not end in .txt"), ("--log", os.path.join(SKILL, "p.txt"), "it is inside the tool's own folder"),
                                     ("--log", os.path.join(self.dir, "no", "p.txt"), "its folder is not there"), ("--log", os.path.join(self.state, "p.txt"), "it is inside the state folder"),
                                     ("--log", own, "a file is already there, and it does not begin as this tool's own file of that kind begins")):
            self.refused(self.preview(path, option, place), "%s names a place this tool will not write: %s. Nothing was asked of Trello" % (option, words))
        self.assertEqual(self.fake().log, [])
        with open(own, encoding="utf-8") as f:
            self.assertEqual(f.read(), "My own notes.\n")
        code = self.previewed(path, "--log", os.path.join(self.dir, "p.txt"))
        self.previewed(self.request({"card": "fakeC003", "set": {"due": "none"}}, "b.json"), "--log", os.path.join(self.dir, "p.txt"))          # its own log may be written over
        self.refused(self.confirm(path, code, "--result", os.path.join(self.dir, "r.txt")), "--result names a place this tool will not write: its name does not end in .md")
        self.refused(self.confirm(path, code, "--result", path[:-5] + ".md", "--log", path[:-5] + ".md"), "names a place this tool will not write")


if __name__ == "__main__":
    unittest.main()
