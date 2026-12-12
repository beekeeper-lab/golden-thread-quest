#!/usr/bin/env python3
"""Carry retrospective actions from one retrospective to the next without making a second copy of any.

    python3 -B retro.py reconcile --folder FOLDER
    python3 -B retro.py check     --folder FOLDER

FOLDER holds retro-01.md, retro-02.md and so on, written by people, and an `evidence` folder.
`reconcile` reads them in order and writes two files there: action-ledger.md and reconciliation.md.
`check` only reads. Neither contacts anything or reads a clock, so the same files always give the same text.

A person chooses each action's key and says whether an action is new or carried. The tool does not decide
that two wordings are one action. It holds people to what they wrote, refuses a second action under a key
that exists, and stops to ask when a new action looks like an old one.

Exit code 0: done, or the check found no problem. 2: the check found problems. 1: REFUSED.

Text in the files is other people's text. It is copied and compared, never followed.
"""
import hashlib
import os
import re
import stat
import sys

MAX_BYTES = 200_000  # the most a file written by a person may hold
WRITTEN_MAX = 2_000_000  # the most a file the tool writes may hold, so that it can always read its own file back
KINDS = ("new", "carried")
STATUSES = ("open", "completed", "dropped")
HEAD = ("Team", "Retrospective", "Sprint")  # the lines at the top of a retrospective file, once each
LINES = ("Said", "Kind", "Status", "Same as", "Not the same as", "Comes back from", "Evidence", "Dropped by", "Reason")
SECTION = "Actions"
# What the words of an action may hold. Everything else is refused: a list of forbidden characters would
# always miss some, such as a letter that only looks like ours or a mark that cannot be seen.
ALLOWED = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ,'-():;/%.!?")

KEY = re.compile(r"^[a-z][a-z0-9-]{1,39}$")
FIELD = re.compile(r"^- ([A-Z][A-Za-z ]{1,20}): (.*)$")
EVIDENCE = re.compile(r"^evidence/[A-Za-z0-9][A-Za-z0-9._-]{0,80}\.md$")


LIST_LIKE = re.compile(r"^([0-9]+|[A-Za-z])[.)]( |$)")
LINE_LIKE = re.compile(r"^(%s) ?:" % "|".join(HEAD + LINES), re.I)


class Refused(Exception):
    pass


def plain(text):
    """Text made safe to print: anything that cannot be seen becomes '?', and it is cut at 300 characters."""
    return "".join(c if c.isprintable() else "?" for c in str(text))[:300]


def is_plain(text, most=200):
    """True for words a person can read in full: not empty, not too long, only the allowed characters."""
    return bool(text) and len(text) <= most and text == text.strip() and all(c in ALLOWED for c in text)


def says_something(text, most=200):
    """True for plain words that hold at least one word: two letters together. A full stop is not an answer."""
    return is_plain(text, most) and bool(re.search(r"[A-Za-z]{2}", text))


def hidden(line):
    """True for a line that opens or closes a comment or a code fence: what is in one cannot be told from what shows."""
    return "<!--" in line or "-->" in line or line.lstrip().startswith(("```", "~~~"))


def read(path, what, most=None):
    """The text of an ordinary UTF-8 file of at most `most` bytes, or a refusal that says what is wrong with it."""
    most = MAX_BYTES if most is None else most
    name = os.path.basename(path) or "the file"
    try:
        info = os.lstat(path)
    except OSError:
        raise Refused("there is no %s file %s" % (what, plain(name)))
    if not stat.S_ISREG(info.st_mode):
        raise Refused("the %s file %s is not an ordinary file" % (what, plain(name)))
    if info.st_size > most:
        raise Refused("the %s file %s is larger than %d bytes" % (what, plain(name), most))
    try:
        with open(path, "rb") as handle:
            data = handle.read(most + 1)
    except OSError:
        raise Refused("the %s file %s could not be read" % (what, plain(name)))
    if len(data) > most:
        raise Refused("the %s file %s is larger than %d bytes" % (what, plain(name), most))
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise Refused("the %s file %s is not UTF-8 text" % (what, plain(name)))
    if "\r" in text or "\x00" in text:
        raise Refused("the %s file %s holds a Windows line ending or a zero byte" % (what, plain(name)))
    return text


# Part 1. One retrospective file, read strictly.

def empty(line):
    """True for a line with nothing in it but ordinary spaces. An unseen character is not nothing."""
    return line.strip(" ") == ""


def words_only(line):
    """True for a line of plain words outside the actions: not indented, and nothing a reader would see as a
    heading, a list or a quotation. Words may be made bold with a pair of '**'."""
    bare = line.replace("**", "") if line.count("**") % 2 == 0 else line
    if LIST_LIKE.match(bare) or LINE_LIKE.match(bare):
        return False  # a numbered list, or a line of the tool's own that lost its '- '
    return is_plain(bare) and not bare.startswith("-")


def field(line, owner, known, found, at):
    """Put one '- Name: value' line into `found`. A line of another shape, an unknown name or a name twice is refused.

    `at` is the number of the line in its file. The line itself is never printed: it is other people's text.
    """
    match = FIELD.match(line)
    if not match:
        raise Refused("%s has a line that does not read '- Name: value', at line %d" % (owner, at))
    name, value = match.group(1), match.group(2)
    if name not in known:
        raise Refused("%s has a line with a name the tool does not know, at line %d" % (owner, at))
    if value != value.strip():
        raise Refused("%s has a space or an unseen character at the start or end of its value, at line %d" % (owner, at))
    if name in found:
        raise Refused("%s has the line '%s' twice, at line %d" % (owner, name, at))
    found[name] = value


def read_retro(text, number):
    """What one retrospective file says: its team, its sprint and its actions in order.

    `number` is the number in the file's name, which the file must agree with. Nothing in the file is read
    around: a line the tool cannot place refuses the whole file.
    """
    name = "retro-%02d.md" % number
    top, actions, current, part = {}, [], None, "top"
    for count, line in enumerate(text.split("\n")):
        if hidden(line):
            raise Refused("%s holds a comment or a code fence at line %d, and what is in one cannot be told from what "
                          "shows" % (name, count + 1))
        if line.startswith("## "):
            if line[3:] != SECTION or part == "actions":
                raise Refused("%s has a section that is not '%s', at line %d" % (name, SECTION, count + 1))
            part, current = "actions", None
        elif count == 0 and re.match(r"^# \S", line):
            if not is_plain(line[2:]):
                raise Refused("%s has a title that is not plain words" % name)
        elif line.startswith("#"):
            if part == "top" and line.startswith("### "):
                raise Refused("%s has no section '%s' before its first action" % (name, SECTION))
            if not line.startswith("### ") or not KEY.match(line[4:]):
                raise Refused("%s has a heading that is not a key, such as '### build-time', at line %d" % (name, count + 1))
            if any(action["key"] == line[4:] for action in actions):
                raise Refused("%s has the action %s twice" % (name, line[4:]))
            current = {"key": line[4:], "found": {}}
            actions.append(current)
        elif current is not None:
            if empty(line):
                continue
            if not line.startswith("- "):
                raise Refused("%s: %s has text that is not one of its lines, at line %d" % (name, current["key"], count + 1))
            field(line, "%s: %s" % (name, current["key"]), LINES, current["found"], count + 1)
        elif part == "top" and line.startswith("- "):
            field(line, "%s: the top" % name, HEAD, top, count + 1)
        elif not empty(line) and not words_only(line):
            # Plain words may stand outside the actions. Anything else there would be read around, so it is refused.
            raise Refused("%s has a line %s that is not plain words, at line %d" % (
                name, "at its top" if part == "top" else "above its first action", count + 1))
    for wanted in HEAD:
        if wanted not in top:
            raise Refused("%s: the top has no '- %s: ' line" % (name, wanted))
        if not top[wanted]:
            raise Refused("%s: the top has a '- %s: ' line with nothing after it" % (name, wanted))
    if part != "actions":
        raise Refused("%s has no section '%s'" % (name, SECTION))
    if not re.match(r"^[1-9][0-9]?$", top["Retrospective"]):
        raise Refused("%s: the Retrospective at the top is not a number from 1 to 99" % name)
    if int(top["Retrospective"]) != number:
        raise Refused("%s says at its top that it is retrospective %s" % (name, top["Retrospective"]))
    if not says_something(top["Team"], 60):
        raise Refused("%s: the Team at the top is not plain characters, of at most 60 and with at least one word" % name)
    if not re.match(r"^[0-9]{1,4}$", top["Sprint"]):
        raise Refused("%s: the Sprint at the top is not a number of at most 4 digits" % name)
    return {"number": number, "team": top["Team"], "sprint": top["Sprint"],
            "actions": [one_action(name, action["key"], action["found"]) for action in actions]}


def one_action(name, key, found):
    """One action as a person wrote it, held to the rules that can be told from its own lines."""
    who = "%s: %s" % (name, key)
    said, kind, status = found.get("Said", ""), found.get("Kind"), found.get("Status")
    if not says_something(said):
        raise Refused("%s has no Said line in plain characters, of at most 200 and with at least one word" % who)
    if kind not in KINDS:
        raise Refused("%s has no Kind that is one of: %s" % (who, "; ".join(KINDS)))
    if status not in STATUSES:
        raise Refused("%s has no Status that is one of: %s" % (who, "; ".join(STATUSES)))

    # Completed needs evidence, and only completed has it.
    evidence = found.get("Evidence", "")
    if "Evidence" in found and status != "completed":
        raise Refused("%s has an Evidence line and is not completed" % who)
    if status == "completed" and not evidence:
        raise Refused("%s is completed and names no evidence" % who)
    if evidence and not EVIDENCE.match(evidence):
        raise Refused("%s names evidence that is not a file in the evidence folder, such as evidence/%s-done.md" % (who, key))

    # Dropped needs who and why, and only dropped has them. 'unknown' is an answer; silence is not.
    for line, lack in (("Dropped by", "does not say who dropped it"), ("Reason", "gives no reason")):
        if line in found and status != "dropped":
            raise Refused("%s has a '%s' line and is not dropped" % (who, line))
        if status == "dropped" and not says_something(found.get(line, "")):
            raise Refused("%s is dropped and %s; write 'unknown' if nobody knows" % (who, lack))

    # Only a new action says what it is, or is not, the same as.
    same, not_same = found.get("Same as", ""), found.get("Not the same as", "")
    for line, words in (("Same as", "it is the same as"), ("Not the same as", "it is not the same as"),
                        ("Comes back from", "it comes back from")):
        if line in found and kind != "new":
            raise Refused("%s is carried, and only a new action says what %s" % (who, words))
    if "Same as" in found and not KEY.match(same):
        raise Refused("%s has a 'Same as' line that is not one key" % who)
    others = not_same.split(", ") if "Not the same as" in found else []
    if any(not KEY.match(other) for other in others) or len(set(others)) != len(others):
        raise Refused("%s has a 'Not the same as' line that is not a list of keys, such as: build-time, review-wait" % who)
    if key in [same] + others:
        raise Refused("%s says it is %s itself" % (who, "the same as" if key == same else "not the same as"))
    if same and others:
        raise Refused("%s says what it is the same as, so it is not an action of its own and cannot also say what "
                      "it is not the same as" % who)
    # Closed work that has come back is a new action that says which closed action it was.
    back = found.get("Comes back from", "")
    if "Comes back from" in found and not KEY.match(back):
        raise Refused("%s has a 'Comes back from' line that is not one key" % who)
    if back and same:
        raise Refused("%s says both what it is the same as and what it comes back from. It is one or the other" % who)
    if back == key:
        raise Refused("%s says it comes back from itself" % who)
    if back and back in others:
        raise Refused("%s says it comes back from %s and also that it is not the same" % (who, back))
    return {"key": key, "said": said, "kind": kind, "status": status, "same_as": same, "not_same": others, "comes_from": back,
            "evidence": evidence, "dropped_by": found.get("Dropped by", ""), "reason": found.get("Reason", "")}


# Part 2. The retrospectives worked through in order, to build the ledger.

RETRO = re.compile(r"^retro-(0[1-9]|[1-9][0-9])\.md$")


def load(folder):
    """Every retrospective of the folder, in order. They are numbered from 01 with none missing, and are of one team."""
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        raise Refused("the folder could not be read")
    for name in names:
        if name.lower().startswith("retro") and not RETRO.match(name):
            # Its name is other people's text, so it is not printed.
            raise Refused("the folder holds a file or folder whose name starts with 'retro' and is not of the form "
                          "retro-04.md. Rename it or move it away")
    numbers = [int(RETRO.match(name).group(1)) for name in names if RETRO.match(name)]
    if 1 not in numbers:
        raise Refused("the folder has no retro-01.md")
    for number in numbers:
        if number > 1 and number - 1 not in numbers:
            raise Refused("there is retro-%02d.md and no retro-%02d.md: the retrospectives are numbered from 01 "
                          "with none missing" % (number, number - 1))
    retros = [read_retro(read(os.path.join(folder, "retro-%02d.md" % number), "retrospective"), number)
              for number in numbers]
    for one in retros[1:]:
        if one["team"] != retros[0]["team"]:
            raise Refused("retro-%02d.md is of another team than retro-01.md" % one["number"])
    return retros


def read_evidence(folder, path, key):
    """What is wrong with the evidence file as evidence that `key` was done, and what it says was done.

    One of the two is always '': a fault and no words, or no fault and the words of its Done line.
    """
    try:
        text = read(os.path.join(folder, path), "evidence")
    except Refused:
        return "does not exist or cannot be read", ""
    lines = text.split("\n")
    if any(hidden(line) for line in lines):  # looked for first: one anywhere puts the whole file in doubt
        return "holds a comment or a code fence", ""
    found = {}
    for count, line in enumerate(lines):
        if empty(line) or (count == 0 and re.match(r"^# \S", line) and is_plain(line[2:])):
            continue
        match = FIELD.match(line)
        if match and match.group(1) not in ("Action", "Done"):
            return "has a line with a name the tool does not know: line %d" % (count + 1), ""
        if match and match.group(2) != match.group(2).strip():
            return "has a space or an unseen character at the start or end of line %d" % (count + 1), ""
        if match and match.group(1) in found:
            return "has the line '%s' twice" % match.group(1), ""
        if match:
            found[match.group(1)] = match.group(2)
        elif line.startswith(("-", "#")) or ":" in line or not is_plain(line):
            return "has a line the tool cannot read: line %d" % (count + 1), ""  # never quoted: it is other people's text
    if not KEY.match(found.get("Action", "")):
        return "does not name its action, in a line such as '- Action: %s'" % key, ""
    if found["Action"] != key:
        return (("names the action %s, and this action is %s in the ledger. Its evidence must say '- Action: %s'"
                % (found["Action"], key, key)), "")
    if not says_something(found.get("Done", "")):
        return "does not say what was done, in a '- Done: ' line in plain characters with at least one word", ""
    return "", found["Done"]


COMMON = frozenset("""about after again also before each every from have into keep less make more much must
    need only over some team than that their them then there these they this those under very when where which
    will with work""".split())


def telling_words(text):
    """The words of four letters or more that are not on the short list of common ones, capitals ignored."""
    return {word for word in re.findall(r"[a-z]+", text.lower()) if len(word) >= 4 and word not in COMMON}


def every_word(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def looks_like(said, actions, at):
    """Each other action these words look like, with the shared word, or '' when the words are the very same.

    This finds a likeness and settles nothing. One shared telling word with an action of an earlier
    retrospective is enough to stop and ask a person. The very same words always stop, however short or common
    they are, and also against an action that is new at this same retrospective.
    """
    words, found = telling_words(said), []
    for action in actions:
        if any(every_word(wording["said"]) == every_word(said) for wording in action["wordings"]):
            found.append((action["key"], ""))
        elif action["first_seen"] < at:
            shared = sorted(word for wording in action["wordings"] for word in words & telling_words(wording["said"]))
            if shared:
                found.append((action["key"], shared[0]))
    return found


def last_return(actions, key):
    """The key at the end of the line of returns that starts at this action: the action itself when none came back."""
    while True:
        later = [action["key"] for action in actions if action["comes_from"] == key]
        if not later:
            return key
        key = later[0]


def build_ledger(folder):
    """The retrospectives, every action once, and what people decided was or was not the same.

    The tool decides nothing about sameness here. A person wrote 'carried', 'new', 'Same as' or 'Not the
    same as', and each is held to what the earlier retrospectives say.
    """
    retros = load(folder)
    if os.path.islink(os.path.join(folder, "evidence")):
        raise Refused("the evidence folder is a link to somewhere else, and it is not followed")
    actions, by_key, written_under, decisions = [], {}, {}, []
    for one in retros:
        at, name, spoken = one["number"], "retro-%02d.md" % one["number"], {}
        # What continues an action is taken first and what makes a new one after, so that a new action is held
        # against everything this retrospective says, wherever in the file it stands. New actions keep their order.
        makes_new = [said for said in one["actions"] if said["kind"] == "new" and not said["same_as"]]
        new_here = set(said["key"] for said in makes_new)
        # 'Not the same as' holds between two new actions under whichever of them a person wrote it.
        denied = dict((said["key"], said["not_same"]) for said in makes_new)
        once = "One action is written once: take one out"
        for said in [said for said in one["actions"] if said not in makes_new] + makes_new:
            key, who = said["key"], "retro-%02d.md: %s" % (one["number"], said["key"])
            if key in written_under:
                raise Refused("%s is the name %s was written under at retrospective %d. Use %s" % (
                    who, written_under[key][0], written_under[key][1], written_under[key][0]))
            if said["kind"] == "new" and key in by_key:
                # Criterion 2. An action that exists is not made again.
                raise Refused("%s is written as new, and the action %s exists since retrospective %d. "
                              "Write 'Kind: carried' to continue it" % (who, key, by_key[key]["first_seen"]))
            for other in said["not_same"]:
                if other not in by_key and other not in new_here:
                    raise Refused("%s says it is not the same as %s, and there is no action %s" % (who, other, other))
            linked = said["kind"] == "new" and bool(said["same_as"])
            if said["kind"] == "new" and not linked:
                # Criterion 2. The tool does not guess. A likeness nobody has answered stops the run.
                back = said["comes_from"]
                if back:
                    # Every answer named below is one the tool will then accept, or it names none.
                    if back in new_here and (back not in by_key or by_key[back]["first_seen"] == at):
                        raise Refused("%s says it comes back from %s, and %s is new at this retrospective. Work comes "
                                      "back only from an action closed at an earlier retrospective" % (who, back, back))
                    if back not in by_key:
                        raise Refused("%s says it comes back from %s, and there is no action %s" % (who, back, back))
                    if by_key[back]["status"] == "open" and back in spoken:
                        raise Refused("%s says it comes back from %s, and %s is open and already written at this "
                                      "retrospective. %s" % (who, back, back, once))
                    if by_key[back]["status"] == "open":
                        raise Refused("%s says it comes back from %s, and %s is open. Write 'Same as: %s' to continue it"
                                      % (who, back, back, back))
                    if (by_key[back]["completed_at"] or by_key[back]["dropped_at"]) >= at:
                        raise Refused("%s says it comes back from %s, and %s was closed at this retrospective, not "
                                      "before it" % (who, back, back))
                    last = by_key[last_return(actions, back)]
                    if last["key"] != back:
                        # Criterion 2. One closed action does not come back as two.
                        if (last["completed_at"] or last["dropped_at"]) == at:
                            fix = ("and %s was closed at this retrospective. Work cannot come back at the retrospective "
                                   "that closed it: take it out" % last["key"])
                        elif last["key"] in spoken:
                            fix = "which is already written at this retrospective. %s" % once
                        elif last["status"] == "open":
                            fix = "which is open. Write 'Same as: %s' to continue it" % last["key"]
                        else:
                            fix = "which is closed too. Write 'Comes back from: %s'" % last["key"]
                        raise Refused("%s says it comes back from %s, and %s has already come back as %s, %s"
                                      % (who, back, back, last["key"], fix))
                    decisions.append({"what": "back", "at": at, "key": key, "other": back})
                # What this action comes back from, and what that came back from, need no answer about likeness.
                before, earlier = set(), back
                while earlier:
                    before.add(earlier)
                    earlier = by_key[earlier]["comes_from"]
                for other, word in looks_like(said["said"], actions, at):
                    if other not in said["not_same"] and other not in before and key not in denied.get(other, ()):
                        shown = "'%s'" % word if len(word) <= 20 else "a word of %d letters" % len(word)
                        how = "looks like %s (both say %s)" % (other, shown) if word else "says the same words as %s" % other
                        old = by_key[other]
                        # Only an answer the tool will then accept is offered.
                        if said["comes_from"]:
                            raise Refused("%s %s. It says it comes back from %s, so write 'Not the same as: %s' under it"
                                          % (who, how, said["comes_from"], other))
                        if old["first_seen"] == at:
                            raise Refused("%s %s, which is also new at this retrospective. One action needs one key: "
                                          "take one out, or write 'Not the same as: %s' under it" % (who, how, other))
                        last = by_key[last_return(actions, other)]
                        if last is not old:
                            how = "%s. %s has already come back as %s" % (how, other, last["key"])
                        if (last["completed_at"] or last["dropped_at"]) == at:
                            raise Refused("%s %s, and %s was closed at this retrospective. Work cannot come back at the "
                                          "retrospective that closed it. Write 'Not the same as: %s' if it is another "
                                          "action, or take it out" % (who, how, last["key"], other))
                        if last["key"] in spoken:
                            raise Refused("%s %s, %s is already written at this retrospective. %s, or write 'Not the "
                                          "same as: %s' under it" % (who, how, "which" if last is not old else
                                                                     "and %s" % other, once, other))
                        fits = "Same as" if last["status"] == "open" else "Comes back from"
                        raise Refused("%s %s. A person decides: write '%s: %s' or 'Not the same as: %s' under it"
                                      % (who, how, fits, last["key"], other))
                action = {"number": "A-%03d" % (len(actions) + 1), "key": key, "status": "open", "first_seen": at,
                          "last_mentioned": at, "survived": 0, "not_mentioned": [], "wordings": [],
                          "completed_at": 0, "evidence": "", "dropped_at": 0, "dropped_by": "", "reason": "",
                          "last_under": "", "comes_from": back}
                actions.append(action)
                by_key[key] = action
            else:
                target = said["same_as"] if linked else key
                if target not in by_key and linked and target in new_here:
                    raise Refused("%s says it is the same as %s, and %s is new at this retrospective. %s"
                                  % (who, target, target, once))
                if target not in by_key and linked:
                    raise Refused("%s says it is the same as %s, and there is no action %s" % (who, target, target))
                if target not in by_key:
                    raise Refused("%s is carried, and no earlier retrospective has an action %s" % (who, key))
                action = by_key[target]
            spoken.setdefault(action["key"], []).append(key)
            if len(spoken[action["key"]]) > 1:
                raise Refused("%s: %s is spoken of twice, as %s" % (name, action["key"], " and as ".join(sorted(spoken[action["key"]]))))
            if action["status"] != "open":
                raise Refused("%s: %s was %s at retrospective %d and is closed. If the work has come back, write "
                              "'Comes back from: %s' under a new action" % (
                                  name, action["key"], action["status"],
                                  action["completed_at"] or action["dropped_at"], action["key"]))
            if all(earlier["said"] != said["said"] for earlier in action["wordings"]):
                action["wordings"].append({"at": at, "said": said["said"], "under": key if linked else ""})
            action["last_mentioned"], action["last_under"] = at, key if linked else ""
            if linked:
                written_under[key] = (action["key"], at)
                decisions.append({"what": "same", "at": at, "said": said["said"], "under": key, "key": action["key"]})
            for other in said["not_same"]:
                decisions.append({"what": "different", "at": at, "key": action["key"], "other": other})
            if said["status"] == "completed":
                # Criterion 4. Completed needs a file that is evidence for this action.
                fault, done = read_evidence(folder, said["evidence"], action["key"])
                if fault:
                    raise Refused("%s is completed, and its evidence %s %s" % (who, said["evidence"], fault))
                # The fingerprint is of the whole file, so that a change anywhere in it shows in the ledger.
                whole = read(os.path.join(folder, said["evidence"]), "evidence").encode("utf-8")
                action.update(status="completed", completed_at=at, evidence=said["evidence"], evidence_says=done,
                              evidence_mark=hashlib.sha256(whole).hexdigest()[:16])
            elif said["status"] == "dropped":
                action.update(status="dropped", dropped_at=at, dropped_by=said["dropped_by"], reason=said["reason"])
        # An action nobody closed has survived this retrospective. Silence is counted, never read as dropped.
        for action in actions:
            if action["status"] == "open":
                action["survived"] += 1
                if action["key"] not in spoken:
                    action["not_mentioned"].append(at)
    return retros, actions, decisions


# Part 4. The two files the tool writes, and the check.

LEDGER, REPORT = "action-ledger.md", "reconciliation.md"
MARK = "**Written by retro.py from the retrospective files. Made-up data. Do not edit: run reconcile again.**"
USAGE = """Use it like this:

    python3 -B retro.py reconcile --folder FOLDER
    python3 -B retro.py check     --folder FOLDER

reconcile reads retro-01.md, retro-02.md and so on in FOLDER and writes action-ledger.md and
reconciliation.md there. check only reads, and says whether those two files are what the retrospectives give.
Exit code 0: done, or no problem found. 2: the check found problems. 1: REFUSED."""


def quoted(words):
    """People's words, marked off from the tool's own. A double quote is not among the characters a person
    may write, so nothing inside can close the quotation and go on in the tool's voice."""
    return '"%s"' % words


def count(number):
    return "%d retrospective%s" % (number, "" if number == 1 else "s")


def survived(action):
    """Criterion 7. How many retrospectives the action has survived, and at how many nobody spoke of it."""
    missed = len(action["not_mentioned"])
    return "Survived %s%s." % (count(action["survived"]), ", not mentioned at %d" % missed if missed else "")


def decided(decision, with_time):
    when = " At retrospective %d." % decision["at"] if with_time else ""
    if decision["what"] == "same":
        return "- %s (written as %s) is the same as %s.%s" % (quoted(decision["said"]), decision["under"],
                                                               decision["key"], when)
    if decision["what"] == "back":
        return "- %s is %s come back.%s" % (decision["key"], decision["other"], when)
    return "- %s is not the same as %s.%s" % (decision["key"], decision["other"], when)


def came_from(action, actions):
    """The closed action this one came back from, as 'key (A-001), completed at retrospective 2'."""
    old = next(a for a in actions if a["key"] == action["comes_from"])
    return "%s (%s), %s at retrospective %d" % (old["key"], old["number"], old["status"],
                                                old["completed_at"] or old["dropped_at"])


def render_ledger(retros, actions, decisions):
    """The text of action-ledger.md: every action once, in the order the actions first appeared."""
    lines = ["# Action ledger: %s" % quoted(retros[0]["team"]), "", MARK, "",
             "- Team: %s" % quoted(retros[0]["team"]),
             "- Retrospectives read: %d" % len(retros),
             "- Actions: %d" % len(actions), "", "## Actions"]
    for action in actions:
        missed = ", ".join("retrospective %d" % at for at in action["not_mentioned"]) or "none"
        lines += ["", "### %s · %s" % (action["number"], action["key"]), "",
                  "- Status: %s" % action["status"],
                  "- First seen: retrospective %d" % action["first_seen"],
                  "- Last mentioned: retrospective %d" % action["last_mentioned"],
                  "- Survived: %s" % count(action["survived"]),
                  "- Not mentioned at: %s" % missed]
        if action["comes_from"]:
            lines.append("- Comes back from: %s" % came_from(action, actions))
        for wording in action["wordings"]:
            linked = " (written as new under '%s', linked by a person)" % wording["under"] if wording["under"] else ""
            lines.append("- Said at retrospective %d: %s%s" % (wording["at"], quoted(wording["said"]), linked))
        if action["status"] == "completed":
            lines += ["- Completed at: retrospective %d" % action["completed_at"],
                      "- Evidence: %s" % action["evidence"],
                      "- Evidence says: %s" % quoted(action["evidence_says"]),
                      "- Evidence fingerprint: %s" % action["evidence_mark"]]
        if action["status"] == "dropped":
            lines += ["- Dropped at: retrospective %d" % action["dropped_at"],
                      "- Dropped by: %s" % quoted(action["dropped_by"]),
                      "- Reason: %s" % quoted(action["reason"])]
    lines += ["", "## Decided by a person", ""]
    lines += [decided(decision, True) for decision in decisions] or ["Nothing."]
    return "\n".join(lines) + "\n"


def closing(action):
    """How a closed action ended: the evidence it cites, or who dropped it and why."""
    if action["status"] == "completed":
        return "Evidence: %s." % action["evidence"]
    return "Dropped by: %s. Reason: %s." % (quoted(action["dropped_by"]), quoted(action["reason"]))


def render_report(retros, actions, decisions):
    """The text of reconciliation.md: where each action stands at the latest retrospective, each in one group."""
    latest = retros[-1]["number"]
    groups = {"Carried over, still open": [], "Completed at this retrospective": [],
              "Dropped at this retrospective": [], "Newly created": [], "Closed before this retrospective": []}
    for action in actions:
        start = "- %s (%s): " % (action["key"], action["number"])
        closed_at = action["completed_at"] or action["dropped_at"]
        fresh = action["first_seen"] == latest
        notes = ""
        if fresh and action["comes_from"]:
            notes += " It is %s come back, which was %s." % tuple(came_from(action, actions).split(", ", 1))
        unlike = [d["other"] for d in decisions if d["what"] == "different" and d["key"] == action["key"] and fresh]
        if unlike:
            notes += " A person judged it not the same as %s." % ", ".join(unlike)
        if closed_at == latest:
            # The outcome decides the group, so the counts of completed and dropped are true. An action that
            # was also created at this retrospective says so in its line.
            group = "Completed at this retrospective" if action["status"] == "completed" else "Dropped at this retrospective"
            both = " Created and closed at this retrospective." if fresh else ""
            if action["last_under"] and action["last_mentioned"] == latest:
                both += " Written as new under '%s' and linked to this action by a person." % action["last_under"]
            groups[group].append("%s%s.%s%s %s %s" % (start, action["status"], both, notes, closing(action), survived(action)))
        elif fresh:
            groups["Newly created"].append("%sopen. New at this retrospective.%s %s" % (start, notes, survived(action)))
        elif action["status"] == "open":
            if action["last_mentioned"] != latest:
                how = "Not mentioned at this retrospective, last at retrospective %d." % action["last_mentioned"]
            elif action["last_under"]:
                how = "Written as new under '%s' and linked to this action by a person." % action["last_under"]
            else:
                how = "Carried under its key."
            groups["Carried over, still open"].append("%sopen. %s %s" % (start, how, survived(action)))
        else:
            groups["Closed before this retrospective"].append("%s%s at retrospective %d. %s %s" % (
                start, action["status"], closed_at, closing(action), survived(action)))
    lines = ["# Reconciliation of retrospective %d: %s" % (latest, quoted(retros[-1]["team"])), "", MARK, "",
             "- Team: %s" % quoted(retros[-1]["team"]),
             "- Retrospective: %d" % latest,
             "- Sprint: %s" % retros[-1]["sprint"],
             "- Actions in the ledger: %d" % len(actions)]
    lines += ["- %s: %d" % (name, len(found)) for name, found in groups.items()]
    for name, found in groups.items():
        lines += ["", "## %s" % name, ""] + (found or ["None."])
    lines += ["", "## Decided by a person", ""]
    lines += [decided(d, False) for d in decisions if d["at"] == latest] or ["Nothing at this retrospective."]
    return "\n".join(lines) + "\n"


def on_disk(folder, name, title):
    """The text of a file the tool wrote earlier, or None when there is none. Anything else there is refused."""
    path = os.path.join(folder, name)
    if not os.path.lexists(path):
        return None
    if os.path.islink(path) or not os.path.isfile(path):
        raise Refused("%s is not an ordinary file, and it is not written over" % name)
    text = read(path, "written", WRITTEN_MAX)
    top = text.split("\n")[:3]
    # The tool's own file starts with its title, an empty line and the mark. Someone who copies those three
    # lines above their own notes would still lose the notes: the tool cannot tell that file from its own.
    if len(top) != 3 or not top[0].startswith(title) or top[1] != "" or top[2] != MARK:
        raise Refused("%s exists and was not written by this tool, and it is not written over" % name)
    return text


def write_all(folder, texts):
    """Put the given files in place, or none of them.

    Each is first written whole beside its target, under a name the tool refuses to share with anyone. Only
    when every one is written are they moved into place. A file the tool did not make is never removed.
    """
    made = []
    try:
        try:
            for name, text in texts.items():
                beside = os.path.join(folder, "." + name + ".part")
                with open(beside, "x", encoding="utf-8", newline="\n") as handle:
                    made.append(beside)
                    handle.write(text)
        except OSError:
            raise Refused("%s could not be written, and nothing was changed" % name)
        done = []
        for name in texts:
            try:
                os.replace(os.path.join(folder, "." + name + ".part"), os.path.join(folder, name))
            except OSError:
                if done:
                    raise Refused("%s was written and %s could not be. Run reconcile again" % (" and ".join(done), name))
                raise Refused("%s could not be written, and nothing was changed" % name)
            done.append(name)
    finally:
        for beside in made:
            try:
                if os.path.lexists(beside):
                    os.remove(beside)
            except OSError:
                pass


def print_made(text, name):
    print("%s: sha256 %s" % (name, hashlib.sha256(text.encode("utf-8")).hexdigest()))


def reconcile(folder):
    retros, actions, decisions = build_ledger(folder)
    made = {LEDGER: render_ledger(retros, actions, decisions), REPORT: render_report(retros, actions, decisions)}
    # Both files are looked at before either is written, so a refusal leaves the folder as it was.
    titles = {LEDGER: "# Action ledger: ", REPORT: "# Reconciliation of retrospective "}
    old = {name: on_disk(folder, name, titles[name]) for name in made}
    for name, text in made.items():
        if len(text.encode("utf-8")) > WRITTEN_MAX:
            raise Refused("%s would be larger than %d bytes, which the tool could not read back" % (name, WRITTEN_MAX))
        if os.path.lexists(os.path.join(folder, "." + name + ".part")):
            raise Refused(".%s.part is in the way. The tool did not make it and leaves it alone. Move it away" % name)
    said = []
    for decision in decisions:
        if decision["what"] == "same":
            number = next(a["number"] for a in actions if a["key"] == decision["key"])
            said.append("Linked, not made again: '%s' at retrospective %d is %s (%s)." % (
                decision["under"], decision["at"], decision["key"], number))
    # Everything is written before anything is said, so a run that is refused says only that.
    write_all(folder, {name: text for name, text in made.items() if old[name] != text})
    print("Read %s of %s." % (count(len(retros)), quoted(retros[0]["team"])))
    tally = ", ".join("%s %d" % (status, sum(a["status"] == status for a in actions)) for status in STATUSES)
    print("Actions in the ledger: %d (%s). Each key once." % (len(actions), tally))
    for line in said:
        print(line)
    for name, text in made.items():
        state = "unchanged" if old[name] == text else "written for the first time" if old[name] is None else "changed"
        print("%s: %s" % (name, state))
        print_made(text, name)
    return 0


def check(folder):
    """Compare the two files with what the retrospectives give. Reads only."""
    retros, actions, decisions = build_ledger(folder)
    made = {LEDGER: render_ledger(retros, actions, decisions), REPORT: render_report(retros, actions, decisions)}
    problems = []
    for name, text in made.items():
        path = os.path.join(folder, name)
        if not os.path.lexists(path):
            problems.append("there is no %s. Run reconcile" % name)
            continue
        if os.path.islink(path) or not os.path.isfile(path):
            problems.append("%s is not an ordinary file" % name)
            continue
        found = read(path, "written", WRITTEN_MAX)
        if name == LEDGER:
            # Criterion 6, looked at in the file itself and not through the code that wrote it.
            keys = re.findall(r"(?m)^### A-[0-9]{3,} · (\S+)$", found)
            for key in sorted(set(k for k in keys if keys.count(k) > 1)):
                problems.append("%s has the key %s twice" % (name, plain(key)))
        if found != text:
            mine, theirs = text.split("\n"), found.split("\n")
            line = next((i for i, pair in enumerate(zip(mine, theirs)) if pair[0] != pair[1]), min(len(mine), len(theirs)))
            problems.append("%s is not what the retrospective files and their evidence give. First difference at line %d. "
                            "Run reconcile, or undo the change made by hand" % (name, line + 1))
    for problem in problems:
        print("PROBLEM: %s" % problem)
    if problems:
        return 2
    print("No problem found: %d actions, each key once, and both files are what the retrospective files give." % len(actions))
    return 0


def main(argv):
    if argv in (["--help"], ["-h"]):
        print(USAGE)
        return 0
    if len(argv) != 3 or argv[0] not in ("reconcile", "check") or argv[1] != "--folder" or not argv[2].strip():
        print("REFUSED: wrong use.\n\n" + USAGE)
        return 1
    try:
        folder = os.path.abspath(argv[2])  # so that 'link/.' is seen as the link it is
        if os.path.islink(folder) or not os.path.isdir(folder):
            raise Refused("the folder is a link or is not a folder")
        return reconcile(folder) if argv[0] == "reconcile" else check(folder)
    except Refused as refusal:
        print("REFUSED: %s" % plain(refusal))
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
