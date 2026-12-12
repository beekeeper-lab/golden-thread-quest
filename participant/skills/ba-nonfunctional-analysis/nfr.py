#!/usr/bin/env python3
"""Check a quality and operational analysis of one story against its checklist and its story.

The tool only reads. It writes no file, contacts nothing and reads no clock.

    python3 -B nfr.py check --story STORY.md --checklist CHECKLIST.md --analysis ANALYSIS.md

Exit code 0: the check found no problem. 2: it found problems. 1: REFUSED, the tool could not do its work.

What it cannot tell is printed at the end of every report: it tests the form of an analysis, not its sense.
"""
import argparse
import os
import re
import stat
import sys

MAX_BYTES = 200_000
MAX_PROBLEMS = 200
KINDS = ("REQUIREMENT", "NUMBER NOT KNOWN", "NOT APPLICABLE")
GAP = "[not known]"
FIELDS = {
    "REQUIREMENT": ("Requirement", "Do", "See", "Tied to", "Tester verifies"),
    "NUMBER NOT KNOWN": ("Requirement", "Question", "Owner", "Tied to", "Tester verifies"),
    "NOT APPLICABLE": ("Reason",),
}
TIES = "Tied to the story"
CLOSING = ("For the tester", "Questions for the owner", "Found on the way, and not a quality requirement", TIES)
REASON_WORDS = 8     # a reason with fewer different words than this cannot name something about the story

CRITERION = re.compile(r"^\| (AC-[0-9]{2}) \| (\S.*?) \|$")
AREA = re.compile(r"^\| ([A-Z]{2,6}) \| ([A-Z][A-Za-z ]{1,40}?) \| (\S.*?) \|$")
ENTRY = re.compile(r"^### ([A-Z]{2,6})-([1-9][0-9]?) · (.+)$")
FIELD = re.compile(r"^- ([A-Z][A-Za-z ]{1,20}): (.*)$")
AC = re.compile(r"^AC-[0-9]{2}$")
TESTER_ROW = re.compile(r"^\| ([A-Z]{2,6}-[0-9]{1,2}) \| ([a-z ]+) \| (yes|no) \| (.*?) ?\|$")
QUESTION_ROW = re.compile(r"^\| ([A-Z]{2,6}-[0-9]{1,2}) \| (\S.*?) \| (\S.*?) \|$")
BESIDE_GAP = re.compile(r"[0-9][^\s\[]*\s*\[not known\]|\[not known\]\s*[0-9]")
ROLE_WORD = r"(?:[a-z][a-z'-]*|[A-Z]{2,5})"     # a word in small letters, or an abbreviation such as QA
OWNER = re.compile(r"^the %s(?: %s){0,5}$" % (ROLE_WORD, ROLE_WORD))
TIES_ROW = re.compile(r"^\| (AC-[0-9]{2}|NEW) \| (\S.*?) \|$")
TIES_LINE = re.compile(r"^([0-9]+) entr(?:y is|ies are) tied to a criterion of the story\. "
                       r"([0-9]+) (?:is|are) flagged NEW, because the story has nothing on (?:it|them)\.$")
COUNT_LINE = re.compile(r"^A tester verifies ([0-9]+)\. Someone else verifies ([0-9]+)\.$")


class Refused(Exception):
    pass


class Unwritable(Exception):
    """The report could not be written to standard output."""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Refused("wrong use. " + self.format_usage().strip())


def plain(text):
    return "".join(c if c.isprintable() else "?" for c in str(text))[:300]


def fold(text):
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", text.lower()).split())


def read(path, what):
    name = os.path.basename(path) or "the file"
    try:
        info = os.lstat(path)
    except OSError:
        raise Refused("there is no %s file %s" % (what, plain(name)))
    if not stat.S_ISREG(info.st_mode):
        raise Refused("the %s file %s is not an ordinary file" % (what, plain(name)))
    if info.st_size > MAX_BYTES:
        raise Refused("the %s file is larger than %d bytes" % (what, MAX_BYTES))
    try:
        with open(path, "rb") as handle:
            data = handle.read(MAX_BYTES + 1)
    except OSError:
        raise Refused("the %s file %s could not be read" % (what, plain(name)))
    if len(data) > MAX_BYTES:
        raise Refused("the %s file is larger than %d bytes" % (what, MAX_BYTES))
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise Refused("the %s file is not UTF-8 text" % what)
    if "\r" in text or "\x00" in text:
        raise Refused("the %s file holds a Windows line ending or a zero byte" % what)
    return text.split("\n")


def read_story(lines):
    criteria = {}
    for at, line in enumerate(lines, 1):
        match = CRITERION.match(line)
        if line.startswith("|") and not match and line != "| # | Criterion |" and not line.startswith("|---"):
            raise Refused("the story has a table row that cannot be read as a criterion (line %d)" % at)
        if match:
            if match.group(1) in criteria:
                raise Refused("the story has the criterion %s twice" % match.group(1))
            criteria[match.group(1)] = match.group(2)
    if not criteria:
        raise Refused("the story has no numbered criterion, written as a table row: | AC-01 | ... |")
    return criteria


def read_checklist(lines):
    areas, vague = [], []
    for at, line in enumerate(lines, 1):
        match = AREA.match(line)
        if line.startswith("|") and not match and line != "| Code | Area | Ask |" and not line.startswith("|---"):
            raise Refused("the checklist has a table row that cannot be read as an area (line %d)" % at)
        if match:
            if match.group(1) in [a[0] for a in areas] or match.group(2) in [a[1] for a in areas]:
                raise Refused("the checklist has the area %s twice" % match.group(1))
            areas.append((match.group(1), match.group(2)))
        if line.startswith("Vague words: "):
            vague += [w.strip().lower() for w in line[len("Vague words: "):].split(",") if w.strip()]
    if not areas:
        raise Refused("the checklist has no area, written as a table row: | CODE | Area | Ask |")
    if not vague:
        raise Refused("the checklist has no line that starts 'Vague words: '")
    return areas, vague


def vague_in(text, vague):
    found = []
    low = text.lower()
    for word in vague:
        if re.search(r"(?<![a-z0-9])" + re.escape(word) + r"(?![a-z0-9])", low) and word not in found:
            found.append(word)
    return found


class Entry:
    def __init__(self, line, code, number, kind):
        self.line, self.code, self.number, self.kind = line, code, number, kind
        self.fields = {}
        self.id = "%s-%d" % (code, number)


def parse(lines, areas):
    """Give the sections of the analysis: {heading: (line, [text lines])}, the entries in order, and problems."""
    problems, sections, entries = [], {}, {}
    current, entry = None, None
    names = [a[1] for a in areas]
    for at, line in enumerate(lines, 1):
        if "<!--" in line or "-->" in line or line.lstrip().startswith(("```", "~~~")):
            problems.append((at, "the analysis may not hold a comment or a code fence: what is in one does not "
                             "show on the page as an entry"))
            continue
        if line.startswith("## "):
            current, entry = line[3:], None
            if current in sections:
                problems.append((at, "the heading '%s' is there twice" % plain(current)))
            elif current not in names and current not in CLOSING:
                problems.append((at, "the heading '%s' is not an area of the checklist" % plain(current)))
            sections.setdefault(current, (at, []))
            entries.setdefault(current, [])
            continue
        if current is None:
            if line.startswith("### "):
                problems.append((at, "an entry heading is above the first area heading, where it belongs to no area"))
            continue
        sections[current][1].append((at, line))
        if line.startswith("### "):
            match = ENTRY.match(line)
            entry = None
            if not match or match.group(3) not in KINDS:
                problems.append((at, "an entry heading must read like '### PERF-1 · REQUIREMENT'; the kinds are: "
                                 + ", ".join(KINDS)))
                continue
            entry = Entry(at, match.group(1), int(match.group(2)), match.group(3))
            entries[current].append(entry)
        elif entry is not None and line.startswith("- "):
            match = FIELD.match(line)
            if not match:
                problems.append((at, "%s: a line that starts '- ' must read 'Name: text'" % entry.id))
            elif match.group(1) in entry.fields:
                problems.append((at, "%s has the line '%s' twice" % (entry.id, match.group(1))))
            else:
                entry.fields[match.group(1)] = match.group(2).strip()
        elif entry is not None and line.strip():
            problems.append((at, "%s has text that is not one of its lines: each line starts '- ' and stays on "
                             "one line" % entry.id))
    return sections, entries, problems


def check_entry(entry, criteria, vague, problems):
    def problem(text):
        problems.append((entry.line, "%s %s" % (entry.id, text)))

    wanted = FIELDS[entry.kind]
    for name in wanted:
        if name not in entry.fields:
            problem("has no %s line" % name)
        elif not entry.fields[name]:
            problem("has an empty %s line" % name)
    for name in entry.fields:
        if name not in wanted and name != "Note":
            problem("has a line the kind %s does not take: %s" % (entry.kind, name))
    get = lambda name: entry.fields.get(name, "")
    if entry.kind == "NOT APPLICABLE":
        if get("Reason") and len(set(fold(get("Reason")).split())) < REASON_WORDS:
            problem("gives no reason: fewer than %d different words, as in 'out of scope'" % REASON_WORDS)
        return
    for name in ("Requirement", "See"):
        for word in vague_in(get(name), vague):
            problem("has a vague word in its %s line: %s" % (name, word))
    if entry.kind == "REQUIREMENT":
        for name in ("Requirement", "Do", "See"):
            if GAP in get(name):
                problem("is a REQUIREMENT and has a gap, %s, in its %s line: it should be NUMBER NOT KNOWN" % (GAP, name))
    else:
        if get("Requirement") and GAP not in get("Requirement"):
            problem("is marked NUMBER NOT KNOWN and its Requirement line has no gap, %s" % GAP)
        if BESIDE_GAP.search(get("Requirement")):
            problem("has a number beside its gap: a gap stands in place of the number")
        if get("Question") and not get("Question").endswith("?"):
            problem("has a Question line that does not end with a question mark")
        if get("Owner") and not (OWNER.match(get("Owner")) and len(get("Owner")) >= 7):
            problem("has an Owner that is not a role, written like 'the product owner'")
    tied = get("Tied to")
    if tied and tied != "NEW":
        for part in tied.split(", "):
            if not AC.match(part):
                problem("has a Tied to line that is neither NEW nor criteria such as AC-01, AC-02")
                break
            if part not in criteria:
                problem("is tied to %s, and the story has no %s" % (part, part))
    verifies = get("Tester verifies")
    if verifies and verifies != "yes" and not re.match(r"^no\. \S.{5,}$", verifies):
        problem("has a Tester verifies line that is neither 'yes' nor 'no. ' followed by who does")
    if fold(get("Requirement")) and fold(get("Requirement")) in [fold(c) for c in criteria.values()]:
        problem("says a criterion of the story again, word for word")


def table(section, pattern):
    return [(at, pattern.match(line)) for at, line in section[1]
            if line.startswith("| ") and not line.startswith("| Entry |") and not line.startswith("|---")]


def check_tables(sections, flat, problems):
    need = [e for e in flat if e.kind != "NOT APPLICABLE" and "Tester verifies" in e.fields]
    if CLOSING[0] not in sections:
        problems.append((0, "the section '%s' is not there" % CLOSING[0]))
    else:
        start = sections[CLOSING[0]][0]
        rows = {}
        for at, match in table(sections[CLOSING[0]], TESTER_ROW):
            if not match:
                problems.append((at, "a row of the tester table cannot be read"))
            elif match.group(1) in rows:
                problems.append((at, "the tester table has %s twice" % match.group(1)))
            else:
                rows[match.group(1)] = (at, match.group(2), match.group(3), match.group(4).strip())
        for entry in need:
            verifies = entry.fields["Tester verifies"]
            want = ("requirement" if entry.kind == "REQUIREMENT" else "number not known",
                    "yes" if verifies == "yes" else "no", "" if verifies == "yes" else verifies[4:].strip())
            if entry.id not in rows:
                problems.append((start, "the tester table has no row for %s" % entry.id))
            elif rows[entry.id][1:] != want:
                problems.append((rows[entry.id][0], "the tester table disagrees with the entry %s" % entry.id))
        for name in rows:
            if name not in [e.id for e in need]:
                problems.append((rows[name][0], "the tester table has a row for %s, which is not an entry a person verifies" % name))
        yes = sum(1 for e in need if e.fields["Tester verifies"] == "yes")
        said = [line for at, line in sections[CLOSING[0]][1] if line.strip().startswith("A tester verifies")]
        counts = [COUNT_LINE.match(line) for line in said if COUNT_LINE.match(line)]
        if len(said) != 1 or len(counts) != 1 or (int(counts[0].group(1)), int(counts[0].group(2))) != (yes, len(need) - yes):
            problems.append((start, "the line 'A tester verifies N. Someone else verifies M.' is not there once with the "
                             "numbers of the entries: %d and %d" % (yes, len(need) - yes)))
    gaps = [e for e in flat if e.kind == "NUMBER NOT KNOWN"]
    if CLOSING[1] not in sections:
        problems.append((0, "the section '%s' is not there" % CLOSING[1]))
    else:
        start = sections[CLOSING[1]][0]
        rows = {}
        for at, match in table(sections[CLOSING[1]], QUESTION_ROW):
            if not match:
                problems.append((at, "a row of the questions table cannot be read"))
            elif match.group(1) in rows:
                problems.append((at, "the questions table has %s twice" % match.group(1)))
            else:
                rows[match.group(1)] = (at, match.group(2), match.group(3))
        for entry in gaps:
            if entry.id not in rows:
                problems.append((start, "the questions table has no row for %s" % entry.id))
            elif rows[entry.id][1:] != (entry.fields.get("Question", ""), entry.fields.get("Owner", "")):
                problems.append((rows[entry.id][0], "the questions table disagrees with the entry %s" % entry.id))
        for name in rows:
            if name not in [e.id for e in gaps]:
                problems.append((rows[name][0], "the questions table has a row for %s, which is not a NUMBER NOT KNOWN entry" % name))


def check_ties(sections, flat, criteria, problems):
    """The closing table that gathers every Tied to line: one row for each criterion of the story, one for NEW."""
    if TIES not in sections:
        problems.append((0, "the section '%s' is not there" % TIES))
        return
    start, body = sections[TIES]
    tied = [e for e in flat if e.kind != "NOT APPLICABLE" and e.fields.get("Tied to")]
    want = {name: [e.id for e in tied if name in e.fields["Tied to"].split(", ")] for name in list(criteria) + ["NEW"]}
    rows = {}
    for at, line in body:
        if not line.startswith("|") or line == "| Criterion | Entries tied to it |" or line.startswith("|---"):
            continue
        match = TIES_ROW.match(line)
        if not match:
            problems.append((at, "a row of the ties table cannot be read"))
        elif match.group(1) in rows:
            problems.append((at, "the ties table has %s twice" % match.group(1)))
        else:
            rows[match.group(1)] = (at, match.group(2))
    for name in want:
        if name not in rows:
            problems.append((start, "the ties table has no row for %s" % name))
        elif rows[name][1] != (", ".join(want[name]) or "none"):
            problems.append((rows[name][0], "the ties table disagrees with the entries on %s" % name))
    for name in rows:
        if name not in want:
            problems.append((rows[name][0], "the ties table has a row for %s, and the story has no %s" % (name, name)))
    new = len(want["NEW"])
    said = [line for at, line in body if "tied to a criterion of the story" in line]
    counts = [TIES_LINE.match(line) for line in said if TIES_LINE.match(line)]
    if len(said) != 1 or len(counts) != 1 or (int(counts[0].group(1)), int(counts[0].group(2))) != (len(tied) - new, new):
        problems.append((start, "the line 'N entries are tied to a criterion of the story. M are flagged NEW, because the "
                         "story has nothing on them.' is not there once with the numbers of the entries: %d and %d"
                         % (len(tied) - new, new)))


def check(criteria, areas, vague, lines):
    sections, entries, problems = parse(lines, areas)
    flat = []
    for code, name in areas:
        if name not in sections:
            problems.append((0, "%s has no entry: the heading '## %s' is not there" % (name, name)))
            continue
        mine = entries[name]
        if not mine:
            problems.append((sections[name][0], "%s has no entry" % name))
        for place, entry in enumerate(mine, 1):
            if entry.code != code:
                problems.append((entry.line, "%s is under %s, whose entries are numbered %s-1, %s-2" % (entry.id, name, code, code)))
            elif entry.number != place:
                problems.append((entry.line, "%s is entry %d of %s: the numbers must run 1, 2, 3" % (entry.id, place, name)))
            check_entry(entry, criteria, vague, problems)
            flat.append(entry)
    for name in CLOSING:
        for entry in entries.get(name, []):
            problems.append((entry.line, "%s is under '%s', which is not an area" % (entry.id, name)))
    check_tables(sections, flat, problems)
    check_ties(sections, flat, criteria, problems)
    problems.sort(key=lambda p: p[0])
    return entries, flat, problems


def report(names, criteria, areas, entries, flat, problems):
    out = ["Check of %s against %s and %s" % names, ""]
    out.append("Areas on the checklist: %d. Criteria in the story: %d." % (len(areas), len(criteria)))
    out.append("")
    for code, name in areas:
        mine = entries.get(name, [])
        out.append("  %-16s %d %s" % (name, len(mine), "entry" if len(mine) == 1 else "entries"))
    count = lambda kind: sum(1 for e in flat if e.kind == kind)
    out += ["", "Entries: %d. REQUIREMENT: %d. NUMBER NOT KNOWN: %d. NOT APPLICABLE: %d."
            % (len(flat), count(KINDS[0]), count(KINDS[1]), count(KINDS[2]))]
    reqs = [e for e in flat if e.kind == KINDS[0]]
    both = sum(1 for e in reqs if e.fields.get("Do") and e.fields.get("See"))
    out.append("Requirements with both a Do and a See: %d of %d." % (both, len(reqs)))
    gaps = [e for e in flat if e.kind == KINDS[1]]
    marks = sum(e.fields.get("Requirement", "").count(GAP) for e in gaps)
    asked = sum(1 for e in gaps if e.fields.get("Question") and e.fields.get("Owner"))
    out.append("Gaps marked %s: %d, in %d entries. With a question and an owner: %d of %d." % (GAP, marks, len(gaps), asked, len(gaps)))
    tied = [e for e in flat if e.kind != KINDS[2] and e.fields.get("Tied to")]
    new = sum(1 for e in tied if e.fields["Tied to"] == "NEW")
    out.append("Tied to a criterion of the story: %d. Flagged NEW: %d." % (len(tied) - new, new))
    need = [e for e in flat if e.kind != KINDS[2] and e.fields.get("Tester verifies")]
    yes = sum(1 for e in need if e.fields["Tester verifies"] == "yes")
    out.append("A tester verifies: %d. Someone else verifies: %d." % (yes, len(need) - yes))
    used = set()
    for e in tied:
        used.update(e.fields["Tied to"].split(", "))
    unused = [c for c in criteria if c not in used]
    out.append("Note, not a problem. Criteria no requirement bears on: %s." % (", ".join(unused) if unused else "none"))
    out.append("")
    for line, text in problems[:MAX_PROBLEMS]:
        out.append("PROBLEM%s: %s" % (" (line %d)" % line if line else "", plain(text)))
    if len(problems) > MAX_PROBLEMS:
        out.append("... and %d more problems that are not shown." % (len(problems) - MAX_PROBLEMS))
    if problems:
        out.append("")
    out += ["What this check cannot tell:",
            "  - whether a Do or a See says anything, or the See follows from the Do: it tests that they are there;",
            "  - whether a word is vague when it is not on the checklist's list;",
            "  - whether a reason is a good one;",
            "  - whether a number, once given, is the right number, or was invented;",
            "  - whether a gap is hidden in other words, such as 'TBD', or a number stands further along the line;",
            "  - whether an owner is a role and not a name in small letters;",
            "  - whether a requirement bears on the criteria it is tied to, or says one again in other words;",
            "  - whether the person named can verify it;",
            "  - whether an area was walked or only filled in.",
            "Those are for a person.", ""]
    out.append("CHECK PASSED. 0 problems." if not problems else
               "CHECK FAILED. %d problem%s." % (len(problems), "" if len(problems) == 1 else "s"))
    return out


def run(argv):
    parser = Parser(prog="nfr.py", add_help=False)
    parser.add_argument("command", choices=["check"])
    for name in ("story", "checklist", "analysis"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args(argv)
    criteria = read_story(read(args.story, "story"))
    areas, vague = read_checklist(read(args.checklist, "checklist"))
    lines = read(args.analysis, "analysis")
    entries, flat, problems = check(criteria, areas, vague, lines)
    names = tuple(plain(os.path.basename(p)) for p in (args.analysis, args.checklist, args.story))
    say("\n".join(report(names, criteria, areas, entries, flat, problems)))
    return 2 if problems else 0


def say(text):
    if sys.stdout is None:
        raise Unwritable
    try:
        sys.stdout.write(text + "\n")
        sys.stdout.flush()
    except (OSError, ValueError):     # a closed pipe, a closed or read-only output, a full disk
        try:
            sys.stdout = open(os.devnull, "w")
        except OSError:
            pass
        raise Unwritable


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(errors="backslashreplace")
        try:
            return run(argv)
        except Refused as refusal:
            say("REFUSED: %s. Nothing was written." % plain(str(refusal)))
            return 1
        except Unwritable:
            raise
        except Exception as fault:  # the last net: one line, never a Python error
            say("REFUSED: the tool met something its author did not foresee (%s). This is a fault in the tool."
                % type(fault).__name__)
            return 1
    except Unwritable:
        return 1


if __name__ == "__main__":
    sys.exit(main())
