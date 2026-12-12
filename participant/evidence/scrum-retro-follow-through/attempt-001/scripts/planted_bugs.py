#!/usr/bin/env python3
"""Plant one deliberate fault at a time in a COPY of retro.py and see whether the tests notice.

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
SKILL = os.path.join("skills", "scrum-retro-follow-through")
DATA = os.path.join("context", "scrum", "retro")

# number, group, what the damaged tool does, the text to find (once), what to put in its place
# Groups: K keys and sameness; S status, evidence and who dropped; N counting; R reading strictly;
# W the two files it writes; C the check; H wrong use.
BUGS = [
    (1, 'K', 'makes a second action when a key that exists is written as new',
     'if said["kind"] == "new" and key in by_key:', 'if False:'),
    (2, 'K', 'no longer stops when a new action looks like an old one',
     'for other, word in looks_like(said["said"], actions, at):', 'for other, word in []:'),
    (3, 'K', "makes a new action of one that a person linked with 'Same as'",
     'linked = said["kind"] == "new" and bool(said["same_as"])', 'linked = False'),
    (4, 'K', 'compares a new action only with the first wording of an old one',
     'for wording in action["wordings"] for word in', 'for wording in action["wordings"][:1] for word in'),
    (5, 'K', 'needs two shared words before it stops',
     'if shared:\n                found.append', 'if len(set(shared)) > 1:\n                found.append'),
    (6, 'K', 'takes a word in capitals as a different word',
     're.findall(r"[a-z]+", text.lower())', 're.findall(r"[a-z]+", text)'),
    (7, 'K', 'stops on a shared word of three letters',
     'if len(word) >= 4 and', 'if len(word) >= 3 and'),
    (8, 'K', 'stops on a shared common word',
     ' and word not in COMMON}', '}'),
    (9, 'K', 'compares two new actions of the same retrospective',
     'elif action["first_seen"] < at:', 'elif True:'),
    (10, 'K', 'lets a name that was linked to an action be used again as a key',
     'if key in written_under:', 'if False:'),
    (11, 'K', 'lets one action be spoken of twice at one retrospective',
     'if len(spoken[action["key"]]) > 1:', 'if False:'),
    (12, 'K', "accepts 'Not the same as' naming an action that does not exist",
     'if other not in by_key and other not in new_here:', 'if False:'),
    (13, 'K', 'accepts a line of one name twice under an action, and takes the last',
     'if name in found:', 'if False:'),
    (14, 'S', 'opens a closed action again',
     'if action["status"] != "open":\n                raise', 'if False:\n                raise'),
    (15, 'S', 'does not look into the evidence file of a completed action',
     'if fault:\n                    raise', 'if False:\n                    raise'),
    (16, 'S', 'accepts evidence that was written for another action',
     'if found["Action"] != key:', 'if False:'),
    (17, 'S', 'accepts evidence that does not say what was done',
     'if not says_something(found.get("Done", "")):', 'if False:'),
    (18, 'S', 'accepts a dropped action that does not say who dropped it or why',
     'if status == "dropped" and not says_something(found.get(line, "")):', 'if False:'),
    (19, 'S', 'takes an action nobody mentioned as dropped',
     'action["not_mentioned"].append(at)', 'action["status"] = "dropped"'),
    (20, 'S', 'accepts a status it does not know',
     'if status not in STATUSES:', 'if False:'),
    (21, 'S', 'accepts an Evidence line on an action that is not completed',
     'if "Evidence" in found and status != "completed":', 'if False:'),
    (22, 'S', 'accepts evidence named outside the evidence folder',
     'if evidence and not EVIDENCE.match(evidence):', 'if False:'),
    (23, 'S', 'accepts a completed action that names no evidence file by its own rule (the file read then fails)',
     'if status == "completed" and not evidence:', 'if False:'),
    (24, 'N', 'does not count the retrospective that created the action',
     '"last_mentioned": at, "survived": 0,', '"last_mentioned": at, "survived": -1,'),
    (25, 'N', 'goes on counting an action after it was closed',
     'if action["status"] == "open":\n                action["survived"] += 1', 'if True:\n                action["survived"] += 1'),
    (26, 'N', 'does not count a retrospective at which the action was not mentioned',
     'action["survived"] += 1\n', 'action["survived"] += action["key"] in spoken\n'),
    (27, 'N', 'records the same words again at every mention',
     'if all(earlier["said"] != said["said"] for earlier in action["wordings"]):', 'if True:'),
    (28, 'N', 'leaves the count of retrospectives survived out of the report',
     'return "Survived %s%s." % (count(action["survived"]), ", not mentioned at %d" % missed if missed else "")',
     'return ""'),
    (29, 'R', 'reads past a comment or code fence in a retrospective',
     'if hidden(line):\n            raise', 'if False:\n            raise'),
    (30, 'R', 'accepts a line it does not know under an action',
     'if name not in known:', 'if False:'),
    (31, 'R', 'accepts the same action twice in one retrospective file',
     'if any(action["key"] == line[4:] for action in actions):', 'if False:'),
    (32, 'R', 'accepts a file whose number disagrees with its name',
     'if int(top["Retrospective"]) != number:', 'if False:'),
    (33, 'R', 'accepts a row of retrospectives with one missing',
     'if number > 1 and number - 1 not in numbers:', 'if False:'),
    (34, 'R', 'accepts retrospectives of two teams',
     'if one["team"] != retros[0]["team"]:', 'if False:'),
    (35, 'R', 'lets any character into what was said',
     'all(c in ALLOWED for c in text)', 'True'),
    (36, 'R', 'reads past a comment or code fence in an evidence file',
     'if any(hidden(line) for line in lines):', 'if False:'),
    (37, 'W', 'writes over a file it did not write',
     'if len(top) != 3 or not top[0].startswith(title) or top[1] != "" or top[2] != MARK:', 'if False:'),
    (38, 'W', 'writes through a link where one of its files should be',
     'if os.path.islink(path) or not os.path.isfile(path):\n        raise', 'if False:\n        raise'),
    (39, 'W', 'says a file was changed when it was not',
     'state = "unchanged" if old[name] == text else', 'state = "unchanged" if False else'),
    (40, 'W', 'works in a folder that is a link',
     'if os.path.islink(folder) or not os.path.isdir(folder):', 'if not os.path.isdir(folder):'),
    (41, 'W', 'lists a newly created action as carried over',
     'elif fresh:', 'elif False:'),
    (42, 'W', 'leaves the evidence of a completed action out of the ledger',
     ',\n                      "- Evidence: %s" % action["evidence"],', ','),
    (69, 'W', 'leaves what the evidence says was done out of the ledger',
     ',\n                      "- Evidence says: %s" % quoted(action["evidence_says"]),', ','),
    (79, 'W', 'leaves the fingerprint of the evidence file out of the ledger',
     ',\n                      "- Evidence fingerprint: %s" % action["evidence_mark"]]', ']'),
    (70, 'W', "writes people's words into the two files with nothing to mark them off from its own",
     "return '\"%s\"' % words", 'return words'),
    (43, 'W', 'leaves who dropped an action out of the ledger',
     '"- Dropped by: %s" % quoted(action["dropped_by"]),\n', '\n'),
    (44, 'W', 'leaves what a person decided out of the report',
     'lines += [decided(d, False) for d in decisions if d["at"] == latest] or', 'lines += [] or'),
    (45, 'C', 'does not look in the ledger for a key written twice',
     'for key in sorted(set(k for k in keys if keys.count(k) > 1)):', 'for key in []:'),
    (46, 'C', 'does not compare the two files with what the retrospectives give',
     'if found != text:', 'if False:'),
    (47, 'C', 'says nothing when one of the two files is missing',
     'problems.append("there is no %s. Run reconcile" % name)', 'pass'),
    (48, 'H', 'does the work when it is called in a way it does not know',
     'if len(argv) != 3 or argv[0] not in ("reconcile", "check") or argv[1] != "--folder" or not argv[2].strip():',
     'if len(argv) < 3 or argv[1] != "--folder":'),
    # Found by the independent readers, and planted after each was repaired.
    (49, 'W', 'takes a file as its own when only the mark is on its third line',
     'if len(top) != 3 or not top[0].startswith(title) or top[1] != "" or top[2] != MARK:', 'if top[2:3] != [MARK]:'),
    (50, 'W', "is led through a link by a folder written as 'link/.'",
     'folder = os.path.abspath(argv[2])', 'folder = argv[2].rstrip("/")'),
    (51, 'W', 'does not look for a file in the way of its working file before it starts',
     'if os.path.lexists(os.path.join(folder, "." + name + ".part")):', 'if False:'),
    (52, 'W', 'leaves its working files behind when a run fails',
     'if os.path.lexists(beside):\n                    os.remove(beside)', 'if False:\n                    os.remove(beside)'),
    (53, 'W', 'writes a ledger too large for it to read back',
     'if len(text.encode("utf-8")) > WRITTEN_MAX:', 'if False:'),
    (54, 'W', 'reads its own ledger back under the small limit meant for files people write',
     'text = read(path, "written", WRITTEN_MAX)', 'text = read(path, "written")'),
    (55, 'R', 'prints back the line it refuses',
     '"%s has a line that does not read \'- Name: value\', at line %d" % (owner, at)',
     '"%s has a line that does not read \'- Name: value\': %s" % (owner, line)'),
    (56, 'R', 'prints back a name it does not know',
     '"%s has a line with a name the tool does not know, at line %d" % (owner, at)',
     '"%s has a line with a name the tool does not know: %s" % (owner, name)'),
    (57, 'R', 'reads around text outside the actions that is not plain words',
     'elif not empty(line) and not words_only(line):', 'elif False:'),
    (58, 'R', 'accepts an unseen character at the end of a value',
     'if value != value.strip():', 'if False:'),
    (59, 'R', 'takes a line of unseen characters as an empty line',
     'return line.strip(" ") == ""', 'return line.strip() == ""'),
    (60, 'R', 'accepts a title that is not plain words',
     'if not is_plain(line[2:]):\n                raise', 'if False:\n                raise'),
    (61, 'R', 'accepts an indented line as plain words',
     'return is_plain(bare) and not bare.startswith("-")', 'return is_plain(bare.strip()) and not bare.startswith("-")'),
    (63, 'K', 'lets the very same words in under a new key when no word is long enough to count',
     'if any(every_word(wording["said"]) == every_word(said) for wording in action["wordings"]):', 'if False:'),
    (64, 'K', "takes 'Comes back from' an action that is still open",
     'if by_key[back]["status"] == "open":', 'if False:'),
    (65, 'K', "offers 'Same as' for a likeness to a closed action",
     'fits = "Same as" if last["status"] == "open" else "Comes back from"', 'fits = "Same as"'),
    (66, 'K', 'does not record where an action came back from',
     '"last_under": "", "comes_from": back}', '"last_under": "", "comes_from": ""}'),
    (67, 'W', 'lists an action created and closed at one retrospective as newly created only',
     'if closed_at == latest:', 'if closed_at == latest and not fresh:'),
    (68, 'S', 'takes a full stop as an answer to who dropped an action',
     'return is_plain(text, most) and bool(re.search(r"[A-Za-z]{2}", text))', 'return is_plain(text, most)'),
    (71, 'K', 'offers an answer it will then refuse',
     'if (last["completed_at"] or last["dropped_at"]) == at:\n                            raise',
     'if False:\n                            raise'),
    (72, 'R', 'takes a numbered list outside the actions as plain words',
     'if LIST_LIKE.match(bare) or LINE_LIKE.match(bare):', 'if LINE_LIKE.match(bare):'),
    (73, 'R', "takes a line of its own that lost its '- ' as plain words",
     'if LIST_LIKE.match(bare) or LINE_LIKE.match(bare):', 'if LIST_LIKE.match(bare):'),
    (74, 'H', 'works in the folder the command was typed in when the folder name is empty',
     ' or not argv[2].strip():', ':'),
    (75, 'R', 'prints back a shared word of any length',
     'if len(word) <= 20 else', 'if True else'),
    (76, 'K', 'lets one closed action come back as two',
     'if last["key"] != back:', 'if False:'),
    (77, 'K', 'judges each action against only what stands above it in the file',
     'for said in [said for said in one["actions"] if said not in makes_new] + makes_new:', 'for said in one["actions"]:'),
    (78, 'K', 'lets two new actions of one retrospective in with the very same words',
     'if any(every_word(wording["said"]) == every_word(said) for wording in action["wordings"]):',
     'if action["first_seen"] < at and any(every_word(wording["said"]) == every_word(said) for wording in action["wordings"]):'),
    (62, 'W', 'says nothing was changed when the first file was written and the second was not',
     'if done:\n                    raise', 'if False:\n                    raise'),
    (80, 'K', "offers 'Same as' for an action already written at this retrospective",
     'if last["key"] in spoken:\n                            raise', 'if False:\n                            raise'),
    (81, 'K', "sends a second return at one retrospective to a 'Same as' that is then refused",
     'elif last["key"] in spoken:', 'elif False:'),
    (82, 'K', 'says an action that is new at this retrospective does not exist',
     'if target not in by_key and linked and target in new_here:', 'if False:'),
    (83, 'K', 'offers to come back from a return that was closed at this retrospective',
     'if (last["completed_at"] or last["dropped_at"]) == at:\n                            fix',
     'if False:\n                            fix'),
    (84, 'K', 'points a likeness at closed work and not at the action it came back as',
     'last = by_key[last_return(actions, other)]', 'last = old'),
    (85, 'K', 'asks whether a return of a return is the action its return came from',
     'earlier = by_key[earlier]["comes_from"]', 'earlier = ""'),
    (86, 'K', "takes 'Not the same as' between two new actions only under the one written second",
     ' and key not in denied.get(other, ())', ''),
    (87, 'K', 'says an action does not exist when work is said to come back from one that is new here',
     'if back in new_here and (back not in by_key or by_key[back]["first_seen"] == at):', 'if False:'),
    (88, 'K', "sends coming back from an open action already written here to a 'Same as' that is then refused",
     'if by_key[back]["status"] == "open" and back in spoken:', 'if False:'),
]


def run_tests(folder):
    """Run the tests in the given copy. Give how many ran and the names of those that did not pass."""
    done = subprocess.run([sys.executable, "-B", "-m", "unittest", "tests.test_retro"],
                          cwd=os.path.join(folder, SKILL), capture_output=True, text=True)
    ran = re.search(r"^Ran (\d+) tests?", done.stderr, re.M)
    bad = sorted(set(re.findall(r"^(?:FAIL|ERROR): (\w+)", done.stderr, re.M)))
    return (int(ran.group(1)) if ran else 0), bad, done.returncode


def copy_of_everything():
    top = tempfile.mkdtemp()
    shutil.copytree(os.path.join(ROOT, SKILL), os.path.join(top, SKILL), ignore=shutil.ignore_patterns("__pycache__", ".claude"))
    shutil.copytree(os.path.join(ROOT, DATA), os.path.join(top, DATA), ignore=shutil.ignore_patterns(".claude"))
    return top


def main(argv):
    dry = "--dry" in argv
    only = [int(a) for a in argv if a.isdigit()]
    out = ["Planted bugs: one deliberate fault at a time, in a copy of retro.py", ""]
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
            path = os.path.join(top, SKILL, "retro.py")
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
