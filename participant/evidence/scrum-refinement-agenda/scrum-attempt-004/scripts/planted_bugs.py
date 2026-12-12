#!/usr/bin/env python3
"""Plants one bug at a time in a COPY of agenda.py and runs the tests against the copy. A bug the tests do not notice
is a hole in the tests. The real files are never changed: every copy is in a temporary folder, with its own copy of
the backlog and the agendas.

Each bug is one piece of agenda.py replaced by another. A piece not found exactly once means the bug could not be
planted, and the script says so and fails. A bug counts as caught only if every test ran against the copy and one
failed.

THE LIST IS ONE SOMEBODY CHOSE. "All caught" means these were caught. It is not a measure of the tests.

Run from anywhere:  python3 -B scripts/planted_bugs.py      Writes logs/planted-bugs.txt at the end.
"""
import concurrent.futures
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)
PARTICIPANT = os.path.abspath(os.path.join(ATTEMPT, "..", "..", ".."))
SKILL = os.path.join("skills", "scrum-refinement-agenda")
KEEP = [SKILL, os.path.join("context", "scrum", "refinement")]

BUGS = [
    ('one acceptance criterion is enough to be ready', 'MIN_CRITERIA = 2 ', 'MIN_CRITERIA = 1 '),
    ('an estimate of 9 is small enough to be ready', 'MAX_POINTS = 8 ', 'MAX_POINTS = 9 '),
    ('an estimate equal to the limit is too big', '    elif item["estimate"] > MAX_POINTS:', '    elif item["estimate"] >= MAX_POINTS:'),
    ('too few criteria is not a reason', '    elif item["criteria"] < MIN_CRITERIA:', '    elif False:'),
    ('open questions are not a reason', '    elif item["questions"] > 0:', '    elif False:'),
    ('one open question is not a reason', '    elif item["questions"] > 0:', '    elif item["questions"] > 1:'),
    ('an unfinished dependency is not a reason', '    elif item["unfinished"]:', '    elif False:'),
    ('no estimate is not a reason', '    elif item["estimate"] == "none":\n        fail(', '    elif False:\n        fail('),
    ('an unmitigated risk is not a reason', '    elif item["risk"] != "low" and not item["mitigated"]:', '    elif False:'),
    ('a medium risk needs no mitigation', '    elif item["risk"] != "low" and not item["mitigated"]:', '    elif item["risk"] == "high" and not item["mitigated"]:'),
    ('a mitigated risk is still a reason', '    elif item["risk"] != "low" and not item["mitigated"]:', '    elif item["risk"] != "low":'),
    ('criteria not recorded is not a reason', '    if item["criteria"] is None:\n        fail(', '    if False:\n        fail('),
    ('open questions not recorded is not a reason', '    if item["questions"] is None:\n        fail(', '    if False:\n        fail('),
    ('waits_on not recorded is not a reason', '    if item["waits"] is None:\n        fail(', '    if False:\n        fail('),
    ('an estimate not recorded is not a reason', '    if item["estimate"] is None:\n        fail(', '    if False:\n        fail('),
    ('a risk level not recorded is not a reason', '    if item["risk"] is None:\n        fail(', '    if False:\n        fail('),
    ('a done dependency counts as unfinished', 'for w in item["waits"] if w in ids or outside[w]["fields"]["state"] != "done"]', 'for w in item["waits"]]'),
    ('another backlog item counts as done', 'for w in item["waits"] if w in ids or outside[w]["fields"]["state"] != "done"]', 'for w in item["waits"] if w not in ids and outside[w]["fields"]["state"] != "done"]'),
    ('reasons are not listed worst first', '    out.sort(key=lambda r: CLASSES.index(r["class"]))', '    pass'),
    ('too few criteria is filed as a size reason', 'fail("unclear", "acceptance_criteria", str(item["criteria"])', 'fail("size", "acceptance_criteria", str(item["criteria"])'),
    ('the limit shown for the estimate is wrong', '"%d or less" % MAX_POINTS, "The estimate is above the limit")', '"%d or less" % (MAX_POINTS + 2), "The estimate is above the limit")'),
    ("a mitigation's words are copied into the agenda", 'mitigation = NOT_RECORDED if item["mitigated"] is None else "written down" if item["mitigated"] else "none"', 'mitigation = item["fields"].get("risk_mitigation", NOT_RECORDED)'),
    ('risk comes before blocked', 'CLASSES = ("blocked", "risk", "unclear", "size")', 'CLASSES = ("risk", "blocked", "unclear", "size")'),
    ('size comes before unclear', 'CLASSES = ("blocked", "risk", "unclear", "size")', 'CLASSES = ("blocked", "risk", "size", "unclear")'),
    ('later comes before next sprint', 'WHEN = ("next sprint", "later")', 'WHEN = ("later", "next sprint")'),
    ('planned_for is not used in the order', '    return (WHEN.index(item["when"]), CLASSES.index', '    return (0, CLASSES.index'),
    ('the worst reason is not used in the order', 'CLASSES.index(classes_of(reasons)[0]), -len(reasons)', '0, -len(reasons)'),
    ('the least bad reason is used in place of the worst', 'CLASSES.index(classes_of(reasons)[0]), -len(reasons)', 'CLASSES.index(classes_of(reasons)[-1]), -len(reasons)'),
    ('fewer reasons come first', '-len(reasons), item["position"], item["id"])', 'len(reasons), item["position"], item["id"])'),
    ('the number of reasons is not used in the order', '-len(reasons), item["position"], item["id"])', '0, item["position"], item["id"])'),
    ('a later position comes first', '-len(reasons), item["position"], item["id"])', '-len(reasons), -item["position"], item["id"])'),
    ('the items are not sorted at all', '    needing.sort(key=order_key)', '    pass'),
    ('position is compared as text', '        item["position"] = number(f["position"], "position", where)', '        item["position"] = str(number(f["position"], "position", where))'),
    ('the reason an item is below another names the wrong thing', '    if a[1] != b[1]:\n        return "the worst reason', '    if a[2] != b[2]:\n        return "the worst reason'),
    ('the place given to an item is one too many', '        item["place"] = n\n', '        item["place"] = n + 1\n'),
    ('a blocked item gets 5 minutes', 'MINUTES = {"blocked": 10,', 'MINUTES = {"blocked": 5,'),
    ('an unclear item gets 10 minutes', '"unclear": 5, "size": 10}', '"unclear": 10, "size": 10}'),
    ('a size reason gets no minutes', '"unclear": 5, "size": 10}', '"unclear": 5, "size": 0}'),
    ('a risk reason gets 15 minutes', '"risk": 10, "unclear": 5,', '"risk": 15, "unclear": 5,'),
    ('an open question adds 3 minutes', 'MINUTES_PER_QUESTION = 2', 'MINUTES_PER_QUESTION = 3'),
    ('open questions add no minutes', '            add += MINUTES_PER_QUESTION * item["questions"]', '            add += 0'),
    ('no item is held to 20 minutes', '    if total > CAP_MINUTES:', '    if False:'),
    ('the most an item is given is 25', 'CAP_MINUTES = 20 ', 'CAP_MINUTES = 25 '),
    ('the time box is 45 minutes unless said', 'DEFAULT_TIME_BOX = 60 ', 'DEFAULT_TIME_BOX = 45 '),
    ('an item that fills the box exactly is left out', 'if not left and used + item["minutes"] <= time_box:', 'if not left and used + item["minutes"] < time_box:'),
    ('a smaller item further down is moved up to fill the box', 'if not left and used + item["minutes"] <= time_box:', 'if used + item["minutes"] <= time_box:'),
    ('the box is not looked at: everything is on', 'if not left and used + item["minutes"] <= time_box:', 'if True:'),
    ('the minutes used are not added up', '            used += item["minutes"]', '            used += 0'),
    ('the running total leaves out the first item', '    running, above = 0, None\n    for n, item in enumerate(on, 1):\n        running += item["minutes"]', '    running, above = -on[0]["minutes"] if on else 0, None\n    for n, item in enumerate(on, 1):\n        running += item["minutes"]'),
    ('a time box of any size is accepted', '    if not 5 <= args.time_box <= 240:', '    if False:'),
    ('a pinned item is not put first', '    ordered = [by_id[i] for i in pinned_ids] + [i for i in needing if i["id"] not in pinned_ids]', '    ordered = list(needing)'),
    ('a pinned item is on the agenda twice', '+ [i for i in needing if i["id"] not in pinned_ids]', '+ list(needing)'),
    ("pins are put in the agenda's order, not the pins file's", '    ordered = [by_id[i] for i in pinned_ids] +', '    ordered = [i for i in needing if i["id"] in pinned_ids] +'),
    ('a ready item may be pinned', '        if not reasons_for(by_id[ident]):', '        if False:'),
    ('an item may be pinned twice', '        if ident in [p[0] for p in pins]:', '        if False:'),
    ('pins that overfill the box are accepted', '    if sum(by_id[i]["minutes"] for i in pinned_ids) > time_box:', '    if False:'),
    ("the pin's reason may be any text", '        if not found or not TITLE.fullmatch(found.group(2).strip()):', '        if not found:'),
    ('what the pins pushed out is not worked out', '(", ".join(i for i in was_on if i not in now_on) or "nothing")', '"nothing"'),
    ('what the pins brought on is not worked out', '(", ".join(i for i in now_on if i not in was_on) or "nothing")', '"nothing"'),
    ('a pinned item does not say where it would have been', '    if pin_why is not None:\n        out.append("- PINNED', '    if False:\n        out.append("- PINNED'),
    ('the item after a pin is said to be below the pin', '        above = item if item["id"] not in pin_why else None', '        above = item'),
    ('a field given twice is accepted, the last one kept', '            if name in current["fields"]:', '            if False:'),
    ('an unknown field is accepted and ignored', '            if name not in allowed:', '            if False:'),
    ('a number that is not a number is accepted', '    if not re.fullmatch(r"[0-9]{1,3}", text):', '    if not re.fullmatch(r"-?[0-9a-z]{1,3}", text):'),
    ('two items may have one position', '        if item["position"] in positions:', '        if False:'),
    ('an item may be in the backlog twice', '            if found.group(1) in seen:', '            if False:'),
    ('waits_on may name something that is not there', '                if w == item["id"] or (w not in ids and w not in outside):', '                if False:'),
    ('an item may wait on itself', '                if w == item["id"] or (w not in ids', '                if (w not in ids'),
    ('waits_on may name one thing twice', '            if len(set(item["waits"])) != len(item["waits"]):', '            if False:'),
    ('any risk level is accepted', '        if "risk_level" in f and f["risk_level"] not in RISKS:', '        if False:'),
    ('any planned_for is accepted', '        if f["planned_for"] not in WHEN:', '        if False:'),
    ('any title is accepted', 'not ITEM_ID.fullmatch(found.group(1)) or not TITLE.fullmatch(found.group(2).strip()):', 'not ITEM_ID.fullmatch(found.group(1)):'),
    ('any identifier is accepted', '            if not found or not ITEM_ID.fullmatch(found.group(1)) or', '            if not found or'),
    ("an outside dependency's state may be anything", '        if dep["fields"].get("state") not in ("done", "not done"):', '        if False:'),
    ('a backlog with no items gives an empty agenda', '    if not items:\n        raise Refused', '    if False:\n        raise Refused'),
    ('a deeper heading is skipped in silence', '        if row.startswith("#"):\n            raise Refused', '        if False:\n            raise Refused'),
    ('an estimate in any form is accepted as none', '        else:\n            raise Refused("%s: estimate_points is %r.', '        elif True:\n            item["estimate"] = "none"\n        else:\n            raise Refused("%s: estimate_points is %r.'),
    ('the agenda may be written over the backlog', '        if same_file(args.out, other):', '        if False:'),
    ('the agenda may be written over a file it did not write', '        if not old.startswith("# Refinement agenda\\n\\n" + MARK):', '        if False:'),
    ('the agenda may be written through a link', '        if os.path.islink(args.out) or not os.path.isfile(args.out):', '        if False:'),
    ('--out need not end in .md', '    if not args.out.endswith(".md"):', '    if False:'),
    ('an unforeseen error ends as a pass', 'Nothing here is to be relied on." % type(surprise).__name__)\n        return 1', 'Nothing here is to be relied on." % type(surprise).__name__)\n        return 0'),
    ('a refusal ends as a pass', '        print("REFUSED: %s" % no)\n        return 1', '        print("REFUSED: %s" % no)\n        return 0'),
    ("the checksum printed is not the agenda's", 'print("Agenda sha256: %s" % hashlib.sha256(text.encode("utf-8")).hexdigest())', 'print("Agenda sha256: %s" % hashlib.sha256(b"").hexdigest())'),
    ("the backlog's checksum is left out of the agenda", '           "- backlog_sha256: `%s`" % backlog["sha256"]]', '           "- backlog_sha256: `-`"]'),
    ('ready items are not listed in the agenda', '    for item in ready:\n        out.append("- %s · %s. %s."', '    for item in []:\n        out.append("- %s · %s. %s."'),
    ('items left out for time are not listed', '        for item in left:\n            out.append(', '        for item in []:\n            out.append('),
    ('the count of ready items is wrong', '"| Ready, so left off | %d |" % len(ready),', '"| Ready, so left off | %d |" % len(result["needing"]),'),
    ('the ready command lists the items that are not ready', '    for item in result["ready"]:\n        print("  %s  %s"', '    for item in result["needing"]:\n        print("  %s  %s"'),
    ("each item's signals are left out", '    out.append("- Every signal recorded for it: %s." % "; ".join("`%s` %s" % s for s in signals(item)))', '    pass'),
    ('the stated order of reasons is not the one used', '", then ".join("`%s` (%s)" % (c, CLASS_WORDS[c]) for c in CLASSES)', '", then ".join("`%s` (%s)" % (c, CLASS_WORDS[c]) for c in sorted(CLASSES))'),
    ('a field line that is nearly a field is skipped', '        if BULLET.match(row) or (loose and loose.group(1).lower() in FIELDS + ("state",)):', '        if row.startswith("- "):'),
    ('a field name with no dash is skipped', '        if BULLET.match(row) or (loose and loose.group(1).lower() in FIELDS + ("state",)):', '        if BULLET.match(row):'),
    ('a field line under no item is skipped', '            if not found or current is None:', '            if current is None:\n                continue\n            if not found:'),
    ('only a dash counts as the start of a list entry', 'BULLET = re.compile(r"\\s*(>\\s*)*[-*+\\u2022]")', 'BULLET = re.compile(r"-")'),
    ("an unknown section's items are left out in silence", '            if row.strip() not in SECTIONS and section is not None:', '            if False:'),
    ('a section may be given twice', '            if row.strip() in SECTIONS and SECTIONS[row.strip()] in met:', '            if False:'),
    ('an item before the two sections is left out in silence', '            if HEADING.fullmatch(row.strip()) and ITEM_ID.fullmatch(HEADING.fullmatch(row.strip()).group(1)):', '            if False:'),
    ('items inside a comment are read', '        if "<!--" in row or "-->" in row:', '        if False:'),
    ('a mitigation that says there is none counts as one', 'and (len(mitigation) < 10 or NO_MITIGATION.match(mitigation)):', 'and (len(mitigation) < 10):'),
    ('a short mitigation counts', 'and (len(mitigation) < 10 or NO_MITIGATION.match(mitigation)):', 'and (NO_MITIGATION.match(mitigation)):'),
    ('a pins file that pins nothing is accepted', '    if not pins:\n        raise Refused', '    if False:\n        raise Refused'),
    ('a pin that is nearly a pin is skipped', '        if not BULLET.match(row):\n            continue\n        found = re.fullmatch(r"- (\\S+): (.+)", row.rstrip())', '        if not row.startswith("- "):\n            continue\n        found = re.fullmatch(r"- (\\S+): (.+)", row.rstrip())'),
    ('a file of any name is read, and its name printed', '    if what in ("backlog", "pins file") and not FILE_NAME.fullmatch(os.path.basename(path)):', '    if False:'),
    ('only the first unfinished thing waited on is named', 'fail("blocked", "waits_on", ", ".join("%s (%s)" % w for w in item["unfinished"]),', 'fail("blocked", "waits_on", "%s (%s)" % item["unfinished"][0],'),
    ('a missing risk level with a mitigation written is ready', '    if item["risk"] is None:\n        fail(', '    if item["risk"] is None and not item["mitigated"]:\n        fail('),
    ('kinds of reason are counted, not reasons', '-len(reasons), item["position"], item["id"])', '-len(classes_of(reasons)), item["position"], item["id"])'),
    ('the comparison without pins uses the default time box', '        without = plan(backlog, [], time_box)', '        without = plan(backlog, [], DEFAULT_TIME_BOX)'),
    ('the order printed on screen leaves the pins out', '    for n, item in enumerate(result["on"], 1):\n        print(', '    for n, item in enumerate([i for i in result["needing"] if i in result["on"]], 1):\n        print('),
    ('the count of left-out items printed is wrong', 'len(result["on"]), result["used"], len(result["left"])))', 'len(result["on"]), result["used"], len(result["needing"])))'),
    ('the count of ready items printed is wrong', 'len(backlog["items"]), len(result["ready"]), len(result["needing"])))', 'len(backlog["items"]), len(result["needing"]), len(result["needing"])))'),
    ("ready items are listed in the file's order", '    return {"ready": sorted(ready, key=lambda i: i["position"]),', '    return {"ready": ready,'),
    ('pins that fill the box exactly are refused', '    if sum(by_id[i]["minutes"] for i in pinned_ids) > time_box:', '    if sum(by_id[i]["minutes"] for i in pinned_ids) >= time_box:'),
    ('a hard link to the backlog may be written over', ' or (os.path.exists(a) and os.path.exists(b) and os.path.samefile(a, b))', ''),
    ('a folder at --out is not noticed', '        if os.path.islink(args.out) or not os.path.isfile(args.out):', '        if os.path.islink(args.out):'),
    ('the time box is said to be full when it is not', '("The time box is full." if spare == 0 else', '("The time box is full." if spare <= 10 else'),
]

NOT_PLANTED = [
    ("the item id as the last tie-break is left out", "no two items can have the same position, so it never decides anything and nothing could show its absence"),
    ("a file that cannot be decoded is read with its bad bytes dropped", "it needs a change to how files are opened that the copy cannot make in one piece"),
]

BASELINE = [0]


def run_tests(folder):
    done = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=os.path.join(folder, SKILL), capture_output=True, text=True, timeout=900)
    return done.returncode, (done.stdout + done.stderr).strip().split("\n")


def copy_tree(to):
    for part in KEEP:
        shutil.copytree(os.path.join(PARTICIPANT, part), os.path.join(to, part), ignore=shutil.ignore_patterns("__pycache__"))


def plant(source, bug, temp, number):
    label, old, new = bug
    if source.count(old) != 1:
        return label, "COULD NOT BE PLANTED (the piece was found %d times)" % source.count(old)
    folder = os.path.join(temp, "bug-%03d" % number, "participant")
    copy_tree(folder)
    with open(os.path.join(folder, SKILL, "agenda.py"), "w", encoding="utf-8") as f:
        f.write(source.replace(old, new))
    code, tail = run_tests(folder)
    shutil.rmtree(os.path.dirname(folder), ignore_errors=True)
    if code == 0:
        return label, "MISSED"
    ran = [line for line in tail if line.startswith("Ran ")]
    if not ran or int(ran[-1].split()[1]) < BASELINE[0]:
        return label, "COULD NOT BE PLANTED (the copy with this bug could not be loaded, so the tests never ran against it)"
    return label, "caught"


def git_state():
    done = subprocess.run(["git", "-C", PARTICIPANT, "status", "--porcelain", "--untracked-files=all"], capture_output=True, text=True)
    return done.returncode, done.stdout


def main():
    only = sys.argv[1:]
    with open(os.path.join(PARTICIPANT, SKILL, "agenda.py"), encoding="utf-8") as f:
        source = f.read()
    before = git_state()
    temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-ra-bugs-"))
    lines = ["Planted bugs: one at a time, in a copy of agenda.py, with the tests run against the copy",
             "scrum-refinement-agenda, attempt scrum-attempt-004. Made by scripts/planted_bugs.py.", ""]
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
        bugs = [b for b in BUGS if not only or any(word in b[0] for word in only)]
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(lambda pair: plant(source, pair[1], temp, pair[0]), enumerate(bugs)))
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    after = git_state()
    caught = [r for r in results if r[1] == "caught"]
    missed = [r for r in results if r[1] == "MISSED"]
    unplanted = [r for r in results if r[1].startswith("COULD NOT")]
    for label, outcome in results:
        lines.append("  %-11s %s%s" % (outcome if outcome in ("caught", "MISSED") else "NOT PLANTED", label, "" if outcome in ("caught", "MISSED") else "   " + outcome))
    lines += ["", "PLANTED: %d. CAUGHT BY THE TESTS: %d. MISSED: %d. COULD NOT BE PLANTED: %d." % (len(results) - len(unplanted), len(caught), len(missed), len(unplanted))]
    if missed:
        lines.append("MISSED: " + "; ".join(r[0] for r in missed))
    lines += ["", "THOUGHT OF AND NOT PLANTED:"]
    lines += ["  %s: %s" % pair for pair in NOT_PLANTED]
    same = before == after and before[0] == 0
    lines += ["", "Git was asked for the state of the repository before and after, and answered both times: %s." % (
        "the same state, so no bug was left in a real file" if same else "NOT THE SAME STATE, OR GIT COULD NOT ANSWER"),
        "", "This is a list somebody chose. It says these bugs are caught. It does not say the tests are complete.",
        "No bug here is a wrong value in the backlog. The program believes the fields it is given, and no test can catch a field that is wrong."]
    if not only:
        with open(os.path.join(ATTEMPT, "logs", "planted-bugs.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
    print("\n".join(line for line in lines if not line.startswith("  caught")))
    return 0 if not missed and not unplanted and same else 1


if __name__ == "__main__":
    sys.exit(main())
