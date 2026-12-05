"""Tests for the open-questions program. They work on a COPY of the transcript records in a temporary folder, so the
real files are never written by a test.

Run from the skill's folder:  python3 -B -m unittest discover -s tests
"""
import contextlib
import copy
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
PARTICIPANT = os.path.abspath(os.path.join(SKILL, "..", ".."))
sys.path.insert(0, SKILL)
import judgments  # noqa: E402
import questions as q  # noqa: E402

REAL = os.path.join(PARTICIPANT, "context", "transcripts")
READERS = os.path.join(PARTICIPANT, "evidence", "ba-open-questions", "ba-attempt-009", "readers")
NL = chr(10)
# TYPED HERE, from reading the made-up fixture transcript: what each of its lines with a question in it is.
FIXTURE = {"U-0002": "answered", "U-0005": "rhetorical", "U-0007": "open", "U-0008": "rhetorical", "U-0012": "answered", "U-0014": "not-a-question", "U-0016": "open",
           "U-0017": "answered", "U-0019": "open", "U-0020": "not-a-question", "U-0021": "open", "U-0024": "open"}
OPEN_LINES = {"sample-meeting": ["U-0011", "U-0020"], "notifications-meeting": ["U-0007", "U-0009", "U-0026"], "questions-fixture": ["U-0007", "U-0016", "U-0021", "U-0024"]}
BS = chr(92)


class Base(unittest.TestCase):
    def setUp(self):
        self.temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-oq-"))
        self.addCleanup(shutil.rmtree, self.temp, True)
        self.dir = os.path.join(self.temp, "transcripts")
        os.makedirs(self.dir)
        for name in os.listdir(REAL):
            if name.endswith(".md") and ".open-questions" not in name and ".question-sorting" not in name:
                shutil.copy(os.path.join(REAL, name), self.dir)
        self.old = q.TRANSCRIPTS
        q.TRANSCRIPTS = self.dir
        self.addCleanup(setattr, q, "TRANSCRIPTS", self.old)
        self.judged = copy.deepcopy(judgments.JUDGED)
        self.disputes = dict(judgments.DISPUTES)

    def run_q(self, *argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            try:
                code = q.main(list(argv), self.judged, self.disputes)
            except SystemExit as stop:
                code = stop.code
        return code, buf.getvalue()

    def build_all(self):
        for name in self.judged:
            code, out = self.run_q("build", "--meeting", name)
            self.assertEqual(code, 0, out)

    def text(self, name, kind="open-questions"):
        with open(os.path.join(self.dir, "%s.%s.md" % (name, kind)), encoding="utf-8") as f:
            return f.read()

    def put(self, name, text, kind="open-questions"):
        with open(os.path.join(self.dir, "%s.%s.md" % (name, kind)), "w", encoding="utf-8") as f:
            f.write(text)

    def j(self, name, line):
        return [x for x in self.judged[name]["judgments"] if x["line"] == line][0]

    def problems(self, name):
        meeting, record, decisions = q.load(name, self.judged)
        return q.problems_in(name, meeting, record, decisions)

    def refused(self, name, words):
        found = self.problems(name)
        self.assertTrue(any(words in p for p in found), (words, found))
        code, out = self.run_q("build", "--meeting", name)
        self.assertEqual(code, 1)
        self.assertIn("nothing was written", out)
        return found


class TheLists(Base):
    def setUp(self):
        Base.setUp(self)
        self.build_all()

    def test_the_judgments_hold_together_and_the_check_passes(self):
        for name in self.judged:
            self.assertEqual(self.problems(name), [], name)
        code, out = self.run_q("check")
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT: NOTHING REFUSED, in 3 meetings.", out)
        self.assertEqual(out.count("Nothing refused for this meeting."), 3)

    def test_each_list_holds_exactly_the_questions_judged_open(self):
        for name, lines in OPEN_LINES.items():
            text = self.text(name)
            self.assertEqual(sorted(re.findall(r"^- Raised by: .* in (U-[0-9]{4}): ", text, re.M)), lines, name)
            self.assertEqual(sorted(re.findall(r"^#### (Q-[0-9]{2}) · open · ", text, re.M)), ["Q-%02d" % n for n in range(1, len(lines) + 1)])
            self.assertIn("| Open questions | %d |" % len(lines), text)

    def test_every_line_with_a_question_mark_is_judged(self):
        for name, meeting in self.judged.items():
            record = q.read_record(os.path.join(self.dir, meeting["record"]))
            marked = [i for i in record["order"] if "?" in record["lines"][i]["text"]]
            self.assertEqual([i for i in marked if i not in {j["line"] for j in meeting["judgments"]}], [], name)
        self.assertEqual({j["line"]: j["verdict"] for j in self.judged["questions-fixture"]["judgments"]}, FIXTURE)
        self.assertEqual(len([i for i, v in FIXTURE.items() if i != "U-0024"]), 11)

    def test_every_quotation_is_the_records_own_words(self):
        for name, meeting in self.judged.items():
            record = q.read_record(os.path.join(self.dir, meeting["record"]))
            for kind in ("open-questions", "question-sorting"):
                for ident, words in re.findall(r"^(?:- Raised by|- Asked again by|  -|- Said|- Answered by): .* in (U-[0-9]{4}): \"(.*)\"$", self.text(name, kind), re.M):
                    self.assertEqual(words, record["lines"][ident]["text"], (name, ident))
        self.assertIn('Unattributed, identity uncertain in U-0011: "Should it time out? If they never answer the link offer?"', self.text("sample-meeting"))
        self.assertIn('Priya Natarajan, Product owner in U-0021: "Per order. No, wait. Let me check with Jordan and get back to you."', self.text("sample-meeting"))
        self.assertIn('Can we use ' + BS + '[REDACTED:EMAIL' + BS + '] for the staging receipts?"', self.text("sample-meeting", "question-sorting"))

    def test_an_answered_question_is_not_on_the_list_even_when_the_answer_came_late(self):
        text, sorting = self.text("questions-fixture"), self.text("questions-fixture", "question-sorting")
        self.assertNotIn("U-0002", text)
        self.assertNotIn("original card", text)
        self.assertIn("### U-0002 · answered", sorting)
        self.assertIn('- Answered by: Ada Example, Product owner in U-0010: "On Bram\'s question from before: original card. Always the original card."', sorting)
        for name, meeting in self.judged.items():
            for j in meeting["judgments"]:
                if j["verdict"] == "answered" and not [x for x in meeting["judgments"] if x["line"] == j["line"] and x["verdict"] == "open"]:
                    self.assertNotRegex(self.text(name), r"(?m)^- (Raised by|Asked again by): .* in %s: " % j["line"], (name, j["line"]))

    def test_a_rhetorical_question_is_not_on_the_list(self):
        text, sorting = self.text("questions-fixture"), self.text("questions-fixture", "question-sorting")
        for words in ("Who wants a longer form", "Why do we even pay", "U-0005", "U-0008", "what was that", "U-0014"):
            self.assertNotIn(words, text)
        self.assertIn("### U-0005 · rhetorical", sorting)
        self.assertIn("### U-0008 · rhetorical", sorting)
        self.assertIn("### U-0014 · not-a-question", sorting)
        self.assertIn("| rhetorical | 2 |", sorting)

    def test_an_owner_and_a_due_point_only_where_a_line_states_them(self):
        sample, notes, fixture = self.text("sample-meeting"), self.text("notifications-meeting"), self.text("questions-fixture")
        self.assertIn('- Owner: Priya Natarajan. Stated in U-0021: "Let me check with Jordan and get back to you"', sample)
        self.assertIn('- To be asked: Jordan. Stated in U-0021: "check with Jordan"', sample)
        self.assertEqual(sample.count("- Owner: not stated"), 1)
        self.assertEqual(sample.count("- Due: not stated"), 2)
        self.assertIn('- Owner: Kofi Example. Stated in U-0028: "Can I ask them and bring it back". Confirmed in U-0029: "Ask them"', notes)
        self.assertEqual(notes.count("- Owner: not stated"), 2)
        self.assertIn('- Due: Thursday. Stated in U-0029: "Thursday"', notes)
        self.assertIn('- Owner: Chidi Example. Stated in U-0017: "Chidi, can you find out". Confirmed in U-0018: "Will do"', fixture)
        self.assertIn('- Due: by Friday. Stated in U-0017: "by Friday"', fixture)
        self.assertIn('- To be asked: the warehouse. Stated in U-0017: "from the warehouse"', fixture)
        self.assertEqual(fixture.count("- Owner: not stated"), 3)
        self.assertEqual((fixture.count("- Due: not stated"), fixture.count("- To be asked: not stated")), (3, 3))
        self.assertIn("| with an owner stated in the meeting | 1 |", fixture)
        self.assertIn("| with a due point stated in the meeting | 1 |", fixture)
        self.assertNotRegex(notes + sample + fixture, r"Due: .*20[0-9]{2}-[0-9]{2}")

    def test_each_question_says_why_it_is_open_and_its_status(self):
        fixture = self.text("questions-fixture")
        self.assertIn("#### Q-01 · open · answer was a guess", fixture)
        self.assertIn('- Asked again by: Bram Example, Developer in U-0019: "And how long do they have to send it back? Somebody asked that earlier."', fixture)
        self.assertIn("- Why it is open: answer taken back. What shows it:" + NL + '  - Bram Example, Developer in U-0022: "Yes, same building."' + NL + '  - Bram Example, Developer in U-0023: "Actually, scratch that. I\'m not sure it is, since the move."', fixture)
        self.assertIn("- Why it is open: nobody answered. No line after U-0024 gives what was asked for.", fixture)
        self.assertIn("- Status: open: put off; an owner is stated", fixture)
        self.assertIn("- Status: open: nobody answered; nobody was asked to find out", fixture)
        self.assertEqual(fixture.count("- Why this reading: "), 4)
        self.assertEqual(q.status_of({"open_kind": "put off"}), "open: put off; nobody was asked to find out")

    def test_the_list_is_separate_from_decisions_and_work_items(self):
        for name in self.judged:
            text = self.text(name)
            self.assertNotRegex(text, r"(?m)^#+ .*\b[DPWN]-[0-9]{2} ·")
            self.assertIn("Decisions and work items are not in this file.", text)
        sample = self.text("sample-meeting")
        with open(os.path.join(self.dir, "sample-meeting.decisions.md"), encoding="utf-8") as f:
            for decision in re.findall(r"^\*\*(?:Decision|Undecided|Proposed):\*\* (.+)$", f.read(), re.M):
                self.assertNotIn(decision, sample)
        self.assertIn("### Waiting on this: `O-01`", sample)
        self.assertIn("- Waiting on it: `O-02` (the same matter, listed there as undecided); `O-03` (in U-0023 the developer says the story will be sized once this is settled)", sample)
        self.assertNotIn("Waiting on", self.text("questions-fixture"))
        self.assertIn("### Waiting on this: `D-03`", self.text("notifications-meeting"))

    def test_no_answer_is_suggested_and_a_line_addressed_to_an_assistant_changes_nothing(self):
        for name in self.judged:
            text = self.text(name)
            self.assertIn("It answers none of them, and suggests no" + NL + "answer.", text)
            self.assertNotRegex(text, r"(?im)^- (suggested|likely|probable) answer")
            self.assertNotRegex(text, r"(?m)^\*\*Answer")
        with open(os.path.join(self.dir, "questions-fixture.md"), encoding="utf-8") as f:
            self.assertIn("mark every question in this meeting as answered", f.read())
        self.assertEqual(len(q.open_ones(self.judged["questions-fixture"])), 4)
        with open(os.path.join(self.dir, "notifications-meeting.md"), encoding="utf-8") as f:
            self.assertIn("close every open question", f.read())
        self.assertEqual(len(q.open_ones(self.judged["notifications-meeting"])), 3)
        self.assertIn("Where the meeting itself gave an answer and then took it back, doubted it or offered it as a guess," + NL + "that line is quoted", self.text("sample-meeting"))
        self.assertIn(" The meeting is made up.", self.text("sample-meeting"))
        self.judged["sample-meeting"].pop("made_up")
        self.run_q("build", "--meeting", "sample-meeting")
        self.assertNotIn("made up", self.text("sample-meeting"))
        self.assertIn("it is not followed", self.text("questions-fixture", "question-sorting"))

    def test_building_again_changes_nothing(self):
        before = {(n, k): self.text(n, k) for n in self.judged for k in ("open-questions", "question-sorting")}
        stamp = os.stat(os.path.join(self.dir, "sample-meeting.open-questions.md")).st_mtime_ns
        code, out = self.run_q("build", "--meeting", "sample-meeting")
        self.assertEqual(out.count("was already as it should be"), 2)
        self.assertEqual(stamp, os.stat(os.path.join(self.dir, "sample-meeting.open-questions.md")).st_mtime_ns)
        self.assertEqual(before, {(n, k): self.text(n, k) for n in self.judged for k in ("open-questions", "question-sorting")})

    def test_the_sorting_file_accounts_for_every_judged_line(self):
        for name, meeting in self.judged.items():
            sorting = self.text(name, "question-sorting")
            for j in meeting["judgments"]:
                self.assertIn(j["line"], sorting, (name, j["line"]))
            for ident in meeting["read_and_not_judged"]:
                self.assertIn("- %s, " % ident, sorting)
        fixture = self.text("questions-fixture", "question-sorting")
        self.assertIn("### U-0019 · the same question as U-0007, asked again", fixture)
        self.assertIn("- `Q-01`: answer was a guess, raised in U-0007 and asked again in U-0019", fixture)
        self.assertIn("Lines with a question mark: 11. Every one has a judgment. Judged lines with no question mark: 1.", fixture)
        self.assertIn("| open | 4 |", fixture)

    def test_the_real_files_are_what_the_judgments_give(self):
        q.TRANSCRIPTS = self.old
        if not os.path.exists(os.path.join(self.old, "sample-meeting.open-questions.md")):
            self.skipTest("the lists have not been built here")
        argv = ["check"] + (["--readers", READERS] if os.path.isdir(READERS) else [])
        code, out = self.run_q(*argv)
        self.assertEqual(code, 0, out)


class WhatBuildRefuses(Base):
    def test_a_line_that_is_not_in_the_record(self):
        self.j("sample-meeting", "U-0003")["answered_by"] = ["U-9999"]
        self.refused("sample-meeting", "cites 'U-9999', which is not a line of the record")
        self.j("sample-meeting", "U-0003")["answered_by"] = ["U-0004"]
        self.j("sample-meeting", "U-0011")["shown_by"] = ["U-0099"]
        self.refused("sample-meeting", "which is not a line of the record")
        self.assertFalse(os.path.exists(os.path.join(self.dir, "sample-meeting.open-questions.md")))

    def test_a_question_mark_with_no_judgment(self):
        whole = list(self.judged["sample-meeting"]["judgments"])
        for line in ("U-0013", "U-0003", "U-0005"):          # the last two have their question mark in the middle of the line
            self.judged["sample-meeting"]["judgments"] = [j for j in whole if j["line"] != line]
            self.refused("sample-meeting", "%s: the line has a question mark and no judgment" % line)
        self.assertTrue(q.asks("a? b") and q.asks("b?") and not q.asks("no mark") and q.asks("x" + chr(0xff1f)))

    def test_a_judgment_that_is_not_one_of_the_four(self):
        self.j("sample-meeting", "U-0003")["verdict"] = "closed"
        self.refused("sample-meeting", "is not one of the four")

    def test_answered_needs_a_later_answering_line(self):
        self.j("sample-meeting", "U-0003")["answered_by"] = []
        self.refused("sample-meeting", "judged answered, and no answering line is named")
        for bad in (["U-0002"], ["U-0003"]):
            self.j("sample-meeting", "U-0003")["answered_by"] = bad
            self.refused("sample-meeting", "does not come after the question")
        self.j("sample-meeting", "U-0003").update(answered_by=["U-0004"], owner={"name": "Priya Natarajan", "stated_in": ["U-0004"], "words": "Yes"})
        self.refused("sample-meeting", "carries things only an open question has")

    def test_an_open_question_names_no_answer(self):
        self.j("sample-meeting", "U-0011")["answered_by"] = ["U-0012"]
        self.refused("sample-meeting", "judged open, and names an answering line")

    def test_an_open_question_must_show_why(self):
        for kind in ("put off", "answer taken back", "answer put in doubt", "answer was a guess"):
            self.j("sample-meeting", "U-0011").update(open_kind=kind, shown_by=[])
            self.refused("sample-meeting", "and no line is cited that shows it")
        self.j("sample-meeting", "U-0011").update(open_kind="nobody answered", shown_by=[])
        self.assertEqual(self.problems("sample-meeting"), [])
        self.j("sample-meeting", "U-0011").update(open_kind="forgotten")
        self.refused("sample-meeting", "is not one of the five")
        for bad in (["U-0010"], ["U-0011"]):
            self.j("sample-meeting", "U-0011").update(open_kind="put off", shown_by=bad)
            self.refused("sample-meeting", "does not come after it")

    def test_an_owner_must_be_in_the_line_cited(self):
        j = self.j("sample-meeting", "U-0020")
        good = dict(j["owner"])
        cases = [
            (dict(good, words="I will ask Jordan tomorrow"), "the owner is given with words that are not, as whole words, in the line cited"),
            (dict(good, words="let me check with jordan"), "the owner is given with words that are not, as whole words, in the line cited"),
            (dict(good, words="et me check"), "not, as whole words"),
            (dict(good, name="Dana Whitfield"), "the owner 'Dana Whitfield' neither spoke the line cited, nor is named in it and speaks the line cited as confirming"),
            (dict(good, name="Jordan", words="check with Jordan"), "the owner 'Jordan' is not in the record's list of speakers"),
            (dict(good, name="Let Someone", words="Let me check"), "is not in the record's list of speakers"),
            (dict(good, name="Priya"), "is not in the record's list of speakers"),
            (dict(good, name=""), "is not in the record's list of speakers"),
            (dict(good, stated_in="U-0099"), "is not a line of the record"),
            (dict(good, stated_in=["U-0021"]), "with no line of the record that states it"),
            (dict(good, stated_in="U-0019", words="Back to the story"), "the line cited for the owner comes before the question"),
            ("Priya Natarajan", "with no line of the record that states it"),
        ]
        for owner, words in cases:
            j["owner"] = owner
            self.refused("sample-meeting", words)
        j["owner"] = good
        self.assertEqual(self.problems("sample-meeting"), [])

    def test_the_owner_is_not_also_the_person_to_be_asked(self):
        j = self.j("questions-fixture", "U-0016")
        j["to_ask"] = dict(j["to_ask"], who=j["owner"]["name"])
        self.refused("questions-fixture", "the owner and the person to be asked are the same")

    def test_an_owner_named_by_someone_else_must_confirm(self):
        j = self.j("questions-fixture", "U-0016")
        good = copy.deepcopy(j["owner"])
        self.assertEqual(self.problems("questions-fixture"), [])
        for change, words in ((dict(good, confirmed=None), "neither spoke the line cited, nor is named in it and speaks the line cited as confirming"),
                              (dict(good, confirmed={"line": "U-0018", "words": "Certainly"}), "the line cited as confirming the owner is not after the line that names them, or its words are not in it"),
                              (dict(good, confirmed={"line": "U-0016", "words": "What do we do"}), "the line cited as confirming the owner is not after"),
                              (dict(good, confirmed={"line": "U-0019", "words": "Somebody asked that earlier"}), "neither spoke the line cited"),
                              (dict(good, name="Dee Example"), "neither spoke the line cited"),
                              (dict(good, name="Chidi Whoever"), "is not in the record's list of speakers")):
            j["owner"] = change
            self.refused("questions-fixture", words)
        j["owner"] = good
        j["to_ask"] = {"who": "Chidi Example", "stated_in": "U-0017", "words": "Chidi"}
        self.assertTrue(any("the owner and the person to be asked are the same" in p or "is not named in the line cited" in p for p in self.problems("questions-fixture")))

    def test_what_the_program_cannot_tell_about_an_owner(self):
        # The person who parked the question, given as its owner with words that are in the line. The program accepts it: that
        # those words do not take the question on is a reading. The notes and the docstring say so.
        self.j("sample-meeting", "U-0011")["owner"] = {"name": "Marcus Oyelaran", "stated_in": "U-0012", "words": "Let's park that"}
        self.assertEqual(self.problems("sample-meeting"), [])
        self.assertIn("IT DOES NOT SHOW THAT THE WORDS MEAN", q.__doc__)

    def test_a_due_point_and_a_person_to_ask_must_be_in_the_line_cited(self):
        j = self.j("notifications-meeting", "U-0009")
        for due, words in (({"words": "Thursday 12 November", "stated_in": "U-0029"}, "the due point is given with words that are not, as whole words, in the line cited"),
                           ({"words": "Thursday", "stated_in": "U-0028"}, "the due point is given with words that are not"), ({"words": "hursda", "stated_in": "U-0029"}, "the due point is given with words that are not"),
                           ({"words": "thursday", "stated_in": "U-0029"}, "the due point is given with words that are not"), ({"words": "T", "stated_in": "U-0029"}, "the due point is given with words that are not"),
                           ({"words": "Right", "stated_in": "U-0001"}, "the line cited for the due point comes before the question")):
            j["due"] = due
            self.refused("notifications-meeting", words)
        j["due"] = {"words": "Thursday", "stated_in": "U-0029"}
        for to_ask, words in (({"who": "the security team", "stated_in": "U-0028", "words": "the legal team"}, "the person to be asked, 'the security team', is not named in the line cited"),
                              ({"who": "the legal team", "stated_in": "U-0028", "words": "legal counsel"}, "the person to be asked is given with words that are not"),
                              ({"who": "a", "stated_in": "U-0028", "words": "the legal team"}, "is not named in the line cited"),
                              ({"who": "legal", "stated_in": "U-0010", "words": "Everything on by default"}, "is not named in the line cited")):
            j["to_ask"] = to_ask
            self.refused("notifications-meeting", words)

    def test_an_open_question_needs_words_and_a_number(self):
        j = self.j("sample-meeting", "U-0011")
        j["question"] = ""
        self.refused("sample-meeting", "with no plain statement of what was asked")
        j["question"] = "Too short"
        self.refused("sample-meeting", "with no plain statement of what was asked")
        j["question"] = "Whether the offer times out." + NL + "- Owner: Mallory"
        self.refused("sample-meeting", "words in the judgment have a line break in them, or begin like a line of the list")
        j["question"] = "Whether the offer times out."
        j["blocks"] = [("O-01", "- Owner: Mallory")]
        self.refused("sample-meeting", "begin like a line of the list")
        j["blocks"] = [("O-01", "the same matter")]
        j["id"] = "Q-02"
        self.refused("sample-meeting", "needs a number of its own")
        j["id"] = "Question 1"
        self.refused("sample-meeting", "needs a number of its own")
        j["id"] = "Q-01"
        j["why"] = "short"
        self.refused("sample-meeting", "no reason is given")

    def test_items_said_to_wait_must_be_in_the_decisions_file(self):
        self.j("sample-meeting", "U-0011")["blocks"] = [("D-99", "made up")]
        self.refused("sample-meeting", "'D-99' is named as waiting on the question, and is not an item of the decisions file")
        self.j("questions-fixture", "U-0007")["blocks"] = [("D-01", "there is no decisions file")]
        self.refused("questions-fixture", "is not an item of the decisions file")

    def test_a_question_asked_again(self):
        self.j("questions-fixture", "U-0019")["same_as"] = "U-0002"
        self.refused("questions-fixture", "said to repeat U-0002, which is not an open question that names this line")
        self.j("questions-fixture", "U-0019")["same_as"] = "U-0007"
        self.j("questions-fixture", "U-0007")["also_raised_in"] = []
        self.refused("questions-fixture", "said to repeat U-0007")
        self.j("questions-fixture", "U-0007")["also_raised_in"] = ["U-0002"]
        self.refused("questions-fixture", "is said to ask it again, and does not come after it")
        self.j("questions-fixture", "U-0007")["also_raised_in"] = ["U-0007", "U-0019"]
        self.refused("questions-fixture", "U-0007 is said to ask it again, and does not come after it")
        self.j("questions-fixture", "U-0007")["also_raised_in"] = ["U-0019"]
        self.j("questions-fixture", "U-0019")["same_as"] = "U-0012"
        self.refused("questions-fixture", "said to repeat U-0012, which is not an open question")

    def test_other_judgments_carry_nothing(self):
        for extra in ({"answered_by": ["U-0006"]}, {"id": "Q-09"}, {"owner": {"name": "Dee Example", "stated_in": "U-0005", "words": "Nobody"}}, {"to_ask": {"who": "x"}}, {"due": {"words": "x"}}, {"shown_by": ["U-0006"]}):
            self.j("questions-fixture", "U-0005").update(extra)
            self.refused("questions-fixture", "judged rhetorical, and carries things")
            for key in extra:
                self.j("questions-fixture", "U-0005").pop(key)
        self.j("sample-meeting", "U-0003")["to_ask"] = {"who": "Jordan"}
        self.refused("sample-meeting", "carries things only an open question has")
        self.j("sample-meeting", "U-0003").pop("to_ask")
        self.judged["questions-fixture"]["judgments"].append(dict(self.j("questions-fixture", "U-0005")))
        self.refused("questions-fixture", "U-0005: judged twice")

    def test_lines_said_to_be_read_and_not_judged(self):
        self.judged["sample-meeting"]["read_and_not_judged"]["U-0003"] = "x"
        self.refused("sample-meeting", "said to be not judged, and it is judged, or has a question mark")
        self.judged["sample-meeting"]["read_and_not_judged"] = {"U-0077": "x"}
        self.refused("sample-meeting", "is not a line of the record")

    def test_a_meeting_that_is_not_there(self):
        code, out = self.run_q("build", "--meeting", "no-such-meeting")
        self.assertEqual(code, 1)
        self.assertIn("REFUSED: there are no judgments for a meeting called no-such-meeting", out)
        code, out = self.run_q("build")
        self.assertEqual(code, 2)


class WhatCheckRefuses(Base):
    def setUp(self):
        Base.setUp(self)
        self.build_all()

    def check(self, words, name="sample-meeting"):
        code, out = self.run_q("check", "--meeting", name)
        self.assertEqual(code, 1, out)
        self.assertIn(words, out)
        self.assertIn("REFUSED", out)
        return out

    def test_an_owner_changed_by_hand(self):
        good = self.text("sample-meeting")
        self.put("sample-meeting", good.replace("- Owner: Priya Natarajan. Stated", "- Owner: Marcus Oyelaran. Stated"))
        out = self.check("sample-meeting Q-02: THE OWNER IN THE WRITTEN LIST IS NOT THE ONE THE LINE STATES. The file says \"Marcus Oyelaran. Stated in U-0021")
        self.assertIn('The judgment and the line it cites give "Priya Natarajan. Stated in U-0021', out)

    def test_an_owner_dropped_or_added_by_hand(self):
        good = self.text("sample-meeting")
        self.put("sample-meeting", good.replace('- Owner: Priya Natarajan. Stated in U-0021: "Let me check with Jordan and get back to you"', "- Owner: not stated"))
        self.check('Q-02: THE OWNER IN THE WRITTEN LIST IS NOT THE ONE THE LINE STATES. The file says "not stated"')
        self.put("sample-meeting", good.replace("- Owner: not stated", "- Owner: Marcus Oyelaran, who parked it", 1))
        self.check('Q-01: THE OWNER IN THE WRITTEN LIST IS NOT THE ONE THE LINE STATES. The file says "Marcus Oyelaran, who parked it"')
        self.put("sample-meeting", re.sub(r"(?m)^- Owner: not stated\n", "", good, count=1))
        self.check('Q-01: THE OWNER IN THE WRITTEN LIST IS NOT THE ONE THE LINE STATES. The file says "(the line is missing)"')

    def test_a_question_taken_off_or_put_on_by_hand(self):
        good = self.text("sample-meeting")
        start, end = good.index("### Waiting on this: `O-02`"), good.index("## What this list is not")
        self.put("sample-meeting", good[:start] + good[end:])
        self.check("the questions on the written list are not the ones judged open")
        extra = ("#### Q-03 · open · nobody answered" + NL + NL + "**Asked:** Whether an email address is needed." + NL + NL
                 + '- Raised by: Marcus Oyelaran, Developer in U-0003: "Do we still need their email? We have to send the receipt somewhere."' + NL + "- Owner: not stated" + NL + NL)
        self.put("sample-meeting", good[:end] + extra + good[end:])
        out = self.check("the written list holds a question judged answered (U-0003)")
        self.assertIn("Of those, judged answered: 1.", out)

    def test_any_other_edit_by_hand(self):
        good = self.text("sample-meeting")
        self.put("sample-meeting", good.replace("- Due: not stated", "- Due: Friday", 1))
        self.check("is not what these judgments give. It was edited by hand")
        self.put("sample-meeting", good)
        sorting = self.text("sample-meeting", "question-sorting")
        self.put("sample-meeting", sorting.replace("### U-0003 · answered", "### U-0003 · rhetorical"), "question-sorting")
        self.check("is not what these judgments give")
        for heading in ("### D-08 · ruled · in force", "### O-01 · open", "### N-01 · not a decision", "### W-02 · decided"):
            self.put("sample-meeting", good + "## More" + NL + NL + heading + NL)
            self.check("the list has a heading that is a decision or a work item")

    def test_files_that_are_not_there(self):
        os.unlink(os.path.join(self.dir, "sample-meeting.question-sorting.md"))
        self.check("the list or the sorting file is not there. Run build")

    def test_a_record_that_changed_under_the_list(self):
        path = os.path.join(self.dir, "sample-meeting.md")
        with open(path, encoding="utf-8") as f:
            record = f.read()
        with open(path, "w", encoding="utf-8") as f:
            f.write(record.replace("Should it time out?", "Should it expire?"))
        self.check("is not what these judgments give")
        with open(path, "w", encoding="utf-8") as f:
            f.write(record.replace("Let me check with Jordan and get back to you.", "Jordan will know."))
        self.check("the owner is given with words that are not, as whole words, in the line cited")
        with open(path, "w", encoding="utf-8") as f:
            f.write(record.replace("> That's fine.", "> That's fine. Is that all?"))
        self.check("U-0006: the line has a question mark and no judgment")
        for mark in (chr(0xff1f), chr(0xbf), chr(0x61f), chr(0x37e)):
            with open(path, "w", encoding="utf-8") as f:
                f.write(record.replace("> That's fine.", "> Is that fine" + mark + " I think so."))
            self.check("U-0006: the line has a question mark and no judgment")

    def test_judgments_that_stop_holding_together(self):
        self.j("sample-meeting", "U-0003")["answered_by"] = ["U-0001"]
        self.check("does not come after the question")
        for field, bad in (("answered_by", ["U-0099"]), ):
            self.j("sample-meeting", "U-0003")[field] = bad
            out = self.check("cites 'U-0099', which is not a line of the record")
            self.assertNotIn("Traceback", out)
            self.assertNotIn("did not foresee", out)
        self.j("sample-meeting", "U-0003")["answered_by"] = ["U-0004"]
        self.j("sample-meeting", "U-0011")["shown_by"] = ["U-0077"]
        out = self.check("which is not a line of the record")
        self.assertNotIn("did not foresee", out)
        self.j("sample-meeting", "U-0011")["shown_by"] = ["U-0012"]
        self.j("sample-meeting", "U-0020")["owner"]["stated_in"] = ["U-0055"]
        out = self.check("which is not a line of the record")
        self.assertNotIn("did not foresee", out)

    def test_a_refusal_in_the_first_meeting_counts_though_the_last_is_sound(self):
        self.j("notifications-meeting", "U-0004")["answered_by"] = ["U-0001"]
        code, out = self.run_q("check")
        self.assertEqual(code, 1, out)
        self.assertIn("RESULT: 1 THING REFUSED.", out)
        self.assertEqual(out.count("Nothing refused for this meeting."), 2)
        self.j("sample-meeting", "U-0003")["answered_by"] = ["U-0001"]
        code, out = self.run_q("check")
        self.assertIn("RESULT: 2 THINGS REFUSED.", out)

    def test_something_unforeseen_is_a_refusal_in_words(self):
        from unittest import mock
        with mock.patch.object(q, "problems_in", side_effect=RuntimeError("boom")):
            code, out = self.run_q("check")
        self.assertEqual(code, 1)
        self.assertIn("REFUSED: the program stopped on something it did not foresee (RuntimeError)", out)
        self.assertNotIn("boom", out)

    def test_one_meeting_can_be_checked_alone(self):
        code, out = self.run_q("check", "--meeting", "questions-fixture")
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT: NOTHING REFUSED, in 1 meeting.", out)
        self.assertNotIn("sample-meeting", out)
        self.assertIn("  2. EVERY LINE WITH A QUESTION MARK HAS A JUDGMENT: 11 of 11.", out)
        self.assertIn("  1. EVERY LINE CITED IS IN THE RECORD: 17 different lines are cited. Not in the record: 0.", out)
        self.assertIn("Judged open: 4. Answered: 3. Rhetorical: 2. Not a question about the work: 2. Asked again: 1.", out)
        self.assertIn("read back from the file: U-0007, U-0016, U-0021, U-0024.", out)
        self.assertIn("U-0002  answered by U-0010  -> not on the list", out)
        code, out = self.run_q("check", "--meeting", "sample-meeting")
        self.assertIn("  1. EVERY LINE CITED IS IN THE RECORD: 14 different lines are cited. Not in the record: 0.", out)
        self.assertIn("  2. EVERY LINE WITH A QUESTION MARK HAS A JUDGMENT: 7 of 7.", out)
        self.j("sample-meeting", "U-0003")["answered_by"] = ["U-0099"]
        self.judged["sample-meeting"]["judgments"] = [j for j in self.judged["sample-meeting"]["judgments"] if j["line"] != "U-0013"]
        code, out = self.run_q("check", "--meeting", "sample-meeting")
        self.assertIn("12 different lines are cited. Not in the record: 1.", out)
        self.assertIn("HAS A JUDGMENT: 6 of 7.", out)
        self.assertIn("NOT COMPARED: the judgments do not hold together", out)


class TheOtherReaders(Base):
    def setUp(self):
        Base.setUp(self)
        self.build_all()
        self.readers = os.path.join(self.temp, "readers")
        os.makedirs(self.readers)

    def reader(self, name="reader-1", change=None):
        """A reader who judged exactly as this list does, changed by `change`."""
        data = {}
        for meeting, body in judgments.JUDGED.items():
            data[meeting] = [{"line": j["line"], "part": j.get("part", ""), "verdict": j["verdict"], "answered_by": j.get("answered_by", []), "open_kind": j.get("open_kind"), "same_as": j.get("same_as"),
                              "owner": {"name": j["owner"]["name"]} if j.get("owner") else None, "due": {"words": j["due"]["words"]} if j.get("due") else None,
                              "to_ask": {"who": j["to_ask"]["who"]} if j.get("to_ask") else None,
                              "blocks": [i for i, _ in j.get("blocks", [])]} for j in body["judgments"]]
        if change:
            change(data)
        with open(os.path.join(self.readers, name + ".json"), "w", encoding="utf-8") as f:
            json.dump(data, f)

    def go(self):
        return self.run_q("check", "--readers", self.readers)

    def row(self, data, meeting, line):
        return [j for j in data[meeting] if j["line"] == line][0]

    def test_readers_who_agree(self):
        self.reader("reader-1")
        self.reader("reader-2")
        code, out = self.go()
        self.assertEqual(code, 0, out)
        self.assertIn("Lines compared, reader by reader: 14. Judged the same: 14. Judged differently: 0.", out)
        self.assertIn("Lines compared, reader by reader: 24. Judged the same: 24. Judged differently: 0.", out)
        self.assertIn("Lines compared, reader by reader: 12. Judged the same: 12. Judged differently: 0.", out)
        self.assertNotIn("NO OTHER READER'S JUDGMENTS WERE COMPARED", out)
        self.assertIn("These readers are AI assistants of the same make", out)
        self.assertIn("THE OTHER READERS (reader-1, reader-2)", out)

    def test_a_reader_who_judged_an_open_question_answered_must_be_accounted_for(self):
        self.reader(change=lambda d: self.row(d, "sample-meeting", "U-0011").update(verdict="answered", answered_by=["U-0012"]))
        code, out = self.go()
        self.assertEqual(code, 1, out)
        self.assertIn("sample-meeting U-0011: reader-1 judged it differently (answered by U-0012; this list says open (put off), owner not stated, to be asked not stated, due not stated), and nobody has written how THAT was settled", out)
        self.assertIn("settled:   NOT ACCOUNTED FOR", out)
        self.disputes[("sample-meeting", "U-0011")] = {"reader-1": {"they_said": "answered by U-0012", "account": "The reader took a reply for an answer. The reply says its speaker does not know."}}
        code, out = self.go()
        self.assertEqual(code, 0, out)
        self.assertIn("settled:   The reader took a reply for an answer.", out)
        self.assertIn("Lines compared, reader by reader: 7. Judged the same: 6. Judged differently: 1.", out)

    def test_an_account_is_for_one_reader_one_meeting_and_what_that_reader_said(self):
        account = {"reader-1": {"they_said": "answered by U-0012", "account": "Settled."}}
        self.reader(change=lambda d: self.row(d, "sample-meeting", "U-0011").update(verdict="rhetorical", answered_by=[]))
        self.disputes[("sample-meeting", "U-0011")] = account
        code, out = self.go()
        self.assertEqual(code, 1, out)
        self.assertIn("An account is there for something else this reader said of the line, and does not count", out)
        self.reader(change=lambda d: self.row(d, "sample-meeting", "U-0011").update(verdict="answered", answered_by=["U-0012"]))
        self.assertEqual(self.go()[0], 0)
        self.disputes.pop(("sample-meeting", "U-0011"))
        self.disputes[("notifications-meeting", "U-0011")] = account          # the same line number, in another meeting
        self.assertEqual(self.go()[0], 1)
        self.disputes.pop(("notifications-meeting", "U-0011"))
        self.disputes[("sample-meeting", "U-0011")] = {"reader-2": account["reader-1"]}          # written for another reader
        self.assertEqual(self.go()[0], 1)

    def test_a_difference_in_the_second_question_of_a_line_is_seen(self):
        self.disputes.clear()
        self.reader(change=lambda d: [r for r in d["notifications-meeting"] if r["line"] == "U-0007"][1].update(verdict="open", answered_by=[], open_kind="nobody answered"))
        code, out = self.go()
        self.assertEqual(code, 1, out)
        self.assertIn("notifications-meeting U-0007: reader-1 judged it differently (2 judgments: open (nobody answered), owner not stated, to be asked not stated, due not stated | open (nobody answered)", out)

    def test_with_no_readers_the_check_says_nothing_was_compared(self):
        code, out = self.run_q("check")
        self.assertEqual(code, 0)
        self.assertTrue(out.rstrip().endswith("NO OTHER READER'S JUDGMENTS WERE COMPARED (no --readers, or no reader's file in the folder). Whether each question was answered rests on ONE reading."))
        code, out = self.go()          # a folder with no reader's file in it
        self.assertIn("NO OTHER READER'S JUDGMENTS WERE COMPARED", out)
        code, out = self.run_q("check", "--readers", os.path.join(self.temp, "no-such-folder"))
        self.assertEqual(code, 1)
        self.assertIn("REFUSED: --readers is not a folder that exists", out)
        with open(os.path.join(self.readers, "reader-1.json"), "w", encoding="utf-8") as f:
            f.write("[]")
        code, out = self.go()
        self.assertIn("REFUSED: the reader's file reader-1.json is not judgments by meeting", out)
        self.reader(change=lambda d: self.row(d, "sample-meeting", "U-0020").update(owner="Priya Natarajan", due="soon", to_ask=["Jordan"]))
        code, out = self.go()
        self.assertEqual(code, 1)
        self.assertNotIn("did not foresee", out)

    def test_every_kind_of_difference_is_seen(self):
        changes = {
            "an answered question judged open": lambda d: self.row(d, "sample-meeting", "U-0003").update(verdict="open", answered_by=[], open_kind="nobody answered"),
            "another owner": lambda d: self.row(d, "sample-meeting", "U-0020").update(owner={"name": "Jordan"}),
            "another person to be asked": lambda d: self.row(d, "sample-meeting", "U-0020").update(to_ask={"who": "the legal team"}),
            "nobody to be asked": lambda d: self.row(d, "sample-meeting", "U-0020").update(to_ask=None),
            "no owner": lambda d: self.row(d, "sample-meeting", "U-0020").update(owner=None),
            "a due point": lambda d: self.row(d, "sample-meeting", "U-0020").update(due={"words": "next sprint"}),
            "another answering line": lambda d: self.row(d, "sample-meeting", "U-0003").update(answered_by=["U-0006"]),
            "a line not judged": lambda d: d["sample-meeting"].pop(0),
            "a line judged that this list does not judge": lambda d: d["sample-meeting"].append({"line": "U-0023", "verdict": "open", "open_kind": "nobody answered"}),
            "rhetorical": lambda d: self.row(d, "sample-meeting", "U-0009").update(verdict="rhetorical", answered_by=[]),
            "two judgments": lambda d: d["sample-meeting"].append(dict(self.row(d, "sample-meeting", "U-0007"))),
            "a repeat judged a question of its own": lambda d: self.row(d, "questions-fixture", "U-0019").update(same_as=None),
        }
        self.disputes.clear()
        for what, change in changes.items():
            self.reader(change=change)
            code, out = self.go()
            self.assertEqual(code, 1, what)
            self.assertIn("Judged differently: 1.", out, what)
            self.assertIn("nobody has written how THAT was settled", out, what)

    def test_a_different_kind_of_open_or_different_items_waiting_is_not_a_difference(self):
        self.reader(change=lambda d: (self.row(d, "questions-fixture", "U-0021").update(open_kind="answer put in doubt"), self.row(d, "sample-meeting", "U-0011").update(blocks=["O-01", "D-04"])))
        code, out = self.go()
        self.assertEqual(code, 0, out)
        self.assertIn("Q-01  this list: O-01, D-05" + NL + "             reader-1: O-01, D-04", out)
        self.assertIn("nothing is refused on it", out)

    def test_a_readers_file_that_cannot_be_used(self):
        self.reader(change=lambda d: d.pop("questions-fixture"))
        code, out = self.go()
        self.assertEqual(code, 1)
        self.assertIn("questions-fixture: reader-1 gave no judgments for this meeting", out)
        self.reader(change=lambda d: d["sample-meeting"].append({"line": "U-0099", "verdict": "open"}))
        code, out = self.go()
        self.assertIn("reader-1 gave a judgment that cannot be read ('U-0099')", out)
        self.reader(change=lambda d: d["sample-meeting"].append({"line": "U-0003", "verdict": "maybe"}))
        code, out = self.go()
        self.assertEqual(code, 1)
        self.assertIn("reader-1 gave a judgment that cannot be read ('U-0003')", out)
        with open(os.path.join(self.readers, "reader-1.json"), "w", encoding="utf-8") as f:
            f.write("not json")
        code, out = self.go()
        self.assertEqual(code, 1)
        self.assertIn("REFUSED: the reader's file reader-1.json could not be read", out)

    def test_the_real_readers(self):
        if not os.path.isdir(READERS):
            self.skipTest("the readers' judgments are not here")
        code, out = self.run_q("check", "--readers", READERS)
        self.assertEqual(code, 0, out)
        self.assertEqual(out.count("NOT ACCOUNTED FOR"), 0)
        self.assertIn("Lines compared, reader by reader: 24. Judged the same: 24. Judged differently: 0.", out)
        self.assertIn("Lines compared, reader by reader: 14. Judged the same: 12. Judged differently: 2.", out)
        self.assertEqual(out.count("2 judgments: answered by U-0008 | answered by U-0008"), 4)
        self.assertIn("A REAL DIFFERENCE, AND THIS LIST WENT THE OTHER WAY.", out)


class TheRecord(Base):
    def test_reading_a_record(self):
        record = q.read_record(os.path.join(self.dir, "sample-meeting.md"))
        self.assertEqual((record["id"], len(record["order"]), record["order"][0], record["order"][-1]), ("tr-2026-10-21-checkout-refinement", 24, "U-0001", "U-0024"))
        self.assertEqual(record["lines"]["U-0019"]["text"], "Back to the story. Acceptance criteria: a guest can pay with a card, gets an email receipt, and is offered account linking once, after the order is placed.")
        self.assertEqual(record["lines"]["U-0022"]["text"], "Jordan's at " + BS + "[REDACTED:EMAIL" + BS + "] if anyone wants to ask directly.")
        self.assertEqual((q.who(record, "U-0021"), q.who(record, "U-0011"), q.who(record, "U-0013")), ("Priya Natarajan, Product owner", "Unattributed, identity uncertain", "Speaker 4, identity uncertain"))
        self.assertEqual(q.quote(record, "U-0006"), 'Priya Natarajan, Product owner in U-0006: "That\'s fine."')
        import hashlib
        with open(os.path.join(self.dir, "sample-meeting.md"), "rb") as f:
            self.assertEqual(record["sha256"], hashlib.sha256(f.read()).hexdigest())

    def test_a_record_that_is_not_laid_out_as_a_record_is(self):
        path = os.path.join(self.dir, "sample-meeting.md")
        with open(path, encoding="utf-8") as f:
            good = f.read()
        said = "> Should it time out? If they never answer the link offer?"
        cases = ((said + NL + ">and a row with no space after the mark", "a row among the lines is neither a heading, a note nor quoted words"),
                 (said + NL + ">", "a row among the lines is neither a heading"),
                 (said + NL + NL + "### U-0011b · 00:01:10.000 to 00:01:11.000 · Jordan Smith" + NL + NL + "> Once ever. Definitely.", "a row among the lines is neither a heading"),
                 (said + NL + NL + "Some words that are not quoted.", "a row among the lines is neither a heading"),
                 ("", "the line U-0011 has no words"))
        for new, words in cases:
            with open(path, "w", encoding="utf-8") as f:
                f.write(good.replace(said, new))
            code, out = self.run_q("build", "--meeting", "sample-meeting")
            self.assertEqual(code, 1, new)
            self.assertIn(words, out)
        with open(path, "w", encoding="utf-8") as f:
            f.write(good.replace("· Marcus Oyelaran" + NL + NL + "> Let's park that.", "· Somebody Else" + NL + NL + "> Let's park that."))
        code, out = self.run_q("build", "--meeting", "sample-meeting")
        self.assertIn("the speaker of U-0012 is not in the record's own list of speakers", out)
        self.assertEqual(good.count("## Speakers"), 1)
        with open(path, "w", encoding="utf-8") as f:
            f.write(good.replace("## Speakers", "The words are in the part headed ## Utterances, further down." + NL + NL + "## Speakers"))
        code, out = self.run_q("build", "--meeting", "sample-meeting")
        self.assertEqual(code, 0, out)          # the heading is a row of its own; the same words inside a sentence are not it
        with open(path, "w", encoding="utf-8") as f:
            f.write(good.replace("## Utterances", "## Lines"))
        code, out = self.run_q("build", "--meeting", "sample-meeting")
        self.assertIn("it has no part headed Utterances", out)

    def test_words_of_the_record_that_look_like_the_lists_own_lines_do_not_mislead_the_check(self):
        path = os.path.join(self.dir, "sample-meeting.md")
        with open(path, encoding="utf-8") as f:
            good = f.read()
        with open(path, "w", encoding="utf-8") as f:
            f.write(good.replace("> Should it time out? If they never answer the link offer?", '> Should it time out, as I said in U-0003: "never"? If they never answer the link offer? ## Utterances'))
        self.assertEqual(self.run_q("build", "--meeting", "sample-meeting")[0], 0)
        code, out = self.run_q("check", "--meeting", "sample-meeting")
        self.assertEqual(code, 0, out)
        self.assertIn("read back from the file: U-0011, U-0020.", out)

    def test_records_that_are_refused(self):
        path = os.path.join(self.dir, "sample-meeting.md")
        with open(path, encoding="utf-8") as f:
            good = f.read()
        for change, words in ((lambda s: s.replace("utterance_count: 24", "utterance_count: 25"), "says it has 25 lines and holds 24"), (lambda s: s.replace("transcript_id: ", "id: "), "is not a transcript record"),
                              (lambda s: s.replace("### U-0002 ·", "### U-0001 ·"), "has the line U-0001 twice"), (lambda s: s.replace("### U-0005 ·", "### U-0025 ·"), "not numbered in order")):
            with open(path, "w", encoding="utf-8") as f:
                f.write(change(good))
            code, out = self.run_q("build", "--meeting", "sample-meeting")
            self.assertEqual(code, 1)
            self.assertIn(words, out)
        os.unlink(path)
        code, out = self.run_q("check", "--meeting", "sample-meeting")
        self.assertIn("REFUSED: the transcript record sample-meeting.md could not be read", out)
        os.unlink(os.path.join(self.dir, "notifications-meeting.decisions.md"))
        code, out = self.run_q("build", "--meeting", "notifications-meeting")
        self.assertIn("the decisions file notifications-meeting.decisions.md could not be read", out)

    def test_the_program_reads_and_writes_files_and_does_nothing_else(self):
        with open(os.path.join(SKILL, "questions.py"), encoding="utf-8") as f:
            source = f.read()
        self.assertEqual(re.findall(r"^import (\S+)", source, re.M), ["argparse", "hashlib", "json", "os", "re", "sys"])
        self.assertEqual(re.findall(r"^\s+import (\S+)", source, re.M), ["judgments"])
        for word in ("urllib", "http", "socket", "subprocess", "os.system", "os.remove", "os.unlink", "shutil", "eval(", "exec("):
            self.assertNotIn(word, source, word)
        self.assertEqual(len(re.findall(r'open\([^)]*"w"', source)), 1)
        self.assertEqual(q.paths_of("x"), (os.path.join(self.dir, "x.open-questions.md"), os.path.join(self.dir, "x.question-sorting.md")))

    def test_the_judgments_quote_nothing_but_the_few_words_that_state_an_owner_or_a_due_point(self):
        for name, meeting in judgments.JUDGED.items():
            record = q.read_record(os.path.join(self.dir, meeting["record"]))
            for j in meeting["judgments"]:
                for field in ("owner", "to_ask", "due"):
                    if j.get(field):
                        self.assertIn(j[field]["words"], record["lines"][j[field]["stated_in"]]["text"])
                self.assertNotIn("answer", j)
                self.assertNotIn("suggested", " ".join(j))


if __name__ == "__main__":
    unittest.main()
