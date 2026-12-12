#!/usr/bin/env python3
"""Do the tests of the daily planner notice when a rule or a safeguard is taken out? For each line below, a COPY of
the skill (and of the files under context/plan that one test reads) is made in a temporary folder, one thing in the
copy is broken, and the copy's tests are run. A bug the tests do not notice is reported as NOT NOTICED. The real
skill is never changed. Nothing is contacted.

    python3 -B planted_bugs.py            prints the record
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PARTICIPANT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
SKILL = os.path.join(PARTICIPANT, "skills", "context-daily-plan")
CONTEXT = os.path.join(PARTICIPANT, "context", "plan")
T = "plan.py"

BUGS = [
    ('commitments are not taken off the day',
     '        if a < b:\n            if busy and a <= busy[-1][1]:',
     '        if False:\n            if busy and a <= busy[-1][1]:'),
    ("overlapping commitments: the later one's end is taken even when it is earlier",
     'busy[-1][1] = max(busy[-1][1], b)',
     'busy[-1][1] = b'),
    ('a commitment after the working day opens free time beyond the day',
     'a, b = max(c["start"], day["start"]), min(c["end"], day["end"])\n        if a < b:\n            if busy',
     'a, b = c["start"], c["end"]\n        if a < b:\n            if busy'),
    ('no buffer is held back',
     'held = -(-length * day["buffer"] // 100)',
     'held = 0'),
    ('the buffer is rounded down',
     'held = -(-length * day["buffer"] // 100)',
     'held = length * day["buffer"] // 100'),
    ('work may use the buffer: room is counted before it',
     'return gap["plannable"] - gap["used"]',
     'return gap["length"] - gap["used"]'),
    ('an item one minute too long is squeezed in',
     '        if left(gap) >= need:\n            at =',
     '        if left(gap) + 1 >= need:\n            at ='),
    ('an item that fits exactly is left out',
     '        if left(gap) >= need:\n            at =',
     '        if left(gap) > need:\n            at ='),
    ('the shortest item is taken first, not the highest ranked',
     '    for item in items:\n        if item["estimate"] is not None and only',
     '    for item in sorted(items, key=lambda i: i["estimate"] or 0):\n        if item["estimate"] is not None and only'),
    ('an item goes into the latest gap with room, not the earliest',
     '    for number, gap in enumerate(gaps, 1):\n        if left(gap) >= need:',
     '    for number, gap in reversed(list(enumerate(gaps, 1))):\n        if left(gap) >= need:'),
    ('after one item is left out, nothing lower is tried',
     'outcomes.append(dict(place(item, gaps, day), item=item))',
     'outcomes.append(dict(place(item, gaps, day) if not any(o["state"] == "left out" for o in outcomes) else {"state": "left out", "reason": "Not tried."}, item=item))'),
    ("the reason gives the item's length as how short it was",
     'mins(need), mins(most), mins(need - most))',
     'mins(need), mins(most), mins(need))'),
    ('the buffer is always given as the reason',
     '    if most_before_buffer >= need:',
     '    if True:'),
    ('an item with no estimate is given one of 30 minutes',
     '"estimate": estimate if a_count(estimate, 1, 1440) else None,',
     '"estimate": estimate if a_count(estimate, 1, 1440) else 30,'),
    ('an estimate of `true` counts as one minute',
     'return isinstance(value, int) and not isinstance(value, bool) and least <= value <= most',
     'return isinstance(value, int) and least <= value <= most'),
    ('an estimate that cannot be used is reported as simply missing',
     '"bad_estimate": estimate is not None and not a_count(estimate, 1, 1440)',
     '"bad_estimate": False'),
    ('an item is split though it does not say it can be',
     '    if item["split"]:\n        least = day["least"]',
     '    if True:\n        least = day["least"]'),
    ('a piece today may be shorter than the least piece',
     'for number, gap in enumerate(gaps, 1) if left(gap) >= least]',
     'for number, gap in enumerate(gaps, 1) if left(gap) >= 1]'),
    ('less than the least piece may be carried',
     'if need - in_all >= least else None',
     'if need - in_all >= 1 else None'),
    ('a piece takes all the room in a gap, whatever the item still needs',
     'shares = split_into(need, [r[2] for r in room], least) if need <= in_all else',
     'shares = [r[2] for r in room] if need <= in_all else'),
    ('what is carried is not reported',
     '"carried": need - sum(shares), "passed": passed}',
     '"carried": 0, "passed": passed}'),
    ('the first gap is always filled, even when that leaves a piece that is too short',
     'take = next((t for t in range(min(room[place], rest), least - 1, -1) if reach(place + 1, rest - t)), 0) if rest else 0',
     'take = min(room[place], rest) if rest else 0'),
    ('can_split may be 1, and is then read as no',
     '        if not isinstance(row.get("can_split", False), bool):',
     '        if row.get("can_split", False) not in (True, False):'),
    ("a due item that is left out is not put under 'Needs a decision'",
     'urgent = [o for o in left_out if o["item"]["due"]]',
     'urgent = []'),
    ('the day planned again without a commitment holds only the due item, so higher work does not take its room first',
     '        outcomes, _ = make_plan(other, items)\n        got = next(',
     '        outcomes, _ = make_plan(other, [item])\n        got = next('),
    ('what the other plan would leave out is not said',
     '[i for i in now if i not in then]))',
     '[]))'),
    ("a due item only partly in today's plan is not raised",
     'part_done = [o for o in scheduled if o["item"]["due"] and o["carried"]]',
     'part_done = []'),
    ('a due item with no estimate is not raised',
     'unplanned = [o for o in no_estimate if o["item"]["due"]]',
     'unplanned = []'),
    ('a due date that cannot be read is passed over in silence',
     'unread = [o["item"] for o in outcomes if o["item"]["bad_due"]]',
     'unread = []'),
    ('a cut-down plan brings new items in',
     'outcomes, gaps = make_plan(day, items, only=set(earlier["scheduled"]) if earlier else None)',
     'outcomes, gaps = make_plan(day, items, only=None)'),
    ('a cut-down plan is made though the work changed',
     '    if data["work"] != work_of(items):',
     '    if False:'),
    ('a cut-down plan is made for another day',
     '        if earlier and earlier["date"] != day["date"].isoformat():',
     '        if False:'),
    ('an earlier record naming an item that is not there is taken',
     '    if not set(data["scheduled"]) <= with_estimate or not set(data["left_out"]) <= with_estimate:',
     '    if False:'),
    ('an earlier record may name one item twice',
     ' and len(set(v)) == len(v)',
     ''),
    ("an earlier record's ids are written as they came, line endings and all",
     'all(isinstance(i, str) and ITEM_ID.fullmatch(i) for i in v)',
     'all(isinstance(i, str) for i in v)'),
    ("anything is taken as an earlier plan's record",
     '    if data is None:\n        raise Refused("the earlier plan\'s record cannot',
     '    if False:\n        raise Refused("the earlier plan\'s record cannot'),
    ('every left-out item is marked as having been in the earlier plan',
     '"" if o.get("earlier") or not earlier else "**Was in the earlier plan.** "',
     '"" if not earlier else "**Was in the earlier plan.** "'),
    ('on a cut-down plan, an item kept out by the cut-down rule is said to have lost to a lower one that fit',
     'if s["item"]["rank"] > o["item"]["rank"] and not o.get("earlier")))',
     'if s["item"]["rank"] > o["item"]["rank"]))'),
    ('the list of items that would now fit forgets the room each one takes',
     '            got = place(item, room, day)',
     '            got = place(item, [dict(g) for g in gaps], day)'),
    ('the record says nothing was scheduled',
     '"work": work_of(items), "scheduled": scheduled,',
     '"work": work_of(items), "scheduled": [],'),
    ('unused time is not shown in the schedule',
     '        if left(g):\n            rows.append(',
     '        if False:\n            rows.append('),
    ('overlapping commitments each get a row, so the minutes do not add up to the day',
     '        if a < b and blocks and a < blocks[-1][1]:',
     '        if False:'),
    ('the check before writing is not acted on',
     '        if wrong:\n            raise Refused("THE CHECK BEFORE',
     '        if False:\n            raise Refused("THE CHECK BEFORE'),
    ('the check before writing does not know about the buffer',
     '            kind[m] = "buffer"',
     '            pass'),
    ('the check before writing does not look for work on other work',
     '                    kind[m] = "work"',
     '                    pass'),
    ('the check before writing does not look for an item left out though it fits',
     '            wrong.append("an item is left out though a gap still has room for it whole")',
     '            pass'),
    ('a field of the day that the tool does not know is passed over',
     'if set(raw) - {"kind", "date", "start", "end", "buffer_percent", "least_piece_minutes", "commitments"}:',
     'if False:'),
    ('a day that ends when it starts is taken',
     '    if start is None or end is None or start >= end:',
     '    if start is None or end is None or start > end:'),
    ('a buffer of 95% is taken',
     '    if not a_count(buffer, 0, 90):',
     '    if not a_count(buffer, 0, 100):'),
    ('a commitment of no length is taken',
     '        if not ok or a is None or b is None or a >= b:',
     '        if not ok or a is None or b is None or a > b:'),
    ('the same id twice is taken',
     '        if rid.casefold() in seen:',
     '        if False:'),
    ('more than 200 items are planned',
     '    if len(rows) > MAX_ITEMS:',
     '    if False:'),
    ('a field of an item that the tool does not know is passed over',
     'if set(row) - {"id", "title", "estimate_minutes", "due", "can_split"}:',
     'if False:'),
    ('a json block opened another way is passed over in silence',
     '    if openers != len(blocks):',
     '    if False:'),
    ('a block inside a longer fence is read as the inputs',
     '    if any(re.match(r"\\s*(?:`{4,}|~{3,})", line) for line in text.split("\\n")):',
     '    if False:'),
    ('the sha256 written is of the text as read, not of the file',
     'hashlib.sha256(raw).hexdigest()',
     'hashlib.sha256(text.encode("utf-8")).hexdigest()'),
    ('an id may hold dots, so it can turn into a link',
     'ITEM_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}")',
     'ITEM_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,39}")'),
    ('a name given twice in a block is taken, the last one winning',
     'data = json.loads(block, object_pairs_hook=no_repeats)\n            kind',
     'data = json.loads(block)\n            kind'),
    ('a title is written into the plan as it came',
     'return "**%s** %s" % (item["id"], in_code(item["title"]))',
     'return "**%s** %s" % (item["id"], item["title"])'),
    ("a commitment's name is written into the plan as it came",
     '"Commitment: %s" % in_code(inside[0]["name"])',
     '"Commitment: %s" % inside[0]["name"]'),
    ('the plan may be written over a file the run reads',
     '        if any(same_file(path, read) for read in reads):',
     '        if False:'),
    ('the plan may be written over a file the tool did not write',
     '            if not ok:\n                raise Refused("the file %s is there already',
     '            if False:\n                raise Refused("the file %s is there already'),
    ("a plan of the tool's own that a person changed is written over",
     'ok = kept is not None and (path == record or hashlib.sha256(read_bytes(out)).hexdigest() == kept["plan_sha256"])',
     'ok = kept is not None'),
    ('the plan may have any name',
     '    if not SAFE_NAME.fullmatch(name) or not name.endswith(".md"):',
     '    if False:'),
    ('a half-made file is left behind when writing fails',
     '                os.remove(tmp)',
     '                pass'),
    ('on a cut-down plan, an item that fits alone but loses its room to a higher one is given numbers that say it fits',
     'if place(o["item"], [dict(g) for g in gaps], day)["state"] == "scheduled"',
     'if False'),
    ('an item that only needs asking for is still told which commitment to move',
     'if not o.get("now_fits") else []',
     'if True else []'),
    ('a day with no commitment to move is told that moving one would not help',
     '            elif not inside_day:',
     '            elif False:'),
    ("'every item with a due date is in the plan' is said beside a due date that could not be read",
     'that can be read is in today\'s plan, whole." if unread else',
     'that can be read is in today\'s plan, whole." if False else'),
    ('a title of nothing but spaces is taken',
     ' or not row["title"].strip() or len(row["title"]) > 500:',
     ' or len(row["title"]) > 500:'),
    ('a title of any length is taken',
     ' or not row["title"].strip() or len(row["title"]) > 500:',
     ' or not row["title"].strip():'),
    ('any number of commitments is taken',
     '    if not isinstance(rows, list) or len(rows) > MAX_COMMITMENTS:',
     '    if not isinstance(rows, list):'),
    ('with no buffer given, 10% is held back',
     'buffer, least = raw.get("buffer_percent", 0), raw.get("least_piece_minutes", 1)',
     'buffer, least = raw.get("buffer_percent", 10), raw.get("least_piece_minutes", 1)'),
    ('with no least piece given, it is 25',
     'buffer, least = raw.get("buffer_percent", 0), raw.get("least_piece_minutes", 1)',
     'buffer, least = raw.get("buffer_percent", 0), raw.get("least_piece_minutes", 25)'),
    ('the days to a due date are one too many',
     '        days = (item["due"] - day["date"]).days\n',
     '        days = (item["due"] - day["date"]).days + 1\n'),
]


def main():
    with open(os.path.join(SKILL, T), encoding="utf-8") as f:
        source = f.read()
    with open(os.path.join(SKILL, "tests", "test_plan.py"), "rb") as f:
        tests_sha = hashlib.sha256(f.read()).hexdigest()
    print("Planted bugs: does the test set of the daily planner notice each one?")
    print("plan.py sha256 %s." % hashlib.sha256(source.encode("utf-8")).hexdigest())
    print("tests/test_plan.py sha256 %s." % tests_sha)
    print("Each bug is planted in a copy of the skill in a temporary folder. The real skill is not changed. Nothing is contacted.")
    print("")
    clean = run(None)
    print("  With no bug planted: %s" % ("every test passes (%s)" % clean[1] if clean[0] else "THE TESTS FAIL (%s): nothing below means anything" % clean[1]))
    missed = 0
    for number, (what, old, new) in enumerate(BUGS, 1):
        if source.count(old) != 1:
            print("  %2d. %s: COULD NOT BE PLANTED (the line to change is there %d times)" % (number, what, source.count(old)))
            missed += 1
            continue
        passed, said = run(source.replace(old, new))
        missed += passed
        print("  %2d. %s: %s" % (number, what, "NOT NOTICED: every test still passes" if passed else "noticed (%s)" % said))
    print("")
    print("%d bugs planted. Noticed: %d. Not noticed, or not planted: %d." % (len(BUGS), len(BUGS) - missed, missed))
    print("What this shows: for these %d ways of breaking the program, a test fails. It does not show that no other way exists." % len(BUGS))
    return 1 if missed or not clean[0] else 0


def run(source):
    folder = tempfile.mkdtemp(prefix="gtq-planted-")
    try:
        copy = os.path.join(folder, "skills", "context-daily-plan")
        shutil.copytree(SKILL, copy, ignore=shutil.ignore_patterns("__pycache__", ".claude"))
        os.makedirs(os.path.join(folder, "context", "plan"))
        for name in ("inputs.md", "inputs-less-capacity.md", "daily-plan.md", "daily-plan.plan.json", "daily-plan-less-capacity.md", "daily-plan-less-capacity.plan.json"):
            shutil.copy(os.path.join(CONTEXT, name), os.path.join(folder, "context", "plan", name))
        if source is not None:
            with open(os.path.join(copy, T), "w", encoding="utf-8") as f:
                f.write(source)
        done = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", os.path.join(copy, "tests")], capture_output=True, text=True, cwd=copy)
        last = [line for line in done.stderr.strip().split("\n") if line.strip()]
        ran = [line for line in last if line.startswith("Ran ")]
        return done.returncode == 0, "%s: %s" % (ran[0].split(" in ")[0] if ran else "the tests did not run", last[-1] if last else "")
    finally:
        shutil.rmtree(folder, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
