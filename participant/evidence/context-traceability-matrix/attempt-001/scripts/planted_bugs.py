#!/usr/bin/env python3
"""Do the tests of the trace tool notice when a rule or a safeguard is taken out? For each line below, a COPY of
the skill (and of context/trace, which some tests read) is made in a temporary folder, one thing in the copy is
broken, and the copy's tests are run. A bug the tests do not notice is reported as NOT NOTICED. The real skill is
never changed. Nothing is contacted.

Three of the tests do not check a fact worked out beforehand: two read the tool's source, and one compares the
matrix kept beside the data with what the tool builds now (so it fails whenever the shop's page changes at all).
A bug that only those three notice is marked, so that it is plain which bugs are caught by a stated fact.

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
SKILL = os.path.join(PARTICIPANT, "skills", "context-traceability-matrix")
CONTEXT = os.path.join(PARTICIPANT, "context", "trace")
T = "trace.py"
NOT_A_STATED_FACT = ("test_it_loads_nothing_that_could_reach_another_system_or_read_a_clock",
                     "test_every_open_reads_and_the_one_write_makes_a_new_file_without_following_a_link",
                     "test_the_matrix_kept_beside_the_data_is_what_the_tool_builds_from_it_now")

PARENTS = '        self.parents = {i: [s for s in records[i]["from"] if s in records] for i in self.ids}\n'
TITLE = '        title = in_code(thread.records[i]["title"]).replace("|", "\\\\|")\n'
REACHED = '    reached = [start] if start.startswith("INT-") else thread.reached_by[start]\n'

BUGS = [
    # ---- criterion 1: links are identifiers, not titles
    ("two records with the same title are joined (criterion 1)", PARENTS,
     PARENTS + '        for i in self.ids:\n            self.parents[i] += [o for o in self.ids if o not in self.parents[i] '
     'and records[o]["title"] == records[i]["title"] and stage_of(o) < stage_of(i)]\n'),
    ("an identifier written in a title is taken as a link (criterion 1)", PARENTS,
     PARENTS + '        for i in self.ids:\n            self.parents[i] += [o for o in re.findall(r"[A-Z]{3}-[0-9]+", records[i]["title"]) '
     'if o in records and o not in self.parents[i] and stage_of(o) < stage_of(i)]\n'),
    ("a \"from\" that is not an identifier is not checked (criterion 1)",
     '                an_id(source, f"a \\"from\\" of {record_id}")\n', ''),
    # ---- criteria 2 and 3: the stages and the gaps
    ("an empty cell is left blank (criterion 3)", 'GAP = "**GAP**"', 'GAP = ""'),
    ("a missing outcome is not named as a gap (criteria 2, 3)",
     "for prefix in PREFIXES[1:] if not self.cell(intent, prefix)]", "for prefix in PREFIXES[1:5] if not self.cell(intent, prefix)]"),
    ("a cell lists only what is linked straight to the intent (criterion 2)",
     "        return self.of_stage(self.after[intent], prefix)", "        return self.of_stage(self.children[intent], prefix)"),
    ("a record with two sources is followed through the first one only",
     "            for parent in self.parents[i]:\n                found.add(parent)",
     "            for parent in self.parents[i][:1]:\n                found.add(parent)"),
    # ---- criterion 4 and the orphans
    ("an intent with no test is not reported (criterion 4)",
     '        return [intent for intent in self.intents if not self.cell(intent, "TST")]', "        return []"),
    ("a test with no intent is not reported (criterion 4)",
     '        return [i for i in self.of_stage(self.ids, "TST") if not self.reached_by[i]]', "        return []"),
    ("an intent is said to have no test unless a test is linked straight to it (criterion 4)",
     '        return [intent for intent in self.intents if not self.cell(intent, "TST")]',
     '        return [intent for intent in self.intents if not self.of_stage(self.children[intent], "TST")]'),
    ("an orphan outcome is not found",
     '        return [i for i in self.ids if not i.startswith("INT-") and not self.reached_by[i]]',
     '        return [i for i in self.ids if not i.startswith(("INT-", "OUT-")) and not self.reached_by[i]]'),
    ("only a record that comes from nothing is an orphan, not one under an orphan",
     '        return [i for i in self.ids if not i.startswith("INT-") and not self.reached_by[i]]',
     '        return [i for i in self.ids if not i.startswith("INT-") and not self.parents[i]]'),
    ("the orphans of a stage are listed in the order of the file (criterion 7)",
     "                here = thread.of_stage(thread.orphans(), prefix)",
     "                here = [i for i in thread.records if i in thread.orphans() and i.startswith(prefix)]"),
    ("build prints only the first orphan",
     '    orphans = [f"{i} ({NAME[i[:3]]})" for i in thread.orphans()]', '    orphans = [f"{i} ({NAME[i[:3]]})" for i in thread.orphans()][:1]'),
    ("the orphans list leaves out tests and outcomes",
     "            for prefix in PREFIXES[1:]:\n                here", "            for prefix in PREFIXES[1:4]:\n                here"),
    # ---- broken links
    ("a broken link is not reported",
     '        self.broken = [(i, s) for i in self.ids for s in in_order(records[i]["from"]) if s not in records]', "        self.broken = []"),
    ("the page does not say at the top that a link is broken", "    if thread.broken:\n        one = ", "    if False:\n        one = "),
    # ---- dead ends
    ("an outcome after a record saves it from being a dead end", "                wanted = PREFIXES[stage + 1:5]", "                wanted = PREFIXES[stage + 1:6]"),
    ("an implementation with no test is not a dead end", "            if 1 <= stage <= 3:", "            if 1 <= stage <= 2:"),
    # Not planted: judging a dead end by the next step only. It cannot change the result: links only go forward, so
    # the first step towards any later work item, implementation or test is itself one of those.
    ("a decision is a dead end unless a test is after it, whatever was built",
     "                wanted = PREFIXES[stage + 1:5]", "                wanted = PREFIXES[4:5]"),
    # ---- links that skip a stage
    ("for an outcome the test stage is counted as skipped",
     '                    between = [prefix for prefix in between if prefix != "TST"]', "                    between = list(between)"),
    ("a link that skips a stage is not reported",
     "                if between:\n                    found.append((i, parent,", "                if False:\n                    found.append((i, parent,"),
    # ---- outcomes that rest on untested work
    ("an outcome on untested work is not reported", "            bare = [i for i in built if self.untested(i)]", "            bare = []"),
    ("an outcome with nothing built behind it is not reported", "            if not built or bare:", "            if bare:"),
    ("any test in the data counts as a test of every implementation",
     '        return not self.of_stage(self.after[implementation], "TST")', '        return not self.of_stage(self.ids, "TST")'),
    ("a test with nothing built behind it is not reported",
     '        return [i for i in self.of_stage(self.ids, "TST") if not self.of_stage(self.before[i], "IMP")]', "        return []"),
    # Not planted: looking only at a test's direct sources for an implementation. It cannot change the result: no
    # stage lies between implementation and test, so an implementation behind a test is always a direct source.
    ("an orphan test is never said to have nothing built behind it",
     '        return [i for i in self.of_stage(self.ids, "TST") if not self.of_stage(self.before[i], "IMP")]',
     '        return [i for i in self.of_stage(self.ids, "TST") if self.reached_by[i] and not self.of_stage(self.before[i], "IMP")]'),
    # ---- criteria 5 and 6: the traces
    ("the backward trace follows the first source only (criterion 5)",
     "lambda i: in_order(thread.parents[i]), missing)", "lambda i: in_order(thread.parents[i])[:1], missing)"),
    ("the backward trace names the first intent only (criterion 5)", REACHED,
     '    reached = [start] if start.startswith("INT-") else thread.reached_by[start][:1]\n'),
    ("the backward trace gives an orphan the first intent in the data (criterion 5)", REACHED,
     '    reached = [start] if start.startswith("INT-") else (thread.reached_by[start] or thread.intents[:1])\n'),
    ("the forward trace says it reaches every test in the data (criterion 6)",
     '    tests = thread.of_stage(thread.after[start], "TST")', '    tests = thread.of_stage(thread.ids, "TST")'),
    ("the forward trace reaches no outcome (criterion 6)",
     '    outcomes = thread.of_stage(thread.after[start], "OUT")', "    outcomes = []"),
    ("a trace writes a file", '    an_id(args.id, "--id")\n', '    open(args.data + ".seen", "w").close()\n    an_id(args.id, "--id")\n'),
    ("an --id that is not in the data is not refused",
     '    if args.id not in records:\n        alike = ', '    if False:\n        alike = '),
    ("an --id that is the same number written another way gets no hint", 'if alike else ""))', 'if False else ""))'),
    ("a record already shown in a trace is opened again", "        if again:\n            return", "        if False:\n            return"),
    ("the forward trace does not say where a thread stops", "if record_id in dead else []", "if False else []"),
    ("the forward trace does not say what is shared with another intent", '    if shared:\n        lines.append("Reached', '    if False:\n        lines.append("Reached'),
    ("the backward trace does not say where a link is broken", "                 for i, source in thread.broken if i == record_id]", "                 for i, source in thread.broken if False]"),
    ("the backward trace says of an intent that it 'comes from no record'",
     '        if not thread.parents[record_id] and not record_id.startswith("INT-"):', "        if not thread.parents[record_id]:"),
    ("the forward trace works the dead ends out again for every record it shows",
     "    dead = dict(thread.dead_ends())\n\n    def missing(record_id):\n", "    def missing(record_id):\n        dead = dict(thread.dead_ends())\n"),
    ("the forward trace from a record that is not an intent does not say which intents reach it",
     '    if not start.startswith("INT-"):\n        reached = thread.reached_by[start]', '    if False:\n        reached = thread.reached_by[start]'),
    # ---- criterion 7: the same page every time
    ("identifiers are ordered as text, so INT-10 comes before INT-9 (criterion 7)",
     "    return (PREFIXES.index(prefix), int(number), number)", "    return (PREFIXES.index(prefix), number)"),
    ("records are listed in the order of the file (criterion 7)", "        self.ids = in_order(records)", "        self.ids = list(records)"),
    ("the page carries today's date (criterion 7)",
     '    lines = [FIRST_LINE, "", "# Traceability matrix", ""]', '    lines = [FIRST_LINE, "", "# Traceability matrix", "", __import__("time").strftime("%Y-%m-%d"), ""]'),
    ("the page carries the full path of the data file",
     "        text = matrix_text(thread, os.path.basename(args.data), data_sha)", "        text = matrix_text(thread, args.data, data_sha)"),
    ("the fingerprint build prints is not that of the page", "sha256 {hashlib.sha256(text.encode()).hexdigest()}", "sha256 {data_sha}"),
    ("the data fingerprint on the page is not a sha256 of the file", "    return records, hashlib.sha256(raw).hexdigest()", "    return records, hashlib.sha256(raw[:-1]).hexdigest()"),
    ("what build prints leaves out the findings themselves", '        lines += [f"  {line}" for line in found]\n', ""),
    # ---- what is refused
    ("the same identifier twice: the later record wins", "            if record_id in records:\n                raise Refused", "            if False:\n                raise Refused"),
    ("INT-1 and INT-01 are accepted side by side",
     "            if sort_key(record_id)[:2] in numbers:\n                raise Refused", "            if False:\n                raise Refused"),
    ("a broken link to a number written another way is joined to that record after all", PARENTS,
     '        alike = {sort_key(i)[:2]: i for i in self.ids}\n        self.parents = {i: [alike[sort_key(s)[:2]] for s in records[i]["from"] '
     'if sort_key(s)[:2] in alike] for i in self.ids}\n'),
    ("a broken link to a number written another way does not say so",
     'if sort_key(source)[:2] in alike else "")', 'if False else "")'),
    ("a link to a later stage is not refused (the broken copy then stops with an error)", "                if stage_of(source) >= stage_of(record_id):", "                if stage_of(source) == stage_of(record_id):"),
    ("a link to a record of the same stage is accepted", "                if stage_of(source) >= stage_of(record_id):", "                if stage_of(source) > stage_of(record_id):"),
    ("the same source twice is accepted", "                if source in sources:\n                    raise Refused", "                if False:\n                    raise Refused"),
    ("an unknown part of a record is ignored", '            if set(record) != {"id", "title", "from"}:', '            if not {"id", "title", "from"} <= set(record):'),
    ("a name there twice in one record: the later value wins", "object_pairs_hook=no_repeats", "object_pairs_hook=dict"),
    ("a json block opened another way is silently skipped",
     '        elif jsonish:\n            raise Refused(f"line {number} has a fence mark and the word json but', '        elif False:\n            raise Refused(f"line {number} has a fence mark and the word json but'),
    ("a json block inside another fenced block is silently skipped",
     '            if jsonish:\n                raise Refused(f"line {number} has a fence mark and the word json, inside the fenced', '            if False:\n                raise Refused(f"line {number} has a fence mark and the word json, inside the fenced'),
    ("a json block inside a comment is silently skipped",
     '            if jsonish:\n                raise Refused(f"line {number} has a fence mark and the word json, inside the comment', '            if False:\n                raise Refused(f"line {number} has a fence mark and the word json, inside the comment'),
    ("other fenced blocks are not followed, so an example inside one is read as data",
     "        elif fence:\n            other = ", "        elif False:\n            other = "),
    ("comments are not followed, so an example inside one is read as data",
     '        elif "<!--" in line.rsplit("-->", 1)[-1]:', "        elif False:"),
    ("a comment that closes and opens again on one line is taken as closed",
     'comment = number if "<!--" in line.rsplit("-->", 1)[-1] else 0', "comment = 0"),
    ("a fence line with a word after it closes a fenced block",
     "len(fence.group(1)) >= other[1] and not fence.group(2).strip():", "len(fence.group(1)) >= other[1]:"),
    ("a file that starts with a byte-order mark loses its first block without a word",
     '    if text.startswith("\\ufeff"):\n        raise Refused', '    if False:\n        raise Refused'),
    ("a data file with any name is accepted, and its name goes on the page",
     "    if not PLAIN_NAME.match(os.path.basename(args.data)):", "    if False:"),
    # Not planted: reading a data file that is a pipe. The test of it would wait for ever instead of failing.
    ("a json block that is never closed is silently dropped", "    if inside is not None:\n        raise Refused", "    if False:\n        raise Refused"),
    ("a data file with no record is accepted", "    if not records:\n        raise Refused", "    if False:\n        raise Refused"),
    ("the cap on records is not applied", "MAX_RECORDS = 2000", "MAX_RECORDS = 20000"),
    ("the cap on a title's length is not applied", "MAX_TEXT = 200", "MAX_TEXT = 2000"),
    ("the cap on the size of the data file is not applied", "MAX_BYTES = 2_000_000", "MAX_BYTES = 200_000_000"),
    ("an identifier may have any number of digits", "([0-9]{1,6})\\Z", "([0-9]+)\\Z"),
    ("a title may hold a line break or a hidden character", '        if unicodedata.category(char) in ("Cc",', '        if False and unicodedata.category(char) in ("Cc",'),
    ("a title may begin or end with a space", "    if not value or value != value.strip():", "    if not value:"),
    # ---- where the page is written
    ("a file the tool did not write is written over", '        if first != (FIRST_LINE + "\\n").encode():', "        if False:"),
    ("a file that only begins like the tool's own is written over",
     '        if first != (FIRST_LINE + "\\n").encode():', "        if not first.startswith(FIRST_LINE.encode()):"),
    ("--out that is a link is accepted", '    if kind == "link":\n        raise Refused', "    if False:\n        raise Refused"),
    ("--out that is a folder is refused, but not as 'not a plain file'", '    if kind == "other":\n        raise Refused', "    if False:\n        raise Refused"),
    ("--out that is the data file is accepted when it starts like the tool's own page",
     "    if os.path.exists(data_path) and os.path.exists(out) and os.path.samefile(out, data_path):", "    if False:"),
    ("--out is compared with the data file by name, so a hard link to it is accepted",
     "    if os.path.exists(data_path) and os.path.exists(out) and os.path.samefile(out, data_path):",
     "    if os.path.realpath(out) == os.path.realpath(data_path):"),
    ("--out that cannot be looked at gives a traceback, not a refusal",
     '        except OSError as error:\n            raise Refused(f"--out cannot be looked at', '        except ZeroDivisionError as error:\n            raise Refused(f"--out cannot be looked at'),
    ("a working file in the way is not named in the refusal",
     '        except FileExistsError:\n            raise Refused(f"a file named', '        except ZeroDivisionError:\n            raise Refused(f"a file named'),
    ("--out may have any name", 'r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}\\.md\\Z"', 'r".*"'),
    ("a missing folder for --out is not named as the reason", "    if not os.path.isdir(folder):\n        raise Refused", "    if False:\n        raise Refused"),
    ("the working file is written through if it is already there",
     "os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)", "os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o644)"),
    ("a failed swap leaves the working file behind",
     "        try:\n            os.unlink(temporary)\n        except OSError:\n            pass\n        raise", "        raise"),
    ("a page that cannot be written gives a traceback, not a refusal",
     '        except OSError as error:\n            raise Refused(f"the matrix could not be written', '        except ZeroDivisionError as error:\n            raise Refused(f"the matrix could not be written'),
    ("a data file that cannot be read gives a traceback, not a refusal",
     '    except OSError as error:\n        raise Refused(f"the data file cannot be read', '    except ZeroDivisionError as error:\n        raise Refused(f"the data file cannot be read'),
    # ---- other people's text
    ("a title is put on the page as it is, not as code", TITLE, '        title = thread.records[i]["title"]\n'),
    ("a | in a title is not escaped, so it makes a new cell", TITLE, '        title = in_code(thread.records[i]["title"])\n'),
    ("a title in a trace is shown as it is, not as code",
     '        title = in_code(thread.records[record_id]["title"])', '        title = thread.records[record_id]["title"]'),
    ("a bad identifier is repeated in full in the refusal", "shown = in_code(value[:40])", "shown = in_code(value)"),
    ("a name from the data is repeated in a refusal even when it cannot be shown",
     "    return in_code(text[:40]) if text and text.isprintable() else", "    return in_code(text[:40]) if True else"),
    ("a refusal may run over several lines", 'say(f"REFUSED: {plain(str(error))}.', 'say(f"REFUSED: {error}.'),
    ("no screen at all stops the tool", "    if sys.stdout is None:\n        return\n", ""),
    ("one of a thing is written as many: '1 work items'", "{NAME[prefix] if number == 1 else PLURAL[prefix].lower()}", "{PLURAL[prefix].lower()}"),
    ("with no intent in the data the page does not say why the matrix has no row",
     '    if not thread.intents:\n        lines += ["There is no intent', '    if False:\n        lines += ["There is no intent'),
    ("-h prints a page of help instead of one REFUSED line",
     'parser = Parser(prog="trace.py", allow_abbrev=False, add_help=False)', 'parser = Parser(prog="trace.py", allow_abbrev=False)'),
    ("'a intent', 'a outcome', 'a implementation'", 'return ("an " if word[0] in "aeiou" else "a ") + word', 'return "a " + word'),
    ("a screen that cannot show a character stops the tool",
     '    print(text.encode(encoding, errors="backslashreplace").decode(encoding))', "    print(text)"),
]


def main():
    with open(os.path.join(SKILL, T), encoding="utf-8") as f:
        source = f.read()
    with open(os.path.join(SKILL, "tests", "test_trace.py"), "rb") as f:
        tests_sha = hashlib.sha256(f.read()).hexdigest()
    print("Planted bugs: does the test set of the trace tool notice each one?")
    print("trace.py sha256 %s." % hashlib.sha256(source.encode("utf-8")).hexdigest())
    print("tests/test_trace.py sha256 %s." % tests_sha)
    print("Each bug is planted in a copy of the skill in a temporary folder. The real skill is not changed. Nothing is contacted.")
    print("'by a stated fact' counts the failing tests that compare what the tool did with a fact written in the test,")
    print("and that got as far as the comparison. A test that stopped with an error in the broken copy is not counted.")
    print("Three tests do not: two read the tool's source, one compares the kept matrix with a fresh build.")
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
        copy = os.path.join(folder, "skills", "context-traceability-matrix")
        shutil.copytree(SKILL, copy, ignore=shutil.ignore_patterns("__pycache__", ".claude"))
        shutil.copytree(CONTEXT, os.path.join(folder, "context", "trace"), ignore=shutil.ignore_patterns(".claude"))
        if source is not None:
            with open(os.path.join(copy, T), "w", encoding="utf-8") as f:
                f.write(source)
        done = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", os.path.join(copy, "tests")], capture_output=True, text=True, cwd=copy)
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
