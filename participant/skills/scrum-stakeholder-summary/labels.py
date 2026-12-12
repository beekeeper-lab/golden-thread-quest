"""Check a stakeholder summary that a person wrote and labeled. This tool writes nothing.

Part 1: read sources.md strictly, so every source line has a name a fact can cite, once.
"""
import os
import re
import stat
import sys

MAX_WORDS = 200  # the longest a source line, a heading or a line of plain words may be


class Refused(Exception):
    """The files cannot be checked as they stand. The message never holds the refused line."""


ALLOWED = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ,'-():;/%.!?")
SOURCE_LINE = re.compile(r"^- ([A-Z]{1,3}-[0-9]{1,3}): (.*)$")
LIST_LIKE = re.compile(r"^(-|[*+] |[0-9]+[.)] )")
NAME_LIKE = re.compile(r"^[A-Za-z]{1,10}-?[0-9]+ ?:")


def is_plain(text, most=MAX_WORDS):
    return (bool(text) and len(text) <= most and text == text.strip()
            and all(c in ALLOWED for c in text) and "''" not in text)


def says_something(text, most=MAX_WORDS):
    return is_plain(text, most) and bool(re.search(r"[A-Za-z]{2}", text))


def has_address(text):
    return "://" in text or bool(re.search(r"(?i)(?<![A-Za-z0-9])www\.", text))


def hidden(line):
    return "<!--" in line or "-->" in line or line.lstrip().startswith(("```", "~~~"))


def empty(line):
    return line.strip(" ") == ""


def words_only(line):
    """Plain words at the left edge: no list, no name such as 'H-3:', no address. Bold pairs may stand."""
    if line.count("**") % 2 == 0:
        line = line.replace("**", "")
    return says_something(line) and not LIST_LIKE.match(line) and not NAME_LIKE.match(line) and not has_address(line)


def read_sources(text):
    """The source lines of sources.md: their names in order, their words, and the report each stands in."""
    order, lines, report, reports, now = [], {}, {}, [], None
    for number, line in enumerate(text.split("\n"), 1):
        if hidden(line):
            raise Refused("sources.md holds a comment or a code fence at line %d" % number)
        if empty(line):
            continue
        if line.startswith("#"):
            if number == 1 and line.startswith("# ") and words_only(line[2:]):
                continue
            heading = line[3:]
            if not (line.startswith("## ") and words_only(heading)):
                raise Refused("sources.md has a heading that is not a report heading, at line %d" % number)
            if heading in reports:
                raise Refused("sources.md has a report heading twice, at line %d" % number)
            reports.append(heading)
            now = heading
            continue
        if LIST_LIKE.match(line):
            found = SOURCE_LINE.match(line)
            if not found or not re.search(r"[A-Za-z]{2}", found.group(2)):
                raise Refused("sources.md has a line that is not a source line such as '- H-3: words', at line %d" % number)
            name, words = found.groups()
            if has_address(words):
                raise Refused("sources.md: the source line %s holds a web address, at line %d" % (name, number))
            if not is_plain(words):
                raise Refused("sources.md: the source line %s is not plain words, at line %d" % (name, number))
            if now is None:
                raise Refused("sources.md has a source line before any report heading, at line %d" % number)
            if name in lines:
                raise Refused("sources.md has the source line %s twice, at line %d" % (name, number))
            order.append(name)
            lines[name] = words
            report[name] = now
            continue
        if not words_only(line):
            raise Refused("sources.md has a line that is not plain words, at line %d" % number)
    if not order:
        raise Refused("sources.md has no source line")
    return {"order": order, "lines": lines, "report": report, "reports": reports}


# Part 2: read summary.md strictly, so no line can pass as something it is not.

MAX_LINE = 300  # the longest line a summary may hold
SECTIONS = {"Decisions requested": "Decision request", "Facts": "Fact", "Risks": "Risk", "Forecasts": "Forecast"}
MADE_UP = "**Made-up data, written by a person. Every statement below carries its label.**"
STATEMENT = re.compile(r"^- (Fact|Risk|Forecast|Decision request): (\S.*)$")
DETAIL = re.compile(r"^  ([A-Z][a-z]+(?: [a-z]+)?): (\S.*)$")
IN_A_LINE = ALLOWED | set("[]#*")
IN_WORDS = ALLOWED | set("[]")
ORDER_WRONG = "the section headings are not exactly %s, in that order" % ", ".join(SECTIONS)


def read_summary(text):
    """The labeled statements of summary.md with their detail lines, and the problems found while reading."""
    statements, problems, headings, section, last, started = [], [], [], None, None, False
    for number, line in enumerate(text.split("\n"), 1):
        if hidden(line):
            raise Refused("summary.md holds a comment or a code fence at line %d" % number)
        if empty(line):
            last = None
            continue
        if len(line) > MAX_LINE or line != line.rstrip() or "''" in line or not all(c in IN_A_LINE for c in line):
            raise Refused("summary.md has a line that is not plain, at line %d" % number)
        if has_address(line):
            raise Refused("summary.md holds a web address at line %d" % number)
        if line.startswith("#"):
            last = None
            if number == 1 and line.startswith("# ") and says_something(line[2:]):
                continue
            started = True
            if line[:3] == "## " and line[3:] in SECTIONS:
                section = line[3:]
                headings.append(section)
            else:
                section = None
                problems.append("line %d: a heading that is not one of the four sections" % number)
            continue
        if line == MADE_UP and not started:
            last = None
            continue
        found = STATEMENT.match(line) or DETAIL.match(line)
        if found and not all(c in IN_WORDS for c in line):
            raise Refused("summary.md has a line that is not plain, at line %d" % number)
        if found and line.startswith("  "):
            if last is None:
                problems.append("line %d: a detail line with no statement above it" % number)
            else:
                last["details"].append((found.group(1), found.group(2), number))
            continue
        if not found or not re.search(r"[A-Za-z]{2}", found.group(2)):
            last = None
            problems.append("line %d: a statement with no label" % number)
            continue
        kind, words = found.groups()
        last = {"kind": kind, "words": words, "line": number, "details": []}
        statements.append(last)
        if section is None:
            problems.append("line %d: a statement under none of the four section headings" % number)
        elif SECTIONS[section] != kind:
            problems.append("line %d: a statement labeled %s stands under '%s'" % (number, kind, section))
    if headings != list(SECTIONS):
        problems.append(ORDER_WRONG)
    if not statements:
        problems.append("the summary holds no statement")
    return statements, problems


# Part 3: each statement does the duty of its label.

NAME = r"[A-Z]{1,3}-[0-9]{1,3}"
CITED_AT_END = re.compile(r"^(.*?)((?: \[%s\])+)$" % NAME)
READABLE = re.compile(r"^[0-9]+(?:\.[0-9]+)?$")
MAX_DIGITS = 12
DETAILS = {"Fact": (), "Risk": ("Trigger", "Effect"), "Forecast": ("Assumes", "Range"), "Decision request": ("Options", "Needed by")}
MISSING = {"Trigger": "a risk states no trigger", "Effect": "a risk states no effect",
           "Assumes": "a forecast states no assumptions", "Range": "a forecast states no range",
           "Options": "a decision request names no options", "Needed by": "a decision request names no deadline"}
PROMISES = [(word, re.compile(r"(?i)(?<![A-Za-z])%s(?![A-Za-z])" % shape)) for word, shape in (
    ("will", "will"), ("guarantee", "guarantee(?:s|d|ing)?"), ("commit", "commit(?:s|ted|ting|ments?)?"), ("promise", "promise[sd]?"),
    ("definitely", "definitely"), ("certainly", "certainly"), ("on track", "on[ -]+track"))]
MONTHS = {"January": 31, "February": 29, "March": 31, "April": 30, "May": 31, "June": 30, "July": 31, "August": 31,
          "September": 30, "October": 31, "November": 30, "December": 31}
NUMBER_RANGE = re.compile(r"^([0-9]{1,6}) to ([0-9]{1,6})(?: [a-z]+){0,6}\.?$")
DATE_RANGE = re.compile(r"^([0-9]{1,2}) (%s) to ([0-9]{1,2}) (%s)\.?$" % ("|".join(MONTHS), "|".join(MONTHS)))
DEADLINE = re.compile(r"^([0-9]{1,2}) (%s)(?: ([0-9]{4}))?\.?$" % "|".join(MONTHS))


def has_letters(text):
    return bool(re.search(r"[A-Za-z]{2}", text))


def numbers_in(text):
    """The numbers that stand alone in the text, and whether any digit is glued to something else."""
    found, glued = [], False
    for word in text.split(" "):
        if re.search("[0-9]", word):
            word = word.lstrip("(").rstrip(".,:;?!)")
            if READABLE.match(word):
                found.append(word)
            else:
                glued = True
    return found, glued


def check_fact(statement, sources, told):
    """A fact cites source lines at its end, and each of its numbers stands in a line it cites."""
    line, problems = statement["line"], []
    found = CITED_AT_END.match(statement["words"])
    words = found.group(1) if found else statement["words"]
    if "[" in words or "]" in words:
        return ["line %d: a fact holds square brackets that are not sources at its end" % line]
    if not found:
        return ["line %d: a fact cites no source" % line]
    if not has_letters(words):
        return ["line %d: a fact says nothing before its sources" % line]
    cites, known = [], []
    for name in re.findall(NAME, found.group(2)):
        if name in cites:
            problems.append("line %d: a fact cites [%s] twice" % (line, name))
            continue
        cites.append(name)
        if name in sources["lines"]:
            known.append(name)
        else:
            problems.append("line %d: a fact cites [%s], which is not a source line" % (line, name))
    there = set()
    for name in known:
        found, glued = numbers_in(sources["lines"][name])
        there.update(found)
        if glued:
            problems.append("line %d: the source line [%s] holds a number in a shape this check cannot read" % (line, name))
    found, glued = numbers_in(words)
    if glued:
        problems.append("line %d: a number in a fact is in a shape this check cannot read" % line)
    numbers = []
    for number in found:
        if number in numbers:
            continue
        numbers.append(number)
        if len(number) > MAX_DIGITS:
            problems.append("line %d: a number in a fact is longer than %d digits" % (line, MAX_DIGITS))
        elif number not in there:
            problems.append("line %d: the number %s in a fact is not in the lines it cites" % (line, number))
    told["facts"].append({"line": line, "cites": cites, "numbers": numbers})
    told["cited"].update(known)
    return problems


def promise_words(text, line):
    return ["line %d: a forecast uses the promise word '%s'" % (line, word) for word, shape in PROMISES if shape.search(text)]


def check_range(value, line):
    """A range is two whole numbers with an optional unit, or two dates. Its ends are compared as values."""
    found = NUMBER_RANGE.match(value)
    if found:
        ends = [int(found.group(1)), int(found.group(2))]
    else:
        found = DATE_RANGE.match(value)
        ends = [(int(found.group(1)), found.group(2)), (int(found.group(3)), found.group(4))] if found else []
        if not ends or not all(1 <= day <= MONTHS[month] for day, month in ends):
            return ["line %d: a forecast's range is not two ends such as '15 to 18' or '12 March to 14 March'" % line]
    if ends[0] == ends[1]:
        return ["line %d: a forecast's range has the same end twice" % line]
    return []


def options_in(value):
    """The options as they are compared: letters and digits only, in small letters."""
    return [re.sub("[^a-z0-9]", "", option.casefold()) for option in value.split(";")]


def check_options(value, line):
    if not all(has_letters(option) for option in value.split(";")):
        return ["line %d: a decision request holds an empty option" % line]
    if len(set(options_in(value))) < 2:
        return ["line %d: a decision request names fewer than two options" % line]
    return []


def check_deadline(value, line):
    """A day the month has. A year, if one is written, is 2000 to 2099, and 29 February needs a leap year."""
    found = DEADLINE.match(value)
    good = bool(found) and 1 <= int(found.group(1)) <= MONTHS[found.group(2)]
    if good and found.group(3):
        year = int(found.group(3))
        good = 2000 <= year <= 2099 and not (found.group(1, 2) in (("29", "February"),) and year % 4)
    if not good:
        return ["line %d: a decision request's deadline is not a day and a month such as '9 March'" % line]
    return []


def check_statements(statements, sources):
    """The problems in what the statements say for their labels, and what was found along the way."""
    problems, told = [], {"facts": [], "cited": set()}
    for statement in statements:
        kind, line, seen = statement["kind"], statement["line"], {}
        if kind == "Fact":
            problems += check_fact(statement, sources, told)
        elif "[" in statement["words"] or "]" in statement["words"]:
            problems.append("line %d: only a fact cites a source" % line)
        if kind == "Forecast":
            problems += promise_words(statement["words"], line)
        for key, value, at in statement["details"]:
            if key not in DETAILS[kind]:
                problems.append("line %d: a detail line that does not belong to a %s" % (at, kind.lower()))
            elif key in seen:
                problems.append("line %d: the detail line '%s' stands twice" % (at, key))
            elif "[" in value or "]" in value:
                seen[key] = True
                problems.append("line %d: only a fact cites a source" % at)
            else:
                seen[key] = True
                if key == "Range":
                    problems += check_range(value, at) + promise_words(value, at)
                elif key == "Options":
                    problems += check_options(value, at)
                elif key == "Needed by":
                    problems += check_deadline(value, at)
                elif not has_letters(value):
                    problems.append("line %d: a detail line that says nothing" % at)
        problems += ["line %d: %s" % (line, MISSING[key]) for key in DETAILS[kind] if key not in seen]
    cited = told["cited"]
    told["cited"] = [name for name in sources["order"] if name in cited]
    told["not cited"] = [name for name in sources["order"] if name not in cited]
    return problems, told


# Part 4: the command.

MAX_BYTES = 200000  # the largest file this check reads
USAGE = """Use: python3 labels.py check --folder FOLDER

Checks FOLDER/summary.md against FOLDER/sources.md and prints what it finds. It writes nothing and sends nothing.
It ends with 0 when it finds no problem, 2 when it finds a PROBLEM, and 1 when it is REFUSED."""


def read(folder, name):
    """The text of one file in the folder, or a refusal that names the file and nothing else."""
    path = os.path.join(folder, name)
    try:
        about = os.lstat(path)
    except OSError:
        raise Refused("%s is not there" % name)
    if not stat.S_ISREG(about.st_mode):
        raise Refused("%s is not a plain file" % name)
    if about.st_size > MAX_BYTES:
        raise Refused("%s is larger than %d bytes" % (name, MAX_BYTES))
    try:
        with open(path, "rb") as held:
            raw = held.read(MAX_BYTES + 1)
    except OSError:
        raise Refused("%s cannot be read" % name)
    if len(raw) > MAX_BYTES:
        raise Refused("%s is larger than %d bytes" % (name, MAX_BYTES))
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise Refused("%s is not UTF-8 text" % name)
    if "\r" in text or "\x00" in text:
        raise Refused("%s holds a carriage return or a zero byte" % name)
    return text


def count(number, word):
    return "%d %s%s" % (number, word, "" if number == 1 else "s")


def describe(statement, facts):
    """One line on a statement that has no problem."""
    kind, values = statement["kind"], {key: value for key, value, _ in statement["details"]}
    if kind == "Fact":
        fact = facts[statement["line"]]
        numbers = "every number found there (%s)" % ", ".join(fact["numbers"]) if fact["numbers"] else "holds no number"
        return "cites %s, %s" % (" ".join("[%s]" % name for name in fact["cites"]), numbers)
    if kind == "Risk":
        return "trigger and effect stated"
    if kind == "Forecast":
        return "assumptions stated, range has two different ends, no promise word"
    return "%s, deadline is a day and a month" % count(len(set(options_in(values["Options"]))), "option")


def check(folder):
    """Print what the check finds. True when it finds no problem."""
    sources = read_sources(read(folder, "sources.md"))
    statements, problems = read_summary(read(folder, "summary.md"))
    found, told = check_statements(statements, sources)
    problems = problems + found
    marked = set(int(problem.split(":")[0][5:]) for problem in problems if problem.startswith("line "))
    facts = {fact["line"]: fact for fact in told["facts"]}
    print("Label check of summary.md against sources.md. This check writes nothing and sends nothing.")
    print()
    print("Sources: %s in %s." % (count(len(sources["order"]), "source line"), count(len(sources["reports"]), "report")))
    kinds = [statement["kind"] for statement in statements]
    print("Statements: %d (%s)." % (len(statements), ", ".join(count(kinds.count(kind), kind.lower()) for kind in SECTIONS.values())))
    if ORDER_WRONG not in problems:
        print("Sections in order: %s." % ", ".join(SECTIONS))
    if "Decision request" not in kinds:
        print("No decision is requested in this summary. This is information, not a problem.")
    print()
    print("Each statement:")
    for statement in statements:
        lines = [statement["line"]] + [at for _, _, at in statement["details"]]
        said = "PROBLEM, see below" if marked.intersection(lines) else describe(statement, facts)
        print("  line %d: %s, %s" % (statement["line"], statement["kind"].lower(), said))
    print()
    print("Source lines cited by a fact: %d of %d. Not cited: %s. This is information, not a problem."
          % (len(told["cited"]), len(sources["order"]), ", ".join(told["not cited"]) or "none"))
    print()
    if problems:
        print("PROBLEMS (%d):" % len(problems))
        for problem in problems:
            print("  " + problem)
        print()
        print("RESULT: PROBLEM. %s found. The summary does not meet the standard as it stands." % count(len(problems), "problem"))
    else:
        print("RESULT: no problem found. Whether each label is the right one stays a person's judgement.")
    return not problems


def main(argv):
    if argv == ["--help"]:
        print(USAGE)
        return 0
    if len(argv) != 3 or argv[:2] != ["check", "--folder"] or not argv[2]:
        print("REFUSED: wrong use.\n\n" + USAGE)
        return 1
    try:
        try:
            folder = os.path.abspath(argv[2])
        except OSError:
            raise Refused("the folder cannot be found")
        if os.path.islink(folder):
            raise Refused("the folder is a link")
        if not os.path.isdir(folder):
            raise Refused("the folder is not there or is not a folder")
        return 0 if check(folder) else 2
    except Refused as refusal:
        print("REFUSED: %s" % refusal)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
