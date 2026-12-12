#!/usr/bin/env python3
"""Plant one deliberate fault at a time in a COPY of agenda.py and see whether the tests notice.

    python3 -B planted_bugs.py            writes ../logs/planted-bugs.txt
    python3 -B planted_bugs.py --dry      prints the same text and writes nothing
    python3 -B planted_bugs.py --dry 2 3  only those bugs

The real tool is never changed: each bug is planted in a copy in a temporary folder, which is then removed.
"Noticed" means at least one test fails against the damaged copy.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
SKILL = os.path.join("skills", "scrum-review-agenda")
DATA = os.path.join("context", "scrum", "review")

# number, group, what the damaged tool does, the text to find (once), what to put in its place
# Groups: F finished or not; E evidence; T the time box and the order; R reading the list strictly;
# W the file it writes; C the check; H wrong use.
BUGS = [
    (1, 'F', 'puts an item on the agenda that is marked done with a criterion not met',
     '        elif unmet:\n            # Partly', '        elif False:\n            # Partly'),
    (2, 'F', 'puts an item on the agenda that is not marked done, when its criteria are all met',
     '        if item["status"] != "done":\n            why', '        if item["status"] != "done" and unmet:\n            why'),
    (3, 'F', "reads 'not met' as met",
     'criteria.append((number, words, verdict == "met"))', 'criteria.append((number, words, True))'),
    (4, 'F', 'counts only the first criterion of an item',
     'unmet = [number for number, _, met in item["criteria"] if not met]\n        some',
     'unmet = [number for number, _, met in item["criteria"][:1] if not met]\n        some'),
    (5, 'F', 'accepts an item with no criterion at all',
     '    if not criteria:', '    if False:'),
    (6, 'F', 'lists a partly finished item among the gaps and not among the unfinished',
     'not_finished.append({"item": item, "why": "Marked done, and %s not met." % some})',
     'gaps.append({"item": item, "why": "Marked done, and %s not met." % some})'),
    (7, 'F', 'says an item in progress is not started',
     'why = "In progress." if item["status"] == "in progress" else "Not started."', 'why = "Not started."'),
    (8, 'E', 'puts a done item with no evidence link on the agenda',
     '        elif not item["evidence"]:', '        elif False:'),
    (9, 'E', 'puts an item on the agenda whose evidence file is not there',
     '    if not os.path.lexists(full):\n        return "Its evidence file %s is not there." % path, ""',
     '    if not os.path.lexists(full):\n        return "", "Something"'),
    (10, 'E', 'accepts evidence that was written for another item',
     '    if found["Item"] != key:', '    if False:'),
    (11, 'E', 'accepts evidence that does not say what can be shown',
     '    if not says_something(found.get("Can be shown", "")):', '    if False and found.setdefault("Can be shown", ""):'),
    (12, 'E', 'accepts an evidence file with lines it does not know',
     '            if not match or match.group(1) in found:', '            if match and match.group(1) in found:'),
    (13, 'E', 'takes the last of two Item lines in an evidence file',
     '            if not match or match.group(1) in found:', '            if not match:'),
    (14, 'E', 'reads an evidence file through a comment',
     '        if hidden(line):\n            return shape, ""', '        if False:\n            return shape, ""'),
    (15, 'E', 'follows an evidence folder that is a link',
     '    if os.path.islink(os.path.join(folder, "evidence")):', '    if False:'),
    (16, 'E', 'follows an evidence file that is a link',
     '    if not stat.S_ISREG(info.st_mode):', '    if False:'),
    (17, 'E', 'accepts an evidence link that leads out of the evidence folder',
     '    if "Evidence" in found and not EVIDENCE.match(found["Evidence"]):', '    if False:'),
    (18, 'E', 'sends every evidence fault to one reason',
     '        return "Its evidence file names %s, not this item." % found["Item"], ""', '        return shape, ""'),
    (19, 'E', 'gives a refusal for an evidence file with Windows line endings where a gap is due',
     '    except Refused:\n        return "Its evidence file %s is not an ordinary text file that can be read." % path, ""',
     '    except KeyError:\n        return "", ""'),
    (20, 'T', 'lets a smaller item jump ahead of one that does not fit',
     '        if stopped:\n', '        if False:\n'),
    (21, 'T', 'keeps an item off that fits the time box exactly',
     'elif planned + minutes > got["time_box"]:', 'elif planned + minutes >= got["time_box"]:'),
    (22, 'T', 'takes no notice of the time box',
     'elif planned + minutes > got["time_box"]:', 'elif False:'),
    (23, 'T', 'orders the agenda as the list is written and not by rank',
     'for entry in sorted(shown, key=lambda entry: entry["item"]["rank"]):', 'for entry in shown:'),
    (24, 'T', 'orders the agenda with the highest rank number first',
     'for entry in sorted(shown, key=lambda entry: entry["item"]["rank"]):',
     'for entry in sorted(shown, key=lambda entry: -entry["item"]["rank"]):'),
    (25, 'T', 'lets two items share a rank',
     '        if item["rank"] is not None and item["rank"] in ranked:', '        if False:'),
    (26, 'T', 'accepts an item marked done with no rank or no minutes',
     '        if found["Status"] == "done" and name not in found:', '        if False:'),
    (27, 'T', 'says how much time was left wrongly',
     'left = got["time_box"] - planned', 'left = got["time_box"]'),
    (28, 'T', 'gives the unused minutes wrongly',
     '"unused": got["time_box"] - planned,', '"unused": got["time_box"],'),
    (29, 'T', 'accepts a time box of nought',
     '    return int(value) if re.match(r"^[1-9][0-9]{0,2}$", value) and int(value) <= most else None',
     '    return int(value) if re.match(r"^[0-9]{1,3}$", value) and int(value) <= most else None'),
    (30, 'T', 'does not say which item the agenda stopped at',
     'entry["why"] = "It stands after %s, where the agenda stopped." % stopped',
     'entry["why"] = "It needs %s and 0 were left." % count(minutes)'),
    (31, 'R', 'reads past a comment in the list',
     '        if hidden(line):\n            raise', '        if False:\n            raise'),
    (32, 'R', 'takes the last of two lines with one name',
     '    elif name in found:', '    elif False:'),
    (33, 'R', 'skips a line with a name it does not know',
     '    if criterion == (name in known and number is None):\n        raise',
     '    if criterion == (name in known and number is None):\n        return\n        raise'),
    (34, 'R', 'accepts the same item twice',
     '            if any(item["key"] == line[4:] for item in items):', '            if False:'),
    (35, 'R', 'accepts a status it does not know',
     '    if found["Status"] not in STATUSES:', '    if False:'),
    (36, 'R', 'accepts criteria that are not numbered in order',
     '        if number != len(criteria) + 1:', '        if False:'),
    (37, 'R', 'takes a criterion that says neither met nor not met as not met',
     '        if not bar or verdict not in ("met", "not met"):', '        if not bar:'),
    (38, 'R', 'reads text under an item that is not one of its lines as nothing',
     '            if not line.startswith("- "):\n                raise', '            if not line.startswith("- "):\n                continue\n                raise'),
    (39, 'R', 'takes a quotation or an indented line outside the items as plain words',
     '        elif not empty(line) and not words_only(line):\n            # Plain', '        elif False:\n            # Plain'),
    (40, 'R', 'prints back a value it refuses',
     'raise Refused("%s has a Status that is not one of: %s" % (who, ", ".join(STATUSES)))',
     'raise Refused("%s has a Status that is not one of: %s" % (who + " " + found["Status"], ", ".join(STATUSES)))'),
    (41, 'R', 'lets a double quote stand in what a person wrote',
     'ALLOWED = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ,\'-():;/%.!?")',
     'ALLOWED = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ,\'-():;/%.!?\\"")'),
    (42, 'R', 'takes a full stop as a title',
     '    return is_plain(text, most) and bool(re.search(r"[A-Za-z]{2}", text))', '    return is_plain(text, most)'),
    (43, 'R', 'accepts a value with a space after it',
     '    if value != value.strip():', '    if False:'),
    (44, 'R', 'reads a list with no time box',
     '        if wanted not in top:', '        if wanted not in top and wanted != "Time box":'),
    (45, 'W', 'writes over a file it did not write',
     '    if len(top) != 3 or not top[0].startswith(TITLE) or top[1] != "" or top[2] != MARK:', '    if False:'),
    (46, 'W', 'takes any file with its mark for its own',
     '    if len(top) != 3 or not top[0].startswith(TITLE) or top[1] != "" or top[2] != MARK:',
     '    if len(top) != 3 or top[2] != MARK:'),
    (47, 'W', 'removes a file with the working name that it did not make',
     '    if os.path.lexists(os.path.join(folder, "." + AGENDA + ".part")):\n        raise',
     '    if os.path.lexists(os.path.join(folder, "." + AGENDA + ".part")):\n        os.remove(os.path.join(folder, "." + AGENDA + ".part"))\n    if False:\n        raise'),
    (48, 'W', 'leaves its working file behind when the agenda cannot be put in place',
     '            if made and os.path.lexists(beside):', '            if False:'),
    (49, 'W', 'writes through an agenda that is a link',
     '    if os.path.islink(path) or not os.path.isfile(path):\n        raise', '    if False:\n        raise'),
    (50, 'W', 'writes the summary on two lines',
     '"Summary: " + summary, "",', '"Summary:", summary, "",'),
    (51, 'W', 'leaves the summary out',
     'MARK, "", "Summary: " + summary, "",', 'MARK, "",'),
    (52, 'W', 'writes a person\'s title without quotes',
     '    return "%s %s" % (entry["item"]["key"], quoted(entry["item"]["title"]))',
     '    return "%s %s" % (entry["item"]["key"], entry["item"]["title"])'),
    (53, 'W', 'leaves the gap section out when it writes',
     'lines += ["- %s. %s" % (named(entry), entry["why"]) for entry in got["gaps"]] or ["None."]', 'lines += ["None."]'),
    (54, 'W', 'does not say what was left out for time',
     '              for entry in got["left_out"]] or ["None."]', '              for entry in []] or ["None."]'),
    (55, 'W', 'does not state the rule of order',
     '             "- Order: by the stakeholder rank a person gave each item, lowest first",\n', ''),
    (56, 'W', 'says one minute as 1 minutes',
     '    return "%d minute%s" % (minutes, "" if minutes == 1 else "s")', '    return "%d minutes" % minutes'),
    (57, 'W', 'says the agenda was written when it was unchanged',
     '"unchanged" if old == text else "written for the first time" if old is None else "changed"',
     '"written for the first time" if old is None else "changed"'),
    (58, 'W', 'works through a folder that is a link',
     '        if os.path.islink(folder) or not os.path.isdir(folder):', '        if not os.path.isdir(folder):'),
    (59, 'C', 'does not notice an unfinished item typed onto the agenda',
     '            elif unmet:\n                wrong', '            elif False:\n                wrong'),
    (60, 'C', 'does not notice an item on the agenda that is not marked done',
     '            if item["status"] != "done":\n                wrong', '            if False:\n                wrong'),
    (61, 'C', 'does not notice an agenda item that is not in the list',
     '        elif key not in by_key:\n            wrong.append', '        elif key not in by_key:\n            ().count'),
    (62, 'C', 'does not notice evidence that is not there',
     '    if os.path.islink(full) or not os.path.isfile(full):\n        return "that is not there"',
     '    if os.path.islink(full) or not os.path.isfile(full):\n        return ""'),
    (63, 'C', 'does not notice evidence that names another item',
     '    if "- Item: %s" % key not in lines:', '    if False:'),
    (64, 'C', 'does not notice an agenda item with no evidence link',
     '            if not links:\n                wrong.append("%s is on the agenda with no evidence link" % key)\n            elif',
     '            if not links:\n                pass\n            elif'),
    (65, 'C', 'does not notice a link that shows one file and leads to another',
     'elif len(links) != 1 or links[0][0] != links[0][1] or not EVIDENCE.match(links[0][0]):',
     'elif len(links) != 1 or not EVIDENCE.match(links[0][0]):'),
    (66, 'C', 'follows a link out of the evidence folder',
     'elif len(links) != 1 or links[0][0] != links[0][1] or not EVIDENCE.match(links[0][0]):',
     'elif len(links) != 1 or links[0][0] != links[0][1]:'),
    (67, 'C', 'does not notice an item twice on the agenda',
     '        if key in seen:\n            wrong', '        if False:\n            wrong'),
    (68, 'C', 'does not notice more minutes than the time box',
     '    if planned > got["time_box"]:', '    if False:'),
    (69, 'C', 'does not notice an order that is not the order of the rank',
     '        if after["rank"] < before["rank"]:', '        if False:'),
    (70, 'C', 'does not notice an item that jumped ahead of one left out',
     '        if item["key"] in seen and skipped:', '        if False:'),
    (71, 'C', 'does not notice a missing summary',
     '    if len(lines) < 6 or not lines[4].startswith("Summary: ") or lines[3] != "" or lines[5] != "":', '    if False:'),
    (72, 'C', 'does not compare the whole file, so other changes by hand pass',
     '    if found != text:\n        mine', '    if False:\n        mine'),
    (73, 'C', 'says no unfinished item is on the agenda when one is',
     '    if found == text and not any(key in seen for key in unfinished):', '    if True:'),
    (74, 'C', 'reads past a line in the agenda section that it cannot read',
     '                unread.append(count + 1)', '                pass'),
    (75, 'C', 'says there is no problem when there is no agenda',
     '        print("PROBLEM: there is no %s. Run build" % AGENDA)\n        return 2',
     '        print("PROBLEM: there is no %s. Run build" % AGENDA)\n        return 0'),
    (76, 'C', 'ends with 0 when it found problems',
     '    if problems or more:\n        return 2', '    if problems or more:\n        return 0'),
    (77, 'C', 'does not notice minutes on the agenda that a person did not give',
     '                if here != there and item["status"] == "done":', '                if False:'),
    (78, 'C', 'writes the agenda afresh when it checks',
     '        return build(folder) if argv[0] == "build" else check(folder)',
     '        return build(folder) if argv[0] == "build" else (build(folder), check(folder))[1]'),
    (79, 'H', 'works in the folder the command was typed in when the folder name is empty',
     ' or not argv[2].strip():', ':'),
    (80, 'H', 'takes a command it does not know as build',
     'argv[0] not in ("build", "check") or ', ''),
    # Bugs 81 to 138 came from the two independent readers: the faults they found, and rules they could break unseen.
    (81, 'C', 'does not notice an unfinished item typed outside the Agenda section',
     '                if pattern.search(line):', '                if False:'),
    (82, 'C', 'says no unfinished item is on the agenda of a file that was changed by hand',
     '    if found == text and not any(key in seen for key in unfinished):', '    if not any(key in seen for key in unfinished):'),
    (83, 'C', 'takes a key that only begins like an unfinished one for it',
     're.compile("(?i)(?<![A-Za-z0-9])%s(?![0-9])"', 're.compile("(?i)%s"'),
    (84, 'C', 'does not hold evidence on the agenda to saying what can be shown',
     '    fault = read_evidence(folder, path, key)[0]', '    fault = ""'),
    (85, 'R', 'reads around a Criterion line at the top of the list',
     'known is LINES  #', '"Criterion" not in known  #'),
    (86, 'R', 'takes a web address in a title',
     '    if has_address(found["Title"]):', '    if False:'),
    (87, 'R', 'takes a web address in the team name',
     '    if has_address(top["Team"]):', '    if False:'),
    (88, 'E', 'takes a web address in what can be shown',
     '    if has_address(found["Can be shown"]):', '    if False:'),
    (89, 'R', "does not take 'www.' for a web address",
     'return "://" in text or bool(re.search(r"(?i)(?<![A-Za-z0-9])www\\.", text))', 'return "://" in text'),
    (90, 'R', "does not take 'WWW.' for a web address",
     'r"(?i)(?<![A-Za-z0-9])www\\."', 'r"(?<![A-Za-z0-9])www\\."'),
    (91, 'R', "takes a word that ends in 'www.' for a web address",
     'r"(?i)(?<![A-Za-z0-9])www\\."', 'r"(?i)www\\."'),
    (92, 'R', 'takes two apostrophes in a row, which look like a closing double quote',
     ' and "\'\'" not in text', ''),
    (93, 'R', 'takes capitals in the name of an evidence file',
     '^evidence/[a-z0-9][a-z0-9-]{0,29}', '^evidence/[A-Za-z0-9][A-Za-z0-9-]{0,29}'),
    (94, 'R', 'takes an evidence file name long enough for a sentence',
     '^evidence/[a-z0-9][a-z0-9-]{0,29}', '^evidence/[a-z0-9][a-z0-9-]{0,80}'),
    (95, 'R', 'takes full stops and underscores in the name of an evidence file',
     '^evidence/[a-z0-9][a-z0-9-]{0,29}', '^evidence/[a-z0-9][a-z0-9._-]{0,29}'),
    (96, 'R', 'takes an evidence file name that begins with a hyphen',
     '^evidence/[a-z0-9][a-z0-9-]{0,29}', '^evidence/[a-z0-9-]{1,30}'),
    (97, 'R', 'refuses an evidence file name of exactly 30 characters',
     '^evidence/[a-z0-9][a-z0-9-]{0,29}', '^evidence/[a-z0-9][a-z0-9-]{0,28}'),
    (98, 'T', 'takes a finished item with evidence that needs more minutes than the whole time box',
     '        if minutes > got["time_box"]:', '        if False:'),
    (99, 'T', 'refuses a finished item with evidence that needs exactly the whole time box',
     '        if minutes > got["time_box"]:', '        if minutes >= got["time_box"]:'),
    (100, 'E', 'carries on when the evidence folder cannot be opened, and calls every file missing',
     'and not os.access(os.path.join(folder, "evidence"), os.X_OK):', 'and False:'),
    (101, 'R', 'takes a time box of more than 480 minutes',
     'number_in(top, "Time box", 480)', 'number_in(top, "Time box", 999)'),
    (102, 'R', 'takes more than 480 minutes for one item',
     'number_in(found, "Minutes", 480)', 'number_in(found, "Minutes", 999)'),
    (103, 'R', 'takes a number written with a leading zero',
     'r"^[1-9][0-9]{0,2}$"', 'r"^[0-9]{1,3}$"'),
    (104, 'R', 'takes a title of more than 120 characters',
     'says_something(found["Title"], 120)', 'says_something(found["Title"], 200)'),
    (105, 'R', 'takes a team name of more than 60 characters',
     'says_something(top["Team"], 60)', 'says_something(top["Team"], 200)'),
    (106, 'R', "takes '&' and '_' in a person's words",
     ",'-():;/%.!?\")", ",'-():;/%.!?&_\")"),
    (107, 'R', "takes square brackets in a person's words",
     ",'-():;/%.!?\")", ",'-():;/%.!?[]\")"),
    (108, 'R', "takes '|', '*', '#' and a backtick in a person's words",
     ",'-():;/%.!?\")", ",'-():;/%.!?|*#`\")"),
    (109, 'R', 'takes a numbered list outside the items',
     '    if LIST_LIKE.match(bare) or LINE_LIKE.match(bare):', '    if LINE_LIKE.match(bare):'),
    (110, 'R', "takes a line of the tool's own that lost its '- ', outside the items",
     '    if LIST_LIKE.match(bare) or LINE_LIKE.match(bare):', '    if LIST_LIKE.match(bare):'),
    (111, 'R', 'takes a line that starts with a hyphen and no space, outside the items',
     '    return is_plain(bare) and not bare.startswith("-")', '    return is_plain(bare)'),
    (112, 'R', 'reads through a code fence',
     ' or line.lstrip().startswith(("```", "~~~"))', ''),
    (113, 'R', 'reads through a code fence made of tildes',
     '.startswith(("```", "~~~"))', '.startswith(("```",))'),
    (114, 'R', 'reads through a code fence made of backticks',
     '.startswith(("```", "~~~"))', '.startswith(("~~~",))'),
    (115, 'R', 'reads through the end of a comment',
     'return "<!--" in line or "-->" in line or', 'return "<!--" in line or'),
    (116, 'R', 'reads through a code fence that is indented',
     'line.lstrip().startswith((', 'line.startswith(('),
    (117, 'R', 'reads a list of any size',
     'MAX_BYTES = 200_000  #', 'MAX_BYTES = 200_000_000  #'),
    (118, 'W', 'writes an agenda too large for it to read back',
     '    if len(text.encode("utf-8")) > WRITTEN_MAX:', '    if False:'),
    (119, 'R', 'reads a file that holds a zero byte',
     'if "\\r" in text or "\\x00" in text:', 'if "\\r" in text:'),
    (120, 'R', 'reads a list that holds a Windows line ending',
     'if "\\r" in text or "\\x00" in text:', 'if "\\x00" in text:'),
    (121, 'R', 'reads a file that is not UTF-8 text, with its bad bytes replaced',
     'text = data.decode("utf-8")', 'text = data.decode("utf-8", "replace")'),
    (122, 'R', "takes accented and unseen characters in a person's words",
     'all(c in ALLOWED for c in text)', 'all(c in ALLOWED or ord(c) > 127 for c in text)'),
    (123, 'R', "takes a person's words of any length",
     'return bool(text) and len(text) <= most and', 'return bool(text) and'),
    (124, 'R', 'takes a line of tabs under an item as an empty line',
     'return line.strip(" ") == ""', 'return line.strip() == ""'),
    (125, 'R', "takes a second 'Work items' section",
     '            if line[3:] != SECTION or part == "items":', '            if line[3:] != SECTION:'),
    (126, 'R', 'takes a key in small letters or of any length',
     'KEY = re.compile(r"^[A-Z]{2,6}-[0-9]{1,6}$")', 'KEY = re.compile(r"^[A-Za-z]{2,60}-[0-9]{1,6}$")'),
    (127, 'R', 'lets an item that is not done share its rank with one that is',
     '        if item["rank"] is not None and item["rank"] in ranked:',
     '        if item["rank"] is not None and item["rank"] in ranked and item["status"] == "done":'),
    (128, 'E', 'takes any line that is not a list line in an evidence file',
     'and not words_only(line):\n            return shape, ""', 'and False:\n            return shape, ""'),
    (129, 'C', 'does not hold the rank on the agenda against the rank in the list',
     '"rank %s" % item["rank"]),', '"rank %d" % entry["rank"]),'),
    (130, 'C', 'takes two evidence links under one agenda item',
     '            elif len(links) != 1 or links[0][0] != links[0][1] or', '            elif links[0][0] != links[0][1] or'),
    (131, 'C', 'does not ask for an empty line above and below the summary',
     ' or lines[3] != "" or lines[5] != "":', ':'),
    (132, 'W', 'writes over a working file that someone else left there',
     'with open(beside, "x", encoding="utf-8", newline="\\n") as handle:',
     'with open(beside, "w", encoding="utf-8", newline="\\n") as handle:'),
    (133, 'H', 'does not refuse a folder that is not there',
     '        if os.path.islink(folder) or not os.path.isdir(folder):', '        if os.path.islink(folder):'),
    (134, 'H', 'prints unseen characters in a refusal as they are, and at any length',
     'return "".join(c if c.isprintable() else "?" for c in str(text))[:300]', 'return str(text)'),
    (135, 'W', 'does not see a working file that is a link to nowhere',
     '    if os.path.lexists(os.path.join(folder, "." + AGENDA + ".part")):',
     '    if os.path.exists(os.path.join(folder, "." + AGENDA + ".part")):'),
    (136, 'W', "writes over a file that has the tool's title and not its mark",
     ' or top[1] != "" or top[2] != MARK:', ':'),
    (137, 'W', 'tries to write over an agenda.md that is a folder',
     '    if os.path.islink(path) or not os.path.isfile(path):\n        raise Refused("%s is not an ordinary file, and it',
     '    if os.path.islink(path):\n        raise Refused("%s is not an ordinary file, and it'),
    (138, 'R', 'takes a sprint that is not a number',
     'r"^[0-9]{1,4}$", top["Sprint"]', 'r"^.{1,4}$", top["Sprint"]'),
    # Bugs 139 to 146 came from the third reader, who looked only at the changes made after the first two reads.
    (139, 'C', 'does not notice an unfinished key typed in small letters',
     're.compile("(?i)(?<![A-Za-z0-9])%s(?![0-9])"', 're.compile("(?<![A-Za-z0-9])%s(?![0-9])"'),
    (140, 'C', 'does not notice an unfinished key typed after a hyphen',
     're.compile("(?i)(?<![A-Za-z0-9])%s(?![0-9])"', 're.compile("(?i)(?<![A-Za-z0-9-])%s(?![0-9])"'),
    (141, 'E', 'carries on when something named evidence is not a folder, and calls every file missing',
     '    if os.path.lexists(os.path.join(folder, "evidence")) and not os.path.isdir(os.path.join(folder, "evidence")):',
     '    if False:'),
    (142, 'E', 'refuses the run when there is no evidence folder at all',
     '    if os.path.lexists(os.path.join(folder, "evidence")) and not os.path.isdir(os.path.join(folder, "evidence")):',
     '    if not os.path.isdir(os.path.join(folder, "evidence")):'),
    (143, 'C', 'stops with an error of its own on a number of any length typed onto the agenda',
     '([1-9][0-9]{0,2}) minutes?\\. Rank ([1-9][0-9]{0,2})\\.$', '([1-9][0-9]*) minutes?\\. Rank ([1-9][0-9]*)\\.$'),
    (144, 'T', 'refuses the run for the minutes of a done item that has no evidence and could not reach the agenda',
     '    agenda, left_out, gaps, not_finished, shown = [], [], [], [], []\n',
     '    agenda, left_out, gaps, not_finished, shown = [], [], [], [], []\n'
     '    for item in got["items"]:\n'
     '        if item["status"] == "done" and item["minutes"] > got["time_box"]:\n'
     '            raise Refused("too long")\n'),
    (145, 'T', 'refuses the run for the minutes of an item that is not done',
     '    agenda, left_out, gaps, not_finished, shown = [], [], [], [], []\n',
     '    agenda, left_out, gaps, not_finished, shown = [], [], [], [], []\n'
     '    for item in got["items"]:\n'
     '        if item["status"] != "done" and (item["minutes"] or 0) > got["time_box"]:\n'
     '            raise Refused("too long")\n'),
    (146, 'C', 'does not say that evidence on the agenda came to hold a web address',
     '"is not in the shape of an evidence file", "holds a web address"):', '"is not in the shape of an evidence file"):'),
]


def run_tests(folder):
    """Run the tests in the given copy. Give how many ran and the names of those that did not pass."""
    done = subprocess.run([sys.executable, "-B", "-m", "unittest", "tests.test_agenda"],
                          cwd=os.path.join(folder, SKILL), capture_output=True, text=True)
    ran = re.search(r"^Ran (\d+) tests?", done.stderr, re.M)
    bad = sorted(set(re.findall(r"^(?:FAIL|ERROR): (\w+)", done.stderr, re.M)))
    return (int(ran.group(1)) if ran else 0), bad, done.returncode


def copy_of_everything():
    top = tempfile.mkdtemp()
    shutil.copytree(os.path.join(ROOT, SKILL), os.path.join(top, SKILL), ignore=shutil.ignore_patterns("__pycache__", ".claude"))
    shutil.copytree(os.path.join(ROOT, DATA), os.path.join(top, DATA), ignore=shutil.ignore_patterns(".claude"))
    return top


def main(argv):
    dry = "--dry" in argv
    only = [int(a) for a in argv if a.isdigit()]
    out = ["Planted bugs: one deliberate fault at a time, in a copy of agenda.py", ""]
    top = copy_of_everything()
    try:
        ran, bad, code = run_tests(top)
    finally:
        shutil.rmtree(top, True)
    out.append("Before any bug is planted: %d tests ran, %d did not pass." % (ran, len(bad)))
    if bad or code or not ran:
        out.append("STOPPED: the tests must all pass on the undamaged copy before a planted bug means anything.")
        print("\n".join(out))
        return 1
    out.append("")
    noticed = missed = unplanted = 0
    for number, group, what, old, new in BUGS:
        if only and number not in only:
            continue
        top = copy_of_everything()
        try:
            path = os.path.join(top, SKILL, "agenda.py")
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
            if text.count(old) != 1:
                unplanted += 1
                out.append("Bug %2d (%s) COULD NOT BE PLANTED: its line is in the tool %d times. %s" % (
                    number, group, text.count(old), what))
                continue
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text.replace(old, new))
            ran, bad, code = run_tests(top)
        finally:
            shutil.rmtree(top, True)
        if bad or code:
            noticed += 1
            out.append("Bug %2d (%s) NOTICED by %d of %d tests. The damaged tool %s." % (number, group, len(bad), ran, what))
        else:
            missed += 1
            out.append("Bug %2d (%s) NOT NOTICED: all %d tests passed. The damaged tool %s." % (number, group, ran, what))
    out += ["", "Planted: %d. Noticed: %d. Not noticed: %d. Could not be planted: %d." % (
        noticed + missed, noticed, missed, unplanted)]
    text = "\n".join(out) + "\n"
    if dry:
        sys.stdout.write(text)
    else:
        with open(os.path.join(HERE, "..", "logs", "planted-bugs.txt"), "w", encoding="utf-8") as handle:
            handle.write(text)
        print("Wrote logs/planted-bugs.txt")
    return 0 if not (missed or unplanted) else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
