#!/usr/bin/env python3
"""Do the tests of the examples check notice when one of its rules is taken out? For each line below, a COPY of
the skill (and of context/examples, which some tests read) is made in a temporary folder, one thing in the copy
is broken, and the copy's tests are run. A bug the tests do not notice is reported as NOT NOTICED. The real
skill is never changed. Nothing is contacted.

    python3 -B planted_bugs.py            prints the record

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
SKILL = os.path.join(PARTICIPANT, "skills", "ba-gwt-examples")
CONTEXT = os.path.join(PARTICIPANT, "context", "examples")
T = "examples.py"

BUGS = [
    # ---- criterion 1: the rules and their numbers
    ("a gap in the rule numbers is accepted", "        if number != place:\n", "        if False:\n"),
    ("a story with no rule is accepted", "    if not story.rules:\n", "    if False:\n"),
    ("a line that looks like a rule and is not one is passed over in silence",
     "            elif RULE_LIKE.match(text):\n                story.problem(number, 1,", "            elif False:\n                story.problem(number, 1,"),
    ("a rule number of five digits is read", 'NUM = r"[1-9][0-9]{0,3}"', 'NUM = r"[1-9][0-9]{0,4}"'),
    ("a rule number of four digits is not read", 'NUM = r"[1-9][0-9]{0,3}"', 'NUM = r"[1-9][0-9]{0,2}"'),
    ("a rule numbered 0 is read", 'NUM = r"[1-9][0-9]{0,3}"', 'NUM = r"[0-9][0-9]{0,3}"'),
    ("a rule with no text is read", r'r")\. (\S.*)$")' + "\nRULE_LIKE", r'r")\. ?(.*)$")' + "\nRULE_LIKE"),
    ("a rule inside a block of steps is read as a rule",
     "        if block is not None:\n            block[\"lines\"].append((number, text))\n            continue\n",
     "        if block is not None:\n            block[\"lines\"].append((number, text))\n            if RULE.match(text) and section == \"rules\":\n                story.rules.append((int(RULE.match(text).group(1)), RULE.match(text).group(2), number))\n            continue\n"),
    ("lines of the Rules section that are not rules are not counted", "                story.rules_prose += 1\n", "                pass\n"),
    ("lines outside the rules and the examples are not counted", "            story.prose += 1\n", "            pass\n"),
    # ---- criterion 2: every rule has an example, every example names a rule
    ("a rule with no example is accepted", "        if not mine:\n            story.problem(line, 2,", "        if False:\n            story.problem(line, 2,"),
    ("an example for a rule that is not there is accepted",
     '            elif example["rule"] not in numbers:\n', "            elif False:\n"),
    ("an example whose number and '(for rule N)' disagree is accepted",
     '            if example["rule"] != example["for"]:\n', "            if False:\n"),
    ("an example that names no rule that is there still counts for the rule",
     '                example["linked"] = True\n        check_example', '                example["linked"] = True\n            example["linked"] = True\n        check_example'),
    ("the same example number twice is accepted", '            if example["id"] in seen:\n', "            if False:\n"),
    ("a gap in the example numbers is accepted",
     "        elif mine != list(range(1, len(mine) + 1)):\n", "        elif False:\n"),
    ("examples numbered out of order are accepted",
     "        elif mine != list(range(1, len(mine) + 1)):\n", "        elif sorted(mine) != list(range(1, len(mine) + 1)):\n"),
    ("a heading not read as an example is passed over in silence",
     "            if match is None:\n                story.problem(number, 2,", "            if False:\n                story.problem(number, 2,"),
    ("a heading not read as an example is not counted and not checked inside",
     "            current = new_example(number, text, match)\n            story.examples.append(current)\n",
     "            current = new_example(number, text, match)\n            if match is not None:\n                story.examples.append(current)\n"),
    ("words after an example heading are accepted", r'\(for rule (" + NUM + r")\)$")', r'\(for rule (" + NUM + r")\)")'),
    ("an example heading in small letters is read", 'HEAD = re.compile(r"^### Example (" + NUM', 'HEAD = re.compile(r"^### [Ee]xample (" + NUM'),
    ("examples linked to no rule are not listed",
     '    loose = [label(example) for example in story.examples if not example["linked"]]\n', "    loose = []\n"),
    # ---- criterion 3: concrete values and vague words
    ("vague words in steps are not searched",
     "        for found in vague_in(rest):\n", "        for found in []:\n"),
    ("vague words in table cells are not searched",
     "            for word in vague_in(cell, names=False):\n", "            for word in []:\n"),
    ("angle brackets in a table cell hide a vague word",
     "            for word in vague_in(cell, names=False):\n", "            for word in vague_in(cell):\n"),
    ("the word 'some' is taken off the list", '    "some", "a few",', '    "a few",'),
    ("the word 'xxx' is taken off the list", '"n", "x", "xx", "xxx",\n', '"n", "x", "xx",\n'),
    ("a vague word in capitals is not found", "    re.IGNORECASE,\n)", "    0,\n)"),
    ("a vague word inside a longer word is found", r'    r"(?<![^\W_])(?:"', r'    r"(?:"'),
    ("a vague word at the start of a longer word is found", r'    + r")(?![^\W_])",', r'    + r")",'),
    # Not planted: "the list is tried shortest word first". It changes nothing, because no listed word is the
    # start of a longer listed word ("a few" begins with "a", which is not on the list), so no test can notice it.
    ("vague words with two spaces between them are not found",
     r'r"\s+".join(re.escape(part)', r'r" ".join(re.escape(part)'),
    ("a name in angle brackets is searched for vague words",
     '    bare = fold(NAME.sub(" ", text) if names else text)\n', "    bare = fold(text)\n"),
    ("letters dressed up (full width, a soft hyphen inside) hide a vague word",
     '    bare = fold(NAME.sub(" ", text) if names else text)\n', '    bare = NAME.sub(" ", text) if names else text\n'),
    ("characters with no width are kept, so that they hide a vague word",
     ' if unicodedata.category(ch) != "Cf")', ")"),
    ("a vague word many times in one step is as many problems",
     "        if word not in found:\n            found.append(word)\n", "        found.append(word)\n"),
    ("an example with no concrete value is accepted",
     '        if not any(has_value(rest) for _, rest, _ in example["steps"]):\n', "        if False:\n"),
    ("a case of a table with no concrete value is accepted",
     "        if not any(has_value(cell, names=False) for cell in cells):\n", "        if False:\n"),
    ("a number in the steps stands in for a case of the table",
     "        if not any(has_value(cell, names=False) for cell in cells):\n",
     '        if not any(has_value(cell, names=False) for cell in cells) and not any(has_value(r) for _, r, _ in example["steps"]):\n'),
    ("a digit in angle brackets in a cell is not a value",
     "        if not any(has_value(cell, names=False) for cell in cells):\n",
     "        if not any(has_value(cell) for cell in cells):\n"),
    ("the same case twice is accepted",
     '        if tuple(cells) in example["seen"]:\n', "        if False:\n"),
    ("a digit in a name in angle brackets counts as a value",
     '    return VALUE.search(NAME.sub(" ", text) if names else text) is not None\n', "    return VALUE.search(text) is not None\n"),
    ("words in double quotes are not a value", """VALUE = re.compile(r'[0-9]|"[^"]*[^\\W_][^"]*"')""", """VALUE = re.compile(r'[0-9]')"""),
    ("double quotes with no letter and no digit inside are a value", """VALUE = re.compile(r'[0-9]|"[^"]*[^\\W_][^"]*"')""", """VALUE = re.compile(r'[0-9]|"[^"]*"')"""),
    ("double quotes around an underscore are a value", """VALUE = re.compile(r'[0-9]|"[^"]*[^\\W_][^"]*"')""", """VALUE = re.compile(r'[0-9]|"[^"]*[^\\W][^"]*"')"""),
    ("words in single quotes are a value", """VALUE = re.compile(r'[0-9]|"[^"]*[^\\W_][^"]*"')""", """VALUE = re.compile(r'[0-9]|"[^"]*[^\\W_][^"]*"|\\'[^\\']+\\'')"""),
    ("an empty cell is accepted", "            if not cell:\n", "            if False:\n"),
    ("names with no table are accepted", "        if names:\n            story.problem(example[\"line\"], 3,", "        if False:\n            story.problem(example[\"line\"], 3,"),
    ("a name with no column is accepted", "        if name not in columns:\n", "        if False:\n"),
    ("a column that no step uses is accepted",
     "        if COLUMN.match(column) and column not in names:\n", "        if False:\n"),
    ("a table of one case is accepted", "    if len(cases) < 2:\n", "    if len(cases) < 1:\n"),
    ("a table of two cases is refused", "    if len(cases) < 2:\n", "    if len(cases) < 3:\n"),
    ("a table with no line of dashes is accepted",
     "    if len(rows) < 2 or not all(DASHES.match(cell) for cell in rows[1][1]) or len(rows[1][1]) != len(rows[0][1]):\n",
     "    if len(rows) < 2:\n"),
    ("a line of dashes of the wrong width is accepted",
     " or len(rows[1][1]) != len(rows[0][1]):\n", ":\n"),
    ("dashes with colons are not read", 'DASHES = re.compile(r"^:?-+:?$")', 'DASHES = re.compile(r"^-+$")'),
    ("a row with the wrong number of cells is accepted",
     "        if len(cells) != len(columns):\n", "        if False:\n"),
    ("a table line without its last bar is read",
     '    if len(text) < 2 or not text.startswith("|") or not text.endswith("|"):\n        return None\n',
     '    if not text.endswith("|"):\n        text += "|"\n'),
    ("the same column twice is accepted",
     "        elif columns.count(column) > 1 and columns.index(column) == place:\n", "        elif False:\n"),
    ("a column name in capitals is accepted", 'COLUMN = re.compile(r"^[a-z][a-z0-9_ -]*$")', 'COLUMN = re.compile(r"^[A-Za-z][a-z0-9_ -]*$")'),
    ("the count of vague words found is not reported",
     '    out.append(f"Vague words: {story.vague} found. ', '    out.append(f"Vague words: 0 found. '),
    ("the count of vague words counts every problem of criterion 3",
     '    out.append(f"Vague words: {story.vague} found. ',
     '    out.append(f"Vague words: {len([1 for q in story.problems if q[1] == 3])} found. '),
    ("a vague word in a cell is not counted",
     "            for word in vague_in(cell, names=False):\n                story.vague += 1\n",
     "            for word in vague_in(cell, names=False):\n"),
    # ---- criterion 4: a boundary or a failure
    ("a story with no boundary and no failure is accepted",
     '    if story.examples and not any(example["kind"] in ("boundary", "failure") for example in story.examples):\n', "    if False:\n"),
    ("a boundary alone is not enough", 'example["kind"] in ("boundary", "failure") for', 'example["kind"] in ("failure",) for'),
    ("a failure alone is not enough", 'example["kind"] in ("boundary", "failure") for', 'example["kind"] in ("boundary",) for'),
    # ---- criterion 5: the Shows line
    ("an example with no Shows line is accepted",
     """        story.problem(example["line"], 5, where, "has no 'Shows:' line")\n""", "        pass\n"),
    ("two Shows lines are accepted", "        if len(shows) > 1:\n", "        if False:\n"),
    ("any word is accepted as a kind", "        elif match.group(1) not in KINDS:\n", "        elif False:\n"),
    ("a kind in capitals is accepted",
     "        elif match.group(1) not in KINDS:\n", "        elif match.group(1).lower() not in KINDS:\n"),
    ("a Shows line with no sentence is accepted", r'SHOWS = re.compile(r"^Shows: ([A-Za-z]+)\. (\S.*)$")', r'SHOWS = re.compile(r"^Shows: ([A-Za-z]+)\.? ?(.*)$")'),
    ("a Shows line not written in the form is passed over in silence",
     "        if match is None:\n            story.problem(number, 5,", "        if match is None:\n            pass\n        elif False:\n            story.problem(number, 5,"),
    # ---- criterion 6: one When, one clear outcome
    ("'And' after When is accepted", '            elif last != "Given":\n', '            elif last == "Then":\n'),
    ("'And' after Then is accepted", '            elif last != "Given":\n', '            elif last == "When":\n'),
    ("'And' after Given is refused", '            elif last != "Given":\n', "            elif True:\n"),
    ("'And' as the first step is accepted", "            if last is None:\n", "            if False:\n"),
    ("two When lines are accepted", '(("Given", " (use And for more)"), ("When", ""), ("Then", ""))', '(("Given", " (use And for more)"), ("Then", ""))'),
    ("two Then lines are accepted", '(("Given", " (use And for more)"), ("When", ""), ("Then", ""))', '(("Given", " (use And for more)"), ("When", ""))'),
    ("two Given lines are accepted", '(("Given", " (use And for more)"), ("When", ""), ("Then", ""))', '(("When", ""), ("Then", ""))'),
    ("a missing step is accepted", "        if count != 1:\n", "        if count > 1:\n"),
    ("steps out of order are accepted",
     '    if sorted(words) == ["Given", "Then", "When"] and words != ["Given", "When", "Then"]:\n', "    if False:\n"),
    ("a line in a block that is not a step is passed over in silence",
     "        if match is None:\n            story.problem(number, 6, where, f\"line {number} is not read as a step \"",
     "        if match is None:\n            continue\n        if False:\n            story.problem(number, 6, where, f\"line {number} is not read as a step \""),
    ("a step in small letters is read", 'STEP = re.compile(r"^(Given|And|When|Then) (\\S.*)$")', 'STEP = re.compile(r"^(Given|And|When|Then) (\\S.*)$", re.IGNORECASE)'),
    ("'But' is read as a step", 'STEP = re.compile(r"^(Given|And|When|Then) (\\S.*)$")', 'STEP = re.compile(r"^(Given|And|When|Then|But) (\\S.*)$")'),
    ("an example with no block of steps is accepted",
     '        story.problem(example["line"], 6, where, "has no block of steps")\n', "        pass\n"),
    ("two blocks of steps are accepted", "    if len(blocks) > 1:\n", "    if False:\n"),
    ("a block that is never closed is accepted", "    if block is not None:\n        story.problem(block[\"line\"], 6,", "    if False:\n        story.problem(block[\"line\"], 6,"),
    ("a line in an example that the check does not read is passed over in silence",
     '    for number, text in example["unread"]:\n', "    for number, text in []:\n"),
    ("a second table is accepted", "        if second != first + 1:\n", "        if False:\n"),
    ("the count of And lines is one too many",
     '    for word in ("Given", "When", "Then", "And"):\n        out.append(f"{word} lines: {len([1 for kind, _, _ in steps if kind == word])}")',
     '    for word in ("Given", "When", "Then", "And"):\n        out.append(f"{word} lines: {len([1 for kind, _, _ in steps if kind == word]) + (word == \'And\')}")'),
    # ---- criterion 7: rules in one place, examples in another
    ("a block of steps outside an example is accepted",
     "            else:\n                story.problem(number, 7, f\"line {number}\", \"a block of steps stands outside an example\")\n", ""),
    ("an example heading outside the Examples section is read as an example",
     '            if section != "examples":\n', "            if False:\n"),
    ("a numbered line outside the Rules section is accepted",
     "        if RULE_LIKE.match(text):\n            story.problem(number, 7,", "        if False:\n            story.problem(number, 7,"),
    ("a section heading inside a block of steps is read as a heading",
     "        elif not in_fence and text in section_lines:\n", "        elif text in section_lines:\n"),
    # ---- the file and the arguments
    ("a story with no '## Rules' line is accepted", "        if len(found) != 1:\n", "        if len(found) > 1:\n"),
    ("a story with two '## Rules' lines is accepted", "        if len(found) != 1:\n", "        if len(found) < 1:\n"),
    ("examples before rules are accepted",
     '    if section_lines["## Rules"][0] > section_lines["## Examples"][0]:\n', "    if False:\n"),
    ("a link is read", "    if stat.S_ISLNK(info.st_mode):\n", "    if False:\n"),
    ("a folder is read", "    if not stat.S_ISREG(info.st_mode):\n", "    if False:\n"),
    # Not planted: taking out the first of the two size checks alone. The second, made on the bytes read,
    # refuses the same file, so no test can notice it.
    ("the size limit is ten times larger", "MAX_BYTES = 200_000", "MAX_BYTES = 2_000_000"),
    ("the second size check, on the bytes read, is the only one and is taken out",
     "    if info.st_size > MAX_BYTES:\n        raise Refused(f\"{name} is larger than {MAX_BYTES} bytes\")\n    try:\n        with open(path, \"rb\") as handle:\n            data = handle.read(MAX_BYTES + 1)",
     "    try:\n        with open(path, \"rb\") as handle:\n            data = handle.read(MAX_BYTES)"),
    ("a file of exactly 200000 bytes is refused", "    if info.st_size > MAX_BYTES:\n", "    if info.st_size >= MAX_BYTES:\n"),
    ("a file with a zero byte is read", '    if b"\\x00" in data:\n', "    if False:\n"),
    ("a file name that cannot be shown is accepted", "    if plain(name) != name:\n", "    if False:\n"),
    ("a carriage return alone does not end a line", '.replace("\\r\\n", "\\n").replace("\\r", "\\n")', '.replace("\\r\\n", "\\n")'),
    ("a byte-order mark is kept", '    if text.startswith("\\ufeff"):\n        text = text[1:]\n', ""),
    ("the fingerprint is of something other than the file's bytes",
     "hashlib.sha256(data).hexdigest(), lines", 'hashlib.sha256(text.encode("utf-8") + b" ").hexdigest(), lines'),
    ("the folder of the file is shown", '    out.append(f"Check of {name}")\n', '    out.append(f"Check of {name}")\n    out.append(os.getcwd())\n'),
    ("characters that move the cursor are shown as they are",
     '    return "".join(ch if ch == "\\t" or (ch.isprintable() and ch not in "\\u2028\\u2029") else "?" for ch in text)\n', "    return text\n"),
    ("a shortened option is accepted", "allow_abbrev=False", "allow_abbrev=True"),
    ("--help prints a help page", "add_help=False", "add_help=True"),
    ("a failed check ends with exit code 0",
     '    return 2 if (args.command == "check" and story.problems) else 0\n', "    return 0\n"),
    ("list ends with exit code 2 when there are problems",
     '    return 2 if (args.command == "check" and story.problems) else 0\n', "    return 2 if story.problems else 0\n"),
    ("a refusal ends with exit code 0",
     '            say(f"REFUSED: {plain(str(refusal))}. Nothing was written.")\n            return 1\n',
     '            say(f"REFUSED: {plain(str(refusal))}. Nothing was written.")\n            return 0\n'),
    ("an unforeseen fault shows a Python error", "    except Exception as fault:", "    except KeyboardInterrupt as fault:"),
    ("a reader that is gone gets a Python error",
     "    except BrokenPipeError:\n        return 1\n", "    except KeyboardInterrupt:\n        return 1\n"),
    ("a reader that is gone leaves a complaint when the program ends",
     '        try:\n            sys.stdout = open(os.devnull, "w")\n        except OSError:\n            pass\n        raise\n', "        raise\n"),
    ("a screen that cannot show a letter stops the tool",
     '            sys.stdout.reconfigure(errors="backslashreplace")\n', "            pass\n"),
    ("RESULT says PASS when there are problems",
     '    out.append("RESULT: " + ("PASS" if not story.problems else "FAIL"))\n', '    out.append("RESULT: PASS")\n'),
    ("the problems are not printed", "    say_problems(story, out)\n", ""),
    ("the problems are counted one short",
     '    out.append(f"Problems: {len(story.problems)}")\n    out.append("RESULT', '    out.append(f"Problems: {max(0, len(story.problems) - 1)}")\n    out.append("RESULT'),
    ("the note on what the check does not show is left out",
     '    out.append("What this check does not show: whether a rule is in plain words (1); whether an example only")\n', ""),
    ("cases does not fill the names from the table",
     "NAME.sub(lambda found: values.get(found.group(1), found.group(0)), rest)", "rest"),
    ("cases writes only the first row of a table", '    for _, cells in example["rows"]:\n        values', '    for _, cells in example["rows"][:1]:\n        values'),
    ("list leaves out the Shows sentence", '        if example["shows_text"]:\n', "        if False:\n"),
    # ---- found by the two readers
    ("a long line is shown whole in a problem", "    if len(text) > MAX_SHOWN:\n", "    if False:\n"),
    ("a line of exactly 160 characters is cut off", "    if len(text) > MAX_SHOWN:\n", "    if len(text) >= MAX_SHOWN:\n"),
    ("all problems are printed, however many", "    for line, criterion, where, message in story.problems[:MAX_PROBLEMS]:\n",
     "    for line, criterion, where, message in story.problems:\n"),
    ("the line on problems that are not shown is left out", "    if len(story.problems) > MAX_PROBLEMS:\n", "    if False:\n"),
    ("the 200th problem is not shown", "MAX_PROBLEMS = 200 ", "MAX_PROBLEMS = 199 "),
    ("words on a line that opens or closes a block are passed over in silence",
     '            if text != "```":\n', "            if False:\n"),
    ("a step outside an example is passed over in silence",
     "        if STEP.match(text.lstrip()):\n", "        if False:\n"),
    ("an indented step outside an example is passed over in silence",
     "        if STEP.match(text.lstrip()):\n", "        if STEP.match(text):\n"),
    ("a table line outside an example is passed over in silence",
     '        if text.lstrip().startswith("|"):\n            story.problem(number, 7,', '        if False:\n            story.problem(number, 7,'),
    ("an HTML comment is passed over in silence", "        if COMMENT.search(text):\n            story.problem", "        if False:\n            story.problem"),
    ("a line in an HTML comment inside an example is still read as a Shows line",
     "            if COMMENT.search(text):\n                pass\n            elif text.startswith(\"Shows:\"):", "            if text.startswith(\"Shows:\"):"),
    ("a Shows sentence with no letter is accepted", "        elif not LETTER.search(match.group(2)):\n", "        elif False:\n"),
    ("a Shows line without its colon is read", '            if COMMENT.search(text):\n                pass\n            elif text.startswith("Shows:"):',
     '            if COMMENT.search(text):\n                pass\n            elif text.startswith("Shows"):'),
    ("a kind may hold digits", r'SHOWS = re.compile(r"^Shows: ([A-Za-z]+)\. (\S.*)$")', r'SHOWS = re.compile(r"^Shows: ([A-Za-z0-9_]+)\. (\S.*)$")'),
    ("an example goes on past a section heading",
     '            section = {"## Rules": "rules", "## Examples": "examples"}.get(text, "other")\n            current = None\n',
     '            section = {"## Rules": "rules", "## Examples": "examples"}.get(text, "other")\n'),
    # Not planted: "a heading of the third level outside the Examples section does not end the example before
    # it". It changes nothing: such a heading always follows a section heading, which has ended the example.
    ("the kinds are counted over the read headings only",
     """len([e for e in story.examples if e['kind'] == kind])} {kind}\"""", """len([e for e in good if e['kind'] == kind])} {kind}\""""),
    ("'with no kind' is counted over the read headings only",
     "len([e for e in story.examples if e['kind'] is None])} with no kind", "len([e for e in good if e['kind'] is None])} with no kind"),
    ("list prints None for an example with no kind", "{example['kind'] or 'no kind'}", "{example['kind']}"),
    ("cases writes out a heading that was not read",
     '    for example in story.examples:\n        if not example["ok"]:\n            continue\n        for cells, steps in cases_of(example):',
     '    for example in story.examples:\n        for cells, steps in cases_of(example):'),
    ("a line of dashes may hold no dash", 'DASHES = re.compile(r"^:?-+:?$")', 'DASHES = re.compile(r"^:?-*:?$")'),
    ("an indented table line is read as part of the table",
     '            elif text.startswith("|"):\n                current["table"]', '            elif text.lstrip().startswith("|"):\n                current["table"]'),
    ("a table line of one bar is read", '    if len(text) < 2 or not text.startswith("|")', '    if not text.startswith("|")'),
    ("a row with the wrong number of cells is searched all the same",
     '                          f"{len(columns)} columns")\n            continue\n', '                          f"{len(columns)} columns")\n'),
    ("a name may not hold a space", 'NAME = re.compile(r"<([a-z][a-z0-9_ -]*)>")', 'NAME = re.compile(r"<([a-z][a-z0-9_-]*)>")'),
    ("a column name may not hold a space or a hyphen", 'COLUMN = re.compile(r"^[a-z][a-z0-9_ -]*$")', 'COLUMN = re.compile(r"^[a-z][a-z0-9_]*$")'),
    ("a name used twice is named twice", "            if name not in names:\n                names.append(name)\n", "            names.append(name)\n"),
    ("an underscore before a vague word hides it", r'    r"(?<![^\W_])(?:"', r'    r"(?<!\w)(?:"'),
    ("an underscore after a vague word hides it", r'    + r")(?![^\W_])",', r'    + r")(?!\w)",'),
    ("a step may have two spaces after its first word", 'STEP = re.compile(r"^(Given|And|When|Then) (\\S.*)$")', 'STEP = re.compile(r"^(Given|And|When|Then) +(\\S.*)$")'),
    ("rule text may follow two spaces", r'r")\. (\S.*)$")' + "\nRULE_LIKE", r'r")\. +(\S.*)$")' + "\nRULE_LIKE"),
    ("a number, a space and a dot is not seen as looking like a rule", 'RULE_LIKE = re.compile(r"^\\s*[0-9]+\\s*[.)]")', 'RULE_LIKE = re.compile(r"^\\s*[0-9]+[.)]")'),
    ("a section heading with spaces at its end is not seen",
     "    for number, raw in enumerate(lines, 1):\n        text = raw.rstrip()\n        if text.startswith(\"```\"):\n            in_fence = not in_fence",
     "    for number, raw in enumerate(lines, 1):\n        text = raw\n        if text.startswith(\"```\"):\n            in_fence = not in_fence"),
    ("the words for criterion 7 claim what is not checked",
     '    (7, "no steps, tables or numbered lines outside their places"),', '    (7, "a reader finds the rules"),'),
    ("the words for criteria 3 and 4 are swapped",
     '    (3, "concrete values; no listed vague word; tables filled"),\n    (4, "at least one example shows a boundary or a failure"),',
     '    (3, "at least one example shows a boundary or a failure"),\n    (4, "concrete values; no listed vague word; tables filled"),'),
    ("no boundary and no failure is reported even when there is no example",
     '    if story.examples and not any(example["kind"]', '    if not any(example["kind"]'),
    ("--story twice: the last one is taken", "        if getattr(namespace, self.dest) is not None:\n", "        if False:\n"),
    ("the arguments given are shown back in a refusal",
     '        raise Refused("the arguments are not ones the tool has; " + USAGE)\n', "        raise Refused(message)\n"),
    ("a story named by a slash alone is shown as a slash", '    name = os.path.basename(path.rstrip("/")) or "the story"\n', '    name = os.path.basename(path.rstrip("/")) or path\n'),
    # ---- found by the third reader
    ("started with its output closed, the tool shows a Python error",
     "    if sys.stdout is None:  # started with its output closed: nobody reads, so end quietly\n        raise BrokenPipeError\n", ""),
    ("the same case is noticed only directly under itself",
     '        if tuple(cells) in example["seen"]:\n', '        if example["rows"][-2:-1] and example["rows"][-2][1] == cells:\n'),
    ("the same case a third time is not reported", '        example["seen"].add(tuple(cells))\n', '        example["seen"].symmetric_difference_update({tuple(cells)})\n'),
    ("after a case with too few cells the other cases are not checked",
     '                          f"{len(columns)} columns")\n            continue\n', '                          f"{len(columns)} columns")\n            break\n'),
    ("a line break that is not a new line is read as part of the line",
     '        raise Refused(f"{name} holds a line break that is not a new line")\n', "        pass\n"),
    ("a form feed is not counted as a line break", "\\x85\\x0b\\x0c", "\\x85\\x0b"),
    ("a line separator is not counted as a line break", '"\\u2028\\u2029\\x85', '"\\u2029\\x85'),
    ("a long file name is shown whole", "    name = shown(name)\n", ""),
    ("the fingerprint is taken after the line ends are changed",
     "hashlib.sha256(data).hexdigest(), lines", 'hashlib.sha256(data.replace(b"\\r\\n", b"\\n")).hexdigest(), lines'),
    ("cases shows a step as it is", '                out.append(f"  {plain(step)}")\n    out.append(f"Cases of', '                out.append(f"  {step}")\n    out.append(f"Cases of'),
    # Not planted: "plain lets a line separator through". It changes nothing: Python already counts a line
    # separator as not printable, so the first half of the test turns it into "?" and no test can notice it.
]


def main():
    with open(os.path.join(SKILL, T), encoding="utf-8") as f:
        source = f.read()
    with open(os.path.join(SKILL, "tests", "test_examples.py"), "rb") as f:
        tests_sha = hashlib.sha256(f.read()).hexdigest()
    print("Planted bugs: does the test set of the examples check notice each one?")
    print("examples.py sha256 %s." % hashlib.sha256(source.encode("utf-8")).hexdigest())
    print("tests/test_examples.py sha256 %s." % tests_sha)
    print("Each bug is planted in a copy of the skill in a temporary folder. The real skill is not changed. Nothing is contacted.")
    print("'by a stated fact' counts the failing tests that compare what the tool did with a fact written in the test,")
    print("and that got as far as the comparison. A test that stopped with an error in the broken copy is not counted.")
    print("")
    clean, said, _, _ = run(None)
    print("  With no bug planted: %s" % ("every test passes (%s)" % said if clean else "THE TESTS FAIL (%s): nothing below means anything" % said))
    missed = crashed = 0
    for number, (what, old, new) in enumerate(BUGS, 1):
        if source.count(old) != 1:
            print("  %3d. %s: COULD NOT BE PLANTED (the line to change is there %d times)" % (number, what, source.count(old)))
            missed += 1
            continue
        passed, said, failing, stopped = run(source.replace(old, new))
        missed += passed
        if passed:
            verdict = "NOT NOTICED: every test still passes"
        elif all(name in stopped for name in failing):
            crashed += 1
            verdict = "noticed by %d test(s), but only because the broken copy stops with an error" % len(failing)
        else:
            verdict = "noticed by %d test(s), %d of them by a stated fact" % (len(failing), len([n for n in failing if n not in stopped]))
        print("  %3d. %s: %s" % (number, what, verdict))
    print("")
    print("%d bugs planted. Noticed: %d. Not noticed, or not planted: %d." % (len(BUGS), len(BUGS) - missed, missed))
    print("Noticed only because the broken copy stops with an error, so that no test reaches its comparison: %d." % crashed)
    print("What this shows: for these %d ways of breaking the program, a test fails. It does not show that no other way exists." % len(BUGS))
    return 1 if missed or not clean else 0


def run(source):
    folder = tempfile.mkdtemp(prefix="gtq-planted-")
    try:
        copy = os.path.join(folder, "skills", "ba-gwt-examples")
        shutil.copytree(SKILL, copy, ignore=shutil.ignore_patterns("__pycache__", ".claude"))
        shutil.copytree(CONTEXT, os.path.join(folder, "context", "examples"), ignore=shutil.ignore_patterns(".claude"))
        if source is not None:
            with open(os.path.join(copy, T), "w", encoding="utf-8") as f:
                f.write(source)
        try:
            done = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", os.path.join(copy, "tests")],
                                  capture_output=True, text=True, cwd=copy, timeout=300)
        except subprocess.TimeoutExpired:
            return False, "the tests did not end in 300 seconds", ["(the run did not end)"], {"(the run did not end)"}
        lines = [line for line in done.stderr.strip().split("\n") if line.strip()]
        ran = [line for line in lines if line.startswith("Ran ")]
        failing = sorted(set(re.findall(r"^(?:FAIL|ERROR): (\w+)", done.stderr, re.M)))
        stopped = set(re.findall(r"^ERROR: (\w+)", done.stderr, re.M)) - set(re.findall(r"^FAIL: (\w+)", done.stderr, re.M))
        return done.returncode == 0, "%s: %s" % (ran[0].split(" in ")[0] if ran else "the tests did not run", lines[-1] if lines else ""), failing, stopped
    finally:
        shutil.rmtree(folder, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
