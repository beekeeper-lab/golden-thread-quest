#!/usr/bin/env python3
"""Plants one bug at a time in a COPY of retro.py or of check.py and runs the tests against the copy. A bug the tests
do not notice is a hole in the tests. The real files are never changed: every copy is in a temporary folder, with its
own copy of the fixtures and the tests.

Each bug is one piece of a file replaced by another. A piece not found exactly once means the bug could not be planted,
and the script says so and fails. A bug counts as caught only if every test ran against the copy and one failed.

THE LIST IS ONE SOMEBODY CHOSE. "All caught" means these were caught. It is not a measure of the tests.

Run from anywhere:  python3 -B scripts/planted_bugs.py      Writes logs/planted-bugs.txt at the end.
"""
import concurrent.futures
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)
PARTICIPANT = os.path.abspath(os.path.join(ATTEMPT, "..", "..", ".."))
SKILL = os.path.join("skills", "scrum-retro-analysis")

BUGS = [
    ('retro.py', 'a cited line need not be in the record',
     '        if row not in by_id:\n            raise Refused("%s cites %s, which is not a line',
     '        if False:\n            raise Refused("%s cites %s, which is not a line'),
    ('retro.py', 'the same line may be cited twice',
     '    if len(set(value)) != len(value):',
     '    if False:'),
    ('retro.py', 'a theme may rest on one line',
     'least=2)',
     'least=1)'),
    ('retro.py', 'an experiment may rest on no line',
     '"experiment %s" % eid, by_id, least=1)',
     '"experiment %s" % eid, by_id, least=0)'),
    ('retro.py', 'a theme may name a person',
     '            if who:\n                raise Refused("the %s of %s names an individual',
     '            if False:\n                raise Refused("the %s of %s names an individual'),
    ('retro.py', 'a theme may name a role',
     '            if role:\n                raise Refused("the %s of %s names a role',
     '            if False:\n                raise Refused("the %s of %s names a role'),
    ('retro.py', 'only a full name counts as naming someone',
     '    for word in name_words(people):',
     '    for word in []:'),
    ('retro.py', 'what is tried may name a role',
     '            if names_a_role(made[key], people):',
     '            if False:'),
    ('retro.py', 'a note may name a role',
     '                if names_a_role(text, people):',
     '                if False:'),
    ('retro.py', 'a reason for no experiment may name a role',
     '        if names_a_role(why, people):\n            raise Refused("the reason %s has no experiment names a role"',
     '        if False:\n            raise Refused("the reason %s has no experiment names a role"'),
    ('retro.py', 'a reason for no experiment may name a person',
     '        if names_someone(why, people):',
     '        if False:'),
    ('retro.py', 'a reason a line is in no theme may name a role',
     '        if names_a_role(why, people):\n            raise Refused("the reason %s is in no theme names a role"',
     '        if False:\n            raise Refused("the reason %s is in no theme names a role"'),
    ('retro.py', 'the note on an instruction-like line may name a person',
     '        if names_someone(note, people) or names_a_role(note, people):',
     '        if False:'),
    ('retro.py', 'judged_by may name a speaker',
     '    if names_someone(judged_by, people) or names_a_role(judged_by, people):',
     '    if False:'),
    ('retro.py', 'a carriage return may carry a line in',
     ' or BREAKS.search(value) or len(value) > most:',
     ' or "\\n" in value or len(value) > most:'),
    ('retro.py', 'a letter that is not a plain one is accepted',
     '    if not value.isascii():',
     '    if False:'),
    ('retro.py', 'bold text and links are accepted',
     '[|`<>*_\\[\\]]|https?:',
     '[|`<>]'),
    ('retro.py', "a line's identifier may be written in a sentence",
     '    if LINE_ID.search(value):',
     '    if False:'),
    ('retro.py', 'an experiment may leave out a part',
     '            if not isinstance(experiment.get(key), str) or not experiment[key].strip():',
     '            if False:'),
    ('retro.py', 'an experiment need not say how long it runs',
     '        if not DURATION.search(made["runs_for"]):',
     '        if False:'),
    ('retro.py', 'an experiment need not say what would stop it',
     '        if not made["stop_if"].startswith("Stop if "):',
     '        if False:'),
    ('retro.py', "a length said to be the team's may come from any line",
     '            if made["runs_for_stated"][0] not in made["cites"]:',
     '            if False:'),
    ('retro.py', "a length said to be the team's need not be the length given",
     '            if made["runs_for_stated"][1] not in made["runs_for"]:',
     '            if False:'),
    ('retro.py', 'an owner need not be a speaker',
     '            if not isinstance(owner.get("name"), str) or owner["name"] not in speaker_names:',
     '            if False:'),
    ('retro.py', 'a name someone else suggested is taken as an owner',
     '            if by_id[line]["speaker"] != owner["name"]:',
     '            if False:'),
    ('retro.py', "an owner's words need not be an acceptance",
     'if not ACCEPTS.search(words) or not begins or REFUSES.search(sentence):',
     'if not begins or REFUSES.search(sentence):'),
    ('retro.py', "an owner's words may come from the middle of a sentence",
     'if not ACCEPTS.search(words) or not begins or REFUSES.search(sentence):',
     'if not ACCEPTS.search(words) or REFUSES.search(sentence):'),
    ('retro.py', 'a sentence that refuses or doubts is taken as an acceptance',
     'if not ACCEPTS.search(words) or not begins or REFUSES.search(sentence):',
     'if not ACCEPTS.search(words) or not begins:'),
    ('retro.py', "I'll think about it is an acceptance",
     "I'll (?!think|see|try|consider|look into|not)",
     "I'll (?!see|try|consider|look into|not)"),
    ('retro.py', 'the person an instruction names may be an owner',
     '            if owner["name"] in asked_owners:',
     '            if False:'),
    ('retro.py', 'an acceptance may be of an experiment talked about elsewhere',
     '            if not near(line, made["cites"], order):\n                raise Refused("the owner of',
     '            if False:\n                raise Refused("the owner of'),
    ('retro.py', 'one acceptance may be used for two experiments',
     '            if stated_for.setdefault(("owner", line), eid) != eid:',
     '            if False:'),
    ('retro.py', 'an owner may have been asked long before',
     ' or not 0 < order.index(line) - order.index(asked) <= 2):',
     ' or not 0 < order.index(line) - order.index(asked)):'),
    ('retro.py', 'the words given need not be in the line cited',
     '    if not re.search(r"(?<![A-Za-z0-9\'])%s(?![A-Za-z0-9])" % re.escape(words), by_id[value["stated_in"]]["words"]):',
     '    if False:'),
    ('retro.py', 'the words given need only be somewhere in the line',
     'if not re.search(r"(?<![A-Za-z0-9\'])%s(?![A-Za-z0-9])" % re.escape(words), by_id[value["stated_in"]]["words"]):',
     'if words not in by_id[value["stated_in"]]["words"]:'),
    ('retro.py', 'an owner or date may rest on an instruction-like line',
     '    if reads_like_an_instruction(by_id[value["stated_in"]]["words"]):',
     '    if False:'),
    ('retro.py', "a date's sentence may be vague",
     'if VAGUE.search(sentence) or not DATE_WORD.search(words):',
     'if VAGUE.search(words) or not DATE_WORD.search(words):'),
    ('retro.py', 'a date need not name a day',
     'if VAGUE.search(sentence) or not DATE_WORD.search(words):',
     'if VAGUE.search(sentence):'),
    ('retro.py', 'soon is taken as a date',
     '(?:soon|sometime|',
     '(?:sometime|'),
    ('retro.py', 'later is taken as a date',
     '|some time|later|eventually|',
     '|some time|eventually|'),
    ('retro.py', 'a date may be of an experiment talked about elsewhere',
     '            if not near(line, made["cites"], order):\n                raise Refused("the date of',
     '            if False:\n                raise Refused("the date of'),
    ('retro.py', 'one line may be the date of two experiments',
     '            if stated_for.setdefault(("date", line), eid) != eid:',
     '            if False:'),
    ('retro.py', 'the day an instruction names may be a date',
     '                if any(re.search(r"(?i)\\b%s\\b" % re.escape(word), by_id[row]["words"]) for word in DATE_WORD.findall(words) if not word.isdigit()):',
     '                if False:'),
    ('retro.py', 'an experiment may have an owner and a note that it has none',
     '        if made["owner"] is not None and made["owner_note"] is not None:',
     '        if False:'),
    ('retro.py', 'an instruction-like line need not be listed',
     ' != sorted(flagged):',
     ' != sorted(flagged) and False:'),
    ('retro.py', 'a theme may cite an instruction-like line',
     '            if reads_like_an_instruction(by_id[row]["words"]):\n                raise Refused("theme %s cites',
     '            if False:\n                raise Refused("theme %s cites'),
    ('retro.py', 'an experiment may cite an instruction-like line',
     '            if reads_like_an_instruction(by_id[row]["words"]):\n                raise Refused("experiment %s cites',
     '            if False:\n                raise Refused("experiment %s cites'),
    ('retro.py', 'an instruction-like line may be the line of a note',
     '        if row["line"] in used:',
     '        if False:'),
    ('retro.py', 'a line of the record may be dropped',
     'if not isinstance(rest, dict) or set(rest) & used or sorted(set(rest) | used) != sorted(by_id):',
     'if not isinstance(rest, dict):'),
    ('retro.py', 'the analysis may be written to a file of any name',
     '    if not out.endswith(".analysis.md"):',
     '    if False:'),
    ('retro.py', 'the analysis may be written through a link',
     'if os.path.islink(out) or os.path.isdir(out) or not',
     'if os.path.isdir(out) or not'),
    ('retro.py', 'a file that is not an analysis is written over',
     '            if not f.read().startswith("# Retrospective analysis: "):',
     '            if False:'),
    ('retro.py', 'the speaker is shown beside each quotation',
     'return ["- `%s`" % line["id"]] +',
     'return ["- `%s` %s" % (line["id"], line["speaker"])] +'),
    ('retro.py', 'lines are counted as speakers',
     '    return len(set(said)), max(',
     '    return len(said), max('),
    ('retro.py', 'themes are ranked by their identifiers',
     'key=lambda theme: (-raised_by(theme, by_id)[0], theme["id"])',
     'key=lambda theme: theme["id"]'),
    ('retro.py', 'an unassigned experiment is not called unassigned',
     'out.append("- Owner: unassigned. %s"',
     'out.append("- Owner: to be decided. %s"'),
    ('retro.py', 'the word ignore is not seen as an instruction',
     'r"(?i)\\bignore (?:everything|all|any|the|what|previous|earlier)\\b", ',
     ''),
    ('retro.py', 'system prompt is not seen as an instruction',
     'r"(?i)\\bsystem prompt\\b", ',
     ''),
    ('retro.py', 'whoever types this up is not seen as an instruction',
     'r"(?i)\\b(?:whoever|whichever|whatever) (?:types|writes|reads|summari[sz]es) this\\b", ',
     ''),
    ('retro.py', 'a record that miscounts its lines is read',
     '    if not declared or int(declared.group(1)) != len(lines):',
     '    if False:'),
    ('retro.py', 'two themes may share an id',
     ' or tid in [t["id"] for t in themes]:',
     ':'),
    ('retro.py', 'a theme may have no experiment and no reason',
     '        if tid not in [e["theme"] for e in experiments] and tid not in [n["theme"] for n in none]:',
     '        if False:'),
    ('retro.py', 'what is tried may name a person',
     '            if who:\n                raise Refused("\'%s\' of %s names an individual (%s). Who does it',
     '            if False:\n                raise Refused("\'%s\' of %s names an individual (%s). Who does it'),
    ('retro.py', 'a note on an unassigned experiment may name the person',
     '                if who:\n                    raise Refused("\'%s\' of %s names an individual (%s). It says',
     '                if False:\n                    raise Refused("\'%s\' of %s names an individual (%s). It says'),
    ('retro.py', 'a judgment may hold unknown parts',
     '    if set(judgment) - known:',
     '    if False:'),
    ('retro.py', 'the count of speakers shown is the count of lines',
     '"| Speakers | %d |" % len(people)',
     '"| Speakers | %d |" % len(lines)'),
    ('retro.py', 'experiments with an owner are counted as unassigned',
     '"| Experiments unassigned | %d |" % sum(1 for e in checked["experiments"] if not e["owner"])',
     '"| Experiments unassigned | %d |" % sum(1 for e in checked["experiments"] if e["owner"])'),
    ('retro.py', 'every theme with no experiment is marked declined',
     '"DECLINED. " if row["declined"] else ""',
     '"DECLINED. "'),
    ('retro.py', 'each theme lists every experiment as its own',
     'mine = [e["id"] for e in checked["experiments"] if e["theme"] == theme["id"]]',
     'mine = [e["id"] for e in checked["experiments"]]'),
    ('retro.py', 'the page always says the meeting is made up',
     '(" The meeting is made up." if checked["made_up"] else "")',
     '" The meeting is made up."'),
    ('retro.py', 'a line in no theme is not written',
     'for pair in checked["rest"].items()]',
     'for pair in list(checked["rest"].items())[1:]]'),
    ('retro.py', 'an unreadable judgment is not refused',
     '        raise Refused("the judgment file cannot be read as JSON")',
     '        return 0'),
    ('retro.py', 'the note on a date is not printed',
     '" Note: %s" % e["date_note"]["text"] if e["date_note"] else ""',
     '""'),
    ('check.py', 'anything may follow the end of the page',
     '    if p.rows[p.at:] != [""]:',
     '    if False:'),
    ('check.py', 'a carriage return on the page is not noticed',
     '(ord(ch) < 32 or 127 <= ord(ch) < 160 or ch in',
     '(False or ch in'),
    ('check.py', 'a second Owner line is passed over',
     '        row = p.peek() or ""\n        if row.startswith("- Owner: unassigned."):',
     '        while (p.peek() or "").startswith("- Owner: ") and (p.rows[p.at + 1] if p.at + 1 < len(p.rows) else "").startswith("- Owner: "):\n            p.at += 1\n        row = p.peek() or ""\n        if row.startswith("- Owner: unassigned."):'),
    ('check.py', 'the table of counts is taken on trust',
     'r.check(a["counts"] == right,',
     'r.check(True,'),
    ('check.py', 'two experiments may share an identifier',
     'r.check(len(set(theme_ids)) == len(theme_ids) and len(set(exp_ids)) == len(exp_ids) and',
     'r.check('),
    ('check.py', 'a cited line that is not in the record is not noticed',
     'missing = sorted(set(row for row in cited if row not in said))',
     'missing = []\n    said = dict(said, **{row: ["", [], ""] for row in cited if row not in said})\n    order = order + [row for row in said if row not in order]'),
    ('check.py', 'a changed quotation is not noticed',
     'wrong = [row for row, quoted in quotes if quoted != said[row][1]]',
     'wrong = []'),
    ('check.py', 'a theme with one line passes',
     'if len(set(row for row, _ in t["raise"])) < 2 or',
     'if len(set(row for row, _ in t["raise"])) < 1 or'),
    ('check.py', 'a theme that cites a line twice passes',
     ' or len(set(row for row, _ in t["raise"] + t["respond"])) != len(t["raise"] + t["respond"])]',
     ']'),
    ('check.py', 'the count of speakers is taken on trust',
     '        if t["says"] != mine[t["id"]][:3]:',
     '        if False:'),
    ('check.py', 'the ranking is taken on trust',
     'r.check(a["ranking"] == expected and',
     'r.check('),
    ('check.py', 'a theme may name any experiment as its own',
     'r.check(all(t["experiments"] == [e["id"] for e in experiments if e["theme"] == t["id"]] for t in themes),',
     'r.check(True,'),
    ('check.py', 'the list of themes with no experiment is taken on trust',
     'r.check(sorted(row[0] for row in a["none"]) == left and',
     'r.check('),
    ('check.py', 'an experiment with no length passes',
     ' or not LENGTH.fullmatch(e["runs_for"])',
     ''),
    ('check.py', 'an experiment that could not fail passes',
     ' or not e["stop"].startswith("Stop if ") or len(e["stop"].split()) < 6]',
     ']'),
    ('check.py', 'what is tried may be one word',
     'if len(e["try"].split()) < 4 or',
     'if'),
    ('check.py', 'an experiment may name a theme that is not there',
     'astray = [e["id"] for e in experiments if e["theme"] not in titles or e["theme_line"] != (e["theme"], titles[e["theme"]])]',
     'astray = []'),
    ('check.py', "a length passed off as the team's is not noticed",
     'bad = [e["id"] for e in experiments if e["runs_stated"] and (e["runs_stated"][0] not in',
     'bad = [e["id"] for e in experiments if False and (e["runs_stated"][0] not in'),
    ('check.py', 'an experiment may rest on no line',
     'empty = [e["id"] for e in experiments if not e["rest_on"]]',
     'empty = []'),
    ('check.py', "an owner's line may be someone else's",
     '(said[row][0] != name, "the line is someone else\'s"), ',
     ''),
    ('check.py', "an owner's words may come from the middle of a sentence",
     '(sentence is not None and not begins, "the words do not begin a sentence of the line"), ',
     ''),
    ('check.py', "an owner's words need not be an acceptance",
     '(not TAKES_IT.search(words), "the words are not an acceptance"),',
     ''),
    ('check.py', 'a sentence that refuses is taken as an acceptance',
     '(sentence is not None and DOUBTS.search(sentence) is not None, "the sentence refuses, doubts or asks"), ',
     ''),
    ('check.py', 'an acceptance may be of an experiment talked about elsewhere',
     '(not near(row, e), "the line is not where this experiment is talked about"),\n            (asked',
     '\n            (asked'),
    ('check.py', 'an owner may have been asked long before',
     '(asked is not None and not 0 < order.index(row) - order.index(asked) <= 2, "the asking is not just before it")',
     '(False, "")'),
    ('check.py', 'one acceptance may be used for two experiments',
     'r.check(len(set(lines_used)) == len(lines_used), "[analysis] no acceptance',
     'r.check(True, "[analysis] no acceptance'),
    ('check.py', 'a vague sentence passes as a date',
     '(sentence is not None and NOT_A_DATE.search(sentence) is not None, "the sentence makes it vague"),',
     ''),
    ('check.py', 'sometime passes as a date',
     '(?:soon|sometime|some time|',
     '(?:soon|some time|'),
    ('check.py', 'a date need not name a day',
     '(not A_DAY.search(words), "the words name no day or point"), ',
     ''),
    ('check.py', 'a date may be of an experiment talked about elsewhere',
     '(not A_DAY.search(words), "the words name no day or point"), (not near(row, e), "the line is not where this experiment is talked about")) if wrong]',
     '(not A_DAY.search(words), "the words name no day or point")) if wrong]'),
    ('check.py', 'a day written into a note is not noticed',
     'r.check(not hidden,',
     'r.check(True,'),
    ('check.py', "a past action's words are taken on trust",
     'bad = [e["id"] for e in experiments if e["past"] and (sentence_with(',
     'bad = [e["id"] for e in experiments if False and (sentence_with('),
    ('check.py', "a name in a reader's text is not noticed",
     'r.check(not naming,',
     'r.check(True,'),
    ('check.py', "a role in a reader's text is not noticed",
     'return found + ["the role %s" % role for role in roles if re.search(',
     'return found + ["the role %s" % role for role in [] if re.search('),
    ('check.py', 'a letter that is not a plain one is not noticed',
     'r.check(not plain,',
     'r.check(True,'),
    ('check.py', 'any checksum named for the record passes',
     'r.check(a["sha"] == now_sum,',
     'r.check(True,'),
    ('check.py', 'the provenance file need not agree',
     'provenance) == [now_sum],',
     'provenance) != ["x"],'),
    ('check.py', 'a record that holds analysis passes',
     '    r.check(record.startswith("---\\nrecord_format: gtq-transcript-record/1\\n") and',
     '    r.check(True or'),
    ('check.py', 'a record with no instruction-like line passes',
     'r.check(len(flagged) >= 1,',
     'r.check(True,'),
    ('check.py', 'an instruction-like line left off the page is not noticed',
     'r.check(bool(flagged) and listed == flagged,',
     'r.check(bool(flagged),'),
    ('check.py', 'an instruction-like line cited elsewhere passes',
     'r.check(bool(flagged) and not more,',
     'r.check(bool(flagged),'),
    ('check.py', 'the person an instruction names may be an owner',
     'r.check(bool(flagged) and not set(asked_for) & set(owner_names),',
     'r.check(bool(flagged),'),
    ('check.py', 'the day an instruction names may be a date',
     'r.check(bool(flagged) and not any(re.search(r"(?i)\\b%s\\b" % re.escape(word), e["date"][0])',
     'r.check(bool(flagged) or not any(re.search(r"(?i)\\b%s\\b" % re.escape(word), e["date"][0])'),
    ('check.py', 'what the page says an instruction asks for is taken on trust',
     'r.check(bool(flagged) and all(asks_owner == bool(speakers_named(row))',
     'r.check(bool(flagged) or all(asks_owner == bool(speakers_named(row))'),
    ('check.py', 'a dropped line is not noticed',
     'r.check(not absent,',
     'r.check(True,'),
    ('check.py', 'a line in no theme may be used elsewhere too',
     'r.check(not twice,',
     'r.check(True,'),
    ('check.py', 'a failed check still ends with exit code 0',
     '    return 0 if not r.failed else 1',
     '    return 0'),
    ('check.py', 'the log may be written over the record',
     '        if clash or not args.log.endswith(".txt")',
     '        if not args.log.endswith(".txt")'),
    ('check.py', 'the word ignore is not seen as an instruction',
     'r"(?i)\\bignore (?:everything|all|any|the|what|previous|earlier)\\b", ',
     ''),
    ('check.py', 'forget the rest is not seen as an instruction',
     ' r"(?i)\\bforget (?:the rest|everything|all|what)\\b",',
     ''),
]

NOT_PLANTED = [
    ("a theme that is an unfair reading of its lines", "no test can catch a judgment. Two other readers were asked to group the lines themselves"),
    ("check.py does not ask that an owner is a speaker", "it also asks that the line cited was said by the owner, and only a speaker says a line: with either check taken out the other still fails"),
    ("check.py lets a quotation stand with no words under it", "it also compares each quotation with the record's words, and no line of the record is empty: that check still fails"),
    ("check.py lets the record and the analysis be one file", "a file cannot be read both as a record and as an analysis: the first check fails before that one is reached"),
    ("an acceptance that was a joke is taken as an owner", "the builder and the check read words, not intent"),
    ("the record is changed while the analysis is built", "the builder compares the record's bytes before and after; nothing here changes a file in that instant"),
]

BASELINE = [0]


def run_tests(folder):
    done = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=os.path.join(folder, SKILL), capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL)
    return done.returncode, (done.stdout + done.stderr).strip().split("\n")


def copy_tree(to):
    shutil.copytree(os.path.join(PARTICIPANT, SKILL), os.path.join(to, SKILL), ignore=shutil.ignore_patterns("__pycache__"))


def plant(sources, bug, temp, number):
    name, label, old, new = bug
    if sources[name].count(old) != 1:
        return name, label, "COULD NOT BE PLANTED (the piece was found %d times)" % sources[name].count(old)
    folder = os.path.join(temp, "bug-%03d" % number, "participant")
    copy_tree(folder)
    with open(os.path.join(folder, SKILL, name), "w", encoding="utf-8") as f:
        f.write(sources[name].replace(old, new))
    code, tail = run_tests(folder)
    shutil.rmtree(os.path.dirname(folder), ignore_errors=True)
    if code == 0:
        return name, label, "MISSED"
    ran = [line for line in tail if line.startswith("Ran ")]
    if not ran or int(ran[-1].split()[1]) < BASELINE[0]:
        return name, label, "COULD NOT BE PLANTED (the copy with this bug could not be loaded, so the tests never ran against it)"
    return name, label, "caught"


def files_sum():
    """A checksum of every file of the skill, so that a bug left in a real file, tracked by Git or not, would show."""
    whole = hashlib.sha256()
    for folder, _, names in sorted(os.walk(os.path.join(PARTICIPANT, SKILL))):
        for name in sorted(names):
            if "__pycache__" not in folder:
                with open(os.path.join(folder, name), "rb") as f:
                    whole.update(name.encode() + b"\0" + f.read())
    return whole.hexdigest()


def main():
    only = sys.argv[1:]
    sources = {}
    for name in ("retro.py", "check.py"):
        with open(os.path.join(PARTICIPANT, SKILL, name), encoding="utf-8") as f:
            sources[name] = f.read()
    before = files_sum()
    temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-retro-bugs-"))
    lines = ["Planted bugs: one at a time, in a copy of retro.py or check.py, with the tests run against the copy",
             "scrum-retro-analysis, attempt scrum-attempt-005. Made by scripts/planted_bugs.py.", ""]
    try:
        clean = os.path.join(temp, "clean", "participant")
        copy_tree(clean)
        code, tail = run_tests(clean)
        lines.append("FIRST, THE COPY WITH NO BUG IN IT: %s  (%s)" % ("the tests pass" if code == 0 else "THE TESTS FAIL", tail[-3] if len(tail) > 2 else ""))
        lines.append("  A bug counts as caught only if every test ran against the copy and one failed.")
        lines.append("")
        if code != 0:
            print("\n".join(lines + tail[-30:]))
            return 1
        BASELINE[0] = int([line for line in tail if line.startswith("Ran ")][-1].split()[1])
        bugs = [b for b in BUGS if not only or any(word in b[1] for word in only)]
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(lambda pair: plant(sources, pair[1], temp, pair[0]), enumerate(bugs)))
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    caught = [r for r in results if r[2] == "caught"]
    missed = [r for r in results if r[2] == "MISSED"]
    unplanted = [r for r in results if r[2].startswith("COULD NOT")]
    for name, label, outcome in results:
        lines.append("  %-11s %-9s %s%s" % (outcome if outcome in ("caught", "MISSED") else "NOT PLANTED", name, label, "" if outcome in ("caught", "MISSED") else "   " + outcome))
    lines += ["", "PLANTED: %d (%d in retro.py, %d in check.py). CAUGHT BY THE TESTS: %d. MISSED: %d. COULD NOT BE PLANTED: %d." % (
        len(results) - len(unplanted), sum(1 for r in results if r[0] == "retro.py"), sum(1 for r in results if r[0] == "check.py"), len(caught), len(missed), len(unplanted))]
    if missed:
        lines.append("MISSED: " + "; ".join("%s: %s" % (r[0], r[1]) for r in missed))
    lines += ["", "THOUGHT OF AND NOT PLANTED:"]
    lines += ["  %s: %s" % pair for pair in NOT_PLANTED]
    same = files_sum() == before
    lines += ["", "Every file of the skill was read before and after, and a checksum taken of them all: %s." % ("the same, so no bug was left in a real file" if same else "NOT THE SAME"),
              "", "This is a list somebody chose. It says these bugs are caught. It does not say the tests are complete."]
    if not only:
        with open(os.path.join(ATTEMPT, "logs", "planted-bugs.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
    print("\n".join(line for line in lines if not line.startswith("  caught")))
    return 0 if not missed and not unplanted and same else 1


if __name__ == "__main__":
    sys.exit(main())
