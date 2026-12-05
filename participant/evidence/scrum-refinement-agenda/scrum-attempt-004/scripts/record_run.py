#!/usr/bin/env python3
"""Makes logs/agenda-run.txt and logs/tests.txt for scrum-refinement-agenda. Contacts nothing. Everything it
builds, it builds in a temporary folder; the only files it writes in the repository are those two logs.

Each check says in brackets what it read:
    [tool's words]  what agenda.py printed, or its exit code
    [bytes]         files compared byte for byte
    [backlog]       the backlog file, read by THIS script with its own few lines of code, not by agenda.py
    [agenda]        the saved agenda file, read back as text by this script
    [typed]         an expectation typed as a literal in this script by the AI assistant that wrote the backlog. It
                    catches the agenda drifting from what that assistant worked out. It cannot catch that assistant
                    being wrong about what the order should be

Run from anywhere:  python3 -B scripts/record_run.py
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)
PARTICIPANT = os.path.abspath(os.path.join(ATTEMPT, "..", "..", ".."))
TOOL = os.path.join("skills", "scrum-refinement-agenda", "agenda.py")
DIR = os.path.join("context", "scrum", "refinement")
BAR = "-" * 78

# Worked out by the assistant from the backlog and the four decisions, and typed here.
READY = ["RB-01", "RB-02", "RB-04", "RB-09", "RB-14", "RB-17", "RB-20"]
ORDER = ["RB-11", "RB-07", "RB-18", "RB-12", "RB-05", "RB-13", "RB-15", "RB-16", "RB-06", "RB-19", "RB-10", "RB-03", "RB-08"]
MINUTES = {"RB-11": 20, "RB-07": 10, "RB-18": 20, "RB-12": 10, "RB-05": 7, "RB-13": 5, "RB-15": 10, "RB-16": 17, "RB-06": 20, "RB-19": 15, "RB-10": 10, "RB-03": 19, "RB-08": 10}
ON = ORDER[:4]
FIRST_LOOK_ON = ["RB-18", "RB-11", "RB-07", "RB-12"]
PINNED_ON = ["RB-05", "RB-11", "RB-07", "RB-18"]
TIME_BOX = 60


class Record:
    def __init__(self):
        self.lines, self.checks, self.failed = [], 0, []

    def say(self, text=""):
        self.lines.append(text)

    def part(self, title):
        self.say("")
        self.say("=" * 78)
        self.say(title)

    def run(self, arguments, cwd=PARTICIPANT, show=None, last=None):
        done = subprocess.run([sys.executable, "-B"] + arguments, cwd=cwd, capture_output=True, text=True, timeout=120)
        output = done.stdout + done.stderr
        self.say("$ python3 -B %s" % " ".join(show or arguments))
        self.say(BAR)
        rows = output.rstrip("\n").split("\n")
        self.lines += rows if last is None else rows[-last:]
        self.say(BAR)
        self.say("exit code: %d" % done.returncode)
        return done.returncode, output

    def check(self, passed, what):
        self.checks += 1
        self.say("  %s %s" % ("ok  " if passed else "FAIL", what))
        if not passed:
            self.failed.append(what)


def read(path):
    with open(os.path.join(PARTICIPANT, path), encoding="utf-8") as f:
        return f.read()


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def fields_of(backlog_text):
    """{id: {field: value}} for the items, and {id: state} for the outside dependencies. This script's own reading."""
    items, outside, current, part = {}, {}, None, None
    for row in backlog_text.split("\n"):
        if row.startswith("## "):
            part, current = row.strip(), None
        elif row.startswith("### "):
            current = row[4:].split(" · ")[0]
            (items if part == "## Items" else outside)[current] = {}
        elif row.startswith("- ") and current and part in ("## Items", "## Outside dependencies"):
            name, _, value = row[2:].partition(": ")
            (items if part == "## Items" else outside)[current][name] = value.strip()
    return items, {k: v.get("state") for k, v in outside.items()}


KIND = {"waits_on": "blocked", "risk_level": "risk", "acceptance_criteria": "unclear", "open_questions": "unclear", "estimate_points": "size"}
KINDS = ["blocked", "risk", "unclear", "size"]


def unfinished(f, items, outside):
    """What the item waits on that is not done, as the agenda words it. This script's own reading."""
    if f.get("waits_on") in (None, "none"):
        return []
    return ["%s (%s)" % (w.strip(), "still in the backlog" if w.strip() in items else "not done") for w in f["waits_on"].split(",") if w.strip() in items or outside.get(w.strip()) != "done"]


def value_of(signal, f, items, outside):
    """The value the agenda should give with a reason, worked out by this script from the backlog's fields."""
    if signal not in f:
        return "not recorded"
    if signal == "waits_on":
        return ", ".join(unfinished(f, items, outside))
    if signal == "risk_level":
        return "%s, %s" % (f["risk_level"], "not recorded" if "risk_mitigation" not in f else "none")
    return f[signal]


def failures(f, items, outside):
    """This script's own version of the five conditions, in a few lines, to compare with what the agenda says.
    It shares no code with agenda.py. It was written by the same assistant, from the same decisions."""
    out = []
    if not f.get("acceptance_criteria", "").isdigit() or int(f["acceptance_criteria"]) < 2:
        out.append("acceptance_criteria")
    if f.get("open_questions") != "0":
        out.append("open_questions")
    waits = f.get("waits_on")
    if waits is None or (waits != "none" and any(w.strip() in items or outside.get(w.strip()) != "done" for w in waits.split(","))):
        out.append("waits_on")
    try:
        if float(f["estimate_points"]) > 8:
            out.append("estimate_points")
    except (KeyError, ValueError):
        out.append("estimate_points")
    if "risk_level" not in f or (f["risk_level"] != "low" and f.get("risk_mitigation", "none") == "none"):
        out.append("risk_level")
    return out


def table(agenda_text):
    return re.findall(r"^\| [0-9]+ \| ([A-Z]+-[0-9]+)(?: \(pinned\))? \| ([a-z]+) \| ([0-9]+) \| ([0-9]+) \| ([0-9]+) \|$", agenda_text, re.M)


def main():
    r = Record()
    r.say("Run record: the refinement agenda")
    r.say("scrum-refinement-agenda, attempt scrum-attempt-004. Made by scripts/record_run.py. Nothing here contacts anything.")
    r.say("")
    r.say("The backlog is made up. The program counts and compares the fields recorded on each item. It does not read")
    r.say("descriptions, and it believes the fields. The labels in brackets say what each check read; the script's first")
    r.say("lines explain them.")
    temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-ra-record-"))
    kept = [os.path.join(PARTICIPANT, DIR, name) for name in ("backlog.md", "agenda.md", "agenda-pinned.md", "pins.md")]
    before_all = [sha(path) for path in kept]
    try:
        backlog = os.path.join(DIR, "backlog.md")
        one, two = os.path.join(temp, "run-1.md"), os.path.join(temp, "run-2.md")

        r.part("1. THE AGENDA IS GENERATED TWICE, into two new files in a temporary folder")
        code1, out1 = r.run([TOOL, "build", "--backlog", backlog, "--out", one], show=[TOOL, "build", "--backlog", backlog, "--out", "(temporary)/run-1.md"])
        code2, out2 = r.run([TOOL, "build", "--backlog", backlog, "--out", two], show=[TOOL, "build", "--backlog", backlog, "--out", "(temporary)/run-2.md"])
        r.say("sha256 of run-1.md, worked out by this script: %s" % sha(one))
        r.say("sha256 of run-2.md, worked out by this script: %s" % sha(two))
        r.say("sha256 of the saved %s:      %s" % (os.path.join(DIR, "agenda.md"), sha(os.path.join(PARTICIPANT, DIR, "agenda.md"))))
        r.check(code1 == 0 and code2 == 0 and sha(one) == sha(two), "[bytes] THE TWO RUNS GAVE THE SAME FILE, byte for byte, so the same order (criterion 6)")
        r.check(out1 == out2 and "Agenda sha256: %s" % sha(one) in out1, "[tool's words] [bytes] the two runs printed the same words, and the checksum the tool printed is the file's")
        r.check(sha(one) == sha(os.path.join(PARTICIPANT, DIR, "agenda.md")), "[bytes] the saved agenda.md is that same file")
        with open(one, encoding="utf-8") as f:
            agenda = f.read()
        rows = table(agenda)
        r.check([row[0] for row in rows] == ON, "[agenda] [typed] the order on the agenda is the one typed in this script: %s" % ", ".join(ON))
        r.check(re.findall(r"^  [0-9]+\. ([A-Z]+-[0-9]+)", out1, re.M) == [row[0] for row in rows]
                and "Ready and left off: %d. Needing refinement: %d." % (len(READY), len(ORDER)) in out1 and "On the agenda: %d, using %d minutes. Left out for lack of time: %d." % (
                    len(rows), sum(int(row[3]) for row in rows), len(ORDER) - len(rows)) in out1,
                "[tool's words] [agenda] [typed] what the tool printed above agrees with the file: the same order, and the counts typed in this script")

        r.part("2. THE ITEMS EXCLUDED AS READY")
        code, out = r.run([TOOL, "ready", "--backlog", backlog])
        said_ready = re.findall(r"^  ([A-Z]+-[0-9]+)  ", out, re.M)
        r.check(code == 0 and said_ready == READY, "[tool's words] [typed] the items the tool calls ready are the seven typed in this script")
        items, outside = fields_of(read(backlog))
        mine = {i: failures(f, items, outside) for i, f in items.items()}
        r.check(sorted(i for i, f in mine.items() if not f) == READY,
                "[backlog] THIS SCRIPT'S OWN READING of the five conditions, from the backlog's fields, gives the same seven as ready (criterion 4)")
        listed_ready = re.findall(r"^- ([A-Z]+-[0-9]+) · ", agenda.split("## Left off: ready")[1], re.M)
        r.check(listed_ready == READY and not set(READY) & {row[0] for row in rows}, "[agenda] [typed] the agenda lists those seven under \"Left off: ready\", and none of them is on it")

        r.part("3. THIS SCRIPT'S OWN LOOK AT THE AGENDA, without the program. It reads run-1.md, which part 1 showed to be the saved agenda.md.")
        left_part = agenda.split("## Left out: not enough time")[1].split("## Left off: ready")[0]
        left = re.findall(r"^- ([A-Z]+-[0-9]+) · .*? ([0-9]+) minutes\. ", left_part, re.M)
        left_rows = {m.group(1): m for m in re.finditer(r"^- ([A-Z]+-[0-9]+) · .*?\. Number ([0-9]+) of the items needing refinement\. ([0-9]+) minutes\. Worst reason `([a-z]+)`\. Planned for (next sprint|later)\. Reasons: (.+)\.$", left_part, re.M)}
        on = [row[0] for row in rows]
        r.say("The backlog has %d items. On the agenda: %d. Left out for lack of time: %d. Left off as ready: %d." % (len(items), len(on), len(left), len(listed_ready)))
        r.check(len(items) >= 15 and sorted(on + [i for i, _ in left] + listed_ready) == sorted(items) and len(set(on + [i for i, _ in left] + listed_ready)) == len(items),
                "[backlog] [agenda] every item of the backlog is in exactly one of the three lists, and the backlog has at least fifteen")
        blocks = {i: agenda.split("### %d. %s · " % (n, i))[1].split("\n### ")[0].split("\n## ")[0] for n, i in enumerate(on, 1)}
        reasons = {i: re.findall(r"^  - (.+?)\. Signal `([a-z_, ]+)` is (.+?)\. Ready needs: (.+?)\. \(`([a-z]+)`\)$", b, re.M) for i, b in blocks.items()}
        r.check(all(len(v) >= 1 for v in reasons.values()), "[agenda] EACH ITEM ON THE AGENDA LISTS AT LEAST ONE REASON (criterion 1): %s" % ", ".join("%s %d" % (i, len(reasons[i])) for i in on))
        r.check(all(sorted(s.split(", ")[0] for _, s, _, _, _ in reasons[i]) == sorted(mine[i]) and all(KIND[s.split(", ")[0]] == kind for _, s, _, _, kind in reasons[i]) for i in on),
                "[backlog] [agenda] EACH REASON NAMES A RECORDED SIGNAL (criterion 2), and for each item on the agenda they are exactly the conditions this script's own reading says it fails, each under its kind")
        r.check(all(value == value_of(signal.split(", ")[0], items[i], items, outside) for i in on for _, signal, value, _, _ in reasons[i]),
                "[backlog] [agenda] the value given with each reason is the value this script works out from the backlog: the number recorded, every unfinished thing waited on with its state, the risk level and that no mitigation is written")
        worst = {i: [k for k in KINDS if k in {KIND[c] for c in mine[i]}][0] for i in mine if mine[i]}

        def all_signals(i):
            f, done = items[i], dict(w.rsplit(" (", 1) for w in unfinished(items[i], items, outside))
            waits = "not recorded" if "waits_on" not in f else "none" if f["waits_on"] == "none" else ", ".join("%s (%s" % (w.strip(), done.get(w.strip(), "done)")) for w in f["waits_on"].split(","))
            mitigation = "not recorded" if "risk_mitigation" not in f else "none" if f["risk_mitigation"] == "none" else "written down"
            return "- Every signal recorded for it: `acceptance_criteria` %s; `open_questions` %s; `waits_on` %s; `estimate_points` %s; `risk_level` %s; `risk_mitigation` %s." % (
                f.get("acceptance_criteria", "not recorded"), f.get("open_questions", "not recorded"), waits, f.get("estimate_points", "not recorded"), f.get("risk_level", "not recorded"), mitigation)

        r.check(all("- What put it in this position: `planned_for` is %s; its worst reason is `%s`; it has %d reason%s; `position` is %s." % (
                    items[i]["planned_for"], worst[i], len(mine[i]), "" if len(mine[i]) == 1 else "s", items[i]["position"]) in blocks[i].split("\n") and all_signals(i) in blocks[i].split("\n") for i in on),
                "[backlog] [agenda] EACH ITEM SHOWS THE VALUES THAT PUT IT IN ITS POSITION (criterion 7): planned_for, the worst reason, the number of reasons and position, and the line of every signal, "
                "each whole line built by this script from the backlog and found in the agenda")
        r.check(all(w in agenda for w in ("## The readiness standard", "1. `acceptance_criteria` is at least 2.", "2. `open_questions` is 0.", "3. Everything in `waits_on` is done.",
                                          "4. `estimate_points` is a number, and is 8 or less.", "5. `risk_level` is low, or `risk_mitigation` is written down.",
                                          "## The order and its weighting", "1. `planned_for`: items planned for the next sprint come before items planned for later.",
                                          "2. The worst reason the item has, in this fixed order: `blocked` (waits on something that is not done), then `risk` (a risk with no mitigation written down), "
                                          "then `unclear` (too few acceptance criteria, or open questions), then `size` (too big, or no estimate).",
                                          "3. The number of reasons, more first.", "4. `position` in the backlog, lower first.")),
                "[agenda] THE ORDER AND ITS WEIGHTING ARE STATED (criterion 3): the four comparisons, the whole order of the kinds of reason, and the five conditions of the standard are in the file, word for word")
        key = lambda i: (0 if items[i]["planned_for"] == "next sprint" else 1, KINDS.index(worst[i]), -len(mine[i]), int(items[i]["position"]))          # noqa: E731
        r.check(sorted(worst, key=key) == on + [i for i, _ in left],
                "[backlog] [agenda] THE STATED ORDER IS THE ONE USED: this script sorted the thirteen items by the four stated comparisons, from its own reading of the backlog, and got the agenda's order followed by the left-out list's")
        whole = on + [i for i, _ in left]
        r.check(whole == ORDER, "[agenda] [typed] the whole order, the agenda and then the items left out, is the one typed in this script")
        got_minutes = {row[0]: int(row[3]) for row in rows}
        got_minutes.update({i: int(m) for i, m in left})
        r.check(got_minutes == MINUTES, "[agenda] [typed] each item's minutes are the ones typed in this script")
        used = sum(int(row[3]) for row in rows)
        r.check("- time_box_minutes: %d" % TIME_BOX in agenda and used <= TIME_BOX and int(rows[-1][4]) == used and used + int(left[0][1]) > TIME_BOX,
                "[agenda] [typed] IT FITS THE STATED TIME BOX (criterion 5): the minutes on the agenda add up to %d of %d, the last running total is that sum, and the first item left out needs %s, which would not fit" % (used, TIME_BOX, left[0][1]))
        left_ok = len(left_rows) == len(left) == len(ORDER) - len(ON)
        for n, (i, _) in enumerate(left, len(on) + 1):
            m = left_rows.get(i)
            want = "; ".join("`%s` is %s" % ("risk_level, risk_mitigation" if c == "risk_level" and "risk_level" in items[i] else c, value_of(c, items[i], items, outside))
                             for c in sorted(mine[i], key=lambda c: (KINDS.index(KIND[c]), ["acceptance_criteria", "open_questions"].index(c) if KIND[c] == "unclear" else 0)))
            left_ok = left_ok and m is not None and int(m.group(2)) == n and m.group(4) == worst[i] and m.group(5) == items[i]["planned_for"] and m.group(6) == want
        r.check(left_ok, "[backlog] [agenda] [typed] IT SAYS WHAT WAS LEFT OUT (criterion 5): %d items, the number typed here, each with its place, its worst reason, when it is planned for and its reasons "
                         "with their values, all as this script works them out from the backlog" % len(left))
        r.say("  note The minutes are a fixed rule that was chosen. Nothing here shows that an item needs the minutes it is given.")

        r.part("4. A SECOND LOOK MOVED ONE ITEM. The first agenda is kept in first-look/, with the backlog it was made from.")
        first_backlog, first_agenda = os.path.join(ATTEMPT, "first-look", "backlog-first-look.md"), os.path.join(ATTEMPT, "first-look", "agenda-first-look.md")
        again = os.path.join(temp, "first-again.md")
        code, out = r.run([TOOL, "build", "--backlog", first_backlog, "--out", again], show=[TOOL, "build", "--backlog", "(attempt)/first-look/backlog-first-look.md", "--out", "(temporary)/first-again.md"])
        r.check(code == 0 and sha(again) == sha(first_agenda), "[bytes] the saved first agenda is what the program gives today for the first backlog")
        with open(first_backlog, encoding="utf-8") as f:
            then = f.read().split("\n")
        now = read(backlog).split("\n")
        changed = [(a, b) for a, b in zip(then, now) if a != b]
        r.say("Lines that differ between the first backlog and the one handed in: %d." % len(changed))
        for a, b in changed:
            r.say("    was:  %s" % a)
            r.say("    now:  %s" % b)
        with open(first_agenda, encoding="utf-8") as f:
            first_on = [row[0] for row in table(f.read())]
        where = [n for n, (a, b) in enumerate(zip(then, now)) if a != b]
        owner = [row for row in now[:where[0]] if row.startswith("### ")][-1] if where else ""
        r.check(len(then) == len(now) and changed == [("- waits_on: DEP-01", "- waits_on: none")] and owner.startswith("### RB-18 · ") and first_on == FIRST_LOOK_ON and on == ON,
                "[bytes] [agenda] [typed] one line of one item changed (RB-18 no longer waits on DEP-01), and RB-18 moved from first to third: %s became %s" % (", ".join(first_on), ", ".join(on)))
        r.say("  note Why that line was wrong is in PROOF.md. This shows the move and its one cause. It also shows that one wrong field put the wrong item first.")

        r.part("5. A PINNED ITEM, and its effect on the rest (a stretch goal)")
        pinned = os.path.join(temp, "pinned.md")
        code, out = r.run([TOOL, "build", "--backlog", backlog, "--pins", os.path.join(DIR, "pins.md"), "--out", pinned],
                          show=[TOOL, "build", "--backlog", backlog, "--pins", os.path.join(DIR, "pins.md"), "--out", "(temporary)/pinned.md"])
        with open(pinned, encoding="utf-8") as f:
            pinned_text = f.read()
        for row in pinned_text.split("## What the pins changed")[1].strip().split("\n"):
            r.say("    " + row)
        r.check(code == 0 and sha(pinned) == sha(os.path.join(PARTICIPANT, DIR, "agenda-pinned.md")) and [row[0] for row in table(pinned_text)] == PINNED_ON
                and "- PUSHED OUT of the time box by the pins: RB-12." in pinned_text and "Without the pin it would be number 5 of the items needing refinement." in pinned_text,
                "[bytes] [agenda] [typed] RB-05 is first because it is pinned, it says it would have been fifth, RB-12 is pushed out of the time box, and the saved agenda-pinned.md is this file")

        r.part("6. WHAT THE PROGRAM REFUSES, AND THAT ONE FIELD MOVES AN ITEM. All on copies in the temporary folder.")
        copy = os.path.join(temp, "copy.md")

        def spoiled(old, new, more=()):
            text = read(backlog)
            assert text.count(old) == 1, old
            with open(copy, "w", encoding="utf-8") as f:
                f.write(text.replace(old, new))
            out_path = os.path.join(temp, "spoiled.md")
            if os.path.exists(out_path):
                os.remove(out_path)
            done = subprocess.run([sys.executable, "-B", TOOL, "build", "--backlog", copy, "--out", out_path] + list(more), cwd=PARTICIPANT, capture_output=True, text=True, timeout=120)
            return done.returncode, done.stdout + done.stderr, out_path

        for title, old, new, words in (
                ("a) Two items are given the same position.", "- position: 12\n", "- position: 11\n", "position 11 is also the position of RB-11"),
                ("b) An item waits on something the backlog does not have.", "- waits_on: DEP-03", "- waits_on: DEP-33", "waits_on names 'DEP-33'"),
                ("c) A count is written as a word.", "- acceptance_criteria: 0", "- acceptance_criteria: none yet", "acceptance_criteria is 'none yet', which is not a whole number"),
                ("d) A field's name is misspelled.", "- risk_level: high\n- risk_mitigation: none\n\nA wrong limit", "- risk: high\n- risk_mitigation: none\n\nA wrong limit", "has a field called 'risk'"),
                ("e) A title tries to carry Markdown into the agenda.", "### RB-12 · Rate limit the login form", "### RB-12 · Rate limit | **first** `on the agenda`", "a heading is not `### ID · Title`")):
            code, out, out_path = spoiled(old, new)
            r.say("%s" % title)
            r.say("    %s" % out.strip().split("\n")[-1].replace(temp, "(temporary)"))
            r.check(code == 1 and words in out and not os.path.exists(out_path), "[tool's words] refused, exit code 1, no agenda written, and the reason names it: \"%s\"" % words)
        with open(os.path.join(temp, "pin-ready.md"), "w", encoding="utf-8") as f:
            f.write("- RB-01: We would like to talk about it\n")
        code, out, out_path = spoiled("# Refinement backlog (made up)", "# Refinement backlog (made up) ", more=["--pins", os.path.join(temp, "pin-ready.md")])
        r.say("f) A ready item is pinned.")
        r.say("    %s" % out.strip().split("\n")[-1])
        r.check(code == 1 and "RB-01 is pinned and meets the readiness standard" in out and not os.path.exists(out_path), "[tool's words] refused: a ready item is not put on a refinement agenda")
        before = sha(os.path.join(PARTICIPANT, backlog))
        done = subprocess.run([sys.executable, "-B", TOOL, "build", "--backlog", backlog, "--out", backlog], cwd=PARTICIPANT, capture_output=True, text=True, timeout=120)
        r.say("g) The agenda is to be written over the backlog itself.")
        r.say("    %s" % (done.stdout + done.stderr).strip().split("\n")[-1])
        r.check(done.returncode == 1 and "--out is a file this run reads" in done.stdout and sha(os.path.join(PARTICIPANT, backlog)) == before,
                "[tool's words] [bytes] refused, and the backlog has the checksum it had before the attempt")
        code, out, out_path = spoiled("- waits_on: DEP-03", "- waits_on: none")
        with open(out_path, encoding="utf-8") as f:
            moved = [row[0] for row in table(f.read())]
        r.say("h) ONE FIELD CHANGED: RB-11 no longer waits on DEP-03. The agenda becomes: %s." % ", ".join(moved))
        r.check(code == 0 and moved != ON and moved[0] == "RB-07" and "RB-11" in moved, "[agenda] the order follows the field: RB-11 is no longer first, and RB-07, which still waits on something, is")
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    r.say("")
    r.check([sha(path) for path in kept] == before_all and sorted(os.listdir(os.path.join(PARTICIPANT, DIR))) == ["agenda-pinned.md", "agenda.md", "backlog.md", "pins.md"],
            "[bytes] the four files in %s have the checksums they had when this record began, and the folder holds no other file: this record wrote nothing there" % DIR)
    r.say("")
    r.say("WHAT THIS DOES NOT SHOW. That the fields in the backlog are right: section 4 is a case where one was not. That this")
    r.say("order is the right one for a team: it was chosen. That any item needs the minutes it is given. No person other than")
    r.say("the participant is shown here to have read any of it.")
    r.say("")
    r.say("RESULT: ALL CHECKS PASSED. %d checks." % r.checks if not r.failed else "RESULT: %d OF %d CHECKS FAILED: %s" % (len(r.failed), r.checks, "; ".join(r.failed)))
    os.makedirs(os.path.join(ATTEMPT, "logs"), exist_ok=True)
    with open(os.path.join(ATTEMPT, "logs", "agenda-run.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(r.lines) + "\n")
    tests = subprocess.run([sys.executable, "-B", "-W", "error::ResourceWarning", "-m", "unittest", "discover", "-s", "tests"],
                           cwd=os.path.join(PARTICIPANT, "skills", "scrum-refinement-agenda"), capture_output=True, text=True, timeout=600)
    tail = (tests.stdout + tests.stderr).strip().split("\n")
    passed = tests.returncode == 0 and tail[-1] == "OK"
    if any(mark in "\n".join(tail) for mark in ("/" + "Users/", "/home/", "/private/", "Warning")):
        tail, passed = ["(the tests' output held a path or a warning, and is not saved: put that right and run again)"], False
    with open(os.path.join(ATTEMPT, "logs", "tests.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("$ cd skills/scrum-refinement-agenda && python3 -B -W error::ResourceWarning -m unittest discover -s tests\n" + "\n".join(tail) + "\n\n" + ("THE TESTS PASSED.\n" if passed else "THE TESTS DID NOT PASS.\n"))
    print("agenda-run.txt: %s" % r.lines[-1])
    print("tests.txt: %s" % " ".join(tail[-3:]))
    return 0 if not r.failed and passed else 1


if __name__ == "__main__":
    sys.exit(main())
