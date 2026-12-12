#!/usr/bin/env python3
"""Record the example check of the Given/When/Then quest.

    python3 -B record_evidence.py          writes logs/example-check.txt
    python3 -B record_evidence.py --dry    prints it and writes nothing

Everything happens on copies in a temporary folder, which is removed at the end. Nothing is contacted. No time of
day is recorded. The story is context/examples/story-with-examples.md: 4 made-up rules of a made-up library and
7 examples.

Each numbered check says where its answer comes from:
  [by hand]         counted by reading the story without the tool, shown to the participant and agreed before
                    the tool was run on this story: the numbers of rules and examples, which example belongs
                    to which rule, the kinds, the Given, When, Then and And lines, the tables and their rows,
                    that no vague word is there, and that the result is PASS. They are written in this script
                    as numbers and names. This is the THIRD by-hand count. The first, for an earlier story of
                    9 examples, was agreed before the tool was written. Readers then found faults in the
                    story twice; each time it was changed and counted again before the tool was run on the
                    changed story. So the tool existed when this count was made, though it had not been run
                    on this story. The tool's sentences were never predicted: a check finds its numbers
                    in lines the tool words in its own way.
  [by hand, later]  worked out without running the tool on the case, by the assistant who wrote the tool, and
                    not shown to the participant first. Weaker than [by hand]. The nine broken copies are of
                    this kind: which criterion, and which rule, example or line, each problem must name was
                    written down first; the key words a check looks for are the tool's own.
  [second way]      worked out again by this script from its own reading of the copied story, with its own few
                    lines. It uses none of the tool's code. The list of vague words it uses is read from
                    context/examples/example-rules.md, not from the tool.
  [inputs file]     read from the story or the rules file. Such a check tests the inputs, not the tool.
  [the folder]      read from the temporary folder after the runs, by this script
  [second sum]      a checksum (a fingerprint of a file's bytes) taken by another program, /usr/bin/shasum
  [tool's words]    what the tool printed, compared with something else (named in the check)
  [another run]     a further run of the tool
  [this log]        read from the text of the log itself
  [this script]     a guard on this script: that it did to a copy what it says it did
  [kept files]      checksums, taken by this script, of the tool, the story and the rules file where they are
                    kept. A guard on this script, not a test of the tool.

If a check cannot be made at all, that is recorded as a FAILED line.

Written by an AI assistant (Claude) at the participant's direction.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PARTICIPANT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
TOOL = os.path.join(PARTICIPANT, "skills", "ba-gwt-examples", "examples.py")
STORY = os.path.join(PARTICIPANT, "context", "examples", "story-with-examples.md")
RULES = os.path.join(PARTICIPANT, "context", "examples", "example-rules.md")
LOGS = os.path.join(HERE, "..", "logs")

# ---- [by hand]: agreed before the tool was run on this story.
BY_HAND_RULES = [1, 2, 3, 4]
BY_HAND_EXAMPLES = {1: ["1.1", "1.2"], 2: ["2.1", "2.2"], 3: ["3.1", "3.2"], 4: ["4.1"]}
BY_HAND_KINDS = {"failure": 2, "boundary": 4, "value": 1}
BY_HAND_LINES = {"Given": 7, "When": 7, "Then": 7, "And": 3}
BY_HAND_TABLES = [("3.2", 2, 2), ("4.1", 2, 2)]
BY_HAND_DAYS = [("22 March", "allowed"), ("23 March", "refused")]
BY_HAND_ROWS = [("10.00", "allowed"), ("10.01", "refused")]
BY_HAND_STEPS, BY_HAND_CELLS, BY_HAND_CASES, WORDS = 24, 8, 9, 48


def first(text, old, new):
    if old not in text:
        raise ValueError("the story does not hold: " + old)
    return text.replace(old, new, 1)


def broken_copies(story):
    """[by hand, later] name, what is done, the copy, criterion, who or where the problem must name, key words."""
    return [
        ("A", "Example 4.1 is taken out", story[:story.index("### Example 4.1")], 2, "rule 4", ["no example"]),
        ("B", "Example 2.1 is renamed 'Example 5.1 (for rule 5)'",
         first(story, "### Example 2.1 (for rule 2)", "### Example 5.1 (for rule 5)"), 2, "Example 5.1",
         ["rule 5", "not there"]),
        ("C", "in Example 1.2, 'borrow 2 more books' becomes 'borrow a few more books'",
         first(story, "When the member asks to borrow 2 more books", "When the member asks to borrow a few more books"),
         3, "Example 1.2", ["line 45", "vague word", '"a few"']),
        ("D", "in Example 2.2, a line 'And a letter is sent' is added after Then",
         first(story, "Then the return is 1 day late", "Then the return is 1 day late\nAnd a letter is sent"), 6,
         "Example 2.2", ["line 67", "'And' after Then"]),
        ("E", "in Example 2.1, '1 March' becomes 'in spring' and '22 March' becomes 'in summer'",
         first(first(story, "Given a book was borrowed on 1 March", "Given a book was borrowed in spring"),
               "When the member returns it on 22 March", "When the member returns it in summer"), 3, "Example 2.1",
         ["no concrete value"]),
        ("F", "in Example 4.1, the cell '10.00' is emptied", first(story, "| 10.00 | allowed |", "|  | allowed |"), 3,
         "Example 4.1", ["line 109", "empty cell"]),
        ("G", "rule 3 is given the number 5", first(story, "\n3. A loan may be renewed once", "\n5. A loan may be renewed once"),
         1, "line 14", ["rule numbered 5 where 3 was expected"]),
        ("H", "every Shows line is given the kind 'value'",
         story.replace("Shows: boundary.", "Shows: value.").replace("Shows: failure.", "Shows: value."), 4,
         "the examples", ["none shows a boundary or a failure"]),
        ("I", "three steps with vague words are put into the Rules section, outside any example",
         first(story, "\n1. A member may have", "\nGiven some books\nWhen a few pass\nThen tbd\n1. A member may have"), 7,
         "line 13", ["a step stands outside an example"]),
    ]


# ---- four of the five examples that were removed from the story. These four are kept word for word in the
# rules file. The fifth, about a reserved book, is only described there, so it cannot be put back here.
REMOVED = [
    ("2.3", 2, "Given a member borrows a book\nWhen 21 days pass\nThen the loan ends\n"),
    ("3.3", 3, "Given a loan has been renewed 1 time\nWhen the member asks to renew it\nThen the renewal is refused\n"),
    ("1.3", 1, "Given a member has 5 books on loan\nWhen the member asks to borrow 1 more book\nThen the loan is refused\n"),
    ("1.4", 1, "Given a member has 7 books on loan\nWhen the member asks to borrow 1 more book\nThen the loan is refused\n"),
]


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class Log:
    def __init__(self, title):
        self.lines = [title, ""]
        self.number = self.failed = self.weak = 0

    def say(self, text=""):
        self.lines.append(text)

    def check(self, tag, sentence, ok, note=""):
        self.number += 1
        self.failed += not ok
        self.weak += tag in ("inputs file", "this log", "this script", "kept files")
        self.lines.append("  %2d. %s [%s] %s%s" % (self.number, "ok     " if ok else "FAILED ", tag, sentence,
                                                    (" (" + note + ")") if note and not ok else ""))

    def text(self):
        return "\n".join(self.lines)


class Scene:
    """A temporary folder with a read-only copy of the tool and a folder of stories to check."""

    def __init__(self):
        self.top = os.path.realpath(tempfile.mkdtemp(prefix="gtq-examples-"))
        self.tool = os.path.join(self.top, "tool", "examples.py")
        self.work = os.path.join(self.top, "work")
        os.makedirs(os.path.dirname(self.tool))
        os.makedirs(self.work)
        shutil.copyfile(TOOL, self.tool)
        os.chmod(self.tool, 0o444)
        os.chmod(os.path.dirname(self.tool), 0o555)

    def put(self, name, text):
        with open(os.path.join(self.work, name), "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def run(self, log, command, name, show=True):
        done = subprocess.run([sys.executable, "-B", self.tool, command, "--story", name], capture_output=True,
                              text=True, cwd=self.work, timeout=120)
        out = done.stdout.replace(self.top, "(the copy)")
        if show is not None:
            log.say("    $ python3 -B examples.py %s --story %s" % (command, name))
            shown = out.rstrip("\n").split("\n") if show is True else [l for l in out.split("\n") if show(l)]
            for line in shown:
                log.say("    | " + line)
            log.say("    exit code %d%s" % (done.returncode, "" if not done.stderr else ", and something on the error channel"))
        return done.returncode, out, done.stderr

    def state(self):
        found = {}
        for top, _, files in os.walk(self.top):
            for name in files:
                path = os.path.join(top, name)
                found[os.path.relpath(path, self.top)] = sha(path)
        return found

    def close(self):
        for top, _, _ in os.walk(self.top):
            os.chmod(top, 0o755)
        shutil.rmtree(self.top, ignore_errors=True)


# ---- [second way]: this script's own reading of a story. None of the tool's code.
def own_reading(text):
    lines = text.split("\n")
    rules_at, examples_at = lines.index("## Rules"), lines.index("## Examples")
    rules = [int(m.group(1)) for m in (re.match(r"^([0-9]+)\. \S", l) for l in lines[rules_at:examples_at]) if m]
    heads = [(m.group(1), int(m.group(2))) for m in
             (re.match(r"^### Example ([0-9]+\.[0-9]+) \(for rule ([0-9]+)\)$", l) for l in lines[examples_at:]) if m]
    steps, cells, kinds, inside, in_table = [], [], [], False, False
    for line in lines[examples_at:]:
        first_of_table, in_table = line.startswith("|") and not in_table, line.startswith("|")
        if line.startswith("```"):
            inside = not inside
        elif inside:
            steps.append(line)
        elif in_table and not first_of_table and not set(line) <= set("|-: "):  # not the names, not the dashes
            cells.extend(cell.strip() for cell in line.strip().strip("|").split("|"))
        elif line.startswith("Shows: "):
            kinds.append(line[len("Shows: "):].split(".")[0])
    return rules, heads, steps, cells, kinds


def own_vague_list():
    text = read(RULES)
    start = text.index("The list:\n\n```\n") + len("The list:\n\n```\n")
    return [word.strip() for word in text[start:text.index("```", start)].replace("\n", " ").split(",")]


def own_vague_hits(pieces, words):
    hits = []
    for piece in pieces:
        flat = " " + " ".join(re.sub(r"<[^>]*>", " ", piece.lower()).replace('"', " ").replace(",", " ")
                              .replace(".", " ").replace(";", " ").replace("(", " ").replace(")", " ").split()) + " "
        hits.extend((word, piece) for word in words if " " + word + " " in flat)
    return hits


def line_of(out, start):
    found = [line for line in out.split("\n") if line.startswith(start)]
    return found[0] if len(found) == 1 else None


def record(scene, log):
    story = read(STORY)
    scene.put("story-with-examples.md", story)
    scene.put("example-rules.md", read(RULES))
    before = scene.state()
    words = own_vague_list()

    log.check("inputs file", "the story has one line '## Rules' and one line '## Examples', rules first, and the "
              "rules file gives a list of 48 vague words, none twice",
              story.count("\n## Rules\n") == 1 and story.count("\n## Examples\n") == 1
              and story.index("## Rules") < story.index("## Examples") and len(words) == WORDS and len(set(words)) == WORDS)
    log.check("this script", "the by-hand answer written in this script holds 7 examples for 4 rules, its kinds add "
              "up to 7 and its lines to 24", sum(len(v) for v in BY_HAND_EXAMPLES.values()) == 7
              and list(BY_HAND_EXAMPLES) == BY_HAND_RULES and sum(BY_HAND_KINDS.values()) == 7
              and sum(BY_HAND_LINES.values()) == BY_HAND_STEPS)

    log.say("")
    log.say("STEP 1. The check of the story as it is handed in. What the tool printed, in full:")
    code, out, err = scene.run(log, "check", "story-with-examples.md")
    codes = [(code, err)]
    log.check("by hand", "the tool says RESULT: PASS and Problems: 0, and prints no PROBLEM line",
              "\nRESULT: PASS\n" in out and "\nProblems: 0\n" in out and "PROBLEM" not in out)
    log.check("by hand", "4 rules, numbered 1, 2, 3, 4 (criterion 1)", "\nRules: 4, numbered 1, 2, 3, 4\n" in out)
    per_rule = all("\n  rule %d: %d example%s: %s\n" % (rule, len(ids), "" if len(ids) == 1 else "s", ", ".join(ids)) in out
                   for rule, ids in BY_HAND_EXAMPLES.items())
    log.check("by hand", "7 examples; rule 1 has 1.1 and 1.2, rule 2 has 2.1 and 2.2, rule 3 has 3.1 and 3.2, rule 4 "
              "has 4.1: every rule has an example (criterion 2)", "\nExamples: 7\n" in out and per_rule)
    log.check("by hand", "no example is linked to no rule: every example names a rule that is there (criterion 2)",
              "\n  linked to no rule: 0\n" in out)
    log.check("by hand", "the kinds are 2 failure, 4 boundary and 1 value, and no example is without a kind, so at "
              "least one shows a boundary or a failure (criterion 4), and each has a Shows line",
              "\nKinds: 2 failure, 4 boundary, 1 value, 0 with no kind\n" in out)
    log.check("by hand", "7 Given, 7 When and 7 Then lines for 7 examples, and 3 And lines (criterion 6)",
              all("\n%s lines: %d\n" % pair in out for pair in BY_HAND_LINES.items()))
    log.check("by hand", "two tables, in Examples 3.2 and 4.1, each with 2 columns and 2 cases",
              "\nTables: 2\n" + "".join("  Example %s: %d columns, %d cases\n" % table for table in BY_HAND_TABLES) in out)
    log.check("by hand", "no vague word was found (criterion 3)", "\nVague words: 0 found. " in out)

    rules, heads, steps, cells, kinds = own_reading(story)
    log.check("second way", "this script's own reading finds the same: rules 1 to 4; 7 example headings; each rule "
              "is named by at least one heading and each heading names a rule that is there",
              rules == BY_HAND_RULES and len(heads) == 7 and {rule for _, rule in heads} == set(rules)
              and all(name.split(".")[0] == str(rule) for name, rule in heads))
    log.check("second way", "its own count of the kinds on the Shows lines is 2 failure, 4 boundary, 1 value",
              {kind: kinds.count(kind) for kind in BY_HAND_KINDS} == BY_HAND_KINDS and len(kinds) == 7)
    own = {word: len([s for s in steps if s.startswith(word + " ")]) for word in BY_HAND_LINES}
    log.check("second way", "its own count of the lines in the blocks of steps is 7 Given, 7 When, 7 Then and 3 And: "
              "24 steps, and every And line follows a Given or another And",
              own == BY_HAND_LINES and len(steps) == BY_HAND_STEPS
              and all(steps[at - 1].startswith(("Given ", "And ")) for at, s in enumerate(steps) if s.startswith("And ")))
    data_cells = cells
    blocks = blocks_of(story)
    plain_blocks = [block for block in blocks if "<" not in "".join(block)]
    log.check("second way", "its own search of those 24 steps and of the 8 cells of the two tables for the 48 words of "
              "the rules file finds none; each of the 5 blocks of steps without a name in angle brackets holds a "
              "digit, and so does each of the 4 rows of the tables",
              own_vague_hits(steps + data_cells, words) == [] and len(data_cells) == BY_HAND_CELLS
              and len(blocks) == 7 and len(plain_blocks) == 5
              and all(any(ch.isdigit() for ch in "".join(block)) for block in plain_blocks)
              and all(any(ch.isdigit() for ch in data_cells[at] + data_cells[at + 1]) for at in (0, 2, 4, 6)))
    log.check("tool's words", "the tool says it searched 24 steps and 8 table cells for 48 listed words: the numbers "
              "this script counted, and the length of the list in the rules file",
              "\nVague words: 0 found. 24 steps and 8 table cells were searched for the 48 listed words.\n" in out)
    said = line_of(out, "sha256 of the file: ")
    other = subprocess.run(["/usr/bin/shasum", "-a", "256", os.path.join(scene.work, "story-with-examples.md")],
                           capture_output=True, text=True).stdout.split(" ")[0]
    log.check("second sum", "the fingerprint the tool printed is the checksum the program shasum gives for the story "
              "that was checked, and for the story where it is kept",
              said is not None and len(other) == 64 and said.endswith(other) and other == sha(STORY))

    log.say("")
    log.say("STEP 2. The tables of Examples 3.2 and 4.1 written out, one case for each row. Only their lines are shown:")
    reached = []

    def from_the_table(line):
        if line.startswith("Example 3.2"):
            reached.append(line)
        return bool(reached) and bool(line) and not line.startswith("Problems")

    code, cases, err = scene.run(log, "cases", "story-with-examples.md", show=from_the_table)
    wanted = [piece for fine, outcome in BY_HAND_ROWS for piece in
              ("fine = %s, outcome = %s\n" % (fine, outcome), "Given a member owes %s in fines\n" % fine,
               "Then the loan is %s\n" % outcome)]
    wanted += [piece for day, outcome in BY_HAND_DAYS for piece in
               ("day = %s, outcome = %s\n" % (day, outcome), "When the member asks to renew it on %s\n" % day,
                "Then the renewal is %s\n" % outcome)]
    log.check("by hand", "the rows read: 22 March allowed and 23 March refused; 10.00 allowed and 10.01 refused; each "
              "filled into the steps", code == 0 and not err and all(piece in cases for piece in wanted)
              and cases.count("And the member has 0 books on loan\n") == 2)
    log.check("by hand", "9 cases from 7 examples: 5 examples of one case and two of two",
              "\nCases of story-with-examples.md: %d, from 7 examples.\n" % BY_HAND_CASES in cases)

    log.say("")
    log.say("STEP 3. Nine copies of the story, each broken in one way on purpose. A check that can only say PASS shows")
    log.say("nothing. Only the PROBLEM lines, the count and the result are shown.")
    made = set()
    for name, what, broken, criterion, who, keys in broken_copies(story):
        scene.put("broken-%s.md" % name, broken)
        made.add("work/broken-%s.md" % name)
        log.say("  Copy %s: %s." % (name, what))
        code, got, err = scene.run(log, "check", "broken-%s.md" % name,
                                   show=lambda l: l.startswith(("PROBLEM", "Problems:", "RESULT:")))
        codes.append((code, err))
        named = [l for l in got.split("\n") if l.startswith("PROBLEM (criterion %d): %s: " % (criterion, who))
                 and all(key in l for key in keys)]
        log.check("by hand, later", "copy %s: RESULT: FAIL, and a problem of criterion %d that names %s and says: %s"
                  % (name, criterion, who, "; ".join(keys)),
                  broken != story and "\nRESULT: FAIL\n" in got and len(named) == 1)
    log.check("by hand, later", "the exit codes: 0 for the story and 2 for each of the nine broken copies, with nothing "
              "on the error channel", codes == [(0, "")] + [(2, "")] * 9)
    log.say("  Some copies show more problems than the one that was written down first: B the gap that renaming 2.1")
    log.say("  leaves in rule 2's numbers, F that the emptied row holds no value, G that rule 5 has no example and that")
    log.say("  3.1 and 3.2 name a rule 3 that is gone, I the other two pasted steps. All are true of the copy.")
    log.say("  Copy I is the quest's own scenario in small: scenarios among the rules. The vague words in them are")
    log.say("  not searched, because they stand in no example; the copy fails for where the steps stand.")

    log.say("")
    log.say("STEP 4. What the check cannot do. Five examples were removed from the story. Four of them are kept word for")
    log.say("word in the rules file; those four are put back, each with a Shows line, as Examples 2.3, 3.3, 1.3 and 1.4.")
    rules_text = read(RULES)
    log.check("inputs file", "these four removed examples are in the rules file, word for word, as worked cases",
              all(steps_ in rules_text for _, _, steps_ in REMOVED))
    back = story + "".join("\n### Example %s (for rule %d)\n\nShows: failure. Words that say the rule again.\n\n```\n%s```\n"
                           % item for item in REMOVED)
    scene.put("removed-put-back.md", back)
    code, got, err = scene.run(log, "check", "removed-put-back.md",
                               show=lambda l: l.startswith(("Examples:", "  rule ", "PROBLEM", "Problems:", "RESULT:")))
    log.check("by hand, later", "the check PASSES all four: each has one When, one Then and a number. That two only "
              "repeat their rule, and that two show nothing a kept example does not, is seen by a reader only "
              "(criterion 5)", code == 0 and "\nRESULT: PASS\n" in got and "\nExamples: 11\n" in got
              and "\n  rule 1: 4 examples: 1.1, 1.2, 1.3, 1.4\n" in got)
    scene.put("no-shows.md", first(back, "Shows: failure. Words that say the rule again.\n\n", ""))
    code, got, err = scene.run(log, "check", "no-shows.md", show=lambda l: l.startswith(("PROBLEM", "Problems:", "RESULT:")))
    log.check("by hand, later", "without its Shows line the first of them fails the check: the line has to be "
              "written by somebody. That is all the check asks of criterion 5",
              code == 2 and "\nPROBLEM (criterion 5): Example 2.3: has no 'Shows:' line\n" in got
              and "\nProblems: 1\n" in got)

    log.say("")
    log.say("STEP 5. Files the tool will not check.")
    code, got, err = scene.run(log, "check", "example-rules.md")
    log.check("by hand, later", "the rules file, which holds the removed examples, is refused in one line with exit "
              "code 1: it is not a story, so its examples are never counted",
              code == 1 and not err and got.startswith("REFUSED: ") and got.count("\n") == 1)
    code, got, err = scene.run(log, "check", "not-there.md")
    log.check("by hand, later", "a file that is not there is refused in one line with exit code 1",
              code == 1 and not err and got == "REFUSED: there is no file not-there.md. Nothing was written.\n")

    log.say("")
    log.say("STEP 6. The same check again, and what the runs left behind.")
    code, again, err = scene.run(log, "check", "story-with-examples.md", show=None)
    log.check("another run", "a second check of the story prints exactly what the first did", again == out and code == 0)
    after = scene.state()
    made |= {"work/removed-put-back.md", "work/no-shows.md"}
    log.check("the folder", "the runs wrote nothing in the temporary folder: it holds the tool, the story, the rules "
              "file and the 11 copies this script made, and the first three have the checksums they had before the "
              "first run. Other folders were not looked at",
              set(after) == set(before) | made and all(after[name] == before[name] for name in before)
              and len(before) == 3 and len(made) == 11)
    return out


def blocks_of(text):
    blocks, current = [], None
    for line in text.split("\n"):
        if line.startswith("```"):
            if current is None:
                current = []
            else:
                blocks.append(current)
                current = None
        elif current is not None:
            current.append(line)
    return blocks


NOT_SHOWN = [
    "What this does not show:",
    "- Anything about a real library or a real system. The story is invented. Nothing was run but the check.",
    "- That a rule is in plain words, or that a business reader finds the rules without reading the examples",
    "  (criteria 1 and 7). The check sees that the rules are numbered and stand in their own section, before the",
    "  examples. Whether they read well is for a reader.",
    "- That no example only repeats its rule (criterion 5). Step 4 shows the check passing two that do. Two",
    "  readers found such examples in an earlier form of this story after the check had passed it.",
    "- That a Shows line is true, or that a Then line holds one outcome and not two joined by 'and' (criterion 6).",
    "- That no vague word is there. The 48 listed words are not there. A vague word nobody listed would pass.",
    "- That the examples are right: that 1 March plus 21 days is 22 March is arithmetic the check does not do.",
    "- That [second way] is independent of the tool's author. The same assistant wrote the tool and this script.",
    "  The script shares no code with the tool, and that is all.",
    "- That [by hand] was agreed before the tool was run on this story. That is the participant's word; no file",
    "  shows it. The tool had been written by then, and had been run on an earlier form of the story.",
    "- That the same output comes on another machine or another version of Python. The runs here were on one.",
]


def kept_sums():
    return sha(TOOL), sha(STORY), sha(RULES)


def main(argv):
    if argv not in ([], ["--dry"]):
        print("REFUSED: the only option is --dry")
        return 1
    kept_before = kept_sums()
    scene = Scene()
    log = Log("EXAMPLE CHECK: every rule of the story has an example, every example names a rule that is there, and "
              "no example holds a listed vague word")
    log.say("examples.py sha256 %s" % kept_before[0])
    log.say("story-with-examples.md sha256 %s" % kept_before[1])
    log.say("example-rules.md sha256 %s" % kept_before[2])
    log.say('In this log "by hand" means "without the tool". A checksum (sha256) is a fingerprint of a file\'s bytes:')
    log.say("two files with the same one are, for every practical purpose, the same bytes. Nothing had to be blacked")
    log.say("out: the story is made up, and the files are shown by name, without the folder they are in.")
    log.say("")
    try:
        try:
            record(scene, log)
        except Exception as error:  # a check that could not be made is a failed check, and is recorded
            log.check("this script", "every check could be made", False,
                      "stopped by %s: %s" % (type(error).__name__, str(error).replace(scene.top, "(the copy)")))
        log.say("")
        log.say("AFTERWARDS.")
        log.check("kept files", "the tool, the story and the rules file, where they are kept, have the checksums they "
                  "had when this script started: the script worked on copies", kept_sums() == kept_before)
        text = log.text()
        log.check("this log", "nothing above names a home folder or a temporary folder, and nothing was blacked out: "
                  "the words this script would put in place of the temporary folder's name are not there",
                  scene.top not in text and not any(part in text for part in ("/Users/", "/home/", "/var/", "/tmp"))
                  and "(the copy)" not in text.replace('"(the copy)"', ""))
    finally:
        scene.close()
    log.say("")
    log.say("%d checks, %d failed. %d of the %d test only the inputs, this log or this script, not the tool." % (
        log.number, log.failed, log.weak, log.number))
    text = log.text() + "\n\n" + "\n".join(NOT_SHOWN) + "\n"
    if argv:
        print(text)
    else:
        with open(os.path.join(LOGS, "example-check.txt"), "w", encoding="utf-8") as f:
            f.write(text)
        print("example-check.txt: %d checks, %d failed" % (log.number, log.failed))
    return 1 if log.failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
