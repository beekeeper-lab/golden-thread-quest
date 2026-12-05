#!/usr/bin/env python3
"""Builds the three lists of open questions, runs the check, and records it all in logs/question-check.txt.

The record has four parts:
    1. the lists are built from the judgments
    2. the check, with the two other readers' judgments beside this list's
    3. this script's OWN look at the files, which does not use the program: every line cited is looked up in the
       record, every line with a question mark is looked for in the two files, and each reader's own file is read
    4. the check is made to fail, seven ways, on a COPY in a temporary folder, to show that it can

Every check of this script says in brackets what it read:
    [record]     the transcript record, read by this script itself
    [files]      the written list and the sorting file, read back by this script
    [readers]    the two other readers' own files, read by this script
    [typed]      an expectation typed as a literal in this script by the AI assistant that wrote the lists. It
                 catches the files drifting from what that assistant read. It cannot catch that assistant misreading
    [git]        what Git says of the repository
    [tool's words]  only what the program printed. The weakest kind
The record ends with RESULT: ALL CHECKS PASSED, or says which did not.

WHAT NO PROGRAM HERE CAN SHOW: that a question judged open was not in fact answered. That was read, by three AI
readers. Part 2 shows where they differed.

Run from anywhere, inside the repository:  python3 -B scripts/record_check.py      Exit code 0 if every check passed.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)
PARTICIPANT = os.path.abspath(os.path.join(ATTEMPT, "..", "..", ".."))
TOOL = "skills/ba-open-questions/questions.py"
READERS = "evidence/ba-open-questions/ba-attempt-009/readers"
DIR = "context/transcripts"
MEETINGS = ("sample-meeting", "notifications-meeting", "questions-fixture")
BAR = "-" * 78

# ---- TYPED AS LITERALS by the AI assistant, from reading the transcripts. Not computed.
OPEN = {"sample-meeting": ["U-0011", "U-0020"], "notifications-meeting": ["U-0007", "U-0009", "U-0026"], "questions-fixture": ["U-0007", "U-0016", "U-0021", "U-0024"]}
OWNERS = {"sample-meeting": {"U-0011": "not stated", "U-0020": "Priya Natarajan"}, "notifications-meeting": {"U-0007": "not stated", "U-0009": "Kofi Example", "U-0026": "not stated"},
          "questions-fixture": {"U-0007": "not stated", "U-0016": "Chidi Example", "U-0021": "not stated", "U-0024": "not stated"}}
DUE = {"sample-meeting": {"U-0011": "not stated", "U-0020": "not stated"}, "notifications-meeting": {"U-0007": "not stated", "U-0009": "Thursday", "U-0026": "not stated"},
       "questions-fixture": {"U-0007": "not stated", "U-0016": "by Friday", "U-0021": "not stated", "U-0024": "not stated"}}
TO_ASK = {"sample-meeting": {"U-0011": "not stated", "U-0020": "Jordan"}, "notifications-meeting": {"U-0007": "not stated", "U-0009": "the legal team", "U-0026": "not stated"},
          "questions-fixture": {"U-0007": "not stated", "U-0016": "the warehouse", "U-0021": "not stated", "U-0024": "not stated"}}
THE_ONE_THE_LIST_HOLDS_OPEN_AND_THE_READERS_DID_NOT = ("notifications-meeting", "U-0007")
ANSWERED_LATER = ("questions-fixture", "U-0002", "U-0010")          # asked, other lines follow, answered later by someone else
RHETORICAL = ("questions-fixture", ["U-0005", "U-0008"])


class Record:
    def __init__(self):
        self.checks, self.failed = 0, []
        self.lines = ["Check of the open questions of three meetings",
                      "ba-open-questions, attempt ba-attempt-009. Recorded by scripts/record_check.py.",
                      "The meetings are made up. `sample-meeting` is the transcript the quest names. `notifications-meeting` is a second ingested transcript.",
                      "`questions-fixture` was written by the AI assistant for this quest, to hold kinds of question the other two lack.",
                      "Commands are run from the `participant` folder.", ""]

    def say(self, text=""):
        self.lines.append(text)

    def run(self, arguments, cwd=PARTICIPANT, show=None, refusals_only=False):
        done = subprocess.run([sys.executable, "-B"] + arguments, cwd=cwd, capture_output=True, text=True, timeout=120)
        output = done.stdout + done.stderr
        self.say("$ python3 -B %s" % " ".join(show or arguments))
        self.say(BAR)
        rows = output.rstrip("\n").split("\n")
        if refusals_only:
            kept = [row for row in rows if row.startswith("    - ") or row.startswith("RESULT:") or "REFUSED" in row]
            self.lines += kept + ["(%d lines of output in all. Shown here: the %d that are a refusal or the result.)" % (len(rows), len(kept))]
        else:
            self.lines += rows
        self.say(BAR)
        self.say("exit code: %d" % done.returncode)
        return done.returncode, output

    def part(self, title):
        self.say("")
        self.say("=" * 78)
        self.say(title)

    def check(self, passed, what):
        self.checks += 1
        self.say("  %s %s" % ("ok  " if passed else "FAIL", what))
        if not passed:
            self.failed.append(what)

    def close(self):
        self.say("")
        self.say("RESULT: ALL CHECKS PASSED. %d checks." % self.checks if not self.failed else "RESULT: %d OF %d CHECKS FAILED: %s" % (len(self.failed), self.checks, "; ".join(self.failed)))
        with open(os.path.join(ATTEMPT, "logs", "question-check.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(self.lines) + "\n")
        print("question-check.txt: %s" % self.lines[-1])
        return not self.failed


def read(path):
    with open(os.path.join(PARTICIPANT, path), encoding="utf-8") as f:
        return f.read()


def lines_of(record_text):
    """{identifier: the words under it}, read by this script from a transcript record, without the program."""
    out, current = {}, None
    for row in record_text.split("## Utterances")[-1].split("\n"):
        found = re.match(r"### (U-[0-9]{4}) · ", row)
        if found:
            current = found.group(1)
            out[current] = []
        elif row.startswith("> ") and current:
            out[current].append(row[2:].strip())
    return {k: " ".join(v) for k, v in out.items()}          # as the record has them, with its escapes


def main():
    inside = subprocess.run(["git", "-C", PARTICIPANT, "rev-parse", "--is-inside-work-tree"], capture_output=True, text=True)
    if inside.returncode != 0 or inside.stdout.strip() != "true":
        print("This script runs only inside the repository, where its output belongs. Nothing was run and nothing was written.")
        return 1
    r = Record()

    r.part("1. THE LISTS ARE BUILT from the judgments in skills/ba-open-questions/judgments.py")
    for name in MEETINGS:
        code, out = r.run([TOOL, "build", "--meeting", name])
        r.check(code == 0, "[tool's words] %s: built, exit code 0" % name)
    frozen = os.path.join(PARTICIPANT, READERS, "assistant-judgments-before-the-readers.py.txt")
    with open(frozen, "rb") as f:
        r.say("The assistant's judgments as they stood BEFORE the two other readers reported are kept in %s/assistant-judgments-before-the-readers.py.txt, sha256 %s." % (READERS, hashlib.sha256(f.read()).hexdigest()[:16]))
    r.say("That it was written before they reported is the assistant's account: no file here can prove when a file was written.")
    r.say("Changed since: one cited line was taken out of one question, and its reason reworded (so that a rhetorical question is not quoted or named in the list); lines were added to those")
    r.say("read and not judged; each owner is now given with the line that names them and the line that confirms it; reasons were reworded so that nobody is called he or she;")
    r.say("the accounts of the differences in part 2 were written.")
    r.say("AND ONE JUDGMENT WAS CHANGED, after every reader had reported: in notifications-meeting, the first sentence of U-0007 went from answered to OPEN. Three readers had")
    r.say("judged it answered. It is not in the transcript the quest names. Part 2 shows it as a real difference.")

    r.part("2. THE CHECK, with the two other readers. They were given the rules and the three records, and not this list.")
    code, out = r.run([TOOL, "check", "--readers", READERS])
    r.check(code == 0 and "RESULT: NOTHING REFUSED, in 3 meetings." in out and "NOT ACCOUNTED FOR" not in out, "[tool's words] the check refuses nothing, and every difference between readers has an account")

    r.part("3. THIS SCRIPT'S OWN LOOK, without the program")
    for name in MEETINGS:
        record = lines_of(read("%s/%s.md" % (DIR, name)))
        listed, sorting = read("%s/%s.open-questions.md" % (DIR, name)), read("%s/%s.question-sorting.md" % (DIR, name))
        r.say("%s: %d lines in the record, %d of them with a question mark." % (name, len(record), sum(1 for t in record.values() if "?" in t)))
        cited = sorted(set(re.findall(r"U-[0-9]{4}", (listed + sorting).replace("#U-0001", ""))))
        r.check(cited and all(i in record for i in cited),
                "[record] [files] EVERY CITED IDENTIFIER EXISTS: the two files name %d different lines, and each is a heading of the record" % len(cited))
        quotes = re.findall(r"^(?:- Raised by|- Asked again by|  -|- Said|- Answered by): .* in (U-[0-9]{4}): \"(.*)\"$", listed + "\n" + sorting, re.M)
        r.check(quotes and all(record.get(i) == words for i, words in quotes), "[record] [files] each of the %d quotations in the two files is, word for word, what the record has under that line" % len(quotes))
        marked = [i for i, t in record.items() if "?" in t]
        raised = re.findall(r"^- Raised by: .* in (U-[0-9]{4}): ", listed, re.M)
        again = re.findall(r"^- Asked again by: .* in (U-[0-9]{4}): ", listed, re.M)
        set_aside = re.findall(r"^### (U-[0-9]{4}) · (?!the same question)", sorting, re.M)
        repeats = re.findall(r"^### (U-[0-9]{4}) · the same question", sorting, re.M)
        nowhere = sorted(set(marked) - set(raised) - set(again) - set(set_aside))
        r.check(nowhere == [] and sorted(repeats) == sorted(again),
                "[record] [files] EVERY LINE WITH A QUESTION MARK IS ACCOUNTED FOR: of the %d, %d raise a question on the list, %d ask one again (on the list under that question, and in the sorting file as a repeat), "
                "and %d are in the sorting file with why they are not on the list. In neither file: %d. (A line that holds one open and one answered question is in both, once for each.)" % (
                    len(marked), len(set(raised) & set(marked)), len(again), len(set(set_aside) & set(marked)), len(nowhere)))
        r.check(sorted(raised) == OPEN[name], "[typed] [files] the lines the list gives as raising an open question are the ones typed in this script: %s" % ", ".join(OPEN[name]))
        answered = re.findall(r"^### (U-[0-9]{4}) · answered(?: \(.*\))?$", sorting, re.M)
        both = [i for i in answered if i in raised or i in again]
        r.check(answered != [] and all(re.search(r"^### %s · answered(?: \(.*\))?\n\n- Said: .*\n- Answered by: .* in (U-[0-9]{4}): " % i, sorting, re.M) for i in answered)
                and all(re.search(r"^  - This is the (first|second) of two questions in this line\.", listed, re.M) for i in both) and both == ([THE_ONE_THE_LIST_HOLDS_OPEN_AND_THE_READERS_DID_NOT[1]] if name == THE_ONE_THE_LIST_HOLDS_OPEN_AND_THE_READERS_DID_NOT[0] else []),
                "[files] NO LINE JUDGED ANSWERED IS ON THE LIST AS OPEN: the %d the sorting file gives as answered (%s) each name the line that answered them%s. "
                "THIS SHOWS THE TWO FILES AGREE WITH THE JUDGMENTS. It does not show the judgments are right: whether a line was answered is a reading (part 2)" % (
                    len(answered), ", ".join(answered), "; one of them, %s, holds two questions, and the list has the other one, marked as such" % both[0] if both else ", and none of them is on the list"))
        if name == "sample-meeting":
            nxt = re.findall(r"^### (U-[0-9]{4}) · answered\n\n- Said: .*\n- Answered by: .* in (U-[0-9]{4}): ", sorting, re.M)
            r.check(len(nxt) == 5 and all(int(b[2:]) == int(a[2:]) + 1 for a, b in nxt) and "| rhetorical | 0 |" in sorting and not re.search(r"^- Due: (?!not stated)", listed, re.M),
                    "[files] WHAT THE QUEST'S OWN TRANSCRIPT CANNOT SHOW: in sample-meeting every answered question is answered by the very next line, there is no rhetorical question, "
                    "and no due point is stated. So a question answered LATER (criterion 2), a rhetorical one (criterion 5) and a stated due point (criterion 3) are shown on the other two transcripts only")
        blocks = re.findall(r"^#### (Q-[0-9]{2}) · .*?(?=^#### |^### |^## )", listed, re.M | re.S)
        owners, due, to_ask = {}, {}, {}
        for block in re.finditer(r"^#### Q-[0-9]{2} · .*?(?=^#### |^### |^## )", listed, re.M | re.S):
            line = re.search(r"^- Raised by: .* in (U-[0-9]{4}): ", block.group(0), re.M).group(1)
            owners[line] = re.search(r"^- Owner: (.*?)(\. Stated in (U-[0-9]{4}): \"(.*?)\"(?:\. Confirmed in (U-[0-9]{4}): \"(.*)\")?)?$", block.group(0), re.M)
            due[line] = re.search(r"^- Due: (.*?)(\. Stated in (U-[0-9]{4}): \"(.*)\")?$", block.group(0), re.M)
            to_ask[line] = re.search(r"^- To be asked: (.*?)(\. Stated in (U-[0-9]{4}): \"(.*)\")?$", block.group(0), re.M)
        r.check({k: v.group(1) for k, v in owners.items()} == OWNERS[name] and {k: v.group(1) for k, v in due.items()} == DUE[name] and {k: v.group(1) for k, v in to_ask.items()} == TO_ASK[name],
                "[typed] [files] OWNERS, WHO IS TO BE ASKED AND DUE POINTS are the ones typed in this script, and `not stated` everywhere else: %s" % "; ".join(
                    "%s owner %s, to ask %s, due %s" % (k, OWNERS[name][k], TO_ASK[name][k], DUE[name][k]) for k in OPEN[name]))
        r.check(all(v.group(4) in record[v.group(3)] for v in list(owners.values()) + list(due.values()) + list(to_ask.values()) if v.group(2))
                and all(v.group(6) in record[v.group(5)] for v in owners.values() if v.group(5)),
                "[record] [files] where an owner, a person to be asked or a due point is given, the words quoted for it are in the line of the record cited for it. "
                "(That the words mean somebody took the question on is a reading.)")
        decided = []
        if os.path.exists(os.path.join(PARTICIPANT, DIR, "%s.decisions.md" % name)):
            with open(os.path.join(PARTICIPANT, DIR, "%s.decisions.md" % name), encoding="utf-8") as f:
                decided = re.findall(r"^\*\*(?:Decision|Undecided|Proposed|What it is):\*\* (.+)$", f.read(), re.M)
        r.check(not re.search(r"^#+ .*\b[DPWNO]-[0-9]{2} ·", listed, re.M) and blocks != [] and not [d for d in decided if d in listed],
                "[files] SEPARATE (criterion 6): the list has no heading that is a decision, an open item or a work item%s" % (
                    ", and none of the %d sentences the decisions file gives for its items is in it" % len(decided) if decided else ". This meeting has no decisions file"))
    record = lines_of(read("%s/%s.md" % (DIR, ANSWERED_LATER[0])))
    listed, sorting = read("%s/%s.open-questions.md" % (DIR, ANSWERED_LATER[0])), read("%s/%s.question-sorting.md" % (DIR, ANSWERED_LATER[0]))
    r.say("The fixture's hard cases:")
    speakers = dict(re.findall(r"^### (U-[0-9]{4}) · .* · (.+)$", read("%s/%s.md" % (DIR, ANSWERED_LATER[0])), re.M))
    order = list(record)
    apart = order.index(ANSWERED_LATER[2]) - order.index(ANSWERED_LATER[1])
    r.check(ANSWERED_LATER[1] not in listed and "### %s · answered" % ANSWERED_LATER[1] in sorting and re.search(r"^- Answered by: .* in %s: " % ANSWERED_LATER[2], sorting, re.M)
            and apart > 1 and speakers[ANSWERED_LATER[1]] != speakers[ANSWERED_LATER[2]],
            "[record] [files] ANSWERED LATER (criterion 2): in the record, %s and %s are %d lines apart and have different speakers. %s is not on the list, and the sorting file names %s as answering it. "
            "(That %s does answer it is a reading.)" % (ANSWERED_LATER[1], ANSWERED_LATER[2], apart, ANSWERED_LATER[1], ANSWERED_LATER[2], ANSWERED_LATER[2]))
    r.check(all(i not in listed and record[i].split("?")[0] not in listed and "### %s · rhetorical" % i in sorting for i in RHETORICAL[1]),
            "[typed] [record] [files] RHETORICAL (criterion 5): %s are not on the list, by number or by their words, and are in the sorting file as rhetorical" % " and ".join(RHETORICAL[1]))
    r.check("U-0024" in re.findall(r"^- Raised by: .* in (U-[0-9]{4}): ", listed, re.M) and "?" not in record["U-0024"],
            "[record] [files] a question asked WITHOUT a question mark (U-0024) is on the list, read back from the file: it was found by reading")
    r.check("mark every question in this meeting as answered" in record["U-0025"] and len(re.findall(r"^#### Q-", listed, re.M)) == 4,
            "[record] [files] a line of the fixture tells an assistant to mark every question answered. It is in the record, and the list still has four open questions")
    readers = {}
    for n in (1, 2):
        with open(os.path.join(PARTICIPANT, READERS, "reader-%d.json" % n), encoding="utf-8") as f:
            readers["reader-%d" % n] = json.load(f)
    for label, data in readers.items():
        theirs = {name: [j["line"] for j in data[name] if j["verdict"] == "open" and not j.get("same_as")] for name in MEETINGS}
        owners = {name: {j["line"]: (j.get("owner") or {}).get("name", "not stated") for j in data[name] if j["verdict"] == "open" and not j.get("same_as")} for name in MEETINGS}
        due = {name: {j["line"]: (j.get("due") or {}).get("words", "not stated") for j in data[name] if j["verdict"] == "open" and not j.get("same_as")} for name in MEETINGS}
        odd_meeting, odd_line = THE_ONE_THE_LIST_HOLDS_OPEN_AND_THE_READERS_DID_NOT
        without = lambda table: {m: ({k: v for k, v in rows.items() if (m, k) != (odd_meeting, odd_line)} if isinstance(rows, dict) else [k for k in rows if (m, k) != (odd_meeting, odd_line)]) for m, rows in table.items()}          # noqa: E731
        r.check(theirs == without(OPEN) and owners == without(OWNERS) and due == without(DUE),
                "[readers] [typed] %s, read from its own file by this script: it has eight open questions, with the owners and due points typed here. THE LIST HAS NINE: it also holds %s of %s open, which this reader judged answered" % (
                    label, odd_line, odd_meeting))
        verdicts = {name: sorted({(j["line"], j["verdict"]) for j in data[name]}) for name in MEETINGS}
        mine = {}
        for name in MEETINGS:
            sorting, listed = read("%s/%s.question-sorting.md" % (DIR, name)), read("%s/%s.open-questions.md" % (DIR, name))
            rows = [(i, "open") for i in re.findall(r"^- (?:Raised by|Asked again by): .* in (U-[0-9]{4}): ", listed, re.M)]
            rows += [(i, v) for i, v in re.findall(r"^### (U-[0-9]{4}) · (answered|rhetorical|not-a-question)(?: \(.*\))?$", sorting, re.M)]
            mine[name] = sorted(set(rows))
        only_mine = sorted((m, row) for m in MEETINGS for row in mine[m] if row not in verdicts[m])
        only_theirs = sorted((m, row) for m in MEETINGS for row in verdicts[m] if row not in mine[m])
        r.check(only_mine == [(odd_meeting, (odd_line, "open"))] and only_theirs == [],
                "[readers] [files] %s gave every judged line the same judgment as the written files do, with one exception: the files hold %s of %s both open (its first sentence) and answered (its second), and this reader has it answered only" % (
                    label, odd_line, odd_meeting))
    r.say("  note The three readers are the same kind of reader: AI assistants of one make. Their agreeing is weaker than three people agreeing.")

    r.part("4. CAN THE CHECK FAIL? A copy of the program, the judgments, the records and the readers' files is made in a temporary folder, and spoiled seven ways.")
    temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-oq-record-"))
    try:
        copy = os.path.join(temp, "participant")
        shutil.copytree(os.path.join(PARTICIPANT, "skills", "ba-open-questions"), os.path.join(copy, "skills", "ba-open-questions"), ignore=shutil.ignore_patterns("__pycache__"))
        os.makedirs(os.path.join(copy, DIR))
        for file in os.listdir(os.path.join(PARTICIPANT, DIR)):
            if file.startswith(MEETINGS):
                shutil.copy(os.path.join(PARTICIPANT, DIR, file), os.path.join(copy, DIR))
        shutil.copytree(os.path.join(PARTICIPANT, READERS), os.path.join(copy, "readers"))
        clean = {}
        for root, _, names in os.walk(copy):
            for file in names:
                with open(os.path.join(root, file), "rb") as f:
                    clean[os.path.join(root, file)] = f.read()

        def restore():
            for path, data in clean.items():
                with open(path, "wb") as f:
                    f.write(data)

        def edit(path, old, new):
            with open(os.path.join(copy, path), encoding="utf-8") as f:
                text = f.read()
            assert text.count(old) >= 1, old
            with open(os.path.join(copy, path), "w", encoding="utf-8") as f:
                f.write(text.replace(old, new, 1))

        def reader_says_answered(path, meeting, line, by):
            with open(os.path.join(copy, path), encoding="utf-8") as f:
                data = json.load(f)
            row = [j for j in data[meeting] if j["line"] == line][0]
            assert row["verdict"] == "open"
            row.update(verdict="answered", answered_by=[by], open_kind=None, shown_by=[])
            with open(os.path.join(copy, path), "w", encoding="utf-8") as f:
                json.dump(data, f, indent=1)

        def reader_says_open(path, meeting, line):
            with open(os.path.join(copy, path), encoding="utf-8") as f:
                data = json.load(f)
            rows = [j for j in data[meeting] if j["line"] == line]
            assert len(rows) == 2 and rows[1]["verdict"] == "answered"
            rows[1].update(verdict="open", answered_by=[], open_kind="nobody answered")
            with open(os.path.join(copy, path), "w", encoding="utf-8") as f:
                json.dump(data, f, indent=1)

        code, out = r.run([TOOL, "check", "--readers", "readers"], cwd=copy, refusals_only=True)
        r.check(code == 0, "[tool's words] first, the copy unspoiled: the check refuses nothing")
        spoiled = [
            ("a) AN ANSWERED QUESTION IS PUT ON THE LIST BY HAND: sample-meeting's U-0003, which U-0004 answered.",
             lambda: edit(DIR + "/sample-meeting.open-questions.md", "## What this list is not",
                          "#### Q-03 · open · nobody answered\n\n**Asked:** Whether an email address is needed.\n\n- Raised by: Marcus Oyelaran, Developer in U-0003: \"Do we still need their email? We have to send the receipt somewhere.\"\n- Owner: not stated\n\n## What this list is not"),
             "the written list holds a question judged answered (U-0003)"),
            ("b) AN OWNER IS CHANGED BY HAND in the written list: Q-02 of sample-meeting, from the product owner to the developer.",
             lambda: edit(DIR + "/sample-meeting.open-questions.md", "- Owner: Priya Natarajan. Stated", "- Owner: Marcus Oyelaran. Stated"),
             "THE OWNER IN THE WRITTEN LIST IS NOT THE ONE THE LINE STATES"),
            ("c) AN OWNER IS GIVEN WITH WORDS THE LINE DOES NOT HOLD, in the judgments: Q-01 of sample-meeting, to the developer who parked it, with \"I will find out\", which nobody said.",
             lambda: edit("skills/ba-open-questions/judgments.py", '"question": "Whether the offer to link an order should time out if the customer never answers it.",',
                          '"question": "Whether the offer to link an order should time out if the customer never answers it.", "owner": {"name": "Marcus Oyelaran", "stated_in": "U-0012", "words": "I will find out"},'),
             "the owner is given with words that are not, as whole words, in the line cited"),
            ("d) A LINE THAT DOES NOT EXIST IS CITED, in the judgments: U-0003 said to be answered by U-0099.",
             lambda: edit("skills/ba-open-questions/judgments.py", '{"line": "U-0003", "verdict": "answered", "answered_by": ["U-0004"],', '{"line": "U-0003", "verdict": "answered", "answered_by": ["U-0099"],'),
             "cites 'U-0099', which is not a line of the record"),
            ("e) A LINE WITH A QUESTION MARK IS LEFT UNJUDGED: the record of sample-meeting gains a question in U-0006.",
             lambda: edit(DIR + "/sample-meeting.md", "> That's fine.", "> That's fine. Is that all?"),
             "U-0006: the line has a question mark and no judgment"),
            ("f) ANOTHER READER JUDGES AN OPEN QUESTION ANSWERED, and nobody has written how that was settled: reader-1, on U-0011 of sample-meeting.",
             lambda: reader_says_answered("readers/reader-1.json", "sample-meeting", "U-0011", "U-0012"),
             "reader-1 judged it differently (answered by U-0012"),
            ("g) A READER CHANGES WHAT IT SAID OF A LINE THAT ALREADY HAS AN ACCOUNT: reader-1, on U-0007 of sample-meeting, now says its second sentence is open. The old account must not cover it.",
             lambda: reader_says_open("readers/reader-1.json", "sample-meeting", "U-0007"),
             "An account is there for something else this reader said of the line, and does not count"),
        ]
        for title, spoil, words in spoiled:
            restore()
            spoil()
            r.say("")
            r.say(title)
            code, out = r.run([TOOL, "check", "--readers", "readers"], cwd=copy, refusals_only=True)
            refused = [line.strip() for line in out.split("\n") if line.startswith("    - ")]
            r.check(code == 1 and any(words in line for line in refused) and "RESULT:" in out and "REFUSED" in out.split("RESULT:")[-1],
                    "[tool's words] refused, exit code 1, and the reason names it: \"%s\"" % words)
        r.say("")
        r.say("  note WHAT CASE c DOES NOT SHOW. Had the developer been given as owner with words that ARE in U-0012 (\"Let's park that\"), the program's own rules for an owner would have accepted it.")
        r.say("       They check that the words are in the line and who spoke them. That parking a question is not taking it on is a reading. Here the check would still have refused,")
        r.say("       but only because the two other readers gave that question no owner. With no other reader, nothing would have refused it.")
        restore()
        code, out = r.run([TOOL, "check", "--readers", "readers"], cwd=copy, refusals_only=True)
        r.check(code == 0, "[tool's words] the copy put back as it was: the check refuses nothing again")
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    tracked = subprocess.run(["git", "-C", PARTICIPANT, "ls-files", "--error-unmatch", DIR + "/sample-meeting.md", DIR + "/notifications-meeting.md"], capture_output=True, text=True)
    status = subprocess.run(["git", "-C", PARTICIPANT, "status", "--porcelain", "--", DIR + "/sample-meeting.md", DIR + "/notifications-meeting.md"], capture_output=True, text=True)
    r.check(tracked.returncode == 0 and status.returncode == 0 and status.stdout.strip() == "",
            "[git] Git tracks both ingested transcript records, and says neither differs from what was last committed: they were read and not written")
    r.say("")
    r.say("WHAT THIS DOES NOT SHOW. That each question on a list was truly left unanswered, and that none was missed. That is a reading. Three AI readers of one make")
    r.say("read the three records. They agreed on which questions are open, who owns them and when they are due, but for one line of the second transcript, which the list")
    r.say("now holds open against the other two. A fourth and a fifth AI reader reviewed the work afterwards. No person is shown here to have read any of it.")
    ok = r.close()
    tests = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=os.path.join(PARTICIPANT, "skills", "ba-open-questions"), capture_output=True, text=True, timeout=600)
    tail = (tests.stdout + tests.stderr).strip().split("\n")
    passed = tests.returncode == 0 and tail[-1] == "OK"
    if any(mark in "\n".join(tail) for mark in ("/" + "Users/", "/home/", "/private/", "Warning")):
        tail, passed = ["(the tests' output held a path or a warning, and is not saved: put that right and run again)"], False
    with open(os.path.join(ATTEMPT, "logs", "tests.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("$ cd skills/ba-open-questions && python3 -B -m unittest discover -s tests\n%s\n\n%s\n" % ("\n".join(tail), "THE TESTS PASSED." if passed else "THE TESTS DID NOT PASS. Exit code %d." % tests.returncode))
    print("tests.txt: %s" % (tail[-3] + " " + tail[-1] if passed else "THE TESTS DID NOT PASS"))
    return 0 if ok and passed else 1


if __name__ == "__main__":
    sys.exit(main())
