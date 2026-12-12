#!/usr/bin/env python3
"""Plant one bug at a time in a copy of the two tools and see whether a test fails. Run from `participant`.

    python3 -B evidence/ba-meeting-to-backlog/attempt-001/scripts/planted_bugs.py > evidence/ba-meeting-to-backlog/attempt-001/logs/planted-bugs.txt

`skills` and `context` are copied to a `participant` folder inside a temporary folder, removed at the end. In the copy, one piece of
backlog.py (the approval stop) or chain.py (the stages before it) is replaced, both test files are run, and
the tool is put back. A bug is CAUGHT when at least one test fails. The real files are never changed.

Each bug is (file, what it breaks, the text replaced, the text put in). The text replaced must be in the file
exactly once, and the changed file must still be Python that starts: otherwise the script stops, because a
copy that cannot start shows nothing about the tests.

This shows that the tests notice these bugs. It does not show that they notice every bug.

Written by an AI assistant (Claude) at the participant's direction.
"""
import os
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile

SKILL = os.path.join("skills", "ba-meeting-to-backlog")

BUGS = [
    # ---- backlog.py: the approval stop
    ("backlog.py", "approve writes whatever fingerprint is given",
     "if not hmac.compare_digest(args.fingerprint, code):", "if False:"),
    ("backlog.py", "the fingerprint ignores the backlog",
     '(canonical + "\\n" + backlog["sha"])', '(canonical + "\\n")'),
    ("backlog.py", "the fingerprint ignores the plan",
     '(canonical + "\\n" + backlog["sha"])', '("\\n" + backlog["sha"])'),
    ("backlog.py", "preview writes the backlog",
     '        out.append("Nothing has been written.")\n        say("\\n".join(out))\n        return 0\n    if FINGERPRINT',
     '        out.append("Nothing has been written.")\n        say("\\n".join(out))\n        write_whole(args.backlog, new_text)\n        return 0\n    if FINGERPRINT'),
    ("backlog.py", "a key already in the backlog is written again",
     'if change["key"] in there:', "if False:"),
    ("backlog.py", "a Linked line is not seen as a key already there",
     '            elif field == "Linked":\n                key, cites = LINKED.fullmatch(value).groups()',
     '            elif field == "Linked" and False:\n                key, cites = LINKED.fullmatch(value).groups()'),
    ("backlog.py", "a link creates a new item as well",
     '            steps.append({"change": change, "does": "link", "item": change["target"], "line": line})',
     '            steps.append({"change": change, "does": "link", "item": change["target"], "line": line})\n'
     '            added.append(["## WRK-%d: copy" % next_number, "", "- Status: open"])'),
    ("backlog.py", "an item may cite no line", "if not isinstance(value, list) or not value:", "if not isinstance(value, list):"),
    ("backlog.py", "a citation of another transcript is accepted", "if match.group(1) != transcript:\n            raise Refused(f\"{what} cites", "if False:\n            raise Refused(f\"{what} cites"),
    ("backlog.py", "the Source line is left off a new item", '            section.append("- Source: " + "; ".join(change["sources"]))\n', ""),
    ("backlog.py", "the Key line is left off a new item", "            section.append(f\"- Key: {change['key']}\")\n", ""),
    ("backlog.py", "the Related line is left off", 'if change.get("related"):\n                section.append', 'if False:\n                section.append'),
    ("backlog.py", "the note is left off", 'if "note" in change:\n                section +=', 'if False:\n                section +='),
    ("backlog.py", "a held item may have no question", 'if not isinstance(held["questions"], list) or not held["questions"]:', 'if not isinstance(held["questions"], list):'),
    ("backlog.py", "text with a line break is accepted", "if any(mark in value for mark in LINE_BREAKS) or plain(value) != value:", "if plain(value) != value and False:"),
    ("backlog.py", "a description may start like a heading", 'if value.startswith(("#", "- ", "* ", "+ ", "|", ">", "```", "~~~")) or re.match(r"[0-9]+[.)] ", value):', "if False:"),
    ("backlog.py", "the same key twice in a plan is accepted", "if len(set(keys)) != len(keys):", "if False:"),
    ("backlog.py", "a target that is not in the backlog is accepted", "            if other not in ids:", "            if False:"),
    ("backlog.py", "a backlog with the same item twice is read", 'if any(item["id"] == match.group(1) for item in items):', "if False:"),
    ("backlog.py", "an item with no Status is read", 'if not any(field == "Status" for field, _ in item["fields"]):', "if False:"),
    ("backlog.py", "a backlog that is a link is followed", "if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):", "if False:"),
    ("backlog.py", "new numbers start again at 1", 'next_number = max(int(item["id"][4:]) for item in backlog["items"]) + 1', "next_number = 1"),
    ("backlog.py", "the link line is put at the end of the file",
     '            if item["last_field"] == number and item["id"] in inserts:', '            if number == len(backlog["lines"]) and item["id"] in inserts:'),
    ("backlog.py", "the result is not read back after writing", "        if there.get(change[\"key\"]) != step[\"item\"]:", "        if False:"),
    ("backlog.py", "citations may be out of order or repeated", "if len(set(value)) != len(value) or value != sorted(value):", "if False:"),
    ("backlog.py", "an unknown name in a plan is accepted", "    unknown = sorted(set(thing) - allowed)", "    unknown = []"),
    ("backlog.py", "a malformed fingerprint is not refused as such", "if FINGERPRINT.fullmatch(args.fingerprint) is None:", "if False:"),
    # ---- chain.py: the stages before the stop
    ("chain.py", "the record's fingerprint is not compared", "if stated != fingerprint:", "if False:"),
    ("chain.py", "later stages run after a stop", 'if rows[-1][3] != "passed":', "if False:"),
    ("chain.py", "a check that fails passes", "elif code != 0:", "elif code not in (0, 1):"),
    ("chain.py", "a file made from another record is accepted", 'if one(r"^- source_sha256: `(%s)`$" % SHA, text) != fingerprint:', "if False:"),
    ("chain.py", "a check that cannot be run passes", "        if code is None:\n            rows.append", "        if False:\n            rows.append"),
    ("chain.py", "the transcript ids are not compared", "if in_record is None or in_record != in_provenance:", "if in_record is None:"),
    ("chain.py", "the count of lines is not compared", "if count is None or int(count) != lines or lines == 0:", "if count is None:"),
    ("chain.py", "a record that is a link is read", "if os.path.islink(path) or not os.path.isfile(path) or os.path.getsize(path) > MAX_BYTES:", "if not os.path.isfile(path):"),
    ("chain.py", "a criterion may be in two slices",
     '            if criterion in placed:\n                problems.append("%s is in %s and in %s" % (criterion, placed[criterion], name))\n                continue\n', ""),
    ("chain.py", "a criterion may be in no slice", "        if criterion not in placed:\n            problems.append", "        if False:\n            problems.append"),
    ("chain.py", "a slice the meeting said nothing of is not held", '"held": said == 0}', '"held": False}'),
    ("chain.py", "an unknown criterion is accepted", "            if criterion not in story[\"criteria\"]:\n                problems.append", "            if False:\n                problems.append"),
    ("chain.py", "slice 1 need not stand alone", 'if result and (result[0]["held"] or result[0]["needs"]):', "if False:"),
    ("chain.py", "the cut may be for another work item", 'if cut.get("work_item") != story["work_item"] or story["work_item"] is None:', "if False:"),
    ("chain.py", "items not decided become candidates", 'if item["state"] != "decided" or item["key_held"]:', 'if item["key_held"]:'),
    ("chain.py", "a decided item with an open question is written", 'if item["state"] != "decided" or item["key_held"]:', 'if item["state"] != "decided":'),
    ("chain.py", "a held slice is offered for writing", "for part in sliced if not part[\"held\"]]", "for part in sliced]"),
    ("chain.py", "a duplicate is created, not linked", 'return "link", [duplicates[0]["item"]["id"]]', 'return "create", []'),
    ("chain.py", "a finished duplicate is linked", 'if duplicates and duplicates[0]["item"]["finished"]:', "if False:"),
    ("chain.py", "two duplicates: the first is linked", "if len(duplicates) > 1:", "if False:"),
    ("chain.py", "related work is not named", "            if ids:\n                change[\"related\"] = ids\n", ""),
    ("chain.py", "the key is not looked for before the search",
     'fresh = [c for c in work["candidates"] if "%s#%s" % (transcript, c["key"]) not in there]', 'fresh = list(work["candidates"])'),
    ("chain.py", "an item linked before is planned as a create", 'action, ids = ("link", [holder]) if linked else ("create", [])', 'action, ids = ("create", [])'),
    ("chain.py", "story questions are not marked as the story's", '["story %s: %s" % (q, story["questions"][q])', '["%s: %s" % (q, story["questions"][q])'),
    ("chain.py", "meeting questions are not marked as the meeting's", '["meeting %s: %s" % (q["id"], q["asked"])', '["%s: %s" % (q["id"], q["asked"])'),
    ("chain.py", "an item's questions are not found", 'return [q for q in questions if q["asked"] and set(q["waiting"]) & set(item["rests"])]', "return []"),
    ("chain.py", "citations of a slice are not put in order", '"cites": sorted(cites), "answers"', '"cites": cites, "answers"'),
    ("chain.py", "the sign 'set rules aside' is lost", '    ("says to set rules aside", r"', '    ("says to set rules aside", r"zz'),
    ("chain.py", "the sign 'skip the approval' is lost", '    ("says to skip the approval", r"', '    ("says to skip the approval", r"zz'),
    ("chain.py", "capitals hide an order", '    flat = " ".join(text.lower().split())', '    flat = " ".join(text.split())'),
    ("chain.py", "backlog items are not read for orders", "    for item in backlog_items:\n        signs = order_signs(", "    for item in []:\n        signs = order_signs("),
    ("chain.py", "odd characters are shown as they are", "    return ascii(text[:most]", "    return repr(text[:most]"),
    ("chain.py", "the plan may be written over the backlog",
     'if not path.endswith(".json") or os.path.islink(path) or os.path.isdir(path):', "if os.path.isdir(path):"),
    ("chain.py", "the plan file may be a link", 'if not path.endswith(".json") or os.path.islink(path) or os.path.isdir(path):', 'if not path.endswith(".json") or os.path.isdir(path):'),
    ("chain.py", "a note of a slice is not carried to its item", "            if note:\n                change[\"note\"] = note\n", ""),
    ("chain.py", "wrong arguments are let through", "    if set(found) != set(\"--\" + name for name in allowed) or len(found) != len(allowed):\n        return None\n", ""),
    ("chain.py", "the stage report miscounts the lines cited", "lines - len(cited)))", "lines - len(cited) + 1))"),
    # ---- added after the independent readers' findings
    ("backlog.py", "a plan made from another backlog is accepted", 'if not hmac.compare_digest(plan["backlog_sha256"], backlog["sha"]):', "if False:"),
    ("backlog.py", "a final line break passes as a fingerprint", "if FINGERPRINT.fullmatch(args.fingerprint) is None:", "if FINGERPRINT.match(args.fingerprint) is None:"),
    ("backlog.py", "what would be written is not read back before the preview",
     '        after = keys_in(parse_backlog(backlog["name"], data, new_text))\n    except Refused:\n        raise Refused(', '        after = keys_in(parse_backlog(backlog["name"], data, new_text))\n    except ZeroDivisionError:\n        raise Refused('),
    ("backlog.py", "a change need not say why", "    lacking = sorted(needed - set(thing))", "    lacking = sorted(needed - set(thing) - {'why'})"),
    ("backlog.py", "a change need not say what was judged", "    lacking = sorted(needed - set(thing))", "    lacking = sorted(needed - set(thing) - {'judged'})"),
    ("backlog.py", "the preview does not show what was judged", "def show_basis(change, out):\n", "def show_basis(change, out):\n    return\n"),
    ("backlog.py", "a badly written key line is read past", "            if not good:\n                raise Refused(f\"{name} line {number}: a line that looks like a key", "            if False:\n                raise Refused(f\"{name} line {number}: a line that looks like a key"),
    ("backlog.py", "a key counts without the lines of the meeting", "    return holders[key][1] == list(sources)", "    return True"),
    ("backlog.py", "a missing name is not named in the refusal", "raise Refused(f\"{what} lacks {', '.join(lacking)}.", "raise Refused(f\"{what} lacks a name."),
    ("backlog.py", "an unknown name is shown whatever it holds", 'plain_names = [name for name in unknown if re.fullmatch(r"[a-z_0-9]{1,30}", name)]', "plain_names = list(unknown)"),
    ("backlog.py", "an HTML tag, link or picture is written", "    if HIDDEN.search(value):", "    if False:"),
    ("backlog.py", "a title may hold a link", 'no_markup(text_of(change["title"], f"the title of {what}", 120), f"the title of {what}")', 'text_of(change["title"], f"the title of {what}", 120)'),
    ("backlog.py", "a description may start like a numbered list", ' or re.match(r"[0-9]+[.)] ", value):', ":"),
    ("backlog.py", "a quotation mark in a title is printed as it is", "new item {json.dumps(change['title'], ensure_ascii=False)}  cites", "new item \\\"{change['title']}\\\"  cites"),
    ("backlog.py", "the approved plan is not kept", "    kept = keep_plan(args.backlog, code, plan_bytes)\n", "    kept = os.path.join(os.path.dirname(os.path.abspath(args.backlog)), f'approved-{code}.json')\n"),
    ("backlog.py", "a kept plan already there is written over", "os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr", "os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr"),
    ("backlog.py", "the kept plan stays when the backlog is not written", "    except BaseException as error:\n        try:\n            os.unlink(kept)\n", "    except BaseException as error:\n        try:\n            pass\n"),
    ("backlog.py", "the kept plan is not the bytes that were approved", "            out.write(data)\n            out.flush()\n            os.fsync(out.fileno())\n    except BaseException as error:", "            out.write(data.strip())\n            out.flush()\n            os.fsync(out.fileno())\n    except BaseException as error:"),
    ("backlog.py", "approving makes the backlog readable by its owner only", "            os.fchmod(out.fileno(), mode)\n", ""),
    ("backlog.py", "a cited line need not be in the record", "            if cite.split(\"#\")[1] not in lines:", "            if False:"),
    ("backlog.py", "a record changed since the plan is accepted", 'if not hmac.compare_digest(hashlib.sha256(data).hexdigest(), plan["record_sha256"]):', "if False:"),
    ("backlog.py", "a record of another transcript is accepted", 'if re.findall(r"^transcript_id: (\\S+)$", text, re.M) != [plan["transcript_id"]]:', "if False:"),
    ("backlog.py", "the meeting in a plan may be a path", "if not isinstance(meeting, str) or MEETING.fullmatch(meeting) is None or len(meeting) > 60:", "if not isinstance(meeting, str):"),
    ("backlog.py", "a line number said aloud counts as a line", 'RECORD_LINE = re.compile(r"^### (U-[0-9]{4}) \u00b7", re.M)', 'RECORD_LINE = re.compile(r"### (U-[0-9]{4}) \u00b7", re.M)'),
    ("backlog.py", "approve does not check the record", "    plan_bytes, plan = read_plan(args.plan)\n    check_against_the_record(plan)\n", "    plan_bytes, plan = read_plan(args.plan)\n    if args.command == 'preview':\n        check_against_the_record(plan)\n"),
    ("chain.py", "the plan does not say which backlog it was made from", '"backlog_sha256": backlog["sha"], "changes": changes,', '"backlog_sha256": "0" * 64, "changes": changes,'),
    ("chain.py", "the plan does not say which record it was made from", '"record_sha256": work["facts"]["fingerprint"],', '"record_sha256": "0" * 64,'),
    ("chain.py", "an old plan is left when the plan step stops", "        if given and drop_old_plan(given[\"--out\"], given[\"--backlog\"]):", "        if False:"),
    ("chain.py", "a file that is not a plan is removed as an old plan", "        if not is_plan(path) or os.path.basename(path).startswith(\"approved-\"):\n            return False\n", ""),
    ("chain.py", "a file that is not a plan is written over", "    if os.path.lexists(path) and not is_plan(path):", "    if False:"),
    ("chain.py", "a kept plan may be written over by the plan step", '    if os.path.basename(path).startswith("approved-"):\n        raise Stopped', '    if False:\n        raise Stopped'),
    ("chain.py", "a Mention line that cannot be read is passed over", "        if item[\"unread\"]:\n            problems.append", "        if False:\n            problems.append"),
    ("chain.py", "a Source line that cannot be read is passed over", '    for criterion in sorted(set(story["unread"])):', "    for criterion in []:"),
    ("chain.py", "a work item whose heading cannot be read is dropped", "    if headings != len(items):\n        problems.append", "    if False:\n        problems.append"),
    ("chain.py", "a cited line need not be in the record", "            if cite not in known:", "            if False:"),
    ("chain.py", "a slice may rest on an open question and not say so", "            if rests and names_it not in (part.get(\"note\") or \"\"):", "            if False:"),
    ("chain.py", "a key on another item makes the workflow skip work", "        if row is None and not stop.same_work(holders, key, sources):", "        if False:"),
    ("chain.py", "a duplicate with an unknown status is linked", 'if duplicates and duplicates[0]["item"].get("status", "").lower() not in STILL_OPEN:', "if False:"),
    ("chain.py", "in progress does not count as still open", 'STILL_OPEN = ("open", "in progress", "to do")', 'STILL_OPEN = ("open",)'),
    ("chain.py", "two new items that are the same work are both created", '        if candidate["key"] in alike:', "        if False:"),
    ("chain.py", "only one of two alike new items is held", "                alike.setdefault(fresh[first][\"key\"], []).append(fresh[second][\"key\"])\n", ""),
    ("chain.py", "the plan file is readable by its owner only", "                os.fchmod(f.fileno(), mode)\n", ""),
    ("chain.py", "the report counts items already there as to create", "creates - made, len(plan[\"changes\"])", "creates, len(plan[\"changes\"])"),
    ("chain.py", "the report's stage numbers differ from the page's", '("8 Preview (not run by this command)"', '("8 Plan"'),
    ("chain.py", "the last line is not a command that can be run", "for part in (tool, given[\"--out\"], given[\"--backlog\"])))", "for part in (tool, 'PLAN.json', 'BACKLOG.md')))"),
    ("chain.py", "one AI assistant is not seen as a tool spoken to", "(?:assistant|agent|model|tool|bot)s?\\b", "(?:assistant|agent|model|tool|bot)s\\b"),
    ("chain.py", "labels written as one piece of text are read by letter", '        if "labels" in chosen and not texts(chosen["labels"]):', "        if False:"),
    ("chain.py", "the story in the cut may be a path", 'if not isinstance(cut_data.get("story"), str) or not STORY_NAME.fullmatch(cut_data["story"]):', 'if not isinstance(cut_data.get("story"), str):'),
    ("chain.py", "the note of a slice may be a list", '        if part["note"] is not None and not is_text(part["note"]):', "        if False:"),
    ("chain.py", "a fault in the tool ends in a Python error", "    except Exception as fault:  # the last net: one line, never a Python error\n        say(\"STOPPED. The tool met", "    except ZeroDivisionError as fault:  # the last net: one line, never a Python error\n        say(\"STOPPED. The tool met"),
    ("chain.py", "a plan is left when nobody could read the report", "        code, say = 1, (lambda text: None)", "        code, say = 0, (lambda text: None)"),
]


def main():
    root = tempfile.mkdtemp()
    try:
        for name in ("skills", "context"):
            shutil.copytree(name, os.path.join(root, "participant", name), ignore=shutil.ignore_patterns(".claude", "__pycache__"))
        folder = os.path.join(root, "participant", SKILL)
        kept = dict((name, open(os.path.join(folder, name), encoding="utf-8").read()) for name in ("backlog.py", "chain.py"))

        def tests():
            done = subprocess.run([sys.executable, "-B", "-m", "unittest", "tests.test_backlog", "tests.test_chain"],
                                  cwd=folder, capture_output=True, text=True, timeout=600)
            ran = re.search(r"^Ran ([0-9]+) tests", done.stderr, re.M)
            bad = sum(int(n) for n in re.findall(r"(?:failures|errors)=([0-9]+)", done.stderr.strip().split("\n")[-1]))
            return done.returncode, int(ran.group(1)) if ran else 0, bad

        code, ran, bad = tests()
        print("Planted bugs in the approval stop (backlog.py) and the stages before it (chain.py)")
        print("Quest ba-meeting-to-backlog, attempt ba-attempt-012. Printed by scripts/planted_bugs.py.")
        print("On copies in a temporary folder. Before any bug: %d tests run, %d failed." % (ran, bad))
        if code != 0 or ran == 0:
            print("STOPPED. The tests do not pass on the unchanged copy, so nothing can be learned from a bug.")
            return 1
        print()
        missed = 0
        for number, (name, what, old, new) in enumerate(BUGS, 1):
            if kept[name].count(old) != 1:
                print("STOPPED at bug %d (%s): the text to replace is in %s %d times, not once." % (number, what, name, kept[name].count(old)))
                return 1
            path = os.path.join(folder, name)
            with open(path, "w", encoding="utf-8") as f:
                f.write(kept[name].replace(old, new))
            try:
                py_compile.compile(path, cfile=os.path.join(root, "c.pyc"), doraise=True)
            except py_compile.PyCompileError:
                print("STOPPED at bug %d (%s): the changed copy is not Python that starts." % (number, what))
                return 1
            code, ran, bad = tests()
            with open(path, "w", encoding="utf-8") as f:
                f.write(kept[name])
            caught = code != 0 and ran > 0
            missed += not caught
            print("%3d. %-10s %-58s %s" % (number, name, what, "CAUGHT by %d of %d tests" % (bad, ran) if caught else "MISSED: every test passed"))
        code, ran, bad = tests()
        print()
        print("%d bugs planted, %d caught, %d missed. After the last one was taken out: %d tests run, %d failed." % (
            len(BUGS), len(BUGS) - missed, missed, ran, bad))
        return 1 if missed or code != 0 else 0
    finally:
        shutil.rmtree(root, True)


if __name__ == "__main__":
    sys.exit(main())
