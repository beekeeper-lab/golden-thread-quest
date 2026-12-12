#!/usr/bin/env python3
"""Plant one deliberate fault at a time in a COPY of notes.py and see whether the tests notice.

    python3 -B planted_bugs.py            writes ../logs/planted-bugs.txt
    python3 -B planted_bugs.py --dry      prints the same text and writes nothing
    python3 -B planted_bugs.py --dry 2 3  only those bugs

The real tool is never changed: each bug is planted in a copy in a temporary folder, which is then removed.
"Noticed" means at least one test fails against the damaged copy.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
SKILL = os.path.join("skills", "scrum-release-notes")
DATA = os.path.join("context", "scrum", "release")

# number, group, what the damaged tool does, the text to find (once), what to put in its place
# Groups: G what earns an entry; E evidence files read strictly; D the data read strictly; C the check; W writing; H asking for help.
BUGS = [
    (1, 'G', 'accepts a test from any build',
     'if result.get("Build") != head["Build"]:', 'if False:'),
    (2, 'G', "accepts a test whose result is not 'passed'",
     'if result.get("Result") != "passed":', 'if False:'),
    (3, 'G', 'accepts a test result written for a different item',
     'if result.get("Item") != item["id"]:', 'if False:'),
    (4, 'G', 'no longer asks whether an item is in the release record',
     'if item["id"] not in released:\n        why.append', 'if False:\n        why.append'),
    (5, 'G', 'accepts a test result file that does not exist',
     'why.append("the test result file it names does not exist or cannot be read")', 'pass'),
    (6, 'G', 'accepts a test result named outside the evidence folder',
     'elif not EVIDENCE.match(path):', 'elif False:'),
    (7, 'G', 'no longer flags an item with no test result (it then stops on every run with the real data)',
     'if not path:\n        why.append("no test result")', 'if not path:\n        pass'),
    (8, 'G', 'no longer flags an item with no Subject and Change (it then stops on every run with the real data)',
     'if not subject or not change:', 'if False:'),
    (9, 'G', 'treats an item that is not done as done (with the real data such items reach the flagged list)',
     'if item["fields"]["State"] != "done":\n            left.append', 'if False:\n            left.append'),
    (10, 'G', 'leaves the known issues out of the notes',
     '["- %s (%s)" % (i["fields"]["Issue"], i["id"]) for i in issues], flagged)', '[], flagged)'),
    (11, 'G', 'builds each sentence from the title (its own title rule then flags every item)',
     'return "%s %s." % (subject, item["fields"]["Change"])', 'return item["title"] + "."'),
    (12, 'G', 'lets any character into a sentence',
     'if stranger(subject + change):', 'if False:'),
    (13, 'G', 'lets a Subject and Change of two sentences through',
     'if not one_sentence(sentence(item)):', 'if False:'),
    (14, 'G', 'lets a sentence that is the title through',
     'if is_title(sentence(item), item["title"]):', 'if False:'),
    (15, 'G', 'counts a one-word title found inside a sentence as the title',
     'return len(short) >= 3 and any(', 'return any('),
    (16, 'G', 'capitalises a Subject that has capitals of its own',
     'if subject.split(" ")[0].islower():', 'if True:'),
    (17, 'E', 'reads past a comment or code fence in a test result',
     'if any(hidden(line) for line in text.split("\\n")):', 'if False:'),
    (18, 'E', 'reads past a line it does not know in a test result',
     'if match and match.group(1) not in ("Item", "Build", "Result"):', 'if False:'),
    (19, 'E', 'reads past a line it cannot read in a test result',
     'elif line.startswith(("-", "#")) or ":" in line or line != line.strip() or stranger(line):', 'elif False:'),
    (20, 'E', 'takes the last of two lines of one name in a test result',
     'if match and match.group(1) in found:', 'if False:'),
    (21, 'E', 'reads past a second section in the release record',
     'if line[3:] != RECORD_ITEMS or inside:', 'if False:'),
    (22, 'E', 'reads past a comment or code fence in the release record',
     'if hidden(line):\n            raise Refused("the release record holds', 'if False:\n            raise Refused("the release record holds'),
    (23, 'E', 'reads past a line that is not an item in the release record',
     'if not match:\n                raise Refused("the release record has a line that is not an item: %s" % line)', 'if not match:\n                continue'),
    (24, 'E', 'accepts an item listed twice in the release record',
     'if match.group(1) in listed:', 'if False:'),
    (25, 'E', 'accepts a release record with no section of items',
     'if not inside:', 'if False:'),
    (26, 'E', 'accepts a release record for another release or build',
     'if top.get("Build") != head["Build"] or top.get("Release") != head["Release"]:', 'if False:'),
    (27, 'E', 'follows an evidence folder that is a link',
     'if os.path.islink(os.path.join(folder, "evidence")):', 'if False:'),
    (28, 'D', 'reads past a comment or code fence in the data',
     'if hidden(line):\n            raise Refused("the data holds', 'if False:\n            raise Refused("the data holds'),
    (29, 'D', 'reads past a section of the data it does not know',
     'if part == "other":', 'if False:'),
    (30, 'D', 'reads past a list line or heading that belongs to no item',
     'elif part != "head" and line.startswith(("-", "#")):', 'elif False:'),
    (31, 'D', 'reads past text inside a work item that is not one of its lines',
     'if line.strip() and not line.startswith("- "):', 'if False:'),
    (32, 'D', 'reads past a line it does not know at the top of the data',
     'if name not in HEAD:', 'if False:'),
    (33, 'D', 'takes the last of two lines of one name at the top of the data',
     'if name in head:', 'if False:'),
    (34, 'D', 'accepts a work item given twice',
     'if ids.count(one) > 1:', 'if False:'),
    (35, 'D', 'reads past a line it does not know on a work item',
     'if name not in ("State", "Subject", "Change", "Test result"):', 'if False:'),
    (36, 'D', 'accepts a State it does not know',
     'if item["fields"].get("State") not in STATES:', 'if False:'),
    (37, 'D', 'reads past a line it does not know on a known issue',
     'if name not in ("Issue", "Relates to"):', 'if False:'),
    (38, 'D', 'accepts a known issue that is not one plain sentence',
     'if not one_sentence(text_of) or stranger(text_of):', 'if False:'),
    (39, 'D', 'reads a data file that is not an ordinary file',
     'if not stat.S_ISREG(info.st_mode):', 'if False:'),
    (40, 'C', "has a check that no longer looks at an entry's state",
     'if item["fields"]["State"] != "done":\n            problems.append', 'if False:\n            problems.append'),
    (41, 'C', 'has a check that no longer follows the evidence links',
     'if not EVIDENCE.match(path) or os.path.islink(target) or not os.path.isfile(target):', 'if False:'),
    (42, 'C', "has a check that lets an entry borrow another item's test file",
     'if (proof.group(1), proof.group(2)) != (head["Release record"], item["fields"].get("Test result")):', 'if False:'),
    (43, 'C', 'has a check that no longer opens the evidence behind an entry',
     'for why in reasons(item, folder, head, released):\n                problems.append', 'for why in []:\n                problems.append'),
    (44, 'C', 'has a check that no longer compares an entry with its title',
     'if is_title(text, item["title"]):', 'if False:'),
    (45, 'C', 'has a check that no longer asks for one sentence',
     'if not one_sentence(text):', 'if False:'),
    (46, 'C', 'has a check that lets any character into an entry',
     'if stranger(text):', 'if False:'),
    (47, 'C', 'has a check that does not notice an Evidence line with no entry',
     'if PROOF.match(first):\n            problems.append', 'if False:\n            problems.append'),
    (48, 'C', 'has a check that does not notice an entry with no Evidence line',
     'elif not PROOF.match(second):', 'elif False:'),
    (49, 'C', 'has a check that does not notice an entry for an item the data does not have',
     'if item is None:', 'if False:'),
    (50, 'C', 'has a check that does not notice a missing section',
     'if name not in parts:', 'if False:'),
    (51, 'C', 'has a check that does not notice a section it does not know',
     'if name not in SECTIONS:', 'if False:'),
    (52, 'C', 'has a check that reads past a flagged line it cannot read',
     'if not FLAG.match(line):\n            problems.append("a line of the flagged list cannot be read: %s" % line)\n        else:\n            flagged.append(FLAG.match(line).group(1))', 'if FLAG.match(line):\n            flagged.append(FLAG.match(line).group(1))'),
    (53, 'C', 'has a check that does not notice a flagged item the data does not have',
     'if item_id not in by_id:', 'if False:'),
    (54, 'C', 'has a check that no longer catches an item in two lists',
     'if (entered + flagged).count(item_id) > 1:', 'if False:'),
    (55, 'C', 'has a check that does not notice a done item deleted from the notes altogether',
     'if done and item["id"] not in entered + flagged:', 'if False:'),
    (56, 'C', 'has a check that lets an item that is not done onto the flagged list',
     'if not done and item["id"] in flagged:', 'if False:'),
    (57, 'C', 'has a check that does not notice an item that is not done named in the notes',
     'elif not done and item["id"] not in entered and re.search(', 'elif False and re.search('),
    (58, 'C', 'has a check that no longer names a known issue missing from the notes',
     'problems.append("the known issue %s is not in the notes, in the data\'s words" % issue["id"])', 'pass'),
    (59, 'C', 'has a check that does not notice a known issue the data does not have',
     'for line in spare:  # a line', 'for line in []:  # a line'),
    (60, 'C', 'has a check that no longer compares the notes with the generated text',
     'if once != notes:', 'if False:'),
    (61, 'C', 'has a check that follows notes kept in another folder than the data',
     'if folder != os.path.dirname(os.path.abspath(args.data)):', 'if False:'),
    (62, 'C', 'has a check that ends with a passing exit code when it found problems',
     'return 2 if problems else 0', 'return 0'),
    (63, 'W', 'writes over the data file itself',
     'if os.path.samefile(out, args.data):', 'if False:'),
    (64, 'W', 'writes over a file that is not release notes for this release',
     'if read(out, "notes").split("\\n")[0] != text.split("\\n")[0]:', 'if False:'),
    (65, 'W', "writes notes into another folder than the data's",
     'if os.path.dirname(out) != os.path.dirname(os.path.abspath(args.data)):', 'if False:'),
    (66, 'W', 'writes through a link named by --out',
     'if os.path.islink(out) or not os.path.isfile(out):', 'if False:'),
    (67, 'W', 'writes notes too large for itself to read back',
     'if len(text.encode("utf-8")) > MAX_BYTES:', 'if False:'),
    (68, 'W', "puts the data file's name into the notes",
     '"Made up. Generated by notes.py from the release data for %s. Do not edit this file by hand:" % head["Build"],', '"Made up. Generated by notes.py from %s for %s. Do not edit this file by hand:" % (os.path.basename(data_path), head["Build"]),'),
    (69, 'W', 'names the items that are not done at the end of the notes',
     'return "\\n".join(out), head, items, issues', 'return "\\n".join(out + ["## Left out", ""] + left + [""]), head, items, issues'),
    (72, 'D', "titles the notes 'the shop' whatever product the data names",
     'out = ["%s: %s, release %s" % (TOP, head["Product"], head["Release"]), "",', 'out = ["%s: the shop, release %s" % (TOP, head["Release"]), "",'),
    (73, 'D', 'takes any text at all as the product name',
     'if len(product) > 60 or stranger(product) or re.search(r"[.!?]", product) or NAMES.search(product):', 'if False:'),
    (74, 'D', 'writes notes for data that names no product',
     '    for name in HEAD:\n        if not head.get(name):', '    head.setdefault("Product", "the shop")\n    for name in HEAD:\n        if not head.get(name):'),
    (75, 'D', "copies a known issue that names a work item into the notes",
     '        if NAMES.search(text_of):', '        if False:'),
    (76, 'G', "gives an entry to a sentence that names another work item",
     'if NAMES.search(subject + " " + change):', 'if False:'),
    (77, 'E', "copies an unreadable line of a test result into the notes",
     '"has a line the tool cannot read: line %d" % (number + 1)', '"has a line the tool cannot read: %s" % plain(line)'),
    (78, 'E', 'accepts a release record that lists an item the data says is not done',
     '        if states[one] != "done":', '        if False:'),
    (79, 'E', 'accepts a release record that lists an item the data does not have',
     '        if one not in states:\n            raise Refused("the release record lists %s, which is not a work item of the data" % one)\n', ''),
    (70, 'H', 'answers a request for help with a refusal',
     'if "--help" in argv or "-h" in argv:', 'if False:'),
    (71, 'H', 'shows the help and then goes on to do the work asked for beside it',
     '        say(HELP)\n        return 0\n', '        say(HELP)\n        argv = [a for a in argv if a not in ("--help", "-h")]\n'),
]


def run_tests(folder):
    """Run the tests in the given copy. Give how many ran and the names of those that did not pass."""
    done = subprocess.run([sys.executable, "-B", "-m", "unittest", "tests.test_notes"],
                          cwd=os.path.join(folder, SKILL), capture_output=True, text=True)
    ran = re.search(r"^Ran (\d+) tests?", done.stderr, re.M)
    bad = sorted(set(re.findall(r"^(?:FAIL|ERROR): (\w+)", done.stderr, re.M)))
    return (int(ran.group(1)) if ran else 0), bad, done.returncode


def copy_of_everything():
    top = tempfile.mkdtemp()
    shutil.copytree(os.path.join(ROOT, SKILL), os.path.join(top, SKILL), ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(os.path.join(ROOT, DATA), os.path.join(top, DATA))
    return top


def main(argv):
    dry = "--dry" in argv
    only = [int(a) for a in argv if a.isdigit()]
    out = ["Planted bugs: one deliberate fault at a time, in a copy of notes.py", ""]
    top = copy_of_everything()
    try:
        ran, bad, code = run_tests(top)
    finally:
        shutil.rmtree(top, True)
    out.append("Before any bug is planted: %d tests ran, %d did not pass." % (ran, len(bad)))
    if bad or code or not ran:
        out.append("STOPPED: the tests must all pass on the undamaged copy before a planted bug means anything.")
        print("\n".join(out))
        return 1
    out.append("")
    noticed = missed = unplanted = 0
    for number, group, what, old, new in BUGS:
        if only and number not in only:
            continue
        top = copy_of_everything()
        try:
            path = os.path.join(top, SKILL, "notes.py")
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
            if text.count(old) != 1:
                unplanted += 1
                out.append("Bug %2d (%s) COULD NOT BE PLANTED: its line is in the tool %d times. %s" % (
                    number, group, text.count(old), what))
                continue
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text.replace(old, new))
            ran, bad, code = run_tests(top)
        finally:
            shutil.rmtree(top, True)
        if bad or code:
            noticed += 1
            out.append("Bug %2d (%s) NOTICED by %d of %d tests. The damaged tool %s." % (number, group, len(bad), ran, what))
        else:
            missed += 1
            out.append("Bug %2d (%s) NOT NOTICED: all %d tests passed. The damaged tool %s." % (number, group, ran, what))
    out += ["", "Planted: %d. Noticed: %d. Not noticed: %d. Could not be planted: %d." % (
        noticed + missed, noticed, missed, unplanted)]
    text = "\n".join(out) + "\n"
    if dry:
        sys.stdout.write(text)
    else:
        with open(os.path.join(HERE, "..", "logs", "planted-bugs.txt"), "w", encoding="utf-8") as handle:
            handle.write(text)
        print("Wrote logs/planted-bugs.txt")
    return 0 if not (missed or unplanted) else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
