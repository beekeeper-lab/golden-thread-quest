#!/usr/bin/env python3
"""Do the tests of the quality-analysis check notice when one of its rules is taken out? For each line below, a
COPY of the skill (and of context/nfr, which four tests read) is made in a temporary folder, one thing in the
copy is broken, and the copy's tests are run. A bug the tests do not notice is reported as NOT NOTICED. The real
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
SKILL = os.path.join(PARTICIPANT, "skills", "ba-nonfunctional-analysis")
CONTEXT = os.path.join(PARTICIPANT, "context", "nfr")
T = "nfr.py"

BUGS = [
    # ---- criterion 1: every area has an entry
    ("an area with no heading is accepted", "        if name not in sections:\n            problems.append(", "        if False:\n            problems.append("),
    ("an area with a heading and no entry is accepted", "        if not mine:\n", "        if False:\n"),
    ("a heading that is not an area is accepted", "            elif current not in names and current not in CLOSING:\n", "            elif False:\n"),
    ("the same heading twice is accepted", "            if current in sections:\n", "            if False:\n"),
    ("an entry under another area's heading is accepted", "            if entry.code != code:\n", "            if False:\n"),
    ("entry numbers need not run 1, 2, 3", "            elif entry.number != place:\n", "            elif False:\n"),
    ("an entry under a closing section is accepted", '            problems.append((entry.line, "%s is under \'%s\', which is not an area" % (entry.id, name)))\n', "            pass\n"),
    ("a heading with an unknown kind is passed over in silence", "            if not match or match.group(3) not in KINDS:\n                problems.append(", "            if not match or match.group(3) not in KINDS:\n                (lambda *a: None)("),
    ("a kind in small letters is read", "            if not match or match.group(3) not in KINDS:", "            if not match or match.group(3).upper() not in KINDS:"),
    # ---- criterion 2: a measure, a limit or a testable condition
    ("a requirement needs no See line", '    "REQUIREMENT": ("Requirement", "Do", "See", "Tied to", "Tester verifies"),', '    "REQUIREMENT": ("Requirement", "Do", "Tied to", "Tester verifies"),'),
    ("a requirement needs no Do line", '    "REQUIREMENT": ("Requirement", "Do", "See", "Tied to", "Tester verifies"),', '    "REQUIREMENT": ("Requirement", "See", "Tied to", "Tester verifies"),'),
    ("a missing line is accepted", "        if name not in entry.fields:\n", "        if False:\n"),
    ("an empty line is accepted", "        elif not entry.fields[name]:\n", "        elif False:\n"),
    ("a line the kind does not take is accepted", '        if name not in wanted and name != "Note":\n', "        if False:\n"),
    ("a Note line is refused", '        if name not in wanted and name != "Note":\n', "        if name not in wanted:\n"),
    ("the same line twice is accepted", "            elif match.group(1) in entry.fields:\n", "            elif False:\n"),
    ("a dash line that is not a field is passed over", "            if not match:\n                problems.append((at, \"%s: a line", "            if False:\n                problems.append((at, \"%s: a line"),
    ("vague words are not looked for", '    for name in ("Requirement", "See"):\n        for word in vague_in(', '    for name in ():\n        for word in vague_in('),
    ("vague words are looked for in the See line only", '    for name in ("Requirement", "See"):\n        for word in vague_in(', '    for name in ("See",):\n        for word in vague_in('),
    ("vague words are looked for in the Requirement line only", '    for name in ("Requirement", "See"):\n        for word in vague_in(', '    for name in ("Requirement",):\n        for word in vague_in('),
    ("vague words are also looked for in the Do line", '    for name in ("Requirement", "See"):\n        for word in vague_in(', '    for name in ("Requirement", "Do", "See"):\n        for word in vague_in('),
    ("a vague word in capitals is missed", "    low = text.lower()\n", "    low = text\n"),
    ("a vague word inside another word is found", 'r"(?<![a-z0-9])" + re.escape(word) + r"(?![a-z0-9])"', "re.escape(word)"),
    ("a hyphen hides a vague word", 'r"(?<![a-z0-9])" + re.escape(word) + r"(?![a-z0-9])"', 'r"(?<![a-z0-9-])" + re.escape(word) + r"(?![a-z0-9-])"'),
    ("the checklist's vague words are not put in small letters", "vague += [w.strip().lower() for w in", "vague += [w.strip() for w in"),
    ("the vague words are not read from the checklist", '        if line.startswith("Vague words: "):\n            vague +=', '        if line.startswith("Vague words: "):\n            vague = ["fast", "secure", "quickly", "reliable", "user-friendly", "easy"] or'),
    # ---- criterion 3: a not-applicable gives a reason
    ("'out of scope' is a reason", '        if get("Reason") and len(set(fold(get("Reason")).split())) < REASON_WORDS:\n', "        if False:\n"),
    ("a reason of marks only is a reason", '        if get("Reason") and len(set(fold(get("Reason")).split())) < REASON_WORDS:\n', '        if fold(get("Reason")) and len(set(fold(get("Reason")).split())) < REASON_WORDS:\n'),
    ("the same word said eight times is a reason", 'len(set(fold(get("Reason")).split())) < REASON_WORDS', 'len(fold(get("Reason")).split()) < REASON_WORDS'),
    ("a reason of seven words is enough", "REASON_WORDS = 8 ", "REASON_WORDS = 7 "),
    ("a reason needs nine words", "REASON_WORDS = 8 ", "REASON_WORDS = 9 "),
    ("a not-applicable needs no Reason line", '    "NOT APPLICABLE": ("Reason",),', '    "NOT APPLICABLE": (),'),
    # ---- criterion 4: an unknown number is a question with an owner
    ("a number typed into the gap is accepted", '        if get("Requirement") and GAP not in get("Requirement"):\n', "        if False:\n"),
    ("a gap in a requirement is accepted", "            if GAP in get(name):\n", "            if False:\n"),
    ("a gap in a requirement is looked for in its Requirement line only", '        for name in ("Requirement", "Do", "See"):\n            if GAP', '        for name in ("Requirement",):\n            if GAP'),
    ("a gap needs no Question line", '    "NUMBER NOT KNOWN": ("Requirement", "Question", "Owner", "Tied to", "Tester verifies"),', '    "NUMBER NOT KNOWN": ("Requirement", "Owner", "Tied to", "Tester verifies"),'),
    ("a gap needs no Owner line", '    "NUMBER NOT KNOWN": ("Requirement", "Question", "Owner", "Tied to", "Tester verifies"),', '    "NUMBER NOT KNOWN": ("Requirement", "Question", "Tied to", "Tester verifies"),'),
    ("a question need not ask", '        if get("Question") and not get("Question").endswith("?"):\n', "        if False:\n"),
    ("an owner may be a name", '        if get("Owner") and not (OWNER.match(get("Owner")) and len(get("Owner")) >= 7):\n', "        if False:\n"),
    ("an owner may be written with capitals", """ROLE_WORD = r"(?:[a-z][a-z'-]*|[A-Z]{2,5})\"""", """ROLE_WORD = r"(?:[A-Za-z][a-z'-]*|[A-Z]{2,5})\""""),
    ("an owner of one letter is a role", 'and len(get("Owner")) >= 7):', 'and len(get("Owner")) >= 1):'),
    ("anything may follow the owner's role", '(?: %s){0,5}$" % (ROLE_WORD, ROLE_WORD))', '(?: %s){0,5}" % (ROLE_WORD, ROLE_WORD))'),
    ("an abbreviation is not a role", "|[A-Z]{2,5})", "|[A-Z]{9})"),
    ("a number beside the gap is accepted", '        if BESIDE_GAP.search(get("Requirement")):\n', "        if False:\n"),
    ("a number before the gap is accepted", 'BESIDE_GAP = re.compile(r"[0-9][^\\s\\[]*\\s*\\[not known\\]|\\[not known\\]\\s*[0-9]")', 'BESIDE_GAP = re.compile(r"\\[not known\\]\\s*[0-9]")'),
    ("two gaps in one entry are counted as one", '    marks = sum(e.fields.get("Requirement", "").count(GAP) for e in gaps)', '    marks = sum(1 for e in gaps if GAP in e.fields.get("Requirement", ""))'),
    # ---- criterion 5: tied to the story's criteria or flagged as new
    ("a criterion the story does not have is accepted", "            if part not in criteria:\n", "            if False:\n"),
    ("any words are accepted in a Tied to line", "            if not AC.match(part):\n", "            if False:\n"),
    ("NEW in small letters is accepted", '    if tied and tied != "NEW":\n', '    if tied and tied.upper() != "NEW":\n'),
    ("only the first criterion of a Tied to line is looked up", '        for part in tied.split(", "):\n            if not AC.match(part):', '        for part in tied.split(", ")[:1]:\n            if not AC.match(part):'),
    ("the count of NEW is the count of all", '    new = sum(1 for e in tied if e.fields["Tied to"] == "NEW")', "    new = len(tied)"),
    ("criteria nothing bears on are not reported", '    unused = [c for c in criteria if c not in used]', "    unused = []"),
    # ---- criterion 6: the story is not said again
    ("a criterion said again is accepted", '    if fold(get("Requirement")) and fold(get("Requirement")) in [fold(c) for c in criteria.values()]:\n', "    if False:\n"),
    ("capitals hide a criterion said again", 'return " ".join(re.sub(r"[^a-z0-9 ]", " ", text.lower()).split())', 'return " ".join(re.sub(r"[^A-Za-z0-9 ]", " ", text).split())'),
    # ---- criterion 7: which requirements a tester must verify
    ("'no' without saying who is accepted", '    if verifies and verifies != "yes" and not re.match(r"^no\\. \\S.{5,}$", verifies):\n', "    if False:\n"),
    ("the tester table may disagree with an entry", "            elif rows[entry.id][1:] != want:\n", "            elif False:\n"),
    ("the tester table's 'who' is not compared", '"yes" if verifies == "yes" else "no", "" if verifies == "yes" else verifies[4:].strip())\n            if entry.id not in rows:', '"yes" if verifies == "yes" else "no", rows.get(entry.id, ("", "", "", ""))[3])\n            if entry.id not in rows:'),
    ("a row missing from the tester table is accepted", '            if entry.id not in rows:\n                problems.append((start, "the tester table has no row', '            if entry.id not in rows:\n                (lambda *a: None)((start, "the tester table has no row'),
    ("a row too many in the tester table is accepted", "            if name not in [e.id for e in need]:\n", "            if False:\n"),
    ("the same row twice in the tester table is accepted", '            elif match.group(1) in rows:\n                problems.append((at, "the tester table has %s twice"', '            elif False:\n                problems.append((at, "the tester table has %s twice"'),
    ("the count line is not compared", "        if len(said) != 1 or len(counts) != 1 or (int(counts[0].group(1)), int(counts[0].group(2))) != (yes, len(need) - yes):\n", "        if False:\n"),
    ("the tester section may be missing", "    if CLOSING[0] not in sections:\n        problems.append(", "    if CLOSING[0] not in sections:\n        (lambda *a: None)("),
    ("the questions table may disagree with an entry", '            elif rows[entry.id][1:] != (entry.fields.get("Question", ""), entry.fields.get("Owner", "")):\n', "            elif False:\n"),
    ("the questions table's owner is not compared", '            elif rows[entry.id][1:] != (entry.fields.get("Question", ""), entry.fields.get("Owner", "")):\n', '            elif rows[entry.id][1] != entry.fields.get("Question", ""):\n'),
    ("a question missing from the table is accepted", '            if entry.id not in rows:\n                problems.append((start, "the questions table has no row', '            if entry.id not in rows:\n                (lambda *a: None)((start, "the questions table has no row'),
    ("a question too many in the table is accepted", "            if name not in [e.id for e in gaps]:\n", "            if False:\n"),
    ("the questions section may be missing", "    if CLOSING[1] not in sections:\n        problems.append(", "    if CLOSING[1] not in sections:\n        (lambda *a: None)("),
    ("the count of what a tester verifies is the count of all", '    yes = sum(1 for e in need if e.fields["Tester verifies"] == "yes")\n    out.append("A tester verifies', '    yes = len(need)\n    out.append("A tester verifies'),
    # ---- the report and the program
    ("problems give exit code 0", "    return 2 if problems else 0\n", "    return 0\n"),
    ("a pass is printed whatever was found", '    out.append("CHECK PASSED. 0 problems." if not problems else', '    out.append("CHECK PASSED. 0 problems." if True else'),
    ("what the check cannot tell is said only on a pass", '    out += ["What this check cannot tell:', '    out += [] if problems else ["What this check cannot tell:'),
    ("all problems are printed, however many", "    for line, text in problems[:MAX_PROBLEMS]:\n", "    for line, text in problems:\n"),
    ("a requirement with a See and no Do is counted as having both", '    both = sum(1 for e in reqs if e.fields.get("Do") and e.fields.get("See"))', '    both = sum(1 for e in reqs if e.fields.get("See"))'),
    ("a story with no criterion is read", "    if not criteria:\n", "    if False:\n"),
    ("a criterion twice in the story is read", "            if match.group(1) in criteria:\n", "            if False:\n"),
    ("a checklist with no area is read", "    if not areas:\n", "    if False:\n"),
    ("a checklist with no vague words is read", "    if not vague:\n", "    if False:\n"),
    ("an area twice in the checklist is read", "            if match.group(1) in [a[0] for a in areas] or match.group(2) in [a[1] for a in areas]:\n", "            if False:\n"),
    ("a link is followed", "        info = os.lstat(path)\n", "        info = os.stat(path)\n"),
    ("a folder is opened as a file", "    if not stat.S_ISREG(info.st_mode):\n", "    if False:\n"),
    ("a file of any size is read", "MAX_BYTES = 200_000", "MAX_BYTES = 2_000_000_000"),
    ("Windows line endings are read", '    if "\\r" in text or "\\x00" in text:\n', "    if False:\n"),
    ("a comment or a code fence is read like any line", '        if "<!--" in line or "-->" in line or line.lstrip().startswith(("```", "~~~")):\n', "        if False:\n"),
    ("a code fence is read like any line", 'or line.lstrip().startswith(("```", "~~~")):', "or False:"),
    ("an entry above the first area is passed over", '            if line.startswith("### "):\n                problems.append((at, "an entry heading is above', '            if False:\n                problems.append((at, "an entry heading is above'),
    ("loose text under an entry is passed over", "        elif entry is not None and line.strip():\n", "        elif False:\n"),
    ("a checklist row that cannot be read is passed over", '        if line.startswith("|") and not match and line != "| Code | Area | Ask |" and not line.startswith("|---"):\n', "        if False:\n"),
    ("a story row that cannot be read is passed over", '        if line.startswith("|") and not match and line != "| # | Criterion |" and not line.startswith("|---"):\n', "        if False:\n"),
    ("output that cannot be written ends in a Python error", "    except (OSError, ValueError):     #", "    except BrokenPipeError:     #"),
    ("output that cannot be written gives exit code 0", "    except Unwritable:\n        return 1\n", "    except Unwritable:\n        return 0\n"),
    ("a zero byte is read", '    if "\\r" in text or "\\x00" in text:\n', '    if "\\r" in text:\n'),
    ("a file of exactly the largest size is refused", "    if len(data) > MAX_BYTES:\n", "    if len(data) >= MAX_BYTES:\n"),
    ("a question mark anywhere will do", 'not get("Question").endswith("?"):', '"?" not in get("Question"):'),
    ("problems are not put in the order of their lines", "    problems.sort(key=lambda p: p[0])\n", ""),
    ("a problem is printed raw", '    return "".join(c if c.isprintable() else "?" for c in str(text))[:300]', "    return str(text)[:300]"),
    ("a problem is not cut short", '    return "".join(c if c.isprintable() else "?" for c in str(text))[:300]', '    return "".join(c if c.isprintable() else "?" for c in str(text))'),
    ("a line of spaces only is not empty", "                entry.fields[match.group(1)] = match.group(2).strip()\n", "                entry.fields[match.group(1)] = match.group(2)\n"),
    ("the count line may be there twice", "        if len(said) != 1 or len(counts) != 1 or", "        if len(counts) < 1 or"),
    ("a second count line that is not well formed is passed over", "        if len(said) != 1 or len(counts) != 1 or", "        if len(counts) != 1 or"),
    ("the same row twice in the questions table is accepted", '                problems.append((at, "the questions table has %s twice" % match.group(1)))\n', "                pass\n"),
    ("a questions row that cannot be read is passed over", '                problems.append((at, "a row of the questions table cannot be read"))\n', "                pass\n"),
    ("a tester row that cannot be read is passed over", '                problems.append((at, "a row of the tester table cannot be read"))\n', "                pass\n"),
    ("an entry number may start with 0", "-([1-9][0-9]?) · (.+)$", "-([0-9][0-9]?) · (.+)$"),
    ("a criterion of three digits is accepted", 'AC = re.compile(r"^AC-[0-9]{2}$")', 'AC = re.compile(r"^AC-[0-9]{2,3}$")'),
    ("two areas may share a name", " or match.group(2) in [a[1] for a in areas]:", ":"),
    ("the ties section may be missing", "    if TIES not in sections:\n        problems.append(", "    if TIES not in sections:\n        (lambda *a: None)("),
    ("a criterion with no row in the ties table is accepted", '            problems.append((start, "the ties table has no row for %s" % name))\n', "            pass\n"),
    ("a ties row is not compared with the entries", '        elif rows[name][1] != (", ".join(want[name]) or "none"):\n', "        elif False:\n"),
    ("a ties row for a criterion the story lacks is accepted", '            problems.append((rows[name][0], "the ties table has a row for %s, and the story has no %s" % (name, name)))\n', "            pass\n"),
    ("the same ties row twice is accepted", '            problems.append((at, "the ties table has %s twice" % match.group(1)))\n', "            pass\n"),
    ("a ties row that cannot be read is passed over", '            problems.append((at, "a row of the ties table cannot be read"))\n', "            pass\n"),
    ("the ties count line is not compared", "(int(counts[0].group(1)), int(counts[0].group(2))) != (len(tied) - new, new):", "False:"),
    ("the ties count line may be there twice", '    if len(said) != 1 or len(counts) != 1 or (int(counts[0].group(1)), int(counts[0].group(2))) != (len(tied) - new, new):', '    if len(counts) < 1 or (int(counts[0].group(1)), int(counts[0].group(2))) != (len(tied) - new, new):'),
    ("the ties count of NEW is not compared", "!= (len(tied) - new, new):", "[:1] != (len(tied) - new,):"),
    ("a not-applicable entry is counted among the ties", '    tied = [e for e in flat if e.kind != "NOT APPLICABLE" and e.fields.get("Tied to")]\n    want', '    tied = [e for e in flat if e.fields.get("Tied to") or e.kind == "NOT APPLICABLE"]\n    want'),
    ("an entry tied to two criteria is in the first row only", 'if name in e.fields["Tied to"].split(", ")]', 'if name == e.fields["Tied to"].split(", ")[0]]'),
    ("a fault in the tool ends in a Python error", "        except Exception as fault:  # the last net: one line, never a Python error\n", "        except KeyError as fault:\n"),
]


def main():
    with open(os.path.join(SKILL, T), encoding="utf-8") as f:
        source = f.read()
    with open(os.path.join(SKILL, "tests", "test_nfr.py"), "rb") as f:
        tests_sha = hashlib.sha256(f.read()).hexdigest()
    print("Planted bugs: does the test set of the quality-analysis check notice each one?")
    print("nfr.py sha256 %s." % hashlib.sha256(source.encode("utf-8")).hexdigest())
    print("tests/test_nfr.py sha256 %s." % tests_sha)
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
        copy = os.path.join(folder, "skills", "ba-nonfunctional-analysis")
        shutil.copytree(SKILL, copy, ignore=shutil.ignore_patterns("__pycache__", ".claude"))
        shutil.copytree(CONTEXT, os.path.join(folder, "context", "nfr"), ignore=shutil.ignore_patterns(".claude"))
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
