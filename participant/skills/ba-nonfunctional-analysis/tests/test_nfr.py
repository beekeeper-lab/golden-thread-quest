"""Tests of nfr.py. What each expects was worked out by hand, without the tool.

Most use a small made-up story, checklist and analysis written in this file: two areas, three entries.
The class TheRealFiles reads the participant's own three files and writes nothing.
"""
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import nfr  # noqa: E402

STORY = """# A story

| # | Criterion |
|---|---|
| AC-01 | A member can renew a loan. |
| AC-02 | A loan that is reserved cannot be renewed. |
"""

CHECKLIST = """# Checklist

| Code | Area | Ask |
|---|---|---|
| PERF | Performance | How long? |
| PRIV | Privacy | What data? |

Vague words: fast, quickly, secure, reliable, user-friendly
"""

ANALYSIS = """# Analysis

## Performance

### PERF-1 · NUMBER NOT KNOWN

- Requirement: The renewal is confirmed within [not known] seconds.
- Question: What is the longest wait we accept?
- Owner: the product owner
- Tied to: AC-01
- Tester verifies: yes

## Privacy

### PRIV-1 · REQUIREMENT

- Requirement: The member's address is not shown on the renewal page.
- Do: Renew a loan and read the page.
- See: The page shows no address.
- Tied to: NEW
- Tester verifies: no. The developer, who can read the records.

### PRIV-2 · NOT APPLICABLE

- Reason: The story takes no new personal data: a renewal uses the loan the member already has.

## For the tester

| Entry | Kind | A tester verifies | If not, who |
|---|---|---|---|
| PERF-1 | number not known | yes |  |
| PRIV-1 | requirement | no | The developer, who can read the records. |

A tester verifies 1. Someone else verifies 1.

## Questions for the owner

| Entry | Question | Owner |
|---|---|---|
| PERF-1 | What is the longest wait we accept? | the product owner |

## Tied to the story

| Criterion | Entries tied to it |
|---|---|
| AC-01 | PERF-1 |
| AC-02 | none |
| NEW | PRIV-1 |

1 entry is tied to a criterion of the story. 1 is flagged NEW, because the story has nothing on it.
"""


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def put(self, name, text):
        path = os.path.join(self.dir.name, name)
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        return path

    def run_tool(self, analysis=ANALYSIS, story=STORY, checklist=CHECKLIST):
        args = ["check", "--story", self.put("story.md", story), "--checklist", self.put("checklist.md", checklist),
                "--analysis", self.put("analysis.md", analysis)]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = nfr.main(args)
        return code, out.getvalue()

    def problems(self, **files):
        code, text = self.run_tool(**files)
        return code, [line.split(": ", 1)[1] for line in text.split("\n") if line.startswith("PROBLEM")]

    def changed(self, old, new, count=1):
        self.assertEqual(ANALYSIS.count(old), count, old)
        return ANALYSIS.replace(old, new)

    def one_problem(self, analysis, words):
        code, found = self.problems(analysis=analysis)
        self.assertEqual(code, 2)
        self.assertEqual(len(found), 1, found)
        self.assertIn(words, found[0])


class AGoodAnalysis(Case):
    def test_it_passes_with_exit_code_0(self):
        code, text = self.run_tool()
        self.assertEqual(code, 0)
        self.assertTrue(text.endswith("CHECK PASSED. 0 problems.\n"))

    def test_the_counts_are_the_ones_counted_by_hand(self):
        code, text = self.run_tool()
        for line in ("Areas on the checklist: 2. Criteria in the story: 2.",
                     "  Performance      1 entry",
                     "  Privacy          2 entries",
                     "Entries: 3. REQUIREMENT: 1. NUMBER NOT KNOWN: 1. NOT APPLICABLE: 1.",
                     "Requirements with both a Do and a See: 1 of 1.",
                     "Gaps marked [not known]: 1, in 1 entries. With a question and an owner: 1 of 1.",
                     "Tied to a criterion of the story: 1. Flagged NEW: 1.",
                     "A tester verifies: 1. Someone else verifies: 1.",
                     "Note, not a problem. Criteria no requirement bears on: AC-02."):
            self.assertIn(line + "\n", text)

    def test_a_failure_ends_with_the_count_of_problems_and_never_with_a_pass(self):
        code, text = self.run_tool(analysis=ANALYSIS.replace("- See: The page shows no address.\n", ""))
        self.assertTrue(text.endswith("\nCHECK FAILED. 1 problem.\n"), text[-80:])
        self.assertNotIn("CHECK PASSED", text)
        code, text = self.run_tool(analysis=ANALYSIS.replace("- See: The page shows no address.\n", "").replace("- Do: Renew a loan and read the page.\n", ""))
        self.assertTrue(text.endswith("\nCHECK FAILED. 2 problems.\n"), text[-80:])

    def test_a_requirement_with_only_one_of_do_and_see_is_not_counted_as_having_both(self):
        for line in ("- See: The page shows no address.\n", "- Do: Renew a loan and read the page.\n"):
            code, text = self.run_tool(analysis=ANALYSIS.replace(line, ""))
            self.assertIn("Requirements with both a Do and a See: 0 of 1.\n", text)

    def test_it_always_says_what_it_cannot_tell(self):
        for analysis in (ANALYSIS, ANALYSIS.replace("- See: The page shows no address.\n", "")):
            code, text = self.run_tool(analysis=analysis)
            for words in ("What this check cannot tell:", "whether a Do or a See says anything", "not on the checklist's list",
                          "whether a reason is a good one", "or was invented", "such as 'TBD'", "not a name in small letters",
                          "says one again in other words", "whether the person named can verify it",
                          "whether an area was walked or only filled in"):
                self.assertIn(words, text)
            self.assertIn("Those are for a person.", text)

    def test_the_first_line_names_the_files_in_order(self):
        code, text = self.run_tool()
        self.assertTrue(text.startswith("Check of analysis.md against checklist.md and story.md\n"), text[:80])

    def test_problems_are_in_the_order_of_their_lines(self):
        text = self.changed("- Owner: the product owner", "- Owner: Priya").replace("- See: The page shows no address.", "- See: It is fast.")
        # the bad heading, low in the file, is found first: headings are read before entries are checked
        code, out = self.run_tool(analysis=text.replace("## For the tester", "### PRIV-3 · MAYBE\n\n## For the tester"))
        lines = [int(line.split("(line ")[1].split(")")[0]) for line in out.split("\n") if line.startswith("PROBLEM (line")]
        self.assertEqual(len(lines), 4, out)
        self.assertEqual(lines, sorted(lines))
        self.assertIn("an entry heading must read like", out.split("PROBLEM")[3])

    def test_a_problem_is_printed_plain_and_cut_short(self):
        code, out = self.run_tool(analysis=self.changed("## Privacy\n", "## Priv\x07acy" + "y" * 500 + "\n"))
        shown = [line for line in out.split("\n") if "is not an area of the checklist" in line or line.startswith("PROBLEM (line 13)")]
        self.assertNotIn("\x07", out)
        self.assertIn("Priv?acy", out)
        self.assertTrue(all(len(line) < 330 for line in out.split("\n")), max(len(line) for line in out.split("\n")))
        self.assertTrue(shown)

    def test_a_note_line_is_allowed_on_any_entry(self):
        code, found = self.problems(analysis=self.changed("- Tester verifies: yes\n", "- Tester verifies: yes\n- Note: A note.\n"))
        self.assertEqual((code, found), (0, []))

    def test_an_area_may_hold_only_a_not_applicable(self):
        text = ANALYSIS[:ANALYSIS.index("### PRIV-1")] + ANALYSIS[ANALYSIS.index("### PRIV-2"):]
        text = text.replace("### PRIV-2", "### PRIV-1").replace("| PRIV-1 | requirement | no | The developer, who can read the records. |\n", "")
        text = text.replace("Someone else verifies 1.", "Someone else verifies 0.")
        text = text.replace("| NEW | PRIV-1 |", "| NEW | none |").replace(
            "1 is flagged NEW, because the story has nothing on it.", "0 are flagged NEW, because the story has nothing on them.")
        code, found = self.problems(analysis=text)
        self.assertEqual((code, found), (0, []))

    def test_every_criterion_borne_on_says_none(self):
        text = self.changed("- Tied to: NEW", "- Tied to: AC-02")
        code, out = self.run_tool(analysis=text)
        self.assertIn("Criteria no requirement bears on: none.", out)


class Areas(Case):
    def test_an_area_with_no_heading(self):
        text = ANALYSIS[:ANALYSIS.index("## Privacy")] + ANALYSIS[ANALYSIS.index("## For the tester"):]
        code, found = self.problems(analysis=text)
        self.assertEqual(code, 2)
        self.assertIn("Privacy has no entry: the heading '## Privacy' is not there", found)

    def test_an_area_with_a_heading_and_no_entry(self):
        text = ANALYSIS[:ANALYSIS.index("### PRIV-1")] + ANALYSIS[ANALYSIS.index("## For the tester"):]
        code, found = self.problems(analysis=text)
        self.assertIn("Privacy has no entry", found)

    def test_text_under_an_area_is_not_an_entry(self):
        text = ANALYSIS[:ANALYSIS.index("### PRIV-1")] + "Nothing to say here.\n\n" + ANALYSIS[ANALYSIS.index("## For the tester"):]
        code, found = self.problems(analysis=text)
        self.assertIn("Privacy has no entry", found)

    def test_a_heading_that_is_not_an_area(self):
        self.one_problem(self.changed("## For the tester", "## Usability\n\n## For the tester"), "'Usability' is not an area of the checklist")

    def test_the_same_heading_twice(self):
        code, found = self.problems(analysis=ANALYSIS + "\n## Privacy\n")
        self.assertIn("the heading 'Privacy' is there twice", found)

    def test_an_entry_under_another_areas_heading(self):
        code, found = self.problems(analysis=self.changed("### PERF-1 ·", "### PRIV-1 ·"))
        self.assertEqual(code, 2)
        self.assertIn("PRIV-1 is under Performance, whose entries are numbered PERF-1, PERF-2", found)
        self.assertEqual(len(found), 6, found)   # that, four rows of the first two tables, and the AC-01 row of the third

    def test_numbers_must_run_from_1(self):
        code, found = self.problems(analysis=self.changed("### PRIV-2 ·", "### PRIV-3 ·"))
        self.assertIn("PRIV-3 is entry 2 of Privacy: the numbers must run 1, 2, 3", found)

    def test_an_entry_under_a_closing_section(self):
        text = ANALYSIS + "\n### PRIV-3 · NOT APPLICABLE\n\n- Reason: The story takes no new personal data at all, none whatever.\n"
        code, found = self.problems(analysis=text)
        self.assertIn("PRIV-3 is under 'Tied to the story', which is not an area", found)


class Headings(Case):
    def test_a_kind_the_checklist_does_not_have(self):
        code, found = self.problems(analysis=self.changed("· NOT APPLICABLE", "· LATER"))
        self.assertTrue(any("an entry heading must read like" in p for p in found))

    def test_a_hyphen_where_the_dot_belongs(self):
        code, found = self.problems(analysis=self.changed("### PRIV-2 · NOT", "### PRIV-2 - NOT"))
        self.assertTrue(any("an entry heading must read like" in p for p in found))

    def test_a_number_that_starts_with_0(self):
        self.one_problem(self.changed("### PRIV-2 · NOT APPLICABLE", "### PRIV-02 · NOT APPLICABLE"), "an entry heading must read like")

    def test_the_lines_under_a_bad_heading_belong_to_no_entry(self):
        text = self.changed("## Privacy\n", "### PERF-2 · MAYBE\n\n- Requirement: Again.\n- Owner: nobody\n\n## Privacy\n")
        self.one_problem(text, "an entry heading must read like")

    def test_a_kind_in_small_letters(self):
        code, found = self.problems(analysis=self.changed("· REQUIREMENT", "· Requirement"))
        self.assertTrue(any("an entry heading must read like" in p for p in found))


class Lines(Case):
    def test_each_line_a_requirement_needs(self):
        for name in ("Requirement", "Do", "See", "Tied to", "Tester verifies"):
            start = ANALYSIS.index("- %s: " % name, ANALYSIS.index("### PRIV-1"))
            text = ANALYSIS[:start] + ANALYSIS[ANALYSIS.index("\n", start) + 1:]
            code, found = self.problems(analysis=text)
            self.assertIn("PRIV-1 has no %s line" % name, found, name)

    def test_each_line_a_gap_needs(self):
        for name in ("Requirement", "Question", "Owner", "Tied to", "Tester verifies"):
            start = ANALYSIS.index("- %s: " % name)
            text = ANALYSIS[:start] + ANALYSIS[ANALYSIS.index("\n", start) + 1:]
            code, found = self.problems(analysis=text)
            self.assertIn("PERF-1 has no %s line" % name, found, name)

    def test_a_not_applicable_needs_a_reason_line(self):
        text = ANALYSIS.replace("- Reason: The story takes no new personal data: a renewal uses the loan the member already has.\n", "")
        self.one_problem(text, "PRIV-2 has no Reason line")

    def test_an_empty_line(self):
        self.one_problem(self.changed("- See: The page shows no address.", "- See: "), "PRIV-1 has an empty See line")

    def test_each_empty_line_is_noticed(self):
        for old, name, entry in (("- Do: Renew a loan and read the page.", "Do", "PRIV-1"), ("- Owner: the product owner", "Owner", "PERF-1"),
                                 ("- Reason: The story takes no new personal data: a renewal uses the loan the member already has.", "Reason", "PRIV-2"),
                                 ("- Requirement: The member's address is not shown on the renewal page.", "Requirement", "PRIV-1")):
            for spaces in ("", "   "):
                code, found = self.problems(analysis=self.changed(old, "- %s: %s" % (name, spaces)))
                self.assertIn("%s has an empty %s line" % (entry, name), found)

    def test_a_line_twice(self):
        self.one_problem(self.changed("- Do: Renew a loan and read the page.\n", "- Do: Renew a loan and read the page.\n- Do: Again.\n"),
                         "PRIV-1 has the line 'Do' twice")

    def test_a_line_the_kind_does_not_take(self):
        self.one_problem(self.changed("- Owner: the product owner\n", "- Owner: the product owner\n- Do: Press the button.\n"),
                         "PERF-1 has a line the kind NUMBER NOT KNOWN does not take: Do")

    def test_a_measure_line_is_no_longer_taken(self):
        code, found = self.problems(analysis=self.changed("- See: The page shows no address.", "- Measure: The page shows no address."))
        self.assertIn("PRIV-1 has no See line", found)
        self.assertIn("PRIV-1 has a line the kind REQUIREMENT does not take: Measure", found)

    def test_a_line_carried_onto_a_second_line(self):
        text = self.changed("- See: The page shows no address.", "- See: The page shows\n  no address, and is fast.")
        self.one_problem(text, "PRIV-1 has text that is not one of its lines")

    def test_prose_after_an_entry(self):
        text = self.changed("- Tester verifies: yes\n", "- Tester verifies: yes\n\nIt is fast and secure.\n")
        self.one_problem(text, "PERF-1 has text that is not one of its lines")

    def test_a_dash_line_that_is_not_a_field(self):
        self.one_problem(self.changed("- Tied to: NEW\n", "- Tied to: NEW\n- and one more thing\n"), "must read 'Name: text'")


class Gaps(Case):
    def test_a_number_typed_into_the_gap(self):
        self.one_problem(self.changed("within [not known] seconds", "within 3 seconds"),
                         "PERF-1 is marked NUMBER NOT KNOWN and its Requirement line has no gap, [not known]")

    def test_a_gap_in_a_requirement(self):
        for name, old in (("Requirement", "is not shown on"), ("Do", "Renew a loan"), ("See", "shows no address")):
            code, found = self.problems(analysis=self.changed(old, old + " [not known]"))
            self.assertIn("PRIV-1 is a REQUIREMENT and has a gap, [not known], in its %s line: it should be NUMBER NOT KNOWN" % name, found)

    def test_a_question_that_does_not_ask(self):
        code, found = self.problems(analysis=self.changed("- Question: What is the longest wait we accept?", "- Question: The wait."))
        self.assertIn("PERF-1 has a Question line that does not end with a question mark", found)

    def test_an_owner_who_is_a_name(self):
        for owner in ("Priya", "Priya Natarajan", "product owner", "the", "TBD", "the Product Owner"):
            code, found = self.problems(analysis=self.changed("- Owner: the product owner", "- Owner: " + owner))
            self.assertIn("PERF-1 has an Owner that is not a role, written like 'the product owner'", found, owner)

    def test_owners_that_are_roles(self):
        for owner in ("the QA lead", "the head of IT", "the shop's lawyer", "the tester"):
            code, found = self.problems(analysis=self.changed("- Owner: the product owner", "- Owner: " + owner).replace(
                "| the product owner |", "| %s |" % owner))
            self.assertEqual((code, found), (0, []), owner)

    def test_owners_that_are_not_roles(self):
        for owner in ("the x", "the product owner, John Smith", "the John Smith", "the product owner.", "the  tester", "the a b c d e f g"):
            code, found = self.problems(analysis=self.changed("- Owner: the product owner", "- Owner: " + owner))
            self.assertIn("PERF-1 has an Owner that is not a role, written like 'the product owner'", found, owner)

    def test_a_question_mark_in_the_middle_is_not_enough(self):
        code, found = self.problems(analysis=self.changed("- Question: What is the longest wait we accept?", "- Question: What? Tell me."))
        self.assertIn("PERF-1 has a Question line that does not end with a question mark", found)

    def test_a_number_beside_the_gap(self):
        for text in ("within [not known] 5 seconds", "within 5 [not known] seconds", "within 5[not known] seconds"):
            self.one_problem(self.changed("within [not known] seconds", text), "PERF-1 has a number beside its gap")

    def test_a_number_elsewhere_in_a_gap_line_is_allowed(self):
        code, found = self.problems(analysis=self.changed("is confirmed within [not known] seconds", "is confirmed for 100 members within [not known] seconds"))
        self.assertEqual((code, found), (0, []))

    def test_two_gaps_in_one_entry_are_counted_as_two(self):
        text = self.changed("within [not known] seconds", "for [not known] of 100 members within [not known] seconds")
        code, out = self.run_tool(analysis=text)
        self.assertEqual(code, 0)
        self.assertIn("Gaps marked [not known]: 2, in 1 entries.", out)


class Ties(Case):
    def test_a_criterion_the_story_does_not_have(self):
        code, found = self.problems(analysis=self.changed("- Tied to: AC-01", "- Tied to: AC-09"))
        self.assertEqual(found, ["PERF-1 is tied to AC-09, and the story has no AC-09",
                                 "the ties table disagrees with the entries on AC-01"])     # its row still names PERF-1

    def test_the_second_criterion_is_looked_up_too(self):
        self.one_problem(self.changed("- Tied to: AC-01", "- Tied to: AC-01, AC-09"), "PERF-1 is tied to AC-09, and the story has no AC-09")

    def test_two_criteria(self):
        text = self.changed("- Tied to: AC-01", "- Tied to: AC-01, AC-02").replace("| AC-02 | none |", "| AC-02 | PERF-1 |")
        code, found = self.problems(analysis=text)
        self.assertEqual((code, found), (0, []))

    def test_three_digits_are_not_a_criterion(self):
        code, found = self.problems(analysis=self.changed("- Tied to: AC-01", "- Tied to: AC-012"))
        self.assertEqual(found, ["PERF-1 has a Tied to line that is neither NEW nor criteria such as AC-01, AC-02",
                                 "the ties table disagrees with the entries on AC-01"])

    def test_neither_new_nor_a_criterion(self):
        for tied in ("new", "the story", "AC-1", "AC-01 and AC-02", "AC-01,AC-02", "NEW, AC-01"):
            code, found = self.problems(analysis=self.changed("- Tied to: AC-01", "- Tied to: " + tied))
            self.assertIn("PERF-1 has a Tied to line that is neither NEW nor criteria such as AC-01, AC-02", found, tied)


class WhoVerifies(Case):
    def test_no_without_saying_who(self):
        for value in ("no", "no.", "No", "maybe", "yes, later", "no. x"):
            text = self.changed("- Tester verifies: no. The developer, who can read the records.", "- Tester verifies: " + value)
            code, found = self.problems(analysis=text)
            self.assertIn("PRIV-1 has a Tester verifies line that is neither 'yes' nor 'no. ' followed by who does", found, value)


class VagueWords(Case):
    def test_in_a_see_line(self):
        self.one_problem(self.changed("- See: The page shows no address.", "- See: The page is secure."),
                         "PRIV-1 has a vague word in its See line: secure")

    def test_in_a_requirement_line_of_either_kind(self):
        self.one_problem(self.changed("The renewal is confirmed within", "The renewal is confirmed quickly, within"),
                         "PERF-1 has a vague word in its Requirement line: quickly")
        self.one_problem(self.changed("The member's address is not shown", "The member's address is kept secure and not shown"),
                         "PRIV-1 has a vague word in its Requirement line: secure")

    def test_capital_letters_do_not_hide_it(self):
        self.one_problem(self.changed("- See: The page shows no address.", "- See: FAST."), "vague word in its See line: fast")

    def test_a_word_with_a_hyphen(self):
        self.one_problem(self.changed("- See: The page shows no address.", "- See: The page is user-friendly."), "user-friendly")

    def test_a_hyphen_does_not_hide_it(self):
        for text in ("The page is fast-loading.", "The page is super-fast."):
            self.one_problem(self.changed("- See: The page shows no address.", "- See: " + text), "vague word in its See line: fast")

    def test_capitals_in_the_checklists_list_do_not_hide_it(self):
        self.one_problem(self.changed("- See: The page shows no address.", "- See: The page is fast."), "fast")
        code, found = self.problems(analysis=self.changed("- See: The page shows no address.", "- See: The page is fast."),
                                    checklist=CHECKLIST.replace("Vague words: fast", "Vague words: Fast"))
        self.assertEqual(found, ["PRIV-1 has a vague word in its See line: fast"])

    def test_part_of_another_word_is_not_it(self):
        text = self.changed("- See: The page shows no address.", "- See: The page shows no address at breakfast, fastened or insecure-looking.")
        code, found = self.problems(analysis=text)
        self.assertEqual((code, found), (0, []))

    def test_in_a_do_line_or_a_question_it_is_allowed(self):
        text = self.changed("- Do: Renew a loan and read the page.", "- Do: Renew a loan twice, quickly, and read the page.")
        code, found = self.problems(analysis=text)
        self.assertEqual((code, found), (0, []))

    def test_the_list_is_read_from_the_checklist(self):
        checklist = CHECKLIST.replace("Vague words: fast,", "Vague words: shows, fast,")
        code, found = self.problems(checklist=checklist)
        self.assertEqual(found, ["PRIV-1 has a vague word in its See line: shows"])


class Reasons(Case):
    def test_words_that_are_not_a_reason(self):
        for reason in ("Out of scope.", "Not applicable", "N/A", "Does not apply.", "none", "Too hard to find out."):
            text = self.changed("- Reason: The story takes no new personal data: a renewal uses the loan the member already has.", "- Reason: " + reason)
            self.one_problem(text, "PRIV-2 gives no reason")

    def test_eight_words_are_enough_and_seven_are_not(self):
        old = "- Reason: The story takes no new personal data: a renewal uses the loan the member already has."
        code, found = self.problems(analysis=self.changed(old, "- Reason: The story takes no new data at all."))
        self.assertEqual(code, 0)
        self.one_problem(self.changed(old, "- Reason: The story takes no new data here."), "PRIV-2 gives no reason")   # seven


class TheStorySaidAgain(Case):
    def test_a_requirement_that_is_a_criterion_word_for_word(self):
        self.one_problem(self.changed("- Requirement: The member's address is not shown on the renewal page.", "- Requirement: A member can renew a loan."),
                         "PRIV-1 says a criterion of the story again, word for word")

    def test_capitals_and_the_full_stop_do_not_hide_it(self):
        self.one_problem(self.changed("- Requirement: The member's address is not shown on the renewal page.", "- Requirement: a member can RENEW a loan"),
                         "says a criterion of the story again")

    def test_a_gap_entry_that_is_a_criterion_word_for_word(self):
        story = STORY + "| AC-03 | The renewal is confirmed within not known seconds. |\n"
        code, found = self.problems(story=story, analysis=self.changed("| AC-02 | none |\n", "| AC-02 | none |\n| AC-03 | none |\n"))
        self.assertEqual(found, ["PERF-1 says a criterion of the story again, word for word"])

    def test_a_criterion_with_a_time_added_is_not_the_criterion(self):
        text = self.changed("- Requirement: The member's address is not shown on the renewal page.", "- Requirement: A member can renew a loan within 3 seconds.")
        self.assertEqual(self.problems(analysis=text), (0, []))


class TheTables(Case):
    def test_the_tester_table_says_yes_where_the_entry_says_no(self):
        self.one_problem(self.changed("| PRIV-1 | requirement | no | The developer, who can read the records. |", "| PRIV-1 | requirement | yes |  |"),
                         "the tester table disagrees with the entry PRIV-1")

    def test_the_tester_table_names_another_person(self):
        self.one_problem(self.changed("| no | The developer, who can read the records. |", "| no | The tester's manager, on request. |"),
                         "the tester table disagrees with the entry PRIV-1")

    def test_the_tester_table_gives_the_wrong_kind(self):
        self.one_problem(self.changed("| PERF-1 | number not known | yes |", "| PERF-1 | requirement | yes |"),
                         "the tester table disagrees with the entry PERF-1")

    def test_a_row_missing_from_the_tester_table(self):
        self.one_problem(self.changed("| PERF-1 | number not known | yes |  |\n", ""), "the tester table has no row for PERF-1")

    def test_a_row_for_an_entry_that_is_not_there(self):
        self.one_problem(self.changed("| PERF-1 | number not known | yes |  |\n", "| PERF-1 | number not known | yes |  |\n| PERF-2 | requirement | yes |  |\n"),
                         "the tester table has a row for PERF-2, which is not an entry a person verifies")

    def test_a_row_for_a_not_applicable(self):
        self.one_problem(self.changed("| PERF-1 | number not known | yes |  |\n", "| PERF-1 | number not known | yes |  |\n| PRIV-2 | requirement | yes |  |\n"),
                         "the tester table has a row for PRIV-2")

    def test_the_same_row_twice(self):
        self.one_problem(self.changed("| PERF-1 | number not known | yes |  |\n", "| PERF-1 | number not known | yes |  |\n" * 2),
                         "the tester table has PERF-1 twice")

    def test_the_count_line_with_other_numbers(self):
        self.one_problem(self.changed("A tester verifies 1. Someone else verifies 1.", "A tester verifies 2. Someone else verifies 0."),
                         "is not there once with the numbers of the entries: 1 and 1")

    def test_the_count_line_twice(self):
        self.one_problem(self.changed("A tester verifies 1. Someone else verifies 1.\n", "A tester verifies 1. Someone else verifies 1.\n" * 2),
                         "is not there once")

    def test_a_second_count_line_with_a_space_after_it(self):
        line = "A tester verifies 1. Someone else verifies 1.\n"
        for second in ("A tester verifies 9. Someone else verifies 0. \n", "  A tester verifies 9. Someone else verifies 0.\n",
                       "A tester verifies 9 and someone else none.\n"):
            self.one_problem(self.changed(line, line + second), "is not there once")

    def test_a_tester_row_that_cannot_be_read(self):
        self.one_problem(self.changed("## Questions for the owner", "| PERF-1 number not known yes |\n\n## Questions for the owner"),
                         "a row of the tester table cannot be read")

    def test_a_questions_row_that_cannot_be_read(self):
        row = "| PERF-1 | What is the longest wait we accept? | the product owner |\n"
        self.one_problem(self.changed(row, row + "| PERF-1 What? |\n"), "a row of the questions table cannot be read")

    def test_the_same_question_row_twice(self):
        row = "| PERF-1 | What is the longest wait we accept? | the product owner |\n"
        self.one_problem(self.changed(row, row * 2), "the questions table has PERF-1 twice")

    def test_the_count_line_missing(self):
        self.one_problem(self.changed("A tester verifies 1. Someone else verifies 1.\n", ""), "is not there once")

    def test_the_tester_section_missing(self):
        text = ANALYSIS[:ANALYSIS.index("## For the tester")] + ANALYSIS[ANALYSIS.index("## Questions for the owner"):]
        self.one_problem(text, "the section 'For the tester' is not there")

    def test_the_questions_table_asks_something_else(self):
        self.one_problem(self.changed("| PERF-1 | What is the longest wait we accept? |", "| PERF-1 | What is the shortest wait? |"),
                         "the questions table disagrees with the entry PERF-1")

    def test_the_questions_table_names_another_owner(self):
        self.one_problem(self.changed("accept? | the product owner |", "accept? | the developer |"), "the questions table disagrees with the entry PERF-1")

    def test_a_question_missing_from_the_table(self):
        self.one_problem(self.changed("| PERF-1 | What is the longest wait we accept? | the product owner |\n", ""),
                         "the questions table has no row for PERF-1")

    def test_a_question_for_an_entry_that_is_not_a_gap(self):
        row = "| PERF-1 | What is the longest wait we accept? | the product owner |\n"
        self.one_problem(self.changed(row, row + "| PRIV-1 | Why? | the product owner |\n"),
                         "the questions table has a row for PRIV-1, which is not a NUMBER NOT KNOWN entry")

    def test_the_questions_section_missing(self):
        text = ANALYSIS[:ANALYSIS.index("## Questions for the owner")] + ANALYSIS[ANALYSIS.index("## Tied to the story"):]
        self.one_problem(text, "the section 'Questions for the owner' is not there")

    def test_removing_an_entry_leaves_its_rows_behind(self):
        text = ANALYSIS[:ANALYSIS.index("### PERF-1")] + ANALYSIS[ANALYSIS.index("## Privacy"):]
        code, found = self.problems(analysis=text)
        # no entry; the count line; the tester row; the question row; the AC-01 row and the count line of the ties
        self.assertEqual(len(found), 6, found)

    def test_a_reason_of_marks_only_or_of_letters_the_tool_cannot_count(self):
        old = "- Reason: The story takes no new personal data: a renewal uses the loan the member already has."
        for reason in (".", "---", "???", "\u041d\u0435 \u043f\u0440\u0438\u043c\u0435\u043d\u0438\u043c\u043e."):
            self.one_problem(self.changed(old, "- Reason: " + reason), "PRIV-2 gives no reason")

    def test_the_same_words_said_over_are_not_eight_words(self):
        old = "- Reason: The story takes no new personal data: a renewal uses the loan the member already has."
        for reason in ("n/a n/a n/a n/a", "a a a a a a a a", "Out of scope, out of scope, out of scope, out of scope."):
            self.one_problem(self.changed(old, "- Reason: " + reason), "PRIV-2 gives no reason")


class WhatDoesNotShowOnThePage(Case):
    def test_an_entry_inside_a_comment(self):
        text = self.changed("### PRIV-2 · NOT APPLICABLE", "<!--\n### PRIV-2 · NOT APPLICABLE")
        text = text.replace("## For the tester", "-->\n\n## For the tester")
        code, found = self.problems(analysis=text)
        self.assertEqual(code, 2)
        self.assertEqual(len(found), 2, found)
        for line in found:
            self.assertIn("a comment or a code fence", line)

    def test_a_comment_on_one_line(self):
        self.one_problem(self.changed("## Privacy\n", "## Privacy\n\n<!-- to do -->\n"), "a comment or a code fence")

    def test_an_entry_inside_a_code_fence(self):
        for fence in ("```", "~~~", "  ```text"):
            text = self.changed("### PRIV-2 · NOT APPLICABLE", fence + "\n### PRIV-2 · NOT APPLICABLE")
            text = text.replace("## For the tester", fence + "\n\n## For the tester")
            code, found = self.problems(analysis=text)
            self.assertEqual((code, len(found)), (2, 2), found)
            for line in found:
                self.assertIn("a comment or a code fence", line)

    def test_code_in_a_line_is_allowed(self):
        code, found = self.problems(analysis=self.changed("Renew a loan and read the page.", "Open `http://` and read the page."))
        self.assertEqual((code, found), (0, []))

    def test_an_entry_above_the_first_area(self):
        text = self.changed("## Performance\n", "### PERF-9 · REQUIREMENT\n\n- Requirement: It is fast.\n\n## Performance\n")
        self.one_problem(text, "above the first area heading")


class TheTiesTable(Case):
    ROW = "| AC-01 | PERF-1 |\n"
    COUNT = "1 entry is tied to a criterion of the story. 1 is flagged NEW, because the story has nothing on it.\n"

    def test_the_section_missing(self):
        text = ANALYSIS[:ANALYSIS.index("## Tied to the story")]
        self.one_problem(text, "the section 'Tied to the story' is not there")

    def test_a_criterion_with_no_row(self):
        self.one_problem(self.changed("| AC-02 | none |\n", ""), "the ties table has no row for AC-02")

    def test_no_row_for_new(self):
        self.one_problem(self.changed("| NEW | PRIV-1 |\n", ""), "the ties table has no row for NEW")

    def test_a_row_that_names_another_entry(self):
        self.one_problem(self.changed(self.ROW, "| AC-01 | PRIV-1 |\n"), "the ties table disagrees with the entries on AC-01")

    def test_a_row_that_leaves_an_entry_out(self):
        self.one_problem(self.changed(self.ROW, "| AC-01 | none |\n"), "the ties table disagrees with the entries on AC-01")

    def test_none_where_an_entry_is_tied(self):
        self.one_problem(self.changed("| AC-02 | none |", "| AC-02 | PERF-1 |"), "the ties table disagrees with the entries on AC-02")

    def test_a_row_for_a_criterion_the_story_does_not_have(self):
        self.one_problem(self.changed(self.ROW, self.ROW + "| AC-09 | none |\n"), "the ties table has a row for AC-09, and the story has no AC-09")

    def test_the_same_row_twice(self):
        self.one_problem(self.changed(self.ROW, self.ROW * 2), "the ties table has AC-01 twice")

    def test_a_row_that_cannot_be_read(self):
        self.one_problem(self.changed(self.ROW, self.ROW + "| AC-01 PERF-1 |\n"), "a row of the ties table cannot be read")

    def test_the_count_line_with_other_numbers(self):
        self.one_problem(self.changed(self.COUNT, self.COUNT.replace("1 entry is", "2 entries are")), "is not there once with the numbers of the entries: 1 and 1")
        self.one_problem(self.changed(self.COUNT, self.COUNT.replace("1 is flagged", "0 are flagged")), "is not there once with the numbers of the entries: 1 and 1")

    def test_the_count_line_missing_or_twice(self):
        self.one_problem(self.changed(self.COUNT, ""), "is not there once")
        self.one_problem(self.changed(self.COUNT, self.COUNT * 2), "is not there once")
        self.one_problem(self.changed(self.COUNT, self.COUNT + "9 entries are tied to a criterion of the story, more or less.\n"), "is not there once")

    def test_an_entry_tied_to_two_criteria_is_in_both_rows(self):
        text = self.changed("- Tied to: AC-01", "- Tied to: AC-01, AC-02").replace("| AC-02 | none |", "| AC-02 | PERF-1 |")
        code, found = self.problems(analysis=text)
        self.assertEqual((code, found), (0, []))

    def test_entries_are_listed_in_the_order_of_the_analysis(self):
        text = self.changed("- Tied to: NEW", "- Tied to: AC-01").replace(self.ROW, "| AC-01 | PRIV-1, PERF-1 |\n")
        text = text.replace("| NEW | PRIV-1 |", "| NEW | none |").replace(self.COUNT, "2 entries are tied to a criterion of the story. 0 are flagged NEW, because the story has nothing on them.\n")
        self.one_problem(text, "the ties table disagrees with the entries on AC-01")

    def test_a_not_applicable_entry_is_in_no_row(self):
        self.one_problem(self.changed("| NEW | PRIV-1 |", "| NEW | PRIV-1, PRIV-2 |"), "the ties table disagrees with the entries on NEW")


class Refused(Case):
    def refused(self, words, **files):
        code, text = self.run_tool(**files)
        self.assertEqual(code, 1)
        self.assertTrue(text.startswith("REFUSED: "), text)
        self.assertIn(words, text)
        self.assertEqual(text.count("\n"), 1)

    def test_a_story_with_no_criterion(self):
        self.refused("the story has no numbered criterion", story="# A story\n\n1. A member can renew a loan.\n")

    def test_a_story_with_a_criterion_twice(self):
        self.refused("the story has the criterion AC-01 twice", story=STORY + "| AC-01 | Again. |\n")

    def test_a_checklist_with_no_area(self):
        self.refused("the checklist has no area", checklist="# Checklist\n\nVague words: fast\n")

    def test_a_checklist_with_an_area_twice(self):
        self.refused("the checklist has the area PERF twice", checklist=CHECKLIST.replace("| PRIV | Privacy |", "| PERF | Privacy |"))

    def test_a_checklist_row_the_tool_cannot_read_is_not_passed_over(self):
        for row in ("| A11Y | Usability | Can a new user do it? |", "| COST | Run-cost | What does it cost? |",
                    "| COST | Cost | What? | ", "| COST | Cost |", "|COST|Cost|What?|", "| cost | Cost | What? |"):
            self.refused("the checklist has a table row that cannot be read as an area (line 7)",
                         checklist=CHECKLIST.replace("\nVague words", row + "\n\nVague words"))

    def test_a_story_row_the_tool_cannot_read_is_not_passed_over(self):
        for row in ("| AC-100 | Too many digits. |", "| AC-03 | A space after the bar. | ", "|AC-03|No spaces.|"):
            self.refused("the story has a table row that cannot be read as a criterion (line 7)", story=STORY + row + "\n")

    def test_two_areas_with_one_name(self):
        self.refused("the checklist has the area OPS twice", checklist=CHECKLIST.replace("| PRIV | Privacy |", "| OPS | Performance |"))

    def test_an_area_name_of_two_words(self):
        checklist = CHECKLIST.replace("| PRIV | Privacy |", "| PRIV | Personal data |")
        code, found = self.problems(checklist=checklist, analysis=ANALYSIS.replace("## Privacy", "## Personal data"))
        self.assertEqual((code, found), (0, []))

    def test_a_row_with_the_code_CODE_is_an_area_like_any_other(self):
        code, found = self.problems(checklist=CHECKLIST.replace("\nVague words", "| CODE | Area | Ask |\n\nVague words"))
        self.assertEqual(found, ["Area has no entry: the heading '## Area' is not there"])

    def test_vague_words_on_an_indented_line_are_not_read(self):
        self.refused("no line that starts 'Vague words: '", checklist=CHECKLIST.replace("Vague words: ", "  Vague words: "))

    def test_a_zero_byte(self):
        self.refused("a zero byte", analysis=ANALYSIS + "\x00")

    def test_a_file_of_exactly_the_largest_size_is_read(self):
        code, text = self.run_tool(analysis=ANALYSIS + "x" * (200_000 - len(ANALYSIS.encode("utf-8"))))
        self.assertEqual(code, 0)     # the added letters stand in the last section, outside every entry
        self.assertNotIn("REFUSED", text)

    def test_a_checklist_with_no_vague_words(self):
        self.refused("no line that starts 'Vague words: '", checklist=CHECKLIST.replace("Vague words: ", "Words: "))

    def test_a_file_that_is_not_there(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = nfr.main(["check", "--story", self.put("s.md", STORY), "--checklist", self.put("c.md", CHECKLIST),
                             "--analysis", os.path.join(self.dir.name, "none.md")])
        self.assertEqual(code, 1)
        self.assertEqual(out.getvalue(), "REFUSED: there is no analysis file none.md. Nothing was written.\n")

    def test_a_folder_given_as_a_file(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = nfr.main(["check", "--story", self.dir.name, "--checklist", self.put("c.md", CHECKLIST), "--analysis", self.put("a.md", ANALYSIS)])
        self.assertEqual(code, 1)
        self.assertIn("is not an ordinary file", out.getvalue())

    def test_a_link_is_not_followed(self):
        target = self.put("real.md", ANALYSIS)
        link = os.path.join(self.dir.name, "link.md")
        os.symlink(target, link)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = nfr.main(["check", "--story", self.put("s.md", STORY), "--checklist", self.put("c.md", CHECKLIST), "--analysis", link])
        self.assertEqual(code, 1)
        self.assertIn("is not an ordinary file", out.getvalue())

    def test_a_file_too_large(self):
        self.refused("larger than 200000 bytes", analysis=ANALYSIS + "x" * 200_000)

    def test_a_file_that_is_not_text(self):
        path = self.put("a.md", "")
        with open(path, "wb") as handle:
            handle.write(b"\xff\xfe\x00")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = nfr.main(["check", "--story", self.put("s.md", STORY), "--checklist", self.put("c.md", CHECKLIST), "--analysis", path])
        self.assertEqual(code, 1)
        self.assertIn("is not UTF-8 text", out.getvalue())

    def test_windows_line_endings(self):
        self.refused("Windows line ending", analysis=ANALYSIS.replace("\n", "\r\n"))

    def test_wrong_use(self):
        for args in ([], ["check"], ["list", "--story", "a", "--checklist", "b", "--analysis", "c"], ["check", "--story", "a"]):
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                code = nfr.main(args)
            self.assertEqual(code, 1, args)
            self.assertTrue(out.getvalue().startswith("REFUSED: wrong use."), args)

    def test_a_fault_nobody_foresaw_is_one_line(self):
        saved = nfr.check
        nfr.check = lambda *a: 1 / 0
        self.addCleanup(setattr, nfr, "check", saved)
        code, text = self.run_tool()
        self.assertEqual(code, 1)
        self.assertEqual(text, "REFUSED: the tool met something its author did not foresee (ZeroDivisionError). This is a fault in the tool.\n")


class AsAProgram(Case):
    def test_exit_codes_and_a_quiet_error_channel(self):
        tool = os.path.join(os.path.dirname(HERE), "nfr.py")
        fixed = ["--story", self.put("s.md", STORY), "--checklist", self.put("c.md", CHECKLIST), "--analysis"]
        good = self.put("good.md", ANALYSIS)
        bad = self.put("bad.md", ANALYSIS.replace("within [not known] seconds", "within 3 seconds"))
        for path, code in ((good, 0), (bad, 2), (os.path.join(self.dir.name, "none.md"), 1)):
            done = subprocess.run([sys.executable, "-B", tool, "check"] + fixed + [path], capture_output=True, text=True)
            self.assertEqual(done.returncode, code, path)
            self.assertEqual(done.stderr, "")

    def test_output_that_cannot_be_written_is_exit_code_1_and_no_python_error(self):
        tool = os.path.join(os.path.dirname(HERE), "nfr.py")
        args = ["--story", self.put("s.md", STORY), "--checklist", self.put("c.md", CHECKLIST), "--analysis"]
        for last in (self.put("good.md", ANALYSIS), os.path.join(self.dir.name, "none.md")):
            with open(os.devnull, "r") as closed_for_writing:
                done = subprocess.run([sys.executable, "-B", tool, "check"] + args + [last],
                                      stdout=closed_for_writing, stderr=subprocess.PIPE, text=True)
            self.assertEqual((done.returncode, done.stderr), (1, ""))

    def test_it_writes_no_file(self):
        self.run_tool()
        self.assertEqual(sorted(os.listdir(self.dir.name)), ["analysis.md", "checklist.md", "story.md"])

    def test_many_problems_are_counted_in_full_and_shown_up_to_200(self):
        entries = "".join("### PERF-%d · REQUIREMENT\n\n" % n for n in range(1, 100))
        text = ANALYSIS.replace("### PERF-1 · NUMBER NOT KNOWN", entries + "### PERF-1 · NUMBER NOT KNOWN")
        code, out = self.run_tool(analysis=text)
        self.assertEqual(out.count("PROBLEM"), 200)
        self.assertIn("more problems that are not shown.", out)


class TheRealFiles(unittest.TestCase):
    """The participant's own files. Read only."""
    ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "context", "nfr")

    def run_tool(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = nfr.main(["check"] + [part for name in ("story", "checklist", "analysis")
                                         for part in ("--" + name, os.path.join(self.ROOT, name + ".md"))])
        return code, out.getvalue()

    def test_the_analysis_passes(self):
        code, text = self.run_tool()
        self.assertEqual(code, 0, text)

    def test_the_counts_taken_by_plain_search_after_the_readers_corrections(self):
        code, text = self.run_tool()
        for line in ("Areas on the checklist: 7. Criteria in the story: 8.",
                     "  Performance      3 entries", "  Accessibility    4 entries", "  Security         6 entries",
                     "  Privacy          5 entries", "  Availability     6 entries", "  Auditability     4 entries",
                     "  Supportability   3 entries",
                     "Entries: 31. REQUIREMENT: 17. NUMBER NOT KNOWN: 13. NOT APPLICABLE: 1.",
                     "Requirements with both a Do and a See: 17 of 17.",
                     "Gaps marked [not known]: 18, in 13 entries. With a question and an owner: 13 of 13.",
                     "Tied to a criterion of the story: 16. Flagged NEW: 14.",
                     "A tester verifies: 20. Someone else verifies: 10.",
                     "Note, not a problem. Criteria no requirement bears on: AC-02."):
            self.assertIn(line + "\n", text)

    def test_the_checklist_names_the_seven_areas_of_the_quest(self):
        with open(os.path.join(self.ROOT, "checklist.md"), encoding="utf-8") as handle:
            areas, vague = nfr.read_checklist(handle.read().split("\n"))
        self.assertEqual([name for code, name in areas], ["Performance", "Accessibility", "Security", "Privacy",
                                                          "Availability", "Auditability", "Supportability"])
        for word in ("fast", "secure", "easy", "reliable"):
            self.assertIn(word, vague)

    def test_the_analysis_has_no_measure_line_left(self):
        with open(os.path.join(self.ROOT, "analysis.md"), encoding="utf-8") as handle:
            self.assertNotIn("- Measure:", handle.read())


if __name__ == "__main__":
    unittest.main()
