"""Tests of notes.py. Each one works on a copy of the real release files in a temporary folder."""
import contextlib
import hashlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import notes  # noqa: E402

REAL = os.path.normpath(os.path.join(HERE, "..", "..", "..", "context", "scrum", "release"))
TOOL = os.path.join(os.path.dirname(HERE), "notes.py")
KNOWN = "\n\n## Known issues"


def entry(sentence, item, test=None):
    return ("\n- %s\n  Evidence: [in the release](evidence/release-record.md), [test passed](evidence/%s). Work item %s."
            % (sentence, test or "test-%s.md" % item, item))


class Copy(unittest.TestCase):
    """A copy of the real files, which a test may break before it runs the check."""

    def setUp(self):
        self.folder = os.path.join(tempfile.mkdtemp(), "release")
        shutil.copytree(REAL, self.folder)
        self.addCleanup(shutil.rmtree, os.path.dirname(self.folder), True)
        self.notes = os.path.join(self.folder, "release-notes.md")

    def change(self, old, new):
        with open(self.notes, encoding="utf-8") as handle:
            text = handle.read()
        self.assertEqual(text.count(old), 1, old)
        with open(self.notes, "w", encoding="utf-8") as handle:
            handle.write(text.replace(old, new))

    def check(self):
        """Run the check. Give its exit code and its PROBLEM lines."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = notes.main(["check", "--data", os.path.join(self.folder, "release-data.md"), "--notes", self.notes])
        self.out = out.getvalue()
        return code, [line[9:] for line in self.out.split("\n") if line.startswith("PROBLEM: ")]

    def evidence(self, name, old, new):
        path = os.path.join(self.folder, "evidence", name)
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        self.assertEqual(text.count(old), 1, old)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text.replace(old, new))

    def generated(self):
        """Generate the notes again from the copy, into another file, and give their lines."""
        out = os.path.join(self.folder, "again.md")
        with contextlib.redirect_stdout(io.StringIO()):
            code = notes.main(["generate", "--data", os.path.join(self.folder, "release-data.md"), "--out", out])
        self.assertEqual(code, 0)
        with open(out, encoding="utf-8") as handle:
            return handle.read().split("\n")

    def data(self, old, new):
        path = os.path.join(self.folder, "release-data.md")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        self.assertEqual(text.count(old), 1, old)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text.replace(old, new))

    def both(self):
        """Run generate, to a new file, and then check. Give each exit code and each output."""
        out, runs = os.path.join(self.folder, "again.md"), []
        for args in (["generate", "--out", out], ["check", "--notes", self.notes]):
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                code = notes.main([args[0], "--data", os.path.join(self.folder, "release-data.md")] + args[1:])
            runs.append((code, said.getvalue()))
        self.assertFalse(os.path.exists(out), "generate wrote notes")
        return runs

    def refused(self, words):
        for code, said in self.both():
            self.assertEqual(code, 1, said)
            self.assertTrue(said.startswith("REFUSED: "), said)
            self.assertIn(words, said)
            self.assertEqual(said.count("\n"), 1, said)


class RealFiles(Copy):
    def test_the_real_notes_pass(self):
        code, problems = self.check()
        self.assertEqual((code, problems), (0, []))
        self.assertIn("Entries in the notes: 3. Evidence links followed to a file: 6.", self.out)
        self.assertIn("CHECK PASSED. 0 problems.", self.out)
        self.assertIn("Not done, and named nowhere in the notes: 2 of 2.", self.out)

    def test_the_real_notes_name_no_item_that_is_not_done(self):
        with open(self.notes, encoding="utf-8") as handle:
            text = handle.read()
        self.assertNotIn("WRK-318", text)
        self.assertNotIn("WRK-319", text)
        self.assertNotIn("Left out", text)
        self.assertEqual([line for line in text.split("\n") if line.startswith("## ")],
                         ["## What is new", "## Known issues",
                          "## Flagged: for the team, not for customers, until a person resolves them"])

    def test_generate_says_on_screen_what_it_left_out(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = notes.main(["generate", "--data", os.path.join(self.folder, "release-data.md"), "--out", self.notes])
        self.assertEqual(code, 0)
        self.assertEqual(out.getvalue(), "Wrote release-notes.md: Entries: 3. Known issues: 2. Flagged: 5.\n"
                         "Left out of the notes, because not done: WRK-318 (merged, not released); WRK-319 (in progress).\n")


class BrokenCopies(Copy):
    def test_copy_1_a_merged_item_slipped_in(self):
        self.change(KNOWN, entry("You can now save your basket for later.", "WRK-318") + KNOWN)
        code, problems = self.check()
        self.assertEqual(code, 2)
        self.assertEqual(len(problems), 2, problems)
        self.assertEqual(problems[0], "WRK-318 has an entry and its state is 'merged, not released', not done")
        self.assertTrue(problems[1].startswith("the notes are not the text the data gives"))

    def test_an_item_that_is_not_done_named_under_a_heading_of_its_own(self):
        with open(self.notes, "a", encoding="utf-8") as handle:
            handle.write("## Left out\n\n- WRK-318: merged, not released\n- WRK-319: in progress\n")
        code, problems = self.check()
        self.assertEqual(code, 2)
        self.assertEqual(problems[:3], ["the notes have a section the check does not know: Left out",
                                        "WRK-318 is not done and is named in the notes",
                                        "WRK-319 is not done and is named in the notes"])
        self.assertEqual(len(problems), 4, problems)
        self.assertIn("Not done, and named nowhere in the notes: 0 of 2.", self.out)

    def test_an_item_that_is_not_done_put_on_the_flagged_list(self):
        self.change("- WRK-315: no test result\n", "- WRK-315: no test result\n- WRK-319: in progress\n")
        code, problems = self.check()
        self.assertEqual(problems[0], "WRK-319 is flagged and its state is 'in progress': an item that is not done "
                                      "is not named in the notes")
        self.assertEqual(len(problems), 2, problems)

    def test_an_item_both_flagged_and_an_entry(self):
        self.change(KNOWN, entry("The address lookup at checkout now fills in your address with less waiting.",
                                 "WRK-316") + KNOWN)
        code, problems = self.check()
        self.assertEqual(code, 2)
        self.assertEqual(problems[0], "the entry of WRK-316 lacks a proof and belongs on the flagged list: "
                                      "its test ran on build-398, not build-412")
        self.assertEqual(problems[1], "WRK-316 is in the notes more than once: an item is an entry or is flagged")
        self.assertEqual(len(problems), 3, problems)

    def test_copy_2_an_evidence_file_went_missing(self):
        os.remove(os.path.join(self.folder, "evidence", "test-WRK-311.md"))
        code, problems = self.check()
        self.assertEqual(code, 2)
        self.assertEqual(len(problems), 2, problems)
        self.assertTrue(problems[0].startswith("the entry of WRK-311 links evidence that is not a file"))
        self.assertTrue(problems[1].startswith("the notes are not the text the data gives"))
        self.assertIn("Evidence links followed to a file: 5.", self.out)

    def test_copy_3_weak_evidence_pushed_into_the_entries(self):
        self.change("- WRK-316: its test ran on build-398, not build-412\n", "")
        self.change(KNOWN, entry("The address lookup at checkout now fills in your address with less waiting.",
                                 "WRK-316") + KNOWN)
        code, problems = self.check()
        self.assertEqual(code, 2)
        self.assertEqual(len(problems), 2, problems)
        self.assertEqual(problems[0], "the entry of WRK-316 lacks a proof and belongs on the flagged list: "
                                      "its test ran on build-398, not build-412")
        self.assertTrue(problems[1].startswith("the notes are not the text the data gives"))


    def test_copy_4_a_known_issue_removed(self):
        self.change("- If your card is declined, the message may not yet say why. (KI-01)\n", "")
        code, problems = self.check()
        self.assertEqual(code, 2)
        self.assertEqual(len(problems), 2, problems)
        self.assertEqual(problems[0], "the known issue KI-01 is not in the notes, in the data's words")
        self.assertTrue(problems[1].startswith("the notes are not the text the data gives"))
        self.assertIn("Known issues: 1 of 2.", self.out)

    def test_a_known_issue_the_data_does_not_have(self):
        self.change("(KI-02)\n", "(KI-02)\n- Orders may arrive late this month. (KI-09)\n")
        code, problems = self.check()
        self.assertEqual(code, 2)
        self.assertEqual(len(problems), 2, problems)
        self.assertEqual(problems[0], "a line under 'Known issues' is not a known issue of the data: "
                                      "- Orders may arrive late this month. (KI-09)")
        self.assertTrue(problems[1].startswith("the notes are not the text the data gives"))
        self.assertIn("Known issues: 2 of 2.", self.out)

    def test_copy_5_an_entry_that_is_the_title(self):
        self.change("- Your receipt is now sent to the email address you gave at checkout, with no account needed.\n",
                    "- Send receipt to guest email from order record.\n")
        code, problems = self.check()
        self.assertEqual(code, 2)
        self.assertEqual(len(problems), 2, problems)
        self.assertEqual(problems[0], "the entry of WRK-311 is the work item's title")
        self.assertTrue(problems[1].startswith("the notes are not the text the data gives"))

    def test_copy_6_an_entry_of_two_sentences(self):
        self.change("to place an order.\n", "to place an order. We think you will love it.\n")
        code, problems = self.check()
        self.assertEqual(code, 2)
        self.assertEqual(len(problems), 2, problems)
        self.assertEqual(problems[0], "the entry of WRK-312 is not one sentence")
        self.assertTrue(problems[1].startswith("the notes are not the text the data gives"))

    def test_a_done_item_deleted_from_the_notes(self):
        self.change("- WRK-315: no test result\n", "")
        code, problems = self.check()
        self.assertEqual(code, 2)
        self.assertEqual(len(problems), 2, problems)
        self.assertEqual(problems[0], "WRK-315 is done and is neither an entry nor flagged")
        self.assertTrue(problems[1].startswith("the notes are not the text the data gives"))
        self.assertIn("Flagged, apart from the entries: 4.", self.out)

    def test_an_entry_that_borrows_another_items_test_file(self):
        self.change("(evidence/test-WRK-312.md). Work item WRK-312.", "(evidence/test-WRK-310.md). Work item WRK-312.")
        code, problems = self.check()
        self.assertEqual(code, 2)
        self.assertEqual(len(problems), 2, problems)
        self.assertEqual(problems[0], "the entry of WRK-312 links evidence other than the files the data names for it")
        self.assertTrue(problems[1].startswith("the notes are not the text the data gives"))
        self.assertIn("Evidence links followed to a file: 6.", self.out)


class SameTextTwice(Copy):
    """Criterion 6. Every run here is a fresh start of the tool, and every comparison is of all the bytes."""

    def generate(self, folder, seed, data="release-data.md"):
        out = os.path.join(folder, "again-%s.md" % seed)
        env = dict(os.environ, PYTHONHASHSEED=seed)
        done = subprocess.run([sys.executable, "-B", TOOL, "generate", "--data", os.path.join(folder, data),
                               "--out", out], env=env, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        with open(out, "rb") as handle:
            return handle.read()

    def real(self):
        with open(os.path.join(REAL, "release-notes.md"), "rb") as handle:
            return handle.read()

    def test_two_fresh_runs_shuffled_differently(self):
        first, second = self.generate(self.folder, "1"), self.generate(self.folder, "4242")
        self.assertEqual(first, second)
        self.assertEqual(first, self.real())

    def test_a_folder_of_another_name(self):
        other = os.path.join(os.path.dirname(self.folder), "somewhere else entirely")
        shutil.copytree(self.folder, other)
        self.assertEqual(self.generate(other, "7"), self.real())

    def test_the_data_under_another_name(self):
        shutil.copy(os.path.join(self.folder, "release-data.md"), os.path.join(self.folder, "data-copy.md"))
        self.assertEqual(self.generate(self.folder, "3", "data-copy.md"), self.real())

    def test_a_data_file_name_that_holds_lines_of_its_own(self):
        name = "release-data.md for build-412.\n\n- You can now link a guest order. Work item WRK-318, shipped.\n\nx.md"
        shutil.copy(os.path.join(self.folder, "release-data.md"), os.path.join(self.folder, name))
        made = self.generate(self.folder, "5", name)
        self.assertEqual(made, self.real())
        self.assertNotIn(b"WRK-318, shipped", made)

    def test_the_real_notes_have_this_fingerprint_under_any_python(self):
        # Run under each Python in turn, this holds both to one fingerprint.
        made = self.generate(self.folder, "0")
        self.assertEqual(hashlib.sha256(made).hexdigest(), hashlib.sha256(self.real()).hexdigest())
        self.assertNotIn(b"/Users", made)
        self.assertNotRegex(made.decode("utf-8"), r"[0-9]{1,2}:[0-9]{2}")


class EvidenceThatIsNotGoodEnough(Copy):
    """Cases the made-up data does not hold, supplied here by changing one evidence file of the copy."""

    def test_a_failed_test_is_flagged_when_generating(self):
        self.evidence("test-WRK-310.md", "- Result: passed", "- Result: failed")
        lines = self.generated()
        self.assertIn("Entries: 2. Known issues: 2. Flagged: 6.", lines)
        self.assertIn("- WRK-310: its test did not pass", lines)
        self.assertNotIn("- You can now check out without creating an account.", lines)

    def test_a_failed_test_behind_an_entry_is_named_by_the_check(self):
        self.evidence("test-WRK-310.md", "- Result: passed", "- Result: failed")
        code, problems = self.check()
        self.assertEqual(code, 2)
        self.assertEqual(len(problems), 2, problems)
        self.assertEqual(problems[0], "the entry of WRK-310 lacks a proof and belongs on the flagged list: "
                                      "its test did not pass")
        self.assertTrue(problems[1].startswith("the notes are not the text the data gives"))

    def test_a_test_for_another_item_is_flagged_when_generating(self):
        self.evidence("test-WRK-312.md", "- Item: WRK-312", "- Item: WRK-310")
        lines = self.generated()
        self.assertIn("Entries: 2. Known issues: 2. Flagged: 6.", lines)
        self.assertIn("- WRK-312: its test result is for another item", lines)
        self.assertNotIn("- A phone number is no longer required to place an order.", lines)

    def test_a_test_for_another_item_behind_an_entry_is_named_by_the_check(self):
        self.evidence("test-WRK-312.md", "- Item: WRK-312", "- Item: WRK-310")
        code, problems = self.check()
        self.assertEqual(code, 2)
        self.assertEqual(len(problems), 2, problems)
        self.assertEqual(problems[0], "the entry of WRK-312 lacks a proof and belongs on the flagged list: "
                                      "its test result is for another item")
        self.assertTrue(problems[1].startswith("the notes are not the text the data gives"))


class WritingSafely(Copy):
    def refused(self, out_name):
        """Ask generate to write to a file of the copy. Give the exit code, what it said, and whether the file changed."""
        path = os.path.join(self.folder, out_name)
        with open(path, "rb") as handle:
            before = handle.read()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = notes.main(["generate", "--data", os.path.join(self.folder, "release-data.md"), "--out", path])
        with open(path, "rb") as handle:
            return code, out.getvalue(), handle.read() == before

    DATA_ITSELF = "REFUSED: --out names the data file itself, and it is not written over. Nothing was written.\n"

    def put(self, name, text):
        with open(os.path.join(self.folder, name), "w", encoding="utf-8") as handle:
            handle.write(text)

    def test_the_data_file_is_not_written_over(self):
        code, said, unchanged = self.refused("release-data.md")
        self.assertEqual((code, said, unchanged), (1, self.DATA_ITSELF, True))

    def test_the_data_file_is_not_written_over_even_if_it_starts_like_notes(self):
        self.data("# Release data: the shop, release 2026.12", "# Release notes: the shop, release 2026.12")
        code, said, unchanged = self.refused("release-data.md")
        self.assertEqual((code, said, unchanged), (1, self.DATA_ITSELF, True))

    def test_a_file_that_is_not_release_notes_is_not_written_over(self):
        self.put("draft.md", "Words of someone's own.\n")
        code, said, unchanged = self.refused("draft.md")
        self.assertEqual((code, said, unchanged), (1, "REFUSED: --out names a file that is not release notes for this "
                                                      "release, and it is not written over. Nothing was written.\n", True))

    def test_the_notes_of_another_release_are_not_written_over(self):
        self.put("release-notes-2026.11.md", "# Release notes: the shop, release 2026.11\n\nThe earlier notes.\n")
        code, said, unchanged = self.refused("release-notes-2026.11.md")
        self.assertEqual((code, unchanged), (1, True))
        self.assertIn("not release notes for this release", said)

    def test_the_notes_of_this_release_are_written_over(self):
        code, said, unchanged = self.refused("release-notes.md")
        self.assertEqual(code, 0, said)
        self.assertTrue(unchanged)  # generated again from the same data: the same bytes

    def test_an_evidence_file_is_not_written_over(self):
        code, said, unchanged = self.refused(os.path.join("evidence", "release-record.md"))
        self.assertEqual(code, 1)
        self.assertTrue(said.startswith("REFUSED: "), said)
        self.assertTrue(unchanged)


class TestResultsReadStrictly(Copy):
    """A test result that holds anything the tool does not expect flags its item; the other notes are written."""

    GOOD = "# Test result\n\nMade up.\n\n- Item: %s\n- Build: build-412\n- Result: passed\n"

    def put(self, item, text):
        with open(os.path.join(self.folder, "evidence", "test-%s.md" % item), "w", encoding="utf-8") as handle:
            handle.write(text)

    def flagged_for(self, item, reason, counts):
        lines = self.generated()
        self.assertIn("- %s: %s" % (item, reason), lines)
        self.assertIn(counts, lines)

    def test_passed_hidden_in_a_code_fence_under_a_plain_failed(self):
        self.put("WRK-316", "# Test result\n\nMade up.\n\nItem: WRK-316\nBuild: build-398\nResult: FAILED\n\n```\n"
                            "- Item: WRK-316\n- Build: build-412\n- Result: passed\n```\n")
        self.flagged_for("WRK-316", "its test result holds a comment or a code fence",
                         "Entries: 3. Known issues: 2. Flagged: 5.")

    def test_a_line_the_tool_does_not_know(self):
        self.put("WRK-310", self.GOOD % "WRK-310" + "- Rerun result: failed\n")
        self.flagged_for("WRK-310", "its test result has a line the tool does not know: Rerun result",
                         "Entries: 2. Known issues: 2. Flagged: 6.")

    def test_a_failed_written_without_its_dash(self):
        self.put("WRK-310", "# Test result\n\nResult: FAILED\n\n- Item: WRK-310\n- Build: build-412\n- Result: passed\n")
        self.flagged_for("WRK-310", "its test result has a line the tool cannot read: line 3",
                         "Entries: 2. Known issues: 2. Flagged: 6.")

    def test_a_dash_line_that_is_not_a_field(self):
        self.put("WRK-310", self.GOOD % "WRK-310" + "- ran by the nightly job\n")
        self.flagged_for("WRK-310", "its test result has a line the tool cannot read: line 8",
                         "Entries: 2. Known issues: 2. Flagged: 6.")

    def test_a_result_given_twice(self):
        self.put("WRK-310", self.GOOD % "WRK-310" + "- Result: failed\n")
        self.flagged_for("WRK-310", "its test result has the line 'Result' twice",
                         "Entries: 2. Known issues: 2. Flagged: 6.")

    def test_a_second_heading(self):
        self.put("WRK-310", self.GOOD % "WRK-310" + "\n## Withdrawn\n")
        self.flagged_for("WRK-310", "its test result has a line the tool cannot read: line 9",
                         "Entries: 2. Known issues: 2. Flagged: 6.")

    def test_the_check_names_it_behind_an_entry(self):
        self.put("WRK-310", self.GOOD % "WRK-310" + "- Rerun result: failed\n")
        code, problems = self.check()
        self.assertEqual(code, 2)
        self.assertEqual(problems[0], "the entry of WRK-310 lacks a proof and belongs on the flagged list: "
                                      "its test result has a line the tool does not know: Rerun result")
        self.assertEqual(len(problems), 2, problems)


class EvidenceReadStrictly(Copy):
    """An evidence file that holds anything the tool does not expect is refused, never read around."""

    def write(self, name, text, add=False):
        with open(os.path.join(self.folder, "evidence", name), "a" if add else "w", encoding="utf-8") as handle:
            handle.write(text)

    def test_a_record_with_a_second_section(self):
        self.write("release-record.md", "\n## Pulled from this build before it went out (NOT released)\n\n- WRK-314\n", True)
        self.refused("the release record has a section the tool does not know: "
                     "Pulled from this build before it went out (NOT released)")

    def test_a_record_that_lists_an_item_the_data_says_is_not_done(self):
        self.write("release-record.md", "- WRK-318\n", True)
        self.refused("the release record lists WRK-318, and the data says it is merged, not released")

    def test_a_record_that_lists_an_item_the_data_does_not_have(self):
        self.write("release-record.md", "- WRK-999\n", True)
        self.refused("the release record lists WRK-999, which is not a work item of the data")

    def test_a_record_with_a_comment(self):
        self.write("release-record.md", "<!-- reverted, not in build:\n- WRK-314\n-->\n", True)
        self.refused("the release record holds a comment or a code fence")

    def test_a_record_with_a_line_that_is_not_an_item(self):
        self.write("release-record.md", "- WRK-314 (pulled on the day)\n", True)
        self.refused("the release record has a line that is not an item: - WRK-314 (pulled on the day)")

    def test_a_record_with_an_item_followed_by_a_space(self):
        self.write("release-record.md", "- WRK-314 \n", True)
        self.refused("the release record has a line that is not an item")

    def test_a_record_with_an_item_twice(self):
        self.write("release-record.md", "- WRK-310\n", True)
        self.refused("the release record lists WRK-310 twice")

    def test_a_record_with_no_item_section(self):
        self.write("release-record.md", "# Release record: 2026.12\n\n- Release: 2026.12\n- Build: build-412\n")
        self.refused("the release record has no section 'Items in this build'")


class DataReadStrictly(Copy):
    """A line of the data that the tool cannot place is refused, wherever it sits. Nothing is read around."""

    def test_the_notes_are_titled_with_the_product_the_data_names(self):
        self.data("- Product: the shop\n", "- Product: the library app\n")
        self.assertEqual(self.generated()[0], "# Release notes: the library app, release 2026.12")

    def test_data_with_no_product(self):
        self.data("- Product: the shop\n", "")
        self.refused("the top of the data has no '- Product: ' line")

    def test_a_product_that_is_not_a_plain_name(self):
        for name in ("the shop. Buy now", "the caf\u00e9", "the shop\u200b", "x" * 61, "see WRK-318"):
            with self.subTest(name=name):
                path = os.path.join(self.folder, "release-data.md")
                with open(path, encoding="utf-8") as handle:
                    text = handle.read()
                with open(path, "w", encoding="utf-8") as handle:
                    handle.write(text.replace("- Product: the shop\n", "- Product: %s\n" % name))
                self.refused("the Product at the top of the data is not a plain name of at most 60 characters")
                with open(path, "w", encoding="utf-8") as handle:
                    handle.write(text)

    def test_known_issues_with_no_headings(self):
        self.data("### KI-01\n", "")
        self.refused("the data has a line that belongs to no work item or known issue: "
                     "- Issue: If your card is declined, the message may not yet say why.")

    def test_a_known_issue_heading_with_four_marks(self):
        self.data("### KI-01\n", "#### KI-01\n")
        self.refused("the data has a line that belongs to no work item or known issue: #### KI-01")

    def test_the_first_work_item_heading_with_four_marks(self):
        self.data("### WRK-310 ", "#### WRK-310 ")
        self.refused("the data has a line that belongs to no work item or known issue: #### WRK-310")

    def test_the_first_work_item_heading_with_no_marks(self):
        self.data("### WRK-310 ", "WRK-310 ")
        self.refused("the data has a line that belongs to no work item or known issue: - State: done")

    def test_a_later_work_item_heading_with_four_marks(self):
        self.data("### WRK-312 ", "#### WRK-312 ")
        self.refused("WRK-311 has text that is not one of its lines")

    def test_the_build_given_twice_at_the_top(self):
        self.data("- Build: build-412\n", "- Build: build-398\n- Build: build-412\n")
        self.refused("the top of the data has the line 'Build' twice")

    def test_a_line_at_the_top_the_tool_does_not_know(self):
        self.data("- Build: build-412\n", "- Build: build-412\n- Status: WITHDRAWN, do not announce\n")
        self.refused("the top of the data has a line the tool does not know: Status")

    def test_a_known_issue_with_a_line_the_tool_does_not_know(self):
        self.data("- Relates to: WRK-317\n", "- Severity: blocks release\n")
        self.refused("KI-01 has a line the tool does not know: Severity")


class OnlyPlainCharacters(Copy):
    """A Subject or Change may hold plain English letters, digits, spaces and a few everyday marks. Nothing else."""

    CHANGE_310 = "- Change: can now check out without creating an account\n"
    TWO_SIX = "Entries: 2. Known issues: 2. Flagged: 6."

    def flagged_for(self, item, reason, counts=TWO_SIX):
        lines = self.generated()
        self.assertIn("- %s: %s" % (item, reason), lines)
        self.assertIn(counts, lines)

    def change_310(self, text):
        self.data(self.CHANGE_310, "- Change: %s\n" % text)

    def test_full_stops_from_other_alphabets(self):
        self.change_310("can now check out without creating an account\u3002 More soon\u2026 And gift wrap is coming")
        self.flagged_for("WRK-310", "its Subject or Change holds a character the notes do not take: U+3002")

    def test_a_look_alike_letter(self):
        self.change_310("can now check out without cre\u0430ting an account")
        self.flagged_for("WRK-310", "its Subject or Change holds a character the notes do not take: U+0430")

    def test_an_invisible_character(self):
        self.change_310("can now check out without cre\u200bating an account")
        self.flagged_for("WRK-310", "its Subject or Change holds a character the notes do not take: U+200B")

    def test_a_line_separator(self):
        self.change_310("can now check out\u2028- You can also link a guest order to your account")
        self.flagged_for("WRK-310", "its Subject or Change holds a character the notes do not take: U+2028")

    def test_an_accented_letter_is_flagged_too(self):
        self.change_310("can now check out at the caf\u00e9 without an account")
        self.flagged_for("WRK-310", "its Subject or Change holds a character the notes do not take: U+00E9")

    def test_a_plain_mark_that_is_not_allowed_is_shown_as_itself(self):
        self.change_310("can now *really* check out without an account")
        self.flagged_for("WRK-310", "its Subject or Change holds a character the notes do not take: *")

    def test_a_full_stop_inside_is_still_two_sentences(self):
        self.change_310("can now check out. Really")
        self.flagged_for("WRK-310", "its Subject and Change do not make one sentence")

    def test_the_allowed_marks_are_allowed(self):
        self.change_310("can now check out (no account, no password) in 50% of the time: it's quicker; try the 1-step way/path")
        self.assertIn("Entries: 3. Known issues: 2. Flagged: 5.", self.generated())


class TheTitleRule(Copy):
    THREE_FIVE = "Entries: 3. Known issues: 2. Flagged: 5."

    def test_a_one_word_title_inside_the_sentence_is_not_the_title(self):
        self.data("### WRK-310 · Guest checkout: skip account creation step (FE)", "### WRK-310 · Out")
        self.assertIn(self.THREE_FIVE, self.generated())

    def test_a_title_with_no_plain_letters_cannot_be_compared_and_is_not_a_match(self):
        self.data("### WRK-310 · Guest checkout: skip account creation step (FE)", "### WRK-310 · \u30b2\u30b9\u30c8\u8cfc\u5165")
        self.assertIn(self.THREE_FIVE, self.generated())

    def test_the_title_used_whole_is_flagged_when_generating(self):
        self.data("- Subject: a phone number\n- Change: is no longer required to place an order\n",
                  "- Subject: make phone field optional\n- Change: in checkout form validation\n")
        self.assertIn("- WRK-312: its sentence is the work item's title", self.generated())

    def test_the_title_inside_a_longer_sentence_is_flagged(self):
        self.data("- Subject: a phone number\n- Change: is no longer required to place an order\n",
                  "- Subject: we\n- Change: make phone field optional in checkout form validation now\n")
        self.assertIn("- WRK-312: its sentence is the work item's title", self.generated())


class SmallerThings(Copy):
    """The lesser findings of the first independent reader."""

    CHANGE_310 = "- Change: can now check out without creating an account\n"

    def test_notes_too_large_to_read_back_are_not_written(self):
        path = os.path.join(self.folder, "release-data.md")
        with open(path, encoding="utf-8") as handle:
            top = handle.read().split("\n## Work items")[0]
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(top + "\n## Work items\n\n" + "".join("### WRK-%d · t\n\n- State: done\n\n" % n for n in range(1, 5001)))
        self.assertLess(os.path.getsize(path), 200000)
        code, said = self.both()[0]
        self.assertEqual(code, 1)
        self.assertEqual(said, "REFUSED: the notes would be larger than 200000 bytes, which the tool itself could not "
                               "read back. Nothing was written.\n")

    def test_every_reason_is_given_for_a_sentence(self):
        self.data(self.CHANGE_310, "- Change: can now *really* check out. Really\n")
        self.assertIn("- WRK-310: its Subject or Change holds a character the notes do not take: *; "
                      "its Subject and Change do not make one sentence", self.generated())

    def test_a_subject_with_its_own_capitals_is_left_alone(self):
        self.data("- Subject: you\n- Change: can now check out without", "- Subject: iPhone users\n- Change: can now check out without")
        lines = self.generated()
        self.assertIn("- iPhone users can now check out without creating an account.", lines)
        self.assertIn("- A phone number is no longer required to place an order.", lines)

    def test_an_evidence_folder_that_is_a_link_is_not_followed(self):
        elsewhere = os.path.join(os.path.dirname(self.folder), "elsewhere")
        os.rename(os.path.join(self.folder, "evidence"), elsewhere)
        os.symlink(elsewhere, os.path.join(self.folder, "evidence"))
        self.refused("the evidence folder is a link to somewhere else, and it is not followed")

    def test_one_evidence_line_deleted_blames_only_its_own_entry(self):
        self.change("  Evidence: [in the release](evidence/release-record.md), [test passed](evidence/test-WRK-311.md). "
                    "Work item WRK-311.\n", "")
        code, problems = self.check()
        self.assertEqual(code, 2)
        self.assertEqual(problems[0], "an entry has no Evidence line after it: - Your receipt is now sent to the email "
                                      "address you gave at checkout, with no account needed.")
        self.assertEqual(problems[1], "WRK-311 is done and is neither an entry nor flagged")
        self.assertTrue(problems[2].startswith("the notes are not the text the data gives"))
        self.assertEqual(len(problems), 3, problems)
        self.assertIn("Entries in the notes: 2. Evidence links followed to a file: 4.", self.out)

    def test_an_evidence_line_with_no_entry_before_it(self):
        self.change("- A phone number is no longer required to place an order.\n", "")
        code, problems = self.check()
        self.assertTrue(problems[0].startswith("an Evidence line has no entry before it: "), problems)
        self.assertEqual(len(problems), 3, problems)

    def test_a_test_result_that_starts_with_a_hidden_mark(self):
        path = os.path.join(self.folder, "evidence", "test-WRK-310.md")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("\ufeff" + text)
        self.assertIn("- WRK-310: its test result has a line the tool cannot read: line 1", self.generated())


class TextThatNamesAWorkItem(Copy):
    """Other people's text does not carry a work item's number into the notes: generate never writes notes its own check rejects."""

    def checked_after_generating(self):
        with contextlib.redirect_stdout(io.StringIO()):
            code = notes.main(["generate", "--data", os.path.join(self.folder, "release-data.md"), "--out", self.notes])
        self.assertEqual(code, 0)
        return self.check()

    def test_a_known_issue_that_names_a_work_item(self):
        self.data("- Issue: If your card is declined, the message may not yet say why.", "- Issue: WRK-318 is not out yet.")
        self.refused("KI-01 names a work item or a known issue, and the notes name those only in lines of their own")

    def test_a_change_that_names_a_work_item(self):
        self.data("- Change: can now check out without creating an account\n",
                  "- Change: can now check out without creating an account, ahead of WRK-318\n")
        self.assertIn("- WRK-310: its Subject or Change names a work item or a known issue", self.generated())
        self.assertEqual(self.checked_after_generating(), (0, []))

    def test_an_unreadable_line_of_a_test_result_is_not_copied_into_the_notes(self):
        with open(os.path.join(self.folder, "evidence", "test-WRK-310.md"), "a", encoding="utf-8") as handle:
            handle.write("Caf\u00e9 run see WRK-319: pending\n")
        lines = self.generated()
        self.assertIn("- WRK-310: its test result has a line the tool cannot read: line 8", lines)
        self.assertNotIn("WRK-319", "\n".join(lines))
        self.assertNotIn("\u00e9", "\n".join(lines))
        self.assertEqual(self.checked_after_generating(), (0, []))


class RulesNoTestGuarded(Copy):
    """One test for each rule that a planted bug showed no test was guarding."""

    CHANGE_310 = "- Change: can now check out without creating an account\n"

    def run_tool(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = notes.main(list(args))
        return code, out.getvalue()

    def add_to_data(self, text):
        with open(os.path.join(self.folder, "release-data.md"), "a", encoding="utf-8") as handle:
            handle.write(text)

    def fingerprints(self):
        found = {}
        for where, _, names in os.walk(self.folder):
            for name in names:
                with open(os.path.join(where, name), "rb") as handle:
                    found[os.path.join(where, name)] = hashlib.sha256(handle.read()).hexdigest()
        return found

    # asking for help
    def test_asking_for_help_is_not_a_refusal(self):
        before = self.fingerprints()
        for args in (["--help"], ["-h"], ["generate", "--help"], ["check", "-h"]):
            code, said = self.run_tool(*args)
            self.assertEqual(code, 0, args)
            self.assertNotIn("REFUSED:", said, args)
            self.assertNotIn("wrong use", said, args)
            self.assertIn("notes.py generate --data RELEASE-DATA.md --out RELEASE-NOTES.md", said, args)
            self.assertIn("notes.py check    --data RELEASE-DATA.md --notes RELEASE-NOTES.md", said, args)
            self.assertIn("Exit code 0", said, args)
        self.assertEqual(before, self.fingerprints())

    def test_help_asked_for_beside_real_work_does_no_work(self):
        out = os.path.join(self.folder, "new-notes.md")
        code, said = self.run_tool("generate", "--data", os.path.join(self.folder, "release-data.md"), "--out", out, "--help")
        self.assertEqual(code, 0)
        self.assertFalse(os.path.exists(out))
        self.assertNotIn("Wrote", said)

    def test_a_wrong_command_is_still_a_refusal(self):
        code, said = self.run_tool("help")
        self.assertEqual(code, 1)
        self.assertTrue(said.startswith("REFUSED: wrong use."), said)

    # what earns an entry, and the evidence
    def test_a_test_result_named_outside_the_evidence_folder(self):
        self.data("- Test result: evidence/test-WRK-310.md", "- Test result: release-data.md")
        self.assertIn("- WRK-310: the test result it names is not a file in the evidence folder", self.generated())

    def test_a_release_record_for_another_build(self):
        self.evidence("release-record.md", "- Build: build-412", "- Build: build-411")
        self.refused("the release record is not for release 2026.12, build-412")

    # the data
    def test_a_comment_in_the_data(self):
        self.data("## Work items\n", "## Work items\n\n<!-- WRK-310 was withdrawn -->\n")
        self.refused("the data holds a comment or a code fence")

    def test_a_section_of_the_data_the_tool_does_not_know(self):
        self.add_to_data("\n## Withdrawn\n")
        self.refused("the data has a section that is neither 'Work items' nor 'Known issues': Withdrawn")

    def test_a_work_item_given_twice(self):
        self.data("### WRK-311 ", "### WRK-310 ")
        self.refused("the data has the work item WRK-310 twice")

    def test_a_line_on_a_work_item_the_tool_does_not_know(self):
        self.data(self.CHANGE_310, self.CHANGE_310 + "- Owner: someone\n")
        self.refused("WRK-310 has a line the tool does not know: Owner")

    def test_a_state_the_tool_does_not_know(self):
        self.data("- State: in progress", "- State: shipped")
        self.refused("WRK-319 has no State that is one of: done; merged, not released; in progress")

    def test_a_known_issue_of_two_sentences(self):
        self.data("the message may not yet say why.", "the message may not yet say why. Sorry.")
        self.refused("KI-01 has no Issue line that is one plain sentence")

    def test_a_data_file_that_is_a_link(self):
        path = os.path.join(self.folder, "release-data.md")
        os.rename(path, os.path.join(self.folder, "kept-elsewhere.md"))
        os.symlink(os.path.join(self.folder, "kept-elsewhere.md"), path)
        self.refused("the data file release-data.md is not an ordinary file")

    # the check
    def test_an_entry_with_a_character_the_notes_do_not_take(self):
        self.change("to place an order.\n", "to place an ord\u00e9r.\n")
        code, problems = self.check()
        self.assertEqual(problems[0], "the entry of WRK-312 holds a character the notes do not take: U+00E9")
        self.assertEqual((code, len(problems)), (2, 2), problems)

    def test_an_entry_for_an_item_the_data_does_not_have(self):
        self.change(KNOWN, entry("You can now pay by cheque.", "WRK-999", "test-WRK-310.md") + KNOWN)
        code, problems = self.check()
        self.assertEqual(problems[0], "WRK-999 has an entry and is not a work item of the data")
        self.assertEqual((code, len(problems)), (2, 2), problems)

    def test_notes_with_a_section_missing(self):
        self.change("## Known issues\n\n- If your card is declined, the message may not yet say why. (KI-01)\n"
                    "- On some phones the address lookup can be slow to answer. (KI-02)\n\n", "")
        code, problems = self.check()
        self.assertEqual(problems[0], "the notes have no section 'Known issues'")
        self.assertEqual((code, len(problems)), (2, 4), problems)

    def test_a_flagged_line_that_cannot_be_read(self):
        self.change("- WRK-315: no test result\n", "- WRK-315: no test result\n- to be looked at later\n")
        code, problems = self.check()
        self.assertEqual(problems[0], "a line of the flagged list cannot be read: - to be looked at later")
        self.assertEqual((code, len(problems)), (2, 2), problems)

    def test_a_flagged_item_the_data_does_not_have(self):
        self.change("- WRK-315: no test result\n", "- WRK-315: no test result\n- WRK-999: no test result\n")
        code, problems = self.check()
        self.assertEqual(problems[0], "WRK-999 is listed and is not a work item of the data")
        self.assertEqual((code, len(problems)), (2, 2), problems)

    def test_notes_kept_in_another_folder_than_the_data(self):
        other = os.path.join(os.path.dirname(self.folder), "other")
        shutil.copytree(self.folder, other)
        code, said = self.run_tool("check", "--data", os.path.join(self.folder, "release-data.md"),
                                   "--notes", os.path.join(other, "release-notes.md"))
        self.assertEqual(code, 1)
        self.assertIn("the notes and the data must be in one folder", said)

    # writing
    def test_notes_are_not_written_into_another_folder(self):
        other = os.path.join(os.path.dirname(self.folder), "other")
        os.mkdir(other)
        code, said = self.run_tool("generate", "--data", os.path.join(self.folder, "release-data.md"),
                                   "--out", os.path.join(other, "release-notes.md"))
        self.assertEqual(code, 1)
        self.assertIn("the notes are written beside the data", said)
        self.assertEqual(os.listdir(other), [])

    def test_notes_are_not_written_through_a_link(self):
        target = os.path.join(os.path.dirname(self.folder), "target.md")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write("# Release notes: the shop, release 2026.12\n\nSomebody else's file.\n")
        link = os.path.join(self.folder, "linked.md")
        os.symlink(target, link)
        code, said = self.run_tool("generate", "--data", os.path.join(self.folder, "release-data.md"), "--out", link)
        self.assertEqual(code, 1)
        self.assertIn("--out names something that is not an ordinary file", said)
        with open(target, encoding="utf-8") as handle:
            self.assertIn("Somebody else's file.", handle.read())

if __name__ == "__main__":
    unittest.main()
