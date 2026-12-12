#!/usr/bin/env python3
"""Record the check of the quality analysis. Run from the `participant` folder.

    python3 -B evidence/ba-nonfunctional-analysis/attempt-001/scripts/record_evidence.py          writes logs/nfr-check.txt
    python3 -B evidence/ba-nonfunctional-analysis/attempt-001/scripts/record_evidence.py --dry    prints it, writes nothing

STEP 1 runs the check on the three real files, which it only reads. STEP 2 makes seven copies of the analysis
in a temporary folder, each with one thing changed on purpose, and runs the check on each. STEP 3 makes two
more copies, each made worse in a way the check does not notice. The folder is then removed.
Nothing is contacted. No time of day is recorded.

Each numbered check says where its answer comes from:
  [by hand]       agreed with the participant before the tool was written, and written here as words and numbers
  [counted again] counted by plain text search, without the tool, after two readers' corrections changed the
                  analysis. Not a prediction: the tool had printed the same numbers while the corrections were made
  [by hand, late] the answer first agreed was wrong, or the analysis has changed since; the check says how
  [tool's words]  what the tool printed, compared with something named in the check
  [the files]     read from the files by this script, with its own few lines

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
TOOL = os.path.join("skills", "ba-nonfunctional-analysis", "nfr.py")
NFR = os.path.join("context", "nfr")
LOG = os.path.join(HERE, "..", "logs", "nfr-check.txt")

BY_HAND = [
    "Areas on the checklist: 7. Criteria in the story: 8.",
    "  Performance      3 entries", "  Accessibility    4 entries", "  Security         6 entries",
    "  Privacy          5 entries", "  Availability     6 entries", "  Auditability     4 entries",
    "  Supportability   3 entries",
    "Entries: 31. REQUIREMENT: 17. NUMBER NOT KNOWN: 13. NOT APPLICABLE: 1.",
    "Requirements with both a Do and a See: 17 of 17.",
    "Gaps marked [not known]: 18, in 13 entries. With a question and an owner: 13 of 13.",
    "Tied to a criterion of the story: 16. Flagged NEW: 14.",
    "A tester verifies: 20. Someone else verifies: 10.",
]


class Log:
    def __init__(self):
        self.lines, self.number, self.failed = [], 0, 0

    def say(self, text=""):
        self.lines.append(text)

    def block(self, text):
        self.lines += ["    " + line for line in text.rstrip("\n").split("\n")]

    def check(self, source, text, passed):
        self.number += 1
        self.failed += 0 if passed else 1
        self.lines.append("%2d. %s [%s] %s" % (self.number, "ok    " if passed else "FAILED", source, text))


def sha(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def run(analysis):
    shown = "python3 -B %s check --story %s/story.md --checklist %s/checklist.md --analysis %s" % (
        TOOL, NFR, NFR, "%s/analysis.md" % NFR if analysis is None else "COPY/analysis.md")
    done = subprocess.run([sys.executable, "-B", TOOL, "check", "--story", os.path.join(NFR, "story.md"),
                           "--checklist", os.path.join(NFR, "checklist.md"),
                           "--analysis", analysis or os.path.join(NFR, "analysis.md")],
                          capture_output=True, text=True, cwd=PARTICIPANT)
    return shown, done.returncode, done.stdout, done.stderr


def once(text, old, new):
    if text.count(old) != 1:
        raise SystemExit("NOT RUN. A line this script changes is in the analysis %d times: %s" % (text.count(old), old[:60]))
    return text.replace(old, new)


def copies(text):
    sup = text[text.index("### SUP-1"):text.index("## For the tester")]
    see3 = re.search(r"(### SEC-3 · REQUIREMENT\n\n.*\n.*\n)(- See: .*\n)", text)
    see_avail = re.search(r"### AVAIL-2 · REQUIREMENT\n\n.*\n.*\n(- See: .*)\n", text).group(1)
    reason = re.search(r"- Reason: .*", text).group(0)
    priv1 = re.search(r"^\| PRIV-1 \| requirement \| no \| .* \|$", text, re.M).group(0)
    return [
        ("the three supportability entries are removed.", once(text, sup, ""),
         ["Supportability has no entry",
          "the line 'A tester verifies N. Someone else verifies M.' is not there once with the numbers of the entries: 17 and 10",
          "the tester table has a row for SUP-1, which is not an entry a person verifies",
          "the tester table has a row for SUP-2, which is not an entry a person verifies",
          "the tester table has a row for SUP-3, which is not an entry a person verifies",
          "the line 'N entries are tied to a criterion of the story. M are flagged NEW, because the story has nothing "
          "on them.' is not there once with the numbers of the entries: 15 and 12",
          "the ties table disagrees with the entries on AC-08",
          "the ties table disagrees with the entries on NEW"]),
        ("the See line of SEC-3 is removed.", once(text, see3.group(0), see3.group(1)), ["SEC-3 has no See line"]),
        ("in PERF-2, [not known] is replaced by 5.", once(text, "within [not known] minutes", "within 5 minutes"),
         ["PERF-2 is marked NUMBER NOT KNOWN and its Requirement line has no gap, [not known]"]),
        ("ACC-1 is tied to AC-12.", once(text, "- Tied to: AC-01\n- Tester verifies: yes\n\n### ACC-2", "- Tied to: AC-12\n- Tester verifies: yes\n\n### ACC-2"),
         ["ACC-1 is tied to AC-12, and the story has no AC-12", "the ties table disagrees with the entries on AC-01"]),
        ("the See line of AVAIL-2 is changed to: The page is reliable.", once(text, see_avail, "- See: The page is reliable."),
         ["AVAIL-2 has a vague word in its See line: reliable"]),
        ("the reason of AUD-3 is changed to: Out of scope.", once(text, reason, "- Reason: Out of scope."),
         ["AUD-3 gives no reason: fewer than 8 different words, as in 'out of scope'"]),
        ("in the tester table, PRIV-1 is changed from no to yes.", once(text, priv1, "| PRIV-1 | requirement | yes |  |"),
         ["the tester table disagrees with the entry PRIV-1"]),
    ]


def unnoticed(text):
    see3 = re.search(r"### SEC-3 · REQUIREMENT\n\n.*\n.*\n(- See: .*)\n", text).group(1)
    return [
        ("the See line of SEC-3 is changed to: It works properly.", once(text, see3, "- See: It works properly.")),
        ("every owner, in the entries and in the questions table, is changed to: the john smith.",
         text.replace("- Owner: the product owner\n", "- Owner: the john smith\n").replace("| the product owner |\n", "| the john smith |\n")),
    ]


def main(argv):
    if argv not in ([], ["--dry"]):
        sys.exit("Use: record_evidence.py [--dry]")
    log = Log()
    paths = {name: os.path.join(PARTICIPANT, NFR, name + ".md") for name in ("story", "checklist", "analysis")}
    before = {name: sha(path) for name, path in paths.items()}
    log.say("The check of the quality and operational analysis of one story")
    log.say("Quest ba-nonfunctional-analysis, attempt ba-attempt-013: the application's number for the work in the")
    log.say("folder attempt-001. Everything in the three files is made up.")
    log.say("")
    for name in ("story", "checklist", "analysis"):
        log.say("  %s/%s.md  sha256 %s" % (NFR, name, before[name]))
    log.say("  %s  sha256 %s" % (TOOL, sha(os.path.join(PARTICIPANT, TOOL))))
    log.say("")
    log.say("STEP 1. The check on the real files.")
    shown, code, out, err = run(None)
    log.say("$ " + shown)
    log.block(out)
    log.say("exit code %d" % code)
    log.say("")
    lines = out.split("\n")
    log.check("tool's words", "the check ended with exit code 0 and its last line is: CHECK PASSED. 0 problems.",
              code == 0 and out.endswith("\nCHECK PASSED. 0 problems.\n") and err == "")
    log.check("counted again", "every one of the 7 areas has an entry: 3, 4, 6, 5, 6, 4 and 3", all(line in lines for line in BY_HAND[:8]))
    log.check("counted again", "31 entries: 17 requirements, 13 with the number not known, 1 not applicable", BY_HAND[8] in lines)
    log.check("counted again", "all 17 requirements have both a Do line and a See line", BY_HAND[9] in lines)
    log.check("counted again", "18 gaps in 13 entries, and all 13 have a question and an owner", BY_HAND[10] in lines)
    log.check("counted again", "16 entries are tied to a criterion of the story and 14 are flagged NEW", BY_HAND[11] in lines)
    log.check("counted again", "a tester verifies 20 and someone else verifies 10", BY_HAND[12] in lines)
    log.check("counted again", "the one criterion no requirement bears on is AC-02, reported as a note and not as a problem",
              "Note, not a problem. Criteria no requirement bears on: AC-02." in lines and not any(line.startswith("PROBLEM") for line in lines))
    with open(paths["analysis"], encoding="utf-8") as handle:
        text = handle.read()
    with open(paths["checklist"], encoding="utf-8") as handle:
        checklist = handle.read()
    areas = re.findall(r"^\| [A-Z]+ \| ([A-Z][a-z]+) \|", checklist, re.M)
    log.check("the files", "the checklist's own table names 7 areas, and the analysis has a heading for each, in that order",
              len(areas) == 7 and [h for h in re.findall(r"^## (.+)$", text, re.M) if h in areas] == areas)
    ties = text[text.index("## Tied to the story"):text.index("## Found on the way")]
    named = {row[0]: row[1].split(", ") for row in re.findall(r"^\| (AC-[0-9]{2}|NEW) \| (.+) \|$", ties, re.M)}
    lines_tied = re.findall(r"^### (\S+) · .*\n\n(?:- .*\n)*?- Tied to: (.+)$", text, re.M)
    log.check("the files", "the table 'Tied to the story', written from a plain text search before the tool could read it, "
              "has a row for each of the 8 criteria and one for NEW, and names each entry under exactly the criteria "
              "of its own Tied to line: 30 entries, 35 places",
              sorted(named) == ["AC-%02d" % n for n in range(1, 9)] + ["NEW"] and len(lines_tied) == 30
              and sum(len(parts.split(", ")) for _, parts in lines_tied) == 35
              and all(entry in named[part] for entry, parts in lines_tied for part in parts.split(", "))
              and sum(len([e for e in row if e != "none"]) for row in named.values()) == 35)
    owners = set(re.findall(r"^- Owner: (.+)$", text, re.M))
    log.check("the files", "every owner is written in the form of a role, 'the ...'. The owners are: %s. Whether one "
              "is a person's name is for a reader to judge; this script cannot" % ", ".join(sorted(owners)),
              bool(owners) and all(re.match(r"^the [a-z ]+$", owner) for owner in owners))
    log.say("")
    log.say("What STEP 1 shows and does not. It shows the form: each area has an entry, each requirement has a Do line")
    log.say("and a See line that are not empty and hold no word of the checklist's list, each gap has a question and")
    log.say("an owner. It does not show that a Do or a See says anything, that a reason is a good one, or that the")
    log.say("areas were thought through. The tool says so itself, above. STEP 3 shows two such cases.")
    log.say("")
    log.say("STEP 2. Seven copies of the analysis, each with one thing changed on purpose, in a temporary folder.")
    log.say("For each: what was changed, the problems the check printed, and its exit code.")
    folder = tempfile.mkdtemp(prefix="gtq-nfr-")
    results = []
    try:
        for number, (what, changed, wanted) in enumerate(copies(text), 1):
            path = os.path.join(folder, "analysis.md")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(changed)
            shown, code, out, err = run(path)
            found = [line.split(": ", 1)[1] for line in out.split("\n") if line.startswith("PROBLEM")]
            log.say("")
            log.say("  Copy %d: %s" % (number, what))
            log.block("\n".join(line for line in out.split("\n") if line.startswith("PROBLEM") or line.startswith("CHECK")))
            log.say("    exit code %d" % code)
            results.append((number, what, wanted, found, code, out))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    log.say("")
    for number, what, wanted, found, code, out in results:
        last = "CHECK FAILED. %d problem%s." % (len(wanted), "" if len(wanted) == 1 else "s")
        good = found == wanted and code == 2 and out.endswith("\n" + last + "\n")
        if number == 1:
            log.check("by hand, late", "copy 1 fails with 8 problems: the area has no entry, and the tester table, the ties "
                      "table and their count lines no longer fit. The answer agreed by hand before the tool ran was 1 "
                      "problem. That answer was wrong: it forgot the tables. The tool was not changed for it. (It was 4 "
                      "problems at first, 5 after the readers' corrections, and 8 since the ties table was added after "
                      "the review; the assistant said 8 before running it)", good)
        elif number == 4:
            log.check("by hand, late", "copy 4 fails with 2 problems: the tie to a criterion the story does not have, which is the "
                      "one agreed by hand, and the row of the ties table that still names the entry. The second is "
                      "there since the ties table was added after the review; the assistant said 2 before running it", good)
        else:
            log.check("by hand", "copy %d fails with exactly 1 problem, the one agreed by hand. In the tool's words, which were not agreed: %s" % (number, wanted[0]), good)
    log.check("tool's words", "none of the seven copies passes, and none ends with a line that says PASSED",
              all(code == 2 and "CHECK PASSED" not in out for _, _, _, _, code, out in results))
    log.say("")
    log.say("Copy 3 is criterion 4 being broken: a number typed where the number is not known. The check cannot tell")
    log.say("whether 5 is right. It can tell that an entry marked NUMBER NOT KNOWN no longer has a gap in it.")
    log.say("")
    log.say("STEP 3. Two copies made worse in a way the check does NOT notice. They are here so that a pass is not")
    log.say("read as more than it is. A reader of the tool found both, among others.")
    passed = []
    folder2 = tempfile.mkdtemp(prefix="gtq-nfr-")
    try:
        for number, (what, changed) in enumerate(unnoticed(text), 8):
            path = os.path.join(folder2, "analysis.md")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(changed)
            shown, code, out, err = run(path)
            log.say("")
            log.say("  Copy %d: %s" % (number, what))
            log.block("\n".join(line for line in out.split("\n") if line.startswith("PROBLEM") or line.startswith("CHECK")))
            log.say("    exit code %d" % code)
            passed.append(code == 0 and out.endswith("\nCHECK PASSED. 0 problems.\n"))
    finally:
        shutil.rmtree(folder2, ignore_errors=True)
    log.say("")
    log.check("tool's words", "copy 8, whose See says nothing a tester could look for, PASSES. This is a limit of the "
              "check, not a success", passed[0])
    log.check("tool's words", "copy 9, whose owner is a person's name in small letters, PASSES. This is a limit of the "
              "check, not a success", passed[1])
    log.check("tool's words", "the tool's own closing lines name both limits", "whether a Do or a See says anything" in out
              and "not a name in small letters" in out)
    log.check("the files", "the three real files are unchanged by this script, and the temporary folder is gone",
              all(sha(paths[name]) == before[name] for name in paths) and not os.path.exists(folder)
              and not os.path.exists(folder2))
    log.say("")
    log.say("%d checks, %d failed." % (log.number, log.failed))
    text_out = "\n".join(log.lines) + "\n"
    if "--dry" in argv:
        sys.stdout.write(text_out)
    else:
        with open(LOG, "w", encoding="utf-8") as handle:
            handle.write(text_out)
        print("Wrote %s: %d checks, %d failed." % (os.path.relpath(LOG, PARTICIPANT), log.number, log.failed))
    return 1 if log.failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
