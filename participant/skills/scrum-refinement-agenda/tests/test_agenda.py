"""Tests of agenda.py. Every backlog here is built in the test, in a temporary folder, except where a test says it
reads the real files. Nothing is contacted."""
import contextlib
import hashlib
import io
import os
import re
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import agenda as a  # noqa: E402

REAL = os.path.abspath(os.path.join(HERE, "..", "..", "..", "context", "scrum", "refinement"))
NL = "\n"
READY = dict(planned_for="next sprint", acceptance_criteria="2", open_questions="0", waits_on="none", estimate_points="8", risk_level="low", risk_mitigation="none")


def item(ident, position, title="An item", **changes):
    fields = dict(READY, position=str(position))
    fields.update(changes)
    rows = ["### %s · %s" % (ident, title), ""]
    rows += ["- %s: %s" % (k, fields[k]) for k in a.FIELDS if fields.get(k) is not None]
    return NL.join(rows + ["", "A sentence of description: waits_on DEP-09, and a question?", ""])


def backlog(*items, outside=(("DEP-01", "not done"), ("DEP-02", "done"))):
    deps = NL.join("### %s · A dependency%s- state: %s%s" % (i, NL + NL, s, NL) for i, s in outside)
    return "# A backlog" + NL + NL + "## Outside dependencies" + NL + NL + deps + NL + "## Items" + NL + NL + NL.join(items)


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = os.path.realpath(tempfile.mkdtemp(prefix="gtq-ra-"))
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.backlog = os.path.join(self.dir, "backlog.md")
        self.out = os.path.join(self.dir, "agenda.md")
        self.pins = os.path.join(self.dir, "pins.md")

    def write(self, text, path=None):
        with open(path or self.backlog, "w", encoding="utf-8") as f:
            f.write(text)

    def read(self, path=None):
        with open(path or self.out, encoding="utf-8") as f:
            return f.read()

    def raw(self, path):
        with open(path, "rb") as f:
            return f.read()

    def run_a(self, *argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            try:
                code = a.main(list(argv))
            except SystemExit as stop:
                code = stop.code
        return code, buf.getvalue()

    def build(self, *more):
        return self.run_a("build", "--backlog", self.backlog, "--out", self.out, *more)

    def agenda(self, *items, more=(), **kw):
        self.write(backlog(*items, **kw))
        code, out = self.build(*more)
        self.assertEqual(code, 0, out)
        return self.read()

    def refused(self, text, words, more=()):
        self.write(text)
        code, out = self.build(*more)
        self.assertEqual(code, 1, out)
        self.assertIn("REFUSED", out)
        self.assertIn(words, out)
        self.assertFalse(os.path.exists(self.out), "an agenda was written although the run was refused")

    def on(self, text):
        return re.findall(r"^\| [0-9]+ \| ([A-Z]+-[0-9]+)", text, re.M)

    def left(self, text):
        part = text.split("## Left out: not enough time")[1].split("## Left off: ready")[0]
        return re.findall(r"^- ([A-Z]+-[0-9]+) · ", part, re.M)

    def ready(self, text):
        return re.findall(r"^- ([A-Z]+-[0-9]+) · ", text.split("## Left off: ready")[1].split("## What the pins changed")[0], re.M)


class TheReadinessStandard(Base):
    def test_an_item_that_meets_all_five_is_left_off(self):
        text = self.agenda(item("RB-01", 1), item("RB-02", 2, open_questions="1"))
        self.assertEqual(self.ready(text), ["RB-01"])
        self.assertEqual(self.on(text), ["RB-02"])
        self.assertIn("- RB-01 · An item. `acceptance_criteria` 2; `open_questions` 0; `waits_on` none; `estimate_points` 8; `risk_level` low; `risk_mitigation` none.", text)

    def test_each_condition_alone_puts_an_item_on_with_its_signal_value_and_limit(self):
        cases = [
            (dict(acceptance_criteria="1"), "  - Too few acceptance criteria. Signal `acceptance_criteria` is 1. Ready needs: at least 2. (`unclear`)"),
            (dict(acceptance_criteria="0"), "Signal `acceptance_criteria` is 0. Ready needs: at least 2."),
            (dict(open_questions="3"), "  - Open questions. Signal `open_questions` is 3. Ready needs: 0. (`unclear`)"),
            (dict(waits_on="DEP-01"), "  - It waits on something that is not done. Signal `waits_on` is DEP-01 (not done). Ready needs: nothing unfinished. (`blocked`)"),
            (dict(waits_on="DEP-02, DEP-01"), "Signal `waits_on` is DEP-01 (not done). Ready needs"),
            (dict(waits_on="RB-99"), "Signal `waits_on` is RB-99 (still in the backlog). Ready needs"),
            (dict(estimate_points="9"), "  - The estimate is above the limit. Signal `estimate_points` is 9. Ready needs: 8 or less. (`size`)"),
            (dict(estimate_points="8.5"), "Signal `estimate_points` is 8.5. Ready needs: 8 or less."),
            (dict(estimate_points="none"), "  - It has no estimate. Signal `estimate_points` is none. Ready needs: a number, 8 or less. (`size`)"),
            (dict(risk_level="medium"), "  - A medium risk with no mitigation written down. Signal `risk_level, risk_mitigation` is medium, none. Ready needs: low, or a mitigation written down. (`risk`)"),
            (dict(risk_level="high"), "A high risk with no mitigation written down. Signal `risk_level, risk_mitigation` is high, none."),
        ]
        for change, line in cases:
            text = self.agenda(item("RB-01", 1, **change), item("RB-99", 2))
            self.assertEqual(self.on(text)[0], "RB-01", change)
            self.assertIn(line, text)
            block = text.split("### 1. RB-01")[1].split("###")[0]
            self.assertEqual(block.count("  - "), 1, change)

    def test_the_edges_of_the_standard(self):
        for change in (dict(acceptance_criteria="2"), dict(estimate_points="8"), dict(estimate_points="0.5"), dict(estimate_points="0"), dict(waits_on="DEP-02"),
                       dict(risk_level="high", risk_mitigation="Released behind a switch, to staff first"),
                       dict(risk_level="high", risk_mitigation="Use a flag"),
                       dict(risk_level="low", risk_mitigation=None)):
            text = self.agenda(item("RB-01", 1, **change))
            self.assertEqual(self.ready(text), ["RB-01"], change)
            self.assertIn("Nothing needs refinement", text)

    def test_a_field_nobody_recorded_fails_its_condition_and_the_agenda_says_so(self):
        cases = [("acceptance_criteria", "The number of acceptance criteria is not recorded. Signal `acceptance_criteria` is not recorded.", "unclear"),
                 ("open_questions", "The number of open questions is not recorded. Signal `open_questions` is not recorded.", "unclear"),
                 ("waits_on", "What it waits on is not recorded. Signal `waits_on` is not recorded.", "blocked"),
                 ("estimate_points", "The estimate is not recorded. Signal `estimate_points` is not recorded.", "size"),
                 ("risk_level", "The risk level is not recorded. Signal `risk_level` is not recorded.", "risk")]
        for field, line, cls in cases:
            text = self.agenda(item("RB-01", 1, **{field: None}))
            self.assertEqual(self.on(text), ["RB-01"], field)
            self.assertIn(line, text)
            self.assertIn("(`%s`)" % cls, text)
        text = self.agenda(item("RB-01", 1, risk_level="medium", risk_mitigation=None))
        self.assertIn("Signal `risk_level, risk_mitigation` is medium, not recorded.", text)

    def test_a_mitigation_is_said_to_be_written_down_and_its_words_are_not_copied(self):
        text = self.agenda(item("RB-01", 1, risk_level="high", risk_mitigation="Call Jo Example on 555 0100 first", open_questions="1"))
        self.assertIn("`risk_level` high; `risk_mitigation` written down", text)
        self.assertNotIn("Jo Example", text)

    def test_the_description_is_not_read(self):
        text = self.agenda(item("RB-01", 1))
        self.assertEqual(self.ready(text), ["RB-01"])
        self.assertNotIn("DEP-09", text)
        self.assertNotIn("sentence of description", text)


class TheOrder(Base):
    def test_next_sprint_comes_before_later_whatever_the_reasons(self):
        text = self.agenda(item("RB-01", 1, planned_for="later", waits_on="DEP-01", risk_level="high", open_questions="2", estimate_points="none"),
                           item("RB-02", 2, estimate_points="13"))
        self.assertEqual(self.on(text), ["RB-02", "RB-01"])
        self.assertIn("- It is below RB-02 on `planned_for`: RB-02 is planned for next sprint and this for later.", text)

    def test_the_worst_reason_decides_in_the_stated_order(self):
        text = self.agenda(item("RB-01", 1, estimate_points="13"), item("RB-02", 2, open_questions="1"), item("RB-03", 3, risk_level="high"), item("RB-04", 4, waits_on="DEP-01"),
                           more=("--time-box", "240"))
        self.assertEqual(self.on(text), ["RB-04", "RB-03", "RB-02", "RB-01"])
        self.assertIn("- It is below RB-04 on the worst reason: RB-04 has `blocked` and this has `risk`, which comes after it.", text)
        self.assertIn("- It is below RB-03 on the worst reason: RB-03 has `risk` and this has `unclear`, which comes after it.", text)
        self.assertIn("- It is below RB-02 on the worst reason: RB-02 has `unclear` and this has `size`, which comes after it.", text)
        self.assertEqual(a.CLASSES, ("blocked", "risk", "unclear", "size"))

    def test_one_serious_reason_outranks_several_lesser_ones(self):
        text = self.agenda(item("RB-01", 1, acceptance_criteria="0", open_questions="4", estimate_points="none"), item("RB-02", 2, risk_level="medium"))
        self.assertEqual(self.on(text), ["RB-02", "RB-01"])

    def test_then_the_number_of_reasons_then_position(self):
        text = self.agenda(item("RB-01", 1, waits_on="DEP-01"), item("RB-02", 2, waits_on="DEP-01", estimate_points="13"), item("RB-03", 3, waits_on="DEP-01"),
                           more=("--time-box", "240"))
        self.assertEqual(self.on(text), ["RB-02", "RB-01", "RB-03"])
        self.assertIn("- It is below RB-02 on the number of reasons: RB-02 has 2 and this has 1.", text)
        self.assertIn("- It is below RB-01 on `position`: RB-01 is at 1 in the backlog and this at 3.", text)

    def test_reasons_are_counted_one_for_each_failed_condition_not_one_for_each_kind(self):
        text = self.agenda(item("RB-01", 1, open_questions="1"), item("RB-02", 2, open_questions="1", acceptance_criteria="1"), more=("--time-box", "240"))
        self.assertEqual(self.on(text), ["RB-02", "RB-01"])          # both are only `unclear`; RB-02 fails two conditions
        self.assertIn("- It is below RB-02 on the number of reasons: RB-02 has 2 and this has 1.", text)

    def test_every_unfinished_thing_an_item_waits_on_is_named(self):
        text = self.agenda(item("RB-01", 1, waits_on="DEP-01, DEP-02, DEP-03, RB-02"), item("RB-02", 2), outside=(("DEP-01", "not done"), ("DEP-02", "done"), ("DEP-03", "not done")))
        self.assertIn("Signal `waits_on` is DEP-01 (not done), DEP-03 (not done), RB-02 (still in the backlog). Ready needs", text)
        self.assertIn("`waits_on` DEP-01 (not done), DEP-02 (done), DEP-03 (not done), RB-02 (still in the backlog);", text)

    def test_a_risk_level_nobody_recorded_is_a_reason_even_with_a_mitigation_written(self):
        for mitigation in ("Released behind a switch, to staff first", "none", None):
            text = self.agenda(item("RB-01", 1, risk_level=None, risk_mitigation=mitigation))
            self.assertEqual(self.on(text), ["RB-01"], mitigation)
            self.assertIn("The risk level is not recorded. Signal `risk_level` is not recorded.", text)

    def test_ready_items_are_listed_by_position(self):
        text = self.agenda(item("RB-03", 3), item("RB-01", 1), item("RB-02", 2))
        self.assertEqual(self.ready(text), ["RB-01", "RB-02", "RB-03"])

    def test_what_the_run_prints_is_what_the_agenda_holds(self):
        self.write(backlog(*Pins.ITEMS))
        self.write("- RB-05: The support desk asked" + NL, self.pins)
        code, out = self.build("--pins", self.pins)
        self.assertIn("Backlog: backlog.md, 6 items. Ready and left off: 1. Needing refinement: 5.", out)
        self.assertIn("Time box: 60 minutes. On the agenda: 4, using 57 minutes. Left out for lack of time: 1.", out)
        self.assertEqual(re.findall(r"^  [0-9]\. (RB-[0-9]+)", out, re.M), self.on(self.read()))
        self.assertIn("  1. RB-05  unclear   7 min  (pinned)", out)

    def test_position_is_read_from_the_field_and_not_from_where_the_item_stands_in_the_file(self):
        one = self.agenda(item("RB-01", 9, open_questions="1"), item("RB-02", 3, open_questions="1"), item("RB-03", 5, open_questions="1"))
        self.assertEqual(self.on(one), ["RB-02", "RB-03", "RB-01"])
        two = self.agenda(item("RB-03", 5, open_questions="1"), item("RB-01", 9, open_questions="1"), item("RB-02", 3, open_questions="1"))
        self.assertEqual(self.on(two), ["RB-02", "RB-03", "RB-01"])
        self.assertEqual(one.split("## The agenda")[1], two.split("## The agenda")[1])

    def test_each_item_shows_what_put_it_in_its_position_and_every_signal(self):
        text = self.agenda(item("RB-07", 7, waits_on="DEP-01", open_questions="2"))
        self.assertIn("- What put it in this position: `planned_for` is next sprint; its worst reason is `blocked`; it has 2 reasons; `position` is 7.", text)
        self.assertIn("- Every signal recorded for it: `acceptance_criteria` 2; `open_questions` 2; `waits_on` DEP-01 (not done); `estimate_points` 8; `risk_level` low; `risk_mitigation` none.", text)
        block = text.split("### 1. RB-07")[1]
        self.assertLess(block.index("(`blocked`)"), block.index("(`unclear`)"))

    def test_the_agenda_states_the_standard_the_order_and_the_minutes(self):
        text = self.agenda(item("RB-01", 1, open_questions="1"))
        for words in ("## The readiness standard", "1. `acceptance_criteria` is at least 2.", "4. `estimate_points` is a number, and is 8 or less.",
                      "## The order and its weighting", "There are no points and nothing is added up.",
                      "2. The worst reason the item has, in this fixed order: `blocked` (waits on something that is not done), then `risk`",
                      "## The time box and the minutes", "The time box is 60 minutes.", "10 for `blocked`, 10 for `risk`, 5 for `unclear`, 10 for `size`, each counted once; and 2 more for",
                      "so too few", "It does not\n   judge whether they would lessen the risk.",
                      "No item is given more than 20.", "It did not read any description"):
            self.assertIn(words, text)


class TheTimeBox(Base):
    def test_the_minutes_of_each_kind_of_reason(self):
        cases = [(dict(waits_on="DEP-01"), "10 (blocked 10)"), (dict(risk_level="high"), "10 (risk 10)"), (dict(estimate_points="none"), "10 (size 10)"),
                 (dict(acceptance_criteria="1"), "5 (unclear 5)"), (dict(open_questions="1"), "7 (unclear 5 + 2 for each of 1 open question)"),
                 (dict(open_questions="3", acceptance_criteria="0"), "11 (unclear 5 + 2 for each of 3 open questions)"),
                 (dict(open_questions="1", risk_level="high"), "17 (risk 10; unclear 5 + 2 for each of 1 open question = 17)"),
                 (dict(waits_on="DEP-01", risk_level="high"), "20 (blocked 10; risk 10 = 20)"),
                 (dict(waits_on="DEP-01", risk_level="high", estimate_points="9"), "20 (blocked 10; risk 10; size 10 = 30, held to the most any item is given, 20)"),
                 (dict(open_questions="9"), "20 (unclear 5 + 2 for each of 9 open questions = 23, held to the most any item is given, 20)")]
        for change, words in cases:
            text = self.agenda(item("RB-01", 1, **change))
            self.assertIn("- Minutes: %s. Running total:" % words, text)

    def test_items_are_taken_in_order_until_one_does_not_fit_and_none_is_moved_up(self):
        items = [item("RB-01", 1, waits_on="DEP-01", risk_level="high"), item("RB-02", 2, waits_on="DEP-01", estimate_points="9"), item("RB-03", 3, waits_on="DEP-01"),
                 item("RB-04", 4, risk_level="high", open_questions="1"), item("RB-05", 5, acceptance_criteria="1"), item("RB-06", 6)]
        text = self.agenda(*items)
        self.assertEqual(self.on(text), ["RB-01", "RB-02", "RB-03"])          # 20 + 20 + 10 = 50; the next needs 17
        self.assertEqual(self.left(text), ["RB-04", "RB-05"])                  # RB-05 needs 5 and would fit, and is not moved up
        self.assertIn("10 minutes of the time box are not used: The next item needs 17.", text)
        self.assertIn("| Minutes used, of 60 | 50 |", text)
        self.assertIn("- RB-04 · An item. Number 4 of the items needing refinement. 17 minutes. Worst reason `risk`. Planned for next sprint. Reasons: `risk_level, risk_mitigation` is high, none; `open_questions` is 1.", text)
        self.assertEqual(self.ready(text), ["RB-06"])
        self.assertEqual(sorted(self.on(text) + self.left(text) + self.ready(text)), ["RB-0%d" % n for n in range(1, 7)])

    def test_an_item_that_fills_the_box_exactly_is_on(self):
        items = [item("RB-0%d" % n, n, waits_on="DEP-01", risk_level="high") for n in (1, 2, 3)] + [item("RB-04", 4, acceptance_criteria="1")]
        text = self.agenda(*items)
        self.assertEqual(self.on(text), ["RB-01", "RB-02", "RB-03"])
        self.assertIn("| Minutes used, of 60 | 60 |", text)
        self.assertIn("The time box is full. The next item needs 5.", text)
        text = self.agenda(*items, more=("--time-box", "59"))
        self.assertEqual(self.on(text), ["RB-01", "RB-02"])
        self.assertIn("19 minutes of the time box are not used: The next item needs 20.", text)
        text = self.agenda(*items, more=("--time-box", "65"))
        self.assertEqual(self.on(text), ["RB-01", "RB-02", "RB-03", "RB-04"])
        self.assertIn("Nothing. Every item that needs refinement is on the agenda.", text)

    def test_the_running_total_and_the_counts(self):
        text = self.agenda(item("RB-01", 1, waits_on="DEP-01"), item("RB-02", 2, open_questions="1"), item("RB-03", 3))
        self.assertIn("| 1 | RB-01 | blocked | 1 | 10 | 10 |", text)
        self.assertIn("| 2 | RB-02 | unclear | 1 | 7 | 17 |", text)
        for row in ("| Items in the backlog | 3 |", "| Ready, so left off | 1 |", "| Needing refinement | 2 |", "| On the agenda | 2 |", "| Left out for lack of time | 0 |"):
            self.assertIn(row, text)

    def test_a_time_box_out_of_range_is_refused(self):
        self.write(backlog(item("RB-01", 1)))
        for box in ("4", "241", "0", "-5"):
            code, out = self.build("--time-box", box)
            self.assertEqual(code, 1)
            self.assertIn("the time box is from 5 to 240 minutes", out)

    def test_nothing_fits(self):
        text = self.agenda(item("RB-01", 1, waits_on="DEP-01"), more=("--time-box", "5"))
        self.assertEqual(self.on(text), [])
        self.assertEqual(self.left(text), ["RB-01"])


class Pins(Base):
    ITEMS = [item("RB-01", 1, waits_on="DEP-01", risk_level="high"), item("RB-02", 2, waits_on="DEP-01", estimate_points="9"), item("RB-03", 3, waits_on="DEP-01"),
             item("RB-04", 4, risk_level="high"), item("RB-05", 5, open_questions="1"), item("RB-06", 6)]

    def pinned(self, *pins, more=()):
        self.write("# Pins" + NL + NL + NL.join("- %s: %s" % p for p in pins) + NL, self.pins)
        self.write(backlog(*self.ITEMS))
        return self.build("--pins", self.pins, *more)

    def test_a_pinned_item_goes_first_and_the_effect_on_the_rest_is_shown(self):
        plain = self.agenda(*self.ITEMS)
        self.assertEqual(self.on(plain), ["RB-01", "RB-02", "RB-03", "RB-04"])
        self.assertNotIn("PINNED", plain)
        self.assertNotIn("## What the pins changed", plain)
        code, out = self.pinned(("RB-05", "The support desk asked"))
        self.assertEqual(code, 0, out)
        text = self.read()
        self.assertEqual(self.on(text), ["RB-05", "RB-01", "RB-02", "RB-03"])
        self.assertIn("| 1 | RB-05 (pinned) | unclear | 1 | 7 | 7 |", text)
        self.assertIn("- PINNED by the team: \"The support desk asked\". Without the pin it would be number 5 of the items needing refinement.", text)
        self.assertIn("- The pin put it here. What its signals alone give: `planned_for` is next sprint; its worst reason is `unclear`", text)
        for row in ("- On the agenda without the pins: RB-01, RB-02, RB-03, RB-04.", "- On the agenda with them: RB-05, RB-01, RB-02, RB-03.",
                    "- Brought on by the pins: RB-05.", "- PUSHED OUT of the time box by the pins: RB-04.", "- Minutes used without the pins: 60. With them: 57."):
            self.assertIn(row, text)
        self.assertEqual(self.left(text), ["RB-04"])
        self.assertNotIn("It is below RB-05", text)
        self.assertIn("- It is below RB-01 on", text)
        self.assertIn("- pins_sha256: `%s`" % hashlib.sha256(self.raw(self.pins)).hexdigest(), text)

    def test_pins_that_fill_the_box_exactly_are_accepted_and_the_comparison_uses_the_time_box_given(self):
        code, out = self.pinned(("RB-01", "One"), ("RB-02", "Two"), ("RB-03", "Three"), ("RB-04", "Four"))
        self.assertEqual(code, 0, out)
        self.assertEqual(self.on(self.read()), ["RB-01", "RB-02", "RB-03", "RB-04"])
        code, out = self.pinned(("RB-05", "The support desk asked"), more=("--time-box", "30"))
        self.assertEqual(code, 0, out)
        text = self.read()
        self.assertEqual(self.on(text), ["RB-05", "RB-01"])
        self.assertIn("- On the agenda without the pins: RB-01.", text)
        self.assertIn("- Minutes used without the pins: 20. With them: 27.", text)

    def test_two_pins_keep_the_order_of_the_pins_file(self):
        code, out = self.pinned(("RB-05", "First this"), ("RB-03", "Then this"))
        self.assertEqual(code, 0, out)
        self.assertEqual(self.on(self.read()), ["RB-05", "RB-03", "RB-01", "RB-02"])
        code, out = self.pinned(("RB-01", "It is first anyway"))
        self.assertIn("- PUSHED OUT of the time box by the pins: nothing.", self.read())
        self.assertIn("- Brought on by the pins: nothing.", self.read())

    def test_pins_that_are_refused(self):
        for pins, words in (((("RB-06", "We like it"),), "RB-06 is pinned and meets the readiness standard"),
                            ((("RB-77", "Not there"),), "RB-77 is pinned and is not an item of the backlog"),
                            ((("DEP-01", "A dependency"),), "DEP-01 is pinned and is not an item of the backlog"),
                            ((("RB-05", "Once"), ("RB-05", "Twice")), "RB-05 is pinned twice"),
                            ((("RB-05", "Why | not `this`"),), "is not exactly `- ID: why`"),
                            ((("RB-01", "One"), ("RB-02", "Two"), ("RB-03", "Three"), ("RB-04", "Four"), ("RB-05", "Five")), "the pinned items need 67 minutes and the time box is 60")):
            code, out = self.pinned(*pins)
            self.assertEqual(code, 1, pins)
            self.assertIn(words, out)
            self.assertFalse(os.path.exists(self.out))
        for text, words in ((" - RB-05: indented" + NL, "is not exactly `- ID: why`"), ("* RB-05: a star" + NL, "is not exactly `- ID: why`"), ("-RB-05: no space" + NL, "is not exactly `- ID: why`"),
                            ("# Pins" + NL + NL + "Nothing pinned this week." + NL, "was given as the pins file and pins nothing"), ("", "was given as the pins file and pins nothing")):
            self.write(text, self.pins)
            self.write(backlog(*self.ITEMS))
            code, out = self.build("--pins", self.pins)
            self.assertEqual(code, 1, text)
            self.assertIn(words, out)
            self.assertFalse(os.path.exists(self.out))
        self.write(backlog(*self.ITEMS))
        code, out = self.build("--pins", os.path.join(self.dir, "no-such.md"))
        self.assertIn("the pins file no-such.md could not be read", out)


class TheSameInTheSameOut(Base):
    def test_two_runs_give_the_same_bytes_and_the_run_says_their_checksum(self):
        self.write(backlog(*Pins.ITEMS))
        code, out1 = self.build()
        one = self.raw(self.out)
        os.remove(self.out)
        code, out2 = self.build()
        two = self.raw(self.out)
        self.assertEqual(one, two)
        self.assertEqual(out1, out2)
        self.assertIn("Agenda sha256: %s" % hashlib.sha256(one).hexdigest(), out1)
        self.assertIn("- backlog_sha256: `%s`" % hashlib.sha256(self.raw(self.backlog)).hexdigest(), one.decode("utf-8"))

    def test_the_program_reads_no_clock_uses_no_chance_and_no_network(self):
        with open(a.__file__, encoding="utf-8") as f:
            source = f.read()
        imported = sorted(set(re.findall(r"^(?:import|from) ([a-z_.]+)", source, re.M)))
        self.assertEqual(imported, ["argparse", "fractions", "hashlib", "os", "re", "sys"])
        for word in ("time(", "datetime", "random", "socket", "urllib", "subprocess", "os.system", "os.environ", "getenv"):
            self.assertNotIn(word, source)

    def test_the_real_files_are_what_the_program_gives_for_the_real_backlog(self):
        shutil.copy(os.path.join(REAL, "backlog.md"), self.backlog)
        shutil.copy(os.path.join(REAL, "pins.md"), self.pins)
        self.assertEqual(self.build()[0], 0)
        self.assertEqual(self.read(), self.read(os.path.join(REAL, "agenda.md")))
        os.remove(self.out)
        self.assertEqual(self.build("--pins", self.pins)[0], 0)
        self.assertEqual(self.read(), self.read(os.path.join(REAL, "agenda-pinned.md")))

    def test_the_real_backlog_is_what_the_quest_asks_for(self):
        got = a.read_backlog(os.path.join(REAL, "backlog.md"))
        self.assertGreaterEqual(len(got["items"]), 15)
        result = a.plan(got, [], 60)
        self.assertGreaterEqual(len(result["ready"]), 3)
        kinds = {a.classes_of(i["reasons"])[0] for i in result["needing"]}
        self.assertEqual(kinds, set(a.CLASSES))
        self.assertTrue(any(r["value"] == a.NOT_RECORDED for i in result["needing"] for r in i["reasons"]))


class WhatIsRefused(Base):
    def test_backlogs_that_are_refused(self):
        good = item("RB-01", 1)
        cases = [
            (backlog(good.replace("- open_questions: 0", "- open_questions: two")), "open_questions is 'two', which is not a whole number"),
            (backlog(good.replace("- open_questions: 0", "- open_questions: -1")), "open_questions is '-1'"),
            (backlog(good.replace("- estimate_points: 8", "- estimate_points: big")), "estimate_points is 'big'"),
            (backlog(good.replace("- estimate_points: 8", "- estimate_points: 1e9")), "estimate_points is '1e9'"),
            (backlog(good.replace("- risk_level: low", "- risk_level: Low")), "risk_level is 'Low'"),
            (backlog(good.replace("- risk_mitigation: none", "- risk_mitigation: tbd")), "risk_mitigation is too short to be a mitigation"),
            (backlog(good.replace("- risk_mitigation: none", "- risk_mitigation: A switch")), "risk_mitigation is too short to be a mitigation"),
            (backlog(good.replace("- risk_mitigation: none", "- risk_mitigation: Use a fla")), "risk_mitigation is too short to be a mitigation"),
            (backlog(good.replace("- risk_mitigation: none", "- risk_mitigation: none so far")), "begins with a word that says there is none"),
            (backlog(good.replace("- risk_mitigation: none", "- risk_mitigation: Not applicable here")), "begins with a word that says there is none"),
            (backlog(good.replace("- risk_mitigation: none", "- risk_mitigation: to be decided")), "begins with a word that says there is none"),
            (backlog(good.replace("- risk_mitigation: none", "- risk_mitigation: N/A for this one")), "begins with a word that says there is none"),
            (backlog(good.replace("- risk_level: low", "-risk_level: high\n- risk_level: low")), "is not exactly `- name: value`"),
            (backlog(good.replace("- open_questions: 0", "-\topen_questions: 1\n- open_questions: 0")), "is not exactly `- name: value`"),
            (backlog(good.replace("- open_questions: 0", "+ open_questions: 1\n- open_questions: 0")), "is not exactly `- name: value`"),
            (backlog(good.replace("- open_questions: 0", "> - open_questions: 1\n- open_questions: 0")), "is not exactly `- name: value`"),
            (backlog(good.replace("- open_questions: 0", "Open_questions: 3")), "is not exactly `- name: value`"),
            (backlog(good.replace("- open_questions: 0", "open_questions : 3")), "is not exactly `- name: value`"),
            (backlog(good.replace("A sentence of description", "- A sentence of description")), "is not exactly `- name: value`"),
            (backlog(good, "## Later items" + NL + NL + item("RB-02", 2, open_questions="1")), "a section the backlog does not have"),
            (backlog(good, "## Items" + NL + NL + item("RB-02", 2)), "that section is in the backlog twice"),
            (item("RB-05", 5, open_questions="1") + NL + backlog(good), "an item's heading stands before `## Outside dependencies` and `## Items`"),
            (backlog(good, "<!--" + NL + item("RB-02", 2, open_questions="1") + NL + "-->"), "a comment mark"),
            (backlog(good.replace("- planned_for: next sprint", "- planned_for: soon")), "planned_for is 'soon'"),
            (backlog(good.replace("- planned_for: next sprint\n", "")), "position and planned_for are needed to order anything"),
            (backlog(good.replace("- position: 1\n", "")), "position and planned_for are needed to order anything"),
            (backlog(good, item("RB-02", 1)), "position 1 is also the position of RB-01"),
            (backlog(good, good), "RB-01 is in the backlog twice"),
            (backlog(good, item("DEP-01", 2)), "DEP-01 is in the backlog twice"),
            (backlog(good.replace("- waits_on: none", "- waits_on: DEP-07")), "waits_on names 'DEP-07', which is neither another item nor an outside dependency"),
            (backlog(good.replace("- waits_on: none", "- waits_on: RB-01")), "waits_on names 'RB-01'"),
            (backlog(good.replace("- waits_on: none", "- waits_on: DEP-01, DEP-01")), "waits_on names the same thing twice"),
            (backlog(good.replace("- waits_on: none", "- waits_on: none\n- waits_on: DEP-01")), "RB-01 gives waits_on twice"),
            (backlog(good.replace("- waits_on: none", "- waits_on:")), "is not exactly `- name: value`"),
            (backlog(good.replace("- waits_on: none", "- blocked_by: none")), "RB-01 has a field called 'blocked_by'"),
            (backlog(good.replace("- waits_on: none", "- Waits_On: none")), "is not exactly `- name: value`"),
            (backlog(good.replace("- waits_on: none", "waits_on: none")), "is not exactly `- name: value`"),
            (backlog(good.replace("- waits_on: none", "  - waits_on: none")), "is not exactly `- name: value`"),
            (backlog(good.replace("### RB-01 · An item", "### RB-01 · An item | `x`")), "a heading is not `### ID · Title`"),
            (backlog(good.replace("### RB-01 · An item", "### rb1 · An item")), "a heading is not `### ID · Title`"),
            (backlog(good.replace("### RB-01 · An item", "### RB-01")), "a heading is not `### ID · Title`"),
            (backlog(good.replace("### RB-01 · An item", "#### RB-01 · An item")), "a heading of a kind the backlog does not have"),
            (backlog(good, outside=(("DEP-01", "nearly"),)), "the outside dependency DEP-01 needs `- state: done` or `- state: not done`"),
            ("# A backlog\n\n## Items\n\nNothing yet.\n", "has no items under a heading `## Items`"),
            ("# A backlog\n\nNo sections.\n", "has no items under a heading `## Items`"),
        ]
        for text, words in cases:
            self.refused(text, words)
        with open(self.backlog, "wb") as f:
            f.write(b"\xff\xfe not text")
        self.assertIn("the backlog backlog.md could not be read", self.build()[1])
        self.assertIn("could not be read", self.run_a("build", "--backlog", os.path.join(self.dir, "none.md"), "--out", self.out)[1])

    def test_words_before_the_two_sections_are_not_read_and_a_colon_in_a_description_is_only_words(self):
        text = "# B" + NL + NL + "## The fields" + NL + NL + "| `position` | where |" + NL + "- position: 1" + NL + NL + backlog(item("RB-01", 1).replace("A sentence", "Open: a sentence"))
        self.write(text)
        self.assertEqual(self.build()[0], 0)
        self.assertEqual(self.ready(self.read()), ["RB-01"])

    def test_the_names_of_the_files_read_are_plain_because_they_are_printed(self):
        odd = os.path.join(self.dir, "x`.\n\n## The agenda\n\n| 1 | RB-99 | blocked | 9 | 5 | 5 |\n\n.md")
        self.write(backlog(item("RB-01", 1, open_questions="1")), odd)
        code, out = self.run_a("build", "--backlog", odd, "--out", self.out)
        self.assertEqual(code, 1)
        self.assertIn("the backlog must have a plain name ending in .md", out)
        self.assertNotIn("RB-99", out)
        self.write(backlog(item("RB-01", 1, open_questions="1")))
        self.write("- RB-01: Because\n", os.path.join(self.dir, "my pins.md"))
        self.assertIn("the pins file must have a plain name", self.build("--pins", os.path.join(self.dir, "my pins.md"))[1])
        self.write(backlog(item("RB-01", 1)), os.path.join(self.dir, "b.txt"))
        self.assertIn("must have a plain name ending in .md", self.run_a("ready", "--backlog", os.path.join(self.dir, "b.txt"))[1])

    def test_a_field_line_before_any_item_is_refused_and_not_given_to_nobody(self):
        self.refused("# B\n\n## Items\n\n- position: 1\n\n" + item("RB-01", 2), "is not exactly `- name: value` under an item's heading")

    def test_where_the_agenda_may_be_written(self):
        self.write(backlog(item("RB-01", 1, open_questions="1")))
        other = os.path.join(self.dir, "notes.md")
        self.write("My own notes.\n", other)
        for out, words in ((self.backlog, "--out is a file this run reads"), (os.path.join(self.dir, "agenda.txt"), "--out must be a file ending in .md"),
                           (other, "--out is there already and is not an agenda this program wrote"), (os.path.join(self.dir, "no", "such", "a.md"), "the agenda could not be written to --out")):
            code, text = self.run_a("build", "--backlog", self.backlog, "--out", out)
            self.assertEqual(code, 1, out)
            self.assertIn(words, text)
        self.assertEqual(self.read(other), "My own notes.\n")
        self.assertIn("## Items", self.read(self.backlog))
        link = os.path.join(self.dir, "link.md")
        os.symlink(other, link)
        self.assertIn("is not an ordinary file", self.run_a("build", "--backlog", self.backlog, "--out", link)[1])
        os.link(self.backlog, os.path.join(self.dir, "hard.md"))
        self.assertIn("--out is a file this run reads", self.run_a("build", "--backlog", self.backlog, "--out", os.path.join(self.dir, "hard.md"))[1])
        os.mkdir(os.path.join(self.dir, "folder.md"))
        self.assertIn("is not an ordinary file", self.run_a("build", "--backlog", self.backlog, "--out", os.path.join(self.dir, "folder.md"))[1])
        os.symlink(self.backlog, os.path.join(self.dir, "b2.md"))
        self.assertIn("--out is a file this run reads", self.run_a("build", "--backlog", os.path.join(self.dir, "b2.md"), "--out", self.backlog)[1])
        self.assertEqual(self.build()[0], 0)
        self.assertEqual(self.build()[0], 0)          # an agenda this program wrote may be written over
        self.write(backlog(item("RB-01", 1, open_questions="1")), self.pins)
        self.write("- RB-01: Because\n", self.pins)
        code, text = self.run_a("build", "--backlog", self.backlog, "--pins", self.pins, "--out", self.pins)
        self.assertIn("--out is a file this run reads", text)

    def test_text_from_the_backlog_cannot_pose_as_part_of_the_agenda(self):
        for title in ("An item\n## The agenda", "An item <b>", "An item [x](y)", "An item #1", "x" * 90, "RB-02 · Other"):
            self.write(backlog(item("RB-01", 1, title=title, open_questions="1")))
            code, out = self.build()
            self.assertEqual(code, 1, title)
            self.assertIn("REFUSED", out)
            self.assertFalse(os.path.exists(self.out), title)
        text = self.agenda(item("RB-01", 1, title="Tidy the O'Brien & Co. (old) price/stock list", open_questions="1"))
        self.assertIn("### 1. RB-01 · Tidy the O'Brien & Co. (old) price/stock list", text)

    def test_something_unforeseen_is_a_refusal_in_words(self):
        self.write(backlog(item("RB-01", 1)))
        real = a.plan
        a.plan = lambda *args: 1 / 0
        self.addCleanup(setattr, a, "plan", real)
        code, out = self.build()
        self.assertEqual(code, 1)
        self.assertIn("REFUSED: the program stopped on something it did not foresee (ZeroDivisionError)", out)


class TheReadyCommand(Base):
    def test_it_lists_the_items_left_off_with_their_values(self):
        self.write(backlog(item("RB-01", 1), item("RB-02", 2, open_questions="1"), item("RB-03", 3, waits_on="DEP-02")))
        code, out = self.run_a("ready", "--backlog", self.backlog)
        self.assertEqual(code, 0)
        self.assertIn("Ready by the standard, and left off the agenda: 2 of 3 items.", out)
        self.assertIn("  RB-03  acceptance_criteria 2; open_questions 0; waits_on DEP-02 (done); estimate_points 8; risk_level low; risk_mitigation none", out)
        self.assertNotIn("RB-02", out)
        self.assertEqual(os.listdir(self.dir), ["backlog.md"])


if __name__ == "__main__":
    unittest.main()
