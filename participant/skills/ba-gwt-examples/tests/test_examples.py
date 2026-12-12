"""Tests of examples.py. What is expected is written here by hand; it is never taken from the tool."""
import contextlib
import hashlib
import io
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import examples  # noqa: E402

TOOL = HERE.parent / "examples.py"
CONTEXT = HERE.parent.parent.parent / "context" / "examples"
STORY = CONTEXT / "story-with-examples.md"
RULES_FILE = CONTEXT / "example-rules.md"

BASE = """# A small story

Some words before the rules.

## Rules

A sentence that is not a rule.

1. A basket may hold at most 3 parcels.
2. A parcel over 20 kg is refused.

## Examples

### Example 1.1 (for rule 1)

Shows: failure. A fourth parcel is refused.

```
Given a basket holds 3 parcels
When a courier adds 1 parcel
Then the parcel is refused
```

### Example 2.1 (for rule 2)

Shows: boundary. Exactly 20 kg is accepted.

```
Given a parcel weighs <weight> kg
And the basket holds 0 parcels
When a courier adds the parcel
Then the parcel is <outcome>
```

| weight | outcome |
|---|---|
| 20 | accepted |
| 21 | refused |
"""


def run(argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            code = examples.main(argv)
        except BaseException as escaped:  # the tool must never let one out; a test then fails on the code
            code = f"an error escaped: {type(escaped).__name__}"
    return code, out.getvalue()


class Case(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = os.path.join(self.folder.name, "story.md")

    def write(self, text, raw=None):
        with open(self.path, "wb") as handle:
            handle.write(raw if raw is not None else text.encode("utf-8"))

    def go(self, command, text=None, raw=None):
        if text is not None or raw is not None:
            self.write(text, raw)
        return run([command, "--story", self.path])

    def change(self, old, new, text=BASE):
        self.assertEqual(text.count(old), 1, old)
        return text.replace(old, new)

    def problems(self, text):
        code, out = self.go("check", text)
        found = [line for line in out.splitlines() if line.startswith("PROBLEM")]
        self.assertEqual(code, 2 if found else 0, out)
        self.assertIn("RESULT: FAIL" if found else "RESULT: PASS", out)
        self.assertIn(f"Problems: {len(found)}\n", out)
        return found

    def only(self, text, expected):
        self.assertEqual(self.problems(text), [expected])

    def refused(self, argv, words):
        code, out = run(argv)
        self.assertEqual(code, 1, out)
        self.assertEqual(len(out.splitlines()), 1, out)
        self.assertTrue(out.startswith("REFUSED: "), out)
        self.assertTrue(out.endswith(". Nothing was written.\n"), out)
        self.assertIn(words, out)


class TheBaseStory(Case):
    def test_passes(self):
        self.assertEqual(self.problems(BASE), [])

    def test_check_counts(self):
        _, out = self.go("check", BASE)
        for line in (
            "Check of story.md", "Rules: 2, numbered 1, 2", "Examples: 2", "  rule 1: 1 example: 1.1",
            "  rule 2: 1 example: 2.1", "  linked to no rule: 0",
            "Kinds: 1 failure, 1 boundary, 0 value, 0 with no kind", "Given lines: 2", "When lines: 2",
            "Then lines: 2", "And lines: 1", "Tables: 1", "  Example 2.1: 2 columns, 2 cases",
            "Vague words: 0 found. 7 steps and 4 table cells were searched for the 48 listed words.",
            "Lines not read: 1 in the Rules section that are not rules, 2 outside the rules and the examples.",
        ):
            self.assertIn(line + "\n", out)

    def test_the_lines_by_criterion_say_exactly_what_is_checked(self):
        _, out = self.go("check", BASE)
        self.assertIn("""By criterion of the quest:
  1  0 problems   checked: rules numbered 1, 2, 3 in order
  2  0 problems   checked: every rule has an example; every example names a rule that is there
  3  0 problems   checked: concrete values; no listed vague word; tables filled
  4  0 problems   checked: at least one example shows a boundary or a failure
  5  0 problems   checked: every example has a Shows line with one of the three kinds
  6  0 problems   checked: one Given, one When, one Then; And only after Given; nothing unread in an example
  7  0 problems   checked: no steps, tables or numbered lines outside their places
""", out)

    def test_the_file_fingerprint_is_the_sha256_of_its_bytes(self):
        import hashlib
        _, out = self.go("check", BASE)
        self.assertIn("sha256 of the file: " + hashlib.sha256(BASE.encode()).hexdigest() + "\n", out)

    def test_says_what_it_does_not_show(self):
        _, out = self.go("check", BASE)
        self.assertIn("What this check does not show:", out)
        self.assertIn("only\nrepeats its rule", out)

    def test_list(self):
        code, out = self.go("list", BASE)
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), [
            "Rules of story.md: 2",
            "  1. A basket may hold at most 3 parcels.   [line 9]",
            "  2. A parcel over 20 kg is refused.   [line 10]",
            "Examples: 2",
            "  1.1  for rule 1  failure  3 steps   [line 14]",
            "       shows: A fourth parcel is refused.",
            "  2.1  for rule 2  boundary  4 steps, a table of 2 cases   [line 24]",
            "       shows: Exactly 20 kg is accepted.",
            "Lines not read: 1 in the Rules section that are not rules, 2 outside the rules and the examples.",
            "Problems: 0",
        ])

    def test_cases_writes_each_row_out(self):
        code, out = self.go("cases", BASE)
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), [
            "Example 1.1",
            "  Given a basket holds 3 parcels",
            "  When a courier adds 1 parcel",
            "  Then the parcel is refused",
            "Example 2.1 with weight = 20, outcome = accepted",
            "  Given a parcel weighs 20 kg",
            "  And the basket holds 0 parcels",
            "  When a courier adds the parcel",
            "  Then the parcel is accepted",
            "Example 2.1 with weight = 21, outcome = refused",
            "  Given a parcel weighs 21 kg",
            "  And the basket holds 0 parcels",
            "  When a courier adds the parcel",
            "  Then the parcel is refused",
            "Cases of story.md: 3, from 2 examples.",
            "Problems: 0",
        ])

    def test_list_and_cases_point_to_check_when_there_are_problems(self):
        text = self.change("Given a basket holds 3 parcels", "Given a basket holds some parcels")
        for command in ("list", "cases"):
            code, out = self.go(command, text)
            self.assertEqual(code, 0)
            self.assertTrue(out.endswith("Problems: 1 (run check to see them)\n"), out)

    def test_same_file_same_output(self):
        self.assertEqual(self.go("check", BASE), self.go("check"))

    def test_the_file_is_not_changed(self):
        self.write(BASE)
        before = (pathlib.Path(self.path).read_bytes(), os.stat(self.path).st_mtime_ns, os.listdir(self.folder.name))
        for command in ("list", "cases", "check"):
            self.go(command)
        after = (pathlib.Path(self.path).read_bytes(), os.stat(self.path).st_mtime_ns, os.listdir(self.folder.name))
        self.assertEqual(before, after)

    def test_windows_line_ends_and_a_byte_order_mark(self):
        code, out = self.go("check", raw=b"\xef\xbb\xbf" + BASE.replace("\n", "\r\n").encode())
        self.assertEqual(code, 0, out)
        self.assertIn("Examples: 2\n", out)

    def test_a_byte_order_mark_before_the_rules_heading(self):
        code, out = self.go("check", raw=b"\xef\xbb\xbf" + BASE[BASE.index("## Rules"):].encode())
        self.assertEqual(code, 0, out)
        self.assertIn("Rules: 2, numbered 1, 2\n", out)
        self.assertIn("1 in the Rules section that are not rules, 0 outside the rules and the examples", out)

    def test_a_carriage_return_alone_ends_a_line(self):
        code, out = self.go("check", raw=BASE.replace("\n", "\r").encode())
        self.assertEqual(code, 0, out)
        self.assertIn("Then lines: 2\n", out)


class Rules(Case):
    def test_no_rule(self):
        text = self.change("1. A basket may hold at most 3 parcels.\n2. A parcel over 20 kg is refused.\n", "")
        found = self.problems(text)
        self.assertEqual(found[0], "PROBLEM (criterion 1): the Rules section: holds no rule written '1. text'")
        self.assertIn("PROBLEM (criterion 2): Example 1.1: names rule 1, which is not there", found)
        self.assertIn("PROBLEM (criterion 2): Example 2.1: names rule 2, which is not there", found)
        self.assertEqual(len(found), 3)

    def test_a_gap_in_the_numbers(self):
        text = self.change("2. A parcel", "3. A parcel")
        found = self.problems(text)
        self.assertIn("PROBLEM (criterion 1): line 10: rule numbered 3 where 2 was expected", found)

    def test_the_same_number_twice(self):
        text = self.change("2. A parcel", "1. A parcel")
        self.assertIn("PROBLEM (criterion 1): line 10: rule numbered 1 where 2 was expected", self.problems(text))

    def test_rules_not_starting_at_1(self):
        text = self.change("1. A basket", "0. A basket")
        self.assertIn("PROBLEM (criterion 1): line 9: looks like a rule but is not written '1. text': "
                      "0. A basket may hold at most 3 parcels.", self.problems(text))

    def test_a_bracket_where_the_dot_belongs(self):
        text = self.change("2. A parcel", "2) A parcel")
        found = self.problems(text)
        self.assertIn("PROBLEM (criterion 1): line 10: looks like a rule but is not written '1. text': "
                      "2) A parcel over 20 kg is refused.", found)
        self.assertIn("PROBLEM (criterion 2): Example 2.1: names rule 2, which is not there", found)

    def test_an_indented_rule(self):
        text = self.change("2. A parcel", "  2. A parcel")
        self.assertIn("PROBLEM (criterion 1): line 10: looks like a rule but is not written '1. text': "
                      "  2. A parcel over 20 kg is refused.", self.problems(text))

    def test_a_rule_with_no_text(self):
        text = self.change("2. A parcel over 20 kg is refused.", "2. ")
        self.assertIn("PROBLEM (criterion 1): line 10: looks like a rule but is not written '1. text': 2.",
                      self.problems(text))

    def test_a_number_of_five_digits_is_not_a_rule(self):
        text = self.change("2. A parcel", "12345. A parcel")
        self.assertIn("PROBLEM (criterion 1): line 10: looks like a rule but is not written '1. text': "
                      "12345. A parcel over 20 kg is refused.", self.problems(text))

    def test_a_number_of_four_digits_is_read_as_a_rule(self):
        text = self.change("2. A parcel", "1234. A parcel")
        self.assertIn("PROBLEM (criterion 1): line 10: rule numbered 1234 where 2 was expected",
                      self.problems(text))

    def test_lines_that_look_like_rules(self):
        for line in ("3 . A rule.", "3.A rule.", "3.  A rule.", "3 ) A rule."):
            with self.subTest(line=line):
                found = self.problems(self.change("A sentence that is not a rule.", line))
                self.assertEqual(found, ["PROBLEM (criterion 1): line 7: looks like a rule but is not written "
                                         f"'1. text': {line}"])

    def test_section_headings_with_spaces_at_the_end_are_read(self):
        text = self.change("## Rules\n", "## Rules  \n")
        self.assertEqual(self.problems(self.change("## Examples\n", "## Examples \t\n", text)), [])

    def test_a_heading_of_the_third_level_outside_the_examples_ends_nothing_it_should_not(self):
        text = BASE + "\n## Later\n\n### A heading\n\nShows: value. Prose here.\n"
        self.only(text, "PROBLEM (criterion 7): line 42: a heading of the third level stands outside the "
                        "Examples section: ### A heading")

    def test_a_rule_with_no_example(self):
        text = self.change("2. A parcel over 20 kg is refused.\n",
                           "2. A parcel over 20 kg is refused.\n3. A basket is emptied at 18:00.\n")
        self.only(text, "PROBLEM (criterion 2): rule 3: has no example")

    def test_a_numbered_line_outside_the_rules_section(self):
        text = self.change("Some words before the rules.", "3. A rule hidden above.")
        self.only(text, "PROBLEM (criterion 7): line 3: a numbered line stands outside the Rules section: "
                        "3. A rule hidden above.")

    def test_a_numbered_line_between_the_examples_heading_and_the_first_example(self):
        text = self.change("## Examples\n", "## Examples\n\n3. A late rule.\n")
        self.only(text, "PROBLEM (criterion 7): line 14: a numbered line stands outside the Rules section: "
                        "3. A late rule.")

    def test_a_numbered_line_inside_an_example_is_an_unread_line(self):
        text = self.change("Shows: failure. A fourth parcel is refused.\n",
                           "Shows: failure. A fourth parcel is refused.\n\n3. A rule in hiding.\n")
        self.only(text, "PROBLEM (criterion 6): Example 1.1: line 18 is not read by the check "
                        "(not a Shows line, a step in a block or a table): 3. A rule in hiding.")


class Links(Case):
    def test_an_example_for_a_rule_that_is_not_there(self):
        text = self.change("### Example 1.1 (for rule 1)", "### Example 5.1 (for rule 5)")
        self.assertEqual(self.problems(text), [
            "PROBLEM (criterion 2): rule 1: has no example",
            "PROBLEM (criterion 2): Example 5.1: names rule 5, which is not there",
        ])

    def test_number_and_for_rule_disagree(self):
        text = self.change("### Example 1.1 (for rule 1)", "### Example 1.1 (for rule 2)")
        self.assertEqual(self.problems(text), [
            "PROBLEM (criterion 2): rule 1: has no example",
            "PROBLEM (criterion 2): Example 1.1: says '(for rule 2)' but its number starts with 1",
        ])

    def test_a_disagreeing_example_is_listed_as_linked_to_no_rule(self):
        _, out = self.go("check", self.change("### Example 1.1 (for rule 1)", "### Example 1.1 (for rule 2)"))
        self.assertIn("  rule 1: 0 examples\n", out)
        self.assertIn("  linked to no rule: 1: Example 1.1\n", out)

    def test_the_same_example_number_twice(self):
        text = self.change("### Example 2.1 (for rule 2)", "### Example 1.1 (for rule 1)")
        found = self.problems(text)
        self.assertIn("PROBLEM (criterion 2): Example 1.1: is there twice: on line 14 and on line 24", found)
        self.assertIn("PROBLEM (criterion 2): rule 2: has no example", found)

    def test_a_gap_in_the_example_numbers(self):
        text = self.change("### Example 1.1 (for rule 1)", "### Example 1.2 (for rule 1)")
        self.only(text, "PROBLEM (criterion 2): rule 1: its examples are numbered 1.2; expected 1.1")

    def test_example_numbers_out_of_order(self):
        second = BASE[BASE.index("### Example 1.1"):BASE.index("### Example 2.1")].replace("1.1", "1.2")
        first = second.replace("1.2", "1.1")
        text = self.change(first, second + first)
        self.only(text, "PROBLEM (criterion 2): rule 1: its examples are numbered 1.2, 1.1; "
                        "expected 1.1 to 1.2 in order")

    def test_headings_that_are_not_read_as_examples(self):
        for heading in ("### Example 1.1", "### Example 1.1 (rule 1)", "### example 1.1 (for rule 1)",
                        "### Example 1.1 (for rule 1) extra", "### Example 01.1 (for rule 1)",
                        "### Example 1.0 (for rule 1)", "### Example 1.12345 (for rule 1)", "### Notes"):
            with self.subTest(heading=heading):
                found = self.problems(self.change("### Example 1.1 (for rule 1)", heading))
                self.assertIn("PROBLEM (criterion 2): line 14: heading not read as an example; "
                              f"write '### Example 1.2 (for rule 1)': {heading}", found)
                self.assertIn("PROBLEM (criterion 2): rule 1: has no example", found)

    def test_a_heading_not_read_is_still_checked_inside_and_counted(self):
        text = self.change("### Example 1.1 (for rule 1)", "### Notes")
        text = self.change("Then the parcel is refused\n```\n\n### Example 2.1",
                           "Then the parcel is refused\nAnd a bell rings\n```\n\n### Example 2.1", text)
        code, out = self.go("check", text)
        self.assertIn("PROBLEM (criterion 6): the heading on line 14: line 22: 'And' after Then; "
                      "two outcomes are two examples\n", out)
        self.assertIn("Examples: 2\n", out)
        self.assertIn("  linked to no rule: 1: the heading on line 14\n", out)

    def test_an_example_heading_outside_the_examples_section(self):
        text = self.change("A sentence that is not a rule.", "### Example 1.2 (for rule 1)")
        self.only(text, "PROBLEM (criterion 7): line 7: a heading of the third level stands outside the "
                        "Examples section: ### Example 1.2 (for rule 1)")

    def test_an_example_in_a_section_after_the_examples(self):
        extra = "\n## Later\n\n### Example 1.2 (for rule 1)\n\n```\nGiven 1 thing\nWhen it moves\nThen it stops\n```\n"
        found = self.problems(BASE + extra)
        self.assertEqual(found, [
            "PROBLEM (criterion 7): line 42: a heading of the third level stands outside the Examples section: "
            "### Example 1.2 (for rule 1)",
            "PROBLEM (criterion 7): line 44: a block of steps stands outside an example",
        ])


class Shows(Case):
    LINE = "Shows: failure. A fourth parcel is refused."

    def test_no_shows_line(self):
        self.only(self.change(self.LINE + "\n", ""), "PROBLEM (criterion 5): Example 1.1: has no 'Shows:' line")

    def test_two_shows_lines(self):
        text = self.change(self.LINE, self.LINE + "\nShows: value. And more.")
        self.only(text, "PROBLEM (criterion 5): Example 1.1: has 2 'Shows:' lines; exactly 1 is needed")

    def test_a_kind_that_is_not_one_of_the_three(self):
        text = self.change(self.LINE, "Shows: happy. A parcel fits.")
        self.only(text, "PROBLEM (criterion 5): Example 1.1: its Shows line names the kind 'happy'; "
                        "the kinds are value, boundary and failure")

    def test_a_kind_in_capitals(self):
        text = self.change(self.LINE, "Shows: Failure. A fourth parcel is refused.")
        self.only(text, "PROBLEM (criterion 5): Example 1.1: its Shows line names the kind 'Failure'; "
                        "the kinds are value, boundary and failure")

    def test_shows_lines_not_written_in_the_form(self):
        for line in ("Shows: failure.", "Shows: failure", "Shows:failure. Text.", "Shows: failure, text.",
                     "Shows: failure.  ", "Shows:"):
            with self.subTest(line=line):
                found = self.problems(self.change(self.LINE, line))
                self.assertEqual(found, ["PROBLEM (criterion 5): Example 1.1: its Shows line is not written "
                                         f"'Shows: boundary. What it makes clear.': {line.rstrip()}"])

    def test_a_shows_sentence_with_no_letter(self):
        for line in ("Shows: failure. .", "Shows: failure. 12", "Shows: failure. ???"):
            with self.subTest(line=line):
                self.only(self.change(self.LINE, line), "PROBLEM (criterion 5): Example 1.1: its Shows line is not "
                                                        f"written 'Shows: boundary. What it makes clear.': {line}")

    def test_shows_lines_that_only_look_like_one(self):
        for line in ("Shows: fail2. A fourth parcel.", "Shows: a_b. A parcel."):
            with self.subTest(line=line):
                self.only(self.change(self.LINE, line), "PROBLEM (criterion 5): Example 1.1: its Shows line is not "
                                                        f"written 'Shows: boundary. What it makes clear.': {line}")
        self.assertEqual(self.problems(self.change(self.LINE, "Shows failure. A fourth parcel.")), [
            "PROBLEM (criterion 5): Example 1.1: has no 'Shows:' line",
            "PROBLEM (criterion 6): Example 1.1: line 16 is not read by the check "
            "(not a Shows line, a step in a block or a table): Shows failure. A fourth parcel.",
        ])

    def test_an_example_with_a_bad_shows_line_counts_as_no_kind(self):
        _, out = self.go("check", self.change(self.LINE, "Shows: happy. A parcel fits."))
        self.assertIn("Kinds: 0 failure, 1 boundary, 0 value, 1 with no kind\n", out)

    def test_an_unread_heading_is_counted_as_with_no_kind_and_listed_so(self):
        text = self.change("### Example 1.1 (for rule 1)", "### Notes")
        _, out = self.go("check", text)
        self.assertIn("Examples: 2\n", out)
        self.assertIn("Kinds: 1 failure, 1 boundary, 0 value, 0 with no kind\n", out)
        _, out = self.go("check", self.change(self.LINE + "\n", "", text))
        self.assertIn("Kinds: 0 failure, 1 boundary, 0 value, 1 with no kind\n", out)
        _, out = self.go("list", text)
        self.assertIn("  not read as an example   [line 14]: ### Notes\n", out)
        _, out = self.go("cases")
        self.assertNotIn("None", out)
        self.assertIn("Cases of story.md: 2, from 1 example.\n", out)
        self.assertTrue(out.startswith("Example 2.1 with weight = 20, outcome = accepted\n"), out)

    def test_list_says_no_kind(self):
        _, out = self.go("list", self.change(self.LINE, "Shows: happy. A parcel fits."))
        self.assertIn("  1.1  for rule 1  no kind  3 steps   [line 14]\n", out)

    def test_no_examples_at_all(self):
        text = BASE[:BASE.index("### Example 1.1")]
        self.assertEqual(self.problems(text), [
            "PROBLEM (criterion 2): rule 1: has no example",
            "PROBLEM (criterion 2): rule 2: has no example",
        ])

    def test_no_boundary_and_no_failure(self):
        text = self.change(self.LINE, "Shows: value. A fourth parcel.")
        text = self.change("Shows: boundary. Exactly", "Shows: value. Exactly", text)
        self.only(text, "PROBLEM (criterion 4): the examples: none shows a boundary or a failure")

    def test_one_boundary_is_enough(self):
        self.assertEqual(self.problems(self.change(self.LINE, "Shows: value. A fourth parcel.")), [])

    def test_one_failure_is_enough(self):
        self.assertEqual(self.problems(self.change("Shows: boundary. Exactly", "Shows: value. Exactly")), [])

    def test_vague_words_in_a_shows_line_are_not_searched(self):
        self.assertEqual(self.problems(self.change(self.LINE, "Shows: failure. Too many parcels, about 4.")), [])


class Steps(Case):
    BLOCK = "Given a basket holds 3 parcels\nWhen a courier adds 1 parcel\nThen the parcel is refused\n"

    def block(self, new):
        return self.change(self.BLOCK, new)

    def test_and_after_when(self):
        text = self.block("Given a basket holds 3 parcels\nWhen a courier adds 1 parcel\nAnd pays 2 coins\n"
                          "Then the parcel is refused\n")
        self.only(text, "PROBLEM (criterion 6): Example 1.1: line 21: 'And' after When; "
                        "two actions are two examples")

    def test_and_after_then(self):
        text = self.block(self.BLOCK + "And 1 bell rings\n")
        self.only(text, "PROBLEM (criterion 6): Example 1.1: line 22: 'And' after Then; "
                        "two outcomes are two examples")

    def test_and_after_an_and_after_given_is_allowed(self):
        text = self.block("Given a basket holds 3 parcels\nAnd it is day 1\nAnd it is hour 2\n"
                          "When a courier adds 1 parcel\nThen the parcel is refused\n")
        self.assertEqual(self.problems(text), [])

    def test_and_after_an_and_after_then_is_two_problems(self):
        found = self.problems(self.block(self.BLOCK + "And 1 bell rings\nAnd 1 light shows\n"))
        self.assertEqual(found, [
            "PROBLEM (criterion 6): Example 1.1: line 22: 'And' after Then; two outcomes are two examples",
            "PROBLEM (criterion 6): Example 1.1: line 23: 'And' after Then; two outcomes are two examples",
        ])

    def test_and_first(self):
        text = self.block("And a basket holds 3 parcels\nWhen a courier adds 1 parcel\nThen the parcel is refused\n")
        self.assertEqual(self.problems(text), [
            "PROBLEM (criterion 6): Example 1.1: has 0 Given lines; exactly 1 is needed",
            "PROBLEM (criterion 6): Example 1.1: line 19: 'And' with no step before it",
        ])

    def test_two_whens(self):
        text = self.block("Given a basket holds 3 parcels\nWhen a courier adds 1 parcel\nWhen 1 hour passes\n"
                          "Then the parcel is refused\n")
        self.only(text, "PROBLEM (criterion 6): Example 1.1: has 2 When lines; exactly 1 is needed")

    def test_two_thens(self):
        text = self.block(self.BLOCK + "Then 1 bell rings\n")
        self.only(text, "PROBLEM (criterion 6): Example 1.1: has 2 Then lines; exactly 1 is needed")

    def test_two_givens(self):
        text = self.block("Given it is day 1\n" + self.BLOCK)
        self.only(text, "PROBLEM (criterion 6): Example 1.1: has 2 Given lines; exactly 1 is needed "
                        "(use And for more)")

    def test_no_when(self):
        text = self.block("Given a basket holds 3 parcels\nThen the parcel is refused\n")
        self.only(text, "PROBLEM (criterion 6): Example 1.1: has 0 When lines; exactly 1 is needed")

    def test_no_then(self):
        text = self.block("Given a basket holds 3 parcels\nWhen a courier adds 1 parcel\n")
        self.only(text, "PROBLEM (criterion 6): Example 1.1: has 0 Then lines; exactly 1 is needed")

    def test_no_given(self):
        text = self.block("When a courier adds 1 parcel\nThen the parcel is refused\n")
        self.only(text, "PROBLEM (criterion 6): Example 1.1: has 0 Given lines; exactly 1 is needed")

    def test_steps_out_of_order(self):
        for block in ("When a courier adds 1 parcel\nGiven a basket holds 3 parcels\nThen the parcel is refused\n",
                      "Given a basket holds 3 parcels\nThen the parcel is refused\nWhen a courier adds 1 parcel\n"):
            with self.subTest(block=block):
                self.only(self.block(block), "PROBLEM (criterion 6): Example 1.1: its steps are not in the "
                                             "order Given, When, Then")

    def test_lines_in_a_block_that_are_not_steps(self):
        for line in ("given a basket holds 3 parcels", "But the basket is full", "Given", "Given ",
                     "Given\ta basket", "  Given a basket holds 3", "Then: refused", "* a note",
                     "Then  2 spaces", "<!-- Then 1 more -->"):
            with self.subTest(line=line):
                found = self.problems(self.block(self.BLOCK + line + "\n"))
                self.assertEqual(found, ["PROBLEM (criterion 6): Example 1.1: line 22 is not read as a step "
                                         "(a step starts with Given, And, When or Then and a space): "
                                         + line.rstrip()])

    def test_an_empty_line_in_a_block_is_passed_over(self):
        self.assertEqual(self.problems(self.block(self.BLOCK.replace("\nWhen", "\n\nWhen"))), [])

    def test_no_block(self):
        text = self.change("```\n" + self.BLOCK + "```\n", "")
        self.only(text, "PROBLEM (criterion 6): Example 1.1: has no block of steps")

    def test_steps_outside_a_block_are_unread_lines(self):
        text = self.change("```\n" + self.BLOCK + "```\n", self.BLOCK)
        found = self.problems(text)
        self.assertEqual(found[0], "PROBLEM (criterion 6): Example 1.1: has no block of steps")
        self.assertEqual(found[1], "PROBLEM (criterion 6): Example 1.1: line 18 is not read by the check "
                                   "(not a Shows line, a step in a block or a table): Given a basket holds 3 parcels")
        self.assertEqual(len(found), 4)

    def test_two_blocks(self):
        text = self.block(self.BLOCK + "```\n\n```\nGiven 1 more\nWhen 1 thing\nThen 1 end\n")
        self.only(text, "PROBLEM (criterion 6): Example 1.1: has 2 blocks of steps; exactly 1 is needed")

    def test_a_block_never_closed(self):
        text = BASE + "\n### Example 2.2 (for rule 2)\n\nShows: failure. Over.\n\n```\nGiven 25 kg\nWhen sent\nThen no\n"
        self.only(text, "PROBLEM (criterion 6): line 44: a block of steps is opened and never closed")

    def test_a_block_before_the_first_example(self):
        text = self.change("## Examples\n", "## Examples\n\n```\nGiven 1\nWhen 2\nThen 3\n```\n")
        self.only(text, "PROBLEM (criterion 7): line 14: a block of steps stands outside an example")

    def test_a_block_in_the_rules_section(self):
        text = self.change("A sentence that is not a rule.", "```\nGiven 1\nWhen 2\nThen 3\n```")
        self.only(text, "PROBLEM (criterion 7): line 7: a block of steps stands outside an example")

    def test_a_rule_inside_a_block_is_not_a_rule(self):
        text = self.change("A sentence that is not a rule.", "```\n3. A rule in a box.\n```")
        code, out = self.go("check", text)
        self.assertIn("Rules: 2, numbered 1, 2\n", out)
        self.assertIn("PROBLEM (criterion 7): line 7: a block of steps stands outside an example\n", out)

    def test_a_section_heading_inside_a_block_is_not_a_heading(self):
        text = self.block(self.BLOCK + "## Rules\n")
        self.only(text, "PROBLEM (criterion 6): Example 1.1: line 22 is not read as a step "
                        "(a step starts with Given, And, When or Then and a space): ## Rules")

    def test_words_on_the_line_that_opens_a_block(self):
        for line in ("```gherkin", "```Then the member pays 1 coin", "````", "``` "):
            with self.subTest(line=line):
                found = self.problems(self.change("```\nGiven a basket", line + "\nGiven a basket"))
                if line == "``` ":
                    self.assertEqual(found, [])  # spaces at the end of a line are not part of it
                else:
                    self.assertEqual(found, ["PROBLEM (criterion 6): line 18: a line that opens or closes a block "
                                             f"must be three backticks and nothing else: {line}"])

    def test_words_on_the_line_that_closes_a_block(self):
        text = self.change("Then the parcel is refused\n```\n\n### Example 2.1",
                           "Then the parcel is refused\n``` And some coin is paid\n\n### Example 2.1")
        self.only(text, "PROBLEM (criterion 6): line 22: a line that opens or closes a block must be three "
                        "backticks and nothing else: ``` And some coin is paid")

    def test_steps_outside_an_example_and_outside_a_block(self):
        for old, line in (("A sentence that is not a rule.", 7), ("Some words before the rules.", 3)):
            for step in ("Given some parcels", "When a few pass", "Then tbd", "And so on", "    Given 1 parcel"):
                with self.subTest(old=old, step=step):
                    self.only(self.change(old, step), f"PROBLEM (criterion 7): line {line}: a step stands outside "
                                                      f"an example: {step}")

    def test_steps_between_the_examples_heading_and_the_first_example(self):
        text = self.change("## Examples\n", "## Examples\n\nThen 1 parcel is lost\n")
        self.only(text, "PROBLEM (criterion 7): line 14: a step stands outside an example: Then 1 parcel is lost")

    def test_steps_in_a_section_of_another_name(self):
        text = BASE + "\n## Glossary\n\nGiven some parcels\n"
        self.only(text, "PROBLEM (criterion 7): line 42: a step stands outside an example: Given some parcels")

    def test_a_table_outside_an_example(self):
        text = self.change("A sentence that is not a rule.", "| some parcels | tbd |")
        self.only(text, "PROBLEM (criterion 7): line 7: a table line stands outside an example: "
                        "| some parcels | tbd |")

    def test_a_word_that_only_begins_like_a_step_is_prose(self):
        text = self.change("A sentence that is not a rule.", "Whenever, Thence, Andes, Givens: all prose.")
        self.assertEqual(self.problems(text), [])

    def test_a_section_heading_ends_the_last_example(self):
        code, out = self.go("check", BASE + "\n## Notes\n\nA closing word.\n")
        self.assertEqual(code, 0, out)
        self.assertIn("2 in the Rules section", out.replace("1 in the Rules section", "2 in the Rules section"))
        self.assertIn("3 outside the rules and the examples.\n", out)

    def test_an_html_comment_is_a_problem_wherever_it_stands(self):
        text = self.change("## Examples\n", "## Examples\n\n<!--\n") + "\n## Notes\n\n-->\n"
        self.assertEqual(self.problems(text), [
            "PROBLEM (criterion 7): line 14: an HTML comment: what it hides on the page is still read by the "
            "check: <!--",
            "PROBLEM (criterion 7): line 44: an HTML comment: what it hides on the page is still read by the "
            "check: -->",
        ])

    def test_an_html_comment_inside_an_example(self):
        text = self.change("Shows: failure. A fourth parcel is refused.",
                           "<!-- Shows: failure. A fourth parcel is refused. -->")
        self.assertEqual(self.problems(text), [
            "PROBLEM (criterion 5): Example 1.1: has no 'Shows:' line",
            "PROBLEM (criterion 7): line 16: an HTML comment: what it hides on the page is still read by the "
            "check: <!-- Shows: failure. A fourth parcel is refused. -->",
        ])

    def test_a_note_under_an_example_is_an_unread_line(self):
        text = self.change("Then the parcel is refused\n```\n\n### Example 2.1",
                           "Then the parcel is refused\n```\n\nA bell also rings.\n\n### Example 2.1")
        self.only(text, "PROBLEM (criterion 6): Example 1.1: line 24 is not read by the check "
                        "(not a Shows line, a step in a block or a table): A bell also rings.")

    def test_a_smaller_heading_inside_an_example_is_an_unread_line(self):
        text = self.change("Shows: failure. A fourth parcel is refused.\n",
                           "Shows: failure. A fourth parcel is refused.\n\n#### More\n")
        self.only(text, "PROBLEM (criterion 6): Example 1.1: line 18 is not read by the check "
                        "(not a Shows line, a step in a block or a table): #### More")


class Values(Case):
    def test_no_concrete_value(self):
        text = self.change("Given a basket holds 3 parcels\nWhen a courier adds 1 parcel",
                           "Given a basket is full\nWhen a courier adds a parcel")
        self.only(text, "PROBLEM (criterion 3): Example 1.1: holds no concrete value "
                        "(a number, or words in double quotes)")

    def test_one_digit_anywhere_is_enough(self):
        text = self.change("Given a basket holds 3 parcels\nWhen a courier adds 1 parcel",
                           "Given a basket is full\nWhen a courier adds parcel 7")
        self.assertEqual(self.problems(text), [])

    def test_words_in_double_quotes_are_a_value(self):
        text = self.change("Given a basket holds 3 parcels\nWhen a courier adds 1 parcel",
                           'Given a basket is marked "Full"\nWhen a courier adds a parcel')
        self.assertEqual(self.problems(text), [])

    def test_empty_quotes_and_single_quotes_are_not_a_value(self):
        for given in ('Given a basket is marked ""', "Given a basket is marked 'Full'", 'Given a basket is "open',
                      'Given a basket is marked " "', 'Given a basket is marked "???"', 'Given a basket is "_"'):
            with self.subTest(given=given):
                text = self.change("Given a basket holds 3 parcels\nWhen a courier adds 1 parcel",
                                   given + "\nWhen a courier adds a parcel")
                self.only(text, "PROBLEM (criterion 3): Example 1.1: holds no concrete value "
                                "(a number, or words in double quotes)")

    def test_a_case_whose_only_digit_is_in_another_column_name_holds_no_value(self):
        text = self.change("Given a parcel weighs <weight> kg\nAnd the basket holds 0 parcels",
                           "Given a parcel weighs <weight> kg\nAnd the basket is <b2>")
        text = self.change("| weight | outcome |\n|---|---|\n| 20 | accepted |\n| 21 | refused |",
                           "| weight | outcome | b2 |\n|---|---|---|\n| heavy | accepted | open |\n"
                           "| 21 | refused | open |", text)
        self.only(text, "PROBLEM (criterion 3): Example 2.1: line 37: this case holds no concrete value "
                        "(a number, or words in double quotes)")

    def test_every_listed_vague_word_is_found_in_a_step(self):
        self.assertEqual(len(examples.VAGUE), 48)
        for word in examples.VAGUE:
            with self.subTest(word=word):
                text = self.change("Then the parcel is refused\n```\n\n### Example 2.1",
                                   f"Then {word} of 3 parcels is refused\n```\n\n### Example 2.1")
                self.only(text, f'PROBLEM (criterion 3): Example 1.1: line 21: vague word "{word}": '
                                f"Then {word} of 3 parcels is refused")

    def test_vague_words_in_given_and_and_when(self):
        for old, new, line in (("Given a basket holds 3 parcels", "Given a basket holds several parcels", 19),
                               ("When a courier adds 1 parcel", "When a courier adds 1 parcel soon", 20),
                               ("And the basket holds 0 parcels", "And the basket holds 0 parcels roughly", 30)):
            with self.subTest(new=new):
                found = self.problems(self.change(old, new))
                self.assertEqual(len(found), 1)
                self.assertIn(f": line {line}: vague word ", found[0])
                self.assertTrue(found[0].endswith(new))

    def test_capitals_and_spacing_do_not_hide_a_vague_word(self):
        text = self.change("Given a basket holds 3 parcels", "Given a basket holds TOO   Many parcels, 3")
        self.only(text, 'PROBLEM (criterion 3): Example 1.1: line 19: vague word "too many": '
                        "Given a basket holds TOO   Many parcels, 3")

    def test_the_longer_word_is_named_once(self):
        text = self.change("Given a basket holds 3 parcels", "Given a few of 3 parcels are in a basket")
        self.only(text, 'PROBLEM (criterion 3): Example 1.1: line 19: vague word "a few": '
                        "Given a few of 3 parcels are in a basket")

    def test_two_vague_words_in_one_step_are_two_problems(self):
        text = self.change("Given a basket holds 3 parcels", "Given some baskets hold many of 3 parcels")
        found = self.problems(text)
        self.assertEqual([line.split('"')[1] for line in found], ["many", "some"])

    def test_a_vague_word_next_to_punctuation_is_found(self):
        text = self.change("Given a basket holds 3 parcels", "Given a basket holds 3 parcels (approximately).")
        self.assertEqual(len(self.problems(text)), 1)

    def test_a_word_that_only_contains_a_vague_word_is_not_found(self):
        text = self.change("Given a basket holds 3 parcels",
                           "Given a handsome xylophone and 3 fewer smallish parcels, sooner, unusual in box x1 or 2n")
        self.assertEqual(self.problems(text), [])

    def test_a_listed_word_is_refused_even_where_harmless(self):
        text = self.change("When a courier adds 1 parcel", "When a courier asks about 1 parcel")
        self.only(text, 'PROBLEM (criterion 3): Example 1.1: line 20: vague word "about": '
                        "When a courier asks about 1 parcel")

    def test_a_digit_in_a_name_does_not_make_an_example_concrete(self):
        text = self.change("Given a basket holds 3 parcels\nWhen a courier adds 1 parcel",
                           "Given a basket is <b2>\nWhen a courier adds a parcel")
        self.assertEqual(self.problems(text), [
            "PROBLEM (criterion 3): Example 1.1: holds no concrete value (a number, or words in double quotes)",
            "PROBLEM (criterion 3): Example 1.1: uses the name <b2> and has no table of cases to fill it",
        ])

    def test_a_name_in_angle_brackets_is_not_searched(self):
        text = self.change("<weight>", "<x>")
        text = self.change("| weight | outcome |", "| x | outcome |", text)
        self.assertEqual(self.problems(text), [])

    def test_vague_words_in_the_rules_and_in_prose_are_not_searched(self):
        text = self.change("1. A basket may hold at most 3 parcels.", "1. A basket may hold a few parcels, about 3.")
        text = self.change("Some words before the rules.", "Some words, several, etc.", text)
        self.assertEqual(self.problems(text), [])

    def test_a_vague_word_many_times_in_one_step_is_one_problem(self):
        text = self.change("Given a basket holds 3 parcels", "Given 3 " + "x " * 500 + "parcels")
        found = self.problems(text)
        self.assertEqual(len(found), 1)
        self.assertTrue(found[0].startswith('PROBLEM (criterion 3): Example 1.1: line 19: vague word "x": Given 3 x x'))

    def test_a_long_line_is_cut_off_where_it_is_shown(self):
        text = self.change("Given a basket holds 3 parcels", "Given some of 3 " + "parcel " * 100)
        found = self.problems(text)
        line = "Given some of 3 " + "parcel " * 100
        self.assertEqual(found, ['PROBLEM (criterion 3): Example 1.1: line 19: vague word "some": '
                                 + line.rstrip()[:160] + f" ... ({len(line.rstrip()) - 160} more characters)"])

    def test_a_line_of_exactly_160_characters_is_shown_whole(self):
        self.assertEqual(examples.MAX_SHOWN, 160)
        line = "Given some of 3 " + "p" * 144
        self.assertEqual(len(line), 160)
        self.only(self.change("Given a basket holds 3 parcels", line),
                  'PROBLEM (criterion 3): Example 1.1: line 19: vague word "some": ' + line)

    def test_letters_dressed_up_do_not_hide_a_vague_word(self):
        for dressed in ("so\u200bme", "so\u00adme", "\uff53\uff4f\uff4d\uff45", "so\u2060me"):
            with self.subTest(dressed=dressed.encode("unicode_escape")):
                found = self.problems(self.change("Given a basket holds 3 parcels", f"Given {dressed} of 3 parcels"))
                self.assertEqual(len(found), 1, found)
                self.assertIn('vague word "some"', found[0])

    def test_an_underscore_or_a_hyphen_beside_a_vague_word_does_not_hide_it(self):
        for given in ("Given some_ of 3", "Given _some of 3", "Given a-few of 3", "Given 3 (some)"):
            with self.subTest(given=given):
                self.assertEqual(len(self.problems(self.change("Given a basket holds 3 parcels", given))), 1)

    def test_a_digit_beside_a_vague_word_hides_it(self):
        # a limit, written down: "some5" is read as one word that is not on the list
        self.assertEqual(self.problems(self.change("Given a basket holds 3 parcels", "Given some5 and 5some")), [])

    def test_the_count_of_vague_words_counts_only_vague_words(self):
        text = self.change("Shows: failure. A fourth parcel is refused.\n",
                           "Shows: failure. A fourth parcel is refused.\n\nNo vague word stands here.\n")
        text = self.change("Given a basket holds 3 parcels\nWhen a courier adds 1 parcel",
                           "Given a basket is full\nWhen a courier adds a parcel", text)
        code, out = self.go("check", text)
        self.assertIn("Vague words: 0 found. ", out)
        self.assertIn("\n  3  1 problem   checked: ", out)
        self.assertIn("\n  6  1 problem   checked: ", out)

    def test_more_than_200_problems_are_counted_and_not_all_shown(self):
        self.assertEqual(examples.MAX_PROBLEMS, 200)
        notes = "".join(f"note {n}\n\n" for n in range(1, 202))
        text = self.change("Shows: failure. A fourth parcel is refused.\n",
                           "Shows: failure. A fourth parcel is refused.\n\n" + notes)
        code, out = self.go("check", text)
        self.assertEqual(code, 2)
        self.assertEqual(out.count("\nPROBLEM "), 200)
        self.assertIn("\n... and 1 more problems that are not shown.\nProblems: 201\nRESULT: FAIL\n", out)
        code, out = self.go("check", text.replace("note 201\n\n", ""))
        self.assertEqual(out.count("\nPROBLEM "), 200)
        self.assertNotIn("not shown", out)

    def test_the_count_of_vague_words_is_reported(self):
        _, out = self.go("check", self.change("Given a basket holds 3 parcels",
                                              "Given some baskets hold many of 3 parcels"))
        self.assertIn("Vague words: 2 found. ", out)
        self.assertIn("\n  3  2 problems   checked: ", out)


class Tables(Case):
    TABLE = "| weight | outcome |\n|---|---|\n| 20 | accepted |\n| 21 | refused |\n"

    def table(self, new):
        return self.change(self.TABLE, new)

    def test_names_and_no_table(self):
        self.only(self.table(""), "PROBLEM (criterion 3): Example 2.1: uses the name <weight>, <outcome> "
                                  "and has no table of cases to fill it")

    def test_an_empty_cell(self):
        found = self.problems(self.table("| weight | outcome |\n|---|---|\n| 20 |  |\n| 21 | refused |\n"))
        self.assertEqual(found, ["PROBLEM (criterion 3): Example 2.1: line 37: empty cell in column 'outcome'"])

    def test_a_vague_word_in_a_cell(self):
        found = self.problems(self.table("| weight | outcome |\n|---|---|\n| about 20 | accepted |\n"
                                         "| 21 | refused |\n"))
        self.assertEqual(found, ['PROBLEM (criterion 3): Example 2.1: line 37: vague word "about" in a cell: '
                                 "about 20"])
        self.assertIn("Vague words: 1 found. ", self.go("check")[1])

    def test_a_case_with_no_concrete_value(self):
        found = self.problems(self.table("| weight | outcome |\n|---|---|\n| 20 | accepted |\n"
                                         "| heavy | refused |\n"))
        self.assertEqual(found, ["PROBLEM (criterion 3): Example 2.1: line 38: this case holds no concrete value "
                                 "(a number, or words in double quotes)"])

    def test_a_number_in_the_steps_does_not_stand_in_for_a_case(self):
        # the block of 2.1 holds "0 parcels"; a row must still hold a value of its own
        self.test_a_case_with_no_concrete_value()

    def test_a_name_with_no_column(self):
        found = self.problems(self.change("Then the parcel is <outcome>", "Then the parcel is <result>"))
        self.assertEqual(found, [
            "PROBLEM (criterion 3): Example 2.1: its table has a column 'outcome' that no step uses",
            "PROBLEM (criterion 3): Example 2.1: uses the name <result> and its table has no column 'result'",
        ])

    def test_a_table_and_no_names(self):
        text = self.change("Given a parcel weighs <weight> kg", "Given a parcel weighs 20 kg")
        text = self.change("Then the parcel is <outcome>", "Then the parcel is accepted", text)
        self.assertEqual(self.problems(text), [
            "PROBLEM (criterion 3): Example 2.1: its table has a column 'outcome' that no step uses",
            "PROBLEM (criterion 3): Example 2.1: its table has a column 'weight' that no step uses",
        ])

    def test_one_case_only(self):
        self.only(self.table("| weight | outcome |\n|---|---|\n| 20 | accepted |\n"),
                  "PROBLEM (criterion 3): Example 2.1: its table has 1 case; a table is for 2 or more")

    def test_no_case(self):
        self.only(self.table("| weight | outcome |\n|---|---|\n"),
                  "PROBLEM (criterion 3): Example 2.1: its table has 0 cases; a table is for 2 or more")

    def test_no_line_of_dashes(self):
        for table in ("| weight | outcome |\n| 20 | accepted |\n| 21 | refused |\n", "| weight | outcome |\n",
                      "| weight | outcome |\n|---|\n| 20 | accepted |\n| 21 | refused |\n"):
            with self.subTest(table=table):
                self.only(self.table(table), "PROBLEM (criterion 3): Example 2.1: its table has no line of "
                                             "dashes under the column names")

    def test_dashes_with_colons_and_spaces_are_read(self):
        self.assertEqual(self.problems(self.table("| weight | outcome |\n| :--- | ---: |\n| 20 | accepted |\n"
                                                  "| 21 | refused |\n")), [])

    def test_a_row_with_too_few_or_too_many_cells(self):
        for row, cells in (("| 21 |", 1), ("| 21 | refused | twice |", 3)):
            with self.subTest(row=row):
                found = self.problems(self.table(f"| weight | outcome |\n|---|---|\n| 20 | accepted |\n"
                                                 f"| 22 | refused |\n{row}\n"))
                self.assertEqual(found, [f"PROBLEM (criterion 3): Example 2.1: line 39: {cells} cells where the "
                                         "table has 2 columns"])

    def test_a_table_line_without_its_last_bar(self):
        self.only(self.table("| weight | outcome |\n|---|---|\n| 20 | accepted\n| 21 | refused |\n"),
                  "PROBLEM (criterion 3): Example 2.1: line 37: a table line must start and end with a bar")

    def test_the_same_column_twice(self):
        text = self.table("| weight | weight | outcome |\n|---|---|---|\n| 20 | 20 | accepted |\n"
                          "| 21 | 21 | refused |\n")
        self.only(text, "PROBLEM (criterion 3): Example 2.1: column 'weight' is there 2 times")

    def test_a_column_name_that_cannot_be_a_name(self):
        text = self.table("| Weight | outcome |\n|---|---|\n| 20 | accepted |\n| 21 | refused |\n")
        self.assertEqual(self.problems(text), [
            "PROBLEM (criterion 3): Example 2.1: column name not usable (small letters first): 'Weight'",
            "PROBLEM (criterion 3): Example 2.1: uses the name <weight> and its table has no column 'weight'",
        ])

    def test_two_tables(self):
        self.only(self.table(self.TABLE + "\n" + self.TABLE),
                  "PROBLEM (criterion 6): Example 2.1: line 40: a second table; an example has at most 1")

    def test_angle_brackets_in_a_cell_hide_nothing(self):
        found = self.problems(self.table('| weight | outcome |\n|---|---|\n| "<tbd>" | "<some>" |\n'
                                         "| 21 | refused |\n"))
        self.assertEqual(found, [
            'PROBLEM (criterion 3): Example 2.1: line 37: vague word "some" in a cell: "<some>"',
            'PROBLEM (criterion 3): Example 2.1: line 37: vague word "tbd" in a cell: "<tbd>"',
        ])

    def test_a_digit_in_angle_brackets_in_a_cell_is_a_value(self):
        self.assertEqual(self.problems(self.table("| weight | outcome |\n|---|---|\n| <20> | accepted |\n"
                                                  "| 21 | refused |\n")), [])

    def test_the_same_case_twice(self):
        self.only(self.table(self.TABLE + "| 20 | accepted |\n"),
                  "PROBLEM (criterion 3): Example 2.1: line 39: the same case a second time")

    def test_the_same_case_three_times_is_two_problems(self):
        self.assertEqual(self.problems(self.table(self.TABLE + "| 20 | accepted |\n| 20 | accepted |\n")), [
            "PROBLEM (criterion 3): Example 2.1: line 39: the same case a second time",
            "PROBLEM (criterion 3): Example 2.1: line 40: the same case a second time",
        ])

    def test_a_case_after_a_short_case_is_still_checked(self):
        self.assertEqual(self.problems(self.table(self.TABLE + "| 22 |\n| some | refused |\n")), [
            "PROBLEM (criterion 3): Example 2.1: line 39: 1 cells where the table has 2 columns",
            "PROBLEM (criterion 3): Example 2.1: line 40: this case holds no concrete value "
            "(a number, or words in double quotes)",
            'PROBLEM (criterion 3): Example 2.1: line 40: vague word "some" in a cell: some',
        ])

    def test_a_column_name_is_a_name_and_is_not_searched(self):
        text = self.change("<weight> kg", "<some> kg").replace("| weight | outcome |", "| some | outcome |")
        self.assertEqual(self.problems(text), [])

    def test_table_lines_that_are_not_read_as_a_table(self):
        found = self.problems(self.table("| weight | outcome |\n|---|---|\n| 20 | accepted |\n  | 21 | refused |\n"))
        self.assertEqual(found, [
            "PROBLEM (criterion 3): Example 2.1: its table has 1 case; a table is for 2 or more",
            "PROBLEM (criterion 6): Example 2.1: line 38 is not read by the check "
            "(not a Shows line, a step in a block or a table):   | 21 | refused |"])
        found = self.problems(self.table("| weight | outcome |\n|---|---|\n| 20 | accepted |\n|\n"))
        self.assertIn("PROBLEM (criterion 3): Example 2.1: line 38: a table line must start and end with a bar",
                      found)

    def test_a_line_of_dashes_must_hold_dashes(self):
        for dashes in ("|:|:|", "| | |", "|::|::|"):
            with self.subTest(dashes=dashes):
                self.only(self.table(f"| weight | outcome |\n{dashes}\n| 20 | accepted |\n| 21 | refused |\n"),
                          "PROBLEM (criterion 3): Example 2.1: its table has no line of dashes under the "
                          "column names")

    def test_names_and_columns_with_spaces_and_hyphens(self):
        text = self.change("<weight>", "<gross weight-1>")
        text = self.change("| weight | outcome |", "| gross weight-1 | outcome |", text)
        self.assertEqual(self.problems(text), [])
        _, out = self.go("cases")
        self.assertIn("  Given a parcel weighs 20 kg\n", out)

    def test_a_name_used_twice_is_named_once(self):
        text = self.change("And the basket holds 0 parcels", "And the basket weighs <weight> kg, 0 parcels")
        self.assertEqual(self.problems(self.change(self.TABLE, "", text)), [
            "PROBLEM (criterion 3): Example 2.1: uses the name <weight>, <outcome> and has no table of cases "
            "to fill it"])

    def test_a_row_with_the_wrong_number_of_cells_is_not_searched_further(self):
        found = self.problems(self.table(self.TABLE + "| some |\n"))
        self.assertEqual(found, ["PROBLEM (criterion 3): Example 2.1: line 39: 1 cells where the table has "
                                 "2 columns"])

    def test_a_name_in_capitals_is_not_a_name_and_a_lone_n_is_a_stand_in(self):
        text = self.change("Given a basket holds 3 parcels", "Given a basket holds <N> parcels, 3")
        self.only(text, 'PROBLEM (criterion 3): Example 1.1: line 19: vague word "n": '
                        "Given a basket holds <N> parcels, 3")


class Refusals(Case):
    def test_a_line_break_that_is_not_a_new_line(self):
        # each of these looks like a new line on a screen; "Then refused" + one + "And a letter" hid an outcome
        for mark in ("\u2028", "\u2029", "\x85", "\x0b", "\x0c"):
            with self.subTest(mark=repr(mark)):
                self.write(self.change("Then the parcel is refused\n", "Then the parcel is refused" + mark
                                       + "And a letter is sent\n"))
                self.refused(["check", "--story", self.path], "story.md holds a line break that is not a new line")

    def test_a_long_file_name_is_cut(self):
        name = "n" * 200 + ".md"
        self.refused(["check", "--story", os.path.join(self.folder.name, name)],
                     "there is no file " + "n" * 160 + " ... (43 more characters).")

    def test_plain_hides_what_moves_the_cursor(self):
        self.assertEqual(examples.plain("a\u2028b\u2029c\x1bd\te"), "a?b?c?d\te")

    def test_cases_shows_a_step_safely(self):
        code, out = self.go("cases", self.change("Given a basket holds 3 parcels",
                                                 "Given a basket \x1b[2J holds 3 parcels"))
        self.assertEqual(code, 0, out)
        self.assertIn("  Given a basket ?[2J holds 3 parcels\n", out)
        self.assertNotIn("\x1b", out)

    def test_the_fingerprint_is_of_the_bytes_as_they_are(self):
        raw = BASE.replace("\n", "\r\n").encode()
        _, out = self.go("check", raw=raw)
        self.assertIn("sha256 of the file: " + hashlib.sha256(raw).hexdigest() + "\n", out)

    def test_no_rules_heading(self):
        self.write(BASE.replace("## Rules", "## The rules"))
        self.refused(["check", "--story", self.path], "exactly one line '## Rules'; it has 0")

    def test_two_rules_headings(self):
        self.write(BASE.replace("## Examples", "## Rules\n\n## Examples"))
        self.refused(["check", "--story", self.path], "exactly one line '## Rules'; it has 2")

    def test_no_examples_heading(self):
        self.write(BASE.replace("## Examples", "## examples"))
        self.refused(["check", "--story", self.path], "exactly one line '## Examples'; it has 0")

    def test_examples_before_rules(self):
        self.write("## Examples\n\n## Rules\n\n1. A rule.\n")
        self.refused(["list", "--story", self.path], "'## Rules' must come before the line '## Examples'")

    def test_a_rules_heading_inside_a_block_does_not_count(self):
        self.write(BASE.replace("## Rules", "```\n## Rules\n```"))
        self.refused(["check", "--story", self.path], "exactly one line '## Rules'; it has 0")

    def test_file_problems(self):
        missing = os.path.join(self.folder.name, "none.md")
        self.refused(["check", "--story", missing], "there is no file none.md")
        self.refused(["check", "--story", self.folder.name], "is not a file")
        self.refused(["check", "--story", ""], "--story is empty")
        self.write(BASE)
        link = os.path.join(self.folder.name, "link.md")
        os.symlink(self.path, link)
        self.refused(["check", "--story", link], "link.md is a link, not a file")

    def test_not_text(self):
        self.write(None, raw=b"## Rules\n\x00\n## Examples\n")
        self.refused(["check", "--story", self.path], "story.md is not a text file")
        self.write(None, raw=b"## Rules\n\xff\xfe\n## Examples\n")
        self.refused(["check", "--story", self.path], "story.md is not a text file in UTF-8")

    def test_the_size_limit_on_both_sides(self):
        self.assertEqual(examples.MAX_BYTES, 200_000)
        pad = "y" * (200_000 - len(BASE.encode()))
        at = "Some words before the rules."
        self.write(self.change(at, at + pad))
        self.assertEqual(os.path.getsize(self.path), 200_000)
        self.assertEqual(run(["check", "--story", self.path])[0], 0)
        self.write(self.change(at, at + pad + "y"))
        self.refused(["check", "--story", self.path], "story.md is larger than 200000 bytes")

    def test_a_file_that_cannot_be_read(self):
        self.write(BASE)
        os.chmod(self.path, 0)
        self.addCleanup(os.chmod, self.path, 0o600)
        if os.access(self.path, os.R_OK):
            self.skipTest("this user can read any file")
        self.refused(["check", "--story", self.path], "story.md could not be read")

    def test_a_file_name_that_cannot_be_shown(self):
        odd = os.path.join(self.folder.name, "a\x1bb.md")
        with open(odd, "w") as handle:
            handle.write(BASE)
        self.refused(["check", "--story", odd], "holds a character that cannot be shown")

    def test_arguments(self):
        self.write(BASE)
        words = ("REFUSED: the arguments are not ones the tool has; write: examples.py list --story STORY.md "
                 "(or cases, or check), with --story once and nothing else. Nothing was written.\n")
        for argv in ([], ["check"], ["fix", "--story", self.path], ["check", "--story", self.path, "--out", "x.md"],
                     ["check", "--sto", self.path], ["check", "--help"], ["-h"], ["check", "--story"],
                     ["check", "--story", self.path, "/a/folder/name"],
                     ["check", "--story", self.path, "--story", self.path]):
            with self.subTest(argv=argv):
                self.assertEqual(run(argv), (1, words))

    def test_a_story_named_by_a_slash_alone(self):
        self.refused(["check", "--story", "/"], "REFUSED: the story is not a file.")

    def test_the_folder_of_the_file_is_not_shown(self):
        code, out = self.go("check", BASE)
        self.assertNotIn(self.folder.name, out)
        self.assertNotIn(os.sep, out.replace("and/or", ""))

    def test_characters_that_move_the_cursor_are_shown_as_question_marks(self):
        text = self.change("Then the parcel is refused\n```\n\n### Example 2.1",
                           "Then the parcel is refused\n```\n\nA \x1b[31m note\x07\n\n### Example 2.1")
        code, out = self.go("check", text)
        self.assertNotIn("\x1b", out)
        self.assertNotIn("\x07", out)
        self.assertIn("(not a Shows line, a step in a block or a table): A ?[31m note?\n", out)

    def test_an_unforeseen_fault_is_one_line(self):
        original = examples.parse
        examples.parse = lambda lines: 1 / 0
        self.addCleanup(setattr, examples, "parse", original)
        self.write(BASE)
        code, out = run(["check", "--story", self.path])
        self.assertEqual(code, 1)
        self.assertEqual(out, "REFUSED: the tool met something its author did not foresee (ZeroDivisionError). "
                              "This is a fault in the tool.\n")

    def test_many_problems_and_a_long_file_do_not_break_it(self):
        many = "".join(f"### Example 1.{n} (for rule 1)\n\n```\nGiven some x\n```\n\n" for n in range(1, 1500))
        code, out = self.go("check", BASE + "\n" + many[:150_000].rsplit("### ", 1)[0])
        self.assertEqual(code, 2)
        self.assertIn("RESULT: FAIL\n", out)


class AsAProgram(Case):
    def test_output_that_is_closed_from_the_start(self):
        self.write(BASE)
        for story in (self.path, os.path.join(self.folder.name, "none.md")):
            with self.subTest(story=os.path.basename(story)):
                done = subprocess.run([sys.executable, "-B", str(TOOL), "check", "--story", story],
                                      stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, timeout=60,
                                      preexec_fn=lambda: os.close(1))
                self.assertEqual((done.returncode, done.stderr), (1, ""))

    def start(self, *argv):
        return subprocess.run([sys.executable, "-B", str(TOOL), *argv], capture_output=True, text=True, timeout=60)

    def test_pass_is_exit_0(self):
        self.write(BASE)
        done = self.start("check", "--story", self.path)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertIn("RESULT: PASS\n", done.stdout)

    def test_fail_is_exit_2(self):
        self.write(BASE.replace("holds 3 parcels", "holds some parcels"))
        done = self.start("check", "--story", self.path)
        self.assertEqual((done.returncode, done.stderr), (2, ""))
        self.assertIn("RESULT: FAIL\n", done.stdout)

    def test_refused_is_exit_1_and_one_line(self):
        done = self.start("check", "--story", os.path.join(self.folder.name, "none.md"))
        self.assertEqual((done.returncode, done.stderr), (1, ""))
        self.assertEqual(done.stdout, "REFUSED: there is no file none.md. Nothing was written.\n")

    def test_no_arguments(self):
        done = self.start()
        self.assertEqual((done.returncode, done.stderr), (1, ""))
        self.assertTrue(done.stdout.startswith("REFUSED: "))

    def test_a_refusal_to_a_reader_that_is_gone(self):
        read_end, write_end = os.pipe()
        os.close(read_end)
        try:
            done = subprocess.run([sys.executable, "-B", str(TOOL), "check", "--story", "not-there.md"],
                                  stdout=write_end, stderr=subprocess.PIPE, text=True, timeout=60)
        finally:
            os.close(write_end)
        self.assertEqual((done.returncode, done.stderr), (1, ""))

    def test_output_to_a_reader_that_is_gone(self):
        self.write(BASE)
        read_end, write_end = os.pipe()
        os.close(read_end)
        try:
            done = subprocess.run([sys.executable, "-B", str(TOOL), "check", "--story", self.path],
                                  stdout=write_end, stderr=subprocess.PIPE, text=True, timeout=60)
        finally:
            os.close(write_end)
        self.assertEqual((done.returncode, done.stderr), (1, ""))

    def test_a_screen_that_cannot_show_a_letter(self):
        env = dict(os.environ, PYTHONIOENCODING="ascii")
        self.write(BASE.replace("A basket may hold", "A caf\u00e9 basket may hold"))
        done = subprocess.run([sys.executable, "-B", str(TOOL), "list", "--story", self.path],
                              capture_output=True, text=True, timeout=60, env=env)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertIn("  1. A caf\\xe9 basket may hold at most 3 parcels.   [line 9]\n", done.stdout)
        odd = os.path.join(self.folder.name, "caf\u00e9.md")
        done = subprocess.run([sys.executable, "-B", str(TOOL), "check", "--story", odd],
                              capture_output=True, text=True, timeout=60, env=env)
        self.assertEqual((done.returncode, done.stderr), (1, ""))
        self.assertEqual(done.stdout, "REFUSED: there is no file caf\\xe9.md. Nothing was written.\n")

    def test_a_hostile_file_under_the_size_limit_ends_soon_and_says_little(self):
        self.write(BASE.replace("Given a basket holds 3 parcels", "Given 1 " + "x " * 95_000))
        done = self.start("check", "--story", self.path)
        self.assertEqual((done.returncode, done.stderr), (2, ""))
        self.assertLess(len(done.stdout), 5000)
        self.assertIn("Problems: 1\n", done.stdout)

    def test_a_reader_that_stops_reading(self):
        one = BASE[BASE.index("### Example 1.1"):BASE.index("### Example 2.1")]
        many = "".join(one.replace("1.1", f"1.{n}") for n in range(2, 1000))
        self.write(BASE + "\n" + many)
        self.assertGreater(len(run(["cases", "--story", self.path])[1]), 70_000)
        done = subprocess.run(f'"{sys.executable}" -B "{TOOL}" cases --story "{self.path}" | head -1',
                              shell=True, capture_output=True, text=True, timeout=60)
        self.assertEqual(done.stdout, "Example 1.1\n")
        self.assertNotIn("Traceback", done.stderr)
        self.assertNotIn("Error", done.stderr)


def first(text, old, new):
    """The text with the first place where `old` stands changed. The test fails if it stands nowhere."""
    assert old in text, old
    return text.replace(old, new, 1)


def broken_copies(text):
    """Nine copies of the story handed in, each broken in one way, and the problem each must show."""
    all_value = text.replace("Shows: boundary.", "Shows: value.").replace("Shows: failure.", "Shows: value.")
    no_dates = first(first(text, "Given a book was borrowed on 1 March", "Given a book was borrowed in spring"),
                     "When the member returns it on 22 March", "When the member returns it in summer")
    return {
        "A": (text[:text.index("### Example 4.1")], "PROBLEM (criterion 2): rule 4: has no example"),
        "B": (first(text, "### Example 2.1 (for rule 2)", "### Example 5.1 (for rule 5)"),
              "PROBLEM (criterion 2): Example 5.1: names rule 5, which is not there"),
        "C": (first(text, "When the member asks to borrow 2 more books", "When the member asks to borrow a few more books"),
              'PROBLEM (criterion 3): Example 1.2: line 45: vague word "a few": '
              "When the member asks to borrow a few more books"),
        "D": (first(text, "Then the return is 1 day late", "Then the return is 1 day late\nAnd a letter is sent"),
              "PROBLEM (criterion 6): Example 2.2: line 67: 'And' after Then; two outcomes are two examples"),
        "E": (no_dates, "PROBLEM (criterion 3): Example 2.1: holds no concrete value "
                        "(a number, or words in double quotes)"),
        "F": (first(text, "| 10.00 | allowed |", "|  | allowed |"),
              "PROBLEM (criterion 3): Example 4.1: line 109: empty cell in column 'fine'"),
        "G": (first(text, "\n3. A loan may be renewed once", "\n5. A loan may be renewed once"),
              "PROBLEM (criterion 1): line 14: rule numbered 5 where 3 was expected"),
        "H": (all_value, "PROBLEM (criterion 4): the examples: none shows a boundary or a failure"),
        "I": (first(text, "\n1. A member may have", "\nGiven some books\nWhen a few pass\nThen tbd\n1. A member may have"),
              "PROBLEM (criterion 7): line 13: a step stands outside an example: When a few pass"),
    }


class TheRealStory(unittest.TestCase):
    """The story handed in, against what was counted by hand before the tool was run on it."""

    def test_check(self):
        code, out = run(["check", "--story", str(STORY)])
        self.assertEqual(code, 0, out)
        for line in (
            "Rules: 4, numbered 1, 2, 3, 4", "Examples: 7", "  rule 1: 2 examples: 1.1, 1.2",
            "  rule 2: 2 examples: 2.1, 2.2", "  rule 3: 2 examples: 3.1, 3.2", "  rule 4: 1 example: 4.1",
            "  linked to no rule: 0", "Kinds: 2 failure, 4 boundary, 1 value, 0 with no kind",
            "Given lines: 7", "When lines: 7", "Then lines: 7", "And lines: 3", "Tables: 2",
            "  Example 3.2: 2 columns, 2 cases", "  Example 4.1: 2 columns, 2 cases", "Problems: 0", "RESULT: PASS",
            "Vague words: 0 found. 24 steps and 8 table cells were searched for the 48 listed words.",
        ):
            self.assertIn(line + "\n", out)

    def test_the_cases_of_the_table(self):
        _, out = run(["cases", "--story", str(STORY)])
        self.assertIn("Example 4.1 with fine = 10.00, outcome = allowed\n  Given a member owes 10.00 in fines\n"
                      "  And the member has 0 books on loan\n  When the member asks to borrow 1 book\n"
                      "  Then the loan is allowed\n", out)
        self.assertIn("Example 4.1 with fine = 10.01, outcome = refused\n  Given a member owes 10.01 in fines\n"
                      "  And the member has 0 books on loan\n  When the member asks to borrow 1 book\n"
                      "  Then the loan is refused\n", out)
        self.assertIn("Example 3.2 with day = 22 March, outcome = allowed\n  Given a loan is due on 22 March\n"
                      "  And the loan has been renewed 0 times\n  When the member asks to renew it on 22 March\n"
                      "  Then the renewal is allowed\n", out)
        self.assertIn("Example 3.2 with day = 23 March, outcome = refused\n  Given a loan is due on 22 March\n"
                      "  And the loan has been renewed 0 times\n  When the member asks to renew it on 23 March\n"
                      "  Then the renewal is refused\n", out)
        self.assertIn("Cases of story-with-examples.md: 9, from 7 examples.\n", out)

    def test_the_nine_copies_broken_on_purpose(self):
        text = STORY.read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as folder:
            for name, (changed, expected) in broken_copies(text).items():
                with self.subTest(copy=name):
                    self.assertNotEqual(changed, text)
                    path = os.path.join(folder, name + ".md")
                    with open(path, "w", encoding="utf-8") as handle:
                        handle.write(changed)
                    code, out = run(["check", "--story", path])
                    self.assertEqual(code, 2)
                    self.assertIn(expected + "\n", out)
                    self.assertIn("RESULT: FAIL\n", out)

    def test_the_removed_examples_pass_when_put_back(self):
        # each holds a number, one When and one Then: only a reader sees that it repeats or adds nothing
        text = STORY.read_text(encoding="utf-8")
        rules = RULES_FILE.read_text(encoding="utf-8")
        removed = (("2.3", "2", "Given a member borrows a book\nWhen 21 days pass\nThen the loan ends\n"),
                   ("3.3", "3", "Given a loan has been renewed 1 time\nWhen the member asks to renew it\n"
                                "Then the renewal is refused\n"),
                   ("1.3", "1", "Given a member has 5 books on loan\nWhen the member asks to borrow 1 more book\n"
                                "Then the loan is refused\n"),
                   ("1.4", "1", "Given a member has 7 books on loan\nWhen the member asks to borrow 1 more book\n"
                                "Then the loan is refused\n"))
        for number, rule, steps in removed:
            self.assertIn(steps, rules)
            text += f"\n### Example {number} (for rule {rule})\n\nShows: failure. Words.\n\n```\n{steps}```\n"
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "s.md")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
            code, out = run(["check", "--story", path])
        self.assertEqual(code, 0, out)
        self.assertIn("Examples: 11\n", out)
        self.assertIn("  rule 1: 4 examples: 1.1, 1.2, 1.3, 1.4\n", out)

    def test_the_rules_file_gives_the_same_list_of_vague_words(self):
        text = RULES_FILE.read_text(encoding="utf-8")
        start = text.index("The list:\n\n```\n") + len("The list:\n\n```\n")
        listed = [word.strip() for word in text[start:text.index("```", start)].replace("\n", " ").split(",")]
        self.assertEqual(listed, list(examples.VAGUE))
        self.assertEqual(len(listed), 48)

    def test_the_rules_file_is_not_a_story_the_check_reads(self):
        code, out = run(["check", "--story", str(RULES_FILE)])
        self.assertEqual(code, 1)
        self.assertIn("exactly one line '## Rules'; it has 0", out)


if __name__ == "__main__":
    unittest.main()
