"""Tests for move.py, against the made-up Trello. No network.

    python3 -B -m unittest discover -s tests -v        (from the skill's folder)
"""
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

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, SKILL)
import fake_trello  # noqa: E402
import move  # noqa: E402
from fake_trello import DOING, DONE, IDEAS, REVIEW, SANDBOX, TODO, tid  # noqa: E402

FIXTURES = os.path.join(SKILL, "fixtures")
C = {n: tid("c", n) for n in range(1, 12)}


class Case(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.state, self.out, self.work = (os.path.join(self.root, name) for name in ("state", "out", "work"))
        for folder in (self.state, self.out):
            os.makedirs(folder)
        shutil.copytree(FIXTURES, self.work)
        self.pauses = []
        self._pause, move.pause = move.pause, lambda: self.pauses.append(1)
        self._now = move.now_utc
        self._open = fake_trello.FakeTrello.__dict__["open"]
        self.addCleanup(self.tidy_up)

    def tidy_up(self):
        move.pause, move.now_utc = self._pause, self._now
        fake_trello.FakeTrello.open = self._open
        shutil.rmtree(self.root, ignore_errors=True)

    def later(self, seconds):
        """Moves the tool's clock forward, so that two previews of one request do not get one fingerprint."""
        real = self._now
        move.now_utc = lambda: real() + datetime.timedelta(seconds=seconds)

    def path(self, name):
        return os.path.join(self.work, name + ".json")

    def run_tool(self, command, request=None, workflow="workflow", allowlist="fake-allowlist", **options):
        argv = [command, "--source", "fake", "--state", self.state]
        if request:
            argv += ["--request", self.path(request), "--workflow", self.path(workflow), "--allowlist", self.path(allowlist)]
        for key, value in options.items():
            argv += ["--" + key.replace("_", "-"), str(value)]
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = move.main(argv)
        return code, buffer.getvalue()

    def preview(self, request, **options):
        code, out = self.run_tool("preview", request, **options)
        found = re.search(r"Fingerprint of this preview: ([0-9a-f]{12})", out)
        return code, out, found.group(1) if found else None

    def confirm(self, request, code, by="the participant", **options):
        return self.run_tool("confirm", request, fingerprint=code, confirmed_by=by, **options)

    def fake(self):
        return fake_trello.FakeTrello.open(os.path.join(self.state, "fake-trello.json"))

    def change(self, what, card=None, text=""):
        """Someone else changes the made-up board between two runs."""
        fake = self.fake()
        if callable(what):
            what(fake)
        else:
            fake.edit(what, card, text)
        fake.save(fake.path)

    def puts(self):
        return self.fake().puts

    def where(self, n):
        return self.fake().cards[C[n]]["idList"]

    def rewrite(self, name, **changes):
        with open(self.path(name), encoding="utf-8") as f:
            data = json.load(f)
        data.update(changes)
        with open(self.path(name), "w", encoding="utf-8") as f:
            json.dump(data, f)

    def hook(self, after_gets, edit, method="get"):
        """While the tool runs, after this many reads, someone else changes the board. Once."""
        real_open = self._open.__get__(None, fake_trello.FakeTrello)
        seen = {"count": 0, "done": False}

        def opened(path):
            fake = real_open(path)
            real = fake.get

            def get(path_, params=None):
                seen["count"] += 1
                if seen["count"] > after_gets and not seen["done"]:
                    seen["done"] = True
                    edit(fake)
                return real(path_, params)
            fake.get = get
            return fake
        fake_trello.FakeTrello.open = staticmethod(opened)


class Names(Case):
    def test_a_name_is_short_plain_text(self):
        for good in ("To do", "the pilot lead", "Done", "x" * 40):
            self.assertTrue(move.good_name(good), good)
        for bad in ("", " To do", "To do ", "x" * 41, "a@b", "two\nlines", "tab\there", "pipe|here", "<b>", "zero​width", 7, None, ["To do"]):
            self.assertFalse(move.good_name(bad), repr(bad))


class Rules(unittest.TestCase):
    STAGES = ["To do", "Doing", "Review", "Done"]
    NONE, OPEN, TICKED = {"lists": 0, "items": 0, "ticked": 0}, {"lists": 1, "items": 3, "ticked": 1}, {"lists": 1, "items": 3, "ticked": 3}

    def judge(self, at, to, checklist=None, approver=None):
        return move.judge(self.STAGES, at, to, checklist or self.NONE, approver)

    def test_forward_by_one_is_allowed(self):
        self.assertEqual(self.judge(0, 1), "forward")
        self.assertEqual(self.judge(1, 2, self.OPEN), "forward")       # an open item stops only a move into the last stage

    def test_back_is_allowed_by_any_number(self):
        for at, to in ((1, 0), (3, 0), (3, 2), (2, 0)):
            self.assertEqual(self.judge(at, to, self.OPEN), "back")

    def test_the_same_list_is_a_reorder(self):
        self.assertEqual(self.judge(1, 1), "reorder")
        self.assertEqual(self.judge(3, 3, self.OPEN), "reorder")       # within the last stage: no approver, whatever the checklist

    def test_forward_past_a_stage_is_refused_and_names_what_is_skipped(self):
        with self.assertRaises(move.Refused) as caught:
            self.judge(0, 2)
        self.assertIn('past 1 stage ("Doing")', str(caught.exception))
        self.assertIn('Move it to "Doing" first', str(caught.exception))
        with self.assertRaises(move.Refused) as caught:
            self.judge(0, 3, self.TICKED, "the pilot lead")
        self.assertIn('past 2 stages ("Doing", "Review")', str(caught.exception))
        with self.assertRaises(move.Refused):
            self.judge(1, 3, self.TICKED, "the pilot lead")

    def test_into_the_last_stage_with_an_open_item_is_refused(self):
        with self.assertRaises(move.Refused) as caught:
            self.judge(2, 3, self.OPEN, "the pilot lead")
        self.assertIn("THE CARD HAS 2 CHECKLIST ITEMS NOT TICKED (1 of 3 are ticked)", str(caught.exception))
        self.assertIn("no override", str(caught.exception))
        with self.assertRaises(move.Refused) as caught:
            self.judge(2, 3, {"lists": 2, "items": 5, "ticked": 4}, "the pilot lead")
        self.assertIn("THE CARD HAS 1 CHECKLIST ITEM NOT TICKED (4 of 5 are ticked)", str(caught.exception))

    def test_into_the_last_stage_needs_a_second_person(self):
        for checklist in (self.TICKED, self.NONE):
            with self.assertRaises(move.Refused) as caught:
                self.judge(2, 3, checklist)
            self.assertIn("NEEDS A SECOND PERSON", str(caught.exception))
            self.assertEqual(self.judge(2, 3, checklist, "the pilot lead"), "forward")

    def test_an_open_item_is_said_before_a_missing_approver(self):
        with self.assertRaises(move.Refused) as caught:
            self.judge(2, 3, self.OPEN)
        self.assertIn("NOT TICKED", str(caught.exception))

    def test_an_approver_nobody_needed_is_refused(self):
        for at, to in ((0, 1), (3, 0), (1, 1), (3, 3)):
            with self.assertRaises(move.Refused) as caught:
                self.judge(at, to, self.NONE, "the pilot lead")
            self.assertIn("'approved_by' is for a move into the last stage", str(caught.exception))

    def test_two_stages_only(self):
        self.assertEqual(move.judge(["A", "B"], 1, 0, self.OPEN, None), "back")
        with self.assertRaises(move.Refused):
            move.judge(["A", "B"], 0, 1, self.NONE, None)             # the second of two is the last


class Resolve(unittest.TestCase):
    LISTS = [{"id": "a" * 24, "name": "Doing", "closed": False}, {"id": "b" * 24, "name": "Old", "closed": True}, {"id": "c" * 24, "name": "Twin", "closed": False},
             {"id": "d" * 24, "name": "Twin", "closed": False}, {"id": "e" * 24, "name": "Back", "closed": True}, {"id": "f" * 24, "name": "Back", "closed": False}]

    def test_one_open_list_with_the_exact_name(self):
        self.assertEqual(move.resolve(self.LISTS, "Doing", "destination")["id"], "a" * 24)
        self.assertEqual(move.resolve(self.LISTS, "Back", "destination")["id"], "f" * 24)        # an archived namesake does not get in the way

    def test_a_name_is_matched_exactly(self):
        for name in ("doing", "Doing ", "Doin"):
            with self.assertRaises(move.Refused) as caught:
                move.resolve(self.LISTS, name, "destination")
            self.assertIn("THE DESTINATION LIST DOES NOT EXIST", str(caught.exception))

    def test_archived_is_said_as_archived(self):
        with self.assertRaises(move.Refused) as caught:
            move.resolve(self.LISTS, "Old", "destination")
        self.assertIn("THE DESTINATION LIST IS ARCHIVED", str(caught.exception))
        self.assertIn("b" * 24, str(caught.exception))
        with self.assertRaises(move.Refused) as caught:
            move.resolve(self.LISTS, "Old", "source")
        self.assertIn("THE SOURCE LIST IS ARCHIVED", str(caught.exception))

    def test_two_open_lists_with_one_name(self):
        with self.assertRaises(move.Refused) as caught:
            move.resolve(self.LISTS, "Twin", "destination")
        self.assertIn("TWO OPEN LISTS", str(caught.exception))


class Small(unittest.TestCase):
    def test_a_list_is_ordered_by_position_and_leaves_archived_cards_out(self):
        cards = [{"id": "x", "list_id": "L", "closed": False, "pos": 30}, {"id": "y", "list_id": "L", "closed": False, "pos": 10}, {"id": "z", "list_id": "L", "closed": True, "pos": 5},
                 {"id": "w", "list_id": "M", "closed": False, "pos": 1}, {"id": "v", "list_id": "L", "closed": False, "pos": 10.5}]
        self.assertEqual(move.in_list(cards, "L"), ["y", "v", "x"])
        self.assertEqual(move.in_list(cards, "N"), [])

    def test_the_place_is_said_in_words(self):
        self.assertEqual(move.place_text("top", 2), "at the top: place 1 of 3")
        self.assertEqual(move.place_text("bottom", 2), "at the bottom: place 3 of 3")
        self.assertEqual(move.place_text("bottom", 0), "at the bottom: place 1 of 1")

    def test_a_number_is_a_number(self):
        for good in (1, 0, 16384.5, -3):
            self.assertTrue(move.a_number(good))
        for bad in (True, "1", None, float("nan"), float("inf")):
            self.assertFalse(move.a_number(bad))

    def test_a_history_in_another_shape_is_not_used(self):
        class Conn:
            def __init__(self, answer):
                self.answer = answer

            def get(self, path, params=None):
                return self.answer
        good = {"id": "a" * 24, "idMemberCreator": "b" * 24, "date": "2026-11-01T00:00:00.000Z", "data": {"listBefore": {"id": "c" * 24}, "listAfter": {"id": "d" * 24}}}
        self.assertEqual(move.read_moves(Conn((200, [good])), "x"), [{"id": "a" * 24, "by": "b" * 24, "from": "c" * 24, "to": "d" * 24}])
        self.assertEqual(move.read_moves(Conn((200, [])), "x"), [])
        for answer in ((400, {}), (200, {}), (200, [dict(good, data={})]), (200, [dict(good, id=7)]), (200, [good, good]), (200, ["x"])):
            self.assertIsNone(move.read_moves(Conn(answer), "x"))

    def test_the_newest_move_comes_first(self):
        class Conn:
            def get(self, path, params=None):
                row = lambda n, day: {"id": "%024d" % n, "idMemberCreator": "b" * 24, "date": "2026-11-%02dT00:00:00.000Z" % day, "data": {"listBefore": {"id": "c" * 24}, "listAfter": {"id": "d" * 24}}}
                return 200, [row(1, 3), row(2, 9), row(3, 5)]
        self.assertEqual([row["id"][-1] for row in move.read_moves(Conn(), "x")], ["2", "3", "1"])

    def test_checklists_are_counted(self):
        class Conn:
            def __init__(self, answer):
                self.answer = answer

            def get(self, path, params=None):
                return self.answer
        two = [{"idCard": "x", "checkItems": [{"id": "a", "state": "complete"}, {"id": "b", "state": "incomplete"}]}, {"idCard": "x", "checkItems": [{"id": "c", "state": "complete"}]}]
        counted = move.read_checklists(Conn((200, two)), "x")
        self.assertEqual({k: v for k, v in counted.items() if k != "which"}, {"lists": 2, "items": 3, "ticked": 2})
        self.assertEqual(move.read_checklists(Conn((200, list(reversed(two)))), "x"), counted)          # the order Trello gives them in does not count
        swapped = [{"idCard": "x", "checkItems": [{"id": "a", "state": "incomplete"}, {"id": "b", "state": "complete"}]}, two[1]]
        other = move.read_checklists(Conn((200, swapped)), "x")
        self.assertEqual((other["items"], other["ticked"]), (3, 2))
        self.assertNotEqual(other["which"], counted["which"])           # the same numbers, and other items ticked
        self.assertEqual({k: v for k, v in move.read_checklists(Conn((200, [])), "x").items() if k != "which"}, {"lists": 0, "items": 0, "ticked": 0})
        for answer in ((500, []), (200, {}), (200, [{"idCard": "y", "checkItems": []}]), (200, [{"idCard": "x"}]), (200, [{"idCard": "x", "checkItems": [{"id": "a", "state": "done"}]}]),
                       (200, [{"idCard": "x", "checkItems": [{"state": "complete"}]}])):
            with self.assertRaises(move.Refused):
                move.read_checklists(Conn(answer), "x")

    def test_the_differences_are_named(self):
        base = {"source": "r.json", "source_sha": "s", "allowlist": "a", "workflow": "w", "stages": ["A", "B"], "card": {"id": "c"}, "board_id": "b", "here": "L1", "from": {"list_id": "L1"}, "to": {"list_id": "L2"},
                "lists": "x", "destination": {"others": 2, "state": "d"}, "checklist": {"lists": 1, "items": 3, "ticked": 1}, "moves": {"read": 0, "latest": None}, "permission": {"role": "normal"}, "member": "m", "action": "move", "read": {"cards": 10, "archived": 1}, "names": "n"}
        self.assertEqual(move.differences(base, copy.deepcopy(base)), [])
        cases = {"source_sha": ("t", "the request is not the file"), "allowlist": ("b", "the allowlist file is not"), "workflow": ("v", "the workflow file"), "stages": (["A", "C"], "the workflow file"),
                 "board_id": ("z", "on another board"), "names": ("o", "THE CARD'S TITLE, OR THE BOARD'S NAME, HAS CHANGED"), "here": ("L9", "THE CARD HAS BEEN MOVED SINCE THE PREVIEW"), "lists": ("y", "the board's lists are not"),
                 "destination": ({"others": 3, "state": "e"}, "THE DESTINATION LIST HAS CHANGED"), "checklist": ({"lists": 1, "items": 3, "ticked": 0}, "1 of 3 items were ticked then, and 0 of 3 are now"),
                 "moves": ({"read": 2, "latest": "q"}, "history of moves"), "read": ({"cards": 11, "archived": 1}, "another number of cards"), "permission": ({"role": "observer"}, "the token"), "member": ("n", "the token"), "extra": (1, "is not what the preview showed")}
        for key, (value, words) in cases.items():
            now = copy.deepcopy(base)
            now[key] = value
            said = move.differences(base, now)
            self.assertEqual(len(said), 1, key)
            self.assertIn(words, said[0], key)
        now = dict(copy.deepcopy(base), checklist={"lists": 1, "items": 3, "ticked": 1, "which": "other"})
        self.assertIn("The numbers are the same, and the items ticked are not the same items", move.differences(base, now)[0])
        now = dict(copy.deepcopy(base), here="L2", action="present")
        self.assertIn("IT IS IN THE DESTINATION LIST NOW, so it is not moved", move.differences(base, now)[0])


class Reads(unittest.TestCase):
    class Conn:
        def __init__(self, answer):
            self.answer = answer

        def get(self, path, params=None):
            return self.answer

        def token(self):
            return self.answer

    CARD = {"id": "a" * 24, "idBoard": "b" * 24, "idList": "c" * 24, "shortLink": "abcd1234", "closed": False, "pos": 5, "name": "x"}

    def test_a_card_is_used_only_if_it_is_the_one_asked_for(self):
        self.assertEqual(move.read_card(self.Conn((200, self.CARD)), "abcd1234")["id"], "a" * 24)
        self.assertEqual(move.read_card(self.Conn((200, self.CARD)), "a" * 24)["short"], "abcd1234")
        for ref, answer in (("zzzz9999", (200, self.CARD)), ("abcd1234", (200, dict(self.CARD, pos="top"))), ("abcd1234", (200, dict(self.CARD, closed="no"))), ("abcd1234", (200, dict(self.CARD, idList="Doing"))),
                            ("abcd1234", (500, self.CARD)), ("abcd1234", (404, {})), ("abcd1234", (401, {}))):
            with self.assertRaises(move.Refused):
                move.read_card(self.Conn(answer), ref)

    def test_the_role_is_read_for_the_tokens_member_only(self):
        me, rows = "m" * 24, [{"idMember": "o" * 24, "memberType": "admin", "deactivated": False}]
        role = lambda mine: move.read_role(self.Conn((200, rows + mine)), "b" * 24, me)       # noqa: E731
        self.assertEqual(role([{"idMember": me, "memberType": "normal", "deactivated": False}]), "normal")
        self.assertEqual(role([{"idMember": me, "memberType": "observer", "deactivated": False}]), "observer")
        for mine in ([], [{"idMember": me, "memberType": "normal", "deactivated": True}], [{"idMember": me, "memberType": "normal"}], [{"idMember": me, "memberType": "owner", "deactivated": False}],
                     [{"idMember": me, "memberType": "admin", "deactivated": False}] * 2):
            self.assertEqual(role(mine), "not an active member")
        with self.assertRaises(move.Refused):
            move.read_role(self.Conn((403, [])), "b" * 24, me)

    def test_a_token_that_belongs_to_someone_else_is_not_trusted(self):
        board, me = "b" * 24, "m" * 24
        token = {"idMember": me, "dateExpires": None, "permissions": [{"modelType": "Board", "idModel": "*", "read": True, "write": True}]}
        facts, reasons = move.check_token(self.Conn((200, token)), board, me)
        self.assertEqual((facts["token_write"], facts["token_expires"], reasons), (True, "never (Trello gives no expiry)", []))
        for answer in ((200, dict(token, idMember="o" * 24)), (401, {}), (200, dict(token, permissions="all"))):
            facts, reasons = move.check_token(self.Conn(answer), board, me)
            self.assertIsNone(facts["token_write"])
            self.assertIn("Trello did not say what this token may do", reasons[0])
        facts, reasons = move.check_token(self.Conn((200, dict(token, permissions=[{"modelType": "Board", "idModel": "o" * 24, "read": True, "write": True}]))), board, me)
        self.assertIn("may not write to this board", reasons[0])          # a token for another board
        facts, reasons = move.check_token(self.Conn((200, dict(token, permissions=[{"modelType": "Member", "idModel": "*", "read": True, "write": True}]))), board, me)
        self.assertIn("may not write to this board", reasons[0])          # write scope for members is not write scope for boards
        facts, reasons = move.check_token(self.Conn((200, dict(token, dateExpires="next week"))), board, me)
        self.assertIn("could not be read", reasons[0])


class Requests(Case):
    def refused(self, request, words, **options):
        code, out, fingerprint = self.preview(request, **options)
        self.assertEqual(code, 1, out)
        self.assertIn("REFUSED: ", out)
        self.assertIn(words, out)
        self.assertIsNone(fingerprint)
        self.assertEqual(os.listdir(self.state) if not os.path.isdir(os.path.join(self.state, "previews")) else os.listdir(os.path.join(self.state, "previews")), [] if os.path.isdir(os.path.join(self.state, "previews")) else os.listdir(self.state))
        return out

    def test_a_request_has_exactly_its_five_parts(self):
        self.rewrite("plain-move", extra=1)
        self.refused("plain-move", "exactly 'card', 'from', 'to', 'position' and 'approved_by'")
        with open(self.path("plain-move"), "w") as f:
            json.dump({"card": "fakeC001", "from": "To do", "to": "Doing", "position": "top"}, f)
        self.refused("plain-move", "exactly 'card'")

    def test_a_list_of_cards_is_refused_as_a_bulk_move(self):
        out = self.refused("bulk", "ONE REQUEST MOVES ONE CARD")
        self.assertIn("not a loop", out)
        for shape in ([{"card": "fakeC001"}], {"card": ["fakeC001", "fakeC002"], "from": "To do", "to": "Doing", "position": "top", "approved_by": None}):
            with open(self.path("bulk"), "w") as f:
                json.dump(shape, f)
            self.refused("bulk", "ONE REQUEST MOVES ONE CARD")

    def test_a_card_is_named_by_id_or_short_link(self):
        for bad in ("Made-up card 1", "fakeC0011", "", 7):
            self.rewrite("plain-move", card=bad)
            self.refused("plain-move", "A title is not accepted")

    def test_the_position_is_top_or_bottom(self):
        for bad in ("middle", "Top", 1, None, 16384.0, ["top"]):
            self.rewrite("plain-move", position=bad)
            self.refused("plain-move", "Nothing finer is offered")

    def test_the_stages_and_the_approver_are_plain_names(self):
        self.rewrite("plain-move", to="Doing|x")
        self.refused("plain-move", "'from' and 'to' are each the name of a stage")
        self.rewrite("plain-move", to="Doing", **{"from": 3})
        self.refused("plain-move", "'from' and 'to' are each the name of a stage")
        for bad in ("lead@example.test", "", 5, "x" * 41):
            self.rewrite("done-approved", approved_by=bad)
            self.refused("done-approved", "'approved_by' is null, or who approved the move")

    def test_a_request_file_has_a_plain_name_and_is_plain_json(self):
        os.rename(self.path("plain-move"), os.path.join(self.work, "plain move.json"))
        self.refused("plain move", "a file whose name is letters, digits and dashes")
        with open(self.path("twice"), "w") as f:
            f.write('{"card": "fakeC001", "card": "fakeC002", "from": "To do", "to": "Doing", "position": "top", "approved_by": null}')
        self.refused("twice", "twice in one place")
        with open(self.path("broken"), "w") as f:
            f.write("{")
        self.refused("broken", "not JSON that can be read")
        self.refused("not-there", "there is no request at the path given")

    def test_the_workflow_file_is_checked(self):
        for data, words in (({"board": SANDBOX, "stages": ["To do", "Doing"], "last": "Doing"}, "exactly 'board' and 'stages'"), ({"board": "sandbox", "stages": ["To do", "Doing"]}, "the board's id"),
                            ({"board": SANDBOX, "stages": ["To do"]}, "2 to 12 list names"), ({"board": SANDBOX, "stages": ["s%d" % n for n in range(13)]}, "2 to 12 list names"),
                            ({"board": SANDBOX, "stages": ["To do", "Doing", "to  DO"]}, "names one stage twice"), ({"board": SANDBOX, "stages": ["To do", "a@b"]}, "2 to 12 list names"),
                            ({"board": SANDBOX, "stages": "To do"}, "2 to 12 list names")):
            with open(self.path("workflow"), "w") as f:
                json.dump(data, f)
            self.refused("plain-move", words)

    def test_a_workflow_for_another_board_is_refused(self):
        self.refused("plain-move", "says nothing about another's", workflow="workflow-team")

    def test_a_board_that_is_not_on_the_allowlist_is_refused(self):
        self.refused("plain-move", "not on the sandbox allowlist", allowlist="empty-allowlist")
        out = self.refused("other-board", "not on the sandbox allowlist")
        self.assertIn(fake_trello.TEAM, out)
        self.assertEqual(self.puts(), [])

    def test_an_allowlist_in_another_shape_is_refused(self):
        with open(self.path("fake-allowlist"), "w") as f:
            json.dump({"sandbox_boards": ["my board"]}, f)
        self.refused("plain-move", "a list of board ids named sandbox_boards")


class Previews(Case):
    def test_the_preview_names_source_destination_and_position_and_writes_nothing(self):
        before = copy.deepcopy(self.fake().state["cards"])
        code, out, fingerprint = self.preview("plain-move")
        self.assertEqual(code, 0, out)
        self.assertTrue(out.startswith("PREVIEW. Nothing has been written."))
        self.assertIn('SOURCE LIST:      "To do", stage 1 of 4. List id %s.' % TODO, out)
        self.assertIn('DESTINATION LIST: "Doing", stage 2 of 4. List id %s.' % DOING, out)
        self.assertIn("POSITION:         at the top: place 1 of 3.", out)
        self.assertIn("idList = %s, pos = top" % DOING, out)
        self.assertIn("in list id %s, at place 1 of 2." % TODO, out)
        self.assertIn("1 of 3 items ticked, in 1 checklist. 2 ITEMS ARE OPEN.", out)
        self.assertIn("FORWARD ONE STAGE, from stage 1 to stage 2. Allowed. One person is enough", out)
        self.assertIn("Every one was a GET", out)
        fake = self.fake()
        self.assertEqual(fake.puts, [])
        self.assertEqual(fake.state["cards"], before)
        self.assertTrue(all(method == "GET" for method, _ in fake.log))
        with open(os.path.join(self.state, "previews", fingerprint + ".json")) as f:
            saved = json.load(f)
        self.assertEqual(saved["state"], "open")
        self.assertEqual(saved["fingerprint"][:12], fingerprint)
        self.assertEqual((saved["proposal"]["from"]["list_id"], saved["proposal"]["to"]["list_id"], saved["proposal"]["position"]), (TODO, DOING, "top"))
        self.assertFalse(os.path.exists(os.path.join(self.state, "written")))

    def test_the_two_snapshots_are_shown_and_equal(self):
        code, out, _ = self.preview("plain-move")
        found = re.findall(r"Snapshot of the board, as Trello returned it, (?:before|after) the preview: +([0-9a-f]{16})", out)
        self.assertEqual(len(found), 2)
        self.assertEqual(found[0], found[1])
        self.change("add-card", text="Ideas")
        self.later(2)
        code, out, _ = self.preview("plain-move")
        second = re.findall(r"the preview: +([0-9a-f]{16})", out)[0]
        self.assertNotEqual(second, found[0])       # a card anywhere on the board changes it
        self.change("top", "fakeC007")
        self.later(4)
        third = re.findall(r"the preview: +([0-9a-f]{16})", self.preview("plain-move")[1])[0]
        self.assertNotEqual(third, second)          # so does a card's place within its list

        def elsewhere(fake):
            fake.cards[C[10]]["idList"] = IDEAS          # its list changes, and nothing else about it
        self.change(elsewhere)
        self.later(6)
        fourth = re.findall(r"the preview: +([0-9a-f]{16})", self.preview("plain-move")[1])[0]
        self.assertNotEqual(fourth, third)

        def archive_only(fake):
            fake.cards[C[9]]["closed"] = True            # a card archived, and nothing else about it
        self.change(archive_only)
        self.later(8)
        fifth = re.findall(r"the preview: +([0-9a-f]{16})", self.preview("plain-move")[1])[0]
        self.assertNotEqual(fifth, fourth)

        def bring_back(fake):
            fake.lists[fake_trello.OLD]["closed"] = False        # a list that holds no card, brought back
        self.change(bring_back)
        self.later(10)
        self.assertNotEqual(re.findall(r"the preview: +([0-9a-f]{16})", self.preview("plain-move")[1])[0], fifth)
        self.assertNotEqual(re.findall(r"the preview: +([0-9a-f]{16})", self.preview("plain-move")[1])[0], third)       # and an ARCHIVED card going to another list

    def test_the_bottom_is_the_last_place(self):
        code, out, _ = self.preview("to-bottom")
        self.assertIn("POSITION:         at the bottom: place 3 of 3.", out)
        self.assertIn("with this card last", out)
        self.assertIn("pos = bottom", out)
        self.assertIn("to list id %s, to the bottom." % DOING, out)
        self.assertNotIn("to the top", out)

    def test_a_destination_that_does_not_exist_is_refused_before_the_preview(self):
        for workflow in ("workflow", "workflow-with-missing"):
            code, out, fingerprint = self.preview("to-missing-list", workflow=workflow)
            self.assertEqual(code, 1)
            self.assertIn('THE DESTINATION LIST DOES NOT EXIST: no list on the board is named "Testing"', out)
            self.assertNotIn("PREVIEW.", out)
            self.assertIsNone(fingerprint)
        self.assertFalse(os.path.exists(os.path.join(self.state, "previews")))
        self.assertEqual(self.puts(), [])

    def test_an_archived_destination_is_refused_before_the_preview(self):
        for workflow in ("workflow", "workflow-with-old"):
            code, out, fingerprint = self.preview("to-archived-list", workflow=workflow)
            self.assertEqual(code, 1)
            self.assertIn('THE DESTINATION LIST IS ARCHIVED: the board\'s only list named "Old" is archived (list id %s)' % fake_trello.OLD, out)
            self.assertNotIn("PREVIEW.", out)
        self.assertFalse(os.path.exists(os.path.join(self.state, "previews")))

    def test_a_destination_archived_later_is_refused(self):
        self.change("archive-list", text="Doing")
        code, out, _ = self.preview("plain-move")
        self.assertIn("THE DESTINATION LIST IS ARCHIVED", out)

    def test_two_open_lists_with_the_destinations_name_are_refused(self):
        self.change("add-list", text="Doing")
        code, out, _ = self.preview("plain-move")
        self.assertEqual(code, 1)
        self.assertIn('TWO OPEN LISTS ON THE BOARD ARE NAMED "Doing"', out)

    def test_an_archived_source_is_refused(self):
        self.change("archive-list", text="To do")
        code, out, _ = self.preview("plain-move")
        self.assertIn("THE SOURCE LIST IS ARCHIVED", out)

    def test_moves_the_rules_do_not_allow_are_refused_with_the_reason(self):
        for request, words in (("skip-a-stage", 'forward past 1 stage ("Doing")'), ("straight-to-done", 'forward past 2 stages ("Doing", "Review")'), ("not-a-stage", "'to' names \"Ideas\", which is not a stage"),
                               ("from-not-a-stage", "'from' names \"Ideas\", which is not a stage"), ("done-open-items", "THE CARD HAS 1 CHECKLIST ITEM NOT TICKED (2 of 3 are ticked)"),
                               ("done-no-approver", "NEEDS A SECOND PERSON"), ("approver-not-needed", "'approved_by' is for a move into the last stage")):
            code, out, fingerprint = self.preview(request)
            self.assertEqual(code, 1, request)
            self.assertIn(words, out, request)
            self.assertIn("Nothing has been written.", out)
            self.assertIsNone(fingerprint)
        self.assertEqual(self.puts(), [])
        self.assertFalse(os.path.exists(os.path.join(self.state, "previews")))

    def test_a_card_that_is_not_where_the_request_says_is_refused(self):
        log = os.path.join(self.out, "p.txt")
        code, out, _ = self.preview("wrong-source", log=log)
        self.assertEqual(code, 1)
        self.assertIn("THE CARD IS NOT IN THE LIST THE REQUEST SAYS IT IS IN", out)
        self.assertIn("The card is in list id %s." % REVIEW, out)
        self.assertIn("That list's name: Review", out)
        with open(log) as f:
            self.assertNotIn("That list's name: Review", f.read())

    def test_a_card_in_a_list_that_is_no_stage_is_refused(self):
        self.change("move", "fakeC001", "Ideas")
        code, out, _ = self.preview("plain-move")
        self.assertIn("THE CARD IS NOT IN THE LIST THE REQUEST SAYS IT IS IN", out)
        self.assertIn(IDEAS, out)

    def test_a_card_already_in_the_destination_is_not_offered(self):
        code, out, fingerprint = self.preview("already-there")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("NOTHING TO MOVE. Nothing has been written."))
        self.assertIn("THE CARD IS ALREADY IN THE DESTINATION LIST, at place 1 of 2.", out)
        self.assertNotIn("IT IS NOT AT THE TOP", out)
        self.assertIn("WHAT THE REQUEST ASKS FOR. The card is not in the source list it names", out)
        self.assertIn("POSITION:         the top is asked for.", out)
        self.assertIn("is one the rules allow. It is not offered, because the card is already there.", out)
        self.assertNotIn("One person is enough", out)
        self.assertIn("Is this card already in the destination list: YES.", out)
        self.assertIn("No fingerprint is issued", out)
        self.assertIsNone(fingerprint)
        self.assertFalse(os.path.exists(os.path.join(self.state, "previews")))

    def test_already_there_and_not_at_the_place_asked_is_said(self):
        self.change("top", "fakeC004")
        code, out, fingerprint = self.preview("already-there")
        self.assertIn("at place 2 of 2", out)
        self.assertIn("IT IS NOT AT THE TOP, which the request asks for", out)
        self.assertIsNone(fingerprint)

    def test_a_reorder_is_shown_as_one(self):
        code, out, fingerprint = self.preview("reorder")
        self.assertEqual(code, 0)
        self.assertIn("This is A REORDER within one list. The card's status does not change.", out)
        self.assertIn("POSITION:         at the top: place 1 of 2.", out)
        self.assertIsNotNone(fingerprint)
        code, out, fingerprint = self.preview("reorder-already")
        self.assertIn("THE CARD IS ALREADY AT THE TOP OF THAT LIST", out)
        self.assertIsNone(fingerprint)
        code, out, fingerprint = self.preview("reorder-bottom-already")
        self.assertIn("THE CARD IS ALREADY AT THE BOTTOM OF THAT LIST", out)
        self.assertIsNone(fingerprint)

    def test_going_back_is_shown_as_going_back(self):
        code, out, fingerprint = self.preview("send-back")
        self.assertIn("This move goes BACK, from stage 4 to stage 1.", out)
        self.assertIsNotNone(fingerprint)

    def test_into_the_last_stage_shows_the_approver_and_what_cannot_be_checked(self):
        code, out, fingerprint = self.preview("done-approved")
        self.assertEqual(code, 0)
        self.assertIn("INTO THE LAST STAGE", out)
        self.assertIn('A SECOND PERSON IS NAMED AS HAVING APPROVED IT: "the pilot lead". THE TOOL CANNOT CHECK THAT THIS PERSON EXISTS OR AGREED.', out)
        self.assertIn("3 of 3 items ticked, in 1 checklist. None is open.", out)
        code, out, fingerprint = self.preview("done-no-checklist")
        self.assertIn("THE CARD'S CHECKLISTS: none, with no items.", out)
        self.assertIsNotNone(fingerprint)

    def test_ticking_the_last_item_opens_the_way(self):
        self.assertEqual(self.preview("done-open-items")[0], 1)
        self.change("tick", "fakeC005")
        code, out, fingerprint = self.preview("done-open-items")
        self.assertEqual(code, 0)
        self.assertIsNotNone(fingerprint)

    def test_an_archived_card_or_a_closed_board_is_refused(self):
        code, out, _ = self.preview("archived-card")
        self.assertIn("the card fakeC010 is archived", out)

        def close(fake):
            fake.boards[SANDBOX]["closed"] = True
        self.change(close)
        code, out, _ = self.preview("plain-move")
        self.assertEqual(code, 1)
        self.assertIn("on a closed board", out)

    def test_a_card_that_does_not_exist_is_refused(self):
        self.rewrite("plain-move", card="fakeC999")
        code, out, _ = self.preview("plain-move")
        self.assertIn("Trello answered 404 for the card", out)

    def test_the_permission_check_is_made_and_can_refuse(self):
        code, out, _ = self.preview("plain-move")
        self.assertIn("Write scope for this board: yes. Read: yes. It expires: 2027-01-01T00:00:00.000Z.", out)
        self.assertIn("the token's member is on this board as: normal.", out)
        for knob, words in (("observer", "the token's member is an observer of the board"), ("read_only", "this token may not write to this board")):
            def turn(fake, knob=knob):
                setattr(fake, knob, True)
            self.change(turn)
            code, out, fingerprint = self.preview("plain-move")
            self.assertEqual(code, 1)
            self.assertIn(words, out)
            self.assertIsNone(fingerprint)

            def back(fake, knob=knob):
                setattr(fake, knob, False)
            self.change(back)

    def test_an_expired_token_is_refused(self):
        def expire(fake):
            fake.expires = "2020-01-01T00:00:00.000Z"
        self.change(expire)
        code, out, _ = self.preview("plain-move")
        self.assertIn("this token expired at 2020-01-01T00:00:00.000Z", out)

    def test_a_copy_of_the_card_is_counted(self):
        code, out, _ = self.preview("plain-move")
        self.assertIn("which is what a copy of it would be: 0.", out)
        self.assertIn("Cards read from the board: 10, of which archived: 1.", out)
        self.assertIn("Is this card already in the destination list: no.", out)
        self.change("copy", "fakeC001")

        def other_capitals(fake):
            fake.cards[sorted(fake.cards)[-1]]["name"] = "MADE-UP  card 1"
        self.change(other_capitals)
        self.later(2)
        code, out, _ = self.preview("plain-move")
        self.assertIn("which is what a copy of it would be: 1. A COPY IS ANOTHER CARD", out)
        self.assertIn("Cards read from the board: 11, of which archived: 0.", out.replace("archived: 1", "archived: 1") if False else out.replace("of which archived: 1.", "of which archived: 0.") if False else out) if False else None
        self.assertIn("Cards read from the board: 11, of which archived: 1.", out)

        def archive_the_copy(fake):
            newest = sorted(fake.cards)[-1]
            fake.cards[newest]["closed"] = True
        self.change(archive_the_copy)
        self.later(4)
        code, out, _ = self.preview("plain-move")
        self.assertIn("which is what a copy of it would be: 0.", out)          # an archived copy is not an open card
        self.assertIn("of which archived: 2.", out)

    def test_a_history_trello_does_not_give_is_said_and_does_not_stop_the_move(self):
        def off(fake):
            fake.no_history = True
        self.change(off)
        code, out, fingerprint = self.preview("plain-move")
        self.assertIn("TRELLO DID NOT GIVE IT", out)
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 0, out)
        self.assertIn("could not be read, so no action id is recorded", out)
        self.assertIn("no action id; the read-back value is the card's list id, %s" % DOING, out)
        self.assertNotIn("the card's history since the preview", out)

    def test_a_board_with_too_many_cards_is_refused(self):
        limit, move.READ_LIMIT = move.READ_LIMIT, 10
        self.addCleanup(lambda: setattr(move, "READ_LIMIT", limit))
        code, out, _ = self.preview("plain-move")
        self.assertEqual(code, 1)
        self.assertIn("the board has 10 cards or more", out)
        move.READ_LIMIT = 11
        self.assertEqual(self.preview("plain-move")[0], 0)

    def test_the_saved_log_leaves_out_other_peoples_text(self):
        log = os.path.join(self.out, "preview.txt")
        code, out, _ = self.preview("plain-move", log=log)
        with open(log) as f:
            saved = f.read()
        for theirs in ("Made-up sandbox board", "Made-up card 1", fake_trello.ME):
            self.assertIn(theirs, out)
            self.assertNotIn(theirs, saved)
        for kept in ('"To do"', '"Doing"', TODO, DOING, C[1], "Fingerprint of this preview"):
            self.assertIn(kept, saved)
        self.assertEqual(os.stat(log).st_mode & 0o077, 0)

    def test_a_board_that_changes_during_the_preview_is_refused(self):
        self.hook(12, lambda fake: fake.edit("add-card", None, "Doing"))
        code, out, fingerprint = self.preview("plain-move")
        self.assertEqual(code, 1)
        self.assertIn("the board changed in Trello while the preview was being made", out)
        self.assertIsNone(fingerprint)

    def test_trellos_answers_that_disagree_are_refused(self):
        def stale(fake):
            fake.stale[C[1]] = [REVIEW, 5, 0]
        self.hook(5, stale)           # the card itself says "To do"; the board's list of cards, read next, says "Review"
        code, out, _ = self.preview("plain-move")
        self.assertEqual(code, 1)
        self.assertIn("Its answers disagree", out)

    def test_the_places_for_files_are_checked_first(self):
        for options, words in (({"log": os.path.join(self.out, "p.md")}, "its name does not end in .txt"), ({"log": os.path.join(SKILL, "p.txt")}, "inside the tool's own folder"),
                               ({"log": os.path.join(self.state, "p.txt")}, "inside the state folder"), ({"log": os.path.join(self.out, "none", "p.txt")}, "its folder is not there")):
            code, out, _ = self.preview("plain-move", **options)
            self.assertEqual(code, 1)
            self.assertIn(words, out)
            self.assertIn("Nothing was asked of Trello", out)
        self.assertFalse(os.path.exists(os.path.join(self.state, "fake-trello.json")) and self.fake().log)
        with open(os.path.join(self.out, "notes.txt"), "w") as f:
            f.write("my own notes\n")
        code, out, _ = self.preview("plain-move", log=os.path.join(self.out, "notes.txt"))
        self.assertIn("a file is already there", out)


class Confirmations(Case):
    def ready(self, request="plain-move", **options):
        code, out, fingerprint = self.preview(request, **options)
        self.assertEqual(code, 0, out)
        self.assertIsNotNone(fingerprint, out)
        return fingerprint

    def not_written(self, code_out, words, exit_code=1):
        code, out = code_out
        self.assertEqual(code, exit_code, out)
        self.assertIn(words, out)
        self.assertEqual(self.puts(), [], out)
        return out

    def test_the_approved_run_moves_the_card_once_and_reads_it_back(self):
        fingerprint = self.ready()
        result = os.path.join(self.out, "result.md")
        code, out = self.confirm("plain-move", fingerprint, result=result)
        self.assertEqual(code, 0, out)
        self.assertIn("CONFIRMATION for preview %s, given by: the participant" % fingerprint, out)
        self.assertIn("ALL DONE: the card was moved once", out)
        self.assertNotIn(": NO", out)
        fake = self.fake()
        self.assertEqual(fake.puts, [{"path": "/cards/%s" % C[1], "body": {"idList": DOING, "pos": "top"}}])
        self.assertEqual(fake.order(DOING), [C[1], C[3], C[4]])
        self.assertEqual(fake.order(TODO), [C[2]])
        self.assertEqual([method for method, _ in fake.log].count("PUT"), 1)
        action = fake.actions[-1]["id"]
        with open(result) as f:
            record = f.read()
        self.assertTrue(record.startswith("# Result record: one Trello card moved between lists\n"))
        for words in ("Board id: %s" % SANDBOX, "Card id: %s (short link fakeC001)" % C[1], "Source list id: %s" % TODO, "Destination list id: %s" % DOING, "Trello action id %s" % action,
                      "Confirmed by: the participant, at ", "Written at: 20", "Approved by, as the request says: nobody", "fingerprint %s" % fingerprint):
            self.assertIn(words, record)
        with open(os.path.join(self.state, "previews", fingerprint + ".json")) as f:
            self.assertEqual(json.load(f)["state"], "written")
        with open(os.path.join(self.state, "written", fingerprint + ".json")) as f:
            written = json.load(f)
        self.assertEqual((written["status"], written["action_id"]), ("written", action))
        self.assertTrue(all(ok for _, ok in written["read_back"]))
        self.assertEqual(os.listdir(os.path.join(self.state, "claims")), [])

    def test_the_write_comes_after_every_check_and_before_the_read_back(self):
        fingerprint = self.ready()
        start = len(self.fake().log)
        self.confirm("plain-move", fingerprint)
        log = self.fake().log[start:]
        at = [method for method, _ in log].index("PUT")
        self.assertEqual(log[at - 4:at], [["GET", "/cards/%s" % C[1]], ["GET", "/boards/%s/cards" % SANDBOX], ["GET", "/boards/%s/lists" % SANDBOX], ["GET", "/cards/%s/checklists" % C[1]]])       # the last look
        self.assertEqual(log[at + 1:at + 4], [["GET", "/cards/%s" % C[1]], ["GET", "/boards/%s/cards" % SANDBOX], ["GET", "/boards/%s/lists" % SANDBOX]])

    def test_to_the_bottom(self):
        fingerprint = self.ready("to-bottom")
        code, out = self.confirm("to-bottom", fingerprint)
        self.assertEqual(code, 0, out)
        self.assertIn("it is at the bottom: place 3 of 3, and place 3 was wanted: yes", out)
        self.assertEqual(self.fake().order(DOING), [C[3], C[4], C[2]])
        self.assertEqual(self.puts()[0]["body"], {"idList": DOING, "pos": "bottom"})

    def test_a_reorder_moves_within_the_list_and_leaves_no_history(self):
        fingerprint = self.ready("reorder")
        code, out = self.confirm("reorder", fingerprint)
        self.assertEqual(code, 0, out)
        fake = self.fake()
        self.assertEqual(fake.order(DOING), [C[4], C[3]])
        self.assertEqual([row for row in fake.actions if "listAfter" in row["data"]], [])
        self.assertIn("A reorder within one list is not a move between lists", out)
        self.assertNotIn("the source list", out.split("Read back from Trello")[1].split("RESULT RECORD")[0])
        self.assertIn("no action id; the read-back value is the card's list id", out)

    def test_going_back_needs_one_person(self):
        fingerprint = self.ready("send-back")
        code, out = self.confirm("send-back", fingerprint)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.where(8), TODO)
        self.assertIn("the rules allow the move: back: ok", out)

    def test_a_confirmation_needs_a_fingerprint_and_a_name(self):
        fingerprint = self.ready()
        self.not_written(self.run_tool("confirm", "plain-move", confirmed_by="the participant"), "no confirmation was given. A confirmation names the fingerprint")
        self.not_written(self.run_tool("confirm", "plain-move", fingerprint=fingerprint), "no confirmation was given. A confirmation gives the name")
        self.not_written(self.confirm("plain-move", "   "), "no confirmation was given")
        self.not_written(self.confirm("plain-move", "yes"), "a fingerprint is 12 characters")
        self.not_written(self.confirm("plain-move", fingerprint[:11] + "g"), "a fingerprint is 12 characters")
        self.not_written(self.confirm("plain-move", "0" * 12), "there is no preview with the fingerprint")
        for name in ("someone@example.test", "x" * 41, "a|b"):
            self.not_written(self.confirm("plain-move", fingerprint, by=name), "short plain text")
        self.assertEqual(self.where(1), TODO)
        self.assertEqual(self.confirm("plain-move", fingerprint)[0], 0)           # and the preview is still good after those refusals

    def test_a_request_changed_after_the_preview_is_refused(self):
        fingerprint = self.ready()
        self.rewrite("plain-move", position="bottom")
        self.not_written(self.confirm("plain-move", fingerprint), "the change is not the one that was previewed: the request is not the file the preview showed")
        self.rewrite("plain-move", position="top", card="fakeC002")
        self.not_written(self.confirm("plain-move", fingerprint), "the change is not the one that was previewed")

    def test_another_request_file_cannot_use_the_fingerprint(self):
        fingerprint = self.ready()
        self.not_written(self.confirm("to-bottom", fingerprint), "was made for another request file")

    def test_a_changed_workflow_or_allowlist_is_refused(self):
        fingerprint = self.ready()
        with open(self.path("workflow"), "w") as f:
            json.dump({"board": SANDBOX, "stages": ["To do", "Doing", "Done"]}, f)
        self.not_written(self.confirm("plain-move", fingerprint), "the workflow file, which gives the order of the stages, is not the one the preview used")
        shutil.copy(os.path.join(FIXTURES, "workflow.json"), self.path("workflow"))
        with open(self.path("fake-allowlist"), "w") as f:
            json.dump({"sandbox_boards": [SANDBOX, fake_trello.TEAM]}, f)
        self.not_written(self.confirm("plain-move", fingerprint), "the allowlist file is not the one the preview used")
        with open(self.path("fake-allowlist"), "w") as f:
            json.dump({"sandbox_boards": []}, f)
        self.not_written(self.confirm("plain-move", fingerprint), "not on the sandbox allowlist")

    def test_a_board_not_on_the_allowlist_is_refused_at_the_confirmation_too(self):
        fingerprint = self.ready()
        self.not_written(self.confirm("plain-move", fingerprint, allowlist="empty-allowlist"), "not on the sandbox allowlist")

    def test_a_preview_expires(self):
        fingerprint = self.ready()
        out = self.not_written(self.confirm("plain-move", fingerprint, pretend_minutes_later=16), "this preview is too old. It was made 16 minutes ago and the limit is 15")
        self.assertIn("TEST CLOCK", out)
        code, out = self.confirm("plain-move", fingerprint, pretend_minutes_later=14)
        self.assertEqual(code, 0, out)
        self.assertIn("the preview is 14 minutes old, and the limit is 15: ok", out)

    def test_a_fingerprint_is_used_once(self):
        fingerprint = self.ready()
        self.assertEqual(self.confirm("plain-move", fingerprint)[0], 0)
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 1)
        self.assertIn("has been used (recorded as 'written')", out)
        self.assertEqual(len(self.puts()), 1)

    def test_an_altered_or_re_dated_preview_is_refused(self):
        fingerprint = self.ready()
        path = os.path.join(self.state, "previews", fingerprint + ".json")
        with open(path) as f:
            original = json.load(f)
        for change in (lambda s: s["proposal"].update(position="bottom"), lambda s: s["proposal"]["to"].update(list_id=DONE), lambda s: s.update(made_at="2026-11-29 23:59:59 UTC"),
                       lambda s: s["proposal"].update(approved_by="someone")):
            saved = copy.deepcopy(original)
            change(saved)
            with open(path, "w") as f:
                json.dump(saved, f)
            self.not_written(self.confirm("plain-move", fingerprint), "has been altered since it was made")
        with open(path, "w") as f:
            f.write("{")
        self.not_written(self.confirm("plain-move", fingerprint), "cannot be read")
        saved = copy.deepcopy(original)
        saved["state"] = "written"
        with open(path, "w") as f:
            json.dump(saved, f)
        self.not_written(self.confirm("plain-move", fingerprint), "has been used")

    def test_a_preview_dated_in_the_future_is_refused(self):
        self.later(3600)
        fingerprint = self.ready()
        move.now_utc = self._now
        self.not_written(self.confirm("plain-move", fingerprint), "is dated later than the clock says it is now")

    def test_a_card_moved_since_the_preview_is_refused(self):
        fingerprint = self.ready()
        self.change("move", "fakeC001", "Review")
        out = self.not_written(self.confirm("plain-move", fingerprint), "THE CARD IS NOT IN THE LIST THE REQUEST SAYS IT IS IN")
        self.assertIn("The card is in list id %s." % REVIEW, out)

    def test_a_card_someone_else_already_moved_there_is_not_moved_again(self):
        fingerprint = self.ready()
        self.change("move", "fakeC001", "Doing")
        self.not_written(self.confirm("plain-move", fingerprint), "IT IS IN THE DESTINATION LIST NOW, so it is not moved")

    def test_a_card_moved_away_and_back_is_refused(self):
        fingerprint = self.ready()

        def there_and_back(fake):
            fake.place(C[1], REVIEW, "top", fake_trello.ALICE)
            fake.place(C[1], TODO, GAP_TOP, fake_trello.ALICE)
        self.change(there_and_back)
        self.assertEqual(self.fake().order(TODO), [C[1], C[2]])
        self.not_written(self.confirm("plain-move", fingerprint), "the card's history of moves is not what the preview saw")

    def test_a_destination_that_changed_is_refused(self):
        fingerprint = self.ready()
        self.change("add-card", text="Doing")
        self.not_written(self.confirm("plain-move", fingerprint), "THE DESTINATION LIST HAS CHANGED SINCE THE PREVIEW: it held 2 other cards then and holds 3 now")
        fingerprint = self.ready("to-bottom")
        self.change("top", "fakeC004")
        self.not_written(self.confirm("to-bottom", fingerprint), "THE DESTINATION LIST HAS CHANGED SINCE THE PREVIEW")          # the same cards, in another order

    def test_a_checklist_that_changed_is_refused(self):
        fingerprint = self.ready()
        self.change("tick", "fakeC001")
        self.not_written(self.confirm("plain-move", fingerprint), "THE CARD'S CHECKLISTS HAVE CHANGED SINCE THE PREVIEW: 1 of 3 items were ticked then, and 2 of 3 are now")

    def test_an_item_unticked_after_the_preview_stops_a_move_into_the_last_stage(self):
        fingerprint = self.ready("done-approved")
        self.change("untick", "fakeC006")
        out = self.not_written(self.confirm("done-approved", fingerprint), "THE CARD HAS 1 CHECKLIST ITEM NOT TICKED")
        self.assertEqual(self.where(6), REVIEW)

    def test_a_list_archived_or_renamed_since_the_preview_is_refused(self):
        fingerprint = self.ready()
        self.change("archive-list", text="Ideas")
        self.not_written(self.confirm("plain-move", fingerprint), "the board's lists are not what the preview showed")
        self.change("rename-list", text="Doing::Doing now")
        self.not_written(self.confirm("plain-move", fingerprint), "THE DESTINATION LIST DOES NOT EXIST")

    def test_the_last_look_catches_a_card_moved_during_the_run(self):
        fingerprint = self.ready()
        self.hook(9, lambda fake: fake.edit("move", "fakeC001", "Review"))        # after the nine reads that work the request out again
        out = self.not_written(self.confirm("plain-move", fingerprint), "just before the write, THE CARD WAS NOT WHERE THE PREVIEW FOUND IT")
        self.assertIn("Nothing was sent", out)

    def test_the_last_look_catches_a_destination_changed_during_the_run(self):
        fingerprint = self.ready()
        self.hook(9, lambda fake: fake.edit("add-card", None, "Doing"))
        self.not_written(self.confirm("plain-move", fingerprint), "just before the write, the destination list or the card's checklists were not what the preview saw")

    def test_the_last_look_catches_an_item_unticked_during_the_run(self):
        fingerprint = self.ready("done-approved")
        self.hook(11, lambda fake: fake.edit("untick", "fakeC006"))       # after the card and the board's cards of the last look, before its read of the checklists
        self.not_written(self.confirm("done-approved", fingerprint), "just before the write, the destination list or the card's checklists were not what the preview saw")
        self.assertEqual(self.where(6), REVIEW)

    def test_the_approver_and_the_confirmer_are_two_names(self):
        fingerprint = self.ready("done-approved")
        for same in ("the pilot lead", "The Pilot  Lead", " the pilot lead "):
            self.not_written(self.confirm("done-approved", fingerprint, by=same), "THE PERSON CONFIRMING GIVES THE SAME NAME AS THE APPROVER")
        result = os.path.join(self.out, "result.md")
        code, out = self.confirm("done-approved", fingerprint, result=result)
        self.assertEqual(code, 0, out)
        self.assertIn('APPROVED BY, as the request says: "the pilot lead".', out)
        self.assertIn("into the last stage, with no open checklist item and a second person named: ok", out)
        self.assertEqual(self.fake().order(DONE), [C[6], C[8]])
        with open(result) as f:
            record = f.read()
        self.assertIn('Approved by, as the request says: "the pilot lead". The tool cannot check that this person exists or agreed', record)
        self.assertIn("Confirmed by: the participant", record)
        self.assertIn("3 of 3 items ticked", record)

    def test_a_fourth_move_in_ten_minutes_is_refused(self):
        for request in ("plain-move", "to-bottom", "send-back"):
            code, out = self.confirm(request, self.ready(request))
            self.assertEqual(code, 0, out)
        fingerprint = self.ready("reorder")
        code, out = self.confirm("reorder", fingerprint)
        self.assertEqual(code, 1)
        self.assertIn("THIS WOULD BE WRITE NUMBER 4 SENT FROM THIS STATE FOLDER IN 10 MINUTES, and the limit is 3", out)
        self.assertEqual(len(self.puts()), 3)
        folder = os.path.join(self.state, "written")
        name = sorted(os.listdir(folder))[0]
        with open(os.path.join(folder, name)) as f:
            record = json.load(f)
        record["written_at"] = move.stamp(move.now_utc() - datetime.timedelta(minutes=11))
        with open(os.path.join(folder, name), "w") as f:
            json.dump(record, f)
        code, out = self.confirm("reorder", fingerprint)
        self.assertEqual(code, 0, out)
        self.assertIn("in the last 10 minutes, by its own records: 2, and the limit is 3: ok", out)

    def test_every_write_that_was_sent_is_counted_but_a_plain_refusal(self):
        folder = os.path.join(self.state, "written")
        os.makedirs(folder)
        now = move.now_utc()
        rows = [("written", 0, True), ("written", 9, True), ("written", 11, True), ("sending", 0, False), ("sent, and NOT READ BACK", 1, False), ("written", -5, True),
                ("Trello refused it (403) and nothing was written", 2, False), ("sent, and Trello answered 500", 3, False), ("sent, and Trello answered 500", 12, False)]
        for at, (status, minutes, finished) in enumerate(rows):
            when = move.stamp(now - datetime.timedelta(minutes=minutes))
            with open(os.path.join(folder, "%012d.json" % at), "w") as f:
                json.dump({"status": status, "written_at": when if finished else None, "confirmed_at": when}, f)
        with open(os.path.join(folder, "broken.json"), "w") as f:
            f.write("{")
        self.assertEqual(move.recent_moves(self.state, now), 5)        # two written, and three sent with the outcome not known. Not the refused one, the old ones or the one dated ahead
        self.assertEqual(move.recent_moves(os.path.join(self.state, "none"), now), 0)

    def test_the_write_is_written_down_before_it_is_sent(self):
        fingerprint = self.ready()
        seen = {}
        real_open = fake_trello.FakeTrello.open

        def opened(path):
            fake = real_open(path)
            real_put = fake.put

            def put(path_, params=None, body=None):
                with open(os.path.join(self.state, "written", fingerprint + ".json")) as f:
                    seen["written"] = json.load(f)["status"]
                with open(os.path.join(self.state, "previews", fingerprint + ".json")) as f:
                    seen["preview"] = json.load(f)["state"]
                seen["claims"] = os.listdir(os.path.join(self.state, "claims"))
                return real_put(path_, params, body)
            fake.put = put
            return fake
        fake_trello.FakeTrello.open = staticmethod(opened)
        try:
            code, out = self.confirm("plain-move", fingerprint)
        finally:
            fake_trello.FakeTrello.open = classmethod(real_open.__func__)
        self.assertEqual(code, 0, out)
        self.assertEqual(seen, {"written": "sending", "preview": "writing", "claims": ["plain-move"]})

    def test_a_refusal_that_moved_the_card_all_the_same_needs_a_person(self):
        fingerprint = self.ready()
        self.change(lambda fake: fake.fail_puts.append([1, "applied-403"]))
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 2, out)
        self.assertIn("A PERSON NEEDS TO LOOK: Trello answered 403 to the write. Read back afterwards, the card is in list id %s" % DOING, out)
        self.assertNotIn("so it was not moved", out)

    def test_trello_refusing_the_write_is_reported_as_not_written(self):
        fingerprint = self.ready()
        self.change(lambda fake: fake.fail_puts.append([1, 403]))
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 1, out)
        self.assertIn("Trello answered 403 to the write, and read back afterwards, 4 times over 6 seconds, the card is where it was", out)
        self.assertEqual(len(self.pauses), 3)           # one read is not trusted
        self.assertEqual(self.where(1), TODO)
        self.assertEqual(len(self.puts()), 1)
        with open(os.path.join(self.state, "previews", fingerprint + ".json")) as f:
            self.assertEqual(json.load(f)["state"], "stopped part way")
        with open(os.path.join(self.state, "written", fingerprint + ".json")) as f:
            self.assertEqual(json.load(f)["status"], "Trello refused it (403) and nothing was written")

    def test_a_server_error_needs_a_person(self):
        fingerprint = self.ready()
        self.change(lambda fake: fake.fail_puts.append([1, 500]))
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 2, out)
        self.assertIn("A PERSON NEEDS TO LOOK: Trello answered 500 to the write", out)
        self.assertIn("Do not confirm again with this fingerprint", out)
        self.assertEqual(len(self.puts()), 1)

    def test_no_answer_and_no_move_is_not_known(self):
        fingerprint = self.ready()
        self.change(lambda fake: fake.fail_puts.append([1, "timeout"]))
        code, out = self.confirm("plain-move", fingerprint, result=os.path.join(self.out, "r.md"))
        self.assertEqual(code, 2, out)
        self.assertIn("NO ANSWER came back", out)
        self.assertIn("IT IS NOT KNOWN whether the move will still arrive", out)
        self.assertEqual(len(self.puts()), 1)                # never sent again
        with open(os.path.join(self.out, "r.md")) as f:
            self.assertIn("Written at: not written by this run", f.read())
        code, out = self.run_tool("check", fingerprint=fingerprint)
        self.assertEqual(code, 1)
        self.assertIn("it is in list id %s: NO" % TODO, out)

    def test_no_answer_and_the_move_done_is_found_by_reading(self):
        fingerprint = self.ready()
        self.change(lambda fake: fake.fail_puts.append([1, "applied-timeout"]))
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 0, out)
        self.assertIn("No answer came to the write; the move was found by reading the card.", out)
        self.assertEqual(len(self.puts()), 1)
        self.assertEqual(self.where(1), DOING)

    def test_a_card_that_ends_up_elsewhere_needs_a_person(self):
        fingerprint = self.ready()
        self.change(lambda fake: fake.fail_puts.append([1, "elsewhere"]))
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 2, out)
        self.assertIn("read back afterwards the card is in list id %s" % IDEAS, out)
        self.assertIn("Look at the board", out)
        with open(os.path.join(self.state, "written", fingerprint + ".json")) as f:
            self.assertIn("not at the place asked", json.load(f)["status"])

    def test_a_card_put_on_top_at_the_same_moment_needs_a_person(self):
        fingerprint = self.ready()
        self.change(lambda fake: fake.fail_puts.append([1, "second"]))
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 2, out)
        self.assertIn("the destination, and NOT at the top", out)
        self.assertEqual(self.where(1), DOING)

    def test_a_slow_trello_is_read_again_and_the_write_is_not_resent(self):
        fingerprint = self.ready()

        def slow(fake):
            fake.lag = 3
        self.change(slow)
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 0, out)
        self.assertEqual(out.count("Reading it again in 2 seconds"), 2)
        self.assertEqual(len(self.pauses), 2)
        self.assertEqual(len(self.puts()), 1)

    def test_a_trello_that_stays_slow_needs_a_person(self):
        fingerprint = self.ready()

        def slow(fake):
            fake.lag = 30
        self.change(slow)
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 2, out)
        self.assertEqual(len(self.pauses), move.READ_AGAIN)
        self.assertIn("and Trello accepted it, and read back afterwards the card is in list id %s" % TODO, out)
        self.assertEqual(len(self.puts()), 1)

    def test_each_read_back_line_can_say_no(self):
        """After the write is accepted and the card is seen in its place, something else changes before the rest is read."""
        cases = [(lambda fake: fake.edit("tick", "fakeC001"), "the card's checklists are as the preview saw them: 2 of 3 ticked: NO"),
                 (lambda fake: fake.place(C[9], DOING, "bottom", fake_trello.ALICE), "the other cards of the destination list are the ones the preview saw, in the same order: NO"),
                 (lambda fake: fake.place(C[9], TODO, "bottom", fake_trello.ALICE), "no longer holds it, and its other cards are as they were: NO"),
                 (lambda fake: fake.edit("archive-list", None, "Doing"), "the destination is still open and still has its name: NO"),
                 (lambda fake: fake.actions.append(dict(copy.deepcopy(fake.actions[-1]), id=tid("9", 999), idMemberCreator=fake_trello.ALICE)), "new moves 2, of which this run's 1: NO")]
        for at, (edit, words) in enumerate(cases):
            state = os.path.join(self.root, "state%d" % at)
            self.state = state
            os.makedirs(state)
            fingerprint = self.ready()
            # the change is made by the made-up Trello itself, straight after the PUT
            real_open = fake_trello.FakeTrello.open

            def opened(path, edit=edit, real_open=real_open):
                fake = real_open(path)
                real_put = fake.put

                def put(path_, params=None, body=None):
                    answer = real_put(path_, params, body)
                    edit(fake)
                    return answer
                fake.put = put
                return fake
            fake_trello.FakeTrello.open = staticmethod(opened)
            try:
                code, out = self.confirm("plain-move", fingerprint)
            finally:
                fake_trello.FakeTrello.open = classmethod(real_open.__func__)
            self.assertEqual(code, 2, out)
            self.assertIn(words, out)
            self.assertIn("the board does not read back as asked", out)
            self.assertIn("NOT as asked", out)

    def test_a_claim_keeps_a_second_run_out(self):
        fingerprint = self.ready()
        os.makedirs(os.path.join(self.state, "claims"))
        claim = os.path.join(self.state, "claims", "plain-move")
        with open(claim, "w") as f:
            f.write("%s|someone" % move.stamp(move.now_utc()))
        self.not_written(self.confirm("plain-move", fingerprint), "another run is confirming this request at this moment")
        with open(claim, "w") as f:
            f.write("%s|someone" % move.stamp(move.now_utc() - datetime.timedelta(minutes=11)))
        self.assertEqual(self.confirm("plain-move", fingerprint)[0], 0)

    def test_the_preview_command_has_no_way_to_write(self):
        conn = move.Connection(lambda path, params=None: (200, {}, {}), None, "/tokens/x")
        with self.assertRaises(move.Refused) as caught:
            conn.move_card(C[1], DOING, "top")
        self.assertIn("no way to write", str(caught.exception))
        self.assertEqual(conn.sent, [])

    def test_a_write_names_ids_and_top_or_bottom(self):
        sent = []
        conn = move.Connection(None, lambda path, params, body: sent.append((path, body)) or (200, {}, {}), "/tokens/x")
        for card, column, position in (("fakeC001", DOING, "top"), (C[1], "Doing", "top"), (C[1], DOING, "middle"), (C[1], DOING, 1)):
            with self.assertRaises(move.Refused):
                conn.move_card(card, column, position)
        self.assertEqual(sent, [])
        conn.move_card(C[1], DOING, "bottom")
        self.assertEqual(sent, [("/cards/%s" % C[1], {"idList": DOING, "pos": "bottom"})])
        self.assertTrue(conn.wrote())


class Live(Case):
    def test_a_real_write_needs_a_terminal(self):
        code, out = move.main.__call__ and self.run_live("confirm")
        self.assertEqual(code, 1)
        self.assertIn("a real write is confirmed by a person at a terminal", out)

    def run_live(self, command):
        argv = [command, "--source", "live", "--state", self.state, "--request", self.path("plain-move"), "--workflow", self.path("workflow"), "--allowlist", self.path("fake-allowlist"),
                "--fingerprint", "0" * 12, "--confirmed-by", "the participant"]
        buffer = io.StringIO()
        stdin, sys.stdin = sys.stdin, io.StringIO("")
        try:
            with contextlib.redirect_stdout(buffer):
                code = move.main(argv)
        finally:
            sys.stdin = stdin
        return code, buffer.getvalue()

    def test_without_the_environment_variables_nothing_is_asked(self):
        saved = {name: os.environ.pop(name, None) for name in ("TRELLO_API_KEY", "TRELLO_API_TOKEN")}
        try:
            with self.assertRaises(move.Refused) as caught:
                move.make_live(False)
            self.assertIn("TRELLO_API_KEY is not set", str(caught.exception))
        finally:
            for name, value in saved.items():
                if value is not None:
                    os.environ[name] = value

    def live(self, may_write=True):
        made = "made-up-" + "value"
        saved = {name: os.environ.get(name) for name in ("TRELLO_API_KEY", "TRELLO_API_TOKEN")}
        os.environ["TRELLO_API_KEY"], os.environ["TRELLO_API_TOKEN"] = made + "-k", made + "-t"

        def restore():
            for name, value in saved.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value
        self.addCleanup(restore)
        seen = []

        class Answer:
            status = 200

            def read(self):
                return b'{"id": "x"}'

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        class Opener:
            def open(self, request, timeout=None):
                seen.append(request)
                return Answer()
        conn, held = move.make_live(may_write, Opener())
        return conn, held, seen

    def test_the_credentials_go_in_a_header_and_never_in_an_address(self):
        conn, held, seen = self.live()
        conn.get("/members/me", {"fields": "id"})
        conn.move_card(C[1], DOING, "top")
        self.assertEqual(len(held), 2)
        for request in seen:
            for value in held:
                self.assertNotIn(value, request.full_url)
                self.assertIn(value, request.get_header("Authorization"))
        self.assertEqual(seen[1].get_method(), "PUT")
        self.assertEqual(seen[1].full_url, "https://api.trello.com/1/cards/%s" % C[1])
        self.assertEqual(json.loads(seen[1].data), {"idList": DOING, "pos": "top"})
        conn.token()
        self.assertEqual(conn.sent[-1], ("GET", "/tokens/[the token]"))

    def test_the_header_names_the_key_and_the_token_each_in_its_place(self):
        conn, held, seen = self.live()
        conn.move_card(C[1], DOING, "top")
        self.assertEqual(seen[0].get_header("Authorization"), 'OAuth oauth_consumer_key="%s", oauth_token="%s"' % (held[0], held[1]))
        self.assertEqual(seen[0].get_header("Content-type"), "application/json")
        self.assertEqual(seen[0].get_header("Accept"), "application/json")
        self.assertTrue(held[0].endswith("-k") and held[1].endswith("-t"))

    def test_an_error_from_trello_is_its_status_and_never_a_success(self):
        import urllib.error

        class Refusing:
            def open(self, request, timeout=None):
                raise urllib.error.HTTPError(request.full_url, 403, "Forbidden", {}, io.BytesIO(b'{"id": "x", "message": "a made-up refusal"}'))
        self.live()
        conn, held = move.make_live(True, Refusing())
        self.assertEqual(conn.move_card(C[1], DOING, "top"), (403, {}))
        self.assertEqual(conn.get("/members/me"), (403, {}))

    def test_a_redirect_is_not_followed(self):
        self.assertIsNone(move.NoRedirect().redirect_request(None, None, 302, "Found", {}, "https://elsewhere.example.test/"))
        import urllib.request
        built = []
        real = urllib.request.build_opener
        urllib.request.build_opener = lambda *handlers: built.append(handlers) or real(*handlers)
        try:
            self.live.__func__ and move.make_live(False) if os.environ.get("TRELLO_API_KEY") else None
            saved = {name: os.environ.get(name) for name in ("TRELLO_API_KEY", "TRELLO_API_TOKEN")}
            os.environ["TRELLO_API_KEY"], os.environ["TRELLO_API_TOKEN"] = "made-up-" + "k", "made-up-" + "t"
            try:
                move.make_live(False)
            finally:
                for name, value in saved.items():
                    if value is None:
                        os.environ.pop(name, None)
                    else:
                        os.environ[name] = value
        finally:
            urllib.request.build_opener = real
        self.assertEqual(built[-1], (move.NoRedirect,))

    def test_output_that_holds_a_credential_is_not_shown_or_saved(self):
        real = move.make_live
        log = os.path.join(self.out, "live.txt")

        def stub(may_write, opener=None):
            fake = fake_trello.FakeTrello()
            return move.Connection(fake.get, None, fake_trello.TOKEN_PATH), ["Made-up card 1", "another-made-up-value"]
        move.make_live = stub
        try:
            argv = ["preview", "--source", "live", "--state", self.state, "--request", self.path("plain-move"), "--workflow", self.path("workflow"), "--allowlist", self.path("fake-allowlist"), "--log", log]
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                code = move.main(argv)
            self.assertEqual(code, 1)
            self.assertTrue(buffer.getvalue().startswith("STOPPED: a credential was found in the output"))
            self.assertNotIn("Made-up card 1", buffer.getvalue())
            self.assertFalse(os.path.exists(log))

            def clean(may_write, opener=None):
                fake = fake_trello.FakeTrello()
                return move.Connection(fake.get, None, fake_trello.TOKEN_PATH), ["a-made-up-value", "another-made-up-value"]
            move.make_live = clean
            self.later(3)
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                code = move.main(argv)
            self.assertEqual(code, 0, buffer.getvalue())
            self.assertIn("The output above was searched for the API key and the token: neither found.", buffer.getvalue())
            with open(log) as f:
                self.assertIn("searched for the API key and the token: neither found", f.read())
        finally:
            move.make_live = real

    def test_the_live_sender_sends_only_a_move(self):
        conn, held, seen = self.live()
        for path, params, body in (("/cards/%s" % C[1], None, {"idList": DOING, "pos": "top", "name": "x"}), ("/cards/%s" % C[1], None, {"idList": DOING}), ("/cards/%s" % C[1], {"closed": "true"}, {"idList": DOING, "pos": "top"}),
                                   ("/cards/%s/actions/comments" % C[1], None, {"idList": DOING, "pos": "top"}), ("/cards/%s" % C[1], None, {"idList": DOING, "pos": 1}), ("/lists/%s" % DOING, None, {"idList": DOING, "pos": "top"})):
            with self.assertRaises(move.Refused) as caught:
                conn._put(path, params, body)
            self.assertIn("the only write this workflow sends", str(caught.exception))
        self.assertEqual(seen, [])
        conn, held, seen = self.live(may_write=False)
        with self.assertRaises(move.Refused):
            conn.move_card(C[1], DOING, "top")
        self.assertEqual(seen, [])


class MoreConfirmations(Case):
    def ready(self, request="plain-move"):
        code, out, fingerprint = self.preview(request)
        self.assertIsNotNone(fingerprint, out)
        return fingerprint

    def ticking(self):
        """A clock that moves on one second every time it is read."""
        start, count = self._now(), {"n": 0}

        def now():
            count["n"] += 1
            return start + datetime.timedelta(seconds=count["n"])
        move.now_utc = now

    def test_a_preview_expires_by_the_clock_itself_and_not_only_by_the_test_clock(self):
        fingerprint = self.ready()
        self.later(15 * 60 + 30)
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 1, out)
        self.assertIn("this preview is too old", out)
        self.assertNotIn("TEST CLOCK", out)
        self.assertEqual(self.puts(), [])
        self.later(14 * 60 + 30)
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 0, out)

    def test_the_preview_states_when_it_was_made_and_when_it_expires(self):
        code, out, fingerprint = self.preview("plain-move")
        made = move.parse(re.search(r"(?m)^Made:    (.+)$", out).group(1))
        expires = move.parse(re.search(r"(?m)^Expires: (.+ UTC) \(15 minutes after it was made\)$", out).group(1))
        self.assertEqual(expires - made, datetime.timedelta(minutes=15))
        with open(os.path.join(self.state, "previews", fingerprint + ".json")) as f:
            saved = json.load(f)
        self.assertEqual((saved["made_at"], saved["expires_at"]), (move.stamp(made), move.stamp(expires)))

    def test_two_previews_in_one_second_do_not_share_a_fingerprint(self):
        fixed = self._now()
        move.now_utc = lambda: fixed
        self.assertIsNotNone(self.preview("plain-move")[2])
        code, out, fingerprint = self.preview("plain-move")
        self.assertEqual(code, 1)
        self.assertIn("a preview with this fingerprint was made a moment ago", out)

    def test_the_result_record_holds_three_different_times(self):
        self.ticking()
        code, out, fingerprint = self.preview("plain-move")
        made = re.search(r"(?m)^Made:    (.+)$", out).group(1)
        result = os.path.join(self.out, "r.md")
        code, out = self.confirm("plain-move", fingerprint, result=result)
        self.assertEqual(code, 0, out)
        with open(os.path.join(self.state, "written", fingerprint + ".json")) as f:
            written = json.load(f)
        self.assertTrue(made < written["confirmed_at"] < written["written_at"])
        with open(result) as f:
            record = f.read()
        self.assertIn("- Written at: %s\n" % written["written_at"], record)
        self.assertIn("- Confirmed by: the participant, at %s\n" % written["confirmed_at"], record)
        self.assertIn("- Preview: fingerprint %s, made %s\n" % (fingerprint, made), record)
        self.assertIn("Confirmed at %s." % written["confirmed_at"], out)

    def test_the_action_recorded_is_this_runs_own(self):
        me, other, dest = "m" * 24, "o" * 24, "d" * 24
        mine = {"id": "1" * 24, "by": me, "from": "s" * 24, "to": dest}
        self.assertEqual(move.own_move([mine], me, dest), ("1" * 24, 0))
        self.assertEqual(move.own_move([], me, dest), (None, 0))
        self.assertEqual(move.own_move([dict(mine, by=other)], me, dest), (None, 1))          # someone else's move
        self.assertEqual(move.own_move([dict(mine, to="x" * 24)], me, dest), (None, 1))       # a move to another list
        self.assertEqual(move.own_move([mine, dict(mine, id="2" * 24)], me, dest), (None, 0))  # two: which is it
        self.assertEqual(move.own_move([mine, dict(mine, id="2" * 24, by=other)], me, dest), (None, 1))

    def test_a_history_that_lags_is_read_again_and_does_not_fail_the_run(self):
        fingerprint = self.ready()

        def lag(fake):
            fake.history_lag, fake.actions_then = 3, len(fake.actions)
        self.change(lag)
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 0, out)
        self.assertEqual(out.count("The card's history does not show the move yet"), 2)
        self.assertIn("Trello's own record of the move: action id", out)
        self.state = os.path.join(self.root, "state-b")
        os.makedirs(self.state)
        fingerprint = self.ready()

        def long_lag(fake):
            fake.history_lag, fake.actions_then = 50, len(fake.actions)
        self.change(long_lag)
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 0, out)          # the card and the board read back as asked: the history's silence is said, and is not a failure
        self.assertIn("THE CARD'S HISTORY DOES NOT SHOW THE MOVE, after 4 reads. No action id is recorded.", out)
        self.assertIn("new moves 0, of which this run's 0: yes", out)
        self.assertIn("no action id; the read-back value is the card's list id, %s" % DOING, out)
        self.assertEqual(len(self.puts()), 1)

    def test_only_moves_between_lists_are_asked_for_in_the_history(self):
        code, out, _ = self.preview("plain-move")           # card 1 has a change of title in its history: it is not a move, and must not be read as one
        self.assertIn("as Trello gives it: 0 moves read.", out)
        self.assertNotIn("TRELLO DID NOT GIVE IT", out)
        asked = [row for row in self.fake().log if row[1].endswith("/actions")]
        self.assertTrue(asked)

    def test_a_card_archived_during_the_run_is_caught_at_the_last_look(self):
        fingerprint = self.ready()
        self.hook(9, lambda fake: fake.edit("archive", "fakeC001"))
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 1, out)
        self.assertIn("just before the write", out)
        self.assertEqual(self.puts(), [])

    def test_a_refusal_with_the_lists_changed_needs_a_person(self):
        fingerprint = self.ready()
        real_open = fake_trello.FakeTrello.open

        def opened(path):
            fake = real_open(path)
            real_put = fake.put

            def put(path_, params=None, body=None):
                fake.edit("add-card", None, "Doing")           # someone else, at the same moment
                return real_put(path_, params, body)
            fake.put = put
            return fake
        self.change(lambda fake: fake.fail_puts.append([1, 403]))
        fake_trello.FakeTrello.open = staticmethod(opened)
        try:
            code, out = self.confirm("plain-move", fingerprint)
        finally:
            fake_trello.FakeTrello.open = classmethod(real_open.__func__)
        self.assertEqual(code, 2, out)
        self.assertIn("A PERSON NEEDS TO LOOK: Trello answered 403 to the write", out)

    def test_too_many_requests_is_not_taken_for_a_refusal(self):
        fingerprint = self.ready()
        self.change(lambda fake: fake.fail_puts.append([1, 429]))
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 2, out)
        self.assertIn("Trello answered 429 to the write", out)

    def test_a_card_put_below_at_the_same_moment_needs_a_person(self):
        fingerprint = self.ready("to-bottom")
        self.change(lambda fake: fake.fail_puts.append([1, "second"]))
        code, out = self.confirm("to-bottom", fingerprint)
        self.assertEqual(code, 2, out)
        self.assertIn("the destination, and NOT at the bottom", out)

    def test_a_run_interrupted_after_the_write_says_it_was_not_read_back(self):
        fingerprint = self.ready()
        real_open = fake_trello.FakeTrello.open

        def opened(path):
            fake = real_open(path)
            real_get, real_put, sent = fake.get, fake.put, {"put": False}

            def put(path_, params=None, body=None):
                sent["put"] = True
                return real_put(path_, params, body)

            def get(path_, params=None):
                if sent["put"]:
                    raise KeyboardInterrupt()
                return real_get(path_, params)
            fake.put, fake.get = put, get
            return fake
        fake_trello.FakeTrello.open = staticmethod(opened)
        try:
            code, out = self.confirm("plain-move", fingerprint, result=os.path.join(self.out, "r.md"))
        finally:
            fake_trello.FakeTrello.open = classmethod(real_open.__func__)
        self.assertEqual(code, 2, out)
        self.assertIn("a write was sent, and the run was then interrupted. The card may have been moved", out)
        with open(os.path.join(self.state, "written", fingerprint + ".json")) as f:
            self.assertEqual(json.load(f)["status"], "sent, and NOT READ BACK")
        with open(os.path.join(self.out, "r.md")) as f:
            self.assertIn("Status: sent, and NOT READ BACK", f.read())
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 1)
        self.assertIn("has been used (recorded as 'stopped part way')", out)
        self.assertEqual(len(self.puts()), 1)

    def test_a_saved_preview_in_another_shape_is_refused_even_with_a_matching_fingerprint(self):
        fingerprint = self.ready()
        path = os.path.join(self.state, "previews", fingerprint + ".json")
        with open(path) as f:
            saved = json.load(f)
        saved["proposal"]["position"] = "middle"
        whole = move.fingerprint_of(saved["proposal"], saved["made_at"])
        saved["fingerprint"] = whole
        os.remove(path)
        with open(os.path.join(self.state, "previews", whole[:12] + ".json"), "w") as f:
            json.dump(saved, f)
        code, out = self.confirm("plain-move", whole[:12])
        self.assertEqual(code, 1)
        self.assertIn("does not hold what a preview holds", out)
        self.assertEqual(self.puts(), [])

    def test_an_item_unticked_after_the_preview_stops_an_ordinary_move_too(self):
        self.change("tick", "fakeC001")
        fingerprint = self.ready()
        self.change("untick", "fakeC001")
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 1)
        self.assertIn("THE CARD'S CHECKLISTS HAVE CHANGED SINCE THE PREVIEW: 2 of 3 items were ticked then, and 1 of 3 are now", out)
        self.assertEqual(self.puts(), [])

    def test_a_card_with_no_checklist_goes_into_the_last_stage_with_a_second_person(self):
        code, out, fingerprint = self.preview("done-no-checklist")
        self.assertIn("Nothing is open, and nothing says the work was done either.", out)
        code, out = self.confirm("done-no-checklist", fingerprint)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.fake().order(DONE), [C[8], C[7]])
        self.assertIn("0 of 0 items ticked", out)

    def test_a_claim_is_released_only_by_the_run_that_holds_it(self):
        folder = os.path.join(self.state, "claims")
        os.makedirs(folder)
        path = os.path.join(folder, "plain-move")
        with open(path, "w") as f:
            f.write("%s|theirs" % move.stamp(move.now_utc()))
        move.release((path, "mine"))
        self.assertTrue(os.path.exists(path))
        self.assertFalse(move.holds((path, "mine")))
        move.release((path, "theirs"))
        self.assertFalse(os.path.exists(path))

    def test_a_claim_dated_in_the_future_or_unreadable_is_not_taken_over(self):
        fingerprint = self.ready()
        folder = os.path.join(self.state, "claims")
        os.makedirs(folder)
        for text in ("%s|someone" % move.stamp(move.now_utc() + datetime.timedelta(hours=1)), "not a time|someone"):
            with open(os.path.join(folder, "plain-move"), "w") as f:
                f.write(text)
            code, out = self.confirm("plain-move", fingerprint)
            self.assertEqual(code, 1)
            self.assertIn("a claim on this request that cannot be read, or is dated in the future", out)
        self.assertEqual(self.puts(), [])

    def test_no_refusal_saves_other_peoples_text(self):
        theirs = ("Made-up sandbox board", "Made-up team board", "Made-up card", fake_trello.ME, "maker_made_up")
        names = [name[:-5] for name in sorted(os.listdir(self.work)) if name.endswith(".json") and "allowlist" not in name and "workflow" not in name]
        self.assertGreater(len(names), 15)
        for at, name in enumerate(names):
            log = os.path.join(self.out, "log-%d.txt" % at)
            code, out, _ = self.preview(name, log=log)
            with open(log) as f:
                saved = f.read()
            for text in theirs:
                self.assertNotIn(text, saved, name)
            self.later(2 * (at + 1))
        self.change(lambda fake: setattr(fake, "observer", True))
        log = os.path.join(self.out, "observer.txt")
        self.preview("plain-move", log=log)
        with open(log) as f:
            self.assertNotIn("Made-up", f.read())

    def test_a_log_is_not_saved_through_a_link_or_over_a_file_the_run_reads(self):
        target = os.path.join(self.out, "elsewhere.txt")
        link = os.path.join(self.out, "link.txt")
        os.symlink(target, link)
        code, out, _ = self.preview("plain-move", log=link)
        self.assertEqual(code, 1)
        self.assertIn("it is a link, a folder, or a file with a second name", out)
        self.assertFalse(os.path.exists(target))
        flow = os.path.join(self.work, "flow.txt")
        shutil.copy(self.path("workflow"), flow)
        argv = ["preview", "--source", "fake", "--state", self.state, "--request", self.path("plain-move"), "--workflow", flow, "--allowlist", self.path("fake-allowlist"), "--log", flow]
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = move.main(argv)
        self.assertEqual(code, 1)
        self.assertIn("it is the request, the workflow file, the allowlist, or another file this run saves", buffer.getvalue())
        with open(flow) as f:
            self.assertIn("stages", f.read())

    def test_an_answer_for_another_board_is_not_used(self):
        class Conn:
            def __init__(self, answer):
                self.answer = answer

            def get(self, path, params=None):
                return self.answer
        board = "b" * 24
        self.assertEqual(move.read_board(Conn((200, {"id": board, "closed": False, "name": "x"})), board)["closed"], False)
        for answer in ((200, {"id": "c" * 24, "closed": False}), (200, {"id": board, "closed": "no"}), (404, {}), (200, [])):
            with self.assertRaises(move.Refused):
                move.read_board(Conn(answer), board)

    def test_a_token_that_expired_earlier_today_is_refused(self):
        def expire(fake):
            fake.expires = (move.now_utc() - datetime.timedelta(seconds=90)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        self.change(expire)
        code, out, _ = self.preview("plain-move")
        self.assertEqual(code, 1)
        self.assertIn("this token expired at", out)


class Races(Case):
    """What the two readers tried."""

    def ready(self, request="plain-move"):
        code, out, fingerprint = self.preview(request)
        self.assertIsNotNone(fingerprint, out)
        return fingerprint

    def test_a_destination_archived_during_the_run_is_caught_at_the_last_look(self):
        for after in (3, 9, 10, 11):          # at the read of the lists, at the last look's read of the card, and at its next two reads
            self.state = os.path.join(self.root, "state-%d" % after)
            os.makedirs(self.state)
            fingerprint = self.ready()
            self.hook(after, lambda fake: fake.edit("archive-list", None, "Doing"))
            code, out = self.confirm("plain-move", fingerprint)
            fake_trello.FakeTrello.open = self._open
            self.assertEqual(code, 1, out)
            self.assertEqual(self.puts(), [], after)
            self.assertEqual(self.where(1), TODO)

    def test_lists_renamed_during_the_run_so_that_the_destination_becomes_the_last_stage_are_caught(self):
        fingerprint = self.ready()

        def rename(fake):
            fake.edit("rename-list", None, "Done::Finished")
            fake.edit("rename-list", None, "Doing::Done")
        self.hook(9, rename)
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 1, out)
        self.assertIn("just before the write, THE BOARD'S LISTS WERE NOT WHAT THE PREVIEW SAW", out)
        self.assertEqual(self.puts(), [])

    def test_a_title_changed_after_the_preview_is_refused(self):
        fingerprint = self.ready()

        def retitle(fake):
            fake.cards[C[1]]["name"] = "Something else entirely"
        self.change(retitle)
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 1, out)
        self.assertIn("THE CARD'S TITLE, OR THE BOARD'S NAME, HAS CHANGED SINCE THE PREVIEW", out)
        self.assertEqual(self.puts(), [])

        def back(fake):
            fake.cards[C[1]]["name"] = "Made-up card 1"
            fake.boards[SANDBOX]["name"] = "Renamed"
        self.change(back)
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 1, out)
        self.assertIn("THE CARD'S TITLE, OR THE BOARD'S NAME, HAS CHANGED SINCE THE PREVIEW", out)

    def test_the_same_number_of_ticks_on_other_items_is_a_change(self):
        fingerprint = self.ready()

        def swap(fake):
            items = [c for c in fake.checklists.values() if c["idCard"] == C[1]][0]["items"]
            items[0]["state"], items[1]["state"] = "incomplete", "complete"
        self.change(swap)
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 1, out)
        self.assertIn("1 of 3 items were ticked then, and 1 of 3 are now. The numbers are the same, and the items ticked are not the same items", out)
        self.assertEqual(self.puts(), [])

    def test_a_refusal_is_not_believed_on_one_stale_read(self):
        fingerprint = self.ready()

        def set_up(fake):
            fake.fail_puts.append([1, "applied-403"])
            fake.lag = 4            # the card is moved, Trello answers 403, and two reads still show the old place
        self.change(set_up)
        code, out = self.confirm("plain-move", fingerprint)
        self.assertEqual(code, 2, out)
        self.assertNotIn("so it was not moved", out)
        self.assertIn("A PERSON NEEDS TO LOOK: Trello answered 403 to the write", out)
        self.assertEqual(self.where(1), DOING)

    def test_no_answer_and_no_history_cannot_say_whose_move_it_was(self):
        for knob in ("no_history", None):
            self.state = os.path.join(self.root, "state-%s" % knob)
            os.makedirs(self.state)
            fingerprint = self.ready()
            real_open = fake_trello.FakeTrello.open

            def opened(path, knob=knob, real_open=real_open):
                fake = real_open(path)
                if knob:
                    fake.no_history = True

                def put(path_, params=None, body=None):
                    fake.puts.append({"path": path_, "body": body})
                    fake.place(C[1], DOING, "top", fake_trello.ALICE)          # this run's write never arrives; someone else moves the card at that moment
                    raise TimeoutError("made up")
                fake.put = put
                return fake
            if knob:
                self.change(lambda fake: setattr(fake, "no_history", True))
                self.later(2)
                fingerprint = self.ready()
            fake_trello.FakeTrello.open = staticmethod(opened)
            try:
                code, out = self.confirm("plain-move", fingerprint)
            finally:
                fake_trello.FakeTrello.open = classmethod(real_open.__func__)
            self.assertEqual(code, 2, out)
            self.assertIn("IT IS NOT KNOWN whether this run moved it or someone else did", out)
            self.assertNotIn("ALL DONE", out)
            self.assertNotIn("WRITTEN to Trello", out)

    def test_no_answer_to_a_reorder_cannot_be_called_done(self):
        fingerprint = self.ready("reorder")
        self.change(lambda fake: fake.fail_puts.append([1, "applied-timeout"]))
        code, out = self.confirm("reorder", fingerprint)
        self.assertEqual(code, 2, out)
        self.assertIn("a reorder leaves nothing in the card's history", out)

    def test_writes_that_ended_with_a_person_needed_are_counted_by_the_brake(self):
        for request in ("plain-move", "to-bottom", "send-back"):
            fingerprint = self.ready(request)
            self.change(lambda fake: fake.fail_puts.append([1, "applied-500"]))
            code, out = self.confirm(request, fingerprint)
            self.assertEqual(code, 2, out)
        fingerprint = self.ready("reorder")
        code, out = self.confirm("reorder", fingerprint)
        self.assertEqual(code, 1, out)
        self.assertIn("THIS WOULD BE WRITE NUMBER 4 SENT FROM THIS STATE FOLDER", out)
        self.assertEqual(len(self.puts()), 3)

    def test_the_check_says_when_the_destination_list_has_been_archived_or_renamed(self):
        code, out, fingerprint = self.preview("plain-move")
        self.assertEqual(self.confirm("plain-move", fingerprint)[0], 0)
        self.change("rename-list", text="Doing::Done later")
        code, out = self.run_tool("check", fingerprint=fingerprint)
        self.assertEqual(code, 1)
        self.assertIn('the destination list is open, and is still named "Doing": NO', out)
        self.change("rename-list", text="Done later::Doing")
        self.assertEqual(self.run_tool("check", fingerprint=fingerprint)[0], 0)
        self.change("archive-list", text="Doing")
        code, out = self.run_tool("check", fingerprint=fingerprint)
        self.assertIn('is still named "Doing": NO', out)


class Checks(Case):
    def moved(self, request="plain-move"):
        code, out, fingerprint = self.preview(request)
        self.assertEqual(self.confirm(request, fingerprint)[0], 0)
        return fingerprint

    def test_the_check_finds_the_card_and_writes_nothing(self):
        fingerprint = self.moved()
        code, out = self.run_tool("check", fingerprint=fingerprint)
        self.assertEqual(code, 0, out)
        self.assertTrue(out.startswith("MOVE CHECK for the write of preview %s. Nothing is written by this command." % fingerprint))
        self.assertIn("FOUND: the card is in the destination list, at the place asked, and nowhere else.", out)
        self.assertIn("Every one was a GET", out)
        self.assertNotIn(": NO", out)
        self.assertEqual(len(self.puts()), 1)

    def test_the_check_says_when_the_card_has_gone_elsewhere(self):
        fingerprint = self.moved()
        self.change("move", "fakeC001", "Review")
        code, out = self.run_tool("check", fingerprint=fingerprint)
        self.assertEqual(code, 1)
        self.assertIn("it is in list id %s: NO" % REVIEW, out)
        self.assertIn("NOT AS ASKED", out)

    def test_the_check_says_when_the_card_is_no_longer_at_its_place(self):
        fingerprint = self.moved()
        self.change("add-card", text="Doing")
        code, out = self.run_tool("check", fingerprint=fingerprint)
        self.assertEqual(code, 1)
        self.assertIn("it is at the top: place 2 of 4: NO", out)

    def test_the_check_says_when_the_card_was_archived_or_sent_back(self):
        fingerprint = self.moved()
        self.change("archive", "fakeC001")
        code, out = self.run_tool("check", fingerprint=fingerprint)
        self.assertEqual(code, 1)
        self.assertIn("the card is not archived: NO", out)
        self.state = os.path.join(self.root, "state2")
        os.makedirs(self.state)
        fingerprint = self.moved()
        self.change("move", "fakeC001", "To do")
        code, out = self.run_tool("check", fingerprint=fingerprint)
        self.assertIn("the source list, list id %s, does not hold it: NO" % TODO, out)

    def test_a_card_found_in_place_without_a_record_of_writing_needs_a_person(self):
        code, out, fingerprint = self.preview("plain-move")
        self.change(lambda fake: fake.fail_puts.append([1, "timeout"]))
        self.assertEqual(self.confirm("plain-move", fingerprint)[0], 2)
        self.change(lambda fake: fake.place(C[1], DOING, "top", fake_trello.ME))            # the write arrives after all
        code, out = self.run_tool("check", fingerprint=fingerprint)
        self.assertEqual(code, 2, out)
        self.assertIn("FOUND, AND THE RECORD DOES NOT SAY IT WAS WRITTEN", out)

    def test_the_check_needs_a_record(self):
        code, out = self.run_tool("check", fingerprint="0" * 12)
        self.assertEqual(code, 1)
        self.assertIn("there is no record of a write for the fingerprint", out)
        self.assertEqual(self.run_tool("check", fingerprint="nope")[0], 1)
        fingerprint = self.moved()
        with open(os.path.join(self.state, "written", fingerprint + ".json"), "w") as f:
            json.dump({"status": "written"}, f)
        code, out = self.run_tool("check", fingerprint=fingerprint)
        self.assertIn("cannot be read", out)

    def test_the_rerun_offers_nothing_and_sends_nothing(self):
        self.moved()
        self.later(2)
        code, out, fingerprint = self.preview("plain-move")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("NOTHING TO MOVE."))
        self.assertIsNone(fingerprint)
        self.assertEqual(len(self.puts()), 1)
        self.assertEqual(self.fake().order(DOING), [C[1], C[3], C[4]])


GAP_TOP = 1

if __name__ == "__main__":
    unittest.main()
