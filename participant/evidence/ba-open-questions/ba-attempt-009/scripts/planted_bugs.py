#!/usr/bin/env python3
"""Plants one bug at a time in a COPY of questions.py and runs the tests against the copy. A bug the tests do not
notice is a hole in the tests. The real files are never changed: every copy is in a temporary folder, with its own
copies of the transcript records and the readers' files.

Each bug is one piece of questions.py replaced by another. A piece not found exactly once means the bug could not be
planted, and the script says so and fails. A bug counts as caught only if every test ran against the copy and one
failed.

THE LIST IS ONE SOMEBODY CHOSE. "All caught" means these were caught. It is not a measure of the tests. And no bug
here is in the JUDGING: whether a question was answered is read, and no test can catch a wrong reading.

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
SKILL = os.path.join("skills", "ba-open-questions")
KEEP = [SKILL, os.path.join("context", "transcripts"), os.path.join("evidence", "ba-open-questions", "ba-attempt-009", "readers")]

BUGS = [
    ('a line that is not in the record may be cited', '        if not isinstance(ident, str) or ident not in lines:\n            out.append("%s %s: %s cites', '        if False:\n            out.append("%s %s: %s cites'),
    ('any word is taken as a judgment', '        if verdict not in VERDICTS:\n            out.append', '        if False:\n            out.append'),
    ('an answered question needs no answering line', '            if not j.get("answered_by"):\n                out.append', '            if False:\n                out.append'),
    ('an answering line may come before its question', '                if i in lines and lines[i]["n"] <= lines[line]["n"]:\n                    out.append("%s %s: the answering line', '                if False:\n                    out.append("%s %s: the answering line'),
    ('a question may be answered by its own line', 'lines[i]["n"] <= lines[line]["n"]:\n                    out.append("%s %s: the answering line', 'lines[i]["n"] < lines[line]["n"]:\n                    out.append("%s %s: the answering line'),
    ('an answered question may carry an owner', '            if j.get("shown_by") or j.get("owner") or j.get("due") or j.get("to_ask") or j.get("id"):', '            if False:'),
    ('an open question may name an answering line', '            if j.get("answered_by"):\n                out.append("%s %s: judged open, and names', '            if False:\n                out.append("%s %s: judged open, and names'),
    ('an open question need not show why', '            if j.get("open_kind") in NEEDS_A_LINE and not j.get("shown_by"):', '            if False:'),
    ('"put off" needs no reply cited', 'NEEDS_A_LINE = ("put off", "answer taken back",', 'NEEDS_A_LINE = ("answer taken back",'),
    ('any word is taken as the kind of open', '            if j.get("open_kind") not in OPEN_KINDS:', '            if False:'),
    ('a line before the question may show why it is open', '                if i in lines and lines[i]["n"] < lines[line]["n"] or i == line:', '                if False:'),
    ("the question's own line may show why it is open", 'lines[i]["n"] < lines[line]["n"] or i == line:', 'lines[i]["n"] < lines[line]["n"]:'),
    ('an open question needs no statement of what was asked', '            if not isinstance(j.get("question"), str) or len(j["question"]) < 10:', '            if False:'),
    ('two open questions may have one number', ' or not re.fullmatch(r"Q-[0-9]{2}", j["id"]) or j["id"] in numbers:', ' or not re.fullmatch(r"Q-[0-9]{2}", j["id"]):'),
    ("an open question's number may be anything", '            if not isinstance(j.get("id"), str) or not re.fullmatch(r"Q-[0-9]{2}", j["id"]) or j["id"] in numbers:', '            if j.get("id") in numbers:'),
    ('a judgment needs no reason', '        if not isinstance(j.get("why"), str) or len(j["why"]) < 20:', '        if False:'),
    ('a line may be judged twice', '        if key in seen:\n            out.append', '        if False:\n            out.append'),
    ('a due point is not checked', '            for field, label in (("owner", "name"), ("to_ask", "who"), ("due", "words")):\n                said = j.get(field)', '            for field, label in (("owner", "name"), ("to_ask", "who")):\n                said = j.get(field)'),
    ('an item that is not in the decisions file may be named', 'len(item) != 2 or item[0] not in decisions:', 'len(item) != 2:'),
    ('a repeat may point at anything', '                if not known(j["same_as"], "same_as", j) or not first or first.get("verdict") != "open" or line not in first.get("also_raised_in", []):', '                if False:'),
    ('a line asked again may come before the question', '                if i in lines and lines[i]["n"] <= lines[line]["n"]:\n                    out.append("%s %s: %s is said to ask it again', '                if False:\n                    out.append("%s %s: %s is said to ask it again'),
    ('a question asked again is listed as a question of its own', '    return [j for j in meeting["judgments"] if j["verdict"] == "open" and j.get("same_as") is None]', '    return [j for j in meeting["judgments"] if j["verdict"] == "open"]'),
    ('an answered question is put on the list', '    return [j for j in meeting["judgments"] if j["verdict"] == "open" and j.get("same_as") is None]', '    return [j for j in meeting["judgments"] if j["verdict"] in ("open", "answered") and j.get("same_as") is None]'),
    ('a rhetorical question is put on the list', '    return [j for j in meeting["judgments"] if j["verdict"] == "open" and j.get("same_as") is None]', '    return [j for j in meeting["judgments"] if j["verdict"] in ("open", "rhetorical") and j.get("same_as") is None]'),
    ('an owner is written where none is stated', '    if said is None:\n        return NOT_STATED', '    if said is None:\n        return "the product owner"'),
    ("the due point is written in the owner's place", '"- Due: %s" % stated(record, j.get("due"), "words"),', '"- Due: %s" % stated(record, j.get("owner"), "name"),'),
    ('a quotation is cut short', '    return "%s in %s: \\"%s\\"" % (who(record, ident), ident, record["lines"][ident]["text"])', '    return "%s in %s: \\"%s\\"" % (who(record, ident), ident, record["lines"][ident]["text"][:40])'),
    ('a quotation is given the wrong speaker', '    speaker = record["lines"][ident]["speaker"]\n    role = record["roles"].get(speaker)', '    speaker = record["lines"][record["order"][0]]["speaker"]\n    role = record["roles"].get(speaker)'),
    ("a speaker's role is left out", '    return "%s, %s" % (speaker, role) if role else speaker', '    return speaker'),
    ('the lines that show why a question is open are left out', '                out += ["- Why it is open: %s. What shows it:" % j["open_kind"]] + ["  - %s" % quote(record, i) for i in j["shown_by"]]', '                out += ["- Why it is open: %s. What shows it:" % j["open_kind"]]'),
    ('the line that asks again is left out', '            for again in j.get("also_raised_in", []):\n                out.append("- Asked again by: %s" % quote(record, again))', '            pass'),
    ('the reason for the reading is left out', '            out += ["- Why this reading: %s" % j["why"],', '            out += ['),
    ('the status is always the same', '    took = "an owner is stated" if j.get("owner") else "nobody was asked to find out"', '    took = "nobody was asked to find out"'),
    ('the items waiting on a question are left out', '"; ".join("`%s` (%s)" % (i, how) for i, how in j.get("blocks", [])) or', '"" or'),
    ('the questions are not grouped', '        key = j["blocks"][0][0] if j.get("blocks") else None', '        key = None'),
    ('the count of open questions is wrong', '           "| Open questions | %d |" % len(opens),', '           "| Open questions | %d |" % len(meeting["judgments"]),'),
    ('the count of stated owners is wrong', '"| with an owner stated in the meeting | %d |" % sum(1 for j in opens if j.get("owner")),', '"| with an owner stated in the meeting | %d |" % len(opens),'),
    ('the answering line is left out of the sorting file', '        for i in j.get("answered_by", []):\n            out.append("- Answered by: %s" % quote(record, i))', '        pass'),
    ('the lines read and not judged are left out', '    out += ["- %s, %s: %s" % (i, who(record, i), why) for i, why in sorted(meeting.get("read_and_not_judged", {}).items())] or ["None."]', '    out += ["None."]'),
    ('a second build writes the file again', '        if not same:\n            with open(path, "w", encoding="utf-8", newline="\\n") as f:', '        if True:\n            with open(path, "w", encoding="utf-8", newline="\\n") as f:'),
    ('build writes though the judgments do not hold together', '    if problems:\n        raise Refused("the judgments do not hold together', '    if False:\n        raise Refused("the judgments do not hold together'),
    ('a list edited by hand is accepted', '            if sound and (on_disk != render_open(name, meeting, record) or sorting_on_disk != render_sorting(name, meeting, record)):', '            if False:'),
    ('a sorting file edited by hand is accepted', ' or sorting_on_disk != render_sorting(name, meeting, record)):', '):'),
    ('an owner changed by hand is not named', '                if got != want:\n                    problems.append("%s %s: THE OWNER', '                if False:\n                    problems.append("%s %s: THE OWNER'),
    ('an answered question on the written list is not noticed', '            if wrongly:\n                problems.append', '            if False:\n                problems.append'),
    ('a question missing from the written list is not noticed', '            if sorted(on_list) != sorted(j["line"] for j in opens):', '            if False:'),
    ('missing files are not noticed', '            problems.append("%s: the list or the sorting file is not there. Run build" % name)', '            pass'),
    ('a refusal does not change the exit code', '        print("RESULT: %d THING%s REFUSED. The list is not to be relied on until each is put right." % (len(failed), "" if len(failed) == 1 else "S"))\n        return 1', '        print("RESULT: %d THING%s REFUSED. The list is not to be relied on until each is put right." % (len(failed), "" if len(failed) == 1 else "S"))\n        return 0'),
    ("only the last meeting's refusals count", '            failed += problems\n', '            failed = problems\n'),
    ('a difference with no account is accepted', '            if not account:\n                problems.append', '            if False:\n                problems.append'),
    ("a reader's judgment that cannot be read is skipped quietly", '            problems.append("%s: %s gave a judgment that cannot be read (%r)" % (name, label, j.get("line") if isinstance(j, dict) else j))\n', ''),
    ("a reader's file that cannot be read is skipped", '                except (OSError, ValueError):\n                    raise Refused("the reader\'s file %s could not be read" % file)', '                except (OSError, ValueError):\n                    pass'),
    ('a record with the wrong number of lines is accepted', '    if len(order) != int(count.group(1)) or order !=', '    if order !='),
    ('a record whose lines are out of order is accepted', ' or order != ["U-%04d" % n for n in range(1, len(order) + 1)]:', ':'),
    ('a record with one line twice is accepted', '            if current in lines:\n                raise Refused', '            if False:\n                raise Refused'),
    ('a file that is no record is accepted', '    if not found or not count:\n        raise Refused', '    if False:\n        raise Refused'),
    ('the words of an unforeseen error are shown', '(%s). Nothing here is to be relied on." % type(surprise).__name__)', '(%s). Nothing here is to be relied on." % surprise)'),
    ('a line with a question mark may go unjudged', '        if asks(lines[ident]["text"]) and ident not in judged:\n            out.append("%s %s: the line has', '        if False:\n            out.append("%s %s: the line has'),
    ('only the plain question mark counts as one', '    return any(mark in text for mark in QUESTION_MARKS)', '    return "?" in text'),
    ("an owner's words need not be in the line cited", '                if not whole(said.get("words"), lines[at]["text"]):', '                if False:'),
    ('words inside a longer word count as being in the line', 're.search(r"(?<![A-Za-z0-9])%s(?![A-Za-z0-9])" % re.escape(words), text) is not None', 'words in text'),
    ('the line that states an owner may come before the question', '                if lines[at]["n"] < lines[line]["n"]:\n                    out.append("%s %s: the line cited for the', '                if False:\n                    out.append("%s %s: the line cited for the'),
    ("an owner need not be one of the meeting's speakers", '                    if owner not in record["roles"]:', '                    if False:'),
    ('an owner need neither have spoken the line nor be named in it', '                    if not (spoke or named or offered):', '                    if False:'),
    ('an owner named by someone else needs no confirming line', 'named = whole(owner.split(" ")[0], lines[at]["text"]) and confirmed is not None and lines[confirmed["line"]]["speaker"] == owner', 'named = whole(owner.split(" ")[0], lines[at]["text"])'),
    ("anyone's line may confirm an owner", ' and confirmed is not None and lines[confirmed["line"]]["speaker"] == owner', ' and confirmed is not None'),
    ('the confirming line is not checked', '                    if confirmed is not None and not (isinstance(confirmed, dict)', '                    if False and not (isinstance(confirmed, dict)'),
    ("the confirming line's words need not be in it", ' and whole(confirmed.get("words"), lines[confirmed["line"]]["text"])):', '):'),
    ('the owner may be the person to be asked', '                    if isinstance(j.get("to_ask"), dict) and j["to_ask"].get("who") == owner:', '                    if False:'),
    ('the person to be asked need not be named in the line', '                if field == "to_ask" and not whole(', '                if False and not whole('),
    ('a rhetorical question may carry an answering line', '        elif j.get("answered_by") or j.get("shown_by") or j.get("owner") or j.get("due") or j.get("to_ask") or j.get("id"):', '        elif False:'),
    ('a judged line may be said to be not judged', '        elif ident in judged or asks(lines[ident]["text"]):', '        elif False:'),
    ('words of a judgment may hold a line break or begin like a line of the list', '        if any(isinstance(t, str) and ("\\n" in t', '        if False and any(isinstance(t, str) and ("\\n" in t'),
    ('a stated owner is written as not stated', '"- Owner: %s" % stated(record, j.get("owner"), "name"),\n                    "- To be asked', '"- Owner: %s" % NOT_STATED,\n                    "- To be asked'),
    ('the owner is written without the line that states it', '    out = "%s. Stated in %s: \\"%s\\"" % (said[label], said["stated_in"], said["words"])', '    out = "%s" % said[label]'),
    ('the line that confirms an owner is left out of the list', '    if said.get("confirmed"):\n        out +=', '    if False:\n        out +='),
    ('a question that is half of a line is not marked as such', '            if j.get("part"):\n                out.append("  - This is', '            if False:\n                out.append("  - This is'),
    ('the person to be asked is written as not stated', '"- To be asked: %s" % stated(record, j.get("to_ask"), "who"),', '"- To be asked: %s" % NOT_STATED,'),
    ("a decision's heading in the list is not noticed", '            if re.search(r"^#+ .*\\b[DPWNO]-[0-9]{2} ·", on_disk, re.M):', '            if False:'),
    ("an open item's heading (O-) in the list is not noticed", '[DPWNO]-[0-9]{2} ·", on_disk', '[DPWN]-[0-9]{2} ·", on_disk'),
    ('a reader who judged otherwise counts as agreeing', '    if x["verdict"] != y["verdict"]:\n        return False', '    if False:\n        return False'),
    ('a different number of judgments for one line counts as agreeing', 'a is not None and b is not None and len(a) == len(b)\n', 'a is not None and b is not None\n'),
    ('only the first judgment of a line is compared', 'all(same_judgment(x, y) for x, y in zip(sorted(a, key=lambda x: str(x.get("part", ""))), sorted(b, key=lambda x: str(x.get("part", "")))))', 'same_judgment(a[0], b[0])'),
    ('another owner counts as agreeing', ' and said(x, "owner", "name") == said(y, "owner", "name")', ''),
    ('another due point counts as agreeing', 'said(x, "due", "words") == said(y, "due", "words") and ', ''),
    ('another person to be asked counts as agreeing', ' and said(x, "to_ask", "who") == said(y, "to_ask", "who"))', ')'),
    ('another answering line counts as agreeing', '        return bool(set(x.get("answered_by") or []) & set(y.get("answered_by") or []))', '        return True'),
    ('a repeat judged a question of its own counts as agreeing', '(x.get("same_as") or None) == (y.get("same_as") or None) and ', ''),
    ('a line only one of the two judged is not noticed', 'alike = (a is not None and b is not None and len(a) == len(b)', 'alike = (a is None or b is None or len(a) == len(b)'),
    ('a reader who skipped a meeting is not noticed', '        return 0, [], ["%s: %s gave no judgments for this meeting" % (name, label)]', '        return 0, [], []'),
    ("a reader's judgment that cannot be read is passed over in silence", '            problems.append("%s: %s gave a judgment that cannot be read', '            (lambda *a: None)("%s: %s gave a judgment that cannot be read'),
    ('an account covers whatever the reader says of the line later', ' and entry.get("they_said") == said[1] else None', ' else None'),
    ('an account written for one reader covers another', 'entry = (disputes.get((name, line)) or {}).get(label)', 'entry = next(iter((disputes.get((name, line)) or {}).values()), None)'),
    ('a difference with no account is not refused', '            if not account:\n                problems.append("%s %s: %s judged it differently', '            if False:\n                problems.append("%s %s: %s judged it differently'),
    ('with no other reader, the check does not say so', '    if not readers:\n        print("NO OTHER READER', '    if False:\n        print("NO OTHER READER'),
    ('an unforeseen error ends as a pass', 'Nothing here is to be relied on." % type(surprise).__name__)\n        return 1', 'Nothing here is to be relied on." % type(surprise).__name__)\n        return 0'),
    ('a row of the record that is neither heading nor words is skipped', '        elif row.strip() and not ANCHOR.fullmatch(row.strip()) and not (current and re.fullmatch(r"\\*[^*]+\\*", row.strip())):', '        elif False:'),
    ("a speaker who is not in the record's list is accepted", '            if heading.group(4).strip() not in roles:', '            if False:'),
    ('a line with no words is accepted', '        if not lines[ident]["text"]:\n            raise Refused("%s: the line %s has no words"', '        if False:\n            raise Refused("%s: the line %s has no words"'),
    ('the word Utterances inside a line splits the record', 're.split(r"^## Utterances$", text, maxsplit=1, flags=re.M)', 'text.split("## Utterances", 1)'),
    ('a line holding one open and one answered question is refused', ' - {j["line"] for j in meeting["judgments"] if j["verdict"] == "open"}\n            wrongly', '\n            wrongly'),
    ('the owner line is not read back from the written list', '                if got != want:', '                if False:'),
    ('the files on disk are not compared with what the judgments give', '            if sound and (on_disk != render_open(', '            if False and (on_disk != render_open('),
    ('every meeting is said to be made up', '(" The meeting is made up." if meeting.get("made_up") else "")', '" The meeting is made up."'),
    ("the record's escapes are dropped from quotations", 'lines[ident]["text"] = " ".join(lines[ident]["text"])   ', 'lines[ident]["text"] = " ".join(lines[ident]["text"]).replace("\\\\", "")   '),
]

NOT_PLANTED = [
    ("the checksum of the record is left out of the files", "it would change the files, and the test that reads the files back from disk would then fail only because they differ; it shows nothing about a judgment."),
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
    with open(os.path.join(folder, SKILL, "questions.py"), "w", encoding="utf-8") as f:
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
    with open(os.path.join(PARTICIPANT, SKILL, "questions.py"), encoding="utf-8") as f:
        source = f.read()
    before = git_state()
    temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-oq-bugs-"))
    lines = ["Planted bugs: one at a time, in a copy of questions.py, with the tests run against the copy",
             "ba-open-questions, attempt ba-attempt-009. Made by scripts/planted_bugs.py.", ""]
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
        "No bug here is a wrong reading of a transcript. A program cannot plant one, and the tests cannot catch one."]
    if not only:
        with open(os.path.join(ATTEMPT, "logs", "planted-bugs.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
    print("\n".join(line for line in lines if not line.startswith("  caught")))
    return 0 if not missed and not unplanted and same else 1


if __name__ == "__main__":
    sys.exit(main())
