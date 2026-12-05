#!/usr/bin/env python3
"""Follow a need from its origin to its outcome, and report every link that is missing.

Written by an AI assistant (Claude) at the participant's direction.

    python3 -B trace.py build   --data DATA.md --out MATRIX.md
    python3 -B trace.py back    --data DATA.md --id OUT-01
    python3 -B trace.py forward --data DATA.md --id INT-01

The rules:

 1. The tool reads one data file. `build` writes one matrix file, through a working file beside it named
    MATRIX.md.trace-tmp, which it makes and then renames. `back` and `forward` write nothing. It contacts nothing
    and reads no clock.
 2. Six stages, in order: intent INT-, decision DEC-, work item WRK-, implementation IMP-, test TST-, outcome
    OUT-. A record's stage is the first part of its identifier, which is that prefix and one to six digits.
 3. A record is {"id", "title", "from"}. "from" lists the identifiers of the EARLIER records it comes from: none,
    one or several, of any earlier stage. Links are identifiers only. A title is never used to link anything.
 4. An intent REACHES a record when a chain of "from" links leads from the record back to the intent. A record
    that is not an intent and that no intent reaches is an ORPHAN.
 5. The matrix has one row per intent and one column per later stage. A cell lists the records of that stage the
    intent reaches. A cell with none says GAP. A record that serves two intents is in both rows.
 6. A "from" that names an identifier not in the data is a BROKEN LINK. It is reported, and it links nothing.
 7. A DEAD END is a record where the thread stops before a test: a decision with no work item, implementation or
    test after it; a work item with no implementation or test after it; an implementation with no test after
    it. "After it" means reached by following links forward, any number of steps. Only the record where the
    thread stops is listed, not the records before it on the same thread.
 8. A link SKIPS a stage when a stage lies between the two records it joins. For a link into an outcome the test
    stage is not counted: an outcome follows from what was built, and a test checks it from the side.
 9. An outcome RESTS ON the implementations found by following its links back. It rests on untested work when
    one of them has no test after it, and on nothing built when there is none. A test likewise has nothing
    built behind it when following its links back finds no implementation: it may still be linked to an intent.
10. Everything is listed in the order of the stages, then of the identifiers' numbers. The same data file gives
    the same matrix, byte for byte. The page names the data file, so a copy under another name differs there.
11. REFUSED, exit code 1, one line, nothing written:
    - a data file that cannot be read, is not a plain file, is not UTF-8, starts with a byte-order mark, is
      larger than 2,000,000 bytes, has a name that is not plain (a letter or digit first, then letters, digits,
      dot, dash and underscore, 81 characters at most), or holds no record;
    - a line that has a fence mark and the word json but is not exactly ```json, wherever it is; a json block
      inside another fenced block or an HTML comment; one that is never closed or is not a list of records;
    - a record with a missing or unknown part or the same part twice; an identifier there twice or not like
      INT-01; two identifiers that are the same number written two ways, such as INT-1 and INT-01; a title
      that is not text, is empty, is longer than 200 characters, begins or ends with a space, or holds a line
      break or a character that cannot be shown; more than 2000 records;
    - a "from" that names the record itself, a record of the same stage or a later one, or the same identifier
      twice (so an intent with anything in its "from" is always refused);
    - --out whose file name is not a plain name ending in .md, whose folder is not there, that cannot be looked
      at, that is a link, that is the data file under any name, or that is a file whose first line is not this
      tool's mark; a working file already in the way; a page that cannot be written;
    - --id that is not an identifier in the data.

Exit codes: 0 done (gaps are in the output, not in the code). 1 refused, nothing written.
"""

import argparse
import hashlib
import json
import os
import re
import stat
import sys
import unicodedata

STAGES = [
    ("INT", "intent", "Intents"),
    ("DEC", "decision", "Decisions"),
    ("WRK", "work item", "Work items"),
    ("IMP", "implementation", "Implementations"),
    ("TST", "test", "Tests"),
    ("OUT", "outcome", "Outcomes"),
]
PREFIXES = [prefix for prefix, _, _ in STAGES]
NAME = {prefix: name for prefix, name, _ in STAGES}
PLURAL = {prefix: plural for prefix, _, plural in STAGES}
ID_RE = re.compile(r"(INT|DEC|WRK|IMP|TST|OUT)-([0-9]{1,6})\Z")
MAX_RECORDS = 2000
MAX_TEXT = 200
MAX_BYTES = 2_000_000
FIRST_LINE = "<!-- Written by trace.py. Do not edit: the next build replaces this file. -->"
GAP = "**GAP**"
PLAIN_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}\Z")
JSONISH = re.compile(r"(`{3,}|~{3,}).*json", re.IGNORECASE)
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)\Z")


class Refused(Exception):
    """The tool will not run. Nothing has been written."""


# ---------------------------------------------------------------- small helpers

def stage_of(record_id):
    return PREFIXES.index(record_id.split("-")[0])


def sort_key(record_id):
    prefix, number = record_id.split("-")
    return (PREFIXES.index(prefix), int(number), number)


def in_order(ids):
    return sorted(ids, key=sort_key)


def in_code(text):
    """Show somebody else's text as code, so that it cannot be read as part of the page."""
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    fence = "`" * (longest + 1)
    pad = " " if text.startswith("`") or text.endswith("`") else ""
    return f"{fence}{pad}{text}{pad}{fence}"


def a_text(value, what):
    if not isinstance(value, str):
        raise Refused(f"{what} is not text")
    if not value or value != value.strip():
        raise Refused(f"{what} is empty, or begins or ends with a space")
    if len(value) > MAX_TEXT:
        raise Refused(f"{what} is longer than {MAX_TEXT} characters")
    for char in value:
        if unicodedata.category(char) in ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp"):
            raise Refused(f"{what} holds a line break or a character that cannot be shown")
    return value


def an_id(value, what):
    if not isinstance(value, str) or not ID_RE.match(value):
        shown = in_code(value[:40]) if isinstance(value, str) and value.isprintable() and value else "it"
        raise Refused(f"{what} is not an identifier like INT-01 ({shown})")
    return value


def quoted(text):
    """A name from the data, for a refusal: as code, cut short, and not at all if it holds something unprintable."""
    return in_code(text[:40]) if text and text.isprintable() else "(a name that cannot be shown)"


def plain(text):
    return "".join(char if char.isprintable() else "?" for char in text)


def a(word):
    return ("an " if word[0] in "aeiou" else "a ") + word


def count(number, prefix):
    return f"{number} {NAME[prefix] if number == 1 else PLURAL[prefix].lower()}"


def no_repeats(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise Refused(f"the same name is there twice in one record: {quoted(key)}")
        seen[key] = value
    return seen


def say(text):
    if sys.stdout is None:
        return
    encoding = sys.stdout.encoding or "utf-8"
    print(text.encode(encoding, errors="backslashreplace").decode(encoding))


# ---------------------------------------------------------------- reading the data

def read_data(path):
    """Returns ({id: {"title", "from"}}, sha256 of the file). Raises Refused."""
    try:
        if not stat.S_ISREG(os.stat(path).st_mode):
            raise Refused("the data file cannot be read (it is not a plain file)")
        with open(path, "rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
    except OSError as error:
        raise Refused(f"the data file cannot be read ({error.strerror})") from None
    if len(raw) > MAX_BYTES:
        raise Refused(f"the data file is larger than {MAX_BYTES} bytes")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise Refused("the data file is not UTF-8 text") from None

    if text.startswith("\ufeff"):
        raise Refused("the data file starts with a byte-order mark: save it as plain UTF-8 without one")

    # A json block is read only when it stands on its own. One that is opened another way, or that sits inside
    # another fenced block or a comment, is refused: skipping it would lose records, reading it would invent them.
    blocks, inside, start, other, comment = [], None, 0, None, 0
    for number, line in enumerate(text.split("\n"), start=1):
        line = line.rstrip("\r")
        if inside is not None:
            if line == "```":
                blocks.append((start, "\n".join(inside)))
                inside = None
            else:
                inside.append(line)
            continue
        jsonish = JSONISH.search(line) is not None
        fence = FENCE.match(line)
        if other is not None:
            if jsonish:
                raise Refused(f"line {number} has a fence mark and the word json, inside the fenced block that opens at "
                              f"line {other[2]}: the tool cannot tell an example from data there")
            if fence and fence.group(1)[0] == other[0] and len(fence.group(1)) >= other[1] and not fence.group(2).strip():
                other = None
        elif comment:
            if jsonish:
                raise Refused(f"line {number} has a fence mark and the word json, inside the comment that opens at "
                              f"line {comment}: the tool cannot tell an example from data there")
            if "-->" in line:
                comment = number if "<!--" in line.rsplit("-->", 1)[-1] else 0
        elif line == "```json":
            inside, start = [], number
        elif jsonish:
            raise Refused(f"line {number} has a fence mark and the word json but is not exactly ```json: the tool "
                          "cannot tell whether a json block opens there")
        elif fence:
            other = (fence.group(1)[0], len(fence.group(1)), number)
        elif "<!--" in line.rsplit("-->", 1)[-1]:
            comment = number
    if inside is not None:
        raise Refused(f"the json block that opens at line {start} is never closed")

    records, numbers = {}, {}
    for start, body in blocks:
        where = f"the json block at line {start}"
        try:
            data = json.loads(body, object_pairs_hook=no_repeats)
        except (ValueError, RecursionError):
            raise Refused(f"{where} cannot be read as JSON") from None
        if not isinstance(data, list):
            raise Refused(f"{where} is not a list of records")
        for position, record in enumerate(data, start=1):
            what = f"record {position} of {where}"
            if not isinstance(record, dict):
                raise Refused(f"{what} is not a record")
            if set(record) != {"id", "title", "from"}:
                missing = sorted({"id", "title", "from"} - set(record))
                extra = sorted(set(record) - {"id", "title", "from"})
                parts = (["lacks " + ", ".join(missing)] if missing else []) + \
                    (["has an unknown part: " + ", ".join(quoted(key) for key in extra)] if extra else [])
                raise Refused(f"{what} " + " and ".join(parts))
            record_id = an_id(record["id"], f"the id of {what}")
            if record_id in records:
                raise Refused(f"{record_id} is in the data twice")
            if sort_key(record_id)[:2] in numbers:
                raise Refused(f"{numbers[sort_key(record_id)[:2]]} and {record_id} are both in the data: the same number "
                              "written two ways. Too alike to tell apart, so one of them must be renamed")
            numbers[sort_key(record_id)[:2]] = record_id
            if len(records) >= MAX_RECORDS:
                raise Refused(f"the data has more than {MAX_RECORDS} records")
            title = a_text(record["title"], f"the title of {record_id}")
            if not isinstance(record["from"], list):
                raise Refused(f"the \"from\" of {record_id} is not a list")
            sources = []
            for source in record["from"]:
                an_id(source, f"a \"from\" of {record_id}")
                if source == record_id:
                    raise Refused(f"{record_id} names itself in its \"from\"")
                if source in sources:
                    raise Refused(f"{record_id} names {source} twice in its \"from\"")
                if stage_of(source) >= stage_of(record_id):
                    raise Refused(
                        f"{record_id} names {source} in its \"from\": {a(NAME[record_id[:3]])} cannot come from "
                        f"{'another ' + NAME[source[:3]] if source[:3] == record_id[:3] else 'a later stage, ' + a(NAME[source[:3]])}"
                    )
                sources.append(source)
            records[record_id] = {"title": title, "from": sources}
    if not records:
        raise Refused("the data file holds no record: " + ("its json blocks are empty" if blocks else "no ```json block was found"))
    return records, hashlib.sha256(raw).hexdigest()


# ---------------------------------------------------------------- working it out

class Thread:
    """Everything the tool works out from the records. Nothing here reads or writes a file."""

    def __init__(self, records):
        self.records = records
        self.ids = in_order(records)
        self.parents = {i: [s for s in records[i]["from"] if s in records] for i in self.ids}
        self.broken = [(i, s) for i in self.ids for s in in_order(records[i]["from"]) if s not in records]
        self.children = {i: [] for i in self.ids}
        for i in self.ids:
            for parent in self.parents[i]:
                self.children[parent].append(i)
        # Links only go to an earlier stage, so walking the stages in order visits a record after all it comes from.
        self.before = {}
        for i in self.ids:
            found = set()
            for parent in self.parents[i]:
                found.add(parent)
                found |= self.before[parent]
            self.before[i] = found
        self.after = {i: set() for i in self.ids}
        for i in self.ids:
            for earlier in self.before[i]:
                self.after[earlier].add(i)
        self.intents = [i for i in self.ids if i.startswith("INT-")]
        self.reached_by = {i: in_order(x for x in self.before[i] if x.startswith("INT-")) for i in self.ids}

    def of_stage(self, ids, prefix):
        return in_order(i for i in ids if i.startswith(prefix + "-"))

    def cell(self, intent, prefix):
        return self.of_stage(self.after[intent], prefix)

    def gaps(self):
        """[(intent, stage prefix)] for every empty cell, in order."""
        return [(intent, prefix) for intent in self.intents for prefix in PREFIXES[1:] if not self.cell(intent, prefix)]

    def orphans(self):
        return [i for i in self.ids if not i.startswith("INT-") and not self.reached_by[i]]

    def dead_ends(self):
        """[(record, [names of the stages missing after it])] for decisions, work items and implementations."""
        found = []
        for i in self.ids:
            stage = stage_of(i)
            if 1 <= stage <= 3:
                wanted = PREFIXES[stage + 1:5]
                if not any(self.of_stage(self.after[i], prefix) for prefix in wanted):
                    found.append((i, [NAME[prefix] for prefix in wanted]))
        return found

    def skips(self):
        """[(record, the record it comes from, [names of the stages between])]"""
        found = []
        for i in self.ids:
            for parent in in_order(self.parents[i]):
                between = PREFIXES[stage_of(parent) + 1:stage_of(i)]
                if i.startswith("OUT-"):
                    between = [prefix for prefix in between if prefix != "TST"]
                if between:
                    found.append((i, parent, [NAME[prefix] for prefix in between]))
        return found

    def untested(self, implementation):
        return not self.of_stage(self.after[implementation], "TST")

    def outcomes_at_risk(self):
        """[(outcome, implementations behind it, the untested ones among them)] where something is wrong."""
        found = []
        for outcome in self.of_stage(self.ids, "OUT"):
            built = self.of_stage(self.before[outcome], "IMP")
            bare = [i for i in built if self.untested(i)]
            if not built or bare:
                found.append((outcome, built, bare))
        return found

    def tests_on_nothing(self):
        return [i for i in self.of_stage(self.ids, "TST") if not self.of_stage(self.before[i], "IMP")]

    def intents_without_test(self):
        return [intent for intent in self.intents if not self.cell(intent, "TST")]

    def tests_without_intent(self):
        return [i for i in self.of_stage(self.ids, "TST") if not self.reached_by[i]]

    def under(self, record_id):
        reached = self.reached_by[record_id]
        return "under " + ", ".join(reached) if reached else "orphan: no intent reaches it"


# ---------------------------------------------------------------- the matrix page

def findings(thread):
    """The named findings, as (heading, [lines]). The matrix page and the build's printed summary both use it."""
    gaps = [f"{intent}: no {NAME[prefix]}" for intent, prefix in thread.gaps()]
    no_test = [f"{intent}: no test is linked to it, directly or through anything built for it"
               for intent in thread.intents_without_test()]
    no_intent = [f"{test}: no intent is behind it" for test in thread.tests_without_intent()]
    orphans = [f"{i} ({NAME[i[:3]]})" for i in thread.orphans()]
    alike = {sort_key(i)[:2]: i for i in thread.ids}
    broken = [f"{i} names {source}, which is not in the data" + (
        f" ({alike[sort_key(source)[:2]]} is: the same number written another way)" if sort_key(source)[:2] in alike else "")
        for i, source in thread.broken]
    dead = [f"{i} ({thread.under(i)}): no {' or '.join(missing)} after it" for i, missing in thread.dead_ends()]
    skips = [f"{i} comes straight from {parent}: no {' or '.join(between)} between them"
             for i, parent, between in thread.skips()]
    risk = []
    for outcome, built, bare in thread.outcomes_at_risk():
        if not built:
            risk.append(f"{outcome} ({thread.under(outcome)}): no implementation is behind it")
        else:
            risk.append(f"{outcome} ({thread.under(outcome)}): rests on {', '.join(bare)}, which "
                        f"{'has' if len(bare) == 1 else 'have'} no test")
    bare_tests = [f"{test} ({thread.under(test)}): no implementation is behind it" for test in thread.tests_on_nothing()]
    return [
        ("Gaps: a stage with no link", gaps),
        ("Intents with no test", no_test),
        ("Tests with no intent", no_intent),
        ("Orphans: records no intent reaches", orphans),
        ("Broken links", broken),
        ("Dead ends: where a thread stops before a test", dead),
        ("Links that skip a stage", skips),
        ("Outcomes that rest on untested work, or on nothing built", risk),
        ("Tests with nothing built behind them", bare_tests),
    ]


def how_many(thread):
    stages = ", ".join(count(len(thread.of_stage(thread.ids, prefix)), prefix) for prefix in PREFIXES)
    return f"{len(thread.ids)} record{'' if len(thread.ids) == 1 else 's'}: {stages}"


def matrix_text(thread, data_name, data_sha):
    lines = [FIRST_LINE, "", "# Traceability matrix", ""]
    lines += [f"Built from `{data_name}` (sha256 `{data_sha}`): {how_many(thread)}.", ""]
    if thread.broken:
        one = len(thread.broken) == 1
        lines += [f"**{len(thread.broken)} link{' in the data names' if one else 's in the data name'} a record that is "
                  f"not there.** {'It is' if one else 'They are'} listed under \"Broken links\" and "
                  f"link{'s' if one else ''} nothing here.", ""]
    lines += ["A cell lists the records of that stage the intent reaches by identifier. **GAP** means it reaches none.",
              "A record that serves two intents is in both rows.", ""]
    lines += ["| Intent | " + " | ".join(PLURAL[prefix] for prefix in PREFIXES[1:]) + " |",
              "|---|" + "---|" * 5]
    for intent in thread.intents:
        cells = [", ".join(thread.cell(intent, prefix)) or GAP for prefix in PREFIXES[1:]]
        lines.append(f"| {intent} | " + " | ".join(cells) + " |")
    lines.append("")
    if not thread.intents:
        lines += ["There is no intent in the data, so the matrix has no row.", ""]
    for heading, found in findings(thread):
        lines += [f"## {heading}", ""]
        if heading.startswith("Orphans"):
            for prefix in PREFIXES[1:]:
                here = thread.of_stage(thread.orphans(), prefix)
                lines.append(f"- {PLURAL[prefix]}: " + (", ".join(here) if here else "none"))
        else:
            lines += [f"- {line}" for line in found] or ["None."]
        lines.append("")
    lines += ["## The records", "", "| Identifier | Stage | Comes from | Title |", "|---|---|---|---|"]
    for i in thread.ids:
        sources = ", ".join(in_order(thread.records[i]["from"])) or "nothing"
        title = in_code(thread.records[i]["title"]).replace("|", "\\|")
        lines.append(f"| {i} | {NAME[i[:3]]} | {sources} | {title} |")
    return "\n".join(lines) + "\n"


def summary(thread):
    lines = []
    for heading, found in findings(thread):
        lines.append(f"{heading}: {len(found)}")
        lines += [f"  {line}" for line in found]
    return lines


# ---------------------------------------------------------------- the two traces

def trace_lines(thread, start, step, missing):
    """An indented tree from `start`, following step(id) -> ids. A record already shown is not opened again."""
    lines, shown = [], set()

    def walk(record_id, depth):
        again = record_id in shown
        title = in_code(thread.records[record_id]["title"])
        lines.append(f"{'  ' * depth}{record_id}  {NAME[record_id[:3]]}  {title}" + ("  (shown above)" if again else ""))
        if again:
            return
        shown.add(record_id)
        for line in missing(record_id):
            lines.append(f"{'  ' * (depth + 1)}{line}")
        for following in step(record_id):
            walk(following, depth + 1)

    walk(start, 0)
    return lines, shown


def back_lines(thread, start):
    def missing(record_id):
        found = [f"(names {source}, which is not in the data: this link is broken)"
                 for i, source in thread.broken if i == record_id]
        if not thread.parents[record_id] and not record_id.startswith("INT-"):
            found.append("(comes from no record in the data)")
        return found

    lines, _ = trace_lines(thread, start, lambda i: in_order(thread.parents[i]), missing)
    reached = [start] if start.startswith("INT-") else thread.reached_by[start]
    lines = [f"Backward from {start}: each line comes from the lines indented under it."] + lines + [""]
    lines.append("Intent reached: " + (", ".join(reached) if reached else "NONE. No intent is behind this record."))
    return lines


def forward_lines(thread, start):
    dead = dict(thread.dead_ends())

    def missing(record_id):
        return [f"(no {' or '.join(dead[record_id])} after it)"] if record_id in dead else []

    lines, shown = trace_lines(thread, start, lambda i: in_order(thread.children[i]), missing)
    lines = [f"Forward from {start}: each line leads to the lines indented under it."] + lines + [""]
    tests = thread.of_stage(thread.after[start], "TST")
    outcomes = thread.of_stage(thread.after[start], "OUT")
    lines.append("Tests reached: " + (", ".join(tests) if tests else "NONE."))
    lines.append("Outcomes reached: " + (", ".join(outcomes) if outcomes else "NONE."))
    if not start.startswith("INT-"):
        reached = thread.reached_by[start]
        lines.append(f"Intents that reach {start}: " + (", ".join(reached) if reached else "NONE. It is an orphan."))
    shared = [i for i in in_order(shown) if len(thread.reached_by[i]) > 1]
    if shared:
        lines.append("Reached by more than one intent: " + "; ".join(f"{i} ({', '.join(thread.reached_by[i])})" for i in shared))
    return lines


# ---------------------------------------------------------------- writing the matrix

def kind_of(path):
    try:
        mode = os.lstat(path).st_mode
    except FileNotFoundError:
        return "none"
    if stat.S_ISLNK(mode):
        return "link"
    return "file" if stat.S_ISREG(mode) else "other"


def check_out(out, data_path):
    name = os.path.basename(out)
    if not re.match(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}\.md\Z", name):
        raise Refused("--out is not a plain file name ending in .md")
    folder = os.path.dirname(out) or "."
    if not os.path.isdir(folder):
        raise Refused("the folder of --out is not there")
    kind = kind_of(out)
    if kind == "link":
        raise Refused("--out is a link")
    if kind == "other":
        raise Refused("--out is not a plain file")
    if os.path.exists(data_path) and os.path.exists(out) and os.path.samefile(out, data_path):
        raise Refused("--out is the data file")
    if kind == "file":
        with open(out, "rb") as stream:
            first = stream.read(len(FIRST_LINE) + 1)
        if first != (FIRST_LINE + "\n").encode():
            raise Refused("--out is a file whose first line is not this tool's mark: it will not be written over")


def write_out(out, text):
    temporary = out + ".trace-tmp"
    handle = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(text.encode("utf-8"))
        os.replace(temporary, out)
    except OSError:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


# ---------------------------------------------------------------- the commands

class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Refused(message)


def run(argv):
    parser = Parser(prog="trace.py", allow_abbrev=False, add_help=False)
    commands = parser.add_subparsers(dest="command", required=True, parser_class=Parser)
    build = commands.add_parser("build", allow_abbrev=False, add_help=False)
    build.add_argument("--data", required=True)
    build.add_argument("--out", required=True)
    for name in ("back", "forward"):
        walk = commands.add_parser(name, allow_abbrev=False, add_help=False)
        walk.add_argument("--data", required=True)
        walk.add_argument("--id", required=True)
    args = parser.parse_args(argv)

    if not PLAIN_NAME.match(os.path.basename(args.data)):
        raise Refused("the name of the data file is not a plain one: a letter or digit first, then letters, digits, "
                      "dot, dash and underscore, 81 characters at most")
    if args.command == "build":
        try:
            check_out(args.out, args.data)
        except OSError as error:
            raise Refused(f"--out cannot be looked at ({error.strerror})") from None
    records, data_sha = read_data(args.data)
    thread = Thread(records)

    if args.command == "build":
        text = matrix_text(thread, os.path.basename(args.data), data_sha)
        try:
            write_out(args.out, text)
        except FileExistsError:
            raise Refused(f"a file named {os.path.basename(args.out)}.trace-tmp is in the way: the tool needs that name for "
                          "its working file and does not remove what is there") from None
        except OSError as error:
            raise Refused(f"the matrix could not be written ({error.strerror})") from None
        lines = [f"Read {how_many(thread)}."]
        lines += summary(thread)
        lines.append(f"Matrix written: {os.path.basename(args.out)}, sha256 {hashlib.sha256(text.encode()).hexdigest()}")
        return lines

    an_id(args.id, "--id")
    if args.id not in records:
        alike = {sort_key(i)[:2]: i for i in records}.get(sort_key(args.id)[:2])
        raise Refused(f"--id {args.id} is not in the data" + (
            f" ({alike} is: the same number written another way)" if alike else ""))
    return back_lines(thread, args.id) if args.command == "back" else forward_lines(thread, args.id)


def main(argv=None):
    try:
        lines = run(sys.argv[1:] if argv is None else argv)
    except Refused as error:
        say(f"REFUSED: {plain(str(error))}. Nothing was written.")
        return 1
    say("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
