#!/usr/bin/env python3
"""Record the trace log of the change-impact quest.

    python3 -B record_evidence.py          writes logs/trace-run.txt
    python3 -B record_evidence.py --dry    prints it and writes nothing

Everything happens on copies in a temporary folder, which is removed at the end. Nothing is contacted. No time of
day is recorded.

The made-up repository is context/impact/sample-repo: 19 invented files of an invented restaurant-booking
program in five areas, one proposed change (changes/CHG-1.yaml) and a README.

Each numbered check says where its answer comes from:
  [by hand]         facts worked out from the files of the sample repository without the tool, shown to the
                    participant and agreed BEFORE the tool was written: which requirements the change reaches
                    and how far away, which of the 19 files goes in which of the four piles, the line each
                    mark and each old word is on, the mark that names a requirement that does not exist, that
                    no release file names the change, and which files are marked for each reached requirement.
                    They are written in this script as paths, identifiers and line numbers. A check compares
                    where the tool put them. The tool's sentences were not predicted and are not compared. A
                    check does lean on some of the tool's words to find its way: the headings of the report's
                    sections and of the four piles, the words "named by the change", "step away" and
                    "nothing marked", and the shape of an evidence line (`file` line N: `the line`).
  [by hand, later]  facts worked out from the files and the rules by the assistant, without running the tool,
                    but AFTER the list above was agreed: what changes when the change gives no old words, where
                    a hidden file and an emptied area end up, and what the two traces back from a test pass. Weaker than [by hand]: the same author wrote
                    the rule and the expectation.
  [second way]      worked out again by this script from its own reading of the copied files. It finds marks
                    and old words with its own few lines and uses none of the tool's code.
  [inputs file]     read from the sample repository. Such a check tests the inputs, not the tool.
  [the folder]      read from the temporary folder after a run, by this script
  [second sum]      a checksum (a fingerprint of a file's bytes) taken by another program, /usr/bin/shasum
  [tool's words]    what the tool printed, compared with something else (named in the check)
  [another run]     a further run of the tool
  [this log]        read from the text of the log itself
  [handed in]       the report in the repository, context/impact/impact-report.md, read as bytes
  [this script]     read from the by-hand answers written in this script. A guard on this script.
  [kept files]      checksums, taken by this script, of the tool and the sample repository where they are kept.
                    A guard on this script, not a test of the tool.

If a check cannot be made at all (a file it needs is not there), that is recorded as a FAILED line.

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
TOOL = os.path.join(PARTICIPANT, "skills", "ba-change-impact", "impact.py")
REPO = os.path.join(PARTICIPANT, "context", "impact", "sample-repo")
REPORT = os.path.join(PARTICIPANT, "context", "impact", "impact-report.md")
LOGS = os.path.join(HERE, "..", "logs")

AREAS = [("requirements", "Requirements", "depends-on"), ("src", "Code", "implements"), ("tests", "Tests", "verifies"),
         ("docs", "Documentation", "describes"), ("release", "Release", "includes")]
PILES = ["Affected, found by identifier", "Affected, found by the old words only", "Checked and not affected",
         "Could not be traced"]
PRINTED = ["AFFECTED, FOUND BY IDENTIFIER", "AFFECTED, FOUND BY THE OLD WORDS ONLY", "CHECKED AND NOT AFFECTED",
           "COULD NOT BE TRACED"]

# ---- [by hand]: agreed before the tool was written.
BY_HAND_REACHED = {"REQ-3": 0, "REQ-7": 1, "REQ-9": 2}
BY_HAND_PILES = {  # area: [by identifier, by old words only, checked and not affected, could not be traced]
    "Requirements": [["requirements/REQ-3.md", "requirements/REQ-7.md", "requirements/REQ-9.md"], [],
                     ["requirements/REQ-1.md", "requirements/REQ-12.md"], []],
    "Code": [["src/booking.py", "src/kitchen.py", "src/seating.py"], ["src/confirmation.py"], ["src/hours.py"], []],
    "Tests": [["tests/test_booking.py", "tests/test_seating.py"], [], ["tests/test_hours.py"], []],
    "Documentation": [["docs/guide.md"], ["docs/faq.md"], ["docs/opening.md"], ["docs/history.md"]],
    "Release": [["release/notes-2.3.md"], [], ["release/notes-2.4.md"], []],
}
BY_HAND_EVIDENCE = {  # the affected file: the (file, line number) pairs that show why
    "requirements/REQ-3.md": [("changes/CHG-1.yaml", 4), ("requirements/REQ-3.md", 1), ("requirements/REQ-3.md", 3)],
    "requirements/REQ-7.md": [("requirements/REQ-7.md", 3)],
    "requirements/REQ-9.md": [("requirements/REQ-9.md", 3)],
    "src/booking.py": [("src/booking.py", 2)],
    "src/kitchen.py": [("src/kitchen.py", 2)],
    "src/seating.py": [("src/seating.py", 2)],
    "src/confirmation.py": [("src/confirmation.py", 4)],
    "tests/test_booking.py": [("tests/test_booking.py", 2)],
    "tests/test_seating.py": [("tests/test_seating.py", 2)],
    "docs/guide.md": [("docs/guide.md", 3), ("docs/guide.md", 9)],
    "docs/faq.md": [("docs/faq.md", 5)],
    "release/notes-2.3.md": [("release/notes-2.3.md", 3)],
}
BY_HAND_DEAD_MARKS = [("REQ-8", "tests/test_seating.py", 2)]
BY_HAND_MARKED = {  # reached requirement: what is marked with it in code, tests, documentation, release
    "REQ-3": ["src/booking.py", "tests/test_booking.py", "docs/guide.md", "release/notes-2.3.md"],
    "REQ-7": ["src/seating.py", "tests/test_seating.py", None, None],
    "REQ-9": ["src/kitchen.py", None, None, None],
}
# ---- [by hand, later]: worked out from the rules after the list above was agreed.
LATER_NO_WORDS_UNTRACED = ["docs/faq.md", "docs/history.md", "src/confirmation.py"]
LATER_BACK = {"tests/test_seating.py": (["REQ-7", "REQ-3"], ["REQ-8"]), "tests/test_booking.py": (["REQ-3"], [])}

EVIDENCE = re.compile(r"  - (.*?): `([^`]+)` line ([0-9]+): `(.*)`$")


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def listing(top):
    """Every file and folder under top, as paths from top."""
    found = set()
    for folder, names, files in os.walk(top):
        for name in names + files:
            found.add(os.path.relpath(os.path.join(folder, name), top))
    return found


def contents(top):
    """{path: checksum} of every file under top, taken by this script."""
    return {name: sha(os.path.join(top, name)) for name in sorted(listing(top)) if os.path.isfile(os.path.join(top, name))}


def shasum(folder, names):
    """Checksums by another program. {name: sum}"""
    done = subprocess.run(["/usr/bin/shasum", "-a", "256"] + list(names), capture_output=True, text=True, cwd=folder)
    if done.returncode != 0:
        raise RuntimeError("shasum could not be run: " + done.stderr.strip().replace(folder, "(the copy)"))
    return {line.split(None, 1)[1]: line.split()[0] for line in done.stdout.strip().split("\n")}


# ---------------------------------------------------------------- this script's own reading of the repository

def own_lines(repo):
    """{path: [its lines]} for every file of the five areas, read without the tool."""
    found = {}
    for folder, _, _ in AREAS:
        for where, names, files in os.walk(os.path.join(repo, folder)):
            for name in files:
                path = os.path.relpath(os.path.join(where, name), repo)
                with open(os.path.join(repo, path), encoding="utf-8") as f:
                    found[path] = f.read().split("\n")
    return found


def own_marks(path, lines):
    """[(requirement, line number)] named by the mark of the file's own area."""
    mark = "@" + dict((folder, mark) for folder, _, mark in AREAS)[path.split("/")[0]] + " "
    return [(name, number) for number, line in enumerate(lines, 1) if mark in line
            for name in re.findall(r"REQ-[0-9]+", line[line.index(mark):])]


def own_change(repo):
    """(the requirements the change is about, its old words), read without the tool."""
    with open(os.path.join(repo, "changes", "CHG-1.yaml"), encoding="utf-8") as f:
        lines = f.read().split("\n")
    about = next(line for line in lines if line.startswith("changes:"))
    words = next(line for line in lines if line.startswith("old_text:"))
    return re.findall(r"REQ-[0-9]+", about), re.findall(r'"([^"]*)"', words)


def own_reach(files, about):
    """{requirement: steps away}. Round after round: whatever leans on something already reached is added."""
    leans = {os.path.basename(path)[:-3]: [name for name, _ in own_marks(path, lines)]
             for path, lines in files.items() if path.startswith("requirements/")}
    reached, steps = {name: 0 for name in about}, 0
    while True:
        steps += 1
        new = [name for name, on in leans.items() if name not in reached and any(other in reached for other in on)]
        if not new:
            return reached, set(leans)
        for name in new:
            reached[name] = steps


def stands_alone(line, at, length):
    before = line[at - 1] if at else " "
    after = line[at + length] if at + length < len(line) else " "
    return not (before.isalnum() or before == "_" or after.isalnum() or after == "_")


def own_word_lines(lines, words):
    """The numbers of the lines that hold one of the old words, standing alone, whatever the capitals."""
    found = []
    for number, line in enumerate(lines, 1):
        low = line.lower()
        for word in words:
            at = low.find(word.lower())
            while at >= 0:
                if stands_alone(low, at, len(word)) and number not in found:
                    found.append(number)
                at = low.find(word.lower(), at + 1)
    return found


def own_piles(files, reached, existing, words):
    """{path: 0, 1, 2 or 3}: the pile each file goes in, by the four rules in their order."""
    piles = {}
    for path, lines in files.items():
        names = [name for name, _ in own_marks(path, lines)]
        is_requirement = path.startswith("requirements/")
        if (os.path.basename(path)[:-3] in reached) if is_requirement else any(name in reached for name in names):
            piles[path] = 0
        elif own_word_lines(lines, words):
            piles[path] = 1
        elif not is_requirement and (not names or any(name not in existing for name in names)):
            piles[path] = 3
        else:
            piles[path] = 2
    return piles


# ---------------------------------------------------------------- reading what the tool wrote and printed

def sections(report):
    """{the first words of a "## " heading: its body}"""
    return {part.split("\n", 1)[0]: part.split("\n", 1)[1] for part in report.split("\n## ")[1:]}


def area_section(report, title):
    return next(body for head, body in sections(report).items() if re.match(r"[1-5]\. " + title + " ", head))


def read_area(body):
    """(the "How this area was checked" line, {pile: (the number in its heading, says None, [items])}).
    An item is [path, what the report says of it, [(reason, file, line number, the line)]]."""
    parts = body.split("\n### ")
    piles = {}
    for part in parts[1:]:
        head, _, rest = part.partition("\n")
        name, _, count = head.rpartition(": ")
        lines = [line for line in rest.split("\n") if line.strip()]
        items = []
        for line in ([] if lines == ["None."] else lines):
            if line.startswith("- `"):
                found = re.match(r"- `([^`]+)`: (.*)$", line)
                items.append([found.group(1), found.group(2), []])
            else:
                found = EVIDENCE.match(line)
                if not found or not items:
                    raise ValueError("a line of the report that is neither an item nor evidence: " + line)
                items[-1][2].append((found.group(1), found.group(2), int(found.group(3)), found.group(4)))
        piles[name] = (int(count), lines == ["None."], items)
    return parts[0].strip(), piles


def table(body):
    """The rows of the first table of a section, without its two heading lines."""
    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in body.split("\n") if line.startswith("|")]
    return rows[2:]


def steps_of(words):
    if words in ("named by the change", "direct"):
        return 0
    return int(re.match(r"([0-9]+) steps? away$", words).group(1))


def printed_piles(said):
    """{printed heading: (the number in it, [paths under it])}"""
    found, now = {}, None
    for line in said.split("\n"):
        head = re.match(r"([A-Z][A-Z, ]+): ([0-9]+)$", line)
        if head and head.group(1) in PRINTED:
            now = head.group(1)
            found[now] = (int(head.group(2)), [])
        elif not line.startswith(" "):
            now = None
        elif now and re.match(r"  `([^`]+)`", line):
            found[now][1].append(re.match(r"  `([^`]+)`", line).group(1))
    return found


def back_names(said):
    """(the requirements a trace back shows, in order; the names it says lead nowhere)"""
    found, nowhere = [], []
    for line in said.split("\n"):
        name = re.match(r" +(REQ-[0-9]+)  (.*)$", line)
        if name:
            (nowhere if "NO SUCH REQUIREMENT" in name.group(2) else found).append(name.group(1))
    return found, nowhere


class Log:
    def __init__(self, title):
        self.lines = [title, ""]
        self.number = 0
        self.failed = 0
        self.weak = 0

    def say(self, text=""):
        self.lines.append(text)

    def block(self, text):
        self.lines += ["    | " + line for line in text.rstrip("\n").split("\n")]

    def check(self, tag, what, ok, detail=""):
        self.number += 1
        self.failed += not ok
        self.weak += tag in ("inputs file", "kept files", "this log", "this script")
        self.lines.append("  %2d. %s  [%s] %s%s" % (self.number, "ok    " if ok else "FAILED", tag, what, (" " + detail) if detail else ""))

    def text(self):
        return "\n".join(self.lines)


class Scene:
    """A temporary folder with a copy of the tool, a copy of the repository (repo/) and a folder out/ for reports."""

    def __init__(self):
        self.top = tempfile.mkdtemp(prefix="gtq-impact-")
        shutil.copyfile(TOOL, self.path("impact.py"))
        os.chmod(self.path("impact.py"), 0o400)
        self.copy_repo("repo")
        os.mkdir(self.path("out"))

    def copy_repo(self, name):
        shutil.copytree(REPO, self.path(name), ignore=shutil.ignore_patterns(".*"))

    def lock(self, name):
        for folder, names, files in os.walk(self.path(name), topdown=False):
            for file in files:
                os.chmod(os.path.join(folder, file), 0o400)
            os.chmod(folder, 0o500)

    def tool(self, *argv):
        done = subprocess.run([sys.executable, "-B", "impact.py"] + list(argv), capture_output=True, text=True, cwd=self.top)
        return done.returncode, (done.stdout + done.stderr).replace(self.top, "(the copy)"), "python3 -B impact.py " + " ".join(argv)

    def path(self, *parts):
        return os.path.join(self.top, *parts)

    def close(self):
        for folder, names, files in os.walk(self.top):
            os.chmod(folder, 0o755)
        shutil.rmtree(self.top, ignore_errors=True)


def record(scene, log):
    repo = scene.path("repo")
    files = own_lines(repo)
    about, words = own_change(repo)
    log.say("impact.py sha256 %s" % sha(TOOL))
    log.say("In this log \"by hand\" means \"without the tool\". A checksum (sha256) is a fingerprint of a file's bytes:")
    log.say("two files with the same one are, for every practical purpose, the same bytes.")
    log.say("")
    per_area = {title: sum(1 for path in files if path.startswith(folder + "/")) for folder, title, _ in AREAS}
    log.check("inputs file", "the copy of the sample repository holds 21 files: 19 in the five areas (5 requirements, 5 "
              "code, 3 tests, 4 documentation, 2 release), one proposed change and a README",
              len(contents(repo)) == 21 and list(per_area.values()) == [5, 5, 3, 4, 2]
              and sorted(set(contents(repo)) - set(files)) == ["README.md", os.path.join("changes", "CHG-1.yaml")])
    by_hand_all = [path for piles in BY_HAND_PILES.values() for pile in piles for path in pile]
    log.check("this script", "the by-hand piles written in this script hold each of the 19 files once, and all four "
              "piles are in use: 10, 2, 6 and 1",
              sorted(by_hand_all) == sorted(files)
              and [sum(len(piles[i]) for piles in BY_HAND_PILES.values()) for i in range(4)] == [10, 2, 6, 1])
    repo_sums = shasum(repo, sorted(contents(repo)))
    repo_listing = listing(repo)

    # ---------------- step 1
    log.say("")
    log.say("STEP 1. Trace the change CHG-1 and write the report. What the tool printed, in full:")
    code, said, shown = scene.tool("trace", "--repo", "repo", "--change", "CHG-1", "--out", "out/impact-report.md")
    log.say("    $ " + shown)
    log.block(said)
    report_bytes = read_bytes(scene.path("out", "impact-report.md"))
    report = report_bytes.decode("utf-8")
    parts = sections(report)
    areas = {title: read_area(area_section(report, title)) for _, title, _ in AREAS}
    log.say("")
    summary = parts["Summary"].split("\nRequirements the change reaches")
    reach_rows = table(summary[1])
    log.check("by hand", "the trace ended with exit code 0, and the report says the change reaches REQ-3 (named by the "
              "change), REQ-7 (1 step away, through REQ-3) and REQ-9 (2 steps away, through REQ-7), and no other",
              code == 0 and {row[0]: steps_of(row[1]) for row in reach_rows} == BY_HAND_REACHED
              and [row[2] for row in reach_rows] == ["-", "REQ-3", "REQ-7"])
    log.check("the folder", "the report has a section for each of the five areas: requirements, code, tests, "
              "documentation and release, in that order (criterion 1)",
              [head.split(" (")[0] for head in parts if re.match(r"[1-5]\. ", head)]
              == ["%d. %s" % (n, title) for n, (_, title, _) in enumerate(AREAS, 1)])
    in_report = {title: [sorted(item[0] for item in areas[title][1][pile][2]) for pile in PILES] for _, title, _ in AREAS}
    log.check("by hand", "in each area, each of the four piles holds the files agreed by hand: all 19 files, each in "
              "one pile", in_report == {title: [sorted(pile) for pile in piles] for title, piles in BY_HAND_PILES.items()})
    log.check("by hand", "the summary table counts them the same way: 5 lines, one per area, of the number of files and "
              "of the four piles",
              table(summary[0]) == [[title, str(sum(len(pile) for pile in BY_HAND_PILES[title]))]
                                    + [str(len(pile)) for pile in BY_HAND_PILES[title]] for _, title, _ in AREAS])

    # ---------------- step 2
    log.say("")
    log.say("STEP 2. Read the report it wrote. Does every listed impact cite a file, and is what could not be traced reported?")
    affected = [item for title in areas for pile in PILES[:2] for item in areas[title][1][pile][2]]
    evidence = [(item[0], piece) for item in affected for piece in item[2]]
    log.say("    The report lists %d affected files and gives %d pieces of evidence under them. For example:" % (len(affected), len(evidence)))
    log.block("\n".join(line for line in area_section(report, "Tests").split("\n### ")[1].split("\n") if line.strip()))
    log.say("")
    log.check("the folder", "every affected file in the report has at least one piece of evidence under it, and every "
              "piece names a file and a line number and shows a line that is not empty (criterion 2)",
              len(affected) == 12 and all(item[2] for item in affected)
              and all(file and number >= 1 and text for _, (_, file, number, text) in evidence))
    real = all(os.path.isfile(os.path.join(repo, file)) and number <= len(read_lines(repo, file))
               and read_lines(repo, file)[number - 1].strip() == text for _, (_, file, number, text) in evidence)
    log.check("second way", "every piece of evidence is true to the repository: this script opened each file named, "
              "went to the line number given, and found there the line the report shows. The report shows a line "
              "without the spaces at its two ends, and so does this comparison (criterion 2)", real)
    log.check("by hand", "the evidence under each affected file is the file and line agreed by hand: 15 pieces, "
              "among them `changes/CHG-1.yaml` line 4 for REQ-3 and line 2 of `tests/test_seating.py`",
              {item[0]: sorted((file, number) for _, file, number, _ in item[2]) for item in affected}
              == {path: sorted(pairs) for path, pairs in BY_HAND_EVIDENCE.items()})
    untraced = [item for title in areas for item in areas[title][1][PILES[3]][2]]
    log.check("by hand", "what could not be traced is reported, and not counted as unaffected: `docs/history.md` is "
              "under \"Could not be traced\" in the documentation section and is not under \"Checked and not "
              "affected\" anywhere (criterion 4)",
              [item[0] for item in untraced] == ["docs/history.md"] and bool(untraced[0][1])
              and "docs/history.md" not in [item[0] for title in areas for item in areas[title][1][PILES[2]][2]])
    log.check("the folder", "no area is silent about it: each of the five sections has all four piles, each heading "
              "gives a number, the number is the number of files listed under it, and a pile of 0 says \"None.\" "
              "(criteria 3 and 4)",
              all(list(areas[title][1]) == PILES and all(count == len(items) and said_none == (count == 0)
                                                         for count, said_none, items in areas[title][1].values()) for title in areas))
    hows = [areas[title][0] for _, title, _ in AREAS]
    log.check("the folder", "each area says how it was checked: how many of its files were read (all of them: this "
              "script counts the same), which mark was followed, and what every line was searched for. That a search "
              "was made is the tool's own statement; checks 18 and 13 search again without the tool (criterion 3)",
              hows == ["How this area was checked: %d of %d files read. In each, the mark `@%s` was followed, and every "
                       "line was searched for the old words and for the name CHG-1." % (per_area[title], per_area[title], mark)
                       for _, title, mark in AREAS])
    clear = [item for title in areas for item in areas[title][1][PILES[2]][2]]
    log.check("second way", "each of the 6 files under \"Checked and not affected\" says why: the requirement its mark "
              "names, with the line, or that no chain leads to it; and that neither the old words nor the name CHG-1 "
              "is in it. This script went to each line named and found that mark there, and searched each of the 6 "
              "files itself: no old words, and no \"CHG-1\". For the two requirements among them, \"no chain leads to "
              "it\" is the tool's sentence here; check 17 works the reach out again without the tool (criterion 3)",
              len(clear) == 6 and all(clear_is_explained(repo, item, words) for item in clear))
    dead = [(found.group(1), found.group(2), int(found.group(3))) for found in
            re.finditer(r"^- (REQ-[0-9]+): `([^`]+)` line ([0-9]+): ", parts["6. Marks that name something the repository does not have"], re.M)]
    log.check("by hand", "the mark that leads nowhere is reported: REQ-8, on line 2 of `tests/test_seating.py`; and the "
              "report says that no file in release/ carries a mark that names CHG-1",
              dead == BY_HAND_DEAD_MARKS and parts["7. The change in release"].strip().startswith("No file in `release/` carries an `@includes` mark that names CHG-1."))
    marked = {row[0]: [None if cell == "nothing marked" else cell.strip("`") for cell in row[2:]]
              for row in table(parts["8. What is marked for each reached requirement"])}
    log.check("by hand", "for each reached requirement the report shows what is marked with it: REQ-3 in all four "
              "other areas, REQ-7 in code and tests only, REQ-9 in code only", marked == BY_HAND_MARKED)
    log.check("the folder", "the report says of itself that its numbers count files and are not an estimate of work",
              "They are not an estimate." in parts["9. What this report cannot tell"])

    # ---------------- step 3
    log.say("")
    log.say("STEP 3. The same answer by another road. This script reads the copied files itself, with its own few lines:")
    reached, existing = own_reach(files, about)
    mine = own_piles(files, reached, existing, words)
    log.say("    it finds the change is about %s, with the old words %s;" % (", ".join(about), ", ".join('"%s"' % w for w in words)))
    log.say("    it reaches %s;" % ", ".join("%s (%d)" % pair for pair in sorted(reached.items(), key=lambda pair: pair[1])))
    log.say("    it puts %s files in the four piles." % ", ".join(str(list(mine.values()).count(i)) for i in range(4)))
    log.check("second way", "this script's own reading reaches the same requirements at the same distances as the "
              "report, and puts each of the 19 files in the pile the report puts it in (criterion 5: the links "
              "are marks that hold identifiers)",
              reached == {row[0]: steps_of(row[1]) for row in reach_rows}
              and all(sorted(path for path, pile in mine.items() if pile == i and path.startswith(folder + "/")) == in_report[title][i]
                      for folder, title, _ in AREAS for i in range(4)))
    word_lines = sorted((path, number) for path, lines in files.items() for number in own_word_lines(lines, words))
    log.check("second way", "this script's own search finds the old words on 5 lines of 4 files, and they are the 5 "
              "lines the report gives as old-words evidence",
              len(word_lines) == 5 and len({path for path, _ in word_lines}) == 4
              and word_lines == sorted((file, number) for _, (reason, file, number, _) in evidence if "old words" in reason))
    printed = printed_piles(said)
    log.check("tool's words", "what the trace printed and what the report says name the same files in the same four "
              "piles. Both come from one part of the tool, so this shows that they agree, not that either is right",
              [(printed[head][0], sorted(printed[head][1])) for head in PRINTED]
              == [(sum(len(in_report[title][i]) for title in in_report), sorted(p for title in in_report for p in in_report[title][i])) for i in range(4)])

    # ---------------- step 4
    log.say("")
    log.say("STEP 4. Trace again, to a second file, and once more over the first. Checksums by /usr/bin/shasum:")
    code2, said2, shown2 = scene.tool("trace", "--repo", "repo", "--change", "CHG-1", "--out", "out/again.md")
    code3, said3, shown3 = scene.tool("trace", "--repo", "repo", "--change", "CHG-1", "--out", "out/impact-report.md")
    sums = shasum(scene.path("out"), ["impact-report.md", "again.md"])
    log.say("    $ " + shown2)
    log.say("    $ " + shown3)
    log.say("    $ (in out/) /usr/bin/shasum -a 256 impact-report.md again.md")
    log.block("\n".join("%s  %s" % (sums[name], name) for name in ("impact-report.md", "again.md")))
    log.check("second sum", "the report is the same every time: the two files have one checksum, and the report written "
              "first, read before it was written over, had the same bytes (criterion 7)",
              code2 == 0 and code3 == 0 and sums["impact-report.md"] == sums["again.md"]
              and hashlib.sha256(report_bytes).hexdigest() == sums["again.md"])
    log.check("tool's words", "the checksum each of the three runs printed is the one shasum gives",
              all(text.strip().split("\n")[-1].endswith("sha256 " + sums["again.md"]) for text in (said, said2, said3)))
    log.check("the folder", "the report does not hold the folder it was made from: the folder's name is not in it, "
              "and nothing in it begins with \"/\" and a letter, as a full path would. It holds no date written as "
              "year-month-day. A date written another way would not be seen by this check; that the three runs "
              "gave the same bytes speaks against one, as far as runs seconds apart can",
              scene.top not in report and os.path.basename(scene.top) not in report
              and not re.search(r"(?:^|[\s`(\"'])/[A-Za-z]", report, re.M)
              and not re.search(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", report))

    # ---------------- step 5
    log.say("")
    log.say("STEP 5. The trace only reads. The repository copy after the three traces, and three more tries:")
    log.check("second sum", "after three traces the copy of the repository holds the same 21 files and no other, and "
              "shasum gives each the checksum it had before (criterion 6)",
              listing(repo) == repo_listing and shasum(repo, sorted(contents(repo))) == repo_sums)
    before = contents(scene.top)
    code, inside, shown = scene.tool("trace", "--repo", "repo", "--change", "CHG-1", "--out", "repo/docs/impact-report.md")
    log.say("    $ " + shown)
    log.block(inside)
    log.check("another run", "asked to write the report INSIDE the repository, the tool refuses: exit code 1, one line "
              "that starts with REFUSED, and every file in the temporary folder is as it was (criterion 6)",
              code == 1 and inside.startswith("REFUSED: ") and len(inside.strip().split("\n")) == 1 and contents(scene.top) == before)
    code, plain, shown = scene.tool("trace", "--repo", "repo", "--change", "CHG-1")
    log.say("    $ " + shown + "      (output not repeated: see the check)")
    log.check("another run", "without --out the trace prints the same findings and writes nothing at all",
              code == 0 and said.startswith(plain.rstrip("\n")) and contents(scene.top) == before)
    scene.copy_repo("locked")
    scene.lock("locked")
    code, locked, shown = scene.tool("trace", "--repo", "locked", "--change", "CHG-1", "--out", "out/locked.md")
    log.say("    $ " + shown + "      (locked/ is a second copy in which no file or folder may be written)")
    log.check("another run", "on a copy of the repository that cannot be written to, the trace works all the same and "
              "gives the same report, byte for byte: it asks for nothing but reading (criterion 6)",
              code == 0 and not os.access(scene.path("locked", "docs"), os.W_OK)
              and read_bytes(scene.path("out", "locked.md")) == report_bytes)

    # ---------------- step 6
    log.say("")
    log.say("STEP 6. Identifiers, not only text. A copy of the repository whose change gives NO old words is traced.")
    log.say("The 10, 6 and 3 files below are compared with lists written in this script, not with the first run:")
    scene.copy_repo("no-words")
    change = scene.path("no-words", "changes", "CHG-1.yaml")
    with open(change, encoding="utf-8") as f:
        original = f.read()
    with open(change, "w", encoding="utf-8") as f:
        f.write(original.replace('old_text: ["6 guests", "six guests"]', "old_text: []"))
    code, bare, shown = scene.tool("trace", "--repo", "no-words", "--change", "CHG-1")
    log.say("    $ " + shown)
    log.block("\n".join(line for line in bare.split("\n") if re.match(r"[A-Z][A-Z, ]+: [0-9]+$|  `", line)
                        and not line.startswith("MARKS")).split("\nMARKS")[0])
    bare_piles = printed_piles(bare)
    by_hand = [sorted(path for piles in BY_HAND_PILES.values() for path in piles[i]) for i in range(4)]
    log.check("by hand, later", "the copy differs from the repository in that one line. With nothing to search for, the "
              "same 10 files are still found by identifier: none of them was found through text (criterion 5)",
              code == 0 and original.count('old_text: ["6 guests", "six guests"]') == 1
              and sorted(bare_piles[PRINTED[0]][1]) == by_hand[0])
    log.check("by hand, later", "the two files that only the old words had found are no longer called affected, and "
              "are NOT called unaffected either: `src/confirmation.py` and `docs/faq.md` join `docs/history.md` "
              "under \"could not be traced\" (criterion 4)",
              bare_piles[PRINTED[1]] == (0, []) and sorted(bare_piles[PRINTED[3]][1]) == LATER_NO_WORDS_UNTRACED
              and sorted(bare_piles[PRINTED[2]][1]) == by_hand[2])
    log.say("    Its opening warning, and how it says each area was checked:")
    log.block("\n".join(line for line in bare.split("\n") if line.startswith(("A WEAKER", "  How each area"))))
    log.check("another run", "the tool does not claim a search it did not make: with no old words it says the search for "
              "old words did not run, and nowhere says that lines were searched for the old words or that none of "
              "the old words was found. This is the \"weak search\" of the quest's hint, said out loud (criterion 3)",
              "the search for old words did not run" in bare and "NO LINE WAS SEARCHED FOR OLD WORDS" in bare
              and "searched for the old words" not in bare and "none of the old words" not in bare)

    # ---------------- step 7
    log.say("")
    log.say("STEP 7. Nothing is passed over in silence. A copy with a hidden file in src/ and with docs/ emptied is traced:")
    scene.copy_repo("hidden")
    with open(scene.path("hidden", "src", ".hidden.py"), "w", encoding="utf-8") as f:
        f.write("# @implements REQ-3\nWe take 6 guests.\n")
    for name in os.listdir(scene.path("hidden", "docs")):
        os.remove(scene.path("hidden", "docs", name))
    code, hidden, shown = scene.tool("trace", "--repo", "hidden", "--change", "CHG-1")
    log.say("    $ " + shown)
    log.block("\n".join(line for line in hidden.split("\n") if line.startswith(("  Code:", "  Documentation:", "COULD NOT"))
                        or ".hidden" in line))
    hidden_piles = printed_piles(hidden)
    log.check("by hand, later", "the hidden file `src/.hidden.py`, which the tool does not open, is not dropped: it is "
              "the one entry under \"could not be traced\", and the code area counts 6 entries, not 5 (criterion 4)",
              code == 0 and hidden_piles[PRINTED[3]] == (1, ["src/.hidden.py"]) and "  Code: 6 files: 3 / 1 / 1 / 1" in hidden
              and all("src/.hidden.py" not in hidden_piles[PRINTED[i]][1] for i in range(3)))
    log.check("by hand, later", "the emptied area is reported as an area where nothing could be checked, in words that "
              "say this is not \"no impact\"; it is not left out and not called clean (criteria 1 and 3)",
              "  Documentation: NO FILES in docs/. Nothing could be checked there: that is not 'no impact'." in hidden)

    # ---------------- step 8
    log.say("")
    log.say("STEP 8. The other direction: from a test back to the requirement (the stretch goal).")
    before = contents(scene.top)
    for start in ("tests/test_seating.py", "tests/test_booking.py"):
        code, back, shown = scene.tool("back", "--repo", "repo", "--from", start)
        log.say("    $ " + shown)
        log.block(back)
        wanted, nowhere = LATER_BACK[start]
        if nowhere:
            log.check("by hand, later", "from `tests/test_seating.py` the trace goes back to REQ-7 and from there to REQ-3, "
                      "the requirement the change is about; REQ-8 is shown as a name that leads nowhere",
                      code == 0 and back_names(back) == (wanted, nowhere))
        else:
            log.check("by hand, later", "from `tests/test_booking.py` the trace goes back to REQ-3 and stops there: REQ-3 "
                      "leans on nothing", code == 0 and back_names(back) == (wanted, nowhere))
    log.check("the folder", "the two traces back wrote nothing: every file in the temporary folder has the checksum "
              "it had before them", contents(scene.top) == before)
    log.check("second sum", "at the end of all the runs the copy of the repository is still as it was at the start: "
              "the same 21 files, each with its first checksum (criterion 6)",
              listing(repo) == repo_listing and shasum(repo, sorted(contents(repo))) == repo_sums)
    return report_bytes


def read_lines(repo, file):
    with open(os.path.join(repo, file), encoding="utf-8") as f:
        return f.read().split("\n")


def clear_is_explained(repo, item, words):
    """True if a "checked and not affected" line gives its reason, the line it names holds that mark, and this
    script's own search finds neither the old words nor the change's name in the file."""
    path, says = item[0], item[1]
    lines = read_lines(repo, path)
    if not says.endswith("none of the old words, nor the name CHG-1, is on any of its lines"):
        return False
    if own_word_lines(lines, words) or "CHG-1" in "\n".join(lines):
        return False
    if path.startswith("requirements/"):
        return says.startswith("no chain of @depends-on leads from the change to " + os.path.basename(path)[:-3])
    found = re.match(r"its @([a-z-]+) names (REQ-[0-9]+) \(line ([0-9]+)\), which the change does not reach", says)
    if not found:
        return False
    line = lines[int(found.group(3)) - 1]
    return "@" + found.group(1) + " " in line and found.group(2) in line


NOT_SHOWN = [
    "What this does not show:",
    "- Anything about a real project. The repository is invented. No real repository, tracker or other system was read.",
    "- That a mark is TRUE. The tool follows the identifiers it finds. A file marked with the wrong requirement is",
    "  followed to the wrong place, and a file that should carry a mark and does not is only \"could not be traced\".",
    "- That an affected file has to change, or how much work that is. The tool counts files and estimates nothing.",
    "- That the old limit is found when it is said in other words. Only the two old words of the change are searched",
    "  for. `src/booking.py` holds the limit as a number in the code, and is found by its mark, not by the search.",
    "- That [second way] is independent of the tool's author. The same assistant wrote the tool and this script. The",
    "  script shares no code with the tool, and that is all.",
    "- That the facts tagged [by hand, later] were predicted. They were worked out without the tool, but after the",
    "  first by-hand list was agreed, by the same author who was writing the rules.",
    "- That every odd repository is handled. One hidden file and one emptied area were tried here. Linked folders,",
    "  folders that cannot be opened, unreadable files and others are in the tests, not in this log.",
    "- That the same report comes out on another machine or another version of Python. The runs here were on one.",
]


def kept_sums():
    sums = contents(REPO)
    return {name: value for name, value in sums.items() if not name.startswith(".")}, sha(TOOL)


def main(argv):
    if argv not in ([], ["--dry"]):
        print("REFUSED: the only option is --dry")
        return 1
    kept_before = kept_sums()
    scene = Scene()
    log = Log("TRACE RUN: a proposed change is traced through the made-up repository, every listed impact cites a file, "
              "what could not be traced is reported, and the repository is left as it was")
    report = None
    try:
        try:
            report = record(scene, log)
        except Exception as error:  # a check that could not be made is a failed check, and is recorded
            log.check("this script", "every check could be made", False,
                      "stopped by %s: %s" % (type(error).__name__, str(error).replace(scene.top, "(the copy)")))
        log.say("")
        log.say("AFTERWARDS.")
        log.check("handed in", "the report handed in, context/impact/impact-report.md, is byte for byte the report "
                  "written in step 1", report is not None and os.path.isfile(REPORT) and read_bytes(REPORT) == report)
        log.check("kept files", "the tool and the 21 files of the sample repository, where they are kept, have the "
                  "checksums they had when this script started: the script worked on copies",
                  kept_sums() == kept_before and len(kept_before[0]) == 21)
        text = log.text()
        log.check("this log", "nothing above names a folder outside the copy: no home folder and no temporary folder",
                  scene.top not in text and "/Users/" not in text and "/var/" not in text and "/tmp" not in text)
    finally:
        scene.close()
    log.say("")
    log.say("%d checks, %d failed. %d of the %d test only the inputs, this log or this script, not the tool." % (
        log.number, log.failed, log.weak, log.number))
    text = log.text() + "\n\n" + "\n".join(NOT_SHOWN) + "\n"
    if argv:
        print(text)
    else:
        with open(os.path.join(LOGS, "trace-run.txt"), "w", encoding="utf-8") as f:
            f.write(text)
        print("trace-run.txt: %d checks, %d failed" % (log.number, log.failed))
    return 1 if log.failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
