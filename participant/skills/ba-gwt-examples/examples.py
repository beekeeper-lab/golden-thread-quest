#!/usr/bin/env python3
"""Check the Given/When/Then examples of a story against the story's numbered rules.

The tool only reads. It writes no file, contacts nothing and reads no clock.

    python3 -B examples.py list  --story STORY.md
    python3 -B examples.py cases --story STORY.md
    python3 -B examples.py check --story STORY.md

Exit code 0: the check found no problem. 2: it found problems. 1: REFUSED, the tool could not do its work.
"""
import argparse
import hashlib
import os
import re
import stat
import sys
import unicodedata

MAX_BYTES = 200_000
MAX_SHOWN = 160      # characters of a story line shown in a problem
MAX_PROBLEMS = 200   # problems printed; the count is always the full count
KINDS = ("value", "boundary", "failure")

# The same list is written in context/examples/example-rules.md. A test holds the two together.
VAGUE = (
    "some", "a few", "few", "several", "many", "a lot", "lots", "a couple", "various", "numerous", "multiple",
    "a number of", "enough", "plenty", "too many", "too much", "recently", "soon", "eventually", "a while",
    "about", "around", "approximately", "roughly", "nearly", "almost", "etc", "and so on", "large", "small",
    "valid", "invalid", "appropriate", "reasonable", "normal", "normally", "usual", "usually", "typical",
    "typically", "placeholder", "tbd", "tbc", "todo", "n", "x", "xx", "xxx",
)

NUM = r"[1-9][0-9]{0,3}"
RULE = re.compile(r"^(" + NUM + r")\. (\S.*)$")
RULE_LIKE = re.compile(r"^\s*[0-9]+\s*[.)]")
HEAD = re.compile(r"^### Example (" + NUM + r")\.(" + NUM + r") \(for rule (" + NUM + r")\)$")
SHOWS = re.compile(r"^Shows: ([A-Za-z]+)\. (\S.*)$")
STEP = re.compile(r"^(Given|And|When|Then) (\S.*)$")
NAME = re.compile(r"<([a-z][a-z0-9_ -]*)>")
COLUMN = re.compile(r"^[a-z][a-z0-9_ -]*$")
DASHES = re.compile(r"^:?-+:?$")
VALUE = re.compile(r'[0-9]|"[^"]*[^\W_][^"]*"')
COMMENT = re.compile(r"<!--|-->")
LETTER = re.compile(r"[^\W0-9_]")
VAGUE_RE = re.compile(
    r"(?<![^\W_])(?:"
    + "|".join(r"\s+".join(re.escape(part) for part in word.split()) for word in sorted(VAGUE, key=len, reverse=True))
    + r")(?![^\W_])",
    re.IGNORECASE,
)


class Refused(Exception):
    pass


USAGE = "write: examples.py list --story STORY.md (or cases, or check), with --story once and nothing else"


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Refused("the arguments are not ones the tool has; " + USAGE)


class Once(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            parser.error("twice")
        setattr(namespace, self.dest, values)


def plain(text):
    """Text that is safe to show: one line, nothing that moves the cursor."""
    return "".join(ch if ch == "\t" or (ch.isprintable() and ch not in "\u2028\u2029") else "?" for ch in text)


def shown(text):
    """A line of the story as it is shown in a problem: safe, and cut off if it is long."""
    text = plain(text)
    if len(text) > MAX_SHOWN:
        return text[:MAX_SHOWN] + f" ... ({len(text) - MAX_SHOWN} more characters)"
    return text


def fold(text):
    """Letters in their plain form, without characters that have no width: full-width letters, soft hyphens."""
    return "".join(ch for ch in unicodedata.normalize("NFKC", text) if unicodedata.category(ch) != "Cf")


def vague_in(text, names=True):
    """The listed vague words in a piece of text, each once, in the order they first stand.

    In a step, names in angle brackets are left out. In a table cell nothing is left out."""
    bare = fold(NAME.sub(" ", text) if names else text)
    found = []
    for match in VAGUE_RE.finditer(bare):
        word = " ".join(match.group(0).lower().split())
        if word not in found:
            found.append(word)
    return found


def has_value(text, names=True):
    return VALUE.search(NAME.sub(" ", text) if names else text) is not None


def read_story(path):
    if not path:
        raise Refused("--story is empty")
    name = os.path.basename(path.rstrip("/")) or "the story"
    if plain(name) != name:
        raise Refused("the name of the story file holds a character that cannot be shown")
    name = shown(name)
    try:
        info = os.lstat(path)
    except OSError:
        raise Refused(f"there is no file {name}")
    if stat.S_ISLNK(info.st_mode):
        raise Refused(f"{name} is a link, not a file")
    if not stat.S_ISREG(info.st_mode):
        raise Refused(f"{name} is not a file")
    if info.st_size > MAX_BYTES:
        raise Refused(f"{name} is larger than {MAX_BYTES} bytes")
    try:
        with open(path, "rb") as handle:
            data = handle.read(MAX_BYTES + 1)
    except OSError:
        raise Refused(f"{name} could not be read")
    if len(data) > MAX_BYTES:
        raise Refused(f"{name} is larger than {MAX_BYTES} bytes")
    if b"\x00" in data:
        raise Refused(f"{name} is not a text file")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise Refused(f"{name} is not a text file in UTF-8")
    if text.startswith("\ufeff"):
        text = text[1:]
    if any(ch in text for ch in "\u2028\u2029\x85\x0b\x0c"):  # a line break the eye sees and split() does not
        raise Refused(f"{name} holds a line break that is not a new line")
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    return name, hashlib.sha256(data).hexdigest(), lines


class Story:
    def __init__(self):
        self.rules = []          # (number, text, line)
        self.examples = []       # dicts, in the order of the file
        self.problems = []       # (line, criterion, where, message)
        self.prose = 0           # lines outside the rules and the examples that are not read
        self.rules_prose = 0     # lines of the Rules section that are not rules
        self.vague = 0           # listed vague words found

    def problem(self, line, criterion, where, message):
        self.problems.append((line, criterion, where, message))


def new_example(line, heading, match):
    return {
        "line": line, "heading": heading, "ok": match is not None,
        "rule": int(match.group(1)) if match else None,
        "index": int(match.group(2)) if match else None,
        "for": int(match.group(3)) if match else None,
        "id": f"{match.group(1)}.{match.group(2)}" if match else None,
        "shows": [], "blocks": [], "table": [], "unread": [],
        "kind": None, "shows_text": "", "steps": [], "names": [], "columns": [], "rows": [], "seen": set(), "linked": False,
    }


def label(example):
    return f"Example {example['id']}" if example["ok"] else f"the heading on line {example['line']}"


def parse(lines):
    """Read the lines into rules and examples. Everything the tool does not read is counted or is a problem."""
    story = Story()
    section_lines = {"## Rules": [], "## Examples": []}
    in_fence = False
    for number, raw in enumerate(lines, 1):
        text = raw.rstrip()
        if text.startswith("```"):
            in_fence = not in_fence
        elif not in_fence and text in section_lines:
            section_lines[text].append(number)
    for heading, found in section_lines.items():
        if len(found) != 1:
            raise Refused(f"the story must have exactly one line '{heading}'; it has {len(found)}")
    if section_lines["## Rules"][0] > section_lines["## Examples"][0]:
        raise Refused("the line '## Rules' must come before the line '## Examples'")

    section = "head"
    current = None
    block = None
    for number, raw in enumerate(lines, 1):
        text = raw.rstrip()
        if text.startswith("```"):
            if text != "```":
                story.problem(number, 6, f"line {number}", "a line that opens or closes a block must be three "
                              f"backticks and nothing else: {shown(text)}")
            if block is not None:
                block = None
                continue
            block = {"line": number, "lines": []}
            if current is not None:
                current["blocks"].append(block)
            else:
                story.problem(number, 7, f"line {number}", "a block of steps stands outside an example")
            continue
        if block is not None:
            block["lines"].append((number, text))
            continue
        if COMMENT.search(text):
            story.problem(number, 7, f"line {number}", "an HTML comment: what it hides on the page is still read "
                          f"by the check: {shown(text)}")
        if text.startswith("## "):
            section = {"## Rules": "rules", "## Examples": "examples"}.get(text, "other")
            current = None
            continue
        if text.startswith("### "):
            current = None
            if section != "examples":
                story.problem(number, 7, f"line {number}",
                              f"a heading of the third level stands outside the Examples section: {shown(text)}")
                continue
            match = HEAD.match(text)
            current = new_example(number, text, match)
            story.examples.append(current)
            if match is None:
                story.problem(number, 2, f"line {number}",
                              f"heading not read as an example; write '### Example 1.2 (for rule 1)': {shown(text)}")
            continue
        if current is not None:
            if not text:
                continue
            if COMMENT.search(text):
                pass
            elif text.startswith("Shows:"):
                current["shows"].append((number, text))
            elif text.startswith("|"):
                current["table"].append((number, text))
            else:
                current["unread"].append((number, text))
            continue
        if STEP.match(text.lstrip()):
            story.problem(number, 7, f"line {number}", f"a step stands outside an example: {shown(text)}")
            continue
        if text.lstrip().startswith("|"):
            story.problem(number, 7, f"line {number}", f"a table line stands outside an example: {shown(text)}")
            continue
        if section == "rules":
            match = RULE.match(text)
            if match:
                story.rules.append((int(match.group(1)), match.group(2), number))
            elif RULE_LIKE.match(text):
                story.problem(number, 1, f"line {number}",
                              f"looks like a rule but is not written '1. text': {shown(text)}")
            elif text:
                story.rules_prose += 1
            continue
        if RULE_LIKE.match(text):
            story.problem(number, 7, f"line {number}",
                          f"a numbered line stands outside the Rules section: {shown(text)}")
        elif text:
            story.prose += 1
    if block is not None:
        story.problem(block["line"], 6, f"line {block['line']}", "a block of steps is opened and never closed")
    return story


def check_steps(story, example):
    where = label(example)
    blocks = example["blocks"]
    if not blocks:
        story.problem(example["line"], 6, where, "has no block of steps")
        return
    if len(blocks) > 1:
        story.problem(blocks[1]["line"], 6, where, f"has {len(blocks)} blocks of steps; exactly 1 is needed")
    last = None
    for number, text in blocks[0]["lines"]:
        if not text.strip():
            continue
        match = STEP.match(text)
        if match is None:
            story.problem(number, 6, where, f"line {number} is not read as a step "
                          f"(a step starts with Given, And, When or Then and a space): {shown(text)}")
            continue
        word, rest = match.group(1), match.group(2)
        example["steps"].append((word, rest, number))
        if word == "And":
            if last is None:
                story.problem(number, 6, where, f"line {number}: 'And' with no step before it")
            elif last != "Given":
                story.problem(number, 6, where, f"line {number}: 'And' after {last}; "
                              f"two {'actions' if last == 'When' else 'outcomes'} are two examples")
        else:
            last = word
    words = [word for word, _, _ in example["steps"] if word != "And"]
    for word, hint in (("Given", " (use And for more)"), ("When", ""), ("Then", "")):
        count = words.count(word)
        if count != 1:
            story.problem(blocks[0]["line"], 6, where,
                          f"has {count} {word} lines; exactly 1 is needed{hint if count > 1 else ''}")
    if sorted(words) == ["Given", "Then", "When"] and words != ["Given", "When", "Then"]:
        story.problem(blocks[0]["line"], 6, where, "its steps are not in the order Given, When, Then")


def cells_of(text):
    text = text.strip()
    if len(text) < 2 or not text.startswith("|") or not text.endswith("|"):
        return None
    return [cell.strip() for cell in text[1:-1].split("|")]


def check_table(story, example):
    where = label(example)
    names = []
    for _, rest, _ in example["steps"]:
        for name in NAME.findall(rest):
            if name not in names:
                names.append(name)
    example["names"] = names
    table = example["table"]
    if not table:
        if names:
            story.problem(example["line"], 3, where,
                          "uses the name <" + ">, <".join(names) + "> and has no table of cases to fill it")
        return
    for (first, _), (second, _) in zip(table, table[1:]):
        if second != first + 1:
            story.problem(second, 6, where, f"line {second}: a second table; an example has at most 1")
            return
    rows = []
    for number, text in table:
        cells = cells_of(text)
        if cells is None:
            story.problem(number, 3, where, f"line {number}: a table line must start and end with a bar")
            return
        rows.append((number, cells))
    if len(rows) < 2 or not all(DASHES.match(cell) for cell in rows[1][1]) or len(rows[1][1]) != len(rows[0][1]):
        story.problem(rows[0][0], 3, where, "its table has no line of dashes under the column names")
        return
    columns = rows[0][1]
    example["columns"] = columns
    for place, column in enumerate(columns):
        if not COLUMN.match(column):
            story.problem(rows[0][0], 3, where, f"column name not usable (small letters first): '{plain(column)}'")
        elif columns.count(column) > 1 and columns.index(column) == place:
            story.problem(rows[0][0], 3, where, f"column '{column}' is there {columns.count(column)} times")
    for name in names:
        if name not in columns:
            story.problem(rows[0][0], 3, where, f"uses the name <{name}> and its table has no column '{name}'")
    for column in columns:
        if COLUMN.match(column) and column not in names:
            story.problem(rows[0][0], 3, where, f"its table has a column '{column}' that no step uses")
    cases = rows[2:]
    if len(cases) < 2:
        story.problem(rows[0][0], 3, where, f"its table has {len(cases)} "
                      f"{'case' if len(cases) == 1 else 'cases'}; a table is for 2 or more")
    for number, cells in cases:
        if len(cells) != len(columns):
            story.problem(number, 3, where, f"line {number}: {len(cells)} cells where the table has "
                          f"{len(columns)} columns")
            continue
        example["rows"].append((number, cells))
        for column, cell in zip(columns, cells):
            if not cell:
                story.problem(number, 3, where, f"line {number}: empty cell in column '{plain(column)}'")
            for word in vague_in(cell, names=False):
                story.vague += 1
                story.problem(number, 3, where, f"line {number}: vague word \"{word}\" in a cell: {shown(cell)}")
        if tuple(cells) in example["seen"]:
            story.problem(number, 3, where, f"line {number}: the same case a second time")
        example["seen"].add(tuple(cells))
        if not any(has_value(cell, names=False) for cell in cells):
            story.problem(number, 3, where, f"line {number}: this case holds no concrete value "
                          "(a number, or words in double quotes)")


def check_example(story, example):
    where = label(example)
    for number, text in example["unread"]:
        story.problem(number, 6, where, f"line {number} is not read by the check "
                      f"(not a Shows line, a step in a block or a table): {shown(text)}")
    shows = example["shows"]
    if not shows:
        story.problem(example["line"], 5, where, "has no 'Shows:' line")
    else:
        if len(shows) > 1:
            story.problem(shows[1][0], 5, where, f"has {len(shows)} 'Shows:' lines; exactly 1 is needed")
        number, text = shows[0]
        match = SHOWS.match(text)
        if match is None:
            story.problem(number, 5, where, "its Shows line is not written "
                          f"'Shows: boundary. What it makes clear.': {shown(text)}")
        elif not LETTER.search(match.group(2)):
            story.problem(number, 5, where, "its Shows line is not written "
                          f"'Shows: boundary. What it makes clear.': {shown(text)}")
        elif match.group(1) not in KINDS:
            story.problem(number, 5, where, f"its Shows line names the kind '{match.group(1)}'; "
                          "the kinds are value, boundary and failure")
        else:
            example["kind"], example["shows_text"] = match.group(1), match.group(2)
    check_steps(story, example)
    check_table(story, example)
    for word, rest, number in example["steps"]:
        for found in vague_in(rest):
            story.vague += 1
            story.problem(number, 3, where, f"line {number}: vague word \"{found}\": " + shown(f"{word} {rest}"))
    if example["steps"] and not example["table"]:
        if not any(has_value(rest) for _, rest, _ in example["steps"]):
            story.problem(example["line"], 3, where, "holds no concrete value "
                          "(a number, or words in double quotes)")


def check(story):
    """All the checks. Problems are added to story.problems; nothing is printed here."""
    if not story.rules:
        story.problem(0, 1, "the Rules section", "holds no rule written '1. text'")
    for place, (number, _, line) in enumerate(story.rules, 1):
        if number != place:
            story.problem(line, 1, f"line {line}", f"rule numbered {number} where {place} was expected")
    numbers = {number for number, _, _ in story.rules}
    seen = {}
    for example in story.examples:
        if example["ok"]:
            where = label(example)
            if example["id"] in seen:
                story.problem(example["line"], 2, where,
                              f"is there twice: on line {seen[example['id']]} and on line {example['line']}")
            else:
                seen[example["id"]] = example["line"]
            if example["rule"] != example["for"]:
                story.problem(example["line"], 2, where, f"says '(for rule {example['for']})' "
                              f"but its number starts with {example['rule']}")
            elif example["rule"] not in numbers:
                story.problem(example["line"], 2, where, f"names rule {example['rule']}, which is not there")
            else:
                example["linked"] = True
        check_example(story, example)
    for number, _, line in story.rules:
        mine = [example["index"] for example in story.examples if example["linked"] and example["rule"] == number]
        if not mine:
            story.problem(line, 2, f"rule {number}", "has no example")
        elif mine != list(range(1, len(mine) + 1)):
            story.problem(line, 2, f"rule {number}", "its examples are numbered "
                          + ", ".join(f"{number}.{index}" for index in mine)
                          + f"; expected {number}.1" + (f" to {number}.{len(mine)} in order" if len(mine) > 1 else ""))
    if story.examples and not any(example["kind"] in ("boundary", "failure") for example in story.examples):
        story.problem(0, 4, "the examples", "none shows a boundary or a failure")
    story.problems.sort(key=lambda problem: (problem[0], problem[1], problem[3]))


def cases_of(example):
    """The example written out: one list of steps for each case of its table, or one list if it has no table."""
    if not example["rows"]:
        return [(None, [f"{word} {rest}" for word, rest, _ in example["steps"]])]
    written = []
    for _, cells in example["rows"]:
        values = dict(zip(example["columns"], cells))
        written.append((cells, [f"{word} " + NAME.sub(lambda found: values.get(found.group(1), found.group(0)), rest)
                                for word, rest, _ in example["steps"]]))
    return written


def count(number, one, many=None):
    return f"{number} {one if number == 1 else (many or one + 's')}"


def say_problems(story, out):
    for line, criterion, where, message in story.problems[:MAX_PROBLEMS]:
        out.append(f"PROBLEM (criterion {criterion}): {where}: {message}")
    if len(story.problems) > MAX_PROBLEMS:
        out.append(f"... and {len(story.problems) - MAX_PROBLEMS} more problems that are not shown.")


def run_list(name, story, out):
    out.append(f"Rules of {name}: {len(story.rules)}")
    for number, text, line in story.rules:
        out.append(f"  {number}. {shown(text)}   [line {line}]")
    out.append(f"Examples: {len(story.examples)}")
    for example in story.examples:
        if not example["ok"]:
            out.append(f"  not read as an example   [line {example['line']}]: {plain(example['heading'])}")
            continue
        table = f", a table of {count(len(example['rows']), 'case')}" if example["table"] else ""
        out.append(f"  {example['id']}  for rule {example['for']}  {example['kind'] or 'no kind'}  "
                   f"{count(len(example['steps']), 'step')}{table}   [line {example['line']}]")
        if example["shows_text"]:
            out.append(f"       shows: {plain(example['shows_text'])}")
    out.append(f"Lines not read: {story.rules_prose} in the Rules section that are not rules, "
               f"{story.prose} outside the rules and the examples.")
    out.append(f"Problems: {len(story.problems)}" + (" (run check to see them)" if story.problems else ""))


def run_cases(name, story, out):
    total = 0
    for example in story.examples:
        if not example["ok"]:
            continue
        for cells, steps in cases_of(example):
            total += 1
            head = f"Example {example['id']}"
            if cells is not None:
                head += " with " + ", ".join(f"{column} = {shown(cell)}"
                                             for column, cell in zip(example["columns"], cells))
            out.append(head)
            for step in steps:
                out.append(f"  {plain(step)}")
    out.append(f"Cases of {name}: {total}, from {count(len([e for e in story.examples if e['ok']]), 'example')}.")
    out.append(f"Problems: {len(story.problems)}" + (" (run check to see them)" if story.problems else ""))


CRITERIA = (
    (1, "rules numbered 1, 2, 3 in order"),
    (2, "every rule has an example; every example names a rule that is there"),
    (3, "concrete values; no listed vague word; tables filled"),
    (4, "at least one example shows a boundary or a failure"),
    (5, "every example has a Shows line with one of the three kinds"),
    (6, "one Given, one When, one Then; And only after Given; nothing unread in an example"),
    (7, "no steps, tables or numbered lines outside their places"),
)


def run_check(name, digest, story, out):
    good = [example for example in story.examples if example["ok"]]
    out.append(f"Check of {name}")
    out.append(f"sha256 of the file: {digest}")
    out.append("")
    if story.rules:
        out.append(f"Rules: {len(story.rules)}, numbered " + ", ".join(str(number) for number, _, _ in story.rules))
    else:
        out.append("Rules: 0")
    out.append(f"Examples: {len(story.examples)}")
    for number, _, _ in story.rules:
        mine = [example["id"] for example in good if example["linked"] and example["rule"] == number]
        out.append(f"  rule {number}: {count(len(mine), 'example')}" + (": " + ", ".join(mine) if mine else ""))
    loose = [label(example) for example in story.examples if not example["linked"]]
    out.append(f"  linked to no rule: {len(loose)}" + (": " + ", ".join(loose) if loose else ""))
    out.append("Kinds: " + ", ".join(f"{len([e for e in story.examples if e['kind'] == kind])} {kind}"
                                      for kind in ("failure", "boundary", "value"))
               + f", {len([e for e in story.examples if e['kind'] is None])} with no kind")
    steps = [step for example in story.examples for step in example["steps"]]
    for word in ("Given", "When", "Then", "And"):
        out.append(f"{word} lines: {len([1 for kind, _, _ in steps if kind == word])}")
    tables = [example for example in good if example["table"]]
    out.append(f"Tables: {len(tables)}")
    for example in tables:
        out.append(f"  Example {example['id']}: {count(len(example['columns']), 'column')}, "
                   f"{count(len(example['rows']), 'case')}")
    cells = sum(len(row) for example in story.examples for _, row in example["rows"])
    out.append(f"Vague words: {story.vague} found. {count(len(steps), 'step')} and {count(cells, 'table cell')} "
               f"were searched for the {len(VAGUE)} listed words.")
    out.append(f"Lines not read: {story.rules_prose} in the Rules section that are not rules, "
               f"{story.prose} outside the rules and the examples.")
    out.append("")
    out.append("By criterion of the quest:")
    for criterion, words in CRITERIA:
        found = len([1 for problem in story.problems if problem[1] == criterion])
        out.append(f"  {criterion}  {count(found, 'problem')}   checked: {words}")
    out.append("")
    say_problems(story, out)
    out.append(f"Problems: {len(story.problems)}")
    out.append("RESULT: " + ("PASS" if not story.problems else "FAIL"))
    out.append("")
    out.append("What this check does not show: whether a rule is in plain words (1); whether an example only")
    out.append("repeats its rule or a Shows line is true (5); whether one Then line hides two outcomes (6); whether")
    out.append("a reader finds the rules easily (7); vague words that are not on the list (3). A person reads")
    out.append("for those.")


def run(argv):
    parser = Parser(prog="examples.py", add_help=False, allow_abbrev=False)
    parser.add_argument("command", choices=("list", "cases", "check"))
    parser.add_argument("--story", required=True, action=Once)
    args = parser.parse_args(argv)
    name, digest, lines = read_story(args.story)
    story = parse(lines)
    check(story)
    out = []
    if args.command == "list":
        run_list(name, story, out)
    elif args.command == "cases":
        run_cases(name, story, out)
    else:
        run_check(name, digest, story, out)
    say("\n".join(out))
    return 2 if (args.command == "check" and story.problems) else 0


def say(text):
    """Print, and end quietly if whoever reads has stopped reading."""
    if sys.stdout is None:  # started with its output closed: nobody reads, so end quietly
        raise BrokenPipeError
    try:
        sys.stdout.write(text + "\n")
        sys.stdout.flush()
    except BrokenPipeError:
        try:
            sys.stdout = open(os.devnull, "w")
        except OSError:
            pass
        raise


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    try:
        if hasattr(sys.stdout, "reconfigure"):  # a screen that cannot show a letter gets it written as a code
            sys.stdout.reconfigure(errors="backslashreplace")
        try:
            return run(argv)
        except Refused as refusal:
            say(f"REFUSED: {plain(str(refusal))}. Nothing was written.")
            return 1
        except BrokenPipeError:
            raise
        except Exception as fault:  # the last net: one line, never a Python error
            say(f"REFUSED: the tool met something its author did not foresee ({type(fault).__name__}). "
                "This is a fault in the tool.")
            return 1
    except BrokenPipeError:
        return 1


if __name__ == "__main__":
    sys.exit(main())
