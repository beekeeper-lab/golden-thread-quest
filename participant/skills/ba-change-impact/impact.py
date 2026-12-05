#!/usr/bin/env python3
"""Given a proposed change, show what it touches in a repository, how that is known, and where the trace stops.

Written by an AI assistant (Claude) at the participant's direction.

    python3 -B impact.py marks --repo REPO
    python3 -B impact.py reach --repo REPO --change CHG-1
    python3 -B impact.py words --repo REPO --change CHG-1
    python3 -B impact.py trace --repo REPO --change CHG-1 [--out REPORT.md]
    python3 -B impact.py back  --repo REPO --from tests/test_seating.py

PART 1 OF THE TOOL: READING. PART 2: THE CHANGE AND WHAT IT REACHES. (The rest is built on top, in later parts.)

The rules of reading:

 1. The tool only reads. It opens files in REPO for reading and never writes there. It contacts nothing and reads
    no clock.
 2. Five folders at the top of REPO are the five areas, and each area has one mark:
        requirements/  @depends-on      src/  @implements      tests/  @verifies
        docs/  @describes               release/  @includes
    The folder decides the area, whatever a file is called. changes/ holds proposed changes. Anything else at the
    top of REPO is outside the five areas: it is listed by `marks` and not read. Outside the five areas a name
    that begins with a dot is passed over, and `marks` says how many were. INSIDE one of the five areas nothing
    is passed over in silence: a name that begins with a dot, a folder that is a link, and a folder that cannot
    be opened are each kept as one entry that was not read, and so land under "could not be traced".
 3. A requirement's identifier is the name of its file: requirements/REQ-3.md is REQ-3. An identifier is REQ- or
    CHG- and one to six digits.
 4. A mark is an @ word of rule 2 followed, on the same line, by identifiers with commas between them:
        # @implements REQ-1, REQ-3            <!-- @describes REQ-3 -->
    One mark is read per line. Only the mark of a file's own area is followed. Every mark may name requirements;
    only @includes may also name a change.
 5. Nothing about a file is guessed. What the tool cannot use is kept as a PROBLEM of that file, with its line:
    a mark with no identifier or with something that is not one; a mark of another area; a requirement that
    leans on itself; a file in requirements/ whose name is not an identifier. A file that is a link, is not
    text, or is larger than 1,000,000 bytes is not read, and that is its problem.
 6. Files are listed in the order of the areas, then of their paths; requirements by their number first. The
    same folder gives the same output.
 7. REFUSED, exit code 1, one line: REPO that is not a folder or is a link; none of the five area folders
    there; more than 2000 files; two requirement files with the same number (REQ-3.md and REQ-03.md, or one in
    a subfolder); a path that holds a character that cannot be shown; an option the tool does not have.

The rules of the change and of reach:

 8. A change is the file changes/CHG-n.yaml. The tool reads four lines of it and nothing else, each exactly once,
    in any order. Empty lines and lines that begin with # are passed over:
        id: CHG-1                               the same as the file's name
        title: Raise the limit                  1 to 200 characters
        changes: [REQ-3]                        the requirements the change is ABOUT: one or more
        old_text: ["6 guests", "six guests"]    the old words, in double quotes: none, one or several
    REFUSED: anything else in the file; a requirement in `changes` that the repository does not have; old words
    that hold a double quote or a backslash, are empty, are longer than 80 characters, or are there twice.
 9. REACH. The requirements the change names are 0 steps away. A requirement whose @depends-on names one of
    them is 1 step away, through it. One whose @depends-on names a requirement 1 step away is 2 steps away, and
    so on until nothing new is found. A requirement found twice keeps its SHORTEST distance. A circle of marks
    ends, because nothing is visited twice.
10. Reached means that a chain of marks leads there. It does NOT mean the requirement has to change: a person
    decides that.
11. THE OLD WORDS. This is a second way of finding things, and a weaker one: it finds text, not links. Every
    file of the five areas that was read is searched, line by line, for each of the change's old words:
      - capitals do not matter: "Six Guests" is found by "six guests";
      - the words must stand alone: "6 guests" is not found in "16 guests" or in "6 guestsheets" (a letter, a
        digit or an underscore next to the words means they are part of something longer);
      - a space in the old words stands for any run of spaces and tabs.
    NOT found: the same thing said in other words ("at most 6", "half a dozen guests"), and words that are
    broken over two lines. changes/ is not searched: the change holds its own old words.
    The change's own name (CHG-1) is searched for in the same way. A line that holds it outside a mark is text.
    If the change gives no old words, the search for old words does not run, and the tool says so wherever it
    would otherwise say that none was found.

The rules of sorting:

12. Every file of the five areas goes into exactly ONE of four piles. The first rule that fits decides:
      a. AFFECTED, FOUND BY IDENTIFIER. A requirement the change reaches; or a file whose mark names a reached
         requirement; or a release file whose @includes names the change itself. Its distance is that of the
         nearest requirement it names. Old words in such a file are added to its evidence.
         A requirement the change names is here even when its own file could not be read; the tool says so.
      b. AFFECTED, FOUND BY THE OLD WORDS ONLY. Not a, and a line holds the old words, or holds the change's
         own name (CHG-1) in plain words, outside a mark. That is text too, not a link.
      c. COULD NOT BE TRACED. Not a or b, and the tool has nothing to go by or cannot trust what it has: the
         file was not read; it has no mark; a mark in it could not be used; a mark names something the
         repository does not have; a file in requirements/ whose name is not an identifier.
      d. CHECKED AND NOT AFFECTED. What is left: a requirement that no chain reaches, or a file whose marks
         all name requirements that exist and that no chain reaches; and none of the old words on any line.
    So "not affected" is only said of a file the tool could follow. Silence is never read as "not affected".
13. Every piece of evidence is a file, a line number and the line itself.
14. Also reported: every mark that names something the repository does not have, wherever it is; whether any
    release file names the change, in a mark or in plain words; for each reached requirement, which files of
    each area are marked with it, or "nothing marked"; and, beside an affected file, the first problem in it.

The rules of the report:

15. With --out, `trace` also writes the report: a Markdown page, area by area, each with the four piles. Without
    --out it writes nothing at all.
16. The report is never written inside REPO: the trace must leave the repository as it found it. REFUSED: --out
    in REPO or in a folder under it; a file name that is not a plain name ending in .md; a folder that is not
    there; --out that is a link, or a file whose first line is not the tool's own mark (so the tool only ever
    replaces a report it wrote); a file REPORT.md.impact-tmp in the way (the tool writes there first, then
    renames; it never removes what it finds).
17. The same repository and the same change give the same report, byte for byte. The report does not hold the
    path of the repository, a date or a time. It holds the fingerprint of what was read.

The rules of the trace back:

18. `back` starts at one file of the five areas, named as the tool lists it (tests/test_seating.py), and goes
    the other way: to the requirements its mark names, then to the requirements each of those leans on by
    @depends-on, until a requirement leans on nothing. It needs no change and writes nothing.
19. Each step shows the line that carries it. A name the repository does not have is shown, and the trace stops
    there. A requirement already shown is not opened again. REFUSED: --from that is not a file of the five
    areas, or one that was not read.

Exit codes: 0 done. 1 refused; also 1 when whoever reads the output stops reading, and when the tool meets
something it did not foresee (one REFUSED line that says it is a fault in the tool).
"""

import argparse
import hashlib
import os
import re
import stat
import sys

AREAS = [
    ("requirements", "Requirements", "depends-on"),
    ("src", "Code", "implements"),
    ("tests", "Tests", "verifies"),
    ("docs", "Documentation", "describes"),
    ("release", "Release", "includes"),
]
FOLDERS = [folder for folder, _, _ in AREAS]
TITLE = {folder: title for folder, title, _ in AREAS}
MARK_OF = {folder: mark for folder, _, mark in AREAS}
ID_RE = re.compile(r"(REQ|CHG)-([0-9]{1,6})\Z")
MARK_RE = re.compile(r"@(depends-on|implements|verifies|describes|includes)(?![A-Za-z0-9_-])(.*)")
REQ_FILE_RE = re.compile(r"(REQ-[0-9]{1,6})\.md\Z")
MAX_FILES = 2000
MAX_BYTES = 1_000_000
DOT = "its name begins with a dot, and such names are not looked into"


class Refused(Exception):
    """The tool will not run. Nothing has been written."""


# ---------------------------------------------------------------- small helpers

def number_of(identifier):
    kind, digits = identifier.split("-")
    return (kind, int(digits))


def in_order(identifiers):
    return sorted(identifiers, key=lambda i: (0 if i.startswith("CHG") else 1, int(i.split("-")[1]), i))


def in_code(text):
    """Show somebody else's text as code, so that it cannot be read as part of the page."""
    text = "".join(char if char.isprintable() or char == "\t" else "?" for char in text)
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    fence = "`" * (longest + 1)
    pad = " " if text.startswith("`") or text.endswith("`") else ""
    return f"{fence}{pad}{text}{pad}{fence}"


def plain(text):
    return "".join(char if char.isprintable() else "?" for char in text)


def say(text):
    if sys.stdout is None:
        return
    encoding = sys.stdout.encoding or "utf-8"
    print(text.encode(encoding, errors="backslashreplace").decode(encoding))


# ---------------------------------------------------------------- reading the repository

class File:
    """One file of the repository, as read. Nothing here is worked out: only what the file holds."""

    def __init__(self, path, area):
        self.path = path            # with forward slashes, from the top of the repository
        self.area = area            # one of FOLDERS
        self.lines = None           # the text, line by line, or None when the file was not read
        self.sha = None
        self.requirement = None     # for a file of requirements/: the identifier its name gives
        self.marks = []             # [(identifier, line number)] from the mark of the file's own area
        self.problems = []          # [(line number or 0, what is wrong)]


def read_text(full, file):
    mode = os.lstat(full).st_mode
    if stat.S_ISLNK(mode):
        file.problems.append((0, "it is a link, and links are not followed"))
        return
    if not stat.S_ISREG(mode):
        file.problems.append((0, "it is not a plain file"))
        return
    try:
        with open(full, "rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
    except OSError as error:
        file.problems.append((0, f"it cannot be read ({error.strerror})"))
        return
    if len(raw) > MAX_BYTES:
        file.problems.append((0, f"it is larger than {MAX_BYTES} bytes"))
        return
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        file.problems.append((0, "it is not UTF-8 text"))
        return
    if "\x00" in text:
        file.problems.append((0, "it is not text"))
        return
    file.sha = hashlib.sha256(raw).hexdigest()
    file.lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")


def read_marks(file):
    own = MARK_OF[file.area]
    for number, line in enumerate(file.lines, start=1):
        found = MARK_RE.search(line)
        if not found:
            continue
        word, rest = found.group(1), found.group(2).strip()
        if rest.endswith("-->"):
            rest = rest[:-3].strip()
        if word != own:
            file.problems.append((number, f"the mark @{word} belongs to another area and is not followed here"))
            continue
        names = [name.strip() for name in rest.split(",")] if rest else []
        if not names:
            file.problems.append((number, f"the mark @{word} names nothing"))
            continue
        for name in names:
            if not name:
                file.problems.append((number, f"the mark @{word} has a comma with no name beside it"))
            elif not ID_RE.match(name):
                shown = in_code(name[:40]) if name and name.isprintable() else "something that cannot be shown"
                file.problems.append((number, f"the mark @{word} names {shown}, which is not an identifier"))
            elif name.startswith("CHG-") and word != "includes":
                file.problems.append((number, f"the mark @{word} names {name}, but only @includes may name a change"))
            elif name == file.requirement:
                file.problems.append((number, f"{name} is said to lean on itself"))
            elif name not in [identifier for identifier, _ in file.marks]:
                file.marks.append((name, number))


class Repository:
    def __init__(self, top):
        if os.path.islink(os.path.normpath(top)) or not os.path.isdir(top):
            raise Refused("--repo is not a folder, or is a link")
        self.top = top
        self.files = []             # the files of the five areas, in order
        self.changes = []           # paths under changes/
        self.outside = []           # paths outside the five areas and changes/
        self.dotted = 0             # names beginning with a dot, passed over
        if not any(os.path.isdir(os.path.join(top, folder)) for folder in FOLDERS):
            raise Refused("--repo has none of the five area folders: " + ", ".join(FOLDERS))
        count = 0
        failed = []                 # the folders that could not be opened
        for folder, names, files in os.walk(top, onerror=failed.append):
            enter = []
            for name in sorted(names):
                full = os.path.join(folder, name)
                if name.startswith("."):
                    self.skip(full, True, DOT)
                elif os.path.islink(full):
                    self.skip(full, True, "it is a folder that is a link, and links are not followed")
                else:
                    enter.append(name)
            names[:] = enter
            for name in sorted(files):
                full = os.path.join(folder, name)
                if name.startswith("."):
                    self.skip(full, False, DOT)
                    continue
                path = os.path.relpath(full, top).replace(os.sep, "/")
                if not path.isprintable():
                    raise Refused("a path in the repository holds a character that cannot be shown: " + plain(path))
                count += 1
                if count > MAX_FILES:
                    raise Refused(f"the repository has more than {MAX_FILES} files")
                first = path.split("/")[0] if "/" in path else ""
                if first in FOLDERS:
                    self.files.append(self.read(full, path, first))
                elif first == "changes":
                    self.changes.append(path)
                else:
                    self.outside.append(path)
        for error in failed:
            if os.path.abspath(error.filename) == os.path.abspath(top):
                raise Refused(f"the repository cannot be read ({error.strerror})")
            self.skip(error.filename, True, f"it is a folder that cannot be opened ({error.strerror})")
        self.files.sort(key=lambda file: (FOLDERS.index(file.area),
                                          number_of(file.requirement)[1] if file.requirement else MAX_FILES ** 3,
                                          file.path))
        self.requirements = {}      # {identifier: File}
        numbers = {}
        for file in self.files:
            if file.requirement:
                if number_of(file.requirement) in numbers:
                    other = numbers[number_of(file.requirement)]
                    raise Refused(f"{other.path} and {file.path} are the same requirement number: one must be renamed")
                numbers[number_of(file.requirement)] = file
                self.requirements[file.requirement] = file

    def skip(self, full, is_folder, why):
        """Something the tool does not look into. Inside one of the five areas it is kept as a file that was
        not read, so that it is reported and never passed over in silence."""
        path = os.path.relpath(full, self.top).replace(os.sep, "/") + ("/" if is_folder else "")
        if not path.isprintable():
            raise Refused("a path in the repository holds a character that cannot be shown: " + plain(path))
        first = path.split("/")[0] if "/" in path else ""
        if first in FOLDERS:
            file = File(path, first)
            file.problems.append((0, why))
            self.files.append(file)
        elif why == DOT:
            self.dotted += 1
        else:
            self.outside.append(path)

    def read(self, full, path, area):
        file = File(path, area)
        if area == "requirements":
            named = REQ_FILE_RE.match(path.split("/")[-1])
            if named:
                file.requirement = named.group(1)
            else:
                file.problems.append((0, "its name is not an identifier like REQ-3.md, so nothing can point to it"))
        read_text(full, file)
        if file.lines is not None:
            read_marks(file)
        return file

    def fingerprint(self):
        """One checksum for everything that was read: the paths and the contents of the files of the five areas."""
        whole = hashlib.sha256()
        for file in self.files:
            whole.update(f"{file.path}\n{file.sha or 'not read'}\n".encode("utf-8"))
        return whole.hexdigest()


# ---------------------------------------------------------------- the change

CHANGE_FILE_RE = re.compile(r"(CHG-[0-9]{1,6})\.yaml\Z")
LINE_RE = re.compile(r"(id|title|changes|old_text):(?: (.*))?\Z")
IDS_RE = re.compile(r"\[\s*([A-Z]+-[0-9]+\s*(?:,\s*[A-Z]+-[0-9]+\s*)*)\]\Z")
WORDS_RE = re.compile(r'\[\s*(?:"[^"\\]*"\s*(?:,\s*"[^"\\]*"\s*)*)?\]\Z')
MAX_TITLE = 200
MAX_WORDS = 80


class Change:
    def __init__(self, path, identifier, title, changes, old_text):
        self.path = path
        self.id = identifier
        self.title = title
        self.changes = changes          # the requirements the change is about, in order
        self.old_text = old_text        # the old words, as written
        self.lines = []                 # the file's lines
        self.where = {}                 # {"changes": line number, ...}


def read_change(repo, wanted):
    """Find changes/CHG-n.yaml for the identifier asked for, and read its four lines. Anything unclear is refused."""
    if not ID_RE.match(wanted) or not wanted.startswith("CHG-"):
        raise Refused("--change is not an identifier like CHG-1")
    same = [path for path in repo.changes
            if CHANGE_FILE_RE.match(path.split("/")[-1])
            and number_of(CHANGE_FILE_RE.match(path.split("/")[-1]).group(1)) == number_of(wanted)]
    if len(same) > 1:
        raise Refused("two files in changes/ have that change's number: " + " and ".join(same))
    if not same or same[0] != f"changes/{wanted}.yaml":
        raise Refused(f"there is no file changes/{wanted}.yaml in the repository")
    path = same[0]
    holder = File(path, "changes")
    read_text(os.path.join(repo.top, *path.split("/")), holder)
    if holder.lines is None:
        raise Refused(f"{path} was not read: {holder.problems[0][1]}")
    parts = {}
    for number, line in enumerate(holder.lines, start=1):
        if not line.strip() or line.startswith("#"):
            continue
        found = LINE_RE.match(line)
        if not found:
            raise Refused(f"{path} line {number} is not one of id, title, changes, old_text followed by a colon and a space")
        key, value = found.group(1), (found.group(2) or "").strip()
        if key in parts:
            raise Refused(f"{path} line {number} gives {key} a second time")
        parts[key] = (value, number)
    for key in ("id", "title", "changes", "old_text"):
        if key not in parts:
            raise Refused(f"{path} has no line for {key}")
    if parts["id"][0] != wanted:
        raise Refused(f"{path} line {parts['id'][1]}: the id is not {wanted}, the name of the file")
    title = parts["title"][0]
    if not title or len(title) > MAX_TITLE or not title.isprintable():
        raise Refused(f"{path} line {parts['title'][1]}: the title is empty, longer than {MAX_TITLE} characters, or cannot be shown")
    listed = IDS_RE.match(parts["changes"][0])
    if not listed:
        raise Refused(f"{path} line {parts['changes'][1]}: changes is not a list like [REQ-3] with at least one requirement")
    changes = []
    for name in [name.strip() for name in listed.group(1).split(",")]:
        if not ID_RE.match(name) or not name.startswith("REQ-"):
            raise Refused(f"{path} line {parts['changes'][1]}: {name} is not an identifier of a requirement")
        if name not in repo.requirements:
            other = [known for known in repo.requirements if number_of(known) == number_of(name)]
            hint = f" (it has {other[0]}: the same number written another way)" if other else ""
            raise Refused(f"{path} line {parts['changes'][1]}: the repository has no requirement {name}{hint}")
        if name in changes:
            raise Refused(f"{path} line {parts['changes'][1]}: {name} is there twice")
        changes.append(name)
    if not WORDS_RE.match(parts["old_text"][0]) or not parts["old_text"][0].isprintable():
        raise Refused(f"{path} line {parts['old_text'][1]}: old_text is not a list of words in double quotes, like [\"6 guests\"]")
    old_text = []
    for words in re.findall(r'"([^"\\]*)"', parts["old_text"][0]):
        if not words.strip() or words != words.strip() or len(words) > MAX_WORDS:
            raise Refused(f"{path} line {parts['old_text'][1]}: old words are empty, begin or end with a space, or are longer than {MAX_WORDS} characters")
        if " ".join(words.split()).casefold() in [" ".join(known.split()).casefold() for known in old_text]:
            raise Refused(f"{path} line {parts['old_text'][1]}: the same old words are there twice")
        old_text.append(words)
    change = Change(path, wanted, title, changes, old_text)
    change.lines = holder.lines
    change.where = {key: number for key, (_, number) in parts.items()}
    return change


# ---------------------------------------------------------------- reach

def reach(repo, change):
    """{requirement: (steps, [(nearer requirement, line of the mark that names it)])}, by shortest distance."""
    reached = {name: (0, []) for name in change.changes}
    edge = list(change.changes)
    steps = 0
    while edge:
        steps += 1
        found = {}
        for file in repo.requirements.values():
            if file.requirement in reached:
                continue
            through = [(name, line) for name, line in file.marks if name in edge]
            if through:
                found[file.requirement] = (steps, through)
        reached.update(found)
        edge = list(found)
    return reached


def steps_words(steps, through):
    if steps == 0:
        return "named by the change"
    return f"{steps} step{'' if steps == 1 else 's'} away, through " + " and ".join(name for name, _ in through)


def reach_lines(repo, change):
    reached = reach(repo, change)
    lines = [
        f"Change {change.id}, read from {in_code(change.path)}: {in_code(change.title)}",
        "It is about: " + ", ".join(change.changes),
        "Old words it gives: " + (", ".join(in_code(words) for words in change.old_text) or "none"),
        "",
        f"Requirements reached by following @depends-on: {len(reached)} of {len(repo.requirements)}",
    ]
    for name in sorted(reached, key=lambda name: (reached[name][0], number_of(name)[1])):
        steps, through = reached[name]
        file = repo.requirements[name]
        lines.append(f"  {name}  {steps_words(steps, through)}  {in_code(file.path)}")
        for nearer, line in through:
            lines.append(f"      line {line}: {in_code(file.lines[line - 1].strip())}")
    missed = in_order([name for name in repo.requirements if name not in reached])
    lines += ["", f"Requirements not reached: {len(missed)}" + (": " + ", ".join(missed) if missed else "")]
    lines += ["", "Reached means that a chain of marks leads there. It does not mean the requirement has to change."]
    return lines


# ---------------------------------------------------------------- the old words

def pattern_for(words):
    middle = r"[ \t]+".join(re.escape(part) for part in words.split())
    return re.compile(r"(?<!\w)" + middle + r"(?!\w)", re.IGNORECASE)


def find_words(repo, change):
    """{path: [(line number, [the old words found on that line])]} for the files of the five areas that hold any."""
    patterns = [(words, pattern_for(words)) for words in change.old_text]
    hits = {}
    for file in repo.files:
        if file.lines is None:
            continue
        for number, line in enumerate(file.lines, start=1):
            found = [words for words, pattern in patterns if pattern.search(line)]
            if found:
                hits.setdefault(file.path, []).append((number, found))
    return hits


def find_name(repo, change):
    """{path: [line numbers]}: the lines that hold the change's own name in plain words. A line whose mark
    names the change is a link, not plain words, and is left out."""
    pattern = pattern_for(change.id)
    hits = {}
    for file in repo.files:
        if file.lines is None:
            continue
        marked = [line for name, line in file.marks if name == change.id]
        found = [number for number, line in enumerate(file.lines, start=1) if pattern.search(line) and number not in marked]
        if found:
            hits[file.path] = found
    return hits


def words_lines(repo, change):
    hits = find_words(repo, change)
    searched = [file for file in repo.files if file.lines is not None]
    lines = [
        f"Change {change.id}. Old words searched for: " + (", ".join(in_code(words) for words in change.old_text) or "none"),
        f"Searched {len(searched)} files of the five areas, line by line. Files that hold the old words: {len(hits)}",
    ]
    if not change.old_text:
        return [f"Change {change.id} gives no old words. Nothing was searched for.",
                "That is not \"the words were not found\": no word search was made."]
    for file in searched:
        for number, found in hits.get(file.path, []):
            lines.append(f"  {in_code(file.path)} line {number}, {' and '.join(in_code(words) for words in found)}:")
            lines.append(f"      {in_code(file.lines[number - 1].strip())}")
    unread = [file.path for file in repo.files if file.lines is None]
    lines += ["", f"Files that hold none of the old words: {len(searched) - len(hits)}"]
    lines += [f"  {in_code(file.path)}" for file in searched if file.path not in hits]
    lines += ["", f"Files not searched because they could not be read: {len(unread)}"]
    lines += [f"  {in_code(path)}" for path in unread]
    lines += ["", "Found means the words are in the file. It does not mean the file is linked to the change.",
              "Not found means these exact words are not there. The same thing may be said in other words."]
    return lines


# ---------------------------------------------------------------- sorting

PILES = [
    ("identifier", "AFFECTED, FOUND BY IDENTIFIER"),
    ("words", "AFFECTED, FOUND BY THE OLD WORDS ONLY"),
    ("clear", "CHECKED AND NOT AFFECTED"),
    ("untraced", "COULD NOT BE TRACED"),
]


class Item:
    def __init__(self, file):
        self.file = file
        self.pile = None
        self.steps = None       # for the pile "identifier": the distance of the nearest requirement
        self.how = ""           # one sentence: why the file is in its pile
        self.evidence = []      # [(what it shows, path, line number, the line)]


class Sorted:
    def __init__(self):
        self.reached = {}
        self.items = []
        self.dead = []          # [(path, line number, the line, the identifier that does not exist)]
        self.release = []       # the release files whose @includes names the change
        self.release_plain = []  # the release files that hold the change's name in plain words only
        self.coverage = {}      # {requirement: {folder: [paths]}}


def steps_short(steps):
    return "direct" if steps == 0 else f"{steps} step{'' if steps == 1 else 's'} away"


def sort_files(repo, change):
    out = Sorted()
    out.reached = reach(repo, change)
    hits = find_words(repo, change)
    known_changes = {CHANGE_FILE_RE.match(path.split("/")[-1]).group(1) for path in repo.changes
                     if CHANGE_FILE_RE.match(path.split("/")[-1])}
    by_name = find_name(repo, change)
    no_words = (f", and none of the old words, nor the name {change.id}, is on any of its lines" if change.old_text
                else f"; the change gives no old words, so only its name {change.id} was searched for, and that is "
                     "on none of its lines")
    for file in repo.files:
        item = Item(file)
        out.items.append(item)
        if file.lines is None and file.requirement in out.reached:
            # A file that was not read carries no mark, so it can only be reached by being named by the change.
            line = change.where["changes"]
            item.pile, item.steps = "identifier", 0
            item.how = (f"{file.requirement}, named by the change. ITS FILE WAS NOT READ ({file.problems[-1][1]}): "
                        "what it says, and what it leans on, is not known")
            item.evidence.append(("the change names it", change.path, line, change.lines[line - 1].strip()))
            continue
        if file.lines is None:
            item.pile, item.how = "untraced", "it was not read: " + file.problems[-1][1]
            continue
        mark = "@" + MARK_OF[file.area]
        unknown = [(name, line) for name, line in file.marks
                   if name not in repo.requirements and name not in known_changes]
        out.dead += [(file.path, line, file.lines[line - 1].strip(), name) for name, line in unknown]
        links = [(name, line, out.reached[name][0]) for name, line in file.marks if name in out.reached]
        links += [(name, line, 0) for name, line in file.marks if name == change.id]
        words = [(f"it holds the old words {' and '.join(in_code(w) for w in found)}", file.path, line,
                  file.lines[line - 1].strip()) for line, found in hits.get(file.path, [])]
        words += [(f"it names {change.id} in plain words, not in a mark", file.path, line, file.lines[line - 1].strip())
                  for line in by_name.get(file.path, [])]
        words.sort(key=lambda piece: piece[2])
        trouble = ""
        if file.problems:
            line, problem = file.problems[0]
            more = f", and {len(file.problems) - 1} more" if len(file.problems) > 1 else ""
            trouble = f". PROBLEM in this file (line {line}): {problem}{more}"
        if file.requirement in out.reached:
            item.pile = "identifier"
            item.steps, through = out.reached[file.requirement]
            item.how = f"{file.requirement}, {steps_words(item.steps, through)}{trouble}"
            if item.steps == 0:
                line = change.where["changes"]
                item.evidence.append(("the change names it", change.path, line, change.lines[line - 1].strip()))
            for nearer, line in through:
                item.evidence.append((f"its @depends-on names {nearer}", file.path, line, file.lines[line - 1].strip()))
            item.evidence += words
        elif links and file.area != "requirements":
            item.pile = "identifier"
            item.steps = min(steps for _, _, steps in links)
            item.how = steps_short(item.steps) + trouble
            for name, line, steps in links:
                far = "" if steps == 0 else f", which is {steps_short(steps)} from the change"
                item.evidence.append((f"its {mark} names {name}{far}", file.path, line, file.lines[line - 1].strip()))
            item.evidence += words
        elif words:
            item.pile = "words"
            others = in_order([name for name, _ in file.marks])
            item.how = ("it has no mark" if not others else f"its {mark} names only " + ", ".join(others)
                        + ", which the change does not reach") + trouble
            item.evidence = words
        elif file.area == "requirements" and not file.requirement:
            item.pile, item.how = "untraced", "its name is not an identifier, so no mark can point to it"
        elif file.problems:
            line, problem = file.problems[0]
            item.pile, item.how = "untraced", f"a mark in it could not be used (line {line}: {problem})"
        elif unknown:
            item.pile = "untraced"
            item.how = f"its {mark} names {unknown[0][0]} (line {unknown[0][1]}), which the repository does not have"
        elif file.requirement:
            item.pile = "clear"
            item.how = f"no chain of @depends-on leads from the change to {file.requirement}{no_words}"
        elif not file.marks:
            item.pile = "untraced"
            item.how = f"it has no {mark} mark" + (f", and none of the old words nor the name {change.id}"
                                                   if change.old_text else
                                                   f", the change gives no old words, and the name {change.id} is not in it")
        else:
            item.pile = "clear"
            named = ", ".join(f"{name} (line {line})" for name, line in file.marks)
            item.how = f"its {mark} names {named}, which the change does not reach{no_words}"
    out.release = [file.path for file in repo.files
                   if file.area == "release" and change.id in [name for name, _ in file.marks]]
    out.release_plain = [file.path for file in repo.files if file.area == "release" and file.path in by_name
                         and file.path not in out.release]
    for name in out.reached:
        out.coverage[name] = {folder: [file.path for file in repo.files if file.area == folder
                                       and name in [marked for marked, _ in file.marks]]
                              for folder in FOLDERS[1:]}
    return out


def reached_in_order(reached):
    return sorted(reached, key=lambda name: (reached[name][0], number_of(name)[1]))


def searched_words(change):
    if change.old_text:
        return f"and every line was searched for the old words and for the name {change.id}"
    return (f"and NO LINE WAS SEARCHED FOR OLD WORDS: the change gives none. Every line was searched for the name "
            f"{change.id}")


WEAK = ("The change gives no old words, so the search for old words did not run. Marks were followed, and the "
        "change's own name was looked for, and that is all: a file with no mark is very unlikely to be found. Read "
        "\"not affected\" below as \"no mark leads there\", and no more.")


def release_words(change, out, code):
    name = "`release/`" if code else "release/"
    mark = "`@includes`" if code else "@includes"
    if out.release:
        return [f"{change.id} is named, in an {mark} mark, by: " + ", ".join(in_code(path) for path in out.release)]
    lines = [f"No file in {name} carries an {mark} mark that names {change.id}."]
    if out.release_plain:
        lines.append(f"In plain words, not in a mark, {change.id} is named in: "
                     + ", ".join(in_code(path) for path in out.release_plain) + ". That is text, not a link.")
    lines.append(f"A release file that names a reached requirement is listed {'in section 5' if code else 'above'}. "
                 "Whether it covers THIS change the tool cannot tell.")
    return lines


def outside_words(repo):
    count = len(repo.outside)
    return (f"{count} file{'' if count == 1 else 's'}, the proposed changes in changes/, and any name there that "
            "begins with a dot")


def trace_lines(repo, change):
    out = sort_files(repo, change)
    lines = [
        f"Change {change.id}: {in_code(change.title)}",
        f"Read {len(repo.files)} files in the five areas. Fingerprint of what was read: {repo.fingerprint()}",
        "Reached requirements: " + ", ".join(f"{name} ({steps_short(out.reached[name][0])})"
                                             for name in reached_in_order(out.reached)),
        f"Outside the five areas, and so not read or searched: {outside_words(repo)}. `marks` lists them.",
    ]
    if not change.old_text:
        lines += ["", "A WEAKER SEARCH THAN USUAL. " + WEAK]
    lines += [
        "",
        "AREA BY AREA  (by identifier / by old words only / checked, not affected / could not be traced)",
    ]
    for folder in FOLDERS:
        here = [item for item in out.items if item.file.area == folder]
        counts = " / ".join(str(sum(1 for item in here if item.pile == pile)) for pile, _ in PILES)
        if here:
            lines.append(f"  {TITLE[folder]}: {len(here)} file{'' if len(here) == 1 else 's'}: {counts}")
        else:
            lines.append(f"  {TITLE[folder]}: NO FILES in {folder}/. Nothing could be checked there: that is not 'no impact'.")
    lines.append("  How each area was checked: every file's mark was followed, " + searched_words(change) + ".")
    for pile, title in PILES:
        here = [item for item in out.items if item.pile == pile]
        lines += ["", f"{title}: {len(here)}"]
        for item in here:
            lines.append(f"  {in_code(item.file.path)}  {item.how}")
            for what, path, number, _ in item.evidence:
                lines.append(f"      {what}: {in_code(path)} line {number}")
    lines += ["", f"MARKS THAT NAME SOMETHING THE REPOSITORY DOES NOT HAVE: {len(out.dead)}"]
    for path, number, _, name in out.dead:
        lines.append(f"  {name}: {in_code(path)} line {number}")
    lines += ["", "THE CHANGE IN RELEASE"]
    lines += ["  " + line for line in release_words(change, out, False)]
    lines += ["", "WHAT IS MARKED FOR EACH REACHED REQUIREMENT"]
    for name in reached_in_order(out.reached):
        cells = [f"{TITLE[folder].lower()}: " + (", ".join(in_code(path) for path in out.coverage[name][folder]) or "NOTHING MARKED")
                 for folder in FOLDERS[1:]]
        lines.append(f"  {name} ({steps_short(out.reached[name][0])})")
        lines += [f"      {cell}" for cell in cells]
    lines += ["", "Affected means: look here. Whether a file really has to change, a person decides."]
    return lines


# ---------------------------------------------------------------- the report

FIRST_LINE = "<!-- Written by impact.py. Do not edit by hand: run the tool again. -->"
OUT_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}\.md\Z")
PILE_HEAD = {
    "identifier": "Affected, found by identifier",
    "words": "Affected, found by the old words only",
    "clear": "Checked and not affected",
    "untraced": "Could not be traced",
}


def cell(text):
    return text.replace("|", "\\|")


def report_lines(repo, change):
    out = sort_files(repo, change)
    lines = [
        FIRST_LINE,
        f"# Impact report: {change.id}",
        "",
        f"The proposed change, read from {in_code(change.path)}: {in_code(change.title)}",
        "",
        "- It is about: " + ", ".join(change.changes),
        "- Old words it gives: " + (", ".join(in_code(words) for words in change.old_text) or "none"),
        f"- Read: {len(repo.files)} files in the five areas. Fingerprint of what was read: `{repo.fingerprint()}`",
        f"- Outside the five areas, and so not read or searched: {outside_words(repo)}. The command `marks` lists them.",
        "",
        "**Affected means \"look here\".** Whether a file really has to change, a person decides. The tool follows",
        "marks and searches for words. It does not understand what a file says.",
    ]
    if not change.old_text:
        lines += ["", "**A weaker search than usual.** " + WEAK]
    lines += [
        "",
        "## Summary",
        "",
        "| Area | Files | Affected, by identifier | Affected, by old words only | Checked, not affected | Could not be traced |",
        "|---|---|---|---|---|---|",
    ]
    for folder in FOLDERS:
        here = [item for item in out.items if item.file.area == folder]
        counts = " | ".join(str(sum(1 for item in here if item.pile == pile)) for pile, _ in PILES)
        lines.append(f"| {TITLE[folder]} | {len(here)} | {counts} |")
    lines += ["", "Requirements the change reaches, by following `@depends-on`:", "",
              "| Requirement | Distance | Through |", "|---|---|---|"]
    for name in reached_in_order(out.reached):
        steps, through = out.reached[name]
        lines.append(f"| {name} | {'named by the change' if steps == 0 else steps_short(steps)} | "
                     f"{', '.join(nearer for nearer, _ in through) or '-'} |")
    for number, folder in enumerate(FOLDERS, start=1):
        here = [item for item in out.items if item.file.area == folder]
        lines += ["", f"## {number}. {TITLE[folder]} (`{folder}/`)", ""]
        if not here:
            lines.append(f"There are no files in `{folder}/`. Nothing could be checked there. That is not \"no impact\".")
            continue
        read = sum(1 for item in here if item.file.lines is not None)
        lines.append(f"How this area was checked: {read} of {len(here)} file{'' if len(here) == 1 else 's'} read. In each, the mark "
                     f"`@{MARK_OF[folder]}` was followed, {searched_words(change)}.")
        affected = sum(1 for item in here if item.pile in ("identifier", "words"))
        untraced = sum(1 for item in here if item.pile == "untraced")
        if not affected:
            lines += ["", "**No impact was found in this area** " + ("by either way of looking." if change.old_text else
                                                                     "by following marks or by the change's name. "
                                                                     "The search for old words did not run.")
                      + (f" {untraced} file{'' if untraced == 1 else 's'} could not be traced, so for "
                         f"{'it' if untraced == 1 else 'them'} \"no impact\" is not known." if untraced else "")]
        for pile, _ in PILES:
            mine = [item for item in here if item.pile == pile]
            lines += ["", f"### {PILE_HEAD[pile]}: {len(mine)}", ""]
            if not mine:
                lines.append("None.")
            for item in mine:
                lines.append(f"- {in_code(item.file.path)}: {item.how}")
                for what, path, line, text in item.evidence:
                    lines.append(f"  - {what}: {in_code(path)} line {line}: {in_code(text)}")
    lines += ["", "## 6. Marks that name something the repository does not have", ""]
    if not out.dead:
        lines.append("None.")
    for path, line, text, name in out.dead:
        lines.append(f"- {name}: {in_code(path)} line {line}: {in_code(text)}")
    if out.dead:
        lines += ["", "Such a mark leads nowhere. It may be a slip for a requirement that IS reached. A person has to look."]
    lines += ["", "## 7. The change in release", ""]
    lines.append(" ".join(release_words(change, out, True)))
    lines += ["", "## 8. What is marked for each reached requirement", "",
              "| Requirement | Distance | Code | Tests | Documentation | Release |", "|---|---|---|---|---|---|"]
    for name in reached_in_order(out.reached):
        cells = [cell(", ".join(in_code(path) for path in out.coverage[name][folder])) or "nothing marked"
                 for folder in FOLDERS[1:]]
        lines.append(f"| {name} | {steps_short(out.reached[name][0])} | " + " | ".join(cells) + " |")
    lines += ["", "\"Nothing marked\" means no file of that area carries a mark with that requirement. It does not mean "
              "that nothing there concerns it.",
              "", "## 9. What this report cannot tell", "",
              "- Whether a mark is true. A file marked with the wrong requirement is followed to the wrong place.",
              "- Whether a reached requirement, or a file marked with it, really has to change.",
              "- Whether two requirements contradict each other. The tool shows that one leans on another, and no more.",
              "- The old limit said in other words. Only the old words the change gives are searched for, and only "
              "on one line.",
              "- Anything about a file under \"could not be traced\".",
              "- How much work any of this is. The numbers count files. They are not an estimate.",
              "- Whether the code works. Nothing is run.",
              "", "## To make this report again", "", "```",
              f"python3 -B impact.py trace --repo REPO --change {change.id} --out REPORT.md", "```", "",
              "REPO is the folder of the repository. The same files give this page again, byte for byte."]
    return lines


def write_report(repo, change, out):
    folder, name = os.path.split(out)
    folder = folder or "."
    if not OUT_NAME_RE.match(name):
        raise Refused("--out is not a plain file name ending in .md")
    if not os.path.isdir(folder):
        raise Refused("the folder of --out is not there")
    here = os.path.realpath(folder)
    while True:
        if os.path.samefile(here, repo.top):
            raise Refused("--out is inside the repository, and the trace must not change the repository")
        parent = os.path.dirname(here)
        if parent == here:
            break
        here = parent
    if os.path.islink(out):
        raise Refused("--out is a link")
    if os.path.lexists(out):
        if not os.path.isfile(out):
            raise Refused("--out is there and is not a plain file")
        with open(out, "rb") as stream:
            first = stream.readline()
        if first.rstrip(b"\r\n") != FIRST_LINE.encode("utf-8"):
            raise Refused("--out is a file the tool did not write: its first line is not the tool's mark")
    data = ("\n".join(report_lines(repo, change)) + "\n").encode("utf-8")
    working = out + ".impact-tmp"
    try:
        with open(working, "xb") as stream:
            stream.write(data)
    except FileExistsError:
        raise Refused(f"{name}.impact-tmp is in the way beside --out: look at it, and delete it yourself") from None
    os.replace(working, out)
    return f"Wrote the report: {name}, {len(data)} bytes, sha256 {hashlib.sha256(data).hexdigest()}"


# ---------------------------------------------------------------- the trace back

def back_lines(repo, start):
    files = {file.path: file for file in repo.files}
    if start not in files:
        raise Refused("--from is not a file of the five areas, written as the tool lists it, like tests/test_seating.py")
    file = files[start]
    if file.lines is None:
        raise Refused("--from was not read: " + file.problems[-1][1])
    lines = [f"Back from {in_code(file.path)}  ({TITLE[file.area]})"]
    shown = set()
    count = {"requirements": 0, "stops": 0, "unread": 0}

    waiting = []                # [(depth, the names still to show at that depth)]: a list, so that a long chain
                                # of requirements is walked step by step and cannot run out of room

    def open_file(current, depth):
        pad = "    " * depth
        mark = "@" + MARK_OF[current.area]
        for line, problem in current.problems:
            lines.append(f"{pad}PROBLEM{f' at line {line}' if line else ''}: {problem}")
        if not current.marks:
            lines.append(f"{pad}no {mark} mark: nothing more to follow. The trace ends here.")
            return
        for number in sorted({number for _, number in current.marks}):
            lines.append(f"{pad}line {number}: {in_code(current.lines[number - 1].strip())}")
        waiting.append((depth, iter([name for name, _ in current.marks])))

    if file.requirement:
        shown.add(file.requirement)
    open_file(file, 1)
    while waiting:
        depth, names = waiting[-1]
        name = next(names, None)
        if name is None:
            waiting.pop()
            continue
        pad = "    " * depth
        if name not in repo.requirements:
            what = "a change, not a requirement" if name.startswith("CHG-") else "THE REPOSITORY HAS NO SUCH REQUIREMENT"
            lines.append(f"{pad}{name}  {what}. The trace stops here.")
            count["stops"] += 0 if name.startswith("CHG-") else 1
        elif name in shown:
            lines.append(f"{pad}{name}  (shown above)")
        else:
            shown.add(name)
            count["requirements"] += 1
            found = repo.requirements[name]
            if found.lines is None:
                count["unread"] += 1
                lines.append(f"{pad}{name}  {in_code(found.path)}  COULD NOT BE READ: {found.problems[-1][1]}. "
                             "What it leans on is not known. The trace stops here.")
            else:
                lines.append(f"{pad}{name}  {in_code(found.path)}  {in_code(found.lines[0].strip())}")
                open_file(found, depth + 1)
    lines += ["", f"Requirements found going back: {count['requirements']}. Names that lead nowhere: {count['stops']}."
              + (f" Requirements whose file could not be read: {count['unread']}." if count["unread"] else "")]
    lines.append("A step shown here is a mark in a file. Whether the mark is true, the tool cannot tell.")
    return lines


# ---------------------------------------------------------------- the command: marks

def marks_lines(repo):
    lines = [f"Read {len(repo.files)} files in the five areas. Fingerprint of what was read: {repo.fingerprint()}"]
    for folder in FOLDERS:
        here = [file for file in repo.files if file.area == folder]
        lines += ["", f"{TITLE[folder]} ({folder}/, mark @{MARK_OF[folder]}): {len(here)} file{'' if len(here) == 1 else 's'}"]
        for file in here:
            if file.lines is None:
                what = "NOT READ"
            elif file.marks:
                what = f"@{MARK_OF[folder]} " + ", ".join(f"{identifier} (line {line})" for identifier, line in file.marks)
            else:
                what = "no mark"
            name = f"{file.requirement}  " if file.requirement else ""
            lines.append(f"  {in_code(file.path)}  {name}{what}")
            for line, problem in file.problems:
                lines.append(f"      PROBLEM{f' at line {line}' if line else ''}: {problem}")
    lines += ["", f"Proposed changes (changes/): {len(repo.changes)}"]
    lines += [f"  {in_code(path)}" for path in repo.changes]
    lines += ["", f"Outside the five areas, listed and not read: {len(repo.outside)}"]
    lines += [f"  {in_code(path)}" for path in repo.outside]
    lines += ["", f"Names that begin with a dot, outside the five areas, passed over: {repo.dotted}"]
    return lines


# ---------------------------------------------------------------- the commands

class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Refused(message)


def run(argv):
    parser = Parser(prog="impact.py", allow_abbrev=False, add_help=False)
    commands = parser.add_subparsers(dest="command", required=True, parser_class=Parser)
    marks = commands.add_parser("marks", allow_abbrev=False, add_help=False)
    marks.add_argument("--repo", required=True)
    reach_command = commands.add_parser("reach", allow_abbrev=False, add_help=False)
    reach_command.add_argument("--repo", required=True)
    reach_command.add_argument("--change", required=True)
    words_command = commands.add_parser("words", allow_abbrev=False, add_help=False)
    words_command.add_argument("--repo", required=True)
    words_command.add_argument("--change", required=True)
    trace_command = commands.add_parser("trace", allow_abbrev=False, add_help=False)
    trace_command.add_argument("--repo", required=True)
    trace_command.add_argument("--change", required=True)
    trace_command.add_argument("--out")
    back_command = commands.add_parser("back", allow_abbrev=False, add_help=False)
    back_command.add_argument("--repo", required=True)
    back_command.add_argument("--from", dest="start", required=True)
    args = parser.parse_args(argv)
    try:
        repo = Repository(args.repo)
    except OSError as error:
        raise Refused(f"the repository cannot be read ({error.strerror})") from None
    if args.command == "marks":
        return marks_lines(repo)
    if args.command == "back":
        return back_lines(repo, args.start)
    try:
        change = read_change(repo, args.change)
    except OSError as error:
        raise Refused(f"the change cannot be read ({error.strerror})") from None
    if args.command == "trace":
        lines = trace_lines(repo, change)
        if args.out is not None:
            try:
                lines += ["", write_report(repo, change, args.out)]
            except OSError as error:
                raise Refused(f"the report cannot be written ({error.strerror})") from None
        return lines
    if args.command == "words":
        return words_lines(repo, change)
    return reach_lines(repo, change)


def main(argv=None):
    try:
        lines = run(sys.argv[1:] if argv is None else argv)
    except Refused as error:
        return last_words(f"REFUSED: {plain(str(error))}. Nothing was written.", 1)
    except Exception as error:      # a fault in the tool: still one line, and still no Python error on the screen
        return last_words(f"REFUSED: the tool stopped on something it did not foresee ({type(error).__name__}). "
                          "That is a fault in the tool. The repository was not written to.", 1)
    return last_words("\n".join(lines), 0)


def last_words(text, code):
    """Print, and if whoever was reading has stopped reading (a closed pipe), end quietly with exit code 1."""
    try:
        say(text)
        if sys.stdout is not None:
            sys.stdout.flush()
    except BrokenPipeError:
        try:
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        except (OSError, ValueError, AttributeError):
            pass
        return 1
    return code


if __name__ == "__main__":
    sys.exit(main())
