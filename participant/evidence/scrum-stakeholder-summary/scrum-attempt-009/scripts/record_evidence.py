#!/usr/bin/env python3
"""Run labels.py on the real files and on changed copies, and write down what it did.

    python3 -B record_evidence.py          writes ../logs/label-check.txt
    python3 -B record_evidence.py --dry    prints the same text and writes nothing

The check only reads. Every changed copy is in a temporary folder, which is then removed.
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
TOOL = os.path.join(ROOT, "skills", "scrum-stakeholder-summary", "labels.py")
REAL = os.path.join(ROOT, "context", "scrum", "stakeholder")
SHOWN = "participant/context/scrum/stakeholder"
SOURCES, SUMMARY = "sources.md", "summary.md"
ORDER = "the section headings are not exactly Decisions requested, Facts, Risks, Forecasts, in that order"
BY_HAND_REAL = [
    "Sources: 11 source lines in 2 reports.",
    "Statements: 9 (1 decision request, 5 facts, 2 risks, 1 forecast).",
    "Sections in order: Decisions requested, Facts, Risks, Forecasts.",
    "  line 7: decision request, 3 options, deadline is a day and a month",
    "  line 13: fact, cites [H-1] [H-3], every number found there (7, 10, 14, 21)",
    "  line 14: fact, cites [H-2] [S-1] [S-2], every number found there (20, 2, 1)",
    "  line 15: fact, cites [H-6], every number found there (4)",
    "  line 16: fact, cites [S-4], every number found there (3, 6)",
    "  line 17: fact, cites [H-5], every number found there (2, 5)",
    "  line 21: risk, trigger and effect stated",
    "  line 24: risk, trigger and effect stated",
    "  line 30: forecast, assumptions stated, range has two different ends, no promise word",
    "Source lines cited by a fact: 8 of 11. Not cited: H-4, H-7, S-3. This is information, not a problem.",
    "RESULT: no problem found. Whether each label is the right one stays a person's judgement.",
]


def text_of(folder, name):
    with open(os.path.join(folder, name), encoding="utf-8") as handle:
        return handle.read()


def put(folder, name, text):
    with open(os.path.join(folder, name), "w", encoding="utf-8") as handle:
        handle.write(text)


def once(text, old, new):
    if text.count(old) != 1:
        raise SystemExit("record_evidence.py: the text to change is there %d times: %s" % (text.count(old), old[:40]))
    return text.replace(old, new)


def run(folder):
    """Run the check. Give its exit code and what it printed."""
    done = subprocess.run([sys.executable, "-B", TOOL, "check", "--folder", folder], capture_output=True, text=True)
    said = (done.stdout + done.stderr).replace(folder, "[the copy]").rstrip("\n")
    return done.returncode, said.split("\n") if said else []


def fingerprints(folder):
    """A fingerprint of every file in the folder, to see whether anything changed."""
    found = {}
    for name in sorted(os.listdir(folder)):
        if name != ".claude":
            with open(os.path.join(folder, name), "rb") as handle:
                found[name] = hashlib.sha256(handle.read()).hexdigest()
    return found


def problems_in(said):
    """The lines the tool listed under PROBLEMS."""
    found, inside = [], False
    for line in said:
        if line.startswith("PROBLEMS ("):
            inside = True
        elif inside and line.startswith("  "):
            found.append(line[2:])
        elif inside:
            break
    return found


def real(out):
    out += ["1. The check on the real files", "", "Run on %s itself. The check only reads." % SHOWN, ""]
    before = fingerprints(REAL)
    code, said = run(REAL)
    out.append("$ python3 -B labels.py check --folder %s   (exit code %d)" % (SHOWN, code))
    out.extend(("    " + line).rstrip() for line in said)
    same = fingerprints(REAL) == before
    missing = [line for line in BY_HAND_REAL if line not in said]
    hand = code == 0 and not missing and not problems_in(said)
    out += ["", "Every line of the answer agreed by hand is in what the tool printed, and it found no problem: %s"
            % ("yes, AS AGREED BY HAND" if hand else "NO, NOT AS AGREED"),
            "Both files have the same fingerprint after the check as before it, and no file was added: %s" % ("yes" if same else "NO"), ""]
    # The script's own reading of the two files, with none of the tool's code.
    sources, summary = text_of(REAL, SOURCES), text_of(REAL, SUMMARY)
    names = re.findall(r"(?m)^- ([A-Z]+-[0-9]+): ", sources)
    items = re.findall(r"(?m)^- .*$", summary)
    labeled = [item for item in items if re.match(r"- (Fact|Risk|Forecast|Decision request): ", item)]
    facts = [item for item in items if item.startswith("- Fact: ")]
    cited = [re.findall(r"\[([A-Z]+-[0-9]+)\]", fact) for fact in facts]
    known = all(found and all(name in names for name in found) for found in cited)
    first = re.findall(r"(?m)^## (.*)$", summary)[:1]
    forecasts = summary.count("\n- Forecast: ")
    assumed = len(re.findall(r"(?m)^- Forecast: .*\n  Assumes: .+\n  Range: .+$", summary))
    own = (len(items) == len(labeled) == 9 and len(facts) == 5 and known and first == ["Decisions requested"]
           and forecasts == assumed == 1 and len(names) == len(set(names)) == 11)
    out += ["The same questions, read by this script from the two files with none of the tool's code:", "",
            "  List lines in the summary: %d. Carrying one of the four labels: %d" % (len(items), len(labeled)),
            "  Facts: %d. Each cites at least one source, and every cited name is a source line in sources.md: %s"
            % (len(facts), "yes" if known else "NO"),
            "  Source lines in sources.md: %d, each name used once: %s" % (len(names), "yes" if len(names) == len(set(names)) else "NO"),
            "  Forecasts: %d. Followed by an Assumes line and a Range line: %d" % (forecasts, assumed),
            "  The first section heading in the summary: %s" % (first[0] if first else "none"), ""]
    return hand and same and own


def moved_last(text):
    """The summary with its Decisions requested section moved to the end."""
    head, rest = text.split("## Decisions requested\n", 1)
    block, after = rest.split("## Facts\n", 1)
    return head + "## Facts\n" + after.rstrip("\n") + "\n\n## Decisions requested\n" + block.rstrip("\n") + "\n"


COPIES = [
    ("line 15 loses its label and starts '- The refunds item'.", SUMMARY,
     lambda t: once(t, "- Fact: The refunds item", "- The refunds item"),
     "PROBLEM, 1 problem: line 15 is a statement with no label. 8 statements, 4 facts. H-6 is no longer cited.", 2,
     ["line 15: a statement with no label"],
     ["Statements: 8 (1 decision request, 4 facts, 2 risks, 1 forecast).",
      "Source lines cited by a fact: 7 of 11. Not cited: H-4, H-6, H-7, S-3. This is information, not a problem."]),
    ("the fact on line 15 says 5 days where its source says 4.", SUMMARY,
     lambda t: once(t, "- Fact: The refunds item has been blocked for 4 days", "- Fact: The refunds item has been blocked for 5 days"),
     "PROBLEM, 1 problem: the number 5 on line 15 is not in the line it cites.", 2,
     ["line 15: the number 5 in a fact is not in the lines it cites"], []),
    ("the fact on line 16 cites [S-9], which is not in the sources, in place of [S-4].", SUMMARY,
     lambda t: once(t, "to 6 days. [S-4]", "to 6 days. [S-9]"),
     "PROBLEM, 3 problems: [S-9] is not a source line, and the numbers 3 and 6 are each not found.", 2,
     ["line 16: a fact cites [S-9], which is not a source line", "line 16: the number 3 in a fact is not in the lines it cites",
      "line 16: the number 6 in a fact is not in the lines it cites"], []),
    ("the forecast becomes 'The team will finish 18 of the 21 items in sprint 16.' with 'Range: 18 items.'", SUMMARY,
     lambda t: once(once(t, "The team is likely to finish between 15 and 18 of the 21 items in sprint 16.",
                         "The team will finish 18 of the 21 items in sprint 16."), "  Range: 15 to 18 items.", "  Range: 18 items."),
     "PROBLEM, 2 problems: line 30 uses the promise word 'will', and the range on line 32 is not two ends.", 2,
     ["line 30: a forecast uses the promise word 'will'", "line 32: a forecast's range is not two ends such as '15 to 18' or '12 March to 14 March'"], []),
    ("the risk on line 21 loses its Trigger line.", SUMMARY,
     lambda t: once(t, "  Trigger: no answer from the payment supplier by 10 March.\n", ""),
     "PROBLEM, 1 problem: the risk on line 21 states no trigger.", 2, ["line 21: a risk states no trigger"], []),
    ("the decision request is needed by 'soon'.", SUMMARY, lambda t: once(t, "  Needed by: 9 March.", "  Needed by: soon."),
     "PROBLEM, 1 problem: the deadline on line 9 is not a day and a month.", 2,
     ["line 9: a decision request's deadline is not a day and a month such as '9 March'"], []),
    ("the Decisions requested section is moved to the end of the summary.", SUMMARY, moved_last,
     "PROBLEM, 1 problem: the section headings are not in the agreed order. No other problem.", 2, [ORDER], []),
    ("in the sources, H-4 is renamed H-3, so two source lines share a name.", SOURCES, lambda t: once(t, "- H-4: 4 items", "- H-3: 4 items"),
     "REFUSED: sources.md has the source line H-3 twice, at line 11.", 1, None,
     ["REFUSED: sources.md has the source line H-3 twice, at line 11"]),
]


def copies(out):
    out += ["2. Eight copies with one thing changed in each, and the answer agreed by hand before the tool was run", "",
            "Each copy starts as the two real files.", ""]
    good = True
    for number, (what, name, change, hand, wanted_code, wanted, also) in enumerate(COPIES, 1):
        top = tempfile.mkdtemp()
        try:
            for each in (SOURCES, SUMMARY):
                put(top, each, text_of(REAL, each))
            put(top, name, change(text_of(top, name)))
            before = fingerprints(top)
            code, said = run(top)
            untouched = fingerprints(top) == before
        finally:
            shutil.rmtree(top, True)
        fine = code == wanted_code and untouched and all(line in said for line in also)
        fine = fine and (said == also if wanted is None else problems_in(said) == wanted)
        good = good and fine
        out += ["Copy %d: %s" % (number, what), "  By hand: %s" % hand, "  The check (exit code %d):" % code]
        out.extend(("    " + line).rstrip() for line in said)
        out += ["  %s" % ("AS AGREED BY HAND" if fine else "NOT AS AGREED"), ""]
    return good


def main(argv):
    out = ["What labels.py did, written by scripts/record_evidence.py", "",
           "All data is made up. Runs on a copy are in a temporary folder, shown as [the copy].",
           "'By hand' means worked out without the tool, before the tool was run.",
           "A fingerprint (sha256) is a short code worked out from a file: change one letter and the code changes.", ""]
    results = [real(out), copies(out)]
    out += ["Summary", "",
            "1. On the real files: every statement labeled, every fact citing an existing source line, no forecast without"
            " assumptions, as agreed by hand: %s" % ("yes" if results[0] else "NO"),
            "2. All eight changed copies came out as agreed by hand: %s" % ("yes" if results[1] else "NO")]
    text = "\n".join(out) + "\n"
    if "--dry" in argv:
        sys.stdout.write(text)
    else:
        with open(os.path.join(HERE, "..", "logs", "label-check.txt"), "w", encoding="utf-8") as handle:
            handle.write(text)
        print("Wrote logs/label-check.txt")
    return 0 if all(results) else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
