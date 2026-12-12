"""Tests of impact.py. Written by an AI assistant (Claude) at the participant's direction.

Each test builds a small made-up repository in a temporary folder (or reads the real made-up one), calls the tool
with the words a person would type, and compares what it printed with FACTS WRITTEN IN THE TEST. The tool is called
inside the test's own process; the last class, AsAProgram, starts it as a real program. No test takes its expected answer
from the tool's own lists or constants. To find the piles and distances in what was printed, the tests lean on
four headings of the tool ("AFFECTED, FOUND BY IDENTIFIER" and the other three), on "Reached requirements:" and
on "REFUSED:".

    python3 -B -m unittest discover -s tests
"""

import contextlib
import hashlib
import io
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import impact  # noqa: E402

CONTEXT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "context", "impact"))
REAL = os.path.join(CONTEXT, "sample-repo")
REAL_REPORT = os.path.join(CONTEXT, "impact-report.md")

HEADS = {
    "AFFECTED, FOUND BY IDENTIFIER": "identifier",
    "AFFECTED, FOUND BY THE OLD WORDS ONLY": "words",
    "CHECKED AND NOT AFFECTED": "clear",
    "COULD NOT BE TRACED": "untraced",
}
CHANGE = '# made up\nid: CHG-1\ntitle: Change the limit\nchanges: [REQ-1]\nold_text: ["old limit"]\n'


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = impact.main(list(argv))
    return code, out.getvalue()


def piles(text):
    """{pile: [paths]} read from what `trace` printed."""
    found = {short: [] for short in HEADS.values()}
    current = None
    for line in text.splitlines():
        head = re.match(r"([A-Z][A-Z ,]+): [0-9]+\Z", line)
        if head:
            current = HEADS.get(head.group(1))
        elif not line.strip() or not line.startswith(" "):
            current = None
        elif current:
            item = re.match(r"  `([^`]+)`  ", line)
            if item:
                found[current].append(item.group(1))
    return found


def reached(text):
    """{requirement: steps} read from the line "Reached requirements:"."""
    line = [line for line in text.splitlines() if line.startswith("Reached requirements: ")][0]
    result = {}
    for name, how in re.findall(r"(REQ-[0-9]+) \(([^)]*)\)", line):
        result[name] = 0 if how == "direct" else int(how.split()[0])
    return result


def checksums(top):
    sums = {}
    for folder, names, files in os.walk(top):
        names[:] = [name for name in names if name != ".claude"]
        for name in files:
            full = os.path.join(folder, name)
            with open(full, "rb") as stream:
                sums[os.path.relpath(full, top)] = hashlib.sha256(stream.read()).hexdigest()
    return sums


class Case(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.tmp = os.path.realpath(holder.name)
        self.repo = os.path.join(self.tmp, "repo")
        os.mkdir(self.repo)

    def make(self, files, change=CHANGE):
        """Write a repository. REQ-1 and the change CHG-1 (about REQ-1, old words "old limit") are there unless given."""
        whole = {"requirements/REQ-1.md": "# REQ-1: the limit\n"}
        if change is not None:
            whole["changes/CHG-1.yaml"] = change
        whole.update(files)
        for path, text in whole.items():
            full = os.path.join(self.repo, *path.split("/"))
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "wb") as stream:
                stream.write(text if isinstance(text, bytes) else text.encode("utf-8"))

    def trace(self, *more):
        return run("trace", "--repo", self.repo, "--change", "CHG-1", *more)

    def piles(self):
        code, text = self.trace()
        self.assertEqual(code, 0, text)
        return piles(text)

    def refused(self, *argv):
        code, text = run(*argv)
        self.assertEqual(code, 1, text)
        self.assertTrue(text.startswith("REFUSED: "), text)
        self.assertEqual(text.count("\n"), 1, "a refusal is one line")
        self.assertTrue(text.endswith("Nothing was written.\n"), text)
        return text


# ------------------------------------------------------------------ the real made-up repository

class TheRealRepository(unittest.TestCase):
    """The answers below were agreed with the participant before the tool existed."""

    def trace(self):
        code, text = run("trace", "--repo", REAL, "--change", "CHG-1")
        self.assertEqual(code, 0, text)
        return text

    def test_the_four_piles_are_the_ones_agreed_beforehand(self):
        self.assertEqual(piles(self.trace()), {
            "identifier": ["requirements/REQ-3.md", "requirements/REQ-7.md", "requirements/REQ-9.md",
                           "src/booking.py", "src/kitchen.py", "src/seating.py",
                           "tests/test_booking.py", "tests/test_seating.py", "docs/guide.md", "release/notes-2.3.md"],
            "words": ["src/confirmation.py", "docs/faq.md"],
            "clear": ["requirements/REQ-1.md", "requirements/REQ-12.md", "src/hours.py", "tests/test_hours.py",
                      "docs/opening.md", "release/notes-2.4.md"],
            "untraced": ["docs/history.md"],
        })

    def test_the_distances_are_the_ones_agreed_beforehand(self):
        self.assertEqual(reached(self.trace()), {"REQ-3": 0, "REQ-7": 1, "REQ-9": 2})

    def test_nineteen_files_each_in_one_pile(self):
        found = piles(self.trace())
        every = [path for paths in found.values() for path in paths]
        self.assertEqual(len(every), 19)
        self.assertEqual(len(set(every)), 19)

    def test_the_old_words_are_on_five_lines_of_four_files(self):
        code, text = run("words", "--repo", REAL, "--change", "CHG-1")
        self.assertEqual(code, 0)
        found = re.findall(r"  `([^`]+)` line ([0-9]+), ", text)
        self.assertEqual(found, [("requirements/REQ-3.md", "1"), ("requirements/REQ-3.md", "3"),
                                 ("src/confirmation.py", "4"), ("docs/faq.md", "5"), ("docs/guide.md", "9")])

    def test_the_requirement_that_contradicts_is_found_by_its_link_and_not_by_the_words(self):
        code, text = run("words", "--repo", REAL, "--change", "CHG-1")
        self.assertNotIn("`requirements/REQ-7.md` line", text)
        self.assertIn("requirements/REQ-7.md", piles(self.trace())["identifier"])

    def test_the_mark_that_names_no_requirement_is_reported(self):
        text = self.trace()
        part = text.split("MARKS THAT NAME SOMETHING THE REPOSITORY DOES NOT HAVE: ")[1]
        self.assertTrue(part.startswith("1\n  REQ-8: `tests/test_seating.py` line 2\n"), part[:80])

    def test_no_release_file_names_the_change(self):
        self.assertIn("No file in release/ carries an @includes mark that names CHG-1.", self.trace())

    def test_what_is_marked_for_each_reached_requirement(self):
        part = self.trace().split("WHAT IS MARKED FOR EACH REACHED REQUIREMENT\n")[1]
        blocks = re.split(r"\n  (?=REQ-)", "\n" + part.split("\n\n")[0])[1:]
        nothing = {block.split(" ")[0]: [line.strip().split(":")[0] for line in block.splitlines()
                                         if "NOTHING MARKED" in line] for block in blocks}
        self.assertEqual(nothing, {"REQ-3": [], "REQ-7": ["documentation", "release"],
                                   "REQ-9": ["tests", "documentation", "release"]})

    def test_back_from_the_seating_test(self):
        code, text = run("back", "--repo", REAL, "--from", "tests/test_seating.py")
        self.assertEqual(code, 0)
        order = re.findall(r"^( +)(REQ-[0-9]+)  ", text, re.M)
        self.assertEqual([(len(pad) // 4, name) for pad, name in order], [(1, "REQ-7"), (2, "REQ-3"), (1, "REQ-8")])
        self.assertIn("Requirements found going back: 2. Names that lead nowhere: 1.", text)

    def fresh(self):
        """The report as the tool writes it now from the real repository."""
        with tempfile.TemporaryDirectory() as out:
            path = os.path.join(out, "r.md")
            self.assertEqual(run("trace", "--repo", REAL, "--change", "CHG-1", "--out", path)[0], 0)
            with open(path, encoding="utf-8") as stream:
                return stream.read()

    def test_no_command_changes_the_repository(self):
        before = checksums(REAL)
        with tempfile.TemporaryDirectory() as out:
            for argv in (["marks", "--repo", REAL], ["reach", "--repo", REAL, "--change", "CHG-1"],
                         ["words", "--repo", REAL, "--change", "CHG-1"],
                         ["trace", "--repo", REAL, "--change", "CHG-1"],
                         ["trace", "--repo", REAL, "--change", "CHG-1", "--out", os.path.join(out, "r.md")],
                         ["back", "--repo", REAL, "--from", "src/kitchen.py"]):
                self.assertEqual(run(*argv)[0], 0, argv)
        self.assertEqual(checksums(REAL), before)
        self.assertEqual(len(before), 21)

    def test_the_report_handed_in_is_what_the_tool_writes_now(self):
        with tempfile.TemporaryDirectory() as out:
            fresh = os.path.join(out, "r.md")
            self.assertEqual(run("trace", "--repo", REAL, "--change", "CHG-1", "--out", fresh)[0], 0)
            with open(fresh, "rb") as one, open(REAL_REPORT, "rb") as two:
                self.assertEqual(one.read(), two.read())

    def test_every_piece_of_evidence_in_a_fresh_report_is_a_real_line_of_a_real_file(self):
        report = self.fresh()
        evidence = re.findall(r"^  - .*: `([^`]+)` line ([0-9]+): `(.*)`$", report, re.M)
        self.assertEqual(len(evidence), 15)
        for path, number, quoted in evidence:
            with open(os.path.join(REAL, *path.split("/")), encoding="utf-8") as stream:
                self.assertEqual(stream.read().split("\n")[int(number) - 1].strip(), quoted, path)

    def test_every_affected_item_in_a_fresh_report_has_evidence_under_it(self):
        lines = self.fresh().split("\n")
        affected, pile = 0, ""
        for index, line in enumerate(lines):
            if line.startswith("### "):
                pile = line
            elif line.startswith("- `") and pile.startswith("### Affected"):
                affected += 1
                self.assertTrue(lines[index + 1].startswith("  - "), line)
        self.assertEqual(affected, 12)

    def test_a_fresh_report_has_the_five_areas_and_lists_what_could_not_be_traced(self):
        report = self.fresh()
        for title in ("## 1. Requirements", "## 2. Code", "## 3. Tests", "## 4. Documentation", "## 5. Release"):
            self.assertEqual(report.count(title), 1, title)
        self.assertEqual(report.count("### Could not be traced: "), 5)
        self.assertIn("### Could not be traced: 1\n\n- `docs/history.md`", report)
        self.assertEqual(report.count("How this area was checked: "), 5)


# ------------------------------------------------------------------ reading

class Reading(Case):
    def test_a_carriage_return_alone_ends_a_line(self):
        self.make({"src/a.py": b"x = 1\r# @implements REQ-1\rold limit\n"})
        code, text = run("marks", "--repo", self.repo)
        self.assertIn("`src/a.py`  @implements REQ-1 (line 2)", text)
        code, text = run("words", "--repo", self.repo, "--change", "CHG-1")
        self.assertIn("`src/a.py` line 3, `old limit`", text)

    def test_an_identifier_has_one_to_six_digits(self):
        self.make({"src/six.py": "# @implements REQ-123456\n", "src/seven.py": "# @implements REQ-1234567\n"})
        code, text = run("marks", "--repo", self.repo)
        self.assertIn("`src/six.py`  @implements REQ-123456 (line 1)", text)
        self.assertIn("`src/seven.py`  no mark\n      PROBLEM at line 1: the mark @implements names `REQ-1234567`, "
                      "which is not an identifier", text)

    def test_more_than_2000_files_is_refused_and_2000_is_not(self):
        self.make({"src/f%04d.py" % n: "" for n in range(1998)})          # with REQ-1 and the change: 2000
        code, text = run("marks", "--repo", self.repo)
        self.assertEqual(code, 0, text[:200])
        self.make({"src/one-more.py": ""})
        self.assertIn("more than 2000 files", self.refused("marks", "--repo", self.repo))

    def test_a_file_over_the_size_limit_is_not_read_and_one_at_the_limit_is(self):
        mark = b"# @implements REQ-1\n"
        self.make({"src/at.py": mark + b"x" * (1_000_000 - len(mark)), "src/over.py": mark + b"x" * (1_000_001 - len(mark))})
        code, text = self.trace()
        self.assertEqual(piles(text)["identifier"], ["requirements/REQ-1.md", "src/at.py"])
        self.assertEqual(piles(text)["untraced"], ["src/over.py"])
        self.assertIn("it is larger than 1000000 bytes", text)

    def test_a_path_that_cannot_be_shown_is_refused(self):
        self.make({"src/a\x07b.py": "# @implements REQ-1\n"})
        text = self.refused("marks", "--repo", self.repo)
        self.assertIn("a character that cannot be shown: src/a?b.py", text)

    def test_files_are_listed_in_order_whatever_order_they_were_made_in(self):
        self.make({"zz.txt": "", "src/z.py": "", "requirements/REQ-10.md": "# r\n"})
        self.make({"mm.txt": "", "src/m.py": "", "requirements/REQ-2.md": "# r\n"})
        self.make({"aa.txt": "", "src/a.py": ""})
        code, text = run("marks", "--repo", self.repo)
        listed = re.findall(r"^  `([^`]+)`", text, re.M)
        self.assertEqual(listed, ["requirements/REQ-1.md", "requirements/REQ-2.md", "requirements/REQ-10.md",
                                  "src/a.py", "src/m.py", "src/z.py", "changes/CHG-1.yaml", "aa.txt", "mm.txt", "zz.txt"])

    def test_a_comma_with_no_name_beside_it_is_a_problem_that_says_so(self):
        self.make({"src/a.py": "# @implements REQ-1,\n"})
        code, text = run("marks", "--repo", self.repo)
        self.assertIn("PROBLEM at line 1: the mark @implements has a comma with no name beside it", text)

    def test_control_characters_in_a_line_are_shown_as_question_marks(self):
        self.make({"src/a.py": "old limit \x1b[1A\x0c\u2028\u202e here\tand\n"})
        out = os.path.join(self.tmp, "r.md")
        code, text = self.trace("--out", out)
        self.assertEqual(code, 0, text)
        with open(out, encoding="utf-8") as stream:
            page = stream.read()
        code, words = run("words", "--repo", self.repo, "--change", "CHG-1")
        for said in (page, words):
            self.assertIn("`old limit ?[1A??? here\tand`", said)
            for bad in "\x1b\x0c\u2028\u202e":
                self.assertNotIn(bad, said)

    def test_two_names_after_one_mark(self):
        self.make({"requirements/REQ-2.md": "x\n", "src/a.py": "# @implements REQ-2, REQ-1\n"})
        code, text = run("marks", "--repo", self.repo)
        self.assertIn("`src/a.py`  @implements REQ-2 (line 1), REQ-1 (line 1)", text)

    def test_the_end_of_an_html_comment_is_not_part_of_the_name(self):
        self.make({"docs/a.md": "text\n\n<!-- @describes REQ-1 -->\n"})
        self.assertEqual(self.piles()["identifier"], ["requirements/REQ-1.md", "docs/a.md"])

    def test_a_longer_word_is_not_a_mark(self):
        self.make({"src/a.py": "# @implementsX REQ-1\n# @implements-later REQ-1\n", "src/b.py": "# @implementsREQ-1\n"})
        self.assertEqual(self.piles()["untraced"], ["src/a.py", "src/b.py"])
        code, text = run("marks", "--repo", self.repo)
        self.assertIn("`src/a.py`  no mark\n  `src/b.py`  no mark\n", text)
        self.assertNotIn("PROBLEM", text)

    def test_a_mark_of_another_area_is_not_followed(self):
        self.make({"src/a.py": "# @verifies REQ-1\n"})
        code, text = self.trace()
        self.assertEqual(piles(text)["untraced"], ["src/a.py"])
        self.assertIn("belongs to another area", text)

    def test_a_mark_that_names_nothing_is_a_problem(self):
        self.make({"src/a.py": "# @implements\n"})
        code, text = run("marks", "--repo", self.repo)
        self.assertIn("PROBLEM at line 1: the mark @implements names nothing", text)
        self.assertEqual(self.piles()["untraced"], ["src/a.py"])

    def test_a_name_that_is_not_an_identifier_is_a_problem(self):
        self.make({"src/a.py": "# @implements the limit\n", "src/b.py": "# @implements REQ-1 and more\n"})
        self.assertEqual(self.piles()["untraced"], ["src/a.py", "src/b.py"])

    def test_a_good_name_beside_a_bad_one_still_counts(self):
        self.make({"src/a.py": "# @implements REQ-1, nonsense\n"})
        code, text = self.trace()
        self.assertEqual(piles(text)["identifier"], ["requirements/REQ-1.md", "src/a.py"])

    def test_only_includes_may_name_a_change(self):
        self.make({"src/a.py": "# @implements CHG-1\n", "release/n.md": "<!-- @includes CHG-1 -->\n"})
        code, text = self.trace()
        found = piles(text)
        self.assertEqual(found["words"], ["src/a.py"], "the name is there as text, but the mark is not a link")
        self.assertEqual(found["identifier"], ["requirements/REQ-1.md", "release/n.md"])
        self.assertIn("PROBLEM in this file (line 1): the mark @implements names CHG-1, but only @includes", text)
        self.assertIn("CHG-1 is named, in an @includes mark, by: `release/n.md`", text)

    def test_a_requirement_that_leans_on_itself_is_a_problem(self):
        self.make({"requirements/REQ-2.md": "<!-- @depends-on REQ-2 -->\n"})
        code, text = run("marks", "--repo", self.repo)
        self.assertIn("REQ-2 is said to lean on itself", text)

    def test_the_folder_decides_the_area_also_deep_inside(self):
        self.make({"src/deep/er/a.txt": "# @implements REQ-1\n", "tests/a.py": "# @implements REQ-1\n"})
        found = self.piles()
        self.assertIn("src/deep/er/a.txt", found["identifier"])
        self.assertEqual(found["untraced"], ["tests/a.py"])

    def test_dot_names_outside_the_areas_are_passed_over_and_counted(self):
        self.make({"src/a.py": "# @implements REQ-1\n", ".git/config": "x\n", ".editorconfig": "x\n"})
        code, text = run("marks", "--repo", self.repo)
        self.assertEqual(code, 0, text)
        self.assertIn("Names that begin with a dot, outside the five areas, passed over: 2", text)
        self.assertNotIn("config", text.replace(".editorconfig", ""))

    def test_a_dot_file_inside_an_area_is_not_passed_over_in_silence(self):
        self.make({"src/a.py": "# @implements REQ-1\n", "src/.hidden.py": "# @implements REQ-1\nold limit\n"})
        found = self.piles()
        self.assertEqual(found["untraced"], ["src/.hidden.py"])
        self.assertEqual(found["identifier"], ["requirements/REQ-1.md", "src/a.py"])
        self.assertEqual(found["clear"], [])

    def test_a_dot_folder_inside_an_area_is_one_entry_and_is_not_entered(self):
        self.make({"docs/.drafts/a.md": "<!-- @describes REQ-1 -->\n", "docs/.drafts/b.md": "old limit\n"})
        found = self.piles()
        self.assertEqual(found["untraced"], ["docs/.drafts/"])
        self.assertEqual(found["identifier"], ["requirements/REQ-1.md"])
        self.assertEqual(found["words"], [])

    def test_a_linked_folder_inside_an_area_is_reported_and_not_followed(self):
        self.make({"src/a.py": "x = 1\n# @implements REQ-9\n".replace("REQ-9", "REQ-1")})
        elsewhere = os.path.join(self.tmp, "elsewhere")
        os.mkdir(elsewhere)
        with open(os.path.join(elsewhere, "e.py"), "w") as stream:
            stream.write("# @implements REQ-1\n")
        os.symlink(elsewhere, os.path.join(self.repo, "src", "vendored"))
        code, text = self.trace()
        self.assertEqual(code, 0, text)
        self.assertEqual(piles(text)["untraced"], ["src/vendored/"])
        self.assertNotIn("e.py", text)
        self.assertIn("  Code: 2 files: 1 / 0 / 0 / 1", text)

    def test_a_folder_that_cannot_be_opened_is_reported(self):
        self.make({"src/a.py": "# @implements REQ-1\n", "src/locked/l.py": "# @implements REQ-1\n"})
        locked = os.path.join(self.repo, "src", "locked")
        os.chmod(locked, 0)
        self.addCleanup(os.chmod, locked, 0o755)
        if os.access(locked, os.R_OK):
            self.skipTest("this user can open any folder")
        found = self.piles()
        self.assertEqual(found["untraced"], ["src/locked/"])
        self.assertEqual(found["identifier"], ["requirements/REQ-1.md", "src/a.py"])

    def test_an_area_folder_that_is_a_link_is_not_called_empty(self):
        self.make({"src/a.py": "# @implements REQ-1\n"})
        elsewhere = os.path.join(self.tmp, "elsewhere")
        os.mkdir(elsewhere)
        with open(os.path.join(elsewhere, "t.py"), "w") as stream:
            stream.write("# @verifies REQ-1\n")
        os.symlink(elsewhere, os.path.join(self.repo, "tests"))
        code, text = self.trace()
        self.assertEqual(code, 0, text)
        self.assertEqual(piles(text)["untraced"], ["tests/"])
        self.assertNotIn("NO FILES in tests/", text)
        self.assertIn("  Tests: 1 file: 0 / 0 / 0 / 1", text)

    def test_the_trace_says_what_lies_outside_the_five_areas(self):
        self.make({"src/a.py": "# @implements REQ-1\n", "config/limits.yaml": "old limit\n", "README.md": "x\n"})
        code, text = self.trace()
        self.assertEqual(code, 0, text)
        self.assertIn("Outside the five areas, and so not read or searched: 2 files,", text)
        self.assertEqual(piles(text)["words"], [])

    def test_a_file_outside_the_areas_is_listed_and_not_read(self):
        self.make({"README.md": "the old limit\n<!-- @describes REQ-1 -->\n", "other/x.md": "old limit\n"})
        code, text = run("marks", "--repo", self.repo)
        self.assertIn("Outside the five areas, listed and not read: 2\n  `README.md`\n  `other/x.md`", text)
        every = [path for paths in self.piles().values() for path in paths]
        self.assertEqual(every, ["requirements/REQ-1.md"])

    def test_a_requirement_file_with_another_name_cannot_be_traced(self):
        self.make({"requirements/notes.md": "about limits\n", "requirements/REQ-2.txt": "x\n"})
        self.assertEqual(self.piles()["untraced"], ["requirements/REQ-2.txt", "requirements/notes.md"])

    def test_a_file_that_is_not_text_is_not_read(self):
        self.make({"docs/a.md": b"\xff\xfe old limit", "docs/b.md": b"old limit \x00"})
        code, text = self.trace()
        self.assertEqual(piles(text)["untraced"], ["docs/a.md", "docs/b.md"])
        self.assertEqual(text.count("it was not read"), 2)

    def test_a_link_is_not_followed(self):
        self.make({"docs/real.md": "<!-- @describes REQ-1 -->\n"})
        os.symlink(os.path.join(self.repo, "docs", "real.md"), os.path.join(self.repo, "docs", "link.md"))
        found = self.piles()
        self.assertEqual(found["untraced"], ["docs/link.md"])
        self.assertIn("docs/real.md", found["identifier"])

    def test_line_numbers_with_windows_line_ends(self):
        self.make({"docs/a.md": "one\r\ntwo\r\n<!-- @describes REQ-1 -->\r\nthe old limit\r\n"})
        code, text = self.trace()
        self.assertIn("`docs/a.md` line 3", text)
        self.assertIn("`docs/a.md` line 4", text)

    def test_requirements_are_listed_by_number(self):
        self.make({"requirements/REQ-12.md": "x\n", "requirements/REQ-3.md": "x\n"})
        code, text = run("marks", "--repo", self.repo)
        self.assertEqual(re.findall(r"`requirements/(REQ-[0-9]+)\.md`", text), ["REQ-1", "REQ-3", "REQ-12"])

    def test_the_same_folder_gives_the_same_output(self):
        self.make({"src/a.py": "# @implements REQ-1\n"})
        self.assertEqual(run("marks", "--repo", self.repo), run("marks", "--repo", self.repo))

    def test_the_fingerprint_changes_when_one_byte_changes(self):
        self.make({"src/a.py": "# @implements REQ-1\n"})
        one = run("marks", "--repo", self.repo)[1].splitlines()[0]
        self.make({"src/a.py": "# @implements REQ-1 \n"})
        self.assertNotEqual(one, run("marks", "--repo", self.repo)[1].splitlines()[0])


# ------------------------------------------------------------------ refusals

class Refusals(Case):
    def test_old_words_of_80_characters_are_taken_and_of_81_are_refused(self):
        self.make({"src/a.py": "x" * 80 + "\n"}, change=CHANGE.replace("old limit", "x" * 80))
        self.assertEqual(self.piles()["words"], ["src/a.py"])
        self.make({}, change=CHANGE.replace("old limit", "x" * 81))
        self.assertIn("longer than 80 characters", self.refused("trace", "--repo", self.repo, "--change", "CHG-1"))

    def test_a_linked_repository_is_refused_with_a_slash_after_it_too(self):
        self.make({})
        os.symlink(self.repo, os.path.join(self.tmp, "link"))
        for way in ("link", "link/", "link/.", "link//"):
            self.assertIn("is a link", self.refused("marks", "--repo", os.path.join(self.tmp, "") + way))

    def test_a_title_that_is_too_long_or_cannot_be_shown(self):
        for title in ("x" * 201, "a \x07 bell"):
            self.make({}, change=CHANGE.replace("Change the limit", title))
            self.assertIn("the title is empty, longer than 200 characters, or cannot be shown",
                          self.refused("trace", "--repo", self.repo, "--change", "CHG-1"))
        self.make({}, change=CHANGE.replace("Change the limit", "x" * 200))
        self.assertEqual(self.trace()[0], 0)

    def test_the_same_old_words_with_other_spaces_or_capitals_are_there_twice(self):
        self.make({}, change=CHANGE.replace('["old limit"]', '["old limit", "OLD   Limit"]'))
        self.assertIn("the same old words are there twice", self.refused("trace", "--repo", self.repo, "--change", "CHG-1"))

    def test_a_report_name_that_is_a_folder(self):
        self.make({})
        os.mkdir(os.path.join(self.tmp, "r.md"))
        text = self.refused("trace", "--repo", self.repo, "--change", "CHG-1", "--out", os.path.join(self.tmp, "r.md"))
        self.assertIn("--out is there and is not a plain file", text)

    def test_a_repository_that_is_not_a_folder(self):
        self.refused("marks", "--repo", os.path.join(self.tmp, "nothing"))

    def test_a_repository_that_is_a_link(self):
        self.make({})
        os.symlink(self.repo, os.path.join(self.tmp, "link"))
        self.refused("marks", "--repo", os.path.join(self.tmp, "link"))

    def test_a_folder_with_none_of_the_five_areas(self):
        os.mkdir(os.path.join(self.repo, "lib"))
        self.assertIn("none of the five area folders", self.refused("marks", "--repo", self.repo))

    def test_the_same_requirement_number_written_two_ways(self):
        self.make({"requirements/REQ-01.md": "x\n"})
        self.assertIn("same requirement number", self.refused("marks", "--repo", self.repo))

    def test_the_same_requirement_in_a_subfolder(self):
        self.make({"requirements/old/REQ-1.md": "x\n"})
        self.refused("marks", "--repo", self.repo)

    def test_options_the_tool_does_not_have(self):
        self.make({})
        for argv in (["marks", "--repo", self.repo, "--fix"], ["-h"], ["marks", "--help"], [], ["mend"],
                     ["trace", "--repo", self.repo], ["trace", "--repo", self.repo, "--chan", "CHG-1"]):
            self.refused(*argv)

    def test_a_change_that_is_not_there(self):
        self.make({})
        self.assertIn("no file changes/CHG-2.yaml", self.refused("trace", "--repo", self.repo, "--change", "CHG-2"))
        self.refused("trace", "--repo", self.repo, "--change", "REQ-1")
        self.refused("trace", "--repo", self.repo, "--change", "chg-1")

    def test_a_change_asked_for_with_its_number_written_another_way(self):
        self.make({})
        self.refused("trace", "--repo", self.repo, "--change", "CHG-01")

    def test_two_change_files_with_the_same_number(self):
        self.make({"changes/CHG-01.yaml": CHANGE})
        self.assertIn("two files", self.refused("trace", "--repo", self.repo, "--change", "CHG-1"))

    def bad_change(self, text):
        self.make({}, change=text)
        return self.refused("trace", "--repo", self.repo, "--change", "CHG-1")

    def test_a_change_file_with_a_line_missing(self):
        for key in ("id", "title", "changes", "old_text"):
            text = "".join(line + "\n" for line in CHANGE.splitlines() if not line.startswith(key + ":"))
            self.assertIn(f"no line for {key}", self.bad_change(text))

    def test_a_change_file_with_a_line_twice_or_a_line_it_does_not_know(self):
        self.assertIn("a second time", self.bad_change(CHANGE + "title: Another\n"))
        self.assertIn("line 6", self.bad_change(CHANGE + "owner: somebody\n"))
        self.bad_change(CHANGE + "  indented: x\n")

    def test_a_change_whose_id_is_not_its_file_name(self):
        self.bad_change(CHANGE.replace("id: CHG-1", "id: CHG-2"))

    def test_a_change_about_a_requirement_the_repository_does_not_have(self):
        self.assertIn("no requirement REQ-5", self.bad_change(CHANGE.replace("[REQ-1]", "[REQ-5]")))

    def test_a_change_about_a_requirement_number_written_another_way(self):
        self.assertIn("it has REQ-1", self.bad_change(CHANGE.replace("[REQ-1]", "[REQ-01]")))

    def test_a_change_about_nothing_or_about_the_same_thing_twice(self):
        self.bad_change(CHANGE.replace("[REQ-1]", "[]"))
        self.bad_change(CHANGE.replace("[REQ-1]", "REQ-1"))
        self.bad_change(CHANGE.replace("[REQ-1]", "[REQ-1, REQ-1]"))
        self.bad_change(CHANGE.replace("[REQ-1]", "[CHG-1]"))

    def test_old_words_that_are_not_clear(self):
        for bad in ("[old limit]", '["old limit", "OLD LIMIT"]', '[" old limit"]', '[""]', '["a\\"b"]',
                    '"old limit"', '["' + "x" * 81 + '"]'):
            self.bad_change(CHANGE.replace('["old limit"]', bad))

    def test_a_title_that_is_empty(self):
        self.bad_change(CHANGE.replace("title: Change the limit", "title:"))

    def test_a_refusal_shows_no_character_that_cannot_be_shown(self):
        text = self.refused("marks", "--repo", os.path.join(self.tmp, "no"), "--\x1b[31mred\n")
        self.assertNotIn("\x1b", text)


# ------------------------------------------------------------------ reach

class Reach(Case):
    def test_the_direction_of_a_link(self):
        """REQ-1 leans on REQ-2. A change to REQ-1 does not reach REQ-2; a change to REQ-2 would reach REQ-1."""
        self.make({"requirements/REQ-1.md": "<!-- @depends-on REQ-2 -->\n", "requirements/REQ-2.md": "x\n"})
        code, text = self.trace()
        self.assertEqual(reached(text), {"REQ-1": 0})
        self.assertEqual(piles(text)["clear"], ["requirements/REQ-2.md"])

    def test_the_shortest_distance_is_kept(self):
        """REQ-4 leans on REQ-1 (one step) and on REQ-3, which is two steps away."""
        self.make({"requirements/REQ-2.md": "@depends-on REQ-1\n", "requirements/REQ-3.md": "@depends-on REQ-2\n",
                   "requirements/REQ-4.md": "@depends-on REQ-3\n@depends-on REQ-1\n"})
        self.assertEqual(reached(self.trace()[1]), {"REQ-1": 0, "REQ-2": 1, "REQ-4": 1, "REQ-3": 2})

    def test_a_circle_of_links_ends(self):
        self.make({"requirements/REQ-1.md": "@depends-on REQ-3\n", "requirements/REQ-2.md": "@depends-on REQ-1\n",
                   "requirements/REQ-3.md": "@depends-on REQ-2\n"})
        self.assertEqual(reached(self.trace()[1]), {"REQ-1": 0, "REQ-2": 1, "REQ-3": 2})

    def test_a_change_about_two_requirements(self):
        self.make({"requirements/REQ-2.md": "x\n", "requirements/REQ-3.md": "@depends-on REQ-2\n",
                   "requirements/REQ-4.md": "x\n"},
                  change=CHANGE.replace("[REQ-1]", "[REQ-2, REQ-1]"))
        self.assertEqual(reached(self.trace()[1]), {"REQ-1": 0, "REQ-2": 0, "REQ-3": 1})

    def test_a_file_takes_the_distance_of_the_nearest_requirement_it_names(self):
        self.make({"requirements/REQ-2.md": "@depends-on REQ-1\n", "requirements/REQ-3.md": "@depends-on REQ-2\n",
                   "src/far.py": "# @implements REQ-3\n", "src/near.py": "# @implements REQ-3, REQ-2\n",
                   "src/on.py": "# @implements REQ-1\n"})
        code, text = self.trace()
        self.assertIn("`src/far.py`  2 steps away\n", text)
        self.assertIn("`src/near.py`  1 step away\n", text)
        self.assertIn("`src/on.py`  direct\n", text)

    def test_reach_shows_the_line_that_carries_each_step(self):
        self.make({"requirements/REQ-2.md": "title\n\n\n<!-- @depends-on REQ-1 -->\n"})
        code, text = run("reach", "--repo", self.repo, "--change", "CHG-1")
        self.assertIn("REQ-2  1 step away, through REQ-1  `requirements/REQ-2.md`\n      line 4: ", text)
        self.assertIn("Requirements reached by following @depends-on: 2 of 2", text)


# ------------------------------------------------------------------ the old words

class Words(Case):
    def found(self, text):
        self.make({"docs/a.md": text})
        code, out = run("words", "--repo", self.repo, "--change", "CHG-1")
        self.assertEqual(code, 0, out)
        return [int(number) for number in re.findall(r"`docs/a.md` line ([0-9]+), ", out)]

    def test_capitals_do_not_matter(self):
        self.assertEqual(self.found("The Old Limit.\nOLD LIMIT\n"), [1, 2])

    def test_the_words_must_stand_alone(self):
        self.assertEqual(self.found("the bold limit\nold limits\nold limit2\nold_limit\n_old limit\n"), [])

    def test_marks_around_the_words_do_not_hide_them(self):
        self.assertEqual(self.found("(old limit)\n\"old limit\".\n**old limit**\nold limit\n"), [1, 2, 3, 4])

    def test_a_space_stands_for_any_run_of_spaces_and_tabs(self):
        self.assertEqual(self.found("old   limit\nold\tlimit\noldlimit\n"), [1, 2])

    def test_words_broken_over_two_lines_are_not_found(self):
        self.assertEqual(self.found("the old\nlimit\n"), [])

    def test_other_words_for_the_same_thing_are_not_found(self):
        self.assertEqual(self.found("the former limit\nthe limit of old\n"), [])

    def test_the_change_file_itself_is_not_searched(self):
        self.make({})
        code, text = run("words", "--repo", self.repo, "--change", "CHG-1")
        self.assertIn("Files that hold the old words: 0", text)

    def test_a_change_with_no_old_words(self):
        self.make({"docs/a.md": "old limit\n"}, change=CHANGE.replace('["old limit"]', "[]"))
        self.assertEqual(self.piles()["words"], [])
        self.assertEqual(self.piles()["untraced"], ["docs/a.md"])

    def test_two_old_words_on_one_line_are_both_named(self):
        self.make({"docs/a.md": "old limit, earlier cap\n"},
                  change=CHANGE.replace('["old limit"]', '["old limit", "earlier cap"]'))
        code, text = run("words", "--repo", self.repo, "--change", "CHG-1")
        self.assertIn("`docs/a.md` line 1, `old limit` and `earlier cap`:", text)

    def test_signs_in_the_old_words_are_plain_signs(self):
        self.make({"docs/a.md": "cost 5.00 (net)\ncost 5x00 (net)\n"},
                  change=CHANGE.replace('["old limit"]', '["5.00 (net)"]'))
        code, text = run("words", "--repo", self.repo, "--change", "CHG-1")
        self.assertEqual(re.findall(r"`docs/a.md` line ([0-9]+)", text), ["1"])


# ------------------------------------------------------------------ sorting

class Sorting(Case):
    def test_the_changes_own_name_in_plain_words_is_found_as_text_and_not_as_a_link(self):
        self.make({"requirements/REQ-2.md": "# r\n",
                   "release/n.md": "<!-- @includes REQ-2 -->\n\nThis release carries CHG-1.\n",
                   "docs/d.md": "<!-- @describes REQ-2 -->\nSee CHG-10 and XCHG-1.\n"})
        code, text = self.trace()
        found = piles(text)
        self.assertEqual(found["words"], ["release/n.md"])
        self.assertEqual(found["clear"], ["requirements/REQ-2.md", "docs/d.md"])
        self.assertIn("      it names CHG-1 in plain words, not in a mark: `release/n.md` line 3", text)
        self.assertIn("No file in release/ carries an @includes mark that names CHG-1.", text)
        self.assertIn("In plain words, not in a mark, CHG-1 is named in: `release/n.md`.", text)

    def test_a_mark_that_names_the_change_is_a_link_and_is_not_counted_again_as_text(self):
        self.make({"release/n.md": "<!-- @includes CHG-1 -->\n"})
        code, text = self.trace()
        self.assertEqual(piles(text)["identifier"], ["requirements/REQ-1.md", "release/n.md"])
        self.assertNotIn("in plain words", text)

    def test_a_problem_in_an_affected_file_is_shown_with_it(self):
        self.make({"src/a.py": "# @implements REQ-1, REQ-x\n# @verifies REQ-1\n", "src/b.py": "old limit\n# @verifies REQ-1\n"})
        code, text = self.trace()
        self.assertEqual(piles(text)["identifier"], ["requirements/REQ-1.md", "src/a.py"])
        self.assertIn("`src/a.py`  direct. PROBLEM in this file (line 1): the mark @implements names `REQ-x`, "
                      "which is not an identifier, and 1 more", text)
        self.assertIn("`src/b.py`  it has no mark. PROBLEM in this file (line 2): the mark @verifies belongs", text)

    def test_a_requirement_the_change_names_is_affected_even_if_its_file_cannot_be_read(self):
        self.make({"requirements/REQ-1.md": b"\xff\xfe not text", "requirements/REQ-2.md": b"\xff\xfe not text",
                   "src/a.py": "# @implements REQ-1\n"})
        code, text = self.trace()
        self.assertEqual(code, 0, text)
        found = piles(text)
        self.assertEqual(found["identifier"], ["requirements/REQ-1.md", "src/a.py"])
        self.assertEqual(found["untraced"], ["requirements/REQ-2.md"])
        self.assertIn("ITS FILE WAS NOT READ (it is not UTF-8 text)", text)
        self.assertIn("      the change names it: `changes/CHG-1.yaml` line 4", text)

    def test_with_no_old_words_the_tool_does_not_claim_a_word_search(self):
        self.make({"requirements/REQ-2.md": "# REQ-2\n", "src/a.py": "# @implements REQ-2\n", "src/b.py": "x = 1\n"},
                  change=CHANGE.replace('["old limit"]', "[]"))
        out = os.path.join(self.tmp, "r.md")
        code, text = self.trace("--out", out)
        self.assertEqual(code, 0, text)
        self.assertEqual(piles(text)["clear"], ["requirements/REQ-2.md", "src/a.py"])
        self.assertEqual(piles(text)["untraced"], ["src/b.py"])
        with open(out, encoding="utf-8") as stream:
            page = stream.read()
        for said in (text, page):
            self.assertNotIn("was searched for the old words", said)
            self.assertNotIn("none of the old words", said)
            self.assertNotIn("either way of looking", said)
            self.assertIn("search for old words did not run", said)
            self.assertIn("a weaker search than usual", said.lower())
            self.assertIn("the change gives no old words", said)
        code, text = run("words", "--repo", self.repo, "--change", "CHG-1")
        self.assertEqual(code, 0, text)
        self.assertNotIn("Searched", text)
        self.assertIn("no word search was made", text)

    def test_with_old_words_the_tool_says_the_search_was_made(self):
        self.make({"src/a.py": "x = 1\n"})
        code, text = self.trace()
        self.assertIn("every line was searched for the old words", text)
        self.assertNotIn("did not run", text)

    def test_a_file_with_a_link_and_the_old_words_is_in_one_pile_with_both_as_evidence(self):
        self.make({"docs/a.md": "<!-- @describes REQ-1 -->\nthe old limit\n"})
        code, text = self.trace()
        found = piles(text)
        self.assertEqual(found["identifier"], ["requirements/REQ-1.md", "docs/a.md"])
        self.assertEqual(found["words"], [])
        self.assertIn("its @describes names REQ-1: `docs/a.md` line 1", text)
        self.assertIn("it holds the old words `old limit`: `docs/a.md` line 2", text)

    def test_old_words_in_a_file_marked_with_something_not_reached(self):
        self.make({"requirements/REQ-2.md": "x\n", "docs/a.md": "<!-- @describes REQ-2 -->\nthe old limit\n"})
        code, text = self.trace()
        self.assertEqual(piles(text)["words"], ["docs/a.md"])
        self.assertIn("names only REQ-2, which the change does not reach", text)

    def test_a_file_marked_only_with_something_not_reached_is_checked_and_not_affected(self):
        self.make({"requirements/REQ-2.md": "x\n", "tests/a.py": "# @verifies REQ-2\n"})
        code, text = self.trace()
        self.assertEqual(piles(text)["clear"], ["requirements/REQ-2.md", "tests/a.py"])
        self.assertIn("`tests/a.py`  its @verifies names REQ-2 (line 1), which the change does not reach", text)

    def test_a_file_with_no_mark_and_no_old_words_is_never_called_not_affected(self):
        self.make({"docs/a.md": "nothing to see\n", "src/a.py": "x = 1\n", "tests/a.py": "\n", "release/a.md": ""})
        found = self.piles()
        self.assertEqual(found["untraced"], ["src/a.py", "tests/a.py", "docs/a.md", "release/a.md"])
        self.assertEqual(found["clear"], [])

    def test_a_file_whose_only_mark_names_nothing_real_cannot_be_traced(self):
        self.make({"tests/a.py": "# @verifies REQ-8\n"})
        code, text = self.trace()
        self.assertEqual(piles(text)["untraced"], ["tests/a.py"])
        self.assertIn("MARKS THAT NAME SOMETHING THE REPOSITORY DOES NOT HAVE: 1\n  REQ-8: `tests/a.py` line 1", text)

    def test_a_dead_mark_beside_one_that_is_not_reached_is_not_called_not_affected(self):
        self.make({"requirements/REQ-2.md": "x\n", "tests/a.py": "# @verifies REQ-2, REQ-8\n"})
        self.assertEqual(self.piles()["untraced"], ["tests/a.py"])

    def test_a_dead_mark_beside_one_that_is_reached_is_affected_and_still_reported(self):
        self.make({"tests/a.py": "# @verifies REQ-8, REQ-1\n"})
        code, text = self.trace()
        self.assertIn("tests/a.py", piles(text)["identifier"])
        self.assertIn("  REQ-8: `tests/a.py` line 1", text)

    def test_a_dead_link_between_requirements_is_reported(self):
        self.make({"requirements/REQ-2.md": "@depends-on REQ-9\n"})
        code, text = self.trace()
        self.assertEqual(piles(text)["untraced"], ["requirements/REQ-2.md"])
        self.assertIn("  REQ-9: `requirements/REQ-2.md` line 1", text)

    def test_a_release_file_that_names_another_change_that_exists(self):
        other = CHANGE.replace("CHG-1", "CHG-2")
        self.make({"changes/CHG-2.yaml": other, "release/n.md": "@includes CHG-2\n"})
        code, text = self.trace()
        self.assertEqual(piles(text)["clear"], ["release/n.md"])
        self.assertIn("MARKS THAT NAME SOMETHING THE REPOSITORY DOES NOT HAVE: 0", text)
        self.assertIn("No file in release/ carries an @includes mark that names CHG-1.", text)

    def test_every_file_is_in_exactly_one_pile(self):
        self.make({"requirements/REQ-2.md": "@depends-on REQ-1\nold limit\n", "requirements/x.md": "x\n",
                   "src/a.py": "# @implements REQ-2\n", "src/b.py": "old limit\n", "src/c.py": "\n",
                   "tests/a.py": "# @verifies REQ-7\nold limit\n", "docs/a.md": "@describes REQ-1\n@verifies REQ-1\n",
                   "release/a.md": b"\xff"})
        every = [path for paths in self.piles().values() for path in paths]
        self.assertEqual(sorted(every), sorted(["requirements/REQ-1.md", "requirements/REQ-2.md", "requirements/x.md",
                                                "src/a.py", "src/b.py", "src/c.py", "tests/a.py", "docs/a.md",
                                                "release/a.md"]))

    def test_an_area_with_no_files_is_not_called_no_impact(self):
        self.make({"src/a.py": "# @implements REQ-1\n"})
        os.mkdir(os.path.join(self.repo, "docs"))
        code, text = self.trace()
        for title, folder in (("Tests", "tests"), ("Documentation", "docs"), ("Release", "release")):
            self.assertIn(f"  {title}: NO FILES in {folder}/. Nothing could be checked there", text)

    def test_the_counts_area_by_area(self):
        self.make({"src/a.py": "# @implements REQ-1\n", "src/b.py": "old limit\n", "src/c.py": "\n"})
        code, text = self.trace()
        self.assertIn("  Requirements: 1 file: 1 / 0 / 0 / 0\n  Code: 3 files: 1 / 1 / 0 / 1\n", text)

    def test_what_is_marked_names_files_by_area_and_says_when_there_are_none(self):
        self.make({"src/a.py": "# @implements REQ-1\n", "src/b.py": "# @implements REQ-1\n", "docs/a.md": "x\n"})
        code, text = self.trace()
        self.assertIn("  REQ-1 (direct)\n      code: `src/a.py`, `src/b.py`\n      tests: NOTHING MARKED\n"
                      "      documentation: NOTHING MARKED\n      release: NOTHING MARKED\n", text)


# ------------------------------------------------------------------ the report

class Report(Case):
    def setUp(self):
        super().setUp()
        self.make({"src/a.py": "# @implements REQ-1\n", "docs/a.md": "plain\n", "docs/b.md": "a `tick` and old limit\n"})
        self.out = os.path.join(self.tmp, "report.md")

    def listing(self):
        return sorted(os.path.join(folder, name) for folder, _, files in os.walk(self.tmp) for name in files)

    def no_report(self, out):
        before = self.listing()
        text = self.refused("trace", "--repo", self.repo, "--change", "CHG-1", "--out", out)
        self.assertEqual(self.listing(), before)
        return text

    def test_a_bar_in_a_file_name_does_not_break_the_table(self):
        self.make({"src/a|b.py": "# @implements REQ-1\n"})
        out = os.path.join(self.tmp, "r.md")
        code, text = self.trace("--out", out)
        self.assertEqual(code, 0, text)
        with open(out, encoding="utf-8") as stream:
            row = [line for line in stream.read().split("\n") if line.startswith("| REQ-1 | direct |")][0]
        self.assertIn("`src/a\\|b.py`", row)
        self.assertEqual(len(re.findall(r"(?<!\\)\|", row)), 7, row)

    def test_without_out_nothing_is_written_anywhere(self):
        before = self.listing()
        self.assertEqual(self.trace()[0], 0)
        self.assertEqual(self.listing(), before)

    def test_the_report_is_written_and_the_repository_is_as_it_was(self):
        before = checksums(self.repo)
        code, text = self.trace("--out", self.out)
        self.assertEqual(code, 0)
        self.assertEqual(checksums(self.repo), before)
        with open(self.out, "rb") as stream:
            data = stream.read()
        self.assertIn(f"report.md, {len(data)} bytes, sha256 {hashlib.sha256(data).hexdigest()}", text)

    def test_the_report_is_refused_inside_the_repository(self):
        os.mkdir(os.path.join(self.repo, "deep"))
        for out in (os.path.join(self.repo, "report.md"), os.path.join(self.repo, "docs", "report.md"),
                    os.path.join(self.repo, "deep", "report.md"), os.path.join(self.repo, "docs", "..", "r.md")):
            self.assertIn("inside the repository", self.no_report(out))

    def test_the_report_is_refused_inside_the_repository_reached_through_a_link(self):
        os.symlink(os.path.join(self.repo, "docs"), os.path.join(self.tmp, "elsewhere"))
        self.assertIn("inside the repository", self.no_report(os.path.join(self.tmp, "elsewhere", "report.md")))

    def test_names_and_folders_that_are_refused(self):
        self.no_report(os.path.join(self.tmp, "report.txt"))
        self.no_report(os.path.join(self.tmp, ".md"))
        self.no_report(os.path.join(self.tmp, "no-such-folder", "report.md"))
        self.no_report(os.path.join(self.tmp, "a b.md"))

    def test_a_file_the_tool_did_not_write_is_left_alone(self):
        with open(self.out, "w") as stream:
            stream.write("# my notes\n")
        self.assertIn("did not write", self.no_report(self.out))
        with open(self.out) as stream:
            self.assertEqual(stream.read(), "# my notes\n")

    def test_a_link_as_the_report_is_refused(self):
        target = os.path.join(self.tmp, "target.md")
        self.assertEqual(self.trace("--out", target)[0], 0)
        os.symlink(target, self.out)
        self.no_report(self.out)

    def test_a_working_file_in_the_way_is_left_alone(self):
        with open(self.out + ".impact-tmp", "w") as stream:
            stream.write("mine")
        self.assertIn("in the way", self.no_report(self.out))
        with open(self.out + ".impact-tmp") as stream:
            self.assertEqual(stream.read(), "mine")

    def test_the_tool_replaces_its_own_report_and_leaves_no_working_file(self):
        self.assertEqual(self.trace("--out", self.out)[0], 0)
        with open(self.out, "rb") as stream:
            first = stream.read()
        self.make({"docs/c.md": "old limit\n"})
        self.assertEqual(self.trace("--out", self.out)[0], 0)
        with open(self.out, "rb") as stream:
            second = stream.read()
        self.assertNotEqual(first, second)
        self.assertIn(b"`docs/c.md`", second)
        self.assertFalse(os.path.lexists(self.out + ".impact-tmp"))

    def test_the_same_repository_gives_the_same_report_byte_for_byte(self):
        other = os.path.join(self.tmp, "other.md")
        self.trace("--out", self.out)
        self.trace("--out", other)
        with open(self.out, "rb") as one, open(other, "rb") as two:
            self.assertEqual(one.read(), two.read())

    def test_the_report_does_not_hold_the_path_of_the_repository(self):
        self.trace("--out", self.out)
        with open(self.out, encoding="utf-8") as stream:
            report = stream.read()
        self.assertNotIn(self.tmp, report)
        self.assertNotIn(os.path.basename(self.tmp), report)

    def test_a_line_with_a_backtick_is_shown_whole_inside_longer_fences(self):
        self.trace("--out", self.out)
        with open(self.out, encoding="utf-8") as stream:
            self.assertIn("`docs/b.md` line 1: ``a `tick` and old limit``\n", stream.read())

    def test_an_area_with_no_impact_says_how_it_was_checked_and_what_is_not_known(self):
        self.make({"docs/b.md": "plain too\n", "requirements/REQ-2.md": "x\n", "tests/a.py": "# @verifies REQ-2\n"})
        self.trace("--out", self.out)
        with open(self.out, encoding="utf-8") as stream:
            report = stream.read()
        docs = report.split("## 4. Documentation")[1].split("## 5.")[0]
        self.assertIn("How this area was checked: 2 of 2 files read.", docs)
        self.assertIn("**No impact was found in this area** by either way of looking. 2 files could not be traced", docs)
        tests = report.split("## 3. Tests")[1].split("## 4.")[0]
        self.assertIn("**No impact was found in this area** by either way of looking.\n", tests)
        self.assertNotIn("**No impact was found", report.split("## 2. Code")[1].split("## 3.")[0])
        self.assertIn("There are no files in `release/`. Nothing could be checked there.", report)

    def test_the_report_says_the_counts_are_not_an_estimate(self):
        self.trace("--out", self.out)
        with open(self.out, encoding="utf-8") as stream:
            self.assertIn("They are not an estimate.", stream.read())


# ------------------------------------------------------------------ the trace back

class Back(Case):
    def back(self, start):
        code, text = run("back", "--repo", self.repo, "--from", start)
        self.assertEqual(code, 0, text)
        return [(len(pad) // 4, name) for pad, name in re.findall(r"^( +)(REQ-[0-9]+|CHG-[0-9]+)  ", text, re.M)], text

    def test_a_change_named_by_a_release_file_is_shown_and_is_not_a_name_that_leads_nowhere(self):
        self.make({"release/n.md": "<!-- @includes CHG-1, REQ-1, REQ-5 -->\n"})
        code, text = run("back", "--repo", self.repo, "--from", "release/n.md")
        self.assertEqual(code, 0, text)
        self.assertIn("    CHG-1  a change, not a requirement. The trace stops here.", text)
        self.assertIn("Requirements found going back: 1. Names that lead nowhere: 1.", text)

    def test_a_requirement_that_cannot_be_read_stops_the_trace_and_is_named(self):
        self.make({"requirements/REQ-1.md": b"\xff\xfe not text", "tests/t.py": "# @verifies REQ-1\n"})
        code, text = run("back", "--repo", self.repo, "--from", "tests/t.py")
        self.assertEqual(code, 0, text)
        self.assertIn("REQ-1  `requirements/REQ-1.md`  COULD NOT BE READ", text)
        self.assertIn("Requirements whose file could not be read: 1.", text)
        self.assertNotIn("Traceback", text)

    def test_a_very_long_chain_is_walked_to_its_end(self):
        files = {"requirements/REQ-%d.md" % n: "# r%d\n<!-- @depends-on REQ-%d -->\n" % (n, n - 1) for n in range(2, 1301)}
        self.make(files)
        code, text = run("back", "--repo", self.repo, "--from", "requirements/REQ-1300.md")
        self.assertEqual(code, 0, text[:300])
        self.assertIn("Requirements found going back: 1299.", text)
        self.assertIn("REQ-1  `requirements/REQ-1.md`  `# REQ-1: the limit`", text)

    def test_from_a_test_to_its_requirement_and_on(self):
        self.make({"requirements/REQ-2.md": "t\n@depends-on REQ-1\n", "tests/a.py": "# @verifies REQ-2\n"})
        order, text = self.back("tests/a.py")
        self.assertEqual(order, [(1, "REQ-2"), (2, "REQ-1")])
        self.assertIn("    line 1: `# @verifies REQ-2`\n", text)
        self.assertIn("        line 2: `@depends-on REQ-1`\n", text)

    def test_a_requirement_reached_twice_is_opened_once(self):
        self.make({"requirements/REQ-2.md": "@depends-on REQ-1\n", "requirements/REQ-3.md": "@depends-on REQ-1\n",
                   "tests/a.py": "# @verifies REQ-2, REQ-3\n"})
        order, text = self.back("tests/a.py")
        self.assertEqual(order, [(1, "REQ-2"), (2, "REQ-1"), (1, "REQ-3"), (2, "REQ-1")])
        self.assertEqual(text.count("(shown above)"), 1)
        self.assertIn("Requirements found going back: 3.", text)

    def test_a_circle_ends(self):
        self.make({"requirements/REQ-1.md": "@depends-on REQ-2\n", "requirements/REQ-2.md": "@depends-on REQ-1\n",
                   "tests/a.py": "# @verifies REQ-1\n"})
        order, text = self.back("tests/a.py")
        self.assertEqual(order, [(1, "REQ-1"), (2, "REQ-2"), (3, "REQ-1")])

    def test_a_name_that_leads_nowhere_stops_there(self):
        self.make({"tests/a.py": "# @verifies REQ-8\n"})
        order, text = self.back("tests/a.py")
        self.assertIn("Requirements found going back: 0. Names that lead nowhere: 1.", text)

    def test_from_a_requirement(self):
        self.make({"requirements/REQ-2.md": "@depends-on REQ-1\n"})
        self.assertEqual(self.back("requirements/REQ-2.md")[0], [(1, "REQ-1")])

    def test_from_a_file_with_no_mark(self):
        self.make({"docs/a.md": "x\n"})
        order, text = self.back("docs/a.md")
        self.assertEqual(order, [])
        self.assertIn("no @describes mark", text)

    def test_starts_that_are_refused(self):
        self.make({"docs/a.md": b"\xff", "README.md": "x\n"})
        for start in ("docs/none.md", "README.md", "changes/CHG-1.yaml", "docs/a.md", "docs", "../repo/docs/a.md"):
            self.refused("back", "--repo", self.repo, "--from", start)


# ------------------------------------------------------------------ the tool started as a program

class AsAProgram(Case):
    """The other tests call the tool inside the test's own process. These start it the way a person does."""

    TOOL = os.path.join(os.path.dirname(HERE), "impact.py")

    def start(self, *argv):
        return subprocess.run([sys.executable, "-B", self.TOOL] + list(argv), capture_output=True, text=True)

    def test_a_trace_ends_with_exit_code_0_and_nothing_on_the_error_stream(self):
        self.make({"src/a.py": "# @implements REQ-1\n"})
        done = self.start("trace", "--repo", self.repo, "--change", "CHG-1")
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertEqual(piles(done.stdout)["identifier"], ["requirements/REQ-1.md", "src/a.py"])

    def test_a_refusal_is_exit_code_1_and_one_line_with_no_python_error(self):
        self.make({})
        for argv in (["trace", "--repo", self.repo, "--change", "CHG-7"], ["--help"], [],
                     ["back", "--repo", self.repo, "--from", "nowhere.py"]):
            done = self.start(*argv)
            self.assertEqual((done.returncode, done.stderr), (1, ""), argv)
            self.assertTrue(done.stdout.startswith("REFUSED: ") and done.stdout.count("\n") == 1, done.stdout)

    def test_a_reader_that_stops_reading_gets_no_python_error(self):
        self.make({"src/f%d.py" % n: "# @implements REQ-1\n" for n in range(300)})
        child = subprocess.Popen([sys.executable, "-B", self.TOOL, "marks", "--repo", self.repo],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        child.stdout.close()
        errors = child.stderr.read().decode("utf-8", "replace")
        child.stderr.close()
        self.assertEqual((child.wait(), errors), (1, ""))


if __name__ == "__main__":
    unittest.main()
