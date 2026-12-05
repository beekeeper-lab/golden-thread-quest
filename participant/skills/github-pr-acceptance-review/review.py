#!/usr/bin/env python3
"""Compares a pull request with the acceptance criteria of its issue, criterion by criterion, from a LOCAL COPY.

    review.py criteria --records RECORDS.json [--findings FINDINGS.json] [--out FILE] [--quote]
    review.py report   --records RECORDS.json --findings FINDINGS.json [--out FILE] [--log FILE] [--quote]

IT GIVES ADVICE TO A HUMAN REVIEWER. It approves nothing, posts nothing, comments on nothing and changes nothing. It
contacts nothing: this file imports no network code. It reads one records file, written earlier by `sync.py copy`,
and one findings file written by a reviewer. IT RUNS NOTHING OF THE PULL REQUEST: the changed lines are text to it.

WHO JUDGES. A program cannot tell what code does. A REVIEWER reads the change and writes, for each criterion, which
changed lines and which tests bear on it. This program holds that reviewer to the evidence:

  * every criterion of the issue must have exactly one finding. None can be skipped, and none can be added
  * every line cited must be a line this pull request really changes
  * a line cited as a test must be in a test file, and a line cited as the change must not be
  * a cited line cannot be blank, and the change cannot be cited by comments, imports or brackets alone
  * THE STATUS IS WORKED OUT BY THE RULE BELOW. The reviewer does not type it
  * findings may say which commit and which text of the issue they were written against ("head", "issue_text", both
    printed by `criteria`). If either is no longer what the local copy holds, the report is refused. If they do not
    say, the report says so in capitals

It cannot tell whether a cited line truly does what the criterion asks. It stops claims with nothing behind them. It
does not stop a claim that is wrong. THE RULE WORKS ON WHAT THE REVIEWER CITES AND SAYS: a reviewer who was misled,
by a comment in the code or by the pull request's author, cites as told, and the report carries it.

THE CRITERIA come from the issue's own text, and each cites the line it is on.
  * If the text has a heading "Acceptance criteria" (a # heading or a line in bold, with only those words, outside
    a code block), the list items under it are the criteria, in order, up to the next heading that is not deeper.
    EVERY LINE WITH WORDS UNDER THE HEADING MUST BE ACCOUNTED FOR: a list item, the rest of one (indented), or words
    before the first item. A paragraph or a heading inside the list, a code block, or an item written in a way this
    program does not read STOPS it: a criterion could be on that line, and none is left out quietly.
  * If it has no such heading, the findings file may name whole lines of the issue as criteria
    ("criteria_from_lines": [2]). Each must be a line of the issue that is not blank. The report says that the
    choice was the reviewer's, and which other lines of the issue were not treated as criteria.
  * If a short line holds the words "acceptance criteria" or "definition of done" and is not a heading this
    program reads, it stops: the issue seems to list its own criteria, and a findings file does not choose them.
  * A criterion can never be written in the reviewer's own words. With a list in the issue, no line can be added.
A tick in the issue's own box ("- [x]") is shown and is NOT evidence: anyone who can edit the issue can tick it.

THE FINDINGS FILE:

    {"format": "github-pr-review-findings/1", "repository": "shop", "issue": 12, "pull": 14,
     "findings": [{"criterion": 1,
                   "changes": [{"path": "shop/refunds.py", "lines": [5, 6, 7]}],
                   "tests": [{"path": "tests/test_refunds.py", "lines": [10, 11]}],
                   "missing": null, "cannot_settle": null,
                   "note": "why, in the reviewer's words", "suggested_test": null}]}

  `lines` are line numbers of lines the change ADDS, in the new file. `removed` are line numbers of lines it TAKES
  OUT, in the old file. `missing` says what the criterion asks for that the change leaves out. `cannot_settle` says
  why the change cannot settle the criterion, and what would. `note` is required. `suggested_test` is optional.

THE STATUS of a criterion is the first of these that applies:

    cannot tell     the reviewer gave `cannot_settle`
    not addressed   no changed line of code is cited
    partly          a changed line is cited, and no test line that checks something is, or the reviewer gave `missing`
    addressed       a changed line and a test line that checks something are cited, and nothing is given as missing

A TEST LINE THAT CHECKS SOMETHING is a line the pull request ADDS to a test file and that holds a word such as
assert, expect, should, raises or verify. A test line that only mentions the thing, and a test line that was taken
out, do not count. What the line asserts is not judged.

Three of the four statuses turn on what the reviewer WRITES (`cannot_settle`, `missing`) as much as on what is
cited. "Cannot tell" with no line cited is still "cannot tell": the reviewer said the change cannot settle it.

So "addressed" is never reached on a reviewer's word alone, and never without a test. A TEST CAN ONLY BE CITED IF
THE PULL REQUEST CHANGES IT: the copy holds changed lines only, so a test that was there already cannot be cited,
and a criterion it covers will read as "partly". That is strict on purpose, and the report says so.

A TEST FILE is one whose path has a folder named tests, test, spec or __tests__, or whose name is test_*.py,
*_test.py, *_test.go, *.test.js, *.spec.ts, tests.py, conftest.py and the like, or ends Test.java, Tests.java,
Test.cs or Tests.cs. The list is short and will be wrong for some projects, both ways. A findings file may add
patterns with "test_paths", and the report then says which patterns, and which files are tests only because of them.

THE REPORT NEVER APPROVES. It has no verdict on the pull request. A findings file whose words give one ("I approve",
"LGTM", "ready to merge", "should be merged") is refused: findings are evidence, not a decision. The check is a list
of phrases. It stops the plain ones. A verdict in other words would pass, and the report's own words say it is none.
A reviewer's words are one plain line: no markup, no link, no web address.

CHANGES THAT NO CRITERION CITES are listed at the end, by file and line number: the change may do more than the
issue asked. A file GitHub gave no lines for is listed as not read.

--quote writes the words of the issue and of the cited lines into the output, each inside a code span so that
nothing in them is drawn as a heading, a link or a picture. Without it the output holds line numbers and FILE NAMES
only. A file name is somebody's words too: it is letters, digits and . _ @ + - only, and can still spell something.
Use --quote for made-up or your own material, never for other people's.

THE SAME INPUTS means the same records file and the same findings file, byte for byte and under the same name: the
report gives the findings file's name and checksum.

THE SAME RECORDS AND FINDINGS GIVE THE SAME REPORT, byte for byte. No clock is read.

--out must end in .md and --log in .txt, and neither is written over a file this program did not write.

Exit codes: 0 written; 2 stopped, nothing written.
"""
import argparse
import fnmatch
import hashlib
import json
import os
import re
import sys
import unicodedata

FORMAT = "github-pr-review/1"
FINDINGS_FORMAT = "github-pr-review-findings/1"
STATUSES = ("addressed", "partly", "not addressed", "cannot tell")
REPO_NAME = re.compile(r"(?!\.\.?$)[A-Za-z0-9._-]{1,100}")
PATH = re.compile(r"[A-Za-z0-9_.@+-]+(?:/[A-Za-z0-9_.@+-]+){0,20}")
SHA = re.compile(r"[0-9a-f]{40}")
FILE_NAME = re.compile(r"[A-Za-z0-9._-]{1,80}")
TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
HEADING = re.compile(r"\s{0,3}(?:#{1,6}\s+.*|\*\*[^*]+\*\*:?|__[^_]+__:?)\s*")
ITEM = re.compile(r"\s?(?:[-*+]|[0-9]{1,9}[.)])\s+(?:\[([ xX])\]\s+)?(\S.*)")
LISTISH = re.compile(r"\s*(?:[-*+\u2022\u00b7\u2013\u2014]|[0-9]+[.)])(?:\s|\[)")          # a line that looks like a list item, however it is written
NEAR_TITLE = re.compile(r"(?i)acceptance\s+criteri|definition\s+of\s+done")
FENCE = re.compile(r"\s{0,3}(?:```|~~~)")
CHECKS = re.compile(r"(?i)assert|expect|should|raise|verify|t\.(?:error|fatal)")          # a line of a test that checks something, as far as a word can show
SAYS_NOTHING = re.compile(r"(?:#|//|/\*|\*/|<!--|--|\"\"\"|''').*|(?:import|from|using|package|require|include)\b.*|[\s{}()\[\];,]*|pass|else:?|end")
TEST_DIRS = ("tests", "test", "spec", "specs", "__tests__")
TEST_NAMES = ("tests.py", "conftest.py", "*_tests.py", "*_test.rs", "*_test.exs", "test_*.rb", "*Tests.java", "*Test.cs", "*Test.php", "*Spec.scala", "*.test.mjs", "*.spec.mjs", "*.feature", "test_*.py", "*_test.py", "*_test.go", "*_test.rb", "*_spec.rb", "*.test.js", "*.test.jsx", "*.test.ts", "*.test.tsx", "*.spec.js", "*.spec.jsx", "*.spec.ts", "*.spec.tsx", "*Test.java", "*Tests.cs", "*Test.kt")
VERDICT = re.compile(r"(?i)\b(?:lgtm|ship it|ready to merge|good to merge|safe to merge|merge[- ]ready|good to go|go ahead and merge|merge (?:it|this)|i approve|"
                     r"approve (?:this|it|the (?:pull request|pr|change))|(?:should|can|may|must) be merged|(?:has|have|gets?) my approval|looks (?:good|fine) to me|"
                     r"verdict|overall|all (?:the |five |[0-9]+ )?criteria (?:are |were )?met)|^\W*(?:approved?|accept(?:ed)?|pass(?:ed)?)\b")
# Words that give a verdict on the pull request. A criterion ABOUT an approval ("approved by a manager") is not one.
MAX_TEXT = 400
OWN_LOGS = ("REVIEWED from the local copy", "STOPPED: ")
HEADS = ("# Review of pull request", "# Acceptance criteria of issue")

LINES = []


class Stopped(Exception):
    """Nothing was written. The message is the reason."""


def say(text=""):
    LINES.append(text)


def a_count(value, least=0):
    return isinstance(value, int) and not isinstance(value, bool) and least <= value < 10 ** 9


def no_repeats(pairs):
    found = {}
    for key, value in pairs:
        if key in found:
            raise ValueError("a name is there twice")
        found[key] = value
    return found


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f, object_pairs_hook=no_repeats)


def file_sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def file_name(path):
    name = os.path.basename(path)
    if not FILE_NAME.fullmatch(name):
        raise Stopped("the name of a findings file is written into the report, so it must be plain: letters, digits, dots, hyphens and underscores, at most 80")
    return name


def load(path):
    """The records, checked field by field, so that nothing later meets a value it cannot handle."""
    def numbered(rows):
        return isinstance(rows, list) and all(isinstance(row, list) and len(row) == 2 and a_count(row[0], 1) and isinstance(row[1], str) and "\n" not in row[1] and "\r" not in row[1] for row in rows) and len(set(row[0] for row in rows)) == len(rows)

    def one(f):
        return (isinstance(f, dict) and isinstance(f["path"], str) and bool(PATH.fullmatch(f["path"])) and ".." not in f["path"].split("/") and isinstance(f["status"], str) and bool(re.fullmatch(r"[a-z]{1,20}", f["status"]))
                and isinstance(f["readable"], bool) and numbered(f["added"]) and numbered(f["removed"]) and (f["readable"] or not (f["added"] or f["removed"])))

    try:
        data = read_json(path)
        issue, pull = data["issue"], data["pull"]
        ok = (data["format"] == FORMAT and isinstance(data["repository"]["name"], str) and bool(REPO_NAME.fullmatch(data["repository"]["name"])) and isinstance(data["copied_at"], str)
              and bool(TIME.fullmatch(data["copied_at"])) and a_count(issue["number"], 1) and issue["state"] in ("open", "closed") and isinstance(issue["lines"], list)
              and all(isinstance(row, str) and "\n" not in row for row in issue["lines"]) and a_count(pull["number"], 1) and pull["number"] != issue["number"] and pull["state"] in ("open", "closed")
              and isinstance(pull["merged"], bool) and isinstance(pull["head"], str) and bool(SHA.fullmatch(pull["head"])) and isinstance(pull["mentions_issue"], bool)
              and all(a_count(pull[key]) for key in ("reviews", "approvals", "changes_requested")) and isinstance(data["files"], list) and all(one(f) for f in data["files"])
              and len(set(f["path"] for f in data["files"])) == len(data["files"]))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        ok = False
    if not ok:
        raise Stopped("the records file cannot be read as records of format %s: a field is missing or is not of the shape sync.py writes" % FORMAT)
    return data


def own_words(value, what, needed=False):
    """A reviewer's own words, as they go into the report: one plain line. None if not given."""
    if value is None and not needed:
        return None
    if not isinstance(value, str) or not value.strip() or value != value.strip() or len(value) > MAX_TEXT or "\n" in value or any(unicodedata.category(ch)[0] == "C" or unicodedata.category(ch) in ("Zl", "Zp") for ch in value) or re.search(r"[`|<>*#\[\]\\]|://", value):
        raise Stopped("%s must be one line of plain words, 1 to %d characters, with none of ` | < > * # [ ] \\ and no web address%s" % (what, MAX_TEXT, "" if needed else ", or null"))
    if VERDICT.search(value):
        raise Stopped("%s gives a verdict on the pull request (words such as \"I approve\", \"LGTM\", \"ready to merge\", \"verdict\", \"overall\" or \"all criteria met\"). Findings are evidence for a person who decides, not a decision. Take it out" % what)
    return value


def load_findings(path):
    try:
        data = read_json(path)
        ok = (isinstance(data, dict) and set(data) <= {"format", "repository", "issue", "pull", "findings", "criteria_from_lines", "test_paths", "reviewer", "head", "issue_text"} and data["format"] == FINDINGS_FORMAT
              and isinstance(data["repository"], str) and bool(REPO_NAME.fullmatch(data["repository"])) and a_count(data["issue"], 1) and a_count(data["pull"], 1)
              and isinstance(data["findings"], list) and all(isinstance(row, dict) for row in data["findings"])
              and isinstance(data.get("criteria_from_lines", []), list) and all(a_count(n, 1) for n in data.get("criteria_from_lines", []))
              and len(set(data.get("criteria_from_lines", []))) == len(data.get("criteria_from_lines", []))
              and (data.get("head") is None or (isinstance(data["head"], str) and bool(SHA.fullmatch(data["head"]))))
              and (data.get("issue_text") is None or (isinstance(data["issue_text"], str) and bool(re.fullmatch(r"[0-9a-f]{16}", data["issue_text"]))))
              and isinstance(data.get("test_paths", []), list) and all(isinstance(p, str) and re.fullmatch(r"[A-Za-z0-9_.*?/-]{1,80}", p) for p in data.get("test_paths", [])))
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        ok = False
    if not ok:
        raise Stopped("the findings file cannot be read as findings of format %s. It needs: repository (its name, without the owner), issue, pull, findings; and it may hold head, issue_text, criteria_from_lines, test_paths, reviewer" % FINDINGS_FORMAT)
    data["reviewer"] = own_words(data.get("reviewer"), "'reviewer'") or "not named"
    return data


# ---------------------------------------------------------------- the criteria


def is_title(line):
    """Whether a line is the heading "Acceptance criteria", however it is marked."""
    return bool(HEADING.fullmatch(line)) and re.sub(r"[\s#*_:]+", " ", line).strip().casefold() in ("acceptance criteria", "acceptance criterion")


def text_code(lines):
    """A short code for the issue's text as it is in the local copy. Findings give it to say which text they were written against."""
    return hashlib.sha256("\n".join(lines).encode("utf-8", "backslashreplace")).hexdigest()[:16]


def level_of(line):
    """How deep a heading is: 1 to 6 for # headings, 7 for a line in bold."""
    marks = re.match(r"\s{0,3}(#{1,6})\s", line)
    return len(marks.group(1)) if marks else 7


def criteria_of(lines, from_lines=()):
    """The criteria of an issue, each with the lines it is on. Returns (criteria, how they were found).

    Under the heading, every line that has words must be accounted for: a list item, the rest of one, or words before
    the first item. Anything else STOPS the program, because a criterion that is quietly left out is the worst mistake
    this program could make."""
    fenced, inside = set(), False
    for n, line in enumerate(lines, 1):
        if FENCE.match(line):
            inside = not inside
            fenced.add(n)
        elif inside:
            fenced.add(n)
    titles = [n for n, line in enumerate(lines, 1) if n not in fenced and is_title(line)]
    if len(titles) > 1:
        raise Stopped("the issue's text has %d headings \"Acceptance criteria\" (lines %s). This program does not choose between them" % (len(titles), ", ".join(str(n) for n in titles)))
    near = [n for n, line in enumerate(lines, 1) if n not in titles and len(line) <= 80 and NEAR_TITLE.search(line)]
    if not titles and near:
        raise Stopped("line %s of the issue's text looks like a heading for acceptance criteria, written in a way this program does not read (it reads a line that is only the words "
                      "\"Acceptance criteria\", as a # heading or in bold, outside a code block). It does not guess, and it does not let a findings file choose the criteria of an issue that seems to list its own"
                      % ", ".join(str(n) for n in near))
    found = []
    if titles:
        level, stray = level_of(lines[titles[0] - 1]), []
        for n in range(titles[0] + 1, len(lines) + 1):
            line = lines[n - 1]
            if not line.strip():
                continue
            item = ITEM.fullmatch(line) if n not in fenced else None
            if n not in fenced and HEADING.fullmatch(line) and not item:
                if level == 7 or level_of(line) <= level:
                    break                                   # the next section
                stray.append(n)                             # a heading INSIDE the section
            elif item:
                if re.fullmatch(r"\[[ xX]?\]", item.group(2).strip()):
                    raise Stopped("line %d of the issue's text is a list item under \"Acceptance criteria\" with a box and no words" % n)
                found.append({"lines": [n], "words": item.group(2).strip(), "ticked": None if item.group(1) is None else item.group(1) != " "})
            elif found and n not in fenced and line.startswith(("  ", "\t")):          # the rest of the item above, or an item nested in it
                found[-1]["lines"].append(n)
                found[-1]["words"] += " " + line.strip()
            elif found or n in fenced or LISTISH.match(line):
                stray.append(n)
        if stray:
            raise Stopped("under the heading \"Acceptance criteria\" (line %d), %s of the issue's text %s not a list item this program can read, nor the rest of one: a paragraph or a heading "
                          "inside the list, a code block, or an item written another way. A criterion could be on such a line, and this program does not leave one out quietly. Nothing is reported"
                          % (titles[0], spans(stray), "is" if len(stray) == 1 else "are"))
        if found and from_lines:
            raise Stopped("the issue has a list under \"Acceptance criteria\", so its criteria are that list, whole. The findings file names lines of its own (criteria_from_lines), and nothing can be added to the list")
        if not found:
            raise Stopped("the issue has a heading \"Acceptance criteria\" on line %d and no list under it. This program does not guess what was meant" % titles[0])
        how = "the list under the heading \"Acceptance criteria\" on line %d of the issue's text" % titles[0]
    else:
        for n in sorted(from_lines):
            if n > len(lines) or not lines[n - 1].strip():
                raise Stopped("the findings file names line %d of the issue as a criterion, and the issue's text has no words on that line" % n)
            found.append({"lines": [n], "words": lines[n - 1].strip(), "ticked": None})
        how = "whole lines of the issue's text that the findings file names. The issue has no heading \"Acceptance criteria\""
        if found:
            rest = [n for n, line in enumerate(lines, 1) if line.strip() and n not in from_lines]
            how += ". **That choice of lines is the reviewer's.** The issue's text has %s" % ("no other line with words" if not rest else "%d other line(s) with words (%s), which are NOT treated as criteria"
                                                                                           % (len(rest), spans(rest)))
    for number, row in enumerate(found, 1):
        row["number"] = number
    return found, how


def spans(numbers):
    """Line numbers as words: 5, 6, 7, 9 -> "lines 5-7, 9"."""
    numbers, parts = sorted(numbers), []
    for n in numbers:
        if parts and n == parts[-1][1] + 1:
            parts[-1][1] = n
        else:
            parts.append([n, n])
    return ("line " if len(numbers) == 1 else "lines ") + ", ".join("%d" % a if a == b else "%d-%d" % (a, b) for a, b in parts)


# ---------------------------------------------------------------- the review


class Review:
    """Everything worked out from one records file and one findings file. Nothing here reads a clock, a network or
    runs a line of the pull request."""

    def __init__(self, data, findings):
        self.data, self.given = data, findings
        if findings["repository"] != data["repository"]["name"] or findings["issue"] != data["issue"]["number"] or findings["pull"] != data["pull"]["number"]:
            raise Stopped("the findings file is for another repository, issue or pull request than the local copy")
        if findings.get("head") not in (None, data["pull"]["head"]):
            raise Stopped("THE FINDINGS WERE WRITTEN AGAINST ANOTHER COMMIT. They say commit %s, and the local copy holds the pull request at commit %s. The code changed since the reviewer read it, "
                          "so line numbers that were evidence may now be other lines. Read the change again and write the findings again" % (findings["head"][:10], data["pull"]["head"][:10]))
        if findings.get("issue_text") not in (None, text_code(data["issue"]["lines"])):
            raise Stopped("THE FINDINGS WERE WRITTEN AGAINST ANOTHER TEXT OF THE ISSUE. The issue's text in the local copy is not the one the reviewer read, so criterion 1 may no longer be the criterion "
                          "the reviewer called 1. Read the issue again and write the findings again")
        self.bound = findings.get("head") is not None and findings.get("issue_text") is not None
        self.criteria, self.how = criteria_of(data["issue"]["lines"], findings.get("criteria_from_lines", []))
        if not self.criteria:
            raise Stopped("NO ACCEPTANCE CRITERIA WERE FOUND. The issue's text has no heading \"Acceptance criteria\", and the findings file names no line of it as a criterion (criteria_from_lines). "
                          "With nothing to compare the change with, no report is written")
        self.files = {f["path"]: f for f in data["files"]}
        self.patterns = list(findings.get("test_paths", []))
        by_number = {}
        for row in findings["findings"]:
            number = row.get("criterion")
            if not a_count(number, 1) or number > len(self.criteria):
                raise Stopped("a finding is for criterion %s, and the issue has criteria 1 to %d" % (json.dumps(number)[:20], len(self.criteria)))
            if number in by_number:
                raise Stopped("criterion %d has two findings. Each criterion has exactly one" % number)
            by_number[number] = self.finding(number, row)
        skipped = [c["number"] for c in self.criteria if c["number"] not in by_number]
        if skipped:
            raise Stopped("NO FINDING FOR CRITERION %s. Every criterion of the issue gets a finding: a criterion that was not looked at cannot be left out of the report. "
                          "If the change does nothing about it, say so with no lines cited" % ", ".join(str(n) for n in skipped))
        self.findings = [by_number[c["number"]] for c in self.criteria]

    def is_test(self, path):
        parts = path.split("/")
        return (any(part.casefold() in TEST_DIRS for part in parts[:-1]) or any(fnmatch.fnmatchcase(parts[-1], pattern) for pattern in TEST_NAMES)
                or any(fnmatch.fnmatchcase(path, pattern) for pattern in self.patterns))

    def says_nothing(self, path, side, n):
        """Whether a changed line is a comment, an import or brackets alone, going by how it begins."""
        return bool(SAYS_NOTHING.fullmatch(dict(self.files[path][side])[n].strip()))

    def cited(self, number, rows, what, want_test):
        """One list of citations, checked against the pull request's changed lines: [(path, "added" or "removed", [numbers])]."""
        if not isinstance(rows, list) or not all(isinstance(row, dict) and set(row) <= {"path", "lines", "removed"} and isinstance(row.get("path"), str) for row in rows):
            raise Stopped("criterion %d: '%s' is a list of {\"path\": ..., \"lines\": [...]} or {\"path\": ..., \"removed\": [...]}" % (number, what))
        found, seen = [], set()
        for row in rows:
            path, held = row["path"], self.files.get(row["path"])
            if held is None:
                raise Stopped("criterion %d cites the file %s, and THIS PULL REQUEST DOES NOT CHANGE THAT FILE. Only a line the pull request changes can be cited" % (number, json.dumps(path)[:120]))
            if not held["readable"]:
                raise Stopped("criterion %d cites the file %s, and the local copy holds no lines for it (a binary file, one too large to show, or one whose lines did not arrive whole). Nothing in it can be cited" % (number, path))
            if self.is_test(path) != want_test:
                raise Stopped("criterion %d cites %s under '%s', and it is %s a test file. A test is cited under 'tests' and the change under 'changes': \"addressed\" needs one of each"
                              % (number, path, what, "" if self.is_test(path) else "NOT"))
            for side, key in (("added", "lines"), ("removed", "removed")):
                numbers = row.get(key)
                if numbers is None:
                    continue
                if not isinstance(numbers, list) or not numbers or not all(a_count(n, 1) for n in numbers) or len(set(numbers)) != len(numbers):
                    raise Stopped("criterion %d: the '%s' of %s is a list of line numbers, each once, and not empty" % (number, key, path))
                have = set(n for n, _ in held[side])
                wrong = sorted(n for n in numbers if n not in have)
                if wrong:
                    raise Stopped("criterion %d cites %s of %s as %s by this pull request, and %s NOT. A line the pull request does not change is not evidence of what it does. "
                                  "The lines it %s in that file: %s" % (number, spans(wrong), path, "added" if side == "added" else "taken out", "it is" if len(wrong) == 1 else "they are",
                                                                         "adds" if side == "added" else "takes out", spans(have)[5:].strip() if have else "none"))
                texts = dict(held[side])
                blank = [n for n in numbers if not texts[n].strip()]
                if blank:
                    raise Stopped("criterion %d cites %s of %s, and %s. A blank line is evidence of nothing" % (number, spans(blank), path, "it is blank" if len(blank) == 1 else "they are blank"))
                if (path, side) in seen:
                    raise Stopped("criterion %d cites %s twice under '%s'. Give its lines once" % (number, path, what))
                seen.add((path, side))
                found.append((path, side, sorted(numbers)))
            if row.get("lines") is None and row.get("removed") is None:
                raise Stopped("criterion %d cites %s and gives no line of it" % (number, path))
        return sorted(found)

    def finding(self, number, row):
        if not set(row) <= {"criterion", "changes", "tests", "missing", "cannot_settle", "note", "suggested_test"}:
            raise Stopped("criterion %d: a finding holds criterion, changes, tests, missing, cannot_settle, note, suggested_test. It cannot hold a status: the status is worked out" % number)
        changes = self.cited(number, row.get("changes", []), "changes", False)
        tests = self.cited(number, row.get("tests", []), "tests", True)
        if changes and not any(not self.says_nothing(path, side, n) for path, side, numbers in changes for n in numbers):
            raise Stopped("criterion %d cites, as the change, only lines that are a comment, an import or brackets alone. A comment is somebody's words about the code, not what the code does. "
                          "Cite a line that does something, or cite none" % number)
        made = {"number": number, "changes": changes, "tests": tests, "missing": own_words(row.get("missing"), "criterion %d: 'missing'" % number),
                "cannot_settle": own_words(row.get("cannot_settle"), "criterion %d: 'cannot_settle'" % number), "note": own_words(row.get("note"), "criterion %d: 'note'" % number, needed=True),
                "suggested_test": own_words(row.get("suggested_test"), "criterion %d: 'suggested_test'" % number)}
        made["test_added"] = any(side == "added" for _, side, _ in tests)
        made["checks"] = any(side == "added" and CHECKS.search(dict(self.files[path]["added"])[n]) for path, side, numbers in tests for n in numbers)
        made["plain"] = sum(1 for path, side, numbers in changes + tests for n in numbers if self.says_nothing(path, side, n))
        made["status"], made["why"] = self.status(made)
        return made

    @staticmethod
    def status(f):
        """The first rule that applies. The reviewer gives evidence. This gives the status."""
        if f["cannot_settle"]:
            return "cannot tell", "the reviewer says the change cannot settle this criterion, and says what would%s" % (
                "" if f["changes"] or f["tests"] else ". No changed line is cited for it either")
        if not f["changes"]:
            return "not addressed", "no changed line of code is cited for it%s" % (
                ". (A test is cited with no changed code. If the code was there before this pull request, this copy cannot show it: it holds changed lines only)" if f["tests"] else "")
        gaps = []
        if not f["tests"]:
            gaps.append("no test that this pull request changes is cited for it")
        elif not f["test_added"]:
            gaps.append("the only test lines cited are lines the pull request TAKES OUT, and a test that was removed checks nothing")
        elif not f["checks"]:
            gaps.append("the test lines cited hold no check (no line with a word such as assert, expect or raises), so they show that a test touches this and not that it tests it")
        if f["missing"]:
            gaps.append("the reviewer names something the change leaves out")
        if gaps == ["the reviewer names something the change leaves out"]:
            return "partly", "a changed line and a test line that checks something are cited, and the reviewer names something the change leaves out"
        if gaps:
            return "partly", "a changed line is cited, and " + ", and ".join(gaps)
        return "addressed", "a changed line and a test line that checks something are both cited, and nothing is given as missing"

    def shared(self):
        """Changed lines cited for more than one criterion: [(path, side, line number, [criteria])]."""
        users = {}
        for f in self.findings:
            for path, side, numbers in f["changes"] + f["tests"]:
                for n in numbers:
                    users.setdefault((path, side, n), []).append(f["number"])
        return sorted((path, side, n, who) for (path, side, n), who in users.items() if len(who) > 1)

    def made_tests(self):
        """Files of the pull request that count as tests only because the findings file says so."""
        mine, self.patterns = self.patterns, []
        try:
            return sorted(path for path in self.files if not self.is_test(path) and any(fnmatch.fnmatchcase(path, pattern) for pattern in mine))
        finally:
            self.patterns = mine

    def uncited(self):
        """The lines the pull request adds or takes out that no finding cites, by file: [(path, added numbers, removed numbers, is a test)]."""
        used = {}
        for f in self.findings:
            for path, side, numbers in f["changes"] + f["tests"]:
                used.setdefault((path, side), set()).update(numbers)
        left = []
        for path in sorted(self.files):
            held = self.files[path]
            added = [n for n, _ in held["added"] if n not in used.get((path, "added"), set())]
            removed = [n for n, _ in held["removed"] if n not in used.get((path, "removed"), set())]
            if added or removed or not held["readable"]:
                left.append((path, added, removed, self.is_test(path)))
        return left

    def counts(self):
        return [(status, sum(1 for f in self.findings if f["status"] == status)) for status in STATUSES]


def cite_words(found):
    return "; ".join("`%s` %s%s" % (path, spans(numbers), " (taken out)" if side == "removed" else "") for path, side, numbers in found) or "none"


def in_code(text):
    """Somebody else's words, as they go into a Markdown file: inside a code span, so that nothing in them is drawn as a heading, a link, a picture or bold."""
    return "`%s`" % text.replace("`", "'")


def write_criteria(data, criteria, how, quote):
    out = []
    w = out.append
    w("# Acceptance criteria of issue #%d, repository `[owner]/%s`" % (data["issue"]["number"], data["repository"]["name"]))
    w("")
    w("Written by `participant/skills/github-pr-acceptance-review/review.py criteria` from a local copy of the issue. Do not edit it: run it again.")
    w("")
    w("- The issue was copied at `%s`. Its text has %d lines, %d of them not blank. Its state was %s."
      % (data["copied_at"], len(data["issue"]["lines"]), len([row for row in data["issue"]["lines"] if row.strip()]), data["issue"]["state"]))
    w("- Where the criteria come from: %s." % how)
    w("- Each criterion cites the line of the issue's text it is on. None is in anyone's own words, and none was added." if criteria else "- **No criterion was found.**")
    w("- %s" % ("The words of each are quoted, because this copy was made with `--quote`." if quote else "**No words of the issue are written here**, only line numbers. Open the issue to read them, or run this with `--quote` for material that is yours or made up."))
    w("- Findings written against this copy say so with `\"head\": \"%s\"` and `\"issue_text\": \"%s\"`. A report is refused if either no longer matches." % (data["pull"]["head"], text_code(data["issue"]["lines"])))
    w("")
    w("| # | Where in issue #%d | The issue's own box |%s" % (data["issue"]["number"], " The criterion, in the issue's words |" if quote else ""))
    w("|---|---|---|%s" % ("---|" if quote else ""))
    for c in criteria:
        box = "no box" if c["ticked"] is None else "ticked" if c["ticked"] else "not ticked"
        w("| %d | %s of the issue's text | %s |%s" % (c["number"], spans(c["lines"]), box, " %s |" % in_code(c["words"]).replace("|", "\\|") if quote else ""))
    if any(c["ticked"] for c in criteria):
        w("")
        w("A ticked box is somebody's tick in the issue. It is shown, and it is not evidence that the criterion is met: anyone who can edit the issue can tick it.")
    return "\n".join(out) + "\n"


def write_report(r, findings_name, findings_sha, quote):
    data, out = r.data, []
    w = out.append
    issue, pull = data["issue"], data["pull"]
    w("# Review of pull request #%d against the acceptance criteria of issue #%d, repository `[owner]/%s`" % (pull["number"], issue["number"], data["repository"]["name"]))
    w("")
    w("Written by `participant/skills/github-pr-acceptance-review/review.py report` from a local records file and a findings file. Do not edit it: run it again.")
    w("")
    w("**This is advice for a human reviewer. It is not a review on GitHub and it gives no verdict.** Nothing here was posted, commented, labelled or changed, and GitHub was not contacted to write this. "
      "No line of the pull request was run: the changed lines were read as text.")
    w("")
    w("- The local copy was taken at `%s`. The pull request was %s%s, at commit `%s`." % (data["copied_at"], pull["state"], ", merged" if pull["merged"] else ", not merged", pull["head"]))
    w("- Its title or text contains \"#%d\": %s." % (issue["number"], "yes. That is the number being written there, not proof that the pull request is for the issue" if pull["mentions_issue"] else "**NO**. Nothing in the pull request ties it to this issue. It is compared with it because the reviewer asked"))
    w("- Review events on it when it was copied: %d, of which approving: %d, asking for changes: %d. These count every review ever left, also one that a later review by the same person replaced, "
      "one that was dismissed, and one of an earlier commit. **An approval is not evidence that a criterion is met.** It is a person's decision, and this report is not one."
      % (pull["reviews"], pull["approvals"], pull["changes_requested"]))
    w("- Criteria: %d, from %s." % (len(r.criteria), r.how))
    w("- Findings file: `%s`, sha256 `%s`. Reviewer: %s. **The findings are a reviewer's judgement.** This program checked that every criterion has one, and that every line cited is a line this pull request changes. "
      "It cannot check that a cited line does what the criterion asks." % (findings_name, findings_sha[:16], r.given["reviewer"]))
    w("- %s" % ("The findings say which commit and which text of the issue they were written against, and both are the ones in the local copy." if r.bound else
                "**THE FINDINGS DO NOT SAY WHICH COMMIT AND WHICH TEXT OF THE ISSUE THEY WERE WRITTEN AGAINST** (`head`, `issue_text`). If either changed since the reviewer read them, this report cannot know."))
    if r.patterns:
        made = r.made_tests()
        w("- **The findings file adds its own patterns for what counts as a test file:** %s. Files of this pull request that count as tests ONLY because of them: %s."
          % (", ".join("`%s`" % p for p in r.patterns), ", ".join("`%s`" % p for p in made) if made else "none"))
    w("- **The status is worked out by a rule, and the rule works on what the reviewer cites and says.** The first that applies: *cannot tell*, the reviewer says the change cannot settle it; "
      "*not addressed*, no changed line of code is cited; *partly*, a changed line is cited and no test line that checks something is, or the reviewer names something left out; "
      "*addressed*, a changed line and a checking test line are both cited and nothing is named as left out. **\"Addressed\" means that, and no more.** It does not mean the code is right or that a test passes.")
    w("- Only a test that this pull request changes can be cited: the copy holds changed lines only. A criterion covered by a test that was there already reads as *partly* here.")
    w("- %s" % ("The words of the issue and of the cited lines are quoted, because this report was made with `--quote`." if quote else
                "**No words of the issue or of the code are written here**, only file names and line numbers."))
    w("")
    w("## Summary")
    w("")
    w("%s." % ", ".join("**%d %s**" % (n, status) for status, n in r.counts()))
    w("")
    w("| # | Where in issue #%d | Status | Changed lines cited | Tests cited |" % issue["number"])
    w("|---|---|---|---|---|")
    for c, f in zip(r.criteria, r.findings):
        w("| %d | %s | **%s** | %s | %s |" % (c["number"], spans(c["lines"]), f["status"], cite_words(f["changes"]), cite_words(f["tests"])))
    open_ones = [f["number"] for f in r.findings if f["status"] != "addressed"]
    w("")
    if open_ones:
        w("**Criteria with a gap, nothing cited, or that the change cannot settle: %s.** A reviewer who approves this pull request approves it with those open. "
          "The others have a changed line and a checking test cited, which is what the findings say, and is not proof." % ", ".join(str(n) for n in open_ones))
    else:
        w("Every criterion has a changed line and a checking test line cited for it. That is what the findings say, and is not proof. Whether to accept the pull request is a person's decision, and it is not made here.")
    both = r.shared()
    if both:
        w("")
        w("**Lines cited for more than one criterion:** %s. One line can serve two criteria. It can also be one line stretched to cover two."
          % "; ".join("`%s` line %d%s (criteria %s)" % (path, n, " (taken out)" if side == "removed" else "", ", ".join(str(c) for c in who)) for path, side, n, who in both))
    for c, f in zip(r.criteria, r.findings):
        w("")
        w("## Criterion %d: %s" % (c["number"], f["status"]))
        w("")
        w("- From: issue #%d, %s of its text.%s" % (issue["number"], spans(c["lines"]), " In the issue's words: %s" % in_code(c["words"]) if quote else ""))
        if c["ticked"] is not None:
            w("- The issue's own box for it is %s." % ("TICKED. That is somebody's tick, and it is not evidence" if c["ticked"] else "not ticked"))
        w("- Status: **%s**, because %s." % (f["status"], f["why"]))
        w("- Changed lines cited: %s." % cite_words(f["changes"]))
        if quote:
            for path, side, numbers in f["changes"]:
                texts = dict(r.files[path]["added" if side == "added" else "removed"])
                for n in numbers:
                    w("    - `%s` %s%d: `%s`" % (path, "-" if side == "removed" else "", n, texts[n].replace("`", "'")))
        w("- Tests cited: %s." % cite_words(f["tests"]))
        if quote:
            for path, side, numbers in f["tests"]:
                texts = dict(r.files[path]["added" if side == "added" else "removed"])
                for n in numbers:
                    w("    - `%s` %s%d: `%s`" % (path, "-" if side == "removed" else "", n, texts[n].replace("`", "'")))
        if f["plain"]:
            w("- Of the lines cited, %d %s a comment, an import or brackets alone, going by how the line begins. Such a line shows nothing by itself." % (f["plain"], "is" if f["plain"] == 1 else "are"))
        if f["missing"]:
            w("- What the change leaves out, in the reviewer's words: %s" % f["missing"])
        if f["cannot_settle"]:
            w("- Why the change cannot settle it, and what would, in the reviewer's words: %s" % f["cannot_settle"])
        w("- The reviewer's reason: %s" % f["note"])
        if f["suggested_test"]:
            w("- A test that would close the gap, suggested by the reviewer: %s" % f["suggested_test"])
        elif f["status"] != "addressed":
            w("- No test is suggested for this gap.")
    w("")
    w("## Changes that no criterion cites")
    w("")
    left = r.uncited()
    if not left:
        w("None. Every line the pull request adds or takes out is cited by a finding.")
    else:
        w("Lines the pull request adds or takes out that no finding cites. The change may do more than the issue asked, or these may be the plain parts around what was cited. A reviewer looks.")
        w("")
        for path, added, removed, test in left:
            held = r.files[path]
            if not held["readable"]:
                w("- `%s` (%s): **NOT READ.** GitHub gave no lines for it, or lines that are not the whole change: a binary file, one too large to show, a file only renamed, or a file whose name is not written down here. Nothing is known here about what it changes." % (path, held["status"]))
                continue
            parts = (["adds %s" % spans(added)] if added else []) + (["takes out %s of the old file" % spans(removed)] if removed else [])
            w("- `%s` (%s%s): %s. Cited by a finding: %d of the %d lines it adds." % (path, held["status"], ", a test file" if test else "", " and ".join(parts), len(held["added"]) - len(added), len(held["added"])))
    w("")
    w("## What this report cannot tell")
    w("")
    w("- Whether a cited line does what the criterion asks. A reviewer said so, and the program checked only that the line is part of the change, is not blank, and is not a comment alone.")
    w("- Whether the reviewer was misled. The change and the issue are other people's text. A reviewer who believed a comment in the code would cite as told, and this report would carry it.")
    w("- Whether a cited test checks the right thing. It holds a word such as assert. What it asserts was not judged.")
    w("- Whether the tests pass. Nothing was run. A test cited here is a test that was written, not a test that was seen to pass.")
    w("- Anything about a test that was already there and that this pull request does not change.")
    w("- What a criterion means where the issue's words leave room. The criteria are the issue's lines, as written.")
    w("- Anything that changed on GitHub after the copy was taken: a new commit, a new review.")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- files and commands


def same_file(a, b):
    """Whether two paths name one file, also when one is spelled with other capitals or another form of an accent."""
    try:
        if os.path.samefile(a, b):
            return True
    except OSError:
        pass
    a, b = (unicodedata.normalize("NFC", os.path.realpath(p)).casefold() for p in (a, b))
    return a == b


def check_places(out, log):
    """--out is a .md file that is new or was written by this program. --log is a .txt file that is new or is one of this
    program's logs. So neither can write over a records file, a findings file, a program or anything else that was there."""
    for path, ending, heads, what in ((out, ".md", HEADS, "--out"), (log, ".txt", OWN_LOGS, "--log")):
        if not path:
            continue
        if not path.endswith(ending):
            raise Stopped("%s names a file whose name must end in %s" % (what, ending))
        if os.path.lexists(path):
            try:
                with open(path, encoding="utf-8") as f:
                    ok = f.read(80).startswith(heads)
            except (OSError, ValueError):
                ok = False
            if not ok:
                raise Stopped("%s names a file that is there already and was not written by this program. It is not written over" % what)


def write_text(path, text):
    try:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    except OSError as err:
        raise Stopped("a file could not be written where it was asked for (%s)" % type(err).__name__)


def guard(args):
    inputs = [p for p in (args.records, getattr(args, "findings", None)) if p]
    outputs = [p for p in (args.out, getattr(args, "log", None)) if p]
    if any(same_file(o, i) for o in outputs for i in inputs) or (len(outputs) == 2 and same_file(*outputs)):
        if hasattr(args, "log"):
            args.log = None
        raise Stopped("--out or --log names a file this run reads, or the two name one file. The records and the findings are never written over")
    check_places(args.out, getattr(args, "log", None))


def cmd_criteria(args):
    guard(args)
    data = load(args.records)
    given = load_findings(args.findings).get("criteria_from_lines", []) if args.findings else []
    criteria, how = criteria_of(data["issue"]["lines"], given)
    if not criteria:
        raise Stopped("NO ACCEPTANCE CRITERIA WERE FOUND. The issue's text has no heading \"Acceptance criteria\", and no findings file names a line of it as a criterion (criteria_from_lines)")
    text = write_criteria(data, criteria, how, args.quote)
    if args.out:
        write_text(args.out, text)
    else:
        sys.stdout.write(text)
    return 0


def cmd_report(args):
    guard(args)
    data, findings = load(args.records), load_findings(args.findings)
    review = Review(data, findings)
    text = write_report(review, file_name(args.findings), file_sha(args.findings), args.quote)
    if args.out:
        write_text(args.out, text)
    say("REVIEWED from the local copy. %s GitHub was not contacted, and nothing of the pull request was run."
        % ("Nothing was changed anywhere but the report file." if args.out else "No report file was asked for (--out), so nothing was written."))
    say("Pull request #%d against the %d criteria of issue #%d: %s." % (data["pull"]["number"], len(review.criteria), data["issue"]["number"], ", ".join("%d %s" % (n, status) for status, n in review.counts())))
    for c, f in zip(review.criteria, review.findings):
        say("  %d. %-14s issue %-12s changes: %s | tests: %s" % (c["number"], f["status"], spans(c["lines"]), cite_words(f["changes"]).replace("`", ""), cite_words(f["tests"]).replace("`", "")))
    left = review.uncited()
    say("Files with changed lines that no criterion cites: %d%s." % (len(left), " (%s)" % ", ".join(path for path, _, _, _ in left) if left else ""))
    say("Review events on the pull request when it was copied: %d, approving: %d. THIS REPORT IS NOT A REVIEW AND GIVES NO VERDICT." % (data["pull"]["reviews"], data["pull"]["approvals"]))
    say("sha256 of the report:        %s" % hashlib.sha256(text.encode("utf-8")).hexdigest())
    say("sha256 of the records file:  %s" % file_sha(args.records))
    say("sha256 of the findings file: %s" % file_sha(args.findings))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Compare a pull request with its issue's acceptance criteria, from a local copy. Advice only.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("criteria", "report"):
        sub = commands.add_parser(name)
        sub.add_argument("--records", required=True)
        sub.add_argument("--findings", required=name == "report", help="the reviewer's findings file")
        sub.add_argument("--out", help="write the result here")
        sub.add_argument("--quote", action="store_true", help="write the words of the issue and of the cited lines. For made-up or your own material only")
        if name == "report":
            sub.add_argument("--log", help="save the output here")
    args = parser.parse_args(argv)
    del LINES[:]
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")          # a terminal that cannot show a character shows its code, and does not stop the program
    try:
        code = cmd_criteria(args) if args.command == "criteria" else cmd_report(args)
    except Stopped as reason:
        del LINES[:]
        say("STOPPED: %s." % reason)
        say("Nothing was written.")
        code = 2
    if LINES:
        print("\n".join(LINES))
    log = getattr(args, "log", None)
    if log:
        try:
            check_places(None, log)
            write_text(log, "\n".join(LINES) + "\n")
        except Stopped:
            print("\nTHE OUTPUT ABOVE COULD NOT BE SAVED where --log said. What it says stands.")
    return code


if __name__ == "__main__":
    sys.exit(main())
