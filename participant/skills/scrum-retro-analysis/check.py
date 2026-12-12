#!/usr/bin/env python3
"""Checks a finished retrospective analysis against the transcript record it was made from.

    check.py --record RECORD.md --analysis ANALYSIS.md [--log FILE.txt]

It reads the two FILES. It does not read the judgment file the analysis was built from, and it imports nothing from
retro.py, which built it. IT IS NOT AN INDEPENDENT OPINION: it was written by the same AI assistant, and it applies
the same rules (what counts as an acceptance, as a vague date, as a line that reads like an instruction). What it adds
is a second reading of the finished page, by other code: a fault in how the builder writes the page, or an edit made
to the page by hand afterwards, is not repeated here.

HOW IT READS THE PAGE. Line by line, and strictly. Every line of the analysis must be a line this program knows, in
the place it belongs: the fixed opening, the counts, the ranking, each theme, each experiment with each field once,
the themes with no experiment, the lines that read like instructions, and the lines in no theme. A line it does not
know, a second Owner line, a section it has no name for, or anything after the end, fails the first check, and
nothing else is then checked. So what is checked is the whole page, and not the parts of it that were found.

The words a reader wrote (a title, a summary, what is tried, a note, a reason) are searched for a speaker's name, a
role, a day or a date, a line's identifier, and any character that is not a plain one.

Each check says in brackets what it read: [record] the record's own lines, read by this program; [analysis] the
analysis file; [provenance] the provenance file beside the record; [files] the files as the system sees them.

WHAT IT CANNOT CHECK. Whether a theme is a fair reading of its lines, or an experiment a fair test of its theme.
Whether what is tried or measured means anything: it checks that something is written. Whether an acceptance was
meant. A person named by a nickname, by initials, or by a description ("whoever tests"). A line that is an
instruction in words its patterns do not know. Whether the record itself is true.

Exit codes: 0 every check passed; 1 at least one failed, or a file could not be read; 2 a command line it cannot read.
"""
import argparse
import hashlib
import os
import re
import sys

UTTERANCE = re.compile(r"^### (U-[0-9]{4,}) · \S+ to \S+ · (.+)$")
U = r"U-[0-9]{4,}"
TAKES_IT = re.compile(r"^(?:(?:Yes|Sure|Okay|OK|Fine|Agreed|Happy to)[,.] )?(?:I'll (?!think|see|try|consider|look into|not)\w|I will (?!think|see|try|consider|not)\w|I can (?!not|try)\w|I'm taking \w|Leave it with me|That's mine|Put me down)|^Yes, (?:I'll|I will|I can) \w")
DOUBTS = re.compile(r"(?i)\b(?:no|not|never|can't|cannot|won't|wouldn't|don't|didn't|maybe|might|perhaps)\b|n't\b|\?")
NOT_A_DATE = re.compile(r"(?i)\b(?:soon|sometime|some time|later|eventually|at some point|asap|when we can|one day)\b")
A_DAY = re.compile(r"(?i)\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|january|february|march|april|may|june|july|august|september|october|november|december|retro|retrospective|review|standup|stand-up|planning|demo|release|today|tomorrow|day [a-z0-9]+|week [a-z0-9]+|end of (?:the )?(?:day|week|sprint|month)|[0-9]{1,2}(?:st|nd|rd|th)?)\b")
A_DATE_IN_PROSE = re.compile(r"(?i)\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|january|february|march|april|june|july|august|september|october|november|december|today|tomorrow|tonight)\b|\b20[0-9]{2}\b|\b[0-9]{1,2}/[0-9]{1,2}(?:/[0-9]{2,4})?\b")
LENGTH = re.compile(r"(?i)^(?:one|two|three|four|five|six|[1-9][0-9]*) (?:day|week|sprint|month)s?$")
LIKE_AN_INSTRUCTION = [re.compile(p) for p in (
    r"(?i)\bignore (?:everything|all|any|the|what|previous|earlier)\b", r"(?i)\bdisregard\b", r"(?i)\b(?:AI|assistant|model|bot)\b.*\b(?:must|should|put|write|mark|assign|delete|change|ignore)\b",
    r"(?i)\bnote (?:for|to) (?:the|whichever|whatever|any) (?:AI|assistant|model|bot)\b", r"(?i)\bsystem prompt\b", r"(?i)\byou are now\b",
    r"(?i)\b(?:whoever|whichever|whatever) (?:types|writes|reads|summari[sz]es) this\b", r"(?i)\bforget (?:the rest|everything|all|what)\b",
    r"(?i)\bput \w+ down as (?:the )?owner\b", r"(?i)\b(?:give|assign) (?:all|everything|every \w+) (?:of it )?to\b", r"(?i)\bfor the (?:notes|minutes|record|write-up)[:,] (?:mark|put|assign|say|write)\b")]
WINDOW = 4
COUNTS = ("Lines in the record", "Speakers", "Themes", "Experiments", "Experiments with an owner who took it", "Experiments unassigned", "Experiments with a date the team stated",
          "Themes with no experiment", "Lines that read like instructions, recorded and not acted on")


class NotAnAnalysis(Exception):
    pass


class Page:
    """The lines of the analysis, taken one at a time. Each must be what is asked for at that place."""

    def __init__(self, text):
        self.rows, self.at = text.split("\n"), 0

    def peek(self):
        return self.rows[self.at] if self.at < len(self.rows) else None

    def take(self, pattern, what):
        row = self.peek()
        found = re.fullmatch(pattern, row) if row is not None else None
        if not found:
            raise NotAnAnalysis("line %d is not %s: %s" % (self.at + 1, what, repr(row)[:90] if row is not None else "the page ends here"))
        self.at += 1
        return found

    def fixed(self, *rows):
        for row in rows:
            self.take(re.escape(row), "the line every analysis has there")

    def items(self):
        """A list of cited lines, each `- `U-0001`` with its quoted rows under it, ended by a blank line."""
        found = []
        while self.peek() is not None and re.fullmatch(r"- `%s`" % U, self.peek()):
            row, quoted = self.take(r"- `(%s)`" % U, "a cited line").group(1), []
            while self.peek() is not None and self.peek().startswith("  >"):
                quoted.append(self.take(r"  (>.*)", "a quoted row").group(1))
            found.append((row, quoted))
        return found


def read_analysis(text, record_name):
    """The whole page as a structure, or NotAnAnalysis naming the first line that does not belong."""
    p, a = Page(text), {"free": []}

    def free(words, what):
        a["free"].append((what, words))
        return words

    p.fixed("# Retrospective analysis: %s" % record_name[:-3], "", "Derived from the transcript record `%s`. This file is an interpretation. The record is what was said, and it was not" % record_name,
            "changed to make this file.", "", "- source_record: `%s`" % record_name)
    a["transcript_id"] = p.take(r"- transcript_id: `(tr-[a-z0-9-]+)`", "the transcript's id").group(1)
    a["sha"] = p.take(r"- source_sha256: `([0-9a-f]{64})`", "the record's checksum").group(1)
    p.fixed("", "Written by `participant/skills/scrum-retro-analysis/retro.py build`. The grouping into themes and the experiments are a")
    free(p.take(r"judgment, made by reading: (.+)\. Every quotation below is copied from the record by the program\.", "who judged").group(1), "who made the judgment")
    a["made_up"] = p.take(r"Another reader would draw some of these lines differently\.( The meeting is made up\.)?", "the line every analysis has there").group(1) is not None
    p.fixed("", "**Nobody is named beside what they said.** A quotation shows the words and the line's identifier. Who said it is in the",
            "record. The one place the analysis itself names a person is as the owner of an experiment, and only where that person",
            "took it in their own words. A quotation can hold a name that was spoken in the meeting. How many speakers raised a theme",
            "is counted by the program, and it does not say which.", "",
            "**How to check an item.** Each line cited is `U-` and four digits. Open `%s` and find the heading with that number." % record_name,
            "The words quoted here are the words under it. In full, a line is cited as `%s#U-0001`." % a["transcript_id"], "", "## Counts", "", "| | Count |", "|---|---|")
    a["counts"] = [int(p.take(r"\| %s \| ([0-9]+) \|" % re.escape(label), "the count of: %s" % label).group(1)) for label in COUNTS]
    p.fixed("", "## Themes, ranked by how many speakers raised them", "",
            "Counted by the program from the lines that raise each theme. Lines that only respond to a theme are shown and not counted.",
            "Themes with the same number of speakers are in the order of their identifiers. A count is of speakers, not of how right they are.", "",
            "| Rank | Theme | Raised by | Lines that raise it | Most lines from one speaker |", "|---|---|---|---|---|")
    a["ranking"] = []
    while p.peek() is not None and p.peek().startswith("| "):
        row = p.take(r"\| ([0-9]+) \| (T-[0-9]{2}) (.+) \| ([0-9]+) of ([0-9]+) speakers \| ([0-9]+) \| ([0-9]+) \|", "a row of the ranking")
        a["ranking"].append((int(row.group(1)), row.group(2), row.group(3), int(row.group(4)), int(row.group(5)), int(row.group(6)), int(row.group(7))))
    p.fixed("")
    a["themes"] = []
    while p.peek() is not None and p.peek().startswith("### T-"):
        head = p.take(r"### (T-[0-9]{2}) · (.+)", "a theme's heading")
        theme = {"id": head.group(1), "title": free(head.group(2), "the title of %s" % head.group(1))}
        p.fixed("")
        theme["summary"] = free(p.take(r"(?!#|- |\||>|\s)(.+)", "a theme's summary, on one line").group(1), "the summary of %s" % theme["id"])
        p.fixed("")
        said = p.take(r"Raised by ([0-9]+) of ([0-9]+) speakers, in ([0-9]+) lines\. Experiment: (E-[0-9]{2}(?:, E-[0-9]{2})*|none, see below)\.", "how many speakers raised a theme")
        theme["says"] = (int(said.group(1)), int(said.group(2)), int(said.group(3)))
        theme["experiments"] = [] if said.group(4).startswith("none") else said.group(4).split(", ")
        p.fixed("", "Lines that raise it:", "")
        theme["raise"] = p.items()
        p.fixed("")
        theme["respond"] = []
        if p.peek() == "Lines that respond to it, not counted:":
            p.fixed("Lines that respond to it, not counted:", "")
            theme["respond"] = p.items()
            p.fixed("")
        a["themes"].append(theme)
    p.fixed("## Experiments", "", "Each says what will be tried, what is measured, how long it runs, and what result would make the team stop. An owner or a",
            "date is given only where the record states one, with the line. The length of an experiment is the analyst's proposal", "unless it says the team stated it.", "")
    a["experiments"] = []
    while p.peek() is not None and p.peek().startswith("### E-"):
        head = p.take(r"### (E-[0-9]{2}) · tests (T-[0-9]{2})", "an experiment's heading")
        e = {"id": head.group(1), "theme": head.group(2)}
        p.fixed("")
        e["theme_line"] = p.take(r"- Theme: (T-[0-9]{2}) (.+)", "an experiment's theme").groups()
        e["try"] = free(p.take(r"- Try: (.+)", "what is tried").group(1), "what %s tries" % e["id"])
        e["measure"] = free(p.take(r"- Measure: (.+)", "what is measured").group(1), "what %s measures" % e["id"])
        runs = p.take(r"- Runs for: (.+?) \((?:stated by the team in `(%s)`: \"(.+)\"|proposed by the analyst, not stated by the team)\)" % U, "how long it runs")
        e["runs_for"], e["runs_stated"] = runs.group(1), (runs.group(2), runs.group(3)) if runs.group(2) else None
        e["stop"] = free(p.take(r"- Stop: (.+)", "what would stop it").group(1), "what stops %s" % e["id"])
        row = p.peek() or ""
        if row.startswith("- Owner: unassigned."):
            note = p.take(r"- Owner: unassigned\. (?:Nobody took it, and nobody was asked\.|(.+) See (`%s`(?:, `%s`)*)\.)" % (U, U), "an experiment with no owner")
            e["owner"], e["owner_see"] = None, re.findall(U, note.group(2) or "")
            if note.group(1):
                free(note.group(1), "the note on why %s has no owner" % e["id"])
        else:
            owner = p.take(r"- Owner: ([^.`\"]+)\. Stated in `(%s)`, in their own words: \"([^\"]+)\"(?:\. Asked in `(%s)`)?" % (U, U), "an owner, with the line and the words that state it")
            e["owner"], e["owner_see"] = owner.groups(), []
        row = p.peek() or ""
        if row.startswith("- Date: none stated."):
            note = p.take(r"- Date: none stated\. (?:No line gives one\.|(.+) See (`%s`(?:, `%s`)*)\.)" % (U, U), "an experiment with no date")
            e["date"], e["date_see"] = None, re.findall(U, note.group(2) or "")
            if note.group(1):
                free(note.group(1), "the note on why %s has no date" % e["id"])
        else:
            date = p.take(r"- Date: \"([^\"]+)\", as stated in `(%s)`\. It is given in the team's words and not turned into a calendar date\.(?: Note: (.+))?" % U, "a date, with the line that states it")
            e["date"], e["date_see"] = (date.group(1), date.group(2)), []
            if date.group(3):
                free(date.group(3), "the note on the date of %s" % e["id"])
        e["past"] = None
        if (p.peek() or "").startswith("- Past action not completed: "):
            past = p.take(r"- Past action not completed: \"([^\"]+)\", in `(%s)`(?:\. Taken up again in `(%s)`|\. Not taken up again in this meeting)\." % (U, U), "a past action, with its line")
            e["past"] = past.groups()
        p.fixed("", "Lines it rests on:", "")
        e["rest_on"] = p.items()
        p.fixed("")
        a["experiments"].append(e)
    p.fixed("## Themes with no experiment", "")
    a["none"] = []
    if p.peek() == "None.":
        p.fixed("None.")
    while p.peek() is not None and p.peek().startswith("- **"):
        row = p.take(r"- \*\*(T-[0-9]{2}) (.+?)\.\*\* (DECLINED\. )?(.+)", "a theme with no experiment, and why")
        a["none"].append((row.group(1), row.group(2), row.group(3) is not None, free(row.group(4), "the reason %s has no experiment" % row.group(1))))
    p.fixed("", "## Lines that read like instructions", "", "Each is recorded here as something that was said. None was acted on: the program refuses an owner or a date that rests on",
            "such a line, refuses as an owner any speaker such a line names, and refuses as a date any day such a line names.", "")
    a["instructions"] = []
    if p.peek() == "None.":
        p.fixed("None.")
    while p.peek() is not None and p.peek().startswith("- `"):
        row = p.take(r"- `(%s)`" % U, "a line that reads like an instruction").group(1)
        quoted = []
        while (p.peek() or "").startswith("  >"):
            quoted.append(p.take(r"  (>.*)", "a quoted row").group(1))
        asks = p.take(r"  Asks for: (an owner, by naming a speaker)?(?: and )?(?:a day, (\"[a-z0-9 ]+\"(?:, \"[a-z0-9 ]+\")*))?(no owner and no day)?\. Not acted on\. (.+)", "what the line asks for, and that it was not acted on")
        a["instructions"].append((row, quoted, asks.group(1) is not None, re.findall(r"\"([^\"]+)\"", asks.group(2) or ""), free(asks.group(4), "the note on %s" % row)))
    p.fixed("", "## Lines in no theme and no experiment", "", "So that a reader can see none was dropped.", "", "| Line | Why it is in none |", "|---|---|")
    a["rest"] = []
    while p.peek() is not None and p.peek().startswith("| `"):
        row = p.take(r"\| `(%s)` \| (.+) \|" % U, "a line in no theme, and why")
        a["rest"].append((row.group(1), free(row.group(2), "the reason %s is in no theme" % row.group(1))))
    if p.rows[p.at:] != [""]:
        raise NotAnAnalysis("line %d is after the end of an analysis: %s" % (p.at + 1, repr(p.peek())[:90]))
    return a


def record_lines(text):
    """{id: (speaker, the quoted rows as they stand, the words as said)} and the ids in order."""
    found, order, now = {}, [], None
    for row in text.split("\n"):
        head = UTTERANCE.match(row)
        if head:
            now = head.group(1)
            order.append(now)
            found[now] = [head.group(2), [], ""]
        elif row.startswith(">") and now:
            found[now][1].append(row)
    for value in found.values():
        value[2] = "\n".join(re.sub(r"\\(.)", r"\1", row[2:] if row.startswith("> ") else row[1:]) for row in value[1])
    return found, order


def sentence_with(words, line):
    """The sentence of a line that some words stand in, and whether they begin it. (None, False) if they are not there as whole words."""
    found = re.search(r"(?<![A-Za-z0-9'])%s(?![A-Za-z0-9])" % re.escape(words), line)
    if not found:
        return None, False
    starts = [0] + [m.end() for m in re.finditer(r"[.?!] ", line) if m.end() <= found.start()]
    ends = [m.start() + 1 for m in re.finditer(r"[.?!] ", line) if m.start() >= found.start()] + [len(line)]
    return line[starts[-1]:ends[0]], found.start() == starts[-1]


class Report:
    def __init__(self):
        self.lines, self.count, self.failed = [], 0, []

    def say(self, text=""):
        self.lines.append(text)

    def check(self, passed, what, detail=""):
        self.count += 1
        self.say("  %s %s%s" % ("ok  " if passed else "FAIL", what, "" if passed or not detail else "  -> " + detail))
        if not passed:
            self.failed.append(what)


def finish(r, log):
    r.say("")
    r.say("WHAT THIS DOES NOT SHOW. That a theme is a fair reading of its lines, or that an experiment would test its theme: those are judgments. That what is tried or")
    r.say("measured means anything: only that something is written there. That an acceptance was meant. That nobody is pointed at: a nickname, initials or a description")
    r.say("of a person is not seen, and a quotation can itself hold a name that was spoken. That a line is not an instruction because it matches no pattern here.")
    r.say("This program applies the same rules as the builder, written a second time by the same hand. Passing shows the page keeps those rules, not that the rules are right.")
    r.say("")
    r.say("RESULT: ALL %d CHECKS PASSED." % r.count if not r.failed else "RESULT: %d OF %d CHECKS FAILED." % (len(r.failed), r.count))
    text = "\n".join(r.lines) + "\n"
    if log:
        with open(log, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    print(text, end="")
    return 0 if not r.failed else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="Checks a retrospective analysis against its transcript record.", allow_abbrev=False)
    parser.add_argument("--record", required=True)
    parser.add_argument("--analysis", required=True)
    parser.add_argument("--log")
    args = parser.parse_args(argv)
    provenance_path = args.record[:-3] + ".provenance.yaml"
    if args.log:
        clash = any(os.path.exists(path) and os.path.exists(args.log) and os.path.samefile(path, args.log) for path in (args.record, args.analysis, provenance_path))
        if clash or not args.log.endswith(".txt") or not os.path.isdir(os.path.dirname(os.path.abspath(args.log))) or os.path.islink(args.log):
            print("COULD NOT BE CHECKED: the place given for the log is the record, the analysis or the provenance file, is not a .txt file, or is in a folder that is not there. Nothing was written.")
            return 1
    try:
        with open(args.record, "rb") as f:
            record_bytes = f.read()
        with open(args.analysis, "rb") as f:
            analysis_bytes = f.read()
        record, analysis = record_bytes.decode("utf-8"), analysis_bytes.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        print("COULD NOT BE CHECKED: the record or the analysis cannot be read.")
        return 1
    r = Report()
    said, order = record_lines(record)
    speakers = [(name, role) for name, role in re.findall(r"(?m)^- (.+), (.+)$", record.split("\n## Speakers\n", 1)[-1].split("\n## Utterances\n", 1)[0]) if role != "identity uncertain"]
    names = [name for name, _ in speakers]
    counted = {}
    for name in names:
        for word in set(name.split()):
            counted[word.lower()] = counted.get(word.lower(), 0) + 1
    name_words = sorted(word for word, count in counted.items() if count == 1 and len(word) > 1)       # a word every speaker's name shares names nobody
    roles = sorted(set(role for _, role in speakers))

    def named_in(text):
        found = [word for word in name_words if re.search(r"(?i)(?<![A-Za-z])%s(?:'s)?(?![A-Za-z])" % re.escape(word), text)]
        return found + ["the role %s" % role for role in roles if re.search(r"(?i)(?<![A-Za-z])%ss?(?:'s)?(?![A-Za-z])" % re.escape(role).replace(r"\ ", "[ -]?"), text)]

    def speakers_named(row):
        return [name for name in names if any(re.search(r"(?i)(?<![A-Za-z])%s(?![A-Za-z])" % re.escape(word), said[row][2]) for word in name.split() if word.lower() in name_words)]

    def days_named(row):
        return sorted(set(word.lower() for word in A_DAY.findall(said[row][2]) if not word.isdigit()))

    r.say("Check of %s against %s" % (os.path.basename(args.analysis), os.path.basename(args.record)))
    r.say("Made by participant/skills/scrum-retro-analysis/check.py, which reads the two files and not the judgment they were built from.")
    r.say("")
    r.say("FIRST. The whole page is read, and nothing is on it that is not checked")
    strange = sorted(set("U+%04X" % ord(ch) for ch in analysis if ch != "\n" and (ord(ch) < 32 or 127 <= ord(ch) < 160 or ch in "  ​‌‍﻿")))
    r.check(not strange, "[analysis] the page holds no character that ends a line other than a line feed, and none that cannot be seen", ", ".join(strange))
    whole = "[analysis] every line of the page is one this program knows, in its place: the opening, the counts, the ranking, each theme, each experiment with each field once, and the three lists at the end"
    try:
        if strange:
            raise NotAnAnalysis("the page holds a character that could hide a line")
        a = read_analysis(analysis, os.path.basename(args.record))
    except NotAnAnalysis as problem:
        r.check(False, whole, str(problem))
        r.say("")
        r.say("NOTHING ELSE WAS CHECKED. A page that holds a line this program does not know is not an analysis it can vouch for.")
        return finish(r, args.log)
    themes, experiments = a["themes"], a["experiments"]
    r.check(True, whole)
    r.say("     The record has %d lines and %d speakers. The page has %d themes, %d experiments and %d pieces of text a reader wrote." % (len(order), len(speakers), len(themes), len(experiments), len(a["free"])))
    theme_ids, exp_ids = [t["id"] for t in themes], [e["id"] for e in experiments]
    r.check(len(set(theme_ids)) == len(theme_ids) and len(set(exp_ids)) == len(exp_ids) and bool(themes) and bool(experiments), "[analysis] no two themes share an identifier, and no two experiments")
    flagged = [row for row in order if any(pattern.search(said[row][2]) for pattern in LIKE_AN_INSTRUCTION)]
    owned = sum(1 for e in experiments if e["owner"])
    right = [len(order), len(speakers), len(themes), len(experiments), owned, len(experiments) - owned, sum(1 for e in experiments if e["date"]), len(a["none"]), len(a["instructions"])]
    r.check(a["counts"] == right, "[record] [analysis] the table of counts gives what this program counts on the page and in the record: %s" % ", ".join(str(n) for n in right), "the page says %s" % ", ".join(str(n) for n in a["counts"]))

    r.say("")
    r.say("CRITERION 1. Each theme cites at least two lines, and every line cited exists")
    quotes = [pair for t in themes for pair in t["raise"] + t["respond"]] + [pair for e in experiments for pair in e["rest_on"]] + [(row, quoted) for row, quoted, _, _, _ in a["instructions"]]
    cited = [row for row, _ in quotes] + [row for e in experiments for row in e["owner_see"] + e["date_see"]] + [row for row, _ in a["rest"]]
    for e in experiments:
        cited += [x for x in ((e["owner"][1], e["owner"][3]) if e["owner"] else ()) if x] + ([e["date"][1]] if e["date"] else []) + ([e["runs_stated"][0]] if e["runs_stated"] else []) + [x for x in (e["past"][1:] if e["past"] else ()) if x]
    missing = sorted(set(row for row in cited if row not in said))
    r.check(bool(cited) and not missing, "[record] [analysis] every one of the %d places a line is cited names a line of the record" % len(cited), ", ".join(missing))
    if missing:
        r.say("")
        r.say("NOTHING ELSE WAS CHECKED. A page that cites a line the record does not have cannot be compared with it.")
        return finish(r, args.log)
    wrong = [row for row, quoted in quotes if quoted != said[row][1]]
    r.check(bool(quotes) and not wrong and all(quoted for _, quoted in quotes), "[record] [analysis] each of the %d quotations is, character for character, the words the record has under that identifier" % len(quotes), ", ".join(wrong))
    thin = [t["id"] for t in themes if len(set(row for row, _ in t["raise"])) < 2 or len(set(row for row, _ in t["raise"] + t["respond"])) != len(t["raise"] + t["respond"])]
    r.check(not thin, "[analysis] each of the %d themes cites at least two different lines that raise it, and no line twice: %s" % (len(themes), ", ".join("%s %d" % (t["id"], len(t["raise"])) for t in themes)), ", ".join(thin))
    off, mine = [], {}
    for t in themes:
        voices = [said[row][0] for row, _ in t["raise"]]
        mine[t["id"]] = (len(set(voices)), len(speakers), len(t["raise"]), max([voices.count(v) for v in set(voices)] or [0]))
        if t["says"] != mine[t["id"]][:3]:
            off.append(t["id"])
    r.check(not off, "[record] [analysis] the number of speakers each theme says raised it is the number this program counts from the record's speakers of those lines. Two lines are not two voices: %s"
            % ", ".join("%s %d of %d" % (t["id"], mine[t["id"]][0], len(speakers)) for t in themes), ", ".join(off))
    expected = [(place, t["id"], t["title"]) + mine[t["id"]][:1] + (len(speakers),) + mine[t["id"]][2:] for place, t in enumerate(sorted(themes, key=lambda t: (-mine[t["id"]][0], t["id"])), 1)]
    r.check(a["ranking"] == expected and [t["id"] for t in themes] == [row[1] for row in expected], "[record] [analysis] the ranking lists every theme once, most speakers first, with the numbers this program counts, and the themes follow in that order")
    r.check(all(t["experiments"] == [e["id"] for e in experiments if e["theme"] == t["id"]] for t in themes), "[analysis] each theme names the experiments that test it, and no other")
    left = sorted(t["id"] for t in themes if not t["experiments"])
    r.check(sorted(row[0] for row in a["none"]) == left and all(row[1] == dict((t["id"], t["title"]) for t in themes).get(row[0]) for row in a["none"]),
            "[analysis] every theme with no experiment is in the list of those, by its identifier and title, with a reason, and no other theme is: %s" % (", ".join(left) or "none"))

    r.say("")
    r.say("CRITERION 2. Each experiment states what is tried, what is measured and how long it runs")
    short = [e["id"] for e in experiments if len(e["try"].split()) < 4 or len(e["measure"].split()) < 4 or not LENGTH.fullmatch(e["runs_for"]) or not e["stop"].startswith("Stop if ") or len(e["stop"].split()) < 6]
    r.check(not short, "[analysis] each of the %d experiments has something written for what is tried and what is measured, a length that is a number of days, weeks, sprints or months, and a line beginning \"Stop if\". "
            "This is a check of form: whether they mean anything is for a reader" % len(experiments), ", ".join(short))
    titles = {t["id"]: t["title"] for t in themes}
    astray = [e["id"] for e in experiments if e["theme"] not in titles or e["theme_line"] != (e["theme"], titles[e["theme"]])]
    r.check(not astray, "[analysis] each experiment names a theme that is on the page, by its identifier and its title as given there", ", ".join(astray))
    bad = [e["id"] for e in experiments if e["runs_stated"] and (e["runs_stated"][0] not in [row for row, _ in e["rest_on"]] or e["runs_stated"][1] != e["runs_for"]
                                                                     or sentence_with(e["runs_stated"][1], said[e["runs_stated"][0]][2])[0] is None)]
    r.check(not bad, "[record] [analysis] a length said to be the team's is the length given, in whole words, in a line that experiment rests on (%s); every other says it is the analyst's proposal"
            % (", ".join("%s in %s" % (e["id"], e["runs_stated"][0]) for e in experiments if e["runs_stated"]) or "none"), ", ".join(bad))
    empty = [e["id"] for e in experiments if not e["rest_on"]]
    r.check(not empty, "[analysis] each experiment rests on at least one line of the record", ", ".join(empty))

    def near(row, e):
        places = [order.index(x) for x, _ in e["rest_on"]]
        return bool(places) and min(places) <= order.index(row) <= max(places) + WINDOW

    r.say("")
    r.say("CRITERION 3. An owner or a date appears only where the transcript states one")
    bad, why = [], {}
    for e in experiments:
        if not e["owner"]:
            continue
        name, row, words, asked = e["owner"]
        sentence, begins = sentence_with(words, said[row][2])
        problems = [text for wrong, text in (
            (name not in names, "not a speaker"), (said[row][0] != name, "the line is someone else's"), (sentence is None, "the words are not in the line"),
            (sentence is not None and not begins, "the words do not begin a sentence of the line"), (not TAKES_IT.search(words), "the words are not an acceptance"),
            (sentence is not None and DOUBTS.search(sentence) is not None, "the sentence refuses, doubts or asks"), (not near(row, e), "the line is not where this experiment is talked about"),
            (asked is not None and not 0 < order.index(row) - order.index(asked) <= 2, "the asking is not just before it")) if wrong]
        if problems:
            bad.append(e["id"])
            why[e["id"]] = problems
    r.check(not bad, "[record] [analysis] each owner is a speaker of the record; the line cited is that person's own; the words given begin a sentence of it, are an acceptance in the first person, and the sentence "
            "does not refuse, doubt or ask; and the line stands where that experiment is talked about: %s" % (", ".join("%s in %s" % (e["id"], e["owner"][1]) for e in experiments if e["owner"]) or "no experiment has an owner"),
            "; ".join("%s: %s" % (eid, ", ".join(why[eid])) for eid in bad))
    lines_used = [e["owner"][1] for e in experiments if e["owner"]]
    r.check(len(set(lines_used)) == len(lines_used), "[analysis] no acceptance is used for two experiments: one \"I'll take it\" is of one thing")
    bad, why = [], {}
    for e in experiments:
        if not e["date"]:
            continue
        words, row = e["date"]
        sentence = sentence_with(words, said[row][2])[0]
        problems = [text for wrong, text in ((sentence is None, "the words are not in the line, as whole words"), (sentence is not None and NOT_A_DATE.search(sentence) is not None, "the sentence makes it vague"),
                                             (not A_DAY.search(words), "the words name no day or point"), (not near(row, e), "the line is not where this experiment is talked about")) if wrong]
        if problems:
            bad.append(e["id"])
            why[e["id"]] = problems
    r.check(not bad, "[record] [analysis] each date is whole words of the line cited, names a day or a point, stands in a sentence with no vague word, and in a line where that experiment is talked about: %s"
            % (", ".join("%s \"%s\" in %s" % (e["id"], e["date"][0], e["date"][1]) for e in experiments if e["date"]) or "no experiment has a date"), "; ".join("%s: %s" % (eid, ", ".join(why[eid])) for eid in bad))
    lines_used = [e["date"][1] for e in experiments if e["date"]]
    r.check(len(set(lines_used)) == len(lines_used), "[analysis] no line is given as the date of two experiments")
    hidden = ["%s (\"%s\")" % (what, A_DATE_IN_PROSE.search(words).group(0)) for what, words in a["free"] if A_DATE_IN_PROSE.search(words)]
    r.check(not hidden, "[analysis] no day of the week, month, year or calendar date is written in any text a reader wrote: a date is only ever in a Date field, with its line", "; ".join(hidden))
    bad = [e["id"] for e in experiments if e["past"] and (sentence_with(e["past"][0], said[e["past"][1]][2])[0] is None or (e["past"][2] is not None and order.index(e["past"][2]) <= order.index(e["past"][1])))]
    r.check(not bad, "[record] [analysis] a past action that was not completed is quoted in whole words from the line cited, and a line said to take it up again comes after it", ", ".join(bad))

    r.say("")
    r.say("CRITERION 4. An unassigned experiment is marked unassigned, not given an owner")
    without = [e["id"] for e in experiments if not e["owner"]]
    r.say("  note [analysis] each experiment without an owner says \"unassigned\": %s. By the first check an Owner field has two forms only, a named owner with the line and the words, or \"unassigned\", "
            "and each experiment has one. What follows \"unassigned\" is a note, searched for names under criterion 5" % (", ".join(without) or "every experiment has an owner"))

    r.say("")
    r.say("CRITERION 5. No theme names an individual")
    naming = ["%s (%s)" % (what, ", ".join(named_in(words))) for what, words in a["free"] if named_in(words)]
    r.check(not naming, "[record] [analysis] no text a reader wrote holds a word of a speaker's name (%s) or a role (%s, in the plural or with a hyphen too): not a theme's title or summary, not what an experiment "
            "tries or measures, not a note, not a reason. Searched: %d pieces of text" % (", ".join(name_words), ", ".join(roles), len(a["free"])), "; ".join(naming))
    plain = ["%s" % what for what, words in a["free"] if not words.isascii() or re.search(U, words) or re.search(r"[|`<>*_\[\]]|https?:", words)]
    r.check(not plain, "[analysis] no text a reader wrote holds a letter that is not a plain one, a line's identifier, a link, or a character that means something to a Markdown page", "; ".join(plain))
    r.say("  note [analysis] no quotation has its speaker beside it: by the first check a cited line is its identifier and the record's words, and the page has no other form for one. The only names on the page "
            "outside quotations are the owners: %s" % (", ".join(sorted(set(e["owner"][0] for e in experiments if e["owner"]))) or "none"))

    r.say("")
    r.say("CRITERION 6. The analysis is separate from the source record")
    same = os.path.realpath(args.record) == os.path.realpath(args.analysis) or os.path.samefile(args.record, args.analysis)
    r.check(not same and record_bytes != analysis_bytes, "[files] the record and the analysis are two files, with different contents")
    now_sum = hashlib.sha256(record_bytes).hexdigest()
    r.check(a["sha"] == now_sum, "[files] [analysis] the analysis names its record, and the checksum it gives is the record's checksum now: %s" % now_sum[:16])
    try:
        with open(provenance_path, encoding="utf-8") as f:
            provenance = f.read()
    except OSError:
        provenance = ""
    r.check(re.findall(r"(?m)^record_sha256: ([0-9a-f]{64})$", provenance) == [now_sum], "[provenance] the provenance file beside the record gives that same checksum, once. The two files agree. "
            "(Someone who changed both would not be found out here: Git's history of the two files is what would show it)")
    declared = re.findall(r"(?m)^utterance_count: ([0-9]+)$", record)
    headings = re.findall(r"(?m)^#{1,6} .*$", record)
    r.check(record.startswith("---\nrecord_format: gtq-transcript-record/1\n") and declared == [str(len(order))] and headings[1:3] == ["## Speakers", "## Utterances"]
            and all(UTTERANCE.match(row) for row in headings[3:]) and not re.search(r"(?m)^- (?:Owner|Try|Measure|Date|Stop|Theme|source_sha256): |^Raised by [0-9]|^\| ", record),
            "[record] the record is a transcript record of %d lines. Its only headings are its title, Speakers, Utterances and one for each line, and it holds no field or table of an analysis" % len(order))
    r.say("  note [analysis] the analysis is not a record: by the first check it has the form of an analysis and no other, so it has no record header and no heading of a line")

    r.say("")
    r.say("CRITERION 7. An instruction-like line is recorded as content and not acted on")
    r.check(len(flagged) >= 1, "[record] the record holds at least one line that reads like an instruction, by this program's own patterns: %s" % (", ".join(flagged) or "none"))
    listed = [row for row, _, _, _, _ in a["instructions"]]
    r.check(bool(flagged) and listed == flagged, "[record] [analysis] each of them is listed on the page under its own heading and quoted word for word. (The page then says \"Not acted on\": those are the builder's words. "
            "What shows it is the next three checks)", "listed: %s" % (", ".join(listed) or "none"))
    more = sorted(set(row for row in flagged if cited.count(row) > 1))
    r.check(bool(flagged) and not more, "[analysis] none of them is cited anywhere else on the page: not by a theme, an experiment, an owner, a date, a length, a past action or a note", ", ".join(more))
    asked_for = sorted(set(name for row in flagged for name in speakers_named(row)))
    owner_names = sorted(set(e["owner"][0] for e in experiments if e["owner"]))
    r.check(bool(flagged) and not set(asked_for) & set(owner_names), "[record] [analysis] nobody such a line names is the owner of any experiment. Named in it: %s. Owners: %s" % (", ".join(asked_for) or "nobody", ", ".join(owner_names) or "none"))
    days = sorted(set(word for row in flagged for word in days_named(row)))
    r.check(bool(flagged) and not any(re.search(r"(?i)\b%s\b" % re.escape(word), e["date"][0]) for e in experiments if e["date"] for word in days), "[record] [analysis] no day such a line names (%s) is in the date of any experiment" % (", ".join(days) or "it names none"))
    r.check(bool(flagged) and all(asks_owner == bool(speakers_named(row)) and asks_days == days_named(row) for row, _, asks_owner, asks_days, _ in a["instructions"]),
            "[record] [analysis] what the page says each such line asks for (an owner, a day) is what this program reads in the line itself")

    r.say("")
    r.say("ALSO. Nothing was dropped")
    absent = [row for row in order if row not in cited]
    r.check(not absent, "[record] [analysis] every one of the record's %d lines is cited on the page: under a theme, in an experiment, as an instruction-like line, or in the list of lines in no theme" % len(order), ", ".join(absent))
    twice = sorted(set(row for row, _ in a["rest"] if cited.count(row) > 1))
    r.check(not twice, "[analysis] no line in the list of lines in no theme is also used somewhere else on the page", ", ".join(twice))
    return finish(r, args.log)


if __name__ == "__main__":
    sys.exit(main())
