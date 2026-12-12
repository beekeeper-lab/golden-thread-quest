#!/usr/bin/env python3
"""Do the tests of the impact tool notice when a rule or a safeguard is taken out? For each line below, a COPY of
the skill (and of context/impact, which some tests read) is made in a temporary folder, one thing in the copy is
broken, and the copy's tests are run. A bug the tests do not notice is reported as NOT NOTICED. The real skill is
never changed. Nothing is contacted.

One test does not check a fact worked out beforehand: it compares the report kept beside the repository with what
the tool writes now, so it fails whenever the report changes at all. A bug that only that test notices is marked.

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
SKILL = os.path.join(PARTICIPANT, "skills", "ba-change-impact")
CONTEXT = os.path.join(PARTICIPANT, "context", "impact")
T = "impact.py"
NOT_A_STATED_FACT = ("test_the_report_handed_in_is_what_the_tool_writes_now",)

BUGS = [
    # ---- reading (criterion 5: links are identifiers in marks)
    ("a mark of another area is followed", "        if word != own:\n", "        if False:\n"),
    ("a longer word that begins like a mark is taken as the mark", r"(?![A-Za-z0-9_-])(.*)", r"(.*)"),
    ("the end of an HTML comment is read as part of the name",
     '        if rest.endswith("-->"):\n            rest = rest[:-3].strip()\n', ""),
    ("only the first name after a mark is read", 'for name in rest.split(",")] if rest', 'for name in rest.split(",")][:1] if rest'),
    ("any mark may name a change", '            elif name.startswith("CHG-") and word != "includes":\n', "            elif False:\n"),
    ("a requirement that leans on itself is not reported", "            elif name == file.requirement:\n", "            elif False:\n"),
    ("a dot file inside an area is read like any other file",
     '                if name.startswith("."):\n                    self.skip(full, False, DOT)\n                    continue\n', ""),
    ("a dot file inside an area is passed over in silence (criterion 4)",
     '                    self.skip(full, False, DOT)\n', ""),
    ("a dot folder inside an area is passed over in silence (criterion 4)",
     '                if name.startswith("."):\n                    self.skip(full, True, DOT)\n', '                if name.startswith("."):\n                    pass\n'),
    ("a linked folder inside an area is passed over in silence (criterion 4)",
     '                    self.skip(full, True, "it is a folder that is a link, and links are not followed")\n', "                    pass\n"),
    ("a linked folder inside an area is entered and read",
     "                elif os.path.islink(full):\n", "                elif False:\n"),
    ("a folder that cannot be opened is passed over in silence (criterion 4)",
     '            self.skip(error.filename, True, f"it is a folder that cannot be opened ({error.strerror})")\n', "            pass\n"),
    ("what is skipped inside an area is counted as outside the areas",
     "        if first in FOLDERS:\n            file = File(path, first)", "        if False:\n            file = File(path, first)"),
    ("more than 2000 files are accepted", "                if count > MAX_FILES:\n", "                if False:\n"),
    ("the 2000th file is refused", "                if count > MAX_FILES:\n", "                if count >= MAX_FILES:\n"),
    ("a file of any size is read", "    if len(raw) > MAX_BYTES:\n", "    if False:\n"),
    ("a path that cannot be shown is accepted",
     "                if not path.isprintable():\n", "                if False:\n"),
    ("files outside the areas are listed in the order the disk gives them",
     "            for name in sorted(files):\n", "            for name in sorted(files, reverse=True):\n"),
    ("a comma with no name beside it is called something that cannot be shown", "            if not name:\n", "            if False:\n"),
    ("control characters in a line are shown as they are",
     '    text = "".join(char if char.isprintable() or char == "\\t" else "?" for char in text)\n', ""),
    ("a file outside the five areas is read as documentation",
     "                else:\n                    self.outside.append(path)", '                else:\n                    self.files.append(self.read(full, path, "docs"))'),
    ("the nearest folder decides the area, not the top one",
     '                first = path.split("/")[0] if "/" in path else ""', '                first = path.split("/")[-2] if "/" in path else ""'),
    ("a link is followed and read", "    mode = os.lstat(full).st_mode\n", "    mode = os.stat(full).st_mode\n"),
    ("a file that is not UTF-8 is read anyway", '        text = raw.decode("utf-8")\n', '        text = raw.decode("utf-8", errors="replace")\n'),
    ("a file with a zero byte is read as text", '    if "\\x00" in text:\n', "    if False:\n"),
    ("Windows line ends are counted as two lines", 'text.replace("\\r\\n", "\\n").replace("\\r", "\\n")', 'text.replace("\\r", "\\n")'),
    ("the line number of a mark is one too small",
     "    for number, line in enumerate(file.lines, start=1):\n        found = MARK_RE.search(line)",
     "    for number, line in enumerate(file.lines, start=0):\n        found = MARK_RE.search(line)"),
    ("the same requirement number in two files is accepted", "                if number_of(file.requirement) in numbers:\n", "                if False:\n"),
    ("requirements are listed in the order of their paths",
     "number_of(file.requirement)[1] if file.requirement else MAX_FILES ** 3,", "0,"),
    ("a repository that is a link is accepted", "        if os.path.islink(os.path.normpath(top)) or not os.path.isdir(top):", "        if not os.path.isdir(top):"),
    ("a repository that is a link is accepted with a slash after it",
     "        if os.path.islink(os.path.normpath(top)) or not os.path.isdir(top):", "        if os.path.islink(top) or not os.path.isdir(top):"),
    ("a folder with none of the five areas is accepted",
     "        if not any(os.path.isdir(os.path.join(top, folder)) for folder in FOLDERS):", "        if False:"),
    ("a requirement file may have any ending", r'REQ_FILE_RE = re.compile(r"(REQ-[0-9]{1,6})\.md\Z")', r'REQ_FILE_RE = re.compile(r"(REQ-[0-9]{1,6})\.[a-z]+\Z")'),
    ("the fingerprint leaves out what the files hold", "{file.path}\\n{file.sha or 'not read'}\\n", "{file.path}\\n"),
    ("a carriage return alone does not end a line", 'text.replace("\\r\\n", "\\n").replace("\\r", "\\n")', 'text.replace("\\r\\n", "\\n")'),
    ("an identifier may have seven digits", 'ID_RE = re.compile(r"(REQ|CHG)-([0-9]{1,6})\\Z")', 'ID_RE = re.compile(r"(REQ|CHG)-([0-9]{1,7})\\Z")'),
    # ---- the change
    ("old words of exactly 80 characters are refused", "len(words) > MAX_WORDS:", "len(words) >= MAX_WORDS:"),
    ("the id in the change is not compared with the file's name", '    if parts["id"][0] != wanted:\n', "    if False:\n"),
    ("a change about a requirement that is not there is accepted", "        if name not in repo.requirements:\n            other", "        if False:\n            other"),
    ("a line given twice in the change is accepted", "        if key in parts:\n", "        if False:\n"),
    ("a line the tool does not know is passed over",
     "        found = LINE_RE.match(line)\n        if not found:\n", "        found = LINE_RE.match(line)\n        if not found:\n            continue\n        if not found:\n"),
    ("the same old words twice are accepted",
     '        if " ".join(words.split()).casefold() in [" ".join(known.split()).casefold() for known in old_text]:\n', "        if False:\n"),
    ("the same old words with other spaces are accepted",
     '        if " ".join(words.split()).casefold() in [" ".join(known.split()).casefold() for known in old_text]:\n',
     "        if words.casefold() in [known.casefold() for known in old_text]:\n"),
    ("a title of any length is accepted", "len(title) > MAX_TITLE or not title.isprintable()", "not title.isprintable()"),
    ("a title that cannot be shown is accepted", "len(title) > MAX_TITLE or not title.isprintable()", "len(title) > MAX_TITLE"),
    ("the same requirement twice in a change is accepted", "        if name in changes:\n", "        if False:\n"),
    ("two change files with one number are not noticed", "    if len(same) > 1:\n", "    if False:\n"),
    ("an empty title is accepted", "    if not title or len(title) > MAX_TITLE", "    if len(title) > MAX_TITLE"),
    # ---- reach (decision 3: every step, with the distance)
    ("reach stops after one step", "        edge = list(found)\n", "        edge = []\n"),
    ("a requirement found again takes the longer distance",
     "            if file.requirement in reached:\n                continue\n", "            if file.requirement in change.changes:\n                continue\n"),
    ("a link is also followed the wrong way round",
     "            through = [(name, line) for name, line in file.marks if name in edge]\n",
     "            through = [(name, line) for name, line in file.marks if name in edge] or [(e, 1) for e in edge "
     "if file.requirement in [n for n, _ in repo.requirements[e].marks]]\n"),
    # ---- the old words (criterion 5: kept apart from the identifiers)
    ("capitals matter in the old words", ', re.IGNORECASE)', ')'),
    ("old words are found inside longer words", 'r"(?<!\\w)" + middle + r"(?!\\w)"', "middle"),
    ("old words are found at the start of a longer word", ' + r"(?!\\w)"', ""),
    ("old words are found at the end of a longer word", 'r"(?<!\\w)" + ', ""),
    ("a space in the old words is exactly one space", 'r"[ \\t]+".join(re.escape(part) for part in words.split())', "re.escape(words)"),
    ("signs in the old words are read as a pattern", "re.escape(part) for part in words.split()", "part for part in words.split()"),
    ("only the first line with old words is kept for a file",
     "                hits.setdefault(file.path, []).append((number, found))", "                hits.setdefault(file.path, [(number, found)])"),
    ("only the first of the old words is searched for", "for words in change.old_text]\n    hits = {}", "for words in change.old_text[:1]]\n    hits = {}"),
    ("the line number of old words is one too small",
     "        for number, line in enumerate(file.lines, start=1):\n            found = [words for words, pattern",
     "        for number, line in enumerate(file.lines, start=0):\n            found = [words for words, pattern"),
    # ---- sorting (criteria 3 and 4: silence is never "not affected")
    ("a file with no mark and no old words is called not affected (criterion 4)",
     '            item.pile = "untraced"\n            item.how = f"it has no {mark} mark"', '            item.pile = "clear"\n            item.how = f"it has no {mark} mark"'),
    ("a requirement the change names is called untraced when its file cannot be read",
     "        if file.lines is None and file.requirement in out.reached:\n", "        if False:\n"),
    ("with no old words the tool still says none of them was found (criterion 3)",
     "                else f\"; the change gives no old words, so only its name {change.id} was searched for, and that is \"\n"
     "                     \"on none of its lines\")", '                else ", and none of the old words is on any of its lines")'),
    ("with no old words the tool still says every line was searched for them (criterion 3)",
     "    if change.old_text:\n        return f\"and every line", "    if True:\n        return f\"and every line"),
    ("with no old words the report gives no warning of a weaker search",
     '    if not change.old_text:\n        lines += ["", "**A weaker search than usual.** " + WEAK]\n', ""),
    ("with no old words the trace gives no warning of a weaker search",
     '    if not change.old_text:\n        lines += ["", "A WEAKER SEARCH THAN USUAL. " + WEAK]\n', ""),
    ("the change's own name in plain words is not looked for",
     "        if found:\n            hits[file.path] = found\n    return hits\n\n\ndef words_lines", "    return hits\n\n\ndef words_lines"),
    ("the change's name is found inside a longer name", "    pattern = pattern_for(change.id)\n", "    pattern = re.compile(re.escape(change.id))\n"),
    ("a mark that names the change is counted again as plain words", "if pattern.search(line) and number not in marked]", "if pattern.search(line)]"),
    ("a release file that names the change in plain words is not named in the release finding",
     "    if out.release_plain:\n", "    if False:\n"),
    ("a problem in an affected file is not shown with it", "        if file.problems:\n            line, problem = file.problems[0]\n            more",
     "        if False:\n            line, problem = file.problems[0]\n            more"),
    ("a file whose mark names nothing real is called not affected (criterion 4)",
     '        elif unknown:\n            item.pile = "untraced"', '        elif unknown:\n            item.pile = "clear"'),
    ("a file with a mark that could not be used is called not affected (criterion 4)",
     'item.pile, item.how = "untraced", f"a mark in it could not be used', 'item.pile, item.how = "clear", f"a mark in it could not be used'),
    ("a file that was not read is called not affected (criterion 4)",
     'item.pile, item.how = "untraced", "it was not read: "', 'item.pile, item.how = "clear", "it was not read: "'),
    ("a requirement file with another name is called not affected (criterion 4)",
     'item.pile, item.how = "untraced", "its name is not an identifier', 'item.pile, item.how = "clear", "its name is not an identifier'),
    ("old words are left out of the evidence of a file found by identifier",
     "file.path, line, file.lines[line - 1].strip()))\n            item.evidence += words\n        elif words:",
     "file.path, line, file.lines[line - 1].strip()))\n        elif words:"),
    ("marks that name nothing real are not reported", "        out.dead += [(file.path", "        out.dead += [] and [(file.path"),
    ("a file takes the distance of the farthest requirement it names", "item.steps = min(steps for _, _, steps in links)", "item.steps = max(steps for _, _, steps in links)"),
    ("only a file marked with the changed requirement itself is affected",
     "for name, line in file.marks if name in out.reached]\n", "for name, line in file.marks if name in out.reached and out.reached[name][0] == 0]\n"),
    ("a release file that names the change is not counted",
     "        links += [(name, line, 0) for name, line in file.marks if name == change.id]\n", ""),
    ("every release file is said to name the change",
     '                   if file.area == "release" and change.id in [name for name, _ in file.marks]]', '                   if file.area == "release"]'),
    ("\"nothing marked\" is left blank", 'or "NOTHING MARKED")', 'or "")'),
    ("another change that exists is reported as a mark that names nothing",
     "if name not in repo.requirements and name not in known_changes]", "if name not in repo.requirements]"),
    ("an area with no files is shown as an area with nothing affected (criterion 3)",
     '        if here:\n            lines.append(f"  {TITLE[folder]}: {len(here)} file', '        if True:\n            lines.append(f"  {TITLE[folder]}: {len(here)} file'),
    ("the files that could not be traced are left out of what is printed (criterion 4)",
     "    for pile, title in PILES:\n", "    for pile, title in PILES[:3]:\n"),
    # ---- the report (criteria 1, 2, 3, 6, 7)
    ("the report may be written inside the repository (criterion 6)", "        if os.path.samefile(here, repo.top):\n", "        if False:\n"),
    ("only the top folder of the repository is refused for the report (criterion 6)",
     "        parent = os.path.dirname(here)\n        if parent == here:\n            break\n        here = parent\n", "        break\n"),
    ("a linked folder gets the report into the repository (criterion 6)", "    here = os.path.realpath(folder)\n", "    here = os.path.abspath(folder)\n"),
    ("a file the tool did not write is replaced", '        if first.rstrip(b"\\r\\n") != FIRST_LINE.encode("utf-8"):\n', "        if False:\n"),
    ("a link as the report is written through", '    if os.path.islink(out):\n        raise Refused("--out is a link")\n', ""),
    ("a working file in the way is written over", 'with open(working, "xb") as stream:', 'with open(working, "wb") as stream:'),
    ("the report's file name is not checked", "    if not OUT_NAME_RE.match(name):\n", "    if False:\n"),
    ("the report holds the path of the repository",
     '"- Read: {len(repo.files)} files in the five areas.', '"- Read: {len(repo.files)} files in {repo.top}.'),
    ("a line with a backtick breaks out of its code", '    fence = "`" * (longest + 1)\n', '    fence = "`"\n'),
    ("an area with no impact does not say so (criterion 3)", '        if not affected:\n            lines += ["", "**No impact', '        if False:\n            lines += ["", "**No impact'),
    ("an area with no impact hides that files could not be traced (criteria 3, 4)", 'is not known." if untraced else "")]', 'is not known." if False else "")]'),
    ("evidence in the report has no line of the file (criterion 2)",
     'lines.append(f"  - {what}: {in_code(path)} line {line}: {in_code(text)}")', 'lines.append(f"  - {what}: {in_code(path)} line {line}")'),
    ("evidence in the report has no file (criterion 2)",
     'lines.append(f"  - {what}: {in_code(path)} line {line}: {in_code(text)}")', 'lines.append(f"  - {what}: line {line}: {in_code(text)}")'),
    ("the report leaves out the files that could not be traced (criterion 4)",
     "        for pile, _ in PILES:\n            mine = ", "        for pile, _ in PILES[:3]:\n            mine = "),
    ("the report leaves out how an area was checked (criterion 3)",
     '        lines.append(f"How this area was checked: ', '        lines.append(f"'),
    ("the report leaves out the release area (criterion 1)",
     "    for number, folder in enumerate(FOLDERS, start=1):\n        here = [item for item in out.items if item.file.area == folder]\n        lines += [\"\", f\"## {number}.",
     "    for number, folder in enumerate(FOLDERS[:4], start=1):\n        here = [item for item in out.items if item.file.area == folder]\n        lines += [\"\", f\"## {number}."),
    ("the report does not say that the counts are no estimate", "They are not an estimate.", "They count."),
    # ---- the trace back (stretch)
    ("the trace back stops at the first requirement", "                open_file(found, depth + 1)\n", "                pass\n"),
    # Not planted: "the trace back opens a requirement EVERY time it meets it". On a circle of marks that broken copy
    # never ends, so its tests cannot be run to a verdict. The bug below opens it once more and then stops.
    ("the trace back opens a requirement a second time when it meets it again",
     "        elif name in shown:\n", "        elif name in shown and depth > 3:\n"),
    ("the trace back counts a change as a name that leads nowhere",
     'count["stops"] += 0 if name.startswith("CHG-") else 1', 'count["stops"] += 1'),
    ("the trace back stops with an error at a requirement that cannot be read",
     "            if found.lines is None:\n                count", "            if False:\n                count"),
    ("the trace back runs out of room on a long chain",
     "    while waiting:\n        depth, names = waiting[-1]\n", "    while waiting:\n        depth, names = waiting[-1]\n        if depth > 900:\n            raise RecursionError()\n"),
    ("the trace back does not count a name that leads nowhere", 'count["stops"] += 0 if name.startswith("CHG-") else 1', 'count["stops"] += 0'),
    ("the trace back does not show the line of a step",
     '            lines.append(f"{pad}line {number}: {in_code(current.lines[number - 1].strip())}")\n', "            pass\n"),
    # ---- refusals
    ("a refusal shows characters that cannot be shown", 'last_words(f"REFUSED: {plain(str(error))}. Nothing was written.", 1)', 'last_words(f"REFUSED: {str(error)}. Nothing was written.", 1)'),
    ("a refusal ends with exit code 0", 'Nothing was written.", 1)', 'Nothing was written.", 0)'),
    ("a reader that stops reading gets a Python error", "    except BrokenPipeError:\n", "    except ZeroDivisionError:\n"),
    ("a report name that is a folder is not refused in words",
     '        if not os.path.isfile(out):\n            raise Refused("--out is there and is not a plain file")\n', ""),
    ("a bar in a file name breaks the table", '    return text.replace("|", "\\\\|")', "    return text"),
]


def main():
    with open(os.path.join(SKILL, T), encoding="utf-8") as f:
        source = f.read()
    with open(os.path.join(SKILL, "tests", "test_impact.py"), "rb") as f:
        tests_sha = hashlib.sha256(f.read()).hexdigest()
    print("Planted bugs: does the test set of the impact tool notice each one?")
    print("impact.py sha256 %s." % hashlib.sha256(source.encode("utf-8")).hexdigest())
    print("tests/test_impact.py sha256 %s." % tests_sha)
    print("Each bug is planted in a copy of the skill in a temporary folder. The real skill is not changed. Nothing is contacted.")
    print("'by a stated fact' counts the failing tests that compare what the tool did with a fact written in the test,")
    print("and that got as far as the comparison. A test that stopped with an error in the broken copy is not counted.")
    print("One test states no fact: it compares the kept report with a fresh one.")
    print("")
    clean, said, _, _ = run(None)
    print("  With no bug planted: %s" % ("every test passes (%s)" % said if clean else "THE TESTS FAIL (%s): nothing below means anything" % said))
    missed = weak = crashed = 0
    for number, (what, old, new) in enumerate(BUGS, 1):
        if source.count(old) != 1:
            print("  %2d. %s: COULD NOT BE PLANTED (the line to change is there %d times)" % (number, what, source.count(old)))
            missed += 1
            continue
        passed, said, failing, stopped = run(source.replace(old, new))
        missed += passed
        facts = [name for name in failing if name not in NOT_A_STATED_FACT]
        if passed:
            verdict = "NOT NOTICED: every test still passes"
        elif not facts:
            weak += 1
            verdict = "noticed ONLY by a test that states no fact (%d)" % len(failing)
        elif all(name in stopped for name in facts):
            crashed += 1
            verdict = "noticed by %d test(s), but only because the broken copy stops with an error" % len(failing)
        else:
            verdict = "noticed by %d test(s), %d of them by a stated fact" % (len(failing), len([n for n in facts if n not in stopped]))
        print("  %2d. %s: %s" % (number, what, verdict))
    print("")
    print("%d bugs planted. Noticed: %d. Not noticed, or not planted: %d." % (len(BUGS), len(BUGS) - missed, missed))
    print("Noticed only by a test that states no fact: %d." % weak)
    print("Noticed only because the broken copy stops with an error, so that no test reaches its comparison: %d." % crashed)
    print("What this shows: for these %d ways of breaking the program, a test fails. It does not show that no other way exists." % len(BUGS))
    return 1 if missed or not clean else 0


def run(source):
    folder = tempfile.mkdtemp(prefix="gtq-planted-")
    try:
        copy = os.path.join(folder, "skills", "ba-change-impact")
        shutil.copytree(SKILL, copy, ignore=shutil.ignore_patterns("__pycache__", ".claude"))
        shutil.copytree(CONTEXT, os.path.join(folder, "context", "impact"), ignore=shutil.ignore_patterns(".claude"))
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
        for top, names, files in os.walk(folder):
            os.chmod(top, 0o755)
        shutil.rmtree(folder, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
