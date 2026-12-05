#!/usr/bin/env python3
"""Makes the record of the planning run: logs/plan-run.txt. Every item and commitment it reads is made up. Nothing is contacted.

    python3 -B record_evidence.py            runs the tool in a temporary folder, checks, and writes the record
    python3 -B record_evidence.py --dry      the same, printed and not written

It runs the tool on READ-ONLY COPIES of the two inputs files under context/plan, in a temporary folder, and compares
what comes out with the plans kept in context/plan. It changes none of those files.

Each check says in square brackets what it read:
    [by hand]        a number or an answer typed into this script by its writer (the AI assistant), worked out from the
                     inputs before the tool was written. "By hand" here always means: not by the tool
    [by hand, afterwards]  the same, but worked out after a reader showed the tool's first answer was wrong
    [inputs file]    read out of an inputs file by this script
    [second sum]     worked out again by this script's own code below, minute by minute. It imports nothing from the tool
    [plan file]      read out of a plan the tool wrote, from the tables a person reads
    [plan record]    read out of the small .plan.json the tool wrote beside a plan
    [tool's words]   what the tool printed
    [another run]    the tool run again by this script on changed inputs, to see whether something a plan SAID is so
    [the folder]     what is on the disk before and after
    [tool's source]  the text of plan.py, searched by this script
"""
import contextlib
import hashlib
import io
import json
import math
import os
import re
import shutil
import stat
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)
PARTICIPANT = os.path.abspath(os.path.join(ATTEMPT, "..", "..", ".."))
CONTEXT = os.path.join(PARTICIPANT, "context", "plan")
SKILL = os.path.join(PARTICIPANT, "skills", "context-daily-plan")
KEPT = ("inputs.md", "inputs-less-capacity.md", "daily-plan.md", "daily-plan.plan.json", "daily-plan-less-capacity.md", "daily-plan-less-capacity.plan.json")

# Typed in by hand from inputs.md, before the tool was written. Day 09:00 to 15:00. Stand-up 09:30-10:00, planning
# meeting 11:30-12:30, lunch 12:30-13:00. 10% of each gap held back, rounded up.
BY_HAND_GAPS = (("09:00", "09:30", 30, 3, 27), ("10:00", "11:30", 90, 9, 81), ("13:00", "15:00", 120, 12, 108))
BY_HAND_SCHEDULE = (("W-04", "09:00", "09:27", 27), ("W-01", "10:00", "11:00", 60), ("W-07", "11:00", "11:20", 20),
                    ("W-03", "13:00", "13:30", 30), ("W-04", "13:30", "14:48", 78))
BY_HAND_LEFT_OUT = (("W-02", 12), ("W-06", 4), ("W-08", 14))            # the item, and by how many minutes it was short
BY_HAND_NO_ESTIMATE = ("W-05",)
# Worked out by hand AFTER the first independent reader showed the tool's first answer here (all three) was wrong.
# Which single commitment, taken out, lets W-02 (120, rank 2) into a plan of the whole day made again. Without the stand-up or the
# planning meeting, W-01 (rank 1) takes the opened gap first. Without lunch the last gap is 12:30-15:00: 135 plannable.
BY_HAND_MOVE = ("Lunch",)
BY_HAND_CARRIED = {"W-04": 30}
# The same day with a customer call 10:00-11:00 added. Gaps 30, 30, 120.
BY_HAND_LESS_GAPS = (("09:00", "09:30", 30, 3, 27), ("11:00", "11:30", 30, 3, 27), ("13:00", "15:00", 120, 12, 108))
BY_HAND_LESS_SCHEDULE = (("W-04", "09:00", "09:27", 27), ("W-04", "11:00", "11:27", 27), ("W-01", "13:00", "14:00", 60), ("W-03", "14:00", "14:30", 30))
BY_HAND_LESS_LEFT_OUT = ("W-02", "W-06", "W-07", "W-08")
BY_HAND_LESS_CARRIED = {"W-04": 81}
# The day made shorter and shorter, for section E: the time the working day ends.
LADDER = ("14:00", "13:00", "11:00", "09:40", "09:20")

OUT = []
CHECKS = [0, 0]


def say(text=""):
    OUT.append(text)


def check(read, label, ok):
    CHECKS[0] += 1
    CHECKS[1] += not ok
    say("  %2d. [%s] %s: %s" % (CHECKS[0], read, label, "yes" if ok else "NO  <-- FAILED"))


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def tool(plan, *argv):
    """Runs the tool as a person would, and records the command and every line it printed."""
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        code = plan.main(list(argv))
    say("  $ plan.py %s" % " ".join(os.path.basename(a) if os.sep in a else a for a in argv))
    for line in said.getvalue().rstrip("\n").split("\n"):
        say("  | %s" % line)
    say("  exit code %d" % code)
    say()
    return code, said.getvalue()


# ---------------------------------------------------------------- this script's own reading and its second sum


def t(text):
    return int(text[:2]) * 60 + int(text[3:])


def hhmm(minutes):
    return "%02d:%02d" % divmod(minutes, 60)


def inputs_of(text):
    """(the day, the items) as written in an inputs file: the two json blocks, read by this script."""
    found = {}
    for block in re.findall(r"(?ms)^```json\n(.*?)\n```$", text):
        data = json.loads(block)
        found[data["kind"]] = data
    return found["day"], found["work"]["items"]


def second_gaps(day):
    """This script's own working of the day, minute by minute: [(start, end, length, held, plannable)], and the minutes work may use."""
    busy = set()
    for c in day["commitments"]:
        busy.update(range(t(c["start"]), t(c["end"])))
    gaps, usable, at, end = [], set(), t(day["start"]), t(day["end"])
    while at < end:
        if at in busy:
            at += 1
            continue
        stop = at
        while stop < end and stop not in busy:
            stop += 1
        held = math.ceil((stop - at) * day["buffer_percent"] / 100)
        gaps.append((hhmm(at), hhmm(stop), stop - at, held, stop - at - held))
        usable.update(range(at, stop - held))
        at = stop
    return gaps, usable


def section(text, number):
    found = re.search(r"(?ms)^## %d\. .*?(?=^## |\Z)" % number, text)
    return found.group(0) if found else ""


def work_rows(text):
    return [(i, a, b, int(m)) for a, b, m, i in re.findall(r"(?m)^\| (\d\d:\d\d) to (\d\d:\d\d) \| (\d+) \| \*\*([^*]+)\*\* ", section(text, 3))]


def all_rows(text):
    return [(a, b, int(m)) for a, b, m in re.findall(r"(?m)^\| (\d\d:\d\d) to (\d\d:\d\d) \| (\d+) \|", section(text, 3))]


def gap_rows(text):
    """[(start, end, length, held, plannable, scheduled, unused)] from the capacity table."""
    rows = re.findall(r"(?m)^\| \d+ \| (\d\d:\d\d) to (\d\d:\d\d) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \|$", section(text, 1))
    return [(a, b) + tuple(int(n) for n in rest) for a, b, *rest in rows]


def ids_in(text, number):
    return re.findall(r"(?m)^\| \d+ \| \*\*([^*]+)\*\* ", section(text, number))


def reason_for(text, rid):
    found = re.search(r"(?m)^\| \d+ \| \*\*%s\*\* [^|]*\| \d+ \| (.*) \|$" % re.escape(rid), section(text, 4))
    return found.group(1) if found else ""


def carried_in(text):
    return {i: int(m) for i, m in re.findall(r"(?m)^- \*\*([^*]+)\*\* .*\*\*(\d+) minutes? carried\*\*", section(text, 6))}


def inside(text, usable):
    """Every minute of scheduled work is a minute work may use, and no minute is used twice."""
    taken = set()
    for _, a, b, m in work_rows(text):
        span = set(range(t(a), t(b)))
        if len(span) != m or not span <= usable or span & taken:
            return False
        taken |= span
    return True


def table(rows, head):
    say("    | %s |" % " | ".join(head))
    for row in rows:
        say("    | %s |" % " | ".join(str(c) for c in row))


def main():
    if sys.argv[1:] not in ([], ["--dry"]):
        print("usage: record_evidence.py [--dry]. Nothing was run and nothing was written.")
        return 2
    dry = sys.argv[1:] == ["--dry"]
    sys.dont_write_bytecode = True
    sys.path.insert(0, SKILL)
    import plan                                                       # the tool under test: run, never copied from
    kept_before = {name: sha(os.path.join(CONTEXT, name)) for name in sorted(os.listdir(CONTEXT)) if os.path.isfile(os.path.join(CONTEXT, name))}
    folder = tempfile.mkdtemp(prefix="gtq-plan-run-")
    try:
        for name in ("inputs.md", "inputs-less-capacity.md"):
            shutil.copy(os.path.join(CONTEXT, name), os.path.join(folder, name))
            os.chmod(os.path.join(folder, name), stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
        at = lambda name: os.path.join(folder, name)                   # noqa: E731
        inputs_sha = {name: sha(at(name)) for name in ("inputs.md", "inputs-less-capacity.md")}
        day, items = inputs_of(read(at("inputs.md")))
        less_day, less_items = inputs_of(read(at("inputs-less-capacity.md")))

        say("Record of the planning run: a capacity-aware plan for one day")
        say("Every commitment and work item read here is made up. Nothing was contacted, no calendar was read or changed, and")
        say("nothing here needed redacting: the inputs hold no real name, identifier or address. This record holds no time of")
        say("day, so making it again gives the same file.")
        say()
        say("plan.py                 sha256 %s" % sha(os.path.join(SKILL, "plan.py")))
        say("inputs.md               sha256 %s" % inputs_sha["inputs.md"])
        say("inputs-less-capacity.md sha256 %s" % inputs_sha["inputs-less-capacity.md"])
        say()

        say("A. THE RUN, on a read-only copy of inputs.md in a temporary folder")
        say()
        code, said = tool(plan, "plan", "--inputs", at("inputs.md"), "--out", at("daily-plan.md"))
        if code != 0:
            say("THE TOOL REFUSED. Nothing below can be checked.")
            CHECKS[1] += 1
            return finish(dry)
        text, record = read(at("daily-plan.md")), json.loads(read(at("daily-plan.plan.json")))
        gaps, usable = second_gaps(day)
        rows, in_gaps = work_rows(text), gap_rows(text)
        scheduled_minutes = sum(r[3] for r in rows)
        scheduled_ids = list(dict.fromkeys(r[0] for r in rows))
        say("  The schedule the tool wrote (work only; the plan also shows commitments, unused time and time held back):")
        table([(a + " to " + b, m, i) for i, a, b, m in rows], ("Time", "Minutes", "Item"))
        say()

        say("B. THE TOTAL NEVER EXCEEDS THE CAPACITY, AND COMMITMENTS COME OFF FIRST (criteria 1 and 2)")
        say()
        table(gaps, ("Gap from", "to", "Length", "Held back (10%, rounded up)", "Plannable"))
        say("    This is the second sum: this script's own working of inputs.md, minute by minute.")
        say()
        plannable = sum(g[4] for g in gaps)
        check("by hand", "the second sum gives the three gaps worked out by hand (plannable 27, 81 and 108: %d in all)" % sum(g[4] for g in BY_HAND_GAPS), tuple(gaps) == BY_HAND_GAPS)
        check("second sum", "the plan's capacity table shows the same gaps, lengths, time held back and plannable time as the second sum", [g[:5] for g in in_gaps] == gaps)
        check("second sum", "every minute of scheduled work is a free minute outside every commitment and outside the time held back, and no minute is used twice", inside(text, usable))
        check("second sum", "the scheduled minutes, added up from the schedule's rows, are %d, and %d is not more than the %d plannable of the second sum" % (scheduled_minutes, scheduled_minutes, plannable),
              scheduled_minutes <= plannable)
        in_gap = [sum(m for _, a, b, m in rows if t(g[0]) <= t(a) and t(b) <= t(g[1])) for g in gaps]          # each gap's work, added up from the schedule's rows
        unused = [g[4] - used for g, used in zip(gaps, in_gap)]
        check("second sum", "in each gap on its own, the work rows that lie in it add up to no more than its plannable minutes (%s of %s)" % (", ".join(map(str, in_gap)), ", ".join(str(g[4]) for g in gaps)),
              sum(in_gap) == scheduled_minutes and all(u >= 0 for u in unused))
        check("plan file", "the plan's capacity table gives the same scheduled and unused minutes for each gap", [(g[5], g[6]) for g in in_gaps] == list(zip(in_gap, unused)))
        check("tool's words", "the tool printed the same two numbers: \"Scheduled %d of %d plannable minutes\"" % (scheduled_minutes, plannable),
              "Scheduled %d of %d plannable minutes." % (scheduled_minutes, plannable) in said)
        say("      What this does not show: that an estimate is right. A plan can keep inside the capacity and still overrun")
        say("      if the work takes longer than its estimate.")
        say()

        say("C. THE RANKING, WHAT WAS LEFT OUT AND WHY, AND THE ITEM WITH NO ESTIMATE (criteria 3, 4 and 5)")
        say()
        left_out, needing = ids_in(text, 4), ids_in(text, 5)
        say("  The items as given, in rank order, and what became of each:")
        fate = lambda i: "scheduled" if i in scheduled_ids else "left out" if i in left_out else "needs an estimate" if i in needing else "NOWHERE"      # noqa: E731
        table([(n, i["id"], i.get("estimate_minutes", "none"), "yes" if i.get("can_split") else "", i.get("due", ""), fate(i["id"])) for n, i in enumerate(items, 1)],
              ("Rank", "Item", "Estimate", "Can split", "Due", "In the plan"))
        say()
        check("by hand", "the schedule is the one worked out by hand, row for row, with the same times", tuple(rows) == BY_HAND_SCHEDULE)
        check("plan file", "every item given is in exactly one list: %d scheduled + %d left out + %d needing an estimate = %d given"
              % (len(scheduled_ids), len(left_out), len(needing), len(items)),
              sorted(scheduled_ids + left_out + needing) == sorted(i["id"] for i in items) and len(scheduled_ids) + len(left_out) + len(needing) == len(items))
        check("by hand", "the items left out are the three worked out by hand: %s" % ", ".join(i for i, _ in BY_HAND_LEFT_OUT), tuple(left_out) == tuple(i for i, _ in BY_HAND_LEFT_OUT))
        check("by hand", "each one's reason says how short it was, and the number is the one worked out by hand (%s)" % ", ".join("%s by %d" % p for p in BY_HAND_LEFT_OUT),
              all("short by %d minutes" % short in reason_for(text, rid) for rid, short in BY_HAND_LEFT_OUT))
        estimate = {i["id"]: i.get("estimate_minutes") for i in items}
        splits = {i["id"] for i in items if i.get("can_split")}
        check("second sum", "when planning ended, no left-out item would fit whole in the unused minutes of any gap (the most unused is %d)" % max(unused), all(estimate[i] > max(unused) for i in left_out))
        order = [i["id"] for i in items]
        last_in = max(order.index(i) for i in scheduled_ids)
        passed_over = [i for i in order[:last_in] if i not in scheduled_ids and estimate[i] is not None]              # from the inputs: ranked above a scheduled item, with an estimate, not scheduled
        check("inputs file", "the items with an estimate that rank above a scheduled item and are not scheduled are %s. Each is in the left-out list with a reason" % ", ".join(passed_over),
              bool(passed_over) and all(i in left_out and reason_for(text, i) for i in passed_over))
        check("inputs file", "the item with no estimate in the inputs is %s, as typed in by hand" % ", ".join(BY_HAND_NO_ESTIMATE), tuple(i for i in estimate if estimate[i] is None) == BY_HAND_NO_ESTIMATE)
        check("plan file", "it is not in the schedule, it is listed as needing an estimate, and the plan says no estimate was made up for it",
              tuple(needing) == BY_HAND_NO_ESTIMATE and not set(needing) & set(scheduled_ids) and "no estimate is made up for it" in section(text, 5))
        check("plan file", "every scheduled item that cannot be split is there once, for exactly its estimate",
              all([r[3] for r in rows if r[0] == i] == [estimate[i]] for i in scheduled_ids if i not in splits))
        carried = carried_in(text)
        check("by hand", "the one item split is W-04: 27 + 78 minutes today and 30 carried, which add up to its estimate of 135; the 30 is only reported",
              carried == BY_HAND_CARRIED and sum(r[3] for r in rows if r[0] == "W-04") + carried.get("W-04", 0) == estimate["W-04"] and "It is not booked anywhere" in section(text, 6))
        say()

        say("D. THE ITEMS THAT NEARLY FIT")
        say()
        for rid in ("W-02", "W-06"):
            say("  %s: %s" % (rid, reason_for(text, rid)))
        say()
        check("plan file", "W-06 (25 minutes, 21 left) is left out, not squeezed in, and its reason says the buffer is what keeps it out",
              "W-06" in left_out and "It would fit in the time held back" in reason_for(text, "W-06"))
        two = section(text, 2)
        check("plan file", "W-02 has a due date and was left out, so it is under \"Needs a decision\"", "### **W-02**" in two)
        named = [c["name"] for c in day["commitments"] if "If `%s`" % c["name"] in two]
        check("by hand, afterwards", "it names one commitment whose move would get it in, Lunch, and says that plan would then leave out W-03: both as worked out by hand",
              named == list(BY_HAND_MOVE) and "would hold it: 12:30 to 14:30. That plan would leave out W-03, which this one holds." in two)
        check("plan file", "all three commitments are still in the schedule: nothing was moved", all("Commitment: `%s`" % c["name"] in section(text, 3) for c in day["commitments"]) and len(day["commitments"]) == 3)
        say()
        say("  Is that true? The day is planned three more times, each time with one commitment taken out of a copy of the inputs:")
        say()
        moves, quiet = [], io.StringIO()
        for number, c in enumerate(day["commitments"], 1):
            other = dict(day, commitments=[x for x in day["commitments"] if x is not c])
            with open(at("without-%d.md" % number), "w", encoding="utf-8") as f:
                f.write("```json\n%s\n```\n\n```json\n%s\n```\n" % (json.dumps(other), json.dumps({"kind": "work", "items": items})))
            with contextlib.redirect_stdout(quiet):
                plan.main(["plan", "--inputs", at("without-%d.md" % number), "--out", at("without-%d-plan.md" % number)])
            got = list(dict.fromkeys(r[0] for r in work_rows(read(at("without-%d-plan.md" % number)))))
            moves.append((c["name"], "yes" if "W-02" in got else "no", ", ".join(got), ", ".join(i for i in scheduled_ids if i not in got) or "nothing"))
        table(moves, ("Without", "W-02 scheduled", "That plan schedules", "It leaves out, of today's four"))
        say()
        check("another run", "W-02 is scheduled in exactly the runs the plan said it would be, and W-03 is what the Lunch run leaves out", [m[0] for m in moves if m[1] == "yes"] == named and moves[-1][3] == "W-03")
        say()

        say("E. LESS CAPACITY: FEWER ITEMS SCHEDULED, NEVER MORE (criterion 6)")
        say()
        say("  The same day and the same work, with one more commitment: a customer call from 10:00 to 11:00.")
        say()
        code, less_said = tool(plan, "replan", "--inputs", at("inputs-less-capacity.md"), "--previous", at("daily-plan.plan.json"), "--out", at("daily-plan-less-capacity.md"))
        if code != 0:
            say("THE TOOL REFUSED. Nothing below can be checked.")
            CHECKS[1] += 1
            return finish(dry)
        less_text, less_record = read(at("daily-plan-less-capacity.md")), json.loads(read(at("daily-plan-less-capacity.plan.json")))
        less_gaps, less_usable = second_gaps(less_day)
        less_rows = work_rows(less_text)
        less_ids, less_out = list(dict.fromkeys(r[0] for r in less_rows)), ids_in(less_text, 4)
        less_plannable, less_minutes = sum(g[4] for g in less_gaps), sum(r[3] for r in less_rows)
        table([("before", plannable, len(scheduled_ids), ", ".join(scheduled_ids), scheduled_minutes, len(left_out), ", ".join(left_out)),
               ("with the call", less_plannable, len(less_ids), ", ".join(less_ids), less_minutes, len(less_out), ", ".join(less_out))],
              ("Day", "Plannable minutes", "Items scheduled", "", "Minutes scheduled", "Items left out", ""))
        say()
        added = [c for c in less_day["commitments"] if c not in day["commitments"]]
        check("inputs file", "the two inputs files differ in one thing only: one commitment more. The work is the same, item for item",
              less_items == items and len(added) == 1 and len(less_day["commitments"]) == len(day["commitments"]) + 1 and {k: v for k, v in less_day.items() if k != "commitments"} == {k: v for k, v in day.items() if k != "commitments"})
        check("by hand", "the second sum gives the gaps worked out by hand for the shorter day, and the capacity is less: %d plannable minutes, down from %d" % (less_plannable, plannable),
              tuple(less_gaps) == BY_HAND_LESS_GAPS and less_plannable < plannable)
        check("plan file", "fewer items are scheduled: %d, down from %d. No item is scheduled that the first plan had not scheduled" % (len(less_ids), len(scheduled_ids)),
              len(less_ids) < len(scheduled_ids) and set(less_ids) <= set(scheduled_ids))
        check("plan file", "the left-out list grew: %d, up from %d, and every item left out before is still listed" % (len(less_out), len(left_out)), len(less_out) > len(left_out) and set(left_out) <= set(less_out))
        check("by hand", "the schedule and the left-out list are the ones worked out by hand, and W-04 now carries 81 minutes",
              tuple(less_rows) == BY_HAND_LESS_SCHEDULE and tuple(less_out) == BY_HAND_LESS_LEFT_OUT and carried_in(less_text) == BY_HAND_LESS_CARRIED)
        check("second sum", "on the shorter day too, all work is on usable minutes, and %d scheduled is not more than %d plannable" % (less_minutes, less_plannable),
              inside(less_text, less_usable) and less_minutes <= less_plannable)
        check("plan file", "the item dropped (W-07) is marked as having been in the earlier plan, with how short it now is", "**Was in the earlier plan.**" in reason_for(less_text, "W-07") and "short by 2 minutes" in reason_for(less_text, "W-07"))
        check("plan file", "W-08 would now fit in the unused time. The plan says so, and does NOT schedule it", "W-08 (15)" in section(less_text, 7) and "NOT scheduled" in section(less_text, 7) and "W-08" not in less_ids)
        check("plan record", "the two records agree with the two plans on what was scheduled and what was left out",
              (record["scheduled"], record["left_out"], less_record["scheduled"], less_record["left_out"]) == ([i["id"] for i in items if i["id"] in scheduled_ids], left_out, [i["id"] for i in items if i["id"] in less_ids], less_out))
        say()
        say("  The same day made shorter and shorter. Each row is cut down from the row above it. The inputs for these rows are")
        say("  made by this script from inputs.md by changing only the time the working day ends.")
        say()
        ladder, previous, quiet = [(day["end"], plannable, len(scheduled_ids), len(left_out), len(needing))], at("daily-plan.plan.json"), io.StringIO()
        ladder_ok = True
        for step, end in enumerate(LADDER, 1):
            shorter = dict(day, end=end)
            with open(at("ladder-%d.md" % step), "w", encoding="utf-8") as f:
                f.write("```json\n%s\n```\n\n```json\n%s\n```\n" % (json.dumps(shorter), json.dumps({"kind": "work", "items": items})))
            with contextlib.redirect_stdout(quiet):
                code = plan.main(["replan", "--inputs", at("ladder-%d.md" % step), "--previous", previous, "--out", at("ladder-%d-plan.md" % step)])
            if code != 0:
                ladder_ok = False
                break
            made = read(at("ladder-%d-plan.md" % step))
            got = list(dict.fromkeys(r[0] for r in work_rows(made)))
            step_usable = second_gaps(shorter)[1]
            ladder_ok = ladder_ok and inside(made, step_usable) and sum(r[3] for r in work_rows(made)) <= len(step_usable)
            ladder.append((end, len(step_usable), len(got), len(ids_in(made, 4)), len(ids_in(made, 5))))
            previous = at("ladder-%d-plan.plan.json" % step)
        table(ladder, ("Day ends", "Plannable minutes", "Items scheduled", "Items left out", "Needing an estimate"))
        say()
        counts, outs = [r[2] for r in ladder], [r[3] for r in ladder]
        check("second sum", "down the rows the capacity of the second sum only falls, and the number of items scheduled never rises: %s" % ", ".join(str(c) for c in counts),
              ladder_ok and len(ladder) == len(LADDER) + 1 and all(a >= b for a, b in zip(counts, counts[1:])) and all(a[1] > b[1] for a, b in zip(ladder, ladder[1:])))
        check("plan file", "it ends at 0 items scheduled, with every item still listed, and the left-out list never shrinks: %s" % ", ".join(str(c) for c in outs),
              ladder_ok and counts[-1] == 0 and ladder[-1][3] + ladder[-1][4] == len(items) and all(a <= b for a, b in zip(outs, outs[1:])))
        check("second sum", "in every row all work is on usable minutes and the scheduled minutes are not more than the plannable minutes", ladder_ok)
        check("plan file", "in every row, scheduled + left out + needing an estimate = %d, the items given" % len(items), all(r[2] + r[3] + r[4] == len(items) for r in ladder))
        with contextlib.redirect_stdout(quiet):
            plan.main(["plan", "--inputs", at("inputs-less-capacity.md"), "--out", at("fresh-less.md")])
        fresh = [i["id"] for i in items if i["id"] in {r[0] for r in work_rows(read(at("fresh-less.md")))}]
        check("another run", "`plan` run from nothing on the day with the call schedules %d items (%s), and the cut-down plan says exactly that" % (len(fresh), ", ".join(fresh)),
              "A plan made from nothing for this day would schedule %d items (%s)." % (len(fresh), ", ".join(fresh)) in section(less_text, 7))
        say("      What this does not show: that less capacity always means fewer items. The tool keeps to \"never more")
        say("      items\" by scheduling only what the earlier plan had. Run from nothing, the day with the call holds as")
        say("      many items as the longer day did. PROOF.md explains why the two were not made the same.")
        say()

        say("F. A PERSON CAN SEE HOW THE CAPACITY WAS SPENT (criterion 7)")
        say()
        free = sum(g[2] for g in gaps)
        found = re.search(r"Free time accounted for: (\d+) scheduled \+ (\d+) unused \+ (\d+) held back = (\d+)\.", section(text, 1))
        numbers = tuple(int(n) for n in found.groups()) if found else ()
        say("  %s" % (found.group(0) if found else "(the line is not there)"))
        say()
        check("second sum", "the plan's line adds up, and its total is the %d free minutes of the second sum: nothing is unaccounted for" % free,
              bool(numbers) and numbers[0] + numbers[1] + numbers[2] == numbers[3] == free and numbers[0] == scheduled_minutes and numbers[2] == sum(g[3] for g in gaps))
        whole = all_rows(text)
        check("plan file", "the schedule's rows run from %s to %s with no hole and no overlap, and their minutes add up to the %d of the working day" % (day["start"], day["end"], t(day["end"]) - t(day["start"])),
              bool(whole) and whole[0][0] == day["start"] and whole[-1][1] == day["end"] and all(a[1] == b[0] for a, b in zip(whole, whole[1:]))
              and sum(r[2] for r in whole) == t(day["end"]) - t(day["start"]) and all(t(b) - t(a) == m for a, b, m in whole))
        say()

        say("G. THE TOOL READS AND ADVISES: IT BOOKS NOTHING")
        say()
        check("the folder", "both inputs copies have the same sha256 after the runs as before, and are still read-only",
              all(sha(at(n)) == inputs_sha[n] and not os.stat(at(n)).st_mode & 0o222 for n in inputs_sha))
        ours = {"ladder-%d.md" % n for n in range(1, len(LADDER) + 1)} | {"without-%d.md" % n for n in range(1, 4)}
        theirs_too = {"fresh-less.md", "fresh-less.plan.json"}
        theirs = {"daily-plan.md", "daily-plan.plan.json", "daily-plan-less-capacity.md", "daily-plan-less-capacity.plan.json"} | {"%s-%d-plan%s" % (k, n, e) for k, top in (("ladder", len(LADDER)), ("without", 3)) for n in range(1, top + 1) for e in (".md", ".plan.json")}
        check("the folder", "the only files the tool added are each plan and the record beside it", set(os.listdir(folder)) == set(inputs_sha) | ours | theirs | theirs_too)
        check("the folder", "the two plans and two records made now are the ones kept in context/plan, byte for byte",
              all(sha(at(n)) == kept_before.get(n) for n in KEPT[2:]))
        check("plan file", "each plan says it is advice, that nothing was booked and that no calendar was read or changed", all("This plan is advice. Nothing was booked, and no calendar was read or changed." in x for x in (text, less_text)))
        say("  Asked to write its plan over the inputs:")
        say()
        code, refusal = tool(plan, "plan", "--inputs", at("inputs.md"), "--out", at("inputs.md"))
        check("tool's words", "it refused, with exit code 1, and the inputs are the same byte for byte", code == 1 and refusal.startswith("REFUSED: ") and sha(at("inputs.md")) == inputs_sha["inputs.md"])
        imports = sorted(set(re.findall(r"(?m)^(?:import|from) ([a-z_.]+)", read(os.path.join(SKILL, "plan.py")))))
        say("  What plan.py imports: %s." % ", ".join(imports))
        say()
        source = read(os.path.join(SKILL, "plan.py"))
        check("tool's source", "that is the list typed in here by hand: nothing in it is for a network connection (no socket, urllib or http) or for running another program (no subprocess)",
              imports == ["argparse", "datetime", "hashlib", "json", "os", "re", "sys", "unicodedata"])
        check("tool's source", "the source has no call that asks for today's date or the time (today, now, time), and none that runs a command through os (system, popen, exec)",
              not re.search(r"today\(|now\(|\.time\(|system\(|popen|exec", source))
        say("      What this does not show: that the tool COULD not write elsewhere. That rests on reading plan.py: it writes")
        say("      two files, the plan --out names and the record beside it, each by way of a temporary file beside it")
        say("      that is then renamed, and refuses a file it reads or did not write. \"Carried\" time and \"would fit if moved\" are words in the plan. Nothing acts on them.")
        say()

        say("H. THE KEPT FILES, AFTER EVERYTHING ABOVE")
        say()
        kept_after = {name: sha(os.path.join(CONTEXT, name)) for name in sorted(os.listdir(CONTEXT)) if os.path.isfile(os.path.join(CONTEXT, name))}
        check("the folder", "every file kept under context/plan has the sha256 it had when this script began, and no file was added", kept_after == kept_before and set(kept_before) == set(KEPT))
        say()
    finally:
        for name in os.listdir(folder):
            os.chmod(os.path.join(folder, name), 0o600)
        shutil.rmtree(folder, ignore_errors=True)
    return finish(dry)


def finish(dry):
    say("%d checks. Failed: %d." % (CHECKS[0], CHECKS[1]))
    text = "\n".join(OUT) + "\n"
    if dry:
        sys.stdout.write(text)
    else:
        os.makedirs(os.path.join(ATTEMPT, "logs"), exist_ok=True)
        with open(os.path.join(ATTEMPT, "logs", "plan-run.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print("Written: logs/plan-run.txt. %d checks. Failed: %d." % (CHECKS[0], CHECKS[1]))
    return 1 if CHECKS[1] else 0


if __name__ == "__main__":
    sys.exit(main())
