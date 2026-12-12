#!/usr/bin/env python3
"""Run agenda.py on the real files and on changed copies, and write down what it did.

    python3 -B record_evidence.py          writes ../logs/agenda-check.txt
    python3 -B record_evidence.py --dry    prints the same text and writes nothing

On the real folder only the check is run, which reads and writes nothing. Every other run is on a copy in
a temporary folder, which is then removed.
The log holds no time and no path of this computer, so two runs of this script give the same text.
"By hand" means worked out without the tool, before the tool was run.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
TOOL = os.path.join(ROOT, "skills", "scrum-review-agenda", "agenda.py")
REAL = os.path.join(ROOT, "context", "scrum", "review")
LIST, AGENDA = "completed.md", "agenda.md"
SECOND_ENDS = 'Can be shown: "A basket saved under a name, the shop closed, and the basket opened again with its items."\n'
BY_HAND_REAL = (["WRK-401", "WRK-402"], 18, 30, 2, 3, 3)


def text_of(folder, name):
    with open(os.path.join(folder, name), encoding="utf-8") as handle:
        return handle.read()


def put(folder, name, text):
    with open(os.path.join(folder, name), "w", encoding="utf-8") as handle:
        handle.write(text)


def change(folder, name, old, new):
    text = text_of(folder, name)
    if text.count(old) != 1:
        raise SystemExit("record_evidence.py: the text to change is in %s %d times: %s" % (name, text.count(old), old[:40]))
    put(folder, name, text.replace(old, new))


def fresh(with_agenda=True):
    """A copy of the real folder. `with_agenda` keeps the agenda that is in it."""
    top = tempfile.mkdtemp()
    skip = [".claude"] + ([] if with_agenda else [AGENDA])
    shutil.copytree(REAL, os.path.join(top, "review"), ignore=shutil.ignore_patterns(*skip))
    return top, os.path.join(top, "review")


def run(command, folder):
    """Run the tool. Give its exit code and what it printed, with the folder shown as [the copy]."""
    done = subprocess.run([sys.executable, "-B", TOOL, command, "--folder", folder], capture_output=True, text=True)
    said = (done.stdout + done.stderr).replace(folder, "[the copy]").rstrip("\n")
    return done.returncode, said.split("\n") if said else []


def shown(out, command, where, code, said):
    out.append("$ python3 -B agenda.py %s --folder %s   (exit code %d)" % (command, where, code))
    out.extend("    " + line for line in said)


def fingerprints(folder):
    """A fingerprint of every file in the folder, to see whether anything changed."""
    found = {}
    for root, dirs, names in os.walk(folder):
        dirs[:] = [d for d in dirs if d != ".claude"]
        for name in names:
            with open(os.path.join(root, name), "rb") as handle:
                found[os.path.relpath(os.path.join(root, name), folder)] = hashlib.sha256(handle.read()).hexdigest()
    return found


def counts(folder, said):
    """What the build gave: the keys on the agenda as they stand in the file, and the counts the run printed."""
    section = text_of(folder, AGENDA).split("\n## Agenda\n", 1)[1].split("\n## ", 1)[0]
    keys = re.findall(r"(?m)^[0-9]+\. ([A-Z]+-[0-9]+) ", section)
    line = re.search(r"On the agenda: (\d+), in (\d+) of (\d+) minutes?\. Left out for time: (\d+)\. "
                     r"Done with no evidence to show: (\d+)\. Not finished: (\d+)\.", "\n".join(said))
    if not line or int(line.group(1)) != len(keys):
        return None
    return (keys, int(line.group(2)), int(line.group(3)), int(line.group(4)), int(line.group(5)), int(line.group(6)))


def in_words(answer):
    keys, planned, box, left, gaps, unfinished = answer
    return "agenda %s, %d of %d minutes, left out for time %d, done with no evidence %d, not finished %d" % (
        ", ".join(keys) or "empty", planned, box, left, gaps, unfinished)


def real(out):
    out += ["1. The check on the real files", "",
            "Run on participant/context/scrum/review itself. The check only reads.", ""]
    before = fingerprints(REAL)
    code, said = run("check", REAL)
    said = [line.replace(REAL, "participant/context/scrum/review") for line in said]
    shown(out, "check", "participant/context/scrum/review", code, said)
    same = fingerprints(REAL) == before
    out += ["", "Every file in the folder has the same fingerprint after the check as before it: %s" % ("yes" if same else "NO"), ""]
    # The script's own reading of the same two things, with none of the tool's code.
    agenda, items = text_of(REAL, AGENDA), text_of(REAL, LIST)
    section = agenda.split("\n## Agenda\n", 1)[1].split("\n## ", 1)[0]
    entries = re.findall(r"(?m)^[0-9]+\. ([A-Z]+-[0-9]+) .*\n   Evidence: \[([^\]]+)\]\(([^)]+)\)$", section)
    numbered = re.findall(r"(?m)^[0-9]+\. ", section)
    out += ["The same two questions, read by this script from the two files with none of the tool's code:", ""]
    good = same and code == 0 and len(entries) == len(numbered) and bool(entries)
    unfinished = []
    for block in items.split("\n### ")[1:]:
        key = block.split("\n", 1)[0]
        if "- Status: done\n" not in block or "| not met" in block:
            unfinished.append(key)
    for key, words, target in entries:
        there = words == target and os.path.isfile(os.path.join(REAL, target))
        names = there and ("- Item: %s\n" % key) in text_of(REAL, target)
        finished = key not in unfinished and ("\n### %s\n" % key) in items
        good = good and there and names and finished
        out.append("  %s: its evidence link %s leads to a file that exists: %s. The file names %s: %s. Finished in the list: %s"
                   % (key, target, "yes" if there else "NO", key, "yes" if names else "NO", "yes" if finished else "NO"))
    on = [key for key, _, _ in entries if key in unfinished]
    good = good and not on
    out += ["  Unfinished or partly finished in the list: %s. On the agenda: %s" % (", ".join(unfinished), ", ".join(on) or "none"),
            "", "Agenda items in the file: %d. Each with one evidence link: %s" % (
                len(numbered), "yes" if len(entries) == len(numbered) else "NO"), ""]
    return good


def twice(out):
    out += ["2. Built twice from the same list", "", "A fresh copy of the list and the evidence, with no agenda in it.", ""]
    top, folder = fresh(False)
    try:
        code1, said1 = run("build", folder)
        shown(out, "build", "[the copy]", code1, said1)
        first = text_of(folder, AGENDA) if code1 == 0 else ""
        answer = counts(folder, said1) if code1 == 0 else None
        out.append("")
        code2, said2 = run("build", folder)
        shown(out, "build", "[the copy]", code2, said2)
        second = text_of(folder, AGENDA) if code2 == 0 else ""
    finally:
        shutil.rmtree(top, True)
    same = code1 == 0 and code2 == 0 and first == second
    real_one = first == text_of(REAL, AGENDA)
    hand = answer == BY_HAND_REAL
    out += ["", "By hand:  %s" % in_words(BY_HAND_REAL),
            "The tool: %s   %s" % (in_words(answer) if answer else "no answer", "AS AGREED BY HAND" if hand else "NOT AS AGREED"),
            "The second build changed nothing, byte for byte: %s" % ("yes" if same else "NO"),
            "The agenda built in the copy is the one kept in context/scrum/review, byte for byte: %s" % ("yes" if real_one else "NO"), ""]
    return same and real_one and hand


def third_item(key, title, minutes, rank):
    path = "evidence/%s-demo.md" % key.lower()
    return SECOND_ENDS + '3. %s "%s". %d minutes. Rank %d.\n   Evidence: [%s](%s)\n   Can be shown: "It works."\n' % (
        key, title, minutes, rank, path, path)


def broken(out):
    out += ["3. Seven copies with one thing changed in each, and the answer agreed by hand before the tool was run", "",
            "Each copy starts as the real folder, with the agenda in it.", ""]
    good = True

    def judged(number, what, hand, fine, lines):
        nonlocal good
        good = good and fine
        out.append("Copy %d: %s" % (number, what))
        out.append("  By hand: %s" % hand)
        out.extend(lines)
        out.extend(["  %s" % ("AS AGREED BY HAND" if fine else "NOT AS AGREED"), ""])

    def checked(number, what, hand, old, new, words):
        top, folder = fresh()
        try:
            change(folder, AGENDA, old, new)
            before = fingerprints(folder)
            code, said = run("check", folder)
            fine = code == 2 and any(words in line and line.startswith("PROBLEM: ") for line in said) and fingerprints(folder) == before
        finally:
            shutil.rmtree(top, True)
        judged(number, what, hand, fine, ["  The check (exit code %d):" % code] + ["    " + line for line in said])

    def built(number, what, hand, answer, changes):
        top, folder = fresh()
        try:
            for name, old, new in changes:
                change(folder, name, old, new) if old else put(folder, name, new)
            code, said = run("build", folder)
            got = counts(folder, said) if code == 0 else None
        finally:
            shutil.rmtree(top, True)
        judged(number, what, hand, got == answer, ["  The build (exit code %d):" % code] + ["    " + line for line in said]
               + ["  By hand:  %s" % in_words(answer), "  The tool: %s" % (in_words(got) if got else "no answer")])

    checked(1, "WRK-408, which is partly finished, is typed onto the agenda as item 3.",
            "the check finds a problem: WRK-408 is not finished, criterion 3 is not met.",
            SECOND_ENDS, third_item("WRK-408", "Customers can track a delivery", 10, 8),
            "WRK-408 is on the agenda and is not finished: marked done, and criterion 3 is not met")
    checked(2, "WRK-404, which needs 5 minutes, is typed onto the agenda as item 3.",
            "the check finds a problem: WRK-404 jumped ahead of WRK-403, which was left out.",
            SECOND_ENDS, third_item("WRK-404", "The help page lists delivery times", 5, 4),
            "WRK-404 (rank 4) is on the agenda, and WRK-403 (rank 3) is finished with evidence and is not")

    # Copy 3: the check first, then the build.
    top, folder = fresh()
    try:
        os.remove(os.path.join(folder, "evidence", "wrk-402-demo.md"))
        code, said = run("check", folder)
        found = code == 2 and "PROBLEM: WRK-402 links evidence evidence/wrk-402-demo.md that is not there" in said
        code2, said2 = run("build", folder)
        got = counts(folder, said2) if code2 == 0 else None
    finally:
        shutil.rmtree(top, True)
    answer = (["WRK-401", "WRK-403", "WRK-404"], 30, 30, 0, 4, 3)
    judged(3, "the evidence file for WRK-402 is deleted.",
           "the check finds a problem: WRK-402's evidence is not there. Built again, the agenda is the one below.",
           found and got == answer,
           ["  The check (exit code %d):" % code] + ["    " + line for line in said]
           + ["  The build (exit code %d):" % code2] + ["    " + line for line in said2]
           + ["  By hand:  %s" % in_words(answer), "  The tool: %s" % (in_words(got) if got else "no answer")])

    built(4, "WRK-401's criterion 3 becomes 'not met'.", "built, with the agenda below.",
          (["WRK-402", "WRK-403", "WRK-404"], 28, 30, 0, 3, 4),
          [(LIST, "- Criterion 3: The customer gets an email when it arrives | met",
            "- Criterion 3: The customer gets an email when it arrives | not met")])
    built(5, "WRK-405 gets an evidence file that names it and says what can be shown.", "built, with the agenda below.",
          (["WRK-401", "WRK-402"], 18, 30, 3, 2, 3),
          [("evidence/wrk-405-demo.md", "", "# Evidence\n\nMade up.\n\n- Item: WRK-405\n- Can be shown: An order email with the new shop name.\n"),
           (LIST, "- Stakeholder rank: 5\n- Minutes: 5\n", "- Stakeholder rank: 5\n- Minutes: 5\n- Evidence: evidence/wrk-405-demo.md\n")])
    built(6, "the time box becomes 45 minutes.", "built, with the agenda below.",
          (["WRK-401", "WRK-402", "WRK-403", "WRK-404"], 38, 45, 0, 3, 3), [(LIST, "- Time box: 30", "- Time box: 45")])

    top, folder = fresh()
    try:
        change(folder, LIST, "- Stakeholder rank: 3\n", "")
        before = fingerprints(folder)
        code, said = run("build", folder)
        fine = (code == 1 and said == ["REFUSED: completed.md: WRK-403 is marked done and has no '- Stakeholder rank: ' line"]
                and fingerprints(folder) == before)
    finally:
        shutil.rmtree(top, True)
    judged(7, "WRK-403 loses its 'Stakeholder rank' line.", "refused, nothing written.", fine,
           ["  The build (exit code %d):" % code] + ["    " + line for line in said]
           + ["  Every file left as it was: %s" % ("yes" if fine else "NO")])
    return good


def main(argv):
    out = ["What agenda.py did, written by scripts/record_evidence.py", "",
           "All data is made up. Runs on a copy are in a temporary folder, shown as [the copy].",
           "'By hand' means worked out without the tool, before the tool was run.",
           "A fingerprint (sha256) is a short code worked out from a file: change one letter and the code changes.", ""]
    results = [real(out), twice(out), broken(out)]
    out += ["Summary", "",
            "1. Every agenda item links evidence that exists and names it, and no unfinished item is on the agenda: %s"
            % ("yes" if results[0] else "NO"),
            "2. Built twice from the same list, the same agenda byte for byte, as agreed by hand: %s" % ("yes" if results[1] else "NO"),
            "3. All seven changed copies came out as agreed by hand: %s" % ("yes" if results[2] else "NO")]
    text = "\n".join(out) + "\n"
    if "--dry" in argv:
        sys.stdout.write(text)
    else:
        with open(os.path.join(HERE, "..", "logs", "agenda-check.txt"), "w", encoding="utf-8") as handle:
            handle.write(text)
        print("Wrote logs/agenda-check.txt")
    return 0 if all(results) else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
