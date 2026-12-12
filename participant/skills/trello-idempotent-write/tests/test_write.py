"""Tests for write.py, against the made-up Trello. No network. Every board, list, card, label and member here is made up."""
import contextlib
import copy
import datetime
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
import urllib.parse
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, SKILL)
import write          # noqa: E402
import fake_trello    # noqa: E402

MADE_UP_KEY = "-".join(["made", "up", "key", "used", "only", "in", "tests"])        # stands where an API key would be
MADE_UP = "-".join(["made", "up", "value", "used", "only", "in", "tests"])          # stands where a token would be
ALLOWLIST = os.path.join(SKILL, "fixtures", "fake-allowlist.json")
NOT_FORESEEN = "the program failed"
KEY = "made-up-write-1"
LINE = "gtq-write-key: " + KEY
TITLE, DESCRIPTION, CHECKLIST, ITEMS, LABELS = "Made-up export card", "A made-up card for a made-up export.", "Done when", ["First check", "Second check"], ["green", "yellow"]
GREEN, YELLOW, RED = fake_trello.tid("d", 1), fake_trello.tid("d", 2), fake_trello.tid("d", 3)
STEPS = ["the card", "the checklist", "item 1", "item 2", "the label green", "the label yellow"]
PATHS = ["/cards", "/checklists", "checkItems", "checkItems", "idLabels", "idLabels"]
ME = fake_trello.ME
READS = ("gets", "log", "hidden")          # what the made-up Trello keeps of the reads it received. Everything else in its state is what it HOLDS


class Case(unittest.TestCase):
    def setUp(self):
        self.folder = os.path.realpath(tempfile.mkdtemp(prefix="gtq-write-test-"))
        self.state = os.path.join(self.folder, "state")
        os.makedirs(self.state)
        self.fake_path = os.path.join(self.state, "fake-trello.json")
        fake_trello.FakeTrello().save(self.fake_path)
        patcher = mock.patch.object(write, "pause", lambda: None)
        patcher.start()
        self.addCleanup(patcher.stop)

    def tearDown(self):
        shutil.rmtree(self.folder, ignore_errors=True)

    # ---------------------------------------------------------- helpers

    def trello(self):
        return fake_trello.FakeTrello.open(self.fake_path)

    def tell(self, **settings):
        fake = self.trello()
        for name, value in settings.items():
            setattr(fake, name, value)
        fake.save(self.fake_path)

    def change(self, how):
        fake = self.trello()
        how(fake)
        fake.save(self.fake_path)

    def fresh(self):
        """A made-up Trello as it starts, and a state folder with nothing in it from an earlier turn."""
        fake_trello.FakeTrello().save(self.fake_path)
        for folder in ("keys", "previews", "written", "claims"):
            shutil.rmtree(os.path.join(self.state, folder), ignore_errors=True)

    def ours(self, key=KEY):
        """The cards that carry the key, as the made-up Trello holds them: [(id, card)]."""
        fake = self.trello()
        return [(card_id, fake.cards[card_id]) for card_id in fake.with_key(key)]

    def held(self, key=KEY):
        """What the made-up Trello holds of the write: (how many cards carry the key, their checklists as
        [(name, [item texts])], the labels of the first)."""
        fake = self.trello()
        ids = fake.with_key(key)
        lists = [(c["name"], [i["name"] for i in c["items"]]) for _, c in sorted(fake.checklists.items()) if ids and c["idCard"] == ids[0]]
        return len(ids), lists, sorted(fake.cards[ids[0]]["idLabels"]) if ids else []

    def complete(self, key=KEY):
        return self.held(key) == (1, [(CHECKLIST, ITEMS)], [GREEN, YELLOW])

    def posts(self):
        return self.trello().posts

    def edit(self, how):
        """A person edits the one card that carries the key."""
        def do(fake):
            how(fake, fake.cards[fake.with_key(KEY)[0]], fake.with_key(KEY)[0])
        self.change(do)

    def request(self, name="request", **changed):
        data = {"key": KEY, "list": fake_trello.TODO, "title": TITLE, "description": DESCRIPTION, "checklist": {"name": CHECKLIST, "items": list(ITEMS)}, "labels": list(LABELS)}
        data.update(changed)
        path = os.path.join(self.folder, name + ".json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        return path

    def main(self, *argv):
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            try:
                code = write.main(list(argv))
            except SystemExit as stop:
                code = stop.code
            except KeyboardInterrupt:           # the tool let an interruption through: said here, so that the test fails and the test run goes on
                code = "the run was interrupted and the tool did not handle it"
        return code, printed.getvalue()

    def preview(self, request, allowlist=ALLOWLIST, extra=()):
        code, text = self.main("preview", "--source", "fake", "--request", request, "--allowlist", allowlist, "--state", self.state, *extra)
        found = re.search(r"^Fingerprint of this preview: ([0-9a-f]{12})$", text, re.M)
        return code, text, found.group(1) if found else None

    def confirm(self, request, fingerprint, by="the participant", allowlist=ALLOWLIST, extra=()):
        argv = ["confirm", "--source", "fake", "--request", request, "--allowlist", allowlist, "--state", self.state]
        argv += ["--fingerprint", fingerprint] if fingerprint is not None else []
        argv += ["--confirmed-by", by] if by is not None else []
        return self.main(*argv, *extra)

    def approved(self, **more):
        request = self.request(**more)
        code, out, fingerprint = self.preview(request)
        self.assertEqual(code, 0, out)
        self.assertIsNotNone(fingerprint, out)
        return request, fingerprint

    def go(self, extra=(), request=None):
        """A preview and its confirmation, one after the other, as a rerun is made. Returns the confirmation's (code, text)."""
        request = request or self.request()
        code, out, fingerprint = self.preview(request)
        self.assertEqual(code, 0, out)
        self.assertIsNotNone(fingerprint, out)
        return self.confirm(request, fingerprint, extra=extra)

    def assertRefused(self, code, text, words):
        self.assertEqual(code, 1, text)
        self.assertIn("REFUSED: ", text)
        self.assertIn(words, text)
        self.assertIn("Nothing has been written.", text)
        self.assertNotIn(NOT_FORESEEN, text, "refused for the reason given, and not because something broke")

    def assertCannotTell(self, code, text, words):
        self.assertEqual(code, 2, text)
        self.assertIn("CANNOT TELL: ", text)
        self.assertIn(words, text)
        self.assertIn("Nothing has been written by this run. A person needs to look.", text)
        self.assertNotIn("Fingerprint of this preview", text)
        self.assertNotIn(NOT_FORESEEN, text)

    def assertNothingOffered(self, request, words, tell=True):
        """The preview stops, issues no fingerprint, and Trello is as it was."""
        before = copy.deepcopy(self.trello().state)
        code, text, fingerprint = self.preview(request)
        (self.assertCannotTell if tell else self.assertRefused)(code, text, words)
        self.assertIsNone(fingerprint)
        after = self.trello().state
        self.assertEqual({k: v for k, v in after.items() if k not in READS}, {k: v for k, v in before.items() if k not in READS}, "the made-up Trello holds exactly what it held")
        return text


class TheKey(Case):
    def test_the_key_is_sent_in_the_call_that_creates_the_card_as_the_last_line_of_its_description(self):
        code, text = self.go()
        self.assertEqual(code, 0, text)
        first = self.posts()[0]
        self.assertEqual(first, {"path": "/cards", "body": {"idList": fake_trello.TODO, "name": TITLE, "desc": DESCRIPTION + "\n\n" + LINE, "pos": "bottom"}})
        self.assertEqual(first["body"]["desc"].split("\n")[-1], LINE)
        (card_id, card), = self.ours()
        self.assertEqual(card["desc"], DESCRIPTION + "\n\n" + LINE, "the card as the made-up Trello holds it carries the key")

    def test_a_card_with_no_description_has_the_key_line_alone(self):
        code, text = self.go(request=self.request(description=""))
        self.assertEqual(code, 0, text)
        self.assertEqual(self.posts()[0]["body"]["desc"], LINE)

    def test_the_key_is_noted_on_this_computer_before_the_call_and_the_cards_id_after(self):
        request, fingerprint = self.approved()
        seen = []
        real = fake_trello.FakeTrello.post

        def post(fake, path, params=None, body=None):
            with open(os.path.join(self.state, "keys", KEY + ".json"), encoding="utf-8") as f:
                seen.append(json.load(f))
            return real(fake, path, params, body)
        with mock.patch.object(fake_trello.FakeTrello, "post", post):
            code, text = self.confirm(request, fingerprint)
        self.assertEqual(code, 0, text)
        self.assertEqual((seen[0]["card_id"], seen[0]["board_id"], len(seen[0]["calls"]), seen[0]["calls"][-1]["step"], seen[0]["calls"][-1]["came_back"]), (None, fake_trello.SANDBOX, 1, "the card", "nothing yet"),
                         "when the create goes, the note already says, for this board, that a call for the card was sent and nothing has come back yet")
        (card_id, _), = self.ours()
        self.assertEqual(seen[1]["card_id"], card_id, "by the second call the note holds the card's id")
        with open(os.path.join(self.state, "keys", KEY + ".json"), encoding="utf-8") as f:
            note = json.load(f)
        self.assertEqual([call["step"] for call in note["calls"]], STEPS)
        self.assertTrue(all(call["came_back"] == "status 200" and call["preview"] == fingerprint for call in note["calls"]))

    def test_what_a_key_may_be(self):
        for key in ("shor1", "Has-Capitals-1", "has spaces in it 1", "-begins-with-a-dash-1", "x1" + "x" * 39, "under_score_1", "no-digit-in-it", "double--dash-1", "ends-with-a-dash-1-", 5, None, ""):
            self.assertRefused(*self.preview(self.request(key=key))[:2], "'key' names this one write: 6 to 40 small letters, digits and dashes")
        for key in ("abcde1", "a-1-b-2", "9" * 40):
            self.assertEqual(self.preview(self.request(key=key, name="k%d" % len(key)))[0], 0, key)

    def test_a_description_may_not_hold_a_key_line_of_its_own(self):
        for text in ("gtq-write-key: another-key", "See GTQ-Write-Key: x", "Notes.\ngtq-write-key:made-up-write-1"):
            self.assertRefused(*self.preview(self.request(description=text))[:2], "It may not hold the words gtq-write-key")

    def test_how_a_description_is_read_for_a_key(self):
        cases = {LINE: "line", "Notes.\n\n" + LINE: "line", "Notes.\r\n  " + LINE + "  \r\nMore below.": "line", LINE + "\n" + LINE: "line", "": None, "gtq-write-key: made-up-write-10": None, "see made-up-write-1-b": None, "xmade-up-write-1": None,
                 "gtq\\-write\\-key: made\\-up\\-write\\-1": "mention", "gtq-write-key: made\u2013up\u2014write-1": "mention", "(made-up-write-1)": "mention", "MADE-UP-WRITE-1.": "mention",
                 "gtq-write-key: made-up-write-2": None, LINE + " (old)": "mention", "The key was " + KEY + " once": "mention", LINE.upper(): "mention", "gtq-write-key:  " + KEY: "mention", "> " + LINE: "mention"}
        for desc, want in cases.items():
            self.assertEqual(write.carries(desc, KEY), want, repr(desc))


class ThePreview(Case):
    def test_it_shows_the_board_the_list_the_card_and_every_step_and_writes_nothing(self):
        before = copy.deepcopy(self.trello().state)
        code, text, fingerprint = self.preview(self.request())
        self.assertEqual(code, 0, text)
        self.assertTrue(text.startswith("PREVIEW. Nothing has been written.\n"))
        for words in ("Board:      board id 80b000000000000000000001. On the sandbox allowlist: yes.", "            Its name: Made-up sandbox board", "List:       list id 80a000000000000000000001.",
                      "            Its name: To do", "Key:        made-up-write-1. On the card it is the last line of the description: `gtq-write-key: made-up-write-1`",
                      "NO CARD CARRIES THE KEY. The search was completed.", "every card of the board, open and archived, was read (2 cards)",
                      "    title        | Made-up export card\n    description  | A made-up card for a made-up export.\n                 | \n                 | gtq-write-key: made-up-write-1\n"
                      "    checklist    | Done when\n    item 1       | First check\n    item 2       | Second check\n    labels       | green (label id %s), yellow (label id %s)\n" % (GREEN, YELLOW),
                      "   1. TO DO         create the card, with the key line in its description\n   2. TO DO         add the checklist \"Done when\" to the card\n   3. TO DO         add item 1 to the checklist: \"First check\"\n",
                      "   6. TO DO         attach the label yellow to the card (label id %s)\n" % YELLOW,
                      "THE CHANGE, exactly: 6 calls to Trello, for the steps marked TO DO, in that order, and nothing else. One new card.",
                      "Nothing has been written. To do the steps marked TO DO, a person who has read this preview confirms it by its fingerprint.", "(15 minutes after it was made)"):
            self.assertIn(words, text)
        after = self.trello().state
        self.assertEqual({k: v for k, v in after.items() if k not in READS}, {k: v for k, v in before.items() if k not in READS}, "the made-up Trello holds exactly what it held")
        self.assertEqual(self.posts(), [])
        self.assertIn("Every one was a GET, which reads and cannot change anything.", text)
        self.assertFalse(os.path.exists(os.path.join(self.state, "keys")), "a preview notes nothing about a key")

    def test_it_shows_the_tokens_scope_and_expiry_and_the_permission_and_duplicate_checks(self):
        code, text, _ = self.preview(self.request())
        self.assertIn("The token:  it belongs to member id %s. Write scope for this board: yes. Read: yes. It expires: 2027-01-01T00:00:00.000Z." % ME, text)
        self.assertIn("Permission check, asked of Trello: the token's member is on this board as: normal. That role may create and change cards. The board is private.", text)
        self.assertIn("Duplicate check: the search for the key above. Cards on the board that carry the key: 0.", text)
        self.assertIn("Where Trello cannot check: Trello has no rule against a second card, checklist or item with the same name", text)
        snapshots = re.findall(r"^Snapshot of every card of the board, as Trello returned them, (?:before|after) the preview: +([0-9a-f]{16})$", text, re.M)
        self.assertEqual(len(snapshots), 2)
        self.assertEqual(snapshots[0], snapshots[1])
        self.change(lambda fake: fake.boards[fake_trello.SANDBOX].update(permissionLevel="org"))
        self.assertIn("The board is visible to everyone in its workspace.", self.preview(self.request(name="org"))[1])

    def test_the_time_limit_shown_is_the_one_enforced_and_only_confirm_is_given_a_way_to_write(self):
        code, text, fingerprint = self.preview(self.request())
        made, expires = (datetime.datetime.strptime(re.search(r"^%s +(.*) UTC" % word, text, re.M).group(1), "%Y-%m-%d %H:%M:%S") for word in ("Made:", "Expires:"))
        self.assertEqual(expires - made, datetime.timedelta(minutes=write.LIMIT_MINUTES))
        self.assertEqual(write.LIMIT_MINUTES, 15)
        given = []
        with mock.patch.object(write, "run", lambda args, conn: given.append((args.command, conn._post is not None)) or 0):
            self.main("preview", "--source", "fake", "--request", self.request(), "--allowlist", ALLOWLIST, "--state", self.state)
            self.main("confirm", "--source", "fake", "--request", self.request(), "--allowlist", ALLOWLIST, "--state", self.state, "--fingerprint", fingerprint, "--confirmed-by", "x")
        self.assertEqual(given, [("preview", False), ("confirm", True)])

    def test_the_commands_that_only_read_have_no_way_to_write(self):
        fake = fake_trello.FakeTrello()
        conn = write.Connection(fake.get, None, fake_trello.TOKEN_PATH)
        with self.assertRaises(write.Refused):
            conn.post("card", "/cards", {"idList": fake_trello.TODO, "name": "x", "desc": "x", "pos": "bottom"})
        self.assertEqual(fake.posts, [])
        with mock.patch.object(fake_trello.FakeTrello, "post", side_effect=AssertionError("a preview wrote")):
            self.assertEqual(self.preview(self.request())[0], 0)

    def test_other_peoples_text_and_the_members_id_are_shown_and_not_saved(self):
        log = os.path.join(self.folder, "log.txt")
        code, text, fingerprint = self.preview(self.request(), extra=["--log", log])
        with open(log, encoding="utf-8") as f:
            saved = f.read()
        with open(os.path.join(self.state, "previews", fingerprint + ".json"), encoding="utf-8") as f:
            kept = f.read()
        for theirs in ("Its name: Made-up sandbox board", "Its name: To do"):
            self.assertIn(theirs, text)
            self.assertNotIn(theirs, saved)
            self.assertNotIn(theirs, kept)
        self.assertIn(ME, text)
        self.assertNotIn(ME, saved)
        self.assertNotIn(ME, kept, "the member's id is not in the saved preview either: a checksum of it is")
        self.assertIn("[an account's id: shown on screen and not saved]", saved)
        self.assertIn("    title        | " + TITLE, saved, "the request's own text is saved")
        for other in ("Made-up older card", "Nothing to do with any write", "Made-up archived card"):
            self.assertNotIn(other, text + saved + kept, "the other cards of the board are read to search for the key, and nothing of them is shown or kept")

    def test_a_change_while_the_preview_is_made_gives_no_preview(self):
        older = fake_trello.tid("c", 1)
        changes = {"a title": lambda cards: cards[older].update(name="Renamed meanwhile"), "a description": lambda cards: cards[older].update(desc="Rewritten meanwhile"),
                   "a label": lambda cards: cards[older]["idLabels"].append(GREEN), "a move": lambda cards: cards[older].update(idList=fake_trello.DOING),
                   "an archive": lambda cards: cards[older].update(closed=True), "a new card": lambda cards: cards.update({"80c000000000000000000444": dict(cards[older], shortLink="fakeC444")})}
        real = fake_trello.FakeTrello.get
        for what, change in changes.items():
            self.fresh()
            calls = []

            def get(fake, path, params=None, change=change, calls=calls):
                answer = real(fake, path, params)
                if path.endswith("/cards"):
                    calls.append(path)
                    if len(calls) == 1:
                        change(fake.state["cards"])
                return answer
            with mock.patch.object(fake_trello.FakeTrello, "get", get):
                code, text, fingerprint = self.preview(self.request())
            self.assertRefused(code, text, "the board's cards changed in Trello while the preview was being made")
            self.assertIsNone(fingerprint, what)


class AnInterruptedWrite(Case):
    """After the card is created and before its checklist and labels: the quest's own case, and every other step."""

    def assertOneCardComplete(self, posts=6, creates=1):
        self.assertTrue(self.complete(), self.held())
        self.assertEqual(len([card for card in self.trello().cards.values() if card["name"] == TITLE]), 1, "one card with that title is on the board, whatever was sent")
        self.assertEqual(sum(1 for post in self.posts() if post["path"] == "/cards"), creates, "how many times a card was asked for")
        self.assertEqual(len(self.posts()), posts)
        if posts == 6:
            self.assertEqual([post["path"].split("/")[-1] if post["path"].count("/") > 1 else post["path"] for post in self.posts()], PATHS, "each call once, in order")

    def test_stopped_after_the_card_the_rerun_finds_it_and_does_only_the_rest(self):
        code, text = self.go(extra=["--stop-after", "1"])
        self.assertEqual(code, 2, text)
        self.assertIn("A PERSON NEEDS TO LOOK: STOPPED ON PURPOSE after 1 call (--stop-after 1), as an interruption would stop it. 1 of this run's 6 steps were done. THE WRITE IS PART DONE.", text)
        self.assertEqual(self.held(), (1, [], []), "a bare card: no checklist, no labels")
        self.assertIn("Kinds: GET, POST.", text, "a run that stops part way lists every request it sent")
        self.assertEqual(len(re.findall(r"^  POST ", text, re.M)), 1)
        self.assertIn("\n  POST /cards\n", text)
        used = os.listdir(os.path.join(self.state, "previews"))[0][:-5]
        self.assertRefused(*self.confirm(self.request(), used), "the preview %s has been used (recorded as 'stopped part way'). A fingerprint is used once." % used)
        (card_id, _), = self.ours()
        request = self.request()
        code, out, fingerprint = self.preview(request)
        self.assertEqual(code, 0, out)
        self.assertIn("ONE CARD CARRIES THE KEY: card id %s (short link fakeC901). IT IS THIS WRITE'S CARD. NO CARD WOULD BE CREATED." % card_id, out)
        self.assertIn("   1. ALREADY THERE create the card, with the key line in its description. It is card id %s\n   2. TO DO         add the checklist" % card_id, out)
        self.assertIn("THE CHANGE, exactly: 5 calls to Trello, for the steps marked TO DO, in that order, and nothing else. NO NEW CARD: the steps are added to card id %s." % card_id, out)
        self.assertIn("Duplicate check: the search for the key above. Cards on the board that carry the key: 1.", out)
        self.assertEqual(len(self.posts()), 1, "the preview of the rerun sent nothing")
        code, text = self.confirm(request, fingerprint)
        self.assertEqual(code, 0, text)
        self.assertNotIn("Step 1 DONE", text)
        self.assertIn("Step 2 DONE: add the checklist \"Done when\" to the card.", text)
        self.assertIn("ALL DONE: the write of the key made-up-write-1 is complete, as one card, card id %s. 5 steps were done by this run." % card_id, text)
        self.assertOneCardComplete()
        self.assertEqual([c for c, _ in self.ours()], [card_id], "the same card, and no second one")

    def test_stopped_after_each_step_in_turn_the_rerun_completes_the_same_card(self):
        for stop in range(1, 6):
            self.fresh()
            code, text = self.go(extra=["--stop-after", str(stop)])
            self.assertEqual(code, 2, text)
            self.assertEqual(len(self.posts()), stop)
            (card_id, _), = self.ours()
            code, out, fingerprint = self.preview(self.request())
            self.assertEqual(len(re.findall(r"^ +[0-9]+\. ALREADY THERE", out, re.M)), stop, out)
            self.assertEqual(len(re.findall(r"^ +[0-9]+\. TO DO", out, re.M)), 6 - stop, out)
            code, text = self.confirm(self.request(), fingerprint)
            self.assertEqual(code, 0, "stopped after %d: %s" % (stop, text))
            self.assertOneCardComplete()
            self.assertEqual([c for c, _ in self.ours()], [card_id])
        self.fresh()
        code, text = self.go(extra=["--stop-after", "6"])
        self.assertEqual(code, 0, "a stop after the last step is no stop: " + text)

    def test_stopped_twice_and_three_runs_still_make_one_card(self):
        self.assertEqual(self.go(extra=["--stop-after", "1"])[0], 2)
        self.assertEqual(self.go(extra=["--stop-after", "2"])[0], 2)
        self.assertEqual(self.held(), (1, [(CHECKLIST, ["First check"])], []))
        self.assertEqual(self.go()[0], 0)
        self.assertOneCardComplete()

    def test_the_key_on_the_card_is_enough_with_this_computers_note_lost(self):
        for stop in (1, 3, 5):
            self.fresh()
            self.assertEqual(self.go(extra=["--stop-after", str(stop)])[0], 2)
            shutil.rmtree(os.path.join(self.state, "keys"))
            shutil.rmtree(os.path.join(self.state, "written"))
            shutil.rmtree(os.path.join(self.state, "previews"))
            code, text = self.go()
            self.assertEqual(code, 0, text)
            self.assertOneCardComplete()

    def test_killed_after_each_call_was_done_the_run_says_so_and_the_rerun_completes(self):
        for kill in range(1, 7):
            self.fresh()
            self.tell(fail_posts=[[kill, "killed"]])
            code, text = self.go()
            self.assertEqual(code, 2, "killed at call %d: %s" % (kill, text))
            self.assertIn("A PERSON NEEDS TO LOOK: a call was sent, and the run was then interrupted. THE WRITE MAY BE PART DONE.", text)
            self.assertIn("RESULT RECORD", text)
            self.assertIn("%s: no id. Sent, and NOT READ BACK" % STEPS[kill - 1], text)
            self.assertEqual(len(self.posts()), kill)
            self.assertEqual(self.held()[0], 1)
            code, out, fingerprint = self.preview(self.request())
            if kill == 6:
                self.assertTrue(out.startswith("NOTHING TO DO. Nothing has been written."), out)
                self.assertIsNone(fingerprint)
            else:
                self.assertEqual(len(re.findall(r"^ +[0-9]+\. ALREADY THERE", out, re.M)), kill, "the step that was done and not read back is found: " + out)
                self.assertEqual(self.confirm(self.request(), fingerprint)[0], 0)
            self.assertOneCardComplete()

    def test_a_call_that_is_done_and_gets_no_answer_is_found_by_reading_and_the_run_goes_on(self):
        for which in range(1, 7):
            self.fresh()
            self.tell(fail_posts=[[which, "applied-timeout"]])
            code, text = self.go()
            self.assertEqual(code, 0, "no answer to call %d: %s" % (which, text))
            self.assertIn("Step %d, %s: the call was sent and NO ANSWER came back (TimeoutError). It was not sent again. Reading Trello to see:" % (which, STEPS[which - 1]), text)
            self.assertIn("No answer came to the call; it was found by reading Trello.", text)
            self.assertOneCardComplete()

    def forget(self):
        """A person, having looked at the board, removes this computer's note of the key by hand."""
        os.remove(os.path.join(self.state, "keys", KEY + ".json"))

    def test_a_call_that_gets_no_answer_and_was_not_done_stops_the_run_and_is_not_offered_again_until_a_person_has_looked(self):
        for which in range(2, 7):
            self.fresh()
            self.tell(fail_posts=[[which, "timeout"]])
            code, text = self.go()
            self.assertEqual(code, 2, text)
            self.assertIn("A PERSON NEEDS TO LOOK: step %d, %s, was sent and no answer came, and read back afterwards it is NOT THERE. IT IS NOT KNOWN whether it will still arrive. It was not sent again." % (which, STEPS[which - 1]), text)
            self.assertIn("Until a person has looked, it will not offer this step again", text)
            self.assertEqual(len(self.posts()), which, "the call was sent once, and nothing after it")
            self.assertIn("%s: no id. Sent, and not there when read back" % STEPS[which - 1], text)
            later = write.now_utc() + datetime.timedelta(days=30)
            for clock in (write.now_utc, lambda: later):
                with mock.patch.object(write, "now_utc", clock):
                    out = self.assertNothingOffered(self.request(), "A CALL FOR %s OF THE KEY made-up-write-1 WAS SENT at " % STEPS[which - 1].upper())
                self.assertIn("AND IT IS NOT KNOWN WHETHER TRELLO ACTED ON IT (what came back: no answer). Trello does not show it now. IT MAY STILL ARRIVE", out)
                self.assertIn("LOOK AT THE CARD IN TRELLO, in your browser.", out)
                self.assertIn("remove this computer's note of the key by hand (the file keys/made-up-write-1.json in the state folder) and preview again", out)
            self.assertEqual(len(self.posts()), which, "however long it waits, the workflow does not decide for itself that the call did not happen")
            self.forget()
            code, text = self.go()
            self.assertEqual(code, 0, text)
            self.assertOneCardComplete(posts=7)

    def test_a_step_that_got_no_answer_and_arrives_later_is_found_and_not_sent_again(self):
        self.tell(fail_posts=[[3, "timeout"]])
        self.assertEqual(self.go()[0], 2)
        self.assertNothingOffered(self.request(), "A CALL FOR ITEM 1 OF THE KEY")
        self.change(lambda fake: list(fake.checklists.values())[0]["items"].append({"id": fake.new_id("f"), "name": "First check", "state": "incomplete", "pos": 9}))       # the call arrives after all
        code, out, fingerprint = self.preview(self.request())
        self.assertEqual(code, 0, "the item shows now, so what happened is known, and the note is not in the way: " + out)
        self.assertEqual(len(re.findall(r"^ +[0-9]+\. ALREADY THERE", out, re.M)), 3)
        self.assertEqual(self.confirm(self.request(), fingerprint)[0], 0)
        self.assertTrue(self.complete())
        self.assertEqual(len(self.posts()), 6, "three by the first run, the item by itself, three by the rerun")

    def test_a_create_that_gets_no_answer_is_never_offered_again_by_the_workflow_itself(self):
        self.tell(fail_posts=[[1, "timeout"]])
        code, text = self.go()
        self.assertEqual(code, 2, text)
        self.assertIn("step 1, the card, was sent and no answer came, and read back afterwards it is NOT THERE.", text)
        self.assertIn("Card id: none: no card is known to have been created", text)
        self.assertEqual(self.held()[0], 0)
        later = write.now_utc() + datetime.timedelta(days=30)          # the made-up token expires on 1 January 2027
        for clock in (write.now_utc, lambda: later):
            with mock.patch.object(write, "now_utc", clock):
                out = self.assertNothingOffered(self.request(), "A CALL FOR THE CARD OF THE KEY made-up-write-1 WAS SENT at ")
            self.assertIn("LOOK AT THE BOARD IN TRELLO, in your browser, among the archived cards too.", out)
            self.assertIn("That is a person's decision. This workflow does not make it, however long it waits", out)
        self.assertNothingOffered(self.request(name="another-file"), "A CALL FOR THE CARD OF THE KEY made-up-write-1 WAS SENT at ")
        self.assertEqual(len(self.posts()), 1)
        self.forget()
        shutil.rmtree(os.path.join(self.state, "previews"))          # this preview is in the same second as the first, and a preview is named by its fingerprint
        code, text = self.go()
        self.assertEqual(code, 0, "a person looked, saw no card, and removed the note: " + text)
        self.assertTrue(self.complete())
        self.assertEqual(sum(1 for post in self.posts() if post["path"] == "/cards"), 2, "two calls were sent in all, the first of which the made-up Trello did not act on")

    def test_a_create_that_was_done_and_not_answered_and_is_slow_to_show_never_leads_to_a_second_card(self):
        for how in ("applied-timeout", "killed"):
            self.fresh()
            self.tell(fail_posts=[[1, how]], lag=10000)
            code, text = self.go()
            self.assertEqual(code, 2, text)
            later = write.now_utc() + datetime.timedelta(days=2)
            with mock.patch.object(write, "now_utc", lambda: later):
                self.assertNothingOffered(self.request(), "A CALL FOR THE CARD OF THE KEY made-up-write-1 WAS SENT at ")
            self.assertEqual(len(self.trello().with_key(KEY)), 1, "the card IS there, though the board's list does not show it")
            self.tell(hidden=[])
            code, text = self.go()
            self.assertEqual(code, 0, "the card has shown, and is found by its key though this computer never had its id: " + text)
            self.assertOneCardComplete()

    def test_a_card_trello_accepted_that_is_slow_to_show_is_not_said_to_have_lost_its_key_line(self):
        self.tell(lag=10000)
        code, text = self.go()
        self.assertEqual(code, 2, text)
        out = self.assertNothingOffered(self.request(), "WAS CREATED, as card id %s, and Trello gives it by its id WITH ITS KEY LINE, BUT IT IS NOT AMONG THE BOARD'S CARDS" % self.trello().with_key(KEY)[0])
        self.assertIn("Preview again in a minute. Do not change the card", out)
        self.assertNotIn("KEY LINE IS GONE", out)
        self.assertNotIn("put the line", out)
        self.tell(hidden=[])
        self.assertEqual(self.go()[0], 0)
        self.assertOneCardComplete()

    def test_a_card_that_trello_accepted_and_does_not_show_at_once_is_waited_for(self):
        self.tell(lag=2)
        code, text = self.go()
        self.assertEqual(code, 0, text)
        self.assertOneCardComplete()
        self.fresh()
        self.tell(lag=50)
        code, text = self.go()
        self.assertEqual(code, 2, text)
        self.assertIn("step 1, the card, was sent and Trello accepted it, and read back afterwards it is NOT THERE.", text)
        with open(os.path.join(self.state, "keys", KEY + ".json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["card_id"], self.trello().with_key(KEY)[0], "Trello gave the id, and it is noted though the card did not show")

    def test_trello_refusing_a_step(self):
        for which in range(1, 7):
            self.fresh()
            self.tell(fail_posts=[[which, 403]])
            code, text = self.go()
            words = "Trello answered 403 to step %d, %s, and read back afterwards it is not there, so it was not done." % (which, STEPS[which - 1])
            if which == 1:
                self.assertEqual(code, 1, text)
                self.assertIn("REFUSED: " + words, text)
                self.assertNotIn("Nothing has been written.", text, "a call WAS sent, so those words are not used")
                shutil.rmtree(os.path.join(self.state, "previews"))          # the rerun is in the same second as the first preview, and a preview is named by its fingerprint
                self.assertEqual(self.go()[0], 0, "Trello said no, so it is KNOWN that no card was made, and the next preview offers to create it")
            else:
                self.assertEqual(code, 2, text)
                self.assertIn("A PERSON NEEDS TO LOOK: " + words, text)
                self.assertIn("THE STEPS BEFORE IT WERE DONE, so the write is part done.", text)
                self.assertEqual(self.go()[0], 0)
            self.assertNotIn("Made-up refusal", text)
            self.assertOneCardComplete(posts=7, creates=2 if which == 1 else 1)

    def test_an_answer_that_does_not_say(self):
        for status in (500, 429, 201):
            self.fresh()
            self.tell(fail_posts=[[2, status]])
            code, text = self.go()
            self.assertEqual(code, 2, text)
            self.assertIn("A PERSON NEEDS TO LOOK: Trello answered %d to step 2, the checklist. Read back afterwards, it is not there. IT IS NOT KNOWN whether it will still arrive." % status, text)
            out = self.assertNothingOffered(self.request(), "A CALL FOR THE CHECKLIST OF THE KEY made-up-write-1 WAS SENT at ")
            self.assertIn("AND IT IS NOT KNOWN WHETHER TRELLO ACTED ON IT (what came back: status %d)" % status, out, "an answer that does not say is not a refusal: the step is not offered again")

    def test_a_run_that_dies_outright_after_a_call_leaves_its_preview_marked_as_used(self):
        request, fingerprint = self.approved()
        real = fake_trello.FakeTrello.post

        def post(fake, path, params=None, body=None):
            real(fake, path, params, body)
            raise SystemExit(9)             # the program ends here, with no chance to tidy up
        with mock.patch.object(fake_trello.FakeTrello, "post", post):
            code, text = self.confirm(request, fingerprint)
        self.assertEqual(code, 9)
        self.assertEqual(self.held(), (1, [], []), "the card was made, and the run noted nothing after that")
        with open(os.path.join(self.state, "previews", fingerprint + ".json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["state"], "writing", "the preview was marked BEFORE the first call went")
        with open(os.path.join(self.state, "written", fingerprint + ".json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["status"], "sending")
        self.assertRefused(*self.confirm(request, fingerprint), "has been used (recorded as 'writing')")
        self.assertEqual(self.go()[0], 0, "and the rerun finds the card by its key")
        self.assertOneCardComplete()

    def test_the_thing_read_back_must_be_the_one_trello_answered_with(self):
        request, fingerprint = self.approved()
        real = fake_trello.FakeTrello.post

        def post(fake, path, params=None, body=None):
            status, headers, answer = real(fake, path, params, body)
            return status, headers, dict(answer, id="80b000000000000000000777") if path == "/checklists" else answer
        with mock.patch.object(fake_trello.FakeTrello, "post", post):
            code, text = self.confirm(request, fingerprint)
        self.assertEqual(code, 2, text)
        self.assertIn("A PERSON NEEDS TO LOOK: step 2, the checklist: Trello answered with the id 80b000000000000000000777, and read back afterwards the one that is there has the id ", text)
        self.assertEqual(len(self.posts()), 2, "nothing is added to a checklist that may not be this run's")

    def test_the_card_changed_after_the_last_call_does_not_read_back_as_asked(self):
        def checklist_of(fake):
            return [c for c in fake.state["checklists"].values() if c["idCard"] == fake.with_key(KEY)[0]][0]
        changes = {"its title is the request's, it is in the list named, and it is not archived: NO": lambda fake: fake.state["cards"][fake.with_key(KEY)[0]].update(name="Renamed at the last moment"),
                   "its title is the request's, it is in the list named, and it is not archived: NO ": lambda fake: fake.state["cards"][fake.with_key(KEY)[0]].update(closed=True),
                   "its title is the request's, it is in the list named, and it is not archived: NO  ": lambda fake: fake.state["cards"][fake.with_key(KEY)[0]].update(idList=fake_trello.DOING),
                   "with exactly the 2 items asked for, each once: NO": lambda fake: fake.state["checklists"].update({"80b000000000000000000777": {"idCard": fake.with_key(KEY)[0], "name": "Another", "pos": 9, "items": []}}),
                   "it has one checklist, \"Done when\", with exactly the 2 items asked for, each once: NO": lambda fake: checklist_of(fake)["items"].append({"id": fake.new_id("f"), "name": "Second check", "state": "incomplete", "pos": 9}),
                   "its labels are exactly the 2 asked for: NO": lambda fake: fake.state["cards"][fake.with_key(KEY)[0]]["idLabels"].append(RED),
                   "is carried by exactly one card of the board, card id": lambda fake: fake.state["cards"].update({"80c000000000000000000555": dict(fake.state["cards"][fake.with_key(KEY)[0]], shortLink="fakeC555")}),
                   "is carried by exactly one card of the board, card id ": lambda fake: fake.state["cards"][fake.with_key(KEY)[0]].update(desc="Rewritten, and the key line lost.")}
        for words, change in changes.items():
            self.fresh()
            request, fingerprint = self.approved()

            seen, get = [], fake_trello.FakeTrello.get

            def read(fake, path, params=None, change=change, seen=seen):
                if len(fake.state["posts"]) == 6 and path.endswith("/cards"):
                    seen.append(path)
                    if len(seen) == 2:          # the sixth call has been read back; this read begins the last read-back of the whole card
                        change(fake)
                return get(fake, path, params)
            with mock.patch.object(fake_trello.FakeTrello, "get", read):
                code, text = self.confirm(request, fingerprint)
            self.assertEqual(code, 2, words + text)
            self.assertIn(words.rstrip(), text)
            self.assertEqual(len(re.findall(r": NO$", text, re.M)), 2 if words.endswith("card id ") else 1, "that line says NO, and with the key line lost the line about the description too: " + words)
            self.assertIn("A PERSON NEEDS TO LOOK: the steps were done and the card does not read back as asked. See the lines marked NO.", text)
            self.assertNotIn("ALL DONE", text)
            self.assertIn("NOT as asked. See the run's output", text)
            self.assertIn("Status: every step of this run was done, and the card did NOT read back as asked", text)
            self.assertTrue(re.search(r": NO$", text, re.M), text)
        self.fresh()
        request, fingerprint = self.approved()
        seen, get = [], fake_trello.FakeTrello.get

        def edited(fake, path, params=None):
            if len(fake.state["posts"]) == 6 and path.endswith("/cards"):
                seen.append(path)
                if len(seen) == 2:
                    fake.state["cards"][fake.with_key(KEY)[0]].update(desc="A person edited this at the last moment.\n\n" + LINE)
            return get(fake, path, params)
        with mock.patch.object(fake_trello.FakeTrello, "get", edited):
            code, text = self.confirm(request, fingerprint)
        self.assertEqual(code, 0, "an edit that keeps the key line is allowed at any moment: " + text)
        self.assertIn("  its description HAS BEEN EDITED BY A PERSON, and still has the key line as a line of its own: yes", text)

    def as_a_program(self, *argv):
        """Runs the tool as a program of its own, as a person would, so that it can really be killed."""
        import subprocess
        return subprocess.run([sys.executable, "-B", os.path.join(SKILL, "write.py")] + list(argv), capture_output=True, text=True, timeout=60)

    def test_a_program_that_is_really_killed_after_a_call_leaves_a_claim_and_the_rerun_takes_it_over(self):
        for dead_at in (1, 3, 6):
            self.fresh()
            request, fingerprint = self.approved()
            self.tell(fail_posts=[[dead_at, "dead"]])
            done = self.as_a_program("confirm", "--source", "fake", "--request", request, "--allowlist", ALLOWLIST, "--state", self.state, "--fingerprint", fingerprint, "--confirmed-by", "the participant")
            self.assertEqual((done.returncode, done.stdout), (137, ""), "the program was ended at once: it printed nothing and tidied nothing up")
            self.assertEqual(len(self.posts()), dead_at)
            self.assertEqual(self.held()[0], 1)
            with open(os.path.join(self.state, "claims", KEY), encoding="ascii") as f:
                self.assertEqual(len(f.read().split("|")), 3, "its claim on the key is still there, with the number of the program that made it")
            with open(os.path.join(self.state, "previews", fingerprint + ".json"), encoding="utf-8") as f:
                self.assertEqual(json.load(f)["state"], "writing")
            with open(os.path.join(self.state, "keys", KEY + ".json"), encoding="utf-8") as f:
                note = json.load(f)
            self.assertEqual((len(note["calls"]), note["calls"][-1]["step"], note["calls"][-1]["came_back"]), (dead_at, STEPS[dead_at - 1], "nothing yet"), "the note says the call was sent, and nothing more")
            code, text = self.confirm(request, fingerprint)
            self.assertRefused(code, text, "has been used (recorded as 'writing')")
            self.assertIn("NOTE: an earlier run left its claim on this key (last renewed at ", text)
            self.assertIn("and is no longer running: it was killed, or it crashed. Its claim is taken over.", text)
            self.assertFalse(os.path.exists(os.path.join(self.state, "claims", KEY)), "the dead run's claim was taken over, and given back when this run ended")
            code, out, again = self.preview(self.request())
            if dead_at == 6:
                self.assertTrue(out.startswith("NOTHING TO DO."), out)
            else:
                self.assertEqual(len(re.findall(r"^ +[0-9]+\. ALREADY THERE", out, re.M)), dead_at, "the call the program died after is found on the card: " + out)
                code, text = self.confirm(self.request(), again)
                self.assertEqual(code, 0, text)
            self.assertOneCardComplete()

    def test_a_claim_is_taken_over_only_from_a_run_that_is_dead_or_has_been_silent_for_ten_minutes(self):
        request, fingerprint = self.approved()
        os.makedirs(os.path.join(self.state, "claims"))
        path = os.path.join(self.state, "claims", KEY)

        def claim(minutes_ago, pid):
            with open(path, "w", encoding="ascii") as f:
                f.write("|".join([write.stamp(write.now_utc() - datetime.timedelta(minutes=minutes_ago)), "someone-else"] + ([str(pid)] if pid else [])))
        for minutes_ago, pid in ((0, os.getpid()), (9, os.getpid()), (9, None)):
            claim(minutes_ago, pid)
            self.assertRefused(*self.confirm(request, fingerprint), "another run is confirming this request at this moment")
        self.assertEqual(self.posts(), [])
        for content in ("not a claim", write.stamp(write.now_utc() + datetime.timedelta(minutes=5)) + "|x|1"):
            with open(path, "w", encoding="ascii") as f:
                f.write(content)
            self.assertRefused(*self.confirm(request, fingerprint), "there is a claim on this request that cannot be read, or is dated in the future")
        self.assertEqual(self.posts(), [])
        self.assertFalse(write.running(2 ** 22 + 12345) and write.running(2 ** 30), "a number no program has is not running")
        self.assertTrue(write.running(os.getpid()))
        claim(11, os.getpid())
        code, text = self.confirm(request, fingerprint)
        self.assertEqual(code, 0, text)
        self.assertIn("and has made no call for more than 10 minutes. Its claim is taken over.", text)

    def test_a_resumed_run_keeps_what_this_computer_noted_before(self):
        self.tell(fail_posts=[[2, "applied-timeout"]])
        self.assertEqual(self.go(extra=["--stop-after", "3"])[0], 2)
        card_id = self.ours()[0][0]
        self.assertEqual(self.go()[0], 0)
        with open(os.path.join(self.state, "keys", KEY + ".json"), encoding="utf-8") as f:
            note = json.load(f)
        self.assertEqual((note["card_id"], note["board_id"], [call["step"] for call in note["calls"]]), (card_id, fake_trello.SANDBOX, STEPS), "the card's id and the first run's calls are still there, with the second run's after them")
        self.assertEqual(note["calls"][1]["came_back"], "no answer")
        self.assertTrue(all("id" in call for call in note["calls"]), "each call has the id of the thing it made, the one found by reading too")
        self.fresh()
        self.tell(fail_posts=[[1, "applied-timeout"]])
        self.assertEqual(self.go(extra=["--stop-after", "1"])[0], 2)
        with open(os.path.join(self.state, "keys", KEY + ".json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["card_id"], self.ours()[0][0], "a card found by reading, after no answer came, has its id noted too")

    def test_a_card_whose_checklists_cannot_be_read_is_not_taken_to_have_none(self):
        self.assertEqual(self.go(extra=["--stop-after", "3"])[0], 2)
        real = fake_trello.FakeTrello.get
        good = real(self.trello(), "/cards/%s/checklists" % self.ours()[0][0], {"checkItems": "all", "fields": "name,idCard"})[2][0]
        answers = {"status 500": (500, {}, []), "status 404": (404, {}, {}), "not a list": (200, {}, {"checklists": []}), "a checklist with no items given": (200, {}, [{k: v for k, v in good.items() if k != "checkItems"}]),
                   "an item with no text": (200, {}, [dict(good, checkItems=[{"id": good["checkItems"][0]["id"], "state": "incomplete"}])]), "an item with no state": (200, {}, [dict(good, checkItems=[{"id": good["checkItems"][0]["id"], "name": "x"}])]),
                   "a checklist of another card": (200, {}, [dict(good, idCard="80c000000000000000000001")]), "a checklist with no name": (200, {}, [{k: v for k, v in good.items() if k != "name"}])}
        for what, answer in answers.items():
            with mock.patch.object(fake_trello.FakeTrello, "get", lambda fake, path, params=None, answer=answer: answer if path.endswith("/checklists") else real(fake, path, params)):
                text = self.assertNothingOffered(self.request(), "so which steps are done is NOT KNOWN")
            self.assertEqual(len(self.posts()), 3, what)

    def test_a_search_that_names_a_card_of_another_board_is_not_believed(self):
        real = fake_trello.FakeTrello.get

        def get(fake, path, params=None):
            status, headers, body = real(fake, path, params)
            if path.endswith("/cards"):
                body = [dict(row, idBoard=fake_trello.TEAM) if row.get("name") == "Made-up older card" else row for row in body]
            return status, headers, body
        with mock.patch.object(fake_trello.FakeTrello, "get", get):
            self.assertNothingOffered(self.request(), "Trello's list of the board's cards could not be read")

    def test_trello_refusing_a_call_that_it_in_fact_did_is_not_reported_as_not_done(self):
        request, fingerprint = self.approved()
        real = fake_trello.FakeTrello.post

        def post(fake, path, params=None, body=None):
            status, headers, answer = real(fake, path, params, body)
            return (400, {}, {}) if path == "/checklists" else (status, headers, answer)
        with mock.patch.object(fake_trello.FakeTrello, "post", post):
            code, text = self.confirm(request, fingerprint)
        self.assertEqual(code, 2, text)
        self.assertIn("A PERSON NEEDS TO LOOK: Trello answered 400 to step 2, the checklist. Read back afterwards, it is there. IT IS NOT KNOWN whether it will still arrive.", text)
        self.assertNotIn("so it was not done", text)
        self.assertEqual(self.go()[0], 0, "the next preview finds the checklist, so what happened is known")
        self.assertOneCardComplete()

    def test_something_taken_off_the_card_between_two_steps_stops_the_run(self):
        request, fingerprint = self.approved()
        real, seen = fake_trello.FakeTrello.get, []

        def get(fake, path, params=None):
            answer = real(fake, path, params)
            if path.endswith("/checklists"):
                seen.append(path)
                if len(seen) == 5:          # item 1 has been added and read back. A person deletes it before item 2 is added
                    list(fake.state["checklists"].values())[0]["items"].pop()
            return answer
        with mock.patch.object(fake_trello.FakeTrello, "get", get):
            code, text = self.confirm(request, fingerprint)
        self.assertEqual(code, 2, text)
        self.assertIn("just before step 4, Trello did not hold what the preview saw and this run has added: NO LONGER THERE: item 1. This step was not sent", text)
        self.assertEqual(len(self.posts()), 3)

    def test_a_refusal_before_anything_was_sent_uses_up_the_fingerprint_all_the_same(self):
        request, fingerprint = self.approved()
        real, seen = fake_trello.FakeTrello.get, []

        def get(fake, path, params=None):
            if path.startswith("/lists/"):
                seen.append(path)
                if len(seen) == 2:
                    fake.state["lists"][fake_trello.TODO]["closed"] = True
            return real(fake, path, params)
        with mock.patch.object(fake_trello.FakeTrello, "get", get):
            self.assertRefused(*self.confirm(request, fingerprint), "just before step 1: the list")
        self.change(lambda fake: fake.lists[fake_trello.TODO].update(closed=False))
        self.assertRefused(*self.confirm(request, fingerprint), "has been used (recorded as 'refused before anything was sent')")
        self.assertEqual(self.posts(), [])

    def test_the_program_failing_after_a_call_says_the_write_may_be_part_done(self):
        request, fingerprint = self.approved()
        real, count = write.save_json, []

        def save(path, data):
            count.append(path)
            if path.endswith(os.path.join("keys", KEY + ".json")) and len([p for p in count if "keys" in p]) == 3:
                raise RuntimeError("made up")
            return real(path, data)
        with mock.patch.object(write, "save_json", save):
            code, text = self.confirm(request, fingerprint)
        self.assertEqual(code, 2, text)
        self.assertIn("a call was sent, and the program then failed (RuntimeError). THE WRITE MAY BE PART DONE.", text)
        self.assertEqual(self.go()[0], 0)
        self.assertOneCardComplete()


class WhenItCannotTell(Case):
    def part_done(self, stop=3):
        self.assertEqual(self.go(extra=["--stop-after", str(stop)])[0], 2)

    def test_a_search_that_cannot_be_completed_allows_nothing(self):
        real = fake_trello.FakeTrello.get
        good = dict(real(fake_trello.FakeTrello(), "/boards/%s/cards" % fake_trello.SANDBOX, {"filter": "all"})[2][0])
        answers = {"Trello did not give the board's cards (status 500)": (500, {}, {}), "Trello did not give the board's cards (status 200)": (200, {}, {"cards": []}),
                   "Trello did not give the board's cards (status 429)": (429, {}, []), "Trello's list of the board's cards could not be read": (200, {}, [{"id": "x"}]),
                   "could not be read. Whether": (200, {}, [{k: v for k, v in good.items() if k != "desc"}]), "names one card twice": (200, {}, [good, good])}
        for stage in ("fresh", "part done"):
            for words, answer in answers.items():
                with mock.patch.object(fake_trello.FakeTrello, "get", lambda fake, path, params=None, answer=answer: answer if path.endswith("/cards") else real(fake, path, params)):
                    text = self.assertNothingOffered(self.request(), "THE SEARCH FOR THE KEY COULD NOT BE COMPLETED")
                self.assertIn(words, text)
            with mock.patch.object(fake_trello.FakeTrello, "get", lambda fake, path, params=None: (_ for _ in ()).throw(TimeoutError("made up")) if path.endswith("/cards") else real(fake, path, params)):
                self.assertNothingOffered(self.request(), "a read failed: could not reach Trello (TimeoutError). What Trello holds is not known")
            with mock.patch.object(write, "CARD_LIMIT", len(self.trello().cards)):
                self.assertNothingOffered(self.request(), "the board has %d cards or more, which is as many as are read at once, so some may be unread" % len(self.trello().cards))
            with mock.patch.object(write, "CARD_LIMIT", len(self.trello().cards) + 1):
                self.assertEqual(self.preview(self.request())[0], 0, "one fewer than the limit is the whole board")
            shutil.rmtree(os.path.join(self.state, "previews"))
            if stage == "fresh":
                self.part_done(1)
        self.assertEqual(len(self.posts()), 1)

    def test_only_what_is_asked_for_is_given_so_a_search_that_did_not_ask_for_archived_cards_would_miss_one(self):
        self.part_done(1)
        self.edit(lambda fake, card, card_id: card.update(closed=True))
        fake = self.trello()
        self.assertEqual([row for row in fake.get("/boards/%s/cards" % fake_trello.SANDBOX, {})[2] if LINE in row.get("desc", "")], [], "without filter=all the made-up Trello leaves the archived card out")
        self.assertNothingOffered(self.request(), "IT DISAGREES WITH THE REQUEST: the card is archived")

    def test_two_cards_with_the_key(self):
        self.part_done(1)
        self.change(lambda fake: fake.cards.update({fake.new_id("c"): dict(copy.deepcopy(fake.cards[fake.with_key(KEY)[0]]), shortLink="fakeC777")}))
        first, second = [card_id for card_id, _ in self.ours()]
        text = self.assertNothingOffered(self.request(), "2 CARDS CARRY THE KEY made-up-write-1: card id %s, %s. Which of them is this write's cannot be told, so nothing is added to either." % (first, second))
        self.assertEqual(len(self.posts()), 1)

    def test_a_card_that_mentions_the_key_and_not_as_the_key_line(self):
        self.part_done(1)
        (card_id, _), = self.ours()
        for spoiled in (LINE + " (old)", "Key was " + KEY, LINE.upper(), "> " + LINE):
            self.change(lambda fake: fake.cards[card_id].update(desc=spoiled))
            self.assertNothingOffered(self.request(), "A CARD MENTIONS THE KEY made-up-write-1 IN ITS DESCRIPTION, AND NOT AS THE KEY LINE: card id %s." % card_id)
        shutil.rmtree(os.path.join(self.state, "keys"))
        self.assertNothingOffered(self.request(), "A CARD MENTIONS THE KEY", )
        self.assertEqual(len(self.posts()), 1, "with this computer's note lost too, the card that only mentions the key still stops a second card")

    def test_this_computer_remembers_a_card_and_none_on_the_board_carries_the_key(self):
        cases = {"deleted": (lambda fake, card, card_id: fake.cards.pop(card_id), "Trello answers 404 for that card: it has been deleted, or this token may no longer see it"),
                 "moved to another board": (lambda fake, card, card_id: card.update(idBoard=fake_trello.TEAM, idList=fake_trello.TEAM_LIST), "That card is now on another board (board id %s)" % fake_trello.TEAM),
                 "its key line edited out": (lambda fake, card, card_id: card.update(desc="The description, rewritten."), "That card is on the board, and ITS KEY LINE IS GONE from its description: it was edited out")}
        for what, (how, words) in cases.items():
            self.fresh()
            self.part_done(2)
            card_id = self.ours()[0][0]
            self.edit(how)
            text = self.assertNothingOffered(self.request(), "THIS COMPUTER'S NOTE SAYS THE CARD OF THE KEY made-up-write-1 WAS CREATED, as card id %s, AND NO CARD ON THE BOARD CARRIES THE KEY." % card_id)
            self.assertIn(words, text, what)
            self.assertIn("No card is created and nothing is added.", text)
            self.assertEqual(len(self.posts()), 2, what)

    def test_a_finished_card_given_a_second_key_line_is_not_taken_for_the_second_keys_write(self):
        self.assertEqual(self.go()[0], 0)
        self.edit(lambda fake, card, card_id: card.update(desc=card["desc"] + "\ngtq-write-key: made-up-write-7"))
        text = self.assertNothingOffered(self.request(key="made-up-write-7", name="seven"), "IT DISAGREES WITH THE REQUEST: the card's description has a key line for ANOTHER key as well")
        self.assertNotIn("NOTHING TO DO", text)

    def test_keys_that_begin_alike_do_not_stand_in_each_others_way(self):
        self.assertEqual(self.go(extra=["--stop-after", "2"])[0], 2)
        ten = self.request(key="made-up-write-10", title="Another made-up card", name="ten")
        code, out, fingerprint = self.preview(ten)
        self.assertEqual(code, 0, out)
        self.assertIn("NO CARD CARRIES THE KEY.", out)
        self.assertEqual(self.confirm(ten, fingerprint)[0], 0)
        code, text = self.go()
        self.assertEqual(code, 0, "the write of made-up-write-1 is resumed though a card carries made-up-write-10: " + text)
        self.assertTrue(self.complete())
        self.assertEqual(len(self.trello().with_key("made-up-write-10")), 1)

    def test_a_key_begun_on_one_board_is_not_used_on_another(self):
        allow = os.path.join(self.folder, "both.json")
        with open(allow, "w", encoding="utf-8") as f:
            json.dump({"sandbox_boards": [fake_trello.SANDBOX, fake_trello.TEAM]}, f)
        for how in ("killed", "timeout"):
            self.fresh()
            self.tell(fail_posts=[[1, how]])
            request = self.request(labels=[])
            code, out, fingerprint = self.preview(request, allowlist=allow)
            self.assertEqual(self.confirm(request, fingerprint, allowlist=allow)[0], 2)
            elsewhere = self.request(labels=[], list=fake_trello.TEAM_LIST, name="elsewhere")
            later = write.now_utc() + datetime.timedelta(days=1)
            with mock.patch.object(write, "now_utc", lambda: later):
                code, out, fingerprint = self.preview(elsewhere, allowlist=allow)
            self.assertCannotTell(code, out, "THIS COMPUTER'S NOTE SAYS A WRITE WITH THE KEY made-up-write-1 WAS BEGUN ON ANOTHER BOARD (board id %s), and this request names a list on board id %s." % (fake_trello.SANDBOX, fake_trello.TEAM))
            self.assertEqual(len(self.posts()), 1, how)
            self.assertEqual([card["idBoard"] for card in self.trello().cards.values() if LINE in card["desc"]], [fake_trello.SANDBOX] if how == "killed" else [])

    def test_the_note_and_the_board_name_different_cards(self):
        self.part_done(1)
        (card_id, _), = self.ours()
        path = os.path.join(self.state, "keys", KEY + ".json")
        with open(path, encoding="utf-8") as f:
            note = json.load(f)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(dict(note, card_id="80c000000000000000000444"), f)
        self.assertNothingOffered(self.request(), "THIS COMPUTER'S NOTE SAYS THE CARD OF THE KEY made-up-write-1 IS card id 80c000000000000000000444, AND THE CARD ON THE BOARD THAT CARRIES THE KEY IS card id %s." % card_id)

    def test_a_note_that_cannot_be_read_stops_the_run(self):
        os.makedirs(os.path.join(self.state, "keys"))
        for content in ("not json", "{}", json.dumps({"key": "another-key-1", "board_id": None, "card_id": None, "calls": []}), json.dumps({"key": KEY, "board_id": None, "card_id": "x", "calls": []}),
                        json.dumps({"key": KEY, "board_id": "x", "card_id": None, "calls": []}), json.dumps({"key": KEY, "card_id": None, "calls": []}),
                        json.dumps({"key": KEY, "board_id": None, "card_id": None, "calls": [{"step": "the card", "sent_at": "yesterday", "came_back": "no answer"}]}),
                        json.dumps({"key": KEY, "board_id": None, "card_id": None, "calls": ["x"]})):
            with open(os.path.join(self.state, "keys", KEY + ".json"), "w", encoding="utf-8") as f:
                f.write(content)
            self.assertNothingOffered(self.request(), "this computer's note of the key made-up-write-1 (keys/made-up-write-1.json in the state folder) is there and cannot be read. It may record a card that was created.")

    def test_a_card_that_disagrees_with_the_request_is_found_and_not_repaired(self):
        def checklist_of(fake, card_id):
            return [c for c in fake.checklists.values() if c["idCard"] == card_id][0]
        cases = {"the card's title is not the request's": lambda fake, card, card_id: card.update(name="Renamed by a person"),
                 "the card is in another list (list id %s) than the request names" % fake_trello.DOING: lambda fake, card, card_id: card.update(idList=fake_trello.DOING),
                 "the card is archived": lambda fake, card, card_id: card.update(closed=True),
                 "the card has 1 checklist the request does not have;": lambda fake, card, card_id: fake.checklists.update({fake.new_id("b"): {"idCard": card_id, "name": "Another list", "pos": 9, "items": []}}),
                 "the card has 1 checklist the request does not have, one of them with the request's name in other capitals or spacing": lambda fake, card, card_id: fake.checklists.update(
                     {fake.new_id("b"): {"idCard": card_id, "name": "done  WHEN", "pos": 9, "items": []}}),
                 "the card has the checklist \"Done when\" 2 times": lambda fake, card, card_id: fake.checklists.update({fake.new_id("b"): {"idCard": card_id, "name": CHECKLIST, "pos": 9, "items": []}}),
                 "the checklist has 1 item the request does not have;": lambda fake, card, card_id: checklist_of(fake, card_id)["items"].append({"id": fake.new_id("f"), "name": "Added by a person", "state": "incomplete", "pos": 9}),
                 "the checklist has 1 item the request does not have, 1 of them an item of the request in other capitals or spacing": lambda fake, card, card_id: checklist_of(fake, card_id)["items"].append(
                     {"id": fake.new_id("f"), "name": "second CHECK", "state": "incomplete", "pos": 9}),
                 "item 1 is on the checklist 2 times": lambda fake, card, card_id: checklist_of(fake, card_id)["items"].append({"id": fake.new_id("f"), "name": "First check", "state": "incomplete", "pos": 9}),
                 "the card has 1 label the request does not have (label id %s)" % RED: lambda fake, card, card_id: card["idLabels"].append(RED),
                 "the card's description has a key line for ANOTHER key as well: one card is one write's": lambda fake, card, card_id: card.update(desc="gtq-write-key: another-write-7\n" + card["desc"])}
        for words, how in cases.items():
            self.fresh()
            self.part_done(3)
            card_id = self.ours()[0][0]
            self.edit(how)
            text = self.assertNothingOffered(self.request(), "THE CARD WITH THE KEY made-up-write-1 IS FOUND (card id %s, short link fakeC901) AND IT DISAGREES WITH THE REQUEST: " % card_id)
            self.assertIn(words.rstrip(";"), text)
            if words.endswith(";"):
                self.assertNotIn("in other capitals or spacing", text)
            self.assertIn("This workflow does not repair a card: a person may have changed it on purpose. Nothing is added.", text)
            self.assertEqual(len(self.posts()), 3, words)

    def test_what_is_on_the_card_and_not_in_the_request_is_shown_and_not_saved(self):
        self.part_done(3)
        self.edit(lambda fake, card, card_id: card.update(name="Renamed by a person"))
        log = os.path.join(self.folder, "log.txt")
        code, text, _ = self.preview(self.request(), extra=["--log", log])
        self.assertIn("  The card's title now: Renamed by a person", text)
        with open(log, encoding="utf-8") as f:
            saved = f.read()
        self.assertNotIn("Renamed by a person", saved)
        self.assertIn("CANNOT TELL: THE CARD WITH THE KEY", saved)
        self.assertIn("[shown on screen and not saved: ", saved)

    def test_a_request_corrected_after_an_interruption_finds_the_card_and_stops(self):
        self.part_done(3)
        changed = self.request(checklist={"name": CHECKLIST, "items": ["First check, corrected", "Second check"]})
        text = self.assertNothingOffered(changed, "IT DISAGREES WITH THE REQUEST: the checklist has 1 item the request does not have")
        self.assertEqual(self.held()[0], 1, "the key is the request's own, so a corrected request still finds its card, and no second card is made")
        self.assertNothingOffered(self.request(title="Another title"), "the card's title is not the request's")
        self.assertEqual(len(self.posts()), 3)


class AChangeAfterThePreview(Case):
    def test_a_card_that_appears_with_the_key_after_the_preview_stops_the_create(self):
        request, fingerprint = self.approved()
        self.change(lambda fake: fake.cards.update({fake.new_id("c"): {"name": TITLE, "desc": LINE, "idList": fake_trello.TODO, "idBoard": fake_trello.SANDBOX, "closed": False, "idLabels": [], "shortLink": "fakeC555"}}))
        self.assertRefused(*self.confirm(request, fingerprint), "THE PREVIEW FOUND NO CARD WITH THE KEY, AND ONE IS THERE NOW, so no card is created")
        self.assertEqual(self.posts(), [])

    def test_a_step_done_by_someone_else_after_the_preview_stops_the_run(self):
        self.assertEqual(self.go(extra=["--stop-after", "1"])[0], 2)
        request, fingerprint = self.approved()
        self.change(lambda fake: fake.checklists.update({fake.new_id("b"): {"idCard": fake.with_key(KEY)[0], "name": CHECKLIST, "pos": 9, "items": []}}))
        self.assertRefused(*self.confirm(request, fingerprint), "THE CARD HAS CHANGED SINCE THE PREVIEW: a step that was missing is there now, or something on the card was edited")
        self.assertEqual(len(self.posts()), 1)

    def at_the_last_look(self, change, after_reads, of="/cards"):
        """Runs a confirmation in which something changes in the made-up Trello just after the run has made its
        `after_reads`-th read of the board's cards (or of the card's checklists)."""
        request, fingerprint = self.approved()
        real, seen = fake_trello.FakeTrello.get, []

        def get(fake, path, params=None):
            answer = real(fake, path, params)
            if path.endswith(of):
                seen.append(path)
                if len(seen) == after_reads:
                    change(fake)
            return answer
        with mock.patch.object(fake_trello.FakeTrello, "get", get):
            return self.confirm(request, fingerprint)

    def test_a_card_with_the_key_appearing_while_the_confirmation_makes_its_checks_is_seen_before_the_create(self):
        code, text = self.at_the_last_look(lambda fake: fake.state["cards"].update(
            {"80c000000000000000000555": {"name": TITLE, "desc": LINE, "idList": fake_trello.TODO, "idBoard": fake_trello.SANDBOX, "closed": False, "idLabels": [], "shortLink": "fakeC555"}}), 1)
        self.assertRefused(code, text, "just before step 1, Trello did not hold what the preview saw and this run has added: THERE NOW, and not put there by this run: the card. Nothing was sent")
        self.assertEqual(self.posts(), [])

    def test_the_list_moved_to_another_board_while_the_confirmation_makes_its_checks_is_seen_before_the_create(self):
        request, fingerprint = self.approved()
        real, seen = fake_trello.FakeTrello.get, []

        def get(fake, path, params=None):
            if path.startswith("/lists/"):
                seen.append(path)
                if len(seen) == 2:          # the confirmation has checked the board; this is the look just before the create
                    fake.state["lists"][fake_trello.TODO]["idBoard"] = fake_trello.PUBLIC
            return real(fake, path, params)
        with mock.patch.object(fake_trello.FakeTrello, "get", get):
            code, text = self.confirm(request, fingerprint)
        self.assertRefused(code, text, "just before step 1: the list %s is no longer an open list of the board that was checked (it is on board id %s). Nothing was sent" % (fake_trello.TODO, fake_trello.PUBLIC))
        self.assertEqual(self.posts(), [], "no card went to a board that was never checked")

    def test_a_run_whose_claim_is_taken_while_it_is_paused_sends_nothing_more(self):
        request, fingerprint = self.approved()
        real = fake_trello.FakeTrello.post

        def post(fake, path, params=None, body=None):
            answer = real(fake, path, params, body)
            if path == "/checklists":           # the run is paused here, long enough for its claim to be taken by another run
                with open(os.path.join(self.state, "claims", KEY), "w", encoding="ascii") as f:
                    f.write("%s|another-run" % write.stamp(write.now_utc()))
            return answer
        with mock.patch.object(fake_trello.FakeTrello, "post", post):
            code, text = self.confirm(request, fingerprint)
        self.assertEqual(code, 2, text)
        self.assertIn("just before step 3, this run's claim on the key had been taken by another run, so it sends nothing more. This step was not sent", text)
        self.assertEqual(len(self.posts()), 2)
        self.assertTrue(os.path.exists(os.path.join(self.state, "claims", KEY)), "the other run's claim is not removed by this one")

    def test_a_run_that_is_working_keeps_its_claim_fresh(self):
        request, fingerprint = self.approved()
        real, stamps = fake_trello.FakeTrello.post, []

        def post(fake, path, params=None, body=None):
            with open(os.path.join(self.state, "claims", KEY), encoding="ascii") as f:
                stamps.append(f.read().split("|")[0])
            return real(fake, path, params, body)
        clock = [write.now_utc()]

        def tick():
            clock[0] += datetime.timedelta(minutes=3)
            return clock[0]
        with mock.patch.object(fake_trello.FakeTrello, "post", post), mock.patch.object(write, "now_utc", tick):
            code, text = self.confirm(request, fingerprint, extra=["--pretend-minutes-later", "0"])
        self.assertEqual(len(set(stamps)), 6, "before each of the six calls the claim's time had been brought up to that moment: %s" % stamps)

    def test_two_cards_with_the_key_appearing_just_before_the_create_stop_it(self):
        def two(fake):
            for number in ("555", "556"):
                fake.state["cards"]["80c000000000000000000" + number] = {"name": TITLE, "desc": LINE, "idList": fake_trello.TODO, "idBoard": fake_trello.SANDBOX, "closed": False, "idLabels": [], "shortLink": "fakeC" + number}
        code, text = self.at_the_last_look(two, 1)
        self.assertRefused(code, text, "just before step 1: 2 cards carry the key made-up-write-1: card id 80c000000000000000000555, 80c000000000000000000556. Nothing was sent")
        self.assertEqual(self.posts(), [])

    def test_something_added_to_the_card_between_two_steps_stops_the_run_part_way(self):
        def add(fake):
            card_id = fake.with_key(KEY)[0]
            checklist = [c for c in fake.state["checklists"].values() if c["idCard"] == card_id][0]
            checklist["items"].append({"id": fake.new_id("f"), "name": "Second check", "state": "incomplete", "pos": 9})
        code, text = self.at_the_last_look(add, 5, of="/checklists")       # after step 3 was read back, before step 4's own look
        self.assertEqual(code, 2, text)
        self.assertIn("A PERSON NEEDS TO LOOK: ", text)
        self.assertIn("THERE NOW, and not put there by this run: item 2. This step was not sent", text)
        self.assertEqual(self.held()[1], [(CHECKLIST, ITEMS)], "the item someone else added is the only one: this run did not add a second")
        self.assertEqual(len(self.posts()), 3)
        self.assertIn("Status: stopped part way: 3 of this run's 6 steps done", text)

    def test_the_card_changed_between_two_steps_stops_the_run(self):
        changes = {"its title is edited": (lambda fake: fake.state["cards"][fake.with_key(KEY)[0]].update(name="Renamed"), "now disagrees with the request: the card's title is not the request's"),
                   "it is archived": (lambda fake: fake.state["cards"][fake.with_key(KEY)[0]].update(closed=True), "now disagrees with the request: the card is archived"),
                   "its key line is edited out": (lambda fake: fake.state["cards"][fake.with_key(KEY)[0]].update(desc="Rewritten"), "is no longer on the board with its key line"),
                   "it is deleted": (lambda fake: fake.state["cards"].pop(fake.with_key(KEY)[0]), "is no longer on the board with its key line (status 404)"),
                   "a second card takes the key": (lambda fake: fake.state["cards"].update({"80c000000000000000000555": dict(fake.state["cards"][fake.with_key(KEY)[0]], shortLink="fakeC555")}),
                                                   "the key made-up-write-1 is no longer carried by this write's card alone")}
        for what, (change, words) in changes.items():
            self.fresh()
            code, text = self.at_the_last_look(change, 1, of="/checklists")       # after the card was created and read back, before step 2's own look
            self.assertEqual(code, 2, what + text)
            self.assertIn("A PERSON NEEDS TO LOOK: ", text)
            self.assertIn(words, text, what)
            self.assertIn("This step was not sent", text, what)
            self.assertEqual(len(self.posts()), 1, what)


class AManualEditOfTheCard(Case):
    def test_the_description_edited_around_the_key_line_still_finds_the_card_and_is_left_as_it_is(self):
        self.assertEqual(self.go(extra=["--stop-after", "1"])[0], 2)
        for edited in ("A person wrote this above the key.\n\n" + LINE, "Rewritten entirely.\r\n\r\n   " + LINE + "   \r\n\r\nAnd a note below the key line.", LINE):
            self.edit(lambda fake, card, card_id: card.update(desc=edited))
            code, out, fingerprint = self.preview(self.request(name="e%d" % len(edited)))
            self.assertEqual(code, 0, out)
            self.assertIn("ONE CARD CARRIES THE KEY", out)
            self.assertIn("  THE CARD'S DESCRIPTION HAS BEEN EDITED since it was created. The key line is still a line of its own, so the card is found. The description is left as it is.", out)
            self.assertNotIn("person wrote this", out, "what the person wrote is not shown or saved by the tool")
        code, text = self.confirm(self.request(name="e%d" % len(LINE)), fingerprint)
        self.assertEqual(code, 0, text)
        self.assertTrue(self.complete())
        self.assertEqual(self.ours()[0][1]["desc"], LINE, "the description is as the person left it")
        self.assertEqual(sum(1 for post in self.posts() if post["path"] == "/cards"), 1)

    def test_an_item_ticked_by_a_person_counts_as_there_and_stays_ticked(self):
        self.assertEqual(self.go(extra=["--stop-after", "3"])[0], 2)
        self.change(lambda fake: [c for c in fake.checklists.values()][0]["items"][0].update(state="complete"))
        code, out, fingerprint = self.preview(self.request())
        self.assertEqual(code, 0, out)
        self.assertIn("  ITEM 1 HAS BEEN TICKED by someone. It counts as there, and is left ticked.", out)
        self.assertEqual(len(re.findall(r"^ +[0-9]+\. ALREADY THERE", out, re.M)), 3)
        self.assertEqual(self.confirm(self.request(), fingerprint)[0], 0)
        self.assertTrue(self.complete())
        self.assertEqual([i["state"] for i in list(self.trello().checklists.values())[0]["items"]], ["complete", "incomplete"])

    def test_the_key_line_edited_out_is_not_found_and_with_the_note_lost_too_a_second_card_would_be_made(self):
        self.assertEqual(self.go(extra=["--stop-after", "1"])[0], 2)
        self.edit(lambda fake, card, card_id: card.update(desc="The key line is gone."))
        self.assertNothingOffered(self.request(), "ITS KEY LINE IS GONE from its description: it was edited out")
        shutil.rmtree(os.path.join(self.state, "keys"))
        code, out, fingerprint = self.preview(self.request())
        self.assertEqual(code, 0, out)
        self.assertIn("NO CARD CARRIES THE KEY.", out, "this is the stated limit: with the key gone from the card AND from this computer, nothing connects the card to the write")


class RefusedAtThePreview(Case):
    def assertNoPreview(self, request, words, allowlist=ALLOWLIST):
        code, text, fingerprint = self.preview(request, allowlist=allowlist)
        self.assertRefused(code, text, words)
        self.assertIsNone(fingerprint)
        self.assertEqual(self.posts(), [])
        return text

    def test_a_board_that_is_not_on_the_allowlist_a_public_board_and_a_closed_one(self):
        self.assertNoPreview(self.request(list=fake_trello.TEAM_LIST), "the list %s is on the board %s, which is not on the sandbox allowlist (fake-allowlist.json)." % (fake_trello.TEAM_LIST, fake_trello.TEAM))
        self.assertNoPreview(self.request(list=fake_trello.PUBLIC_LIST), "THE BOARD IS PUBLIC. Anyone on the internet can read a card on it.")
        empty = os.path.join(self.folder, "empty.json")
        with open(empty, "w", encoding="utf-8") as f:
            json.dump({"sandbox_boards": []}, f)
        self.assertNoPreview(self.request(), "is not on the sandbox allowlist (empty.json)", allowlist=empty)
        self.assertNoPreview(self.request(list="80a000000000000000000099"), "Trello answered 404 for the list 80a000000000000000000099.")
        self.change(lambda fake: fake.lists[fake_trello.TODO].update(closed=True))
        self.assertNoPreview(self.request(), "the list %s is archived. Nothing is written there" % fake_trello.TODO)
        self.change(lambda fake: (fake.lists[fake_trello.TODO].update(closed=False), fake.boards[fake_trello.SANDBOX].update(closed=True)))
        self.assertNoPreview(self.request(), "is on a closed board. Nothing is written there")
        self.change(lambda fake: fake.boards[fake_trello.SANDBOX].update(closed=False, permissionLevel="anything"))
        self.assertNoPreview(self.request(), "Trello did not give the list's board with its visibility")

    def test_a_token_or_a_member_that_may_not_write(self):
        self.tell(read_only=True)
        self.assertNoPreview(self.request(), "this token may not write to this board.")
        self.tell(read_only=False, observer=True)
        text = self.assertNoPreview(self.request(), "the token's member is an observer of the board, and only an ordinary member or an admin may write with this workflow")
        self.assertNotIn("may not write to this board", text)
        self.tell(observer=False, expires="2020-01-01T00:00:00.000Z")
        self.assertNoPreview(self.request(), "this token expired at 2020-01-01T00:00:00.000Z")
        self.tell(expires="2027-01-01T00:00:00.000Z")
        real = fake_trello.FakeTrello.get
        with mock.patch.object(fake_trello.FakeTrello, "get", lambda fake, path, params=None: (200, {}, [row for row in real(fake, path, params)[2] if row["idMember"] != ME]) if path.endswith("/memberships") else real(fake, path, params)):
            self.assertNoPreview(self.request(), "the token's member is not an active member of the board")

    def test_a_label_must_be_on_the_board_already_and_once(self):
        self.assertNoPreview(self.request(labels=["purple"]), "the board has no label of the colour \"purple\", and exactly one is needed. This workflow attaches a label that is already on the board, and never creates one")
        self.assertNoPreview(self.request(labels=["green", "blue"]), "the board has 2 labels of the colour \"blue\", and exactly one is needed.")
        code, out, _ = self.preview(self.request(labels=[]))
        self.assertEqual(code, 0, out)
        self.assertIn("    labels       | none", out)
        self.assertIn("THE CHANGE, exactly: 4 calls to Trello", out)
        for labels in (["Green"], ["green", "green"], "green", [5], ["a", "b", "c", "d", "e", "f"], ["not a colour!"]):
            self.assertNoPreview(self.request(labels=labels), "'labels' is a list of up to 5 colours")

    def test_text_that_looks_like_a_secret_is_refused_before_trello_is_asked(self):
        made_up = "pass" + "word: made-up-" + "not-real-1"
        places = {"the title": {"title": made_up}, "the description": {"description": "Sign in.\n" + made_up}, "the checklist's name": {"checklist": {"name": made_up, "items": ITEMS}},
                  "item 2": {"checklist": {"name": CHECKLIST, "items": ["First check", made_up]}}}
        for where, changed in places.items():
            with mock.patch.object(fake_trello.FakeTrello, "get", side_effect=AssertionError("Trello was asked")):
                text = self.assertNoPreview(self.request(**changed), "THE REQUEST HOLDS SOMETHING THAT LOOKS LIKE A SECRET: a key, password or token written after a colon or an equals sign, in %s." % where)
            self.assertNotIn("not-real-1", text)

    def test_the_request_must_be_what_a_request_is(self):
        good = {"key": KEY, "list": fake_trello.TODO, "title": TITLE, "description": "", "checklist": {"name": CHECKLIST, "items": list(ITEMS)}, "labels": []}
        bad = {"exactly 'key', 'list', 'title', 'description', 'checklist' and 'labels'": [dict(good, extra=1), {k: v for k, v in good.items() if k != "labels"}, [good], "x"],
               "'list' is the id of the list": [dict(good, list="To do"), dict(good, list=5)],
               "'title' is the card's title": [dict(good, title=""), dict(good, title=" x"), dict(good, title="a\nb"), dict(good, title="x" * 201), dict(good, title="a​b"), dict(good, title=5)],
               "'description' is the card's description": [dict(good, description=None), dict(good, description="x" * 2001), dict(good, description="a \nb"), dict(good, description="a​b")],
               "'checklist' has exactly 'name' and 'items'": [dict(good, checklist="Done when"), dict(good, checklist={"name": CHECKLIST}), dict(good, checklist={"name": "", "items": ITEMS})],
               "the checklist's 'items' are 1 to 10 texts": [dict(good, checklist={"name": CHECKLIST, "items": []}), dict(good, checklist={"name": CHECKLIST, "items": ["x"] * 11}), dict(good, checklist={"name": CHECKLIST, "items": [" x"]})],
               "two of the checklist's items are the same text": [dict(good, checklist={"name": CHECKLIST, "items": ["Same", "same "[:4].upper()]}), dict(good, checklist={"name": CHECKLIST, "items": ["A  b", "a b"]})]}
        path = os.path.join(self.folder, "request.json")
        for words, requests in bad.items():
            for data in requests:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(data, f)
                with mock.patch.object(fake_trello.FakeTrello, "get", side_effect=AssertionError("Trello was asked")):
                    self.assertRefused(*self.preview(path)[:2], words)
        for content, words in (("{not json", "the request is not JSON that can be read"), ('{"key": "aaaaaa", "key": "bbbbbb"}', "the file gives the name \"key\" twice in one place")):
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            self.assertRefused(*self.preview(path)[:2], words)
        self.assertRefused(*self.preview(os.path.join(self.folder, "missing.json"))[:2], "there is no request at the path given")
        odd = os.path.join(self.folder, "a request.json")
        shutil.copy(path, odd)
        self.assertRefused(*self.preview(odd)[:2], "a request is a file whose name is letters, digits and dashes, ending in .json")


class TheConfirmation(Case):
    def test_the_approved_run_does_every_step_once_in_order_and_reads_the_card_back(self):
        request, fingerprint = self.approved()
        result = os.path.join(self.folder, "result.md")
        code, text = self.confirm(request, fingerprint, by="A. Tester", extra=["--result", result])
        self.assertEqual(code, 0, text)
        self.assertIn("CONFIRMATION for preview %s, given by: A. Tester (the name given with the confirmation)." % fingerprint, text)
        self.assertLess(text.index("Checked in this run, before writing."), text.index("Step 1 DONE"))
        card_id = self.ours()[0][0]
        fake = self.trello()
        checklist_id, checklist = list(fake.checklists.items())[0]
        self.assertEqual(fake.posts, [{"path": "/cards", "body": {"idList": fake_trello.TODO, "name": TITLE, "desc": DESCRIPTION + "\n\n" + LINE, "pos": "bottom"}},
                                      {"path": "/checklists", "body": {"idCard": card_id, "name": CHECKLIST, "pos": "bottom"}},
                                      {"path": "/checklists/%s/checkItems" % checklist_id, "body": {"name": "First check", "pos": "bottom"}},
                                      {"path": "/checklists/%s/checkItems" % checklist_id, "body": {"name": "Second check", "pos": "bottom"}},
                                      {"path": "/cards/%s/idLabels" % card_id, "body": {"value": GREEN}}, {"path": "/cards/%s/idLabels" % card_id, "body": {"value": YELLOW}}])
        self.assertTrue(self.complete())
        for words in ("  the key made-up-write-1 is carried by exactly one card of the board, card id %s: yes" % card_id, "  its title is the request's, it is in the list named, and it is not archived: yes",
                      "  its description is exactly what was previewed, ending in the key line: yes", "  it has one checklist, \"Done when\", with exactly the 2 items asked for, each once: yes",
                      "  its labels are exactly the 2 asked for: yes", "ALL DONE: the write of the key made-up-write-1 is complete, as one card, card id %s. 6 steps were done by this run." % card_id):
            self.assertIn(words, text)
        with open(result, encoding="utf-8") as f:
            record = f.read()
        items = [i["id"] for i in checklist["items"]]
        for words in ("# Result record: one card written in several steps to Trello\n", "- Key: made-up-write-1", "- Board id: 80b000000000000000000001, on the sandbox allowlist", "- List id: 80a000000000000000000001",
                      "- Card id: %s (short link fakeC901)" % card_id, "- Status: complete", "  - 1. the card: card id %s. Done by this run at 20" % card_id, "  - 2. the checklist: checklist id %s. Done by this run at 20" % checklist_id,
                      "  - 3. item 1: item id %s. Done by this run" % items[0], "  - 4. item 2: item id %s. Done by this run" % items[1], "  - 5. the label green: label id %s. Done by this run" % GREEN,
                      "- Confirmed by: A. Tester, at 20", "- Preview: fingerprint %s, made 20" % fingerprint, "- Read back from Trello after the last call: as asked: one card with the key, and every step there once"):
            self.assertIn(words, record)
        self.assertNotIn(ME, record)
        self.assertNotIn("Made-up sandbox board", record)

    def test_a_resumed_runs_record_says_which_steps_were_there_before_it(self):
        self.assertEqual(self.go(extra=["--stop-after", "2"])[0], 2)
        request, fingerprint = self.approved()
        result = os.path.join(self.folder, "result.md")
        self.assertEqual(self.confirm(request, fingerprint, extra=["--result", result])[0], 0)
        with open(result, encoding="utf-8") as f:
            record = f.read()
        card_id = self.ours()[0][0]
        self.assertIn("  - 1. the card: card id %s. There before this run" % card_id, record)
        self.assertIn(". There before this run\n  - 3. item 1: item id ", record)
        self.assertEqual(record.count("Done by this run at"), 4)

    def test_a_stopped_runs_record_is_saved_and_says_where_it_stopped(self):
        request, fingerprint = self.approved()
        result = os.path.join(self.folder, "result.md")
        self.assertEqual(self.confirm(request, fingerprint, extra=["--result", result, "--stop-after", "1"])[0], 2)
        with open(result, encoding="utf-8") as f:
            record = f.read()
        self.assertIn("- Status: stopped part way: 1 of this run's 6 steps done", record)
        self.assertIn("  - 2. the checklist: no id. Not done", record)
        self.assertIn("- Read back from Trello after the last call: not read back as a whole by this run", record)
        self.assertIn("- To go on after a stop: preview again with the same request.", record)

    def test_it_is_refused_when_missing_wrong_altered_old_or_used(self):
        request, fingerprint = self.approved()
        result = os.path.join(self.folder, "result.md")
        for by, given, words in ((None, fingerprint, "no confirmation was given. A confirmation gives the name of the person confirming"), ("the participant", None, "no confirmation was given. A confirmation names the fingerprint"),
                                 ("the participant", "", "no confirmation was given."), ("the participant", "xyz", "a fingerprint is 12 characters"), ("the participant", "0" * 12, "there is no preview with the fingerprint 000000000000"),
                                 ("a@b.example", fingerprint, "the confirming person's name must be short plain text"), ("x" * 61, fingerprint, "the confirming person's name must be short plain text")):
            self.assertRefused(*self.confirm(request, given, by=by, extra=["--result", result]), words)
        code, text = self.confirm(request, fingerprint, extra=["--pretend-minutes-later", "16"])
        self.assertRefused(code, text, "this preview is too old. It was made 16 minutes ago and the limit is 15.")
        self.assertIn("TEST CLOCK: pretending it is 16 minutes later than it is.", text)
        path = os.path.join(self.state, "previews", fingerprint + ".json")
        with open(path, encoding="utf-8") as f:
            saved = json.load(f)
        for what, change in (("title", lambda s: s["proposal"].update(title="Another")), ("time", lambda s: s.update(made_at="2099-01-01 00:00:00 UTC")), ("plan", lambda s: s["proposal"]["plan"][0].update(state="there"))):
            altered = copy.deepcopy(saved)
            change(altered)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(altered, f)
            self.assertRefused(*self.confirm(request, fingerprint), "has been altered since it was made")
        with open(path, "w", encoding="utf-8") as f:
            f.write("{")
        self.assertRefused(*self.confirm(request, fingerprint), "cannot be read, so it cannot be confirmed")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(saved, f)
        self.assertEqual(self.posts(), [])
        self.assertFalse(os.path.exists(result))
        self.assertEqual(self.confirm(request, fingerprint, extra=["--pretend-minutes-later", "15"])[0], 0, "at the limit, and not over it")
        self.assertRefused(*self.confirm(request, fingerprint), "has been used (recorded as 'written'). A fingerprint is used once.")
        self.assertEqual(len(self.posts()), 6)

    def test_a_request_that_differs_from_the_preview_is_refused(self):
        request, fingerprint = self.approved()
        changed = os.path.join(self.folder, "changed")
        os.makedirs(changed)
        with open(request, encoding="utf-8") as f:
            data = json.load(f)
        for what, change in (("title", {"title": "Changed"}), ("an item", {"checklist": {"name": CHECKLIST, "items": ["First check", "Third check"]}}), ("a label", {"labels": ["green"]}), ("the list", {"list": fake_trello.DOING})):
            with open(os.path.join(changed, "request.json"), "w", encoding="utf-8") as f:
                json.dump(dict(data, **change), f)
            self.assertRefused(*self.confirm(os.path.join(changed, "request.json"), fingerprint), "the change is not the one that was previewed: the request is not the file the preview showed")
        with open(os.path.join(changed, "request.json"), "w", encoding="utf-8") as f:
            json.dump(dict(data, key="another-key-1"), f)
        self.assertRefused(*self.confirm(os.path.join(changed, "request.json"), fingerprint), "was made for another request or another key")
        other = self.request(name="other")
        self.assertRefused(*self.confirm(other, fingerprint), "was made for another request or another key")
        self.assertEqual(self.posts(), [])

    def test_the_allowlist_is_checked_again_at_the_confirmation(self):
        request, fingerprint = self.approved()
        empty = os.path.join(self.folder, "empty.json")
        with open(empty, "w", encoding="utf-8") as f:
            json.dump({"sandbox_boards": []}, f)
        self.assertRefused(*self.confirm(request, fingerprint, allowlist=empty), "is not on the sandbox allowlist (empty.json)")
        other = os.path.join(self.folder, "other.json")
        with open(other, "w", encoding="utf-8") as f:
            json.dump({"sandbox_boards": [fake_trello.SANDBOX]}, f)
        self.assertRefused(*self.confirm(request, fingerprint, allowlist=other), "the allowlist file is not the one the preview used")
        self.assertEqual(self.posts(), [])

    def test_what_the_token_may_do_changing_after_the_preview_stops_the_confirmation(self):
        request, fingerprint = self.approved()
        self.tell(read_only=True)
        self.assertRefused(*self.confirm(request, fingerprint), "this token may not write to this board")
        self.tell(read_only=False)
        self.change(lambda fake: fake.boards[fake_trello.SANDBOX].update(permissionLevel="org"))
        self.assertRefused(*self.confirm(request, fingerprint), "the token, what its member may do on the board, or the board's visibility is not what the preview showed")
        self.assertEqual(self.posts(), [])

    def test_one_run_at_a_time_may_confirm_a_key(self):
        request, fingerprint = self.approved()
        os.makedirs(os.path.join(self.state, "claims"))
        with open(os.path.join(self.state, "claims", KEY), "w", encoding="ascii") as f:
            f.write("%s|someone-else" % write.stamp(write.now_utc()))
        self.assertRefused(*self.confirm(request, fingerprint), "another run is confirming this request at this moment")
        self.assertEqual(self.posts(), [])
        os.remove(os.path.join(self.state, "claims", KEY))
        self.assertEqual(self.confirm(request, fingerprint)[0], 0)
        self.assertFalse(os.path.exists(os.path.join(self.state, "claims", KEY)), "the claim is given back")


class RunningItAgain(Case):
    def test_a_complete_write_run_again_has_nothing_to_do_and_no_fingerprint(self):
        self.assertEqual(self.go()[0], 0)
        before = copy.deepcopy(self.trello().state)
        code, text, fingerprint = self.preview(self.request())
        self.assertEqual(code, 0, text)
        self.assertTrue(text.startswith("NOTHING TO DO. Nothing has been written.\n"))
        card_id = self.ours()[0][0]
        self.assertIn("EVERY STEP IS ALREADY THERE. The write of the key made-up-write-1 is complete, as card id %s. Nothing is sent." % card_id, text)
        self.assertEqual(len(re.findall(r"^ +[0-9]+\. ALREADY THERE", text, re.M)), 6)
        self.assertIn("No fingerprint is issued, because there is nothing to confirm, and nothing was sent.", text)
        self.assertIsNone(fingerprint)
        self.assertEqual({k: v for k, v in self.trello().state.items() if k not in READS}, {k: v for k, v in before.items() if k not in READS})
        shutil.rmtree(os.path.join(self.state, "keys"))
        self.assertTrue(self.preview(self.request())[1].startswith("NOTHING TO DO."), "with this computer's note lost, the key on the card still says the write is complete")

    def test_an_older_preview_confirmed_after_the_write_was_completed_is_refused(self):
        real = write.now_utc
        with mock.patch.object(write, "now_utc", lambda: real() - datetime.timedelta(seconds=2)):
            request, first = self.approved()
        code, out, second = self.preview(request)
        self.assertNotEqual(first, second)
        self.assertEqual(self.confirm(request, first)[0], 0)
        self.assertRefused(*self.confirm(request, second), "THE PREVIEW FOUND NO CARD WITH THE KEY, AND ONE IS THERE NOW, so no card is created")
        self.assertRefused(*self.confirm(request, first), "has been used")
        self.assertEqual(len(self.posts()), 6)
        self.assertTrue(self.complete())

    def test_the_made_up_trello_itself_does_not_refuse_a_second_card_checklist_or_item(self):
        fake = fake_trello.FakeTrello()
        for _ in range(2):
            status, _, card = fake.post("/cards", None, {"idList": fake_trello.TODO, "name": TITLE, "desc": LINE, "pos": "bottom"})
            self.assertEqual(status, 200)
        self.assertEqual(len(fake.with_key(KEY)), 2, "only the workflow stands in the way of a second card")
        for _ in range(2):
            status, _, checklist = fake.post("/checklists", None, {"idCard": card["id"], "name": CHECKLIST, "pos": "bottom"})
            self.assertEqual(fake.post("/checklists/%s/checkItems" % checklist["id"], None, {"name": "Same", "pos": "bottom"})[0], 200)
            self.assertEqual(fake.post("/checklists/%s/checkItems" % checklist["id"], None, {"name": "Same", "pos": "bottom"})[0], 200)
        self.assertEqual(fake.post("/cards/%s/idLabels" % card["id"], None, {"value": GREEN})[0], 200)
        self.assertEqual(fake.post("/cards/%s/idLabels" % card["id"], None, {"value": GREEN})[0], 400, "a label already on the card is the one thing it refuses")


class WhereFilesMayBeSaved(Case):
    def test_a_place_that_is_not_the_tools_to_write_is_refused_before_trello_is_asked(self):
        request = self.request()
        theirs = os.path.join(self.folder, "notes.txt")
        with open(theirs, "w", encoding="utf-8") as f:
            f.write("PREVIEW of my own notes\n")
        places = {theirs: "a file is already there, and it does not begin as this tool's own file of that kind begins", os.path.join(self.state, "previews.txt"): "it is inside the state folder",
                  request: "its name does not end in .txt", os.path.join(SKILL, "log.txt"): "it is inside the tool's own folder", os.path.join(self.folder, "no", "log.txt"): "its folder is not there"}
        for place, why in places.items():
            with mock.patch.object(fake_trello.FakeTrello, "get", side_effect=AssertionError("Trello was asked")):
                code, text, _ = self.preview(request, extra=["--log", place])
            self.assertRefused(code, text, "--log names a place this tool will not write: %s. Nothing was asked of Trello" % why)
        approved, fingerprint = self.approved(name="ok")
        self.assertRefused(*self.confirm(approved, fingerprint, extra=["--result", os.path.join(self.folder, "result.txt")]), "--result names a place this tool will not write: its name does not end in .md")
        self.assertEqual(self.posts(), [])
        log = os.path.join(self.folder, "log.txt")
        for turn in range(2):
            self.assertEqual(self.preview(self.request(name="turn-%d" % turn), extra=["--log", log])[0], 0, "the tool's own log may be written again")
        self.assertEqual(os.stat(log).st_mode & 0o777, 0o600)
        self.assertEqual(self.go(extra=["--stop-after", "1"])[0], 2)
        self.edit(lambda fake, card, card_id: card.update(closed=True))
        self.assertEqual(self.preview(self.request(), extra=["--log", log])[0], 2)
        self.assertEqual(self.preview(self.request(), extra=["--log", log])[0], 2, "a log that begins CANNOT TELL is the tool's own too")

    def test_a_result_record_that_cannot_be_saved_does_not_hide_what_was_done(self):
        request, fingerprint = self.approved()
        with mock.patch.object(write, "write_whole", side_effect=OSError("made up")):
            code, text = self.confirm(request, fingerprint, extra=["--result", os.path.join(self.folder, "result.md")])
        self.assertEqual(code, 0, text)
        self.assertIn("A FILE COULD NOT BE SAVED where --result said.", text)
        self.assertTrue(self.complete())


class Response:
    def __init__(self, body, status=200):
        self.status, self.headers, self._body = status, {}, json.dumps(body).encode("utf-8")

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class Opener:
    """Stands where the network would be. It answers from the made-up Trello and keeps each request."""

    def __init__(self, fake, token):
        self.fake, self.token, self.requests, self.waits = fake, token, [], []

    def open(self, request, timeout=None):
        import urllib.error
        self.requests.append(request)
        self.waits.append(timeout)
        url = urllib.parse.urlparse(request.full_url)
        path = url.path[len("/1"):]
        path = fake_trello.TOKEN_PATH if path == "/tokens/" + self.token else path
        if request.get_method() == "POST":
            status, _, body = self.fake.post(path, None, json.loads(request.data.decode("utf-8")))
        else:
            status, _, body = self.fake.get(path, dict(urllib.parse.parse_qsl(url.query)))
        if status >= 400:
            raise urllib.error.HTTPError(request.full_url, status, "made up", {}, io.BytesIO(json.dumps(body).encode("utf-8")))
        return Response(body, status)


class ARealConnectionOverTheMadeUpTrello(Case):
    ENV = {"TRELLO_API_KEY": MADE_UP_KEY, "TRELLO_API_TOKEN": MADE_UP}

    def setUp(self):
        Case.setUp(self)
        self.fake = fake_trello.FakeTrello()
        self.opener, self.handlers = Opener(self.fake, MADE_UP), []

    def live(self, *argv, env=None, terminal=True):
        def build(*handlers):
            self.handlers.append(handlers)
            return self.opener
        with mock.patch.dict(os.environ, env if env is not None else self.ENV, clear=env is not None), mock.patch.object(write.urllib.request, "build_opener", build), \
                mock.patch.object(write, "person_present", return_value=terminal):
            return self.main(argv[0], "--source", "live", "--state", self.state, *argv[1:])

    def approved_live(self):
        request = self.request()
        code, text = self.live("preview", "--request", request, "--allowlist", ALLOWLIST)
        self.assertEqual(code, 0, text)
        return request, re.search(r"^Fingerprint of this preview: ([0-9a-f]{12})$", text, re.M).group(1), text

    def test_the_key_and_token_go_in_a_header_and_never_in_an_address_except_the_tokens_own_which_is_not_shown(self):
        request, fingerprint, text = self.approved_live()
        self.assertEqual(set(r.get_method() for r in self.opener.requests), {"GET"})
        for sent in self.opener.requests:
            self.assertTrue(sent.full_url.startswith("https://api.trello.com/1/"))
            self.assertNotIn(MADE_UP_KEY, sent.full_url)
            self.assertEqual(sent.get_header("Authorization"), 'OAuth oauth_consumer_key="%s", oauth_token="%s"' % (MADE_UP_KEY, MADE_UP))
            if "/tokens/" not in sent.full_url:
                self.assertNotIn(MADE_UP, sent.full_url)
        self.assertNotIn(MADE_UP, text)
        self.assertNotIn(MADE_UP_KEY, text)
        self.assertIn("GET /tokens/[the token]", text)
        self.assertIn("The output above was searched for the API key and the token: neither found.", text)
        self.assertEqual(set(self.opener.waits), {30})
        self.assertEqual(self.handlers[-1], (write.NoRedirect,))
        asked = [(urllib.parse.urlparse(r.full_url).path[2:], dict(urllib.parse.parse_qsl(urllib.parse.urlparse(r.full_url).query))) for r in self.opener.requests[:7]]
        self.assertEqual(asked, [("/members/me", {"fields": "id"}), ("/lists/%s" % fake_trello.TODO, {"fields": "name,closed,idBoard"}), ("/boards/%s" % fake_trello.SANDBOX, {"fields": "name,closed,prefs"}),
                                 ("/boards/%s/memberships" % fake_trello.SANDBOX, {"filter": "all"}), ("/tokens/" + MADE_UP, {"fields": "permissions,dateExpires,idMember"}),
                                 ("/boards/%s/labels" % fake_trello.SANDBOX, {"fields": "name,color", "limit": "1000"}),
                                 ("/boards/%s/cards" % fake_trello.SANDBOX, {"filter": "all", "fields": "name,desc,idList,idBoard,closed,idLabels,shortLink", "limit": "1000"})])

    def test_a_live_confirm_sends_the_six_calls_as_json_and_needs_a_terminal(self):
        request, fingerprint, _ = self.approved_live()
        del self.opener.requests[:]
        code, text = self.live("confirm", "--request", request, "--allowlist", ALLOWLIST, "--fingerprint", fingerprint, "--confirmed-by", "the participant", terminal=False)
        self.assertRefused(code, text, "a real write is confirmed by a person at a terminal, and this run was not started from one")
        self.assertEqual(self.opener.requests, [])
        self.assertFalse(write.person_present(io.StringIO()))
        log, result = os.path.join(self.folder, "log.txt"), os.path.join(self.folder, "result.md")
        code, text = self.live("confirm", "--request", request, "--allowlist", ALLOWLIST, "--fingerprint", fingerprint, "--confirmed-by", "the participant", "--log", log, "--result", result)
        self.assertEqual(code, 0, text)
        posts = [r for r in self.opener.requests if r.get_method() != "GET"]
        self.assertEqual(len(posts), 6)
        self.assertTrue(all(urllib.parse.urlparse(r.full_url).query == "" and r.get_header("Content-type") == "application/json" for r in posts))
        self.assertEqual(json.loads(posts[0].data.decode("utf-8")), {"idList": fake_trello.TODO, "name": TITLE, "desc": DESCRIPTION + "\n\n" + LINE, "pos": "bottom"})
        self.assertEqual(self.fake.with_key(KEY).__len__(), 1)
        with open(log, encoding="utf-8") as f:
            saved = f.read()
        with open(result, encoding="utf-8") as f:
            saved += f.read()
        for secret in (MADE_UP, MADE_UP_KEY, ME):
            self.assertNotIn(secret, saved)

    def test_the_live_connection_will_post_nothing_but_the_four_calls(self):
        with mock.patch.dict(os.environ, self.ENV):
            conn, secrets = write.make_live(True, self.opener)
            reader, _ = write.make_live(False, self.opener)
        self.assertIsNone(reader._post)
        self.assertEqual(sorted(secrets), sorted([MADE_UP_KEY, MADE_UP]))
        card, checklist = fake_trello.tid("c", 1), fake_trello.tid("b", 1)
        bad = [("/cards", {"key": "x"}, {"idList": fake_trello.TODO, "name": "x", "desc": "x", "pos": "bottom"}), ("/cards", None, {"idList": fake_trello.TODO, "name": "x", "desc": "x"}),
               ("/cards", None, {"idList": fake_trello.TODO, "name": "x", "desc": "x", "pos": "top"}), ("/cards", None, {"idList": fake_trello.TODO, "name": "x", "desc": "x", "pos": "bottom", "idMembers": ME}),
               ("/cards/%s" % card, None, {"name": "x"}), ("/cards/%s/idLabels" % card, None, {"value": GREEN, "more": "x"}), ("/cards/%s/idMembers" % card, None, {"value": ME}),
               ("/checklists/%s" % checklist, None, {"name": "x", "pos": "bottom"}), ("/checklists/%s/checkItems" % checklist, None, {"name": "x", "pos": "bottom", "checked": "true"}),
               ("/checklists", None, {"idCard": card, "name": "", "pos": "bottom"}), ("/labels", None, {"name": "x", "color": "green", "idBoard": fake_trello.SANDBOX}), ("/cards", None, "x"),
               ("/cards/%s/actions/comments" % card, None, {"text": "x"}), ("/boards", None, {"name": "x"})]
        for where, params, body in bad:
            with self.assertRaises(write.Refused, msg=str((where, body))):
                conn._post(where, params, body)
        self.assertEqual(self.opener.requests, [])
        self.assertFalse(hasattr(conn, "put") or hasattr(conn, "delete"))
        for kind, path, body in (("card", "/checklists", {"idCard": card, "name": "x", "pos": "bottom"}), ("label", "/cards/%s/idLabels" % card, {"value": ""}), ("delete", "/cards/%s" % card, {})):
            with self.assertRaises(write.Refused):
                conn.post(kind, path, body)

    def test_a_credential_in_the_output_stops_the_output_and_says_if_a_write_was_sent(self):
        request, fingerprint, _ = self.approved_live()
        result = os.path.join(self.folder, "result.md")
        code, text = self.live("confirm", "--request", request, "--allowlist", ALLOWLIST, "--fingerprint", fingerprint, "--confirmed-by", MADE_UP_KEY, "--result", result)
        self.assertEqual(code, 2, text)
        self.assertIn("STOPPED: a credential was found in the output", text)
        self.assertIn("A WRITE WAS SENT TO TRELLO in this run.", text)
        self.assertNotIn(MADE_UP_KEY, text)
        self.assertFalse(os.path.exists(result))

    def test_missing_variables_and_rejected_credentials(self):
        for missing in ("TRELLO_API_KEY", "TRELLO_API_TOKEN"):
            code, text = self.live("preview", "--request", self.request(), "--allowlist", ALLOWLIST, env={k: v for k, v in self.ENV.items() if k != missing})
            self.assertRefused(code, text, "the environment variable %s is not set" % missing)
        self.assertEqual(self.opener.requests, [])
        with mock.patch.object(fake_trello.FakeTrello, "get", return_value=(401, {}, {"message": "made-up.person@example.invalid"})):
            code, text = self.live("preview", "--request", self.request(), "--allowlist", ALLOWLIST)
        self.assertRefused(code, text, "Trello rejected the key or the token (401)")
        self.assertNotIn("made-up.person", text)


class TheMadeUpTrello(Case):
    def test_it_gives_only_what_is_asked_for(self):
        fake = fake_trello.FakeTrello()
        self.assertEqual(set(fake.get("/members/me", {"fields": "id"})[2]), {"id"})
        self.assertEqual(set(fake.get("/lists/%s" % fake_trello.TODO, {"fields": "name"})[2]), {"id", "name"})
        self.assertEqual(len(fake.get("/boards/%s/cards" % fake_trello.SANDBOX, {})[2]), 1, "archived cards only with filter=all")
        self.assertEqual(len(fake.get("/boards/%s/cards" % fake_trello.SANDBOX, {"filter": "all"})[2]), 2)
        self.assertEqual(len(fake.get("/boards/%s/cards" % fake_trello.SANDBOX, {"filter": "all", "limit": "1"})[2]), 1)
        self.assertEqual(set(fake.get("/boards/%s/cards" % fake_trello.SANDBOX, {"filter": "all", "fields": "desc"})[2][0]), {"id", "desc"})
        self.assertEqual(len(fake.get("/boards/%s/memberships" % fake_trello.SANDBOX, {})[2]), 1)
        self.assertEqual(len(fake.get("/boards/%s/memberships" % fake_trello.SANDBOX, {"filter": "all"})[2]), 2)
        status, _, card = fake.post("/cards", None, {"idList": fake_trello.TODO, "name": "x", "desc": "", "pos": "bottom"})
        _, _, checklist = fake.post("/checklists", None, {"idCard": card["id"], "name": "x", "pos": "bottom"})
        fake.post("/checklists/%s/checkItems" % checklist["id"], None, {"name": "i", "pos": "bottom"})
        self.assertNotIn("checkItems", fake.get("/cards/%s/checklists" % card["id"], {})[2][0])
        self.assertEqual(set(fake.get("/cards/%s/checklists" % card["id"], {"checkItems": "all", "checkItem_fields": "name"})[2][0]["checkItems"][0]), {"id", "name"})
        self.assertEqual(fake.get("/cards/80c000000000000000000999", {})[0], 404)

    def test_the_fixtures_are_what_they_say(self):
        with open(os.path.join(SKILL, "fixtures", "plain-write.json"), encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual((data["key"], data["list"], data["title"]), (KEY, fake_trello.TODO, TITLE))
        self.assertEqual(self.preview(os.path.join(SKILL, "fixtures", "plain-write.json"))[0], 0)
        with open(ALLOWLIST, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["sandbox_boards"], [fake_trello.SANDBOX, fake_trello.PUBLIC])


if __name__ == "__main__":
    unittest.main()
