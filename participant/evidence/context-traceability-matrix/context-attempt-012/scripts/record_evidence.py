#!/usr/bin/env python3
"""Record the build log of the traceability-matrix quest.

    python3 -B record_evidence.py          writes logs/trace-run.txt
    python3 -B record_evidence.py --dry    prints it and writes nothing

Everything happens on copies in a temporary folder, which is removed at the end. The data file and the tool are
copied there read-only. Nothing is contacted. No time of day is recorded.

The made-up data is context/trace/data.md: 24 invented records of an invented online shop.

Each numbered check says where its answer comes from:
  [by hand]         facts worked out from data.md without the tool, shown to the participant and agreed BEFORE the
                    tool was written: the cells of the matrix, the orphans, the broken link, the intents with no
                    test, the tests with no intent, the untested implementation and the outcome that rests on it.
                    They are written in this script as identifiers. A check compares which identifiers the tool
                    put where. The tool's sentences were not predicted and are not compared. A check does lean
                    on some of the tool's words to find its way: the headings of the lists, the labels of a
                    trace's closing lines ("Intent reached:"), the stage words in the list of gaps ("no
                    decision"), and the word NONE.
  [by hand, later]  facts worked out from data.md and the rules by the assistant, without running the tool, but
                    AFTER the list above was agreed, while the tool was being designed: two more dead ends, the
                    links that skip a stage, two outcomes with nothing built behind them, the test with
                    nothing built behind it, and the records a backward trace passes on its way. Weaker than [by hand]:
                    the same author wrote the rule and the expectation at the same time.
  [second way]      worked out again by this script from its own reading of the data file, walking FORWARD from
                    each intent. The tool walks back from each record. The script uses none of the tool's code.
  [inputs file]     read from data.md. Such a check tests the inputs, not the tool.
  [the folder]      read from the temporary folder after a run, by this script
  [second sum]      a checksum (a fingerprint of a file's bytes) taken by another program, /usr/bin/shasum
  [tool's words]    what the tool printed, compared with something else (named in the check)
  [another run]     a further run of the tool
  [this log]        read from the text of the log itself
  [handed in]       the matrix in the repository, context/trace/matrix.md, read as bytes by this script
  [this script]     read from the by-hand answers written in this script. A guard on this script.
  [kept files]      checksums, taken by this script, of the tool and the data in the repository. A guard on this
                    script, not a test of the tool.

If a check cannot be made at all (a file it needs is not there), that is recorded as a FAILED line.

Written by an AI assistant (Claude) at the participant's direction.
"""
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PARTICIPANT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
SKILL = os.path.join(PARTICIPANT, "skills", "context-traceability-matrix")
CONTEXT = os.path.join(PARTICIPANT, "context", "trace")
LOGS = os.path.join(HERE, "..", "logs")
KEPT = [os.path.join(SKILL, "trace.py"), os.path.join(CONTEXT, "data.md")]
STAGES = ["INT", "DEC", "WRK", "IMP", "TST", "OUT"]
ID = re.compile(r"\b(?:INT|DEC|WRK|IMP|TST|OUT)-[0-9]+\b")

# ---- [by hand]: agreed before the tool was written. "-" is a gap.
BY_HAND_MATRIX = {
    "INT-01": ["DEC-01", "WRK-01 WRK-02", "IMP-01 IMP-02 IMP-04", "TST-01 TST-04", "OUT-01"],
    "INT-02": ["-", "WRK-03", "IMP-03 IMP-04", "TST-03 TST-04", "-"],
    "INT-03": ["DEC-03", "-", "-", "-", "OUT-03"],
    "INT-04": ["-", "-", "-", "-", "-"],
}
BY_HAND_ORPHANS = ["DEC-07", "WRK-07", "IMP-08", "TST-08", "TST-09", "OUT-07"]
BY_HAND_BROKEN = [("IMP-08", "WRK-08")]
BY_HAND_NO_TEST = ["INT-03", "INT-04"]
BY_HAND_NO_INTENT = ["TST-08", "TST-09"]
BY_HAND_UNTESTED = "IMP-02"
BY_HAND_RESTS_ON_IT = "OUT-01"
BY_HAND_COUNTS = {"INT": 4, "DEC": 3, "WRK": 4, "IMP": 5, "TST": 5, "OUT": 3}
# ---- [by hand, later]: worked out from the rules while the tool was being designed.
LATER_DEAD_ENDS = ["DEC-03", "WRK-07", "IMP-02"]
LATER_SKIPS = [("WRK-03", "INT-02"), ("OUT-03", "INT-03"), ("OUT-07", "WRK-07")]
LATER_AT_RISK = ["OUT-01", "OUT-03", "OUT-07"]
LATER_BARE_TESTS = ["TST-09"]

HEADINGS = {
    "gaps": "Gaps: a stage with no link", "no_test": "Intents with no test", "no_intent": "Tests with no intent",
    "orphans": "Orphans: records no intent reaches", "broken": "Broken links",
    "dead": "Dead ends: where a thread stops before a test", "skips": "Links that skip a stage",
    "risk": "Outcomes that rest on untested work, or on nothing built",
    "bare": "Tests with nothing built behind them",
}


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def contents(top):
    """{name: checksum} of every file under top, taken by this script."""
    return {name: sha(os.path.join(top, name)) for name in listing(top) if os.path.isfile(os.path.join(top, name))}


def shasum(folder, names):
    """Checksums by another program. {name: sum}"""
    done = subprocess.run(["/usr/bin/shasum", "-a", "256"] + list(names), capture_output=True, text=True, cwd=folder)
    if done.returncode != 0:
        raise RuntimeError("shasum could not be run: " + done.stderr.strip().replace(folder, "(the copy)"))
    return {line.split()[1]: line.split()[0] for line in done.stdout.strip().split("\n")}


def listing(top):
    found = set()
    for folder, names, files in os.walk(top):
        for name in names + files:
            found.add(os.path.relpath(os.path.join(folder, name), top))
    return found


# ---------------------------------------------------------------- this script's own reading of the data

def own_reading(text):
    """{id: [the identifiers in its "from"]}, read without the tool."""
    records = {}
    for body in re.findall(r"^```json\n(.*?)\n```$", text, re.S | re.M):
        for record in json.loads(body):
            records[record["id"]] = list(record["from"])
    return records


def number(record_id):
    return (STAGES.index(record_id[:3]), int(record_id[4:]))


def second_way(records):
    """The matrix and the orphans, by walking forward from each intent. ({intent: [cells]}, [orphans])"""
    leads_to = {record_id: [] for record_id in records}
    for record_id, sources in records.items():
        for source in sources:
            if source in records:
                leads_to[source].append(record_id)
    matrix, seen_by_any = {}, set()
    for intent in sorted((i for i in records if i.startswith("INT-")), key=number):
        seen, waiting = set(), [intent]
        while waiting:
            for following in leads_to[waiting.pop()]:
                if following not in seen:
                    seen.add(following)
                    waiting.append(following)
        seen_by_any |= seen
        matrix[intent] = [" ".join(sorted((i for i in seen if i.startswith(stage)), key=number)) or "-" for stage in STAGES[1:]]
    orphans = sorted((i for i in records if not i.startswith("INT-") and i not in seen_by_any), key=number)
    return matrix, orphans


# ---------------------------------------------------------------- reading what the tool wrote and printed

def page_matrix(page):
    """{intent: [cells]} from the matrix table of the page; a GAP cell becomes "-"."""
    found = {}
    for line in page.split("\n## ")[0].split("\n"):
        if line.startswith("| ") and not line.startswith("| Intent |"):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            found[cells[0]] = ["-" if cell == "**GAP**" else cell.replace(", ", " ") for cell in cells[1:]]
    return found


def raw_cells(page):
    return [[cell.strip() for cell in line.strip("|").split("|")][1:] for line in page.split("\n## ")[0].split("\n")
            if line.startswith("| INT-")]


def page_list(page, key):
    """The lines under one heading of the page, without their bullets. [] when the page says None."""
    body = page.split("\n## " + HEADINGS[key] + "\n", 1)[1].split("\n## ")[0].strip("\n").split("\n")
    return [] if body == ["None."] else [line[2:] for line in body]


def printed_list(said, key):
    lines = said.split("\n")
    start = next(i for i, line in enumerate(lines) if line.startswith(HEADINGS[key] + ": "))
    found = []
    for line in lines[start + 1:]:
        if not line.startswith("  "):
            break
        found.append(line[2:])
    return found


def first_ids(lines):
    return [ID.search(line).group(0) for line in lines]


def id_pairs(lines):
    return [tuple(ID.findall(line)[:2]) for line in lines]


def trace_ids(said):
    """The identifiers on the record lines of a trace (not its closing lines)."""
    found = set()
    for line in said.split("\n")[1:]:
        match = re.match(r" *((?:INT|DEC|WRK|IMP|TST|OUT)-[0-9]+)  ", line)
        if match:
            found.add(match.group(1))
    return found


def closing(said, label):
    line = next(line for line in said.split("\n") if line.startswith(label + ": "))
    return ID.findall(line)


def spread(row):
    return {i for cell in row for i in cell.split() if cell != "-"}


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
    """A temporary folder with read-only copies of the tool and the data, and a folder out/ for what the tool writes."""

    def __init__(self):
        self.top = tempfile.mkdtemp(prefix="gtq-trace-")
        for path in KEPT:
            copy = os.path.join(self.top, os.path.basename(path))
            shutil.copyfile(path, copy)
            os.chmod(copy, stat.S_IRUSR)
        os.mkdir(os.path.join(self.top, "out"))

    def tool(self, *argv):
        done = subprocess.run([sys.executable, "-B", "trace.py"] + list(argv), capture_output=True, text=True, cwd=self.top)
        return done.returncode, (done.stdout + done.stderr).replace(self.top, "(the copy)"), "python3 -B trace.py " + " ".join(argv)

    def path(self, *parts):
        return os.path.join(self.top, *parts)

    def close(self):
        for top, names, files in os.walk(self.top):
            os.chmod(top, 0o755)
        shutil.rmtree(self.top, ignore_errors=True)


def record(scene, log):
    data_text = read(scene.path("data.md"))
    records = own_reading(data_text)
    log.say("trace.py sha256 %s" % sha(KEPT[0]))
    log.say("data.md  sha256 %s" % sha(KEPT[1]))
    log.say("In this log \"by hand\" means \"without the tool\". A checksum (sha256) is a fingerprint of a file's bytes:")
    log.say("two files with the same one are, for every practical purpose, the same bytes.")
    log.say("")
    counts = {stage: sum(1 for i in records if i.startswith(stage)) for stage in STAGES}
    log.check("inputs file", "data.md holds 24 records: 4 intents, 3 decisions, 4 work items, 5 implementations, 5 tests, "
              "3 outcomes, and every \"from\" is a list of identifiers",
              counts == BY_HAND_COUNTS and len(records) == 24 and all(ID.fullmatch(s) for v in records.values() for s in v))
    by_hand_gaps = sum(row.count("-") for row in BY_HAND_MATRIX.values())
    log.check("this script", "the by-hand matrix written in this script has %d empty cells out of 20, and no row is "
              "the same as another: there are gaps to find" % by_hand_gaps, by_hand_gaps == 10 and len({tuple(r) for r in BY_HAND_MATRIX.values()}) == 4)

    # ---------------- step 1
    log.say("")
    log.say("STEP 1. Build the matrix. What the tool printed, in full:")
    sums_before = shasum(scene.top, ["data.md"])
    code, said, shown = scene.tool("build", "--data", "data.md", "--out", "out/matrix.md")
    log.say("    $ " + shown)
    log.block(said)
    page_bytes = read_bytes(scene.path("out", "matrix.md"))
    page = page_bytes.decode("utf-8")
    log.say("")
    log.say("The matrix table of the page it wrote:")
    table = [line for line in page.split("\n## ")[0].split("\n") if line.startswith("|")]
    log.block("\n".join(table))
    log.say("")
    matrix = page_matrix(page)
    log.check("by hand", "the build ended with exit code 0 and the page has one row per intent, whose 20 cells hold "
              "the identifiers agreed by hand (criterion 2)", code == 0 and matrix == BY_HAND_MATRIX)
    wanted_gaps = [(intent, stage) for intent, row in BY_HAND_MATRIX.items() for stage, cell in zip(STAGES[1:], row) if cell == "-"]
    names = {"DEC": "decision", "WRK": "work item", "IMP": "implementation", "TST": "test", "OUT": "outcome"}
    gap_lines = page_list(page, "gaps")
    log.check("by hand", "each of the 10 gaps is named, as an intent and a stage: the 10 empty cells of the by-hand "
              "matrix and no other (criterion 3)",
              [tuple(line.split(": no ")) for line in gap_lines] == [(i, names[s]) for i, s in wanted_gaps])
    cells = raw_cells(page)
    log.check("the folder", "no cell of the matrix is blank: each of the 4 rows has 5 cells, 10 of them say **GAP** and "
              "the other 10 hold identifiers (criterion 3)",
              len(cells) == 4 and all(len(row) == 5 and all(row) for row in cells)
              and sum(cell == "**GAP**" for row in cells for cell in row) == 10)
    in_cells = [(stage, i) for row in cells for stage, cell in zip(STAGES[1:], row) if cell != "**GAP**" for i in cell.split(", ")]
    log.check("the folder", "every cell holds identifiers only, each one a record of data.md and of that column's stage; "
              "WRK-08, which is named in the data but is no record, is in no cell (criterion 1, and the safety rule "
              "that no link is shown without an identifier behind it)",
              all(ID.fullmatch(i) and i in records and i.startswith(stage) for stage, i in in_cells)
              and "WRK-08" not in "\n".join(table))
    orphan_lines = page.split("\n## " + HEADINGS["orphans"] + "\n", 1)[1].split("\n## ")[0].strip("\n").split("\n")
    orphans = [i for line in orphan_lines for i in ID.findall(line)]
    log.check("by hand", "the orphans section lists the six records no intent reaches, one line per stage, and the "
              "broken link is reported as IMP-08 naming WRK-08",
              orphans == BY_HAND_ORPHANS and len(orphan_lines) == 5 and id_pairs(page_list(page, "broken")) == BY_HAND_BROKEN)
    log.check("by hand", "a test with no intent behind it and an intent with no test are both reported: TST-08 and "
              "TST-09; INT-03 and INT-04 (criterion 4)",
              first_ids(page_list(page, "no_intent")) == BY_HAND_NO_INTENT and first_ids(page_list(page, "no_test")) == BY_HAND_NO_TEST)
    risk = page_list(page, "risk")
    log.check("by hand", "the untested implementation hidden in INT-01's full row is found: IMP-02 is listed as a dead "
              "end, and OUT-01 is said to rest on IMP-02 and on no other implementation",
              BY_HAND_UNTESTED in first_ids(page_list(page, "dead"))
              and [ID.findall(line) for line in risk if line.startswith(BY_HAND_RESTS_ON_IT)] == [["OUT-01", "INT-01", "IMP-02"]])
    log.check("by hand, later", "the dead ends are DEC-03, WRK-07 and IMP-02; the links that skip a stage are WRK-03 from "
              "INT-02, OUT-03 from INT-03 and OUT-07 from WRK-07; the outcomes at risk are OUT-01, OUT-03 and OUT-07; the one "
              "test with nothing built behind it is TST-09 (TST-08 has IMP-08 behind it)",
              first_ids(page_list(page, "dead")) == LATER_DEAD_ENDS and id_pairs(page_list(page, "skips")) == LATER_SKIPS
              and first_ids(risk) == LATER_AT_RISK and first_ids(page_list(page, "bare")) == LATER_BARE_TESTS)
    again_matrix, again_orphans = second_way(records)
    log.check("second way", "walking forward from each intent, this script gets the same 20 cells and the same six "
              "orphans as the page", again_matrix == matrix and again_orphans == orphans)
    same = all(printed_list(said, key) == page_list(page, key) for key in ("gaps", "no_test", "no_intent", "broken", "dead", "skips", "risk", "bare"))
    log.check("tool's words", "what the build printed and what the page says name the same findings: eight of the "
              "nine lists are the same line for line, and the printed orphans are the page's six. Both come from "
              "one part of the tool, so this shows that they agree, not that either is right",
              same and first_ids(printed_list(said, "orphans")) == orphans)
    listed = page.split("\n## The records\n", 1)[1].strip("\n").split("\n")[2:]
    log.check("the folder", "the page lists all 24 records once each, with what each comes from as data.md has it",
              [(row[0], row[2]) for row in ([c.strip() for c in line.strip("|").split("|")] for line in listed)]
              == [(i, ", ".join(sorted(records[i], key=number)) or "nothing") for i in sorted(records, key=number)])

    # ---------------- step 2
    log.say("")
    log.say("STEP 2. Build again, to a second file, and once more over the first. Checksums by /usr/bin/shasum:")
    code2, said2, shown2 = scene.tool("build", "--data", "data.md", "--out", "out/again.md")
    code3, said3, shown3 = scene.tool("build", "--data", "data.md", "--out", "out/matrix.md")
    sums = shasum(scene.path("out"), ["matrix.md", "again.md"])
    log.say("    $ " + shown2)
    log.say("    $ " + shown3)
    log.say("    $ (in out/) /usr/bin/shasum -a 256 matrix.md again.md")
    log.block("\n".join("%s  %s" % (sums[name], name) for name in ("matrix.md", "again.md")))
    log.check("second sum", "the matrix is identical across the runs: the two files have one checksum, and the page "
              "built first, read before it was built over, had the same bytes (criterion 7)",
              code2 == 0 and code3 == 0 and sums["matrix.md"] == sums["again.md"]
              and hashlib.sha256(page_bytes).hexdigest() == sums["matrix.md"])
    log.check("tool's words", "the checksum each of the three builds printed is the one shasum gives",
              all(text.strip().split("\n")[-1].endswith("sha256 " + sums["matrix.md"]) for text in (said, said2, said3)))
    log.check("second sum", "the builds left data.md as it was, and the page names its checksum",
              shasum(scene.top, ["data.md"]) == sums_before and "(sha256 `%s`)" % sums_before["data.md"] in page)
    log.check("the folder", "the three builds wrote out/matrix.md and out/again.md and nothing else",
              listing(scene.top) == {"trace.py", "data.md", "out", os.path.join("out", "matrix.md"), os.path.join("out", "again.md")})

    # ---------------- step 3
    log.say("")
    log.say("STEP 3. A backward trace, from the outcome OUT-01 to its intent:")
    before, before_sums = listing(scene.top), contents(scene.top)
    code, back, shown = scene.tool("back", "--data", "data.md", "--id", "OUT-01")
    log.say("    $ " + shown)
    log.block(back)
    log.check("by hand", "the backward trace from OUT-01 reaches its intent, INT-01, and no other: in the by-hand "
              "matrix OUT-01 is in INT-01's row alone (criterion 5)",
              code == 0 and closing(back, "Intent reached") == ["INT-01"])
    log.check("by hand, later", "on the way the trace shows IMP-01, IMP-02, WRK-01, WRK-02 and DEC-01 and no other record",
              trace_ids(back) == {"OUT-01", "IMP-01", "IMP-02", "WRK-01", "WRK-02", "DEC-01", "INT-01"})
    code, none_back, shown = scene.tool("back", "--data", "data.md", "--id", "TST-09")
    log.say("    $ " + shown)
    log.block(none_back)
    log.check("by hand", "the backward trace from the orphan test TST-09 names no intent, and says so in a line of its own",
              code == 0 and closing(none_back, "Intent reached") == [] and trace_ids(none_back) == {"TST-09"}
              and "NONE" in none_back.strip().split("\n")[-1])

    # ---------------- step 4
    log.say("")
    log.say("STEP 4. A forward trace, from the intent INT-01 to its tests and outcomes:")
    code, forward, shown = scene.tool("forward", "--data", "data.md", "--id", "INT-01")
    log.say("    $ " + shown)
    log.block(forward)
    log.check("by hand", "the forward trace from INT-01 reaches its tests, TST-01 and TST-04, and its outcome, OUT-01, "
              "and no other test or outcome (criterion 6)",
              code == 0 and closing(forward, "Tests reached") == ["TST-01", "TST-04"] and closing(forward, "Outcomes reached") == ["OUT-01"])
    log.check("by hand", "the records the forward trace shows are those of INT-01's row in the by-hand matrix, with "
              "INT-01 itself, and no other", trace_ids(forward) == spread(BY_HAND_MATRIX["INT-01"]) | {"INT-01"})
    code, bare, shown = scene.tool("forward", "--data", "data.md", "--id", "INT-04")
    log.say("    $ " + shown)
    log.block(bare)
    log.check("by hand", "the forward trace from INT-04, which nothing was ever done for, reaches no test and no outcome "
              "and says so", code == 0 and closing(bare, "Tests reached") == [] and closing(bare, "Outcomes reached") == []
              and trace_ids(bare) == {"INT-04"})
    log.check("the folder", "the four traces wrote nothing: the folder holds the files it held before them, each with "
              "the checksum it had", listing(scene.top) == before and contents(scene.top) == before_sums)

    # ---------------- step 5
    log.say("")
    log.say("STEP 5. Titles link nothing. A copy of the data in which every title is the same three words is built:")
    with open(scene.path("same-titles.md"), "w", encoding="utf-8") as f:
        f.write(re.sub(r'"title": "[^"]*"', '"title": "The same title"', data_text))
    code, said5, shown = scene.tool("build", "--data", "same-titles.md", "--out", "out/same-titles.md")
    log.say("    $ " + shown)
    log.block("\n".join(said5.split("\n")[:1] + said5.strip().split("\n")[-1:]))
    other = read(scene.path("out", "same-titles.md"))

    def middle(text):
        return text.split("| Intent |", 1)[1].split("\n## The records\n")[0]

    log.check("another run", "with every title the same, the matrix table and all nine lists of findings are the same, "
              "character for character, as with the real titles: records are joined by identifier alone (criterion 1)",
              code == 0 and middle(other) == middle(page) and other != page and other.count("`The same title`") == 24)

    log.say("")
    log.say("STEP 6. A link written as a title. In a copy of the data, IMP-08's \"from\" names a work item by its title:")
    changed = data_text.replace('"from": ["WRK-08"]', '"from": ["Set up the new queue"]')
    with open(scene.path("title-link.md"), "w", encoding="utf-8") as f:
        f.write(changed)
    before = listing(scene.top)
    code, said6, shown = scene.tool("build", "--data", "title-link.md", "--out", "out/title-link.md")
    log.say("    $ " + shown)
    log.block(said6)
    log.check("another run", "the changed copy differs from the data in that one place, and the tool refuses it: exit "
              "code 1, one line that starts with REFUSED, and no file written (criterion 1)",
              changed != data_text and changed.count("Set up the new queue") == 2 and code == 1
              and said6.startswith("REFUSED: ") and len(said6.strip().split("\n")) == 1 and listing(scene.top) == before)
    return page_bytes


NOT_SHOWN = [
    "What this does not show:",
    "- Anything about a real project. The 24 records are invented. No tracker, repository or other system was read.",
    "- That a link in the data is TRUE. The tool follows the identifiers it is given. If a record names the wrong",
    "  source, the matrix shows the wrong link and reports no gap.",
    "- That every way of hiding untested work is found. The tool finds an implementation with no test linked after",
    "  it. It cannot tell whether a test that is linked really checks that implementation.",
    "- That the facts tagged [by hand, later] were predicted. They were worked out without the tool, but after the",
    "  first by-hand list was agreed, by the same author who was writing the rules.",
    "- The age of any link. The records carry no dates, and the tool reads no clock.",
    "- That the same page comes out on another machine or another version of Python. The runs here were on one.",
]


def main(argv):
    if argv not in ([], ["--dry"]):
        print("REFUSED: the only option is --dry")
        return 1
    kept_before = {path: sha(path) for path in KEPT}
    scene = Scene()
    log = Log("TRACE RUN: the matrix is built from the made-up data, each gap is named, two builds are identical, and a "
              "thread is traced backward and forward")
    page = None
    try:
        try:
            page = record(scene, log)
        except Exception as error:  # a check that could not be made is a failed check, and is recorded
            log.check("this script", "every check could be made", False,
                      "stopped by %s: %s" % (type(error).__name__, str(error).replace(scene.top, "(the copy)")))
        log.say("")
        log.say("AFTERWARDS.")
        kept_page = os.path.join(CONTEXT, "matrix.md")
        log.check("handed in", "the matrix handed in, context/trace/matrix.md, is byte for byte the page built in step 1",
                  page is not None and os.path.isfile(kept_page) and read_bytes(kept_page) == page)
        log.check("kept files", "the tool and the data in the repository have the checksums they had when this script "
                  "started, and the copies used here were read-only", {path: sha(path) for path in KEPT} == kept_before
                  and all(not os.access(scene.path(os.path.basename(path)), os.W_OK) for path in KEPT))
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
