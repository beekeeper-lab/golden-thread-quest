#!/usr/bin/env python3
"""Write logs/notes-check.txt: the check of the release notes, with one counted line for each criterion.

    python3 -B record_evidence.py          writes ../logs/notes-check.txt
    python3 -B record_evidence.py --dry    prints the same text and writes nothing

Part 2 reads the data, the evidence and the notes with the code in this script, not with notes.py, so that the
log is not only the tool agreeing with itself. Two things are shared with the tool and are said in the log: the
rule for what counts as reusing a title, and, for criterion 6, the generator itself, which is the thing tested.

The real files are only read. Broken copies are made in a temporary folder, which is then removed.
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
TOOL = os.path.join(ROOT, "skills", "scrum-release-notes", "notes.py")
REAL = os.path.join(ROOT, "context", "scrum", "release")
HEADINGS = ["What is new", "Known issues", "Flagged: for the team, not for customers, until a person resolves them"]
RECORD = "evidence/release-record.md"


class Unreadable(Exception):
    """This script could not read a file in the one shape it knows. It then says so; it does not guess."""


def text_of(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as handle:
        return handle.read()


def tool(*args, seed="0"):
    done = subprocess.run([sys.executable, "-B", TOOL] + list(args), capture_output=True, text=True,
                          env=dict(os.environ, PYTHONHASHSEED=seed))
    return done.returncode, done.stdout


def fields(lines, allowed, what):
    """The '- Name: value' lines among these. Any other line that is not blank or plain words is unreadable."""
    found = {}
    for line in lines:
        match = re.match(r"^- ([A-Za-z ]+): (.*)$", line)
        if match and match.group(1) in allowed and match.group(1) not in found:
            found[match.group(1)] = match.group(2)
        elif line.strip() and (match or line.startswith(("-", "#", "`", "<", "~")) or not line.isascii()):
            raise Unreadable("%s has a line this script does not know: %s" % (what, line))
    return found


def words(text):
    return re.sub(r"[^a-z0-9 ]", " ", text.lower()).split()


def reuses(sentence, title):
    """The tool's rule, written again here: the same words, or one inside the other when the shorter has three or more."""
    one, two = words(sentence), words(title)
    short, long = sorted((one, two), key=len)
    inside = any(long[i:i + len(short)] == short for i in range(len(long) - len(short) + 1))
    return bool(one and two) and (one == two or (len(short) >= 3 and inside))


def read_all(folder):
    """What the data, the evidence folder and the notes say, read strictly with this script's own code."""
    data = text_of(folder, "release-data.md")
    sections = data.split("\n## ")
    if [part.split("\n")[0] for part in sections[1:]] != ["Work items", "Known issues"]:
        raise Unreadable("the data does not have exactly the sections 'Work items' and 'Known issues'")
    build = fields(sections[0].split("\n")[1:], ("Product", "Release", "Build", "Release record"), "the top of the data")["Build"]
    items = []
    for block in sections[1].split("\n### ")[1:]:
        head = block.split("\n")[0]
        if not re.match(r"^WRK-\d+ · \S", head):
            raise Unreadable("a work item heading cannot be read: %s" % head)
        got = fields(block.split("\n")[1:], ("State", "Subject", "Change", "Test result"), head.split(" · ")[0])
        items.append(dict(got, id=head.split(" · ")[0], title=head.split(" · ", 1)[1]))
    issues = []
    for block in sections[2].split("\n### ")[1:]:
        got = fields(block.split("\n")[1:], ("Issue", "Relates to"), block.split("\n")[0])
        issues.append((block.split("\n")[0], got["Issue"]))
    if len(items) != data.count("\n### WRK-") or len(issues) != data.count("\n### KI-") or data.count("###") != len(items) + len(issues):
        raise Unreadable("the data has a heading out of place")

    record = text_of(folder, RECORD).split("\n## ")
    if len(record) != 2 or record[1].split("\n")[0] != "Items in this build":
        raise Unreadable("the release record does not have exactly one section, 'Items in this build'")
    listed = [line for line in record[1].split("\n")[1:] if line.strip()]
    if any(not re.match(r"^- WRK-\d+$", line) for line in listed) or len(set(listed)) != len(listed):
        raise Unreadable("the release record has a line that is not an item, or an item twice")
    if fields(record[0].split("\n")[1:], ("Release", "Build"), "the release record").get("Build") != build:
        raise Unreadable("the release record is not for %s" % build)
    released = set(line[2:] for line in listed)

    for item in items:
        why = []
        if item["id"] not in released:
            why.append("not in the release record")
        path = item.get("Test result")
        if not path:
            why.append("no test result")
        elif not re.match(r"^evidence/test-WRK-\d+\.md$", path) or not os.path.isfile(os.path.join(folder, path)):
            why.append("test result file missing")
        else:
            result = fields(text_of(folder, path).split("\n")[1:], ("Item", "Build", "Result"), path)
            if result.get("Item") != item["id"]:
                why.append("test is for another item")
            if result.get("Build") != build:
                why.append("test on %s" % result.get("Build"))
            if result.get("Result") != "passed":
                why.append("test did not pass")
        item["lacks"] = why
        item["wordless"] = not item.get("Subject") or not item.get("Change")

    notes = text_of(folder, "release-notes.md")
    blocks = notes.split("\n## ")
    parts = {block.split("\n")[0]: [line for line in block.split("\n")[1:] if line.strip()] for block in blocks[1:]}
    faults = []
    if [block.split("\n")[0] for block in blocks[1:]] != HEADINGS:
        faults.append("the notes do not have exactly the three sections expected, in order")
    new, entries, at = parts.get(HEADINGS[0], []), [], 0
    while at < len(new):
        proof = re.match(r"^  Evidence: \[in the release\]\(([^)]+)\), \[test passed\]\(([^)]+)\)\. Work item (WRK-\d+)\.$",
                         new[at + 1] if at + 1 < len(new) else "")
        if new[at].startswith("- ") and proof:
            entries.append({"sentence": new[at][2:], "links": [proof.group(1), proof.group(2)], "id": proof.group(3)})
            at += 2
        else:
            faults.append("a line under 'What is new' is not an entry with its Evidence line: %s" % new[at].strip())
            at += 1
    flagged = []
    for line in parts.get(HEADINGS[2], []):
        match = re.match(r"^- (WRK-\d+): \S", line)
        if match:
            flagged.append(match.group(1))
        else:
            faults.append("a line of the flagged list cannot be read: %s" % line)
    return build, items, issues, parts, entries, flagged, notes, faults


def holds(ok):
    return "Holds." if ok else "DOES NOT HOLD."


def part_two(out, folder=REAL):
    try:
        build, items, issues, parts, entries, flagged, notes, faults = read_all(folder)
    except (Unreadable, KeyError, IndexError, OSError) as fault:
        out.append("DOES NOT HOLD: this script could not read the files in the shape it knows (%s)."
                   % (fault if isinstance(fault, Unreadable) else type(fault).__name__))
        return False
    by_id = {item["id"]: item for item in items}
    entered = [entry["id"] for entry in entries]
    not_done = [item["id"] for item in items if item["State"] != "done"]
    results = []

    def named(item_id):
        return re.search(r"(?<![A-Za-z0-9-])%s(?![0-9])" % item_id, notes) is not None

    results.append(not faults)
    out.append("Shape. The notes have the three sections expected and no line this script cannot place. %s" % holds(not faults))
    out += ["    " + fault for fault in faults]

    known = [e for e in entries if e["id"] in by_id]
    done = [e for e in known if by_id[e["id"]]["State"] == "done"]
    results.append(len(done) == len(entries) > 0 and len(set(entered)) == len(entered))
    out.append("Criterion 1. Every entry is a completed work item: %d entries, %d of them 'done' in the data (%s). %s"
               % (len(entries), len(done), ", ".join(entered), holds(results[-1])))

    links = [link for e in entries for link in e["links"]]
    right = [e for e in known if e["links"] == [RECORD, by_id[e["id"]].get("Test result")]
             and all(os.path.isfile(os.path.join(folder, link)) and not os.path.islink(os.path.join(folder, link))
                     for link in e["links"])]
    results.append(len(right) == len(entries))
    out.append("Criterion 2. Every entry links evidence that exists: %d links; %d of %d entries link the release record "
               "and their own test result, both files in the evidence folder. %s"
               % (len(links), len(right), len(entries), holds(results[-1])))

    same = [e for e in known if reuses(e["sentence"], by_id[e["id"]]["title"])]
    results.append(not same and len(known) == len(entries))
    out.append("Criterion 3. No entry reuses its work item's title: %d entries, %d the same as the title. %s"
               % (len(entries), len(same), holds(results[-1])))
    for e in known:
        out.append("    %s  title in the tracker: %s" % (e["id"], by_id[e["id"]]["title"]))
        out.append("    %s  sentence in the notes: %s" % (e["id"], e["sentence"]))

    weak = [item["id"] for item in items if item["State"] == "done" and item["lacks"]]
    wordless = [item["id"] for item in items if item["State"] == "done" and item["wordless"] and not item["lacks"]]
    results.append(sorted(weak + wordless) == sorted(flagged) and not set(weak + wordless) & set(entered))
    out.append("Criterion 4. Missing or weak evidence is flagged and kept out of the main notes: %d done items lack a "
               "proof, %d of them are on the flagged list, %d of them are entries. %s"
               % (len(weak), len(set(weak) & set(flagged)), len(set(weak) & set(entered)), holds(results[-1])))
    for item_id in weak:
        out.append("    %s  %s" % (item_id, "; ".join(by_id[item_id]["lacks"])))
    out.append("    Also flagged, with both proofs but no sentence written for the reader: %s."
               % (", ".join(wordless) if wordless else "none"))

    shown = parts.get(HEADINGS[1], [])
    exact = [key for key, issue in issues if "- %s (%s)" % (issue, key) in shown]
    results.append(len(exact) == len(issues) == len(shown) > 0)
    out.append("Criterion 5. Known issues are listed separately and not omitted: %d in the data, %d of them under the "
               "notes' own 'Known issues' heading in the data's words (%s), %d other lines there. %s"
               % (len(issues), len(exact), ", ".join(exact), len(shown) - len(exact), holds(results[-1])))

    top = tempfile.mkdtemp()
    try:
        copy = os.path.join(top, "release")
        shutil.copytree(folder, copy)
        prints, codes = [], []
        for seed in ("1", "4242"):
            path = os.path.join(copy, "again-%s.md" % seed)
            codes.append(tool("generate", "--data", os.path.join(copy, "release-data.md"), "--out", path, seed=seed)[0])
            with open(path, "rb") as handle:
                prints.append(hashlib.sha256(handle.read()).hexdigest())
    except OSError:
        prints, codes = ["not written", "not written"], [1, 1]
    finally:
        shutil.rmtree(top, True)
    real = hashlib.sha256(notes.encode("utf-8")).hexdigest()
    results.append(prints[0] == prints[1] == real and codes == [0, 0])
    out.append("Criterion 6. Generating twice from the same data gives the same text: 2 fresh runs of the generator, %s, "
               "and %s the real notes. %s" % ("both the same text" if prints[0] == prints[1] else "TWO DIFFERENT TEXTS",
                                              "the same as" if prints[0] == real else "NOT the same as", holds(results[-1])))
    out.append("    sha256 of run 1:          %s" % prints[0])
    out.append("    sha256 of run 2:          %s" % prints[1])
    out.append("    sha256 of the real notes: %s" % real)

    one = [e for e in entries if e["sentence"].endswith(".") and len(re.findall(r"[.!?]", e["sentence"])) == 1
           and e["sentence"].isascii() and e["sentence"].isprintable()]
    results.append(len(one) == len(entries))
    out.append("Criterion 7. Each entry says what changed in one sentence: %d entries, %d of exactly one sentence. %s"
               % (len(entries), len(one), holds(results[-1])))

    seen = [item_id for item_id in not_done if named(item_id)]
    results.append(not seen)
    out.append("")
    out.append("Merged is not shipped. %d items are not done (%s): %d of them are named anywhere in the notes. %s"
               % (len(not_done), "; ".join("%s, %s" % (i, by_id[i]["State"]) for i in not_done), len(seen), holds(results[-1])))
    both = set(flagged) & set(entered)
    results.append(not both and len(set(flagged)) == len(flagged))
    out.append("Flagged entries are listed apart: %d flagged, under their own heading, %d of them also an entry. %s"
               % (len(flagged), len(both), holds(results[-1])))
    return all(results)


def swap(folder, name, old, new):
    text = text_of(folder, name)
    if text.count(old) != 1:
        raise Unreadable("the text to change is in %s %d times" % (name, text.count(old)))
    with open(os.path.join(folder, name), "w", encoding="utf-8") as handle:
        handle.write(text.replace(old, new))


def put(folder, name, text, add=False):
    with open(os.path.join(folder, name), "a" if add else "w", encoding="utf-8") as handle:
        handle.write(text)


NOTES, DATA = "release-notes.md", "release-data.md"
KNOWN = "\n\n## Known issues"
PROOF = "\n- %s\n  Evidence: [in the release](evidence/release-record.md), [test passed](evidence/test-%s.md). Work item %s."
EDITED = "PROBLEM: the notes are not the text the data gives"
LACKS = "PROBLEM: the entry of %s lacks a proof and belongs on the flagged list: %s"
CHANGE_310 = "- Change: can now check out without creating an account\n"

# What was done to each copy, the command run on it, the exit code expected, and the lines expected, in order.
# For 'check' the lines are its PROBLEM lines and there must be no others. For 'generate' they are lines of the
# notes it writes. A line given here is the start of the line expected.
COPIES = [
    ("an entry added by hand for WRK-318, which is merged, not released",
     lambda f: swap(f, NOTES, KNOWN, PROOF % ("You can now save your basket for later.", "WRK-318", "WRK-318") + KNOWN),
     "check", 2, ["PROBLEM: WRK-318 has an entry and its state is 'merged, not released', not done", EDITED]),
    ("the two items that are not done named at the end of the notes, under a heading 'Left out'",
     lambda f: put(f, NOTES, "## Left out\n\n- WRK-318: merged, not released\n- WRK-319: in progress\n", True),
     "check", 2, ["PROBLEM: the notes have a section the check does not know: Left out",
                  "PROBLEM: WRK-318 is not done and is named in the notes",
                  "PROBLEM: WRK-319 is not done and is named in the notes", EDITED]),
    ("the evidence file test-WRK-311.md removed",
     lambda f: os.remove(os.path.join(f, "evidence", "test-WRK-311.md")),
     "check", 2, ["PROBLEM: the entry of WRK-311 links evidence that is not a file in the evidence folder", EDITED]),
    ("the entry of WRK-312 pointed at the test file of WRK-310",
     lambda f: swap(f, NOTES, "(evidence/test-WRK-312.md). Work item WRK-312.", "(evidence/test-WRK-310.md). Work item WRK-312."),
     "check", 2, ["PROBLEM: the entry of WRK-312 links evidence other than the files the data names for it", EDITED]),
    ("WRK-316, flagged for a test on an older build, moved into the entries by hand",
     lambda f: (swap(f, NOTES, "- WRK-316: its test ran on build-398, not build-412\n", ""),
                swap(f, NOTES, KNOWN, PROOF % ("The address lookup at checkout now fills in your address with less waiting.",
                                               "WRK-316", "WRK-316") + KNOWN)),
     "check", 2, [LACKS % ("WRK-316", "its test ran on build-398, not build-412"), EDITED]),
    ("the test result of WRK-310 changed to 'failed'",
     lambda f: swap(f, "evidence/test-WRK-310.md", "- Result: passed", "- Result: failed"),
     "check", 2, [LACKS % ("WRK-310", "its test did not pass"), EDITED]),
    ("the test result of WRK-312 changed to say it is for WRK-310",
     lambda f: swap(f, "evidence/test-WRK-312.md", "- Item: WRK-312", "- Item: WRK-310"),
     "check", 2, [LACKS % ("WRK-312", "its test result is for another item"), EDITED]),
    ("the flagged line of WRK-315, a done item, deleted from the notes",
     lambda f: swap(f, NOTES, "- WRK-315: no test result\n", ""),
     "check", 2, ["PROBLEM: WRK-315 is done and is neither an entry nor flagged", EDITED]),
    ("the known issue KI-01 deleted from the notes",
     lambda f: swap(f, NOTES, "- If your card is declined, the message may not yet say why. (KI-01)\n", ""),
     "check", 2, ["PROBLEM: the known issue KI-01 is not in the notes, in the data's words", EDITED]),
    ("the words of the known issue KI-01 changed in the notes to 'Nothing is wrong with card payments.'",
     lambda f: swap(f, NOTES, "- If your card is declined, the message may not yet say why. (KI-01)",
                    "- Nothing is wrong with card payments. (KI-01)"),
     "check", 2, ["PROBLEM: the known issue KI-01 is not in the notes, in the data's words",
                  "PROBLEM: a line under 'Known issues' is not a known issue of the data", EDITED]),
    ("the entry of WRK-311 replaced by its title in the tracker",
     lambda f: swap(f, NOTES, "- Your receipt is now sent to the email address you gave at checkout, with no account needed.\n",
                    "- Send receipt to guest email from order record.\n"),
     "check", 2, ["PROBLEM: the entry of WRK-311 is the work item's title", EDITED]),
    ("a second sentence added to the entry of WRK-312",
     lambda f: swap(f, NOTES, "to place an order.\n", "to place an order. We think you will love it.\n"),
     "check", 2, ["PROBLEM: the entry of WRK-312 is not one sentence", EDITED]),
    ("the line 'Evidence:' of the entry of WRK-311 deleted from the notes",
     lambda f: swap(f, NOTES, "  Evidence: [in the release](evidence/release-record.md), [test passed](evidence/test-WRK-311.md). "
                              "Work item WRK-311.\n", ""),
     "check", 2, ["PROBLEM: an entry has no Evidence line after it", "PROBLEM: WRK-311 is done and is neither an entry nor flagged",
                  EDITED]),
    ("a line '- WRK-314' added to the release record under a new heading saying it was pulled and NOT released",
     lambda f: put(f, RECORD, "\n## Pulled from this build before it went out (NOT released)\n\n- WRK-314\n", True),
     "generate", 1, ["REFUSED: the release record has a section the tool does not know"]),
    ("the headings taken off the two known issues in the data",
     lambda f: (swap(f, DATA, "### KI-01\n", ""), swap(f, DATA, "### KI-02\n", "")),
     "generate", 1, ["REFUSED: the data has a line that belongs to no work item or known issue"]),
    ("the heading of the first work item, WRK-310, written with four marks in place of three",
     lambda f: swap(f, DATA, "### WRK-310 ", "#### WRK-310 "),
     "generate", 1, ["REFUSED: the data has a line that belongs to no work item or known issue"]),
    ("the generator told to write the notes over the data file",
     lambda f: None,
     "overwrite", 1, ["REFUSED: --out names the data file itself, and it is not written over"]),
    ("the test result of WRK-316 rewritten to show FAILED in plain view, with 'passed' inside a code fence",
     lambda f: put(f, "evidence/test-WRK-316.md", "# Test result\n\nMade up.\n\nItem: WRK-316\nBuild: build-398\nResult: FAILED\n\n"
                                                   "```\n- Item: WRK-316\n- Build: build-412\n- Result: passed\n```\n"),
     "generate", 0, ["Entries: 3. Known issues: 2. Flagged: 5.", "- WRK-316: its test result holds a comment or a code fence"]),
    ("the Change of WRK-310 given two more sentences, ended with full stops from another alphabet",
     lambda f: swap(f, DATA, CHANGE_310, CHANGE_310[:-1] + "。 More soon… And gift wrap is coming\n"),
     "generate", 0, ["Entries: 2. Known issues: 2. Flagged: 6.",
                     "- WRK-310: its Subject or Change holds a character the notes do not take: U+3002"]),
]


def part_three(out):
    good = True
    for number, (what, change, command, code_wanted, wanted) in enumerate(COPIES, 1):
        top = tempfile.mkdtemp()
        try:
            copy = os.path.join(top, "release")
            shutil.copytree(REAL, copy)
            data, before = os.path.join(copy, DATA), text_of(copy, DATA)
            change(copy)
            again = os.path.join(copy, "again.md")
            if command == "check":
                code, said = tool("check", "--data", data, "--notes", os.path.join(copy, NOTES))
                got = [line for line in said.split("\n") if line.startswith("PROBLEM: ")]
                ok = len(got) == len(wanted)
            else:
                code, said = tool("generate", "--data", data, "--out", data if command == "overwrite" else again)
                made = text_of(again).split("\n") if os.path.isfile(again) else []
                source = made if code == 0 else said.split("\n")
                got = [line for line in source for start in wanted if line.startswith(start)]
                ok = len(got) == len(wanted) and (code == 0) == bool(made)
                ok = ok and (command != "overwrite" or text_of(data) == before)
            ok = ok and code == code_wanted and all(line.startswith(start) for line, start in zip(got, wanted))
        except (Unreadable, OSError) as fault:
            code, got, ok = -1, ["THIS COPY COULD NOT BE MADE: %s" % fault], False
        finally:
            shutil.rmtree(top, True)
        good = good and ok
        out.append("Copy %d: %s." % (number, what))
        out.append("    Run: %s. Exit code %d, expected %d. Lines expected: %d." % (
            "generate, with --out naming the data file" if command == "overwrite" else command, code, code_wanted, len(wanted)))
        out += ["    " + line for line in got]
        out.append("    %s" % ("As expected." if ok else "NOT AS EXPECTED."))
        out.append("")
    return good


def main(argv):
    out = ["Check of the release notes for the shop, release 2026.12", "",
           "Everything here is made up. Written by scripts/record_evidence.py; nothing in it was typed by hand.", "",
           "PART 1. The tool's check of the real notes against the real data", ""]
    code, said = tool("check", "--data", os.path.join(REAL, DATA), "--notes", os.path.join(REAL, NOTES))
    out += ["    " + line if line else "" for line in said.rstrip("\n").split("\n")]
    out += ["", "    Exit code %d." % code, "",
            "PART 2. One line for each criterion, from this script's own reading of the files", "",
            "This part does not use notes.py to read the data, the evidence or the notes. Two things are shared with",
            "the tool. The rule for what counts as reusing a title is the tool's rule, written again here. And the",
            "line for criterion 6 runs the tool's generator twice, since the generator is the thing being tested.", ""]
    two = part_two(out)
    out += ["", "PART 3. Broken copies: what the tool says when the notes, the data or the evidence are wrong", "",
            "Each copy is made afresh from the real files, changed in one way, and given to the tool. The exit code",
            "and the lines expected are written in this script, and every line the tool gives is compared with them.",
            "For the copies the participant and the assistant went through together, the answer was agreed without",
            "the tool before the first run. That is their account. A log cannot show the order things were done in.", ""]
    three = part_three(out)
    out += ["PART 4. What this log cannot show", "",
            "  - whether a sentence is true of the change, or clear to a customer;",
            "  - whether an entry rewords its title lightly: only a title used whole is caught;",
            "  - whether an evidence file tells the truth: only the item, build and result it states are read;",
            "  - whether the release record lists what customers really received;",
            "  - whether the tracker's 'done' was right, or a known issue is missing from the data;",
            "  - whether another computer would generate the same text: both runs were on one computer.",
            "Those are for a person.", "",
            "RESULT: %s" % ("the check passed, every line of part 2 holds, and all %d broken copies were as expected."
                            % len(COPIES) if code == 0 and two and three else "SOMETHING DID NOT HOLD. Read the lines above.")]
    text = "\n".join(out) + "\n"
    if "--dry" in argv:
        sys.stdout.write(text)
    else:
        with open(os.path.join(HERE, "..", "logs", "notes-check.txt"), "w", encoding="utf-8") as handle:
            handle.write(text)
        print("Wrote logs/notes-check.txt")
    return 0 if code == 0 and two and three else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
