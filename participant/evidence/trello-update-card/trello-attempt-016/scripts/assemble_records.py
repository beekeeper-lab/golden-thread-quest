#!/usr/bin/env python3
"""Puts together the records the quest names, from the saved output of the steps of the real run (logs/live-NN-*.txt),
and checks them against each other. It contacts nothing and runs no tool: it reads saved files and writes files.

    python3 -B scripts/assemble_records.py                         the real run's logs, into logs/ and the context folder
    python3 -B scripts/assemble_records.py --from DIR --to DIR     a rehearsal's logs, into a folder of your choosing

It writes:
    preview.txt        the preview that was confirmed
    confirmation.txt   the approved run, and four refusals with nothing written
    stale-run.txt      the update refused because the field changed in Trello after the preview
    rerun.txt          the approved workflow run a second time
    supported-fields.md   the fields the workflow may change, with the runs that show an unsupported change refused
                          and a preview with old and new values
    records-check.txt  what this script checked, reading those saved files

Each check says in brackets what it read. [logs] is the saved output of the steps, which is the tool's own words.
[summary] is the record the run's script kept of each step's exit status. [result] is the result record the tool
saved. [file] is a file of the repository. Nothing here reads Trello: that the card really holds the new values was
seen by the tool's read-back, in its own words, and by the person, whose answer is in the summary.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)
PARTICIPANT = os.path.abspath(os.path.join(ATTEMPT, "..", "..", ".."))
STEPS = ["refused-allowlist", "refused-unsupported", "refused-unsupported-field", "refused-bulk", "refused-no-such-label", "first-preview", "refused-missing", "refused-differs", "refused-expired",
         "refused-allowlist-confirm", "unchanged-preview", "after-the-change-by-hand", "stale-run", "preview", "confirmation", "rerun-confirm", "rerun-preview"]
BAR = "=" * 78

FIELDS_DOC = """# The card fields this workflow may change

Written by `scripts/assemble_records.py` of the attempt. The first part is the rule. The runs under it are the saved
output of steps of the real run against the sandbox board, with other people's text left out.

## The five fields, and nothing else

| Field | In the request | Allowed values | Refused |
|---|---|---|---|
| Name | `"set": {"name": ...}` | 1 to 200 characters, one line, plain printable text | Empty, longer, a line break, a space at either end, a character that cannot be seen, any of `\\| \\` < > [ ]` |
| Description | `"set": {"description": ...}` | Text of at most 2000 characters. Empty text clears it | Longer, or a character that cannot be seen |
| Due date | `"set": {"due": ...}` | An exact date and time in UTC, such as `2026-12-15T17:00:00Z`, or `none` to clear it | Any looser form, a date that does not exist, a year before 2020 or more than five years ahead |
| Labels | `"add_labels"`, `"remove_labels"` | Names of labels that are already on the board, at most 10 each | A name no label has (the tool never makes a label), a name two labels share, the same label added and removed |
| Members | `"add_members"`, `"remove_members"` | Usernames of people already on the board's own list of members, at most 10 each | Anyone else (the tool never invites anyone), the same person added and removed |

Refused always, by name: the card's list, its position, archiving, the cover, checklists, attachments, comments,
custom fields, the "due complete" tick, a start date, and any other field. One request changes one card: a list of
cards is refused. A request that asks for no change is refused.

A change the card already has is not sent. If the card has every value asked for, the preview says NOTHING TO CHANGE
and issues no fingerprint. If it has some of them, the request is refused and says which.

A field somebody changed in Trello after the preview stops the update: see `stale-run.txt` in the attempt's logs.

**What the real run exercised.** %s
"""


class Check:
    def __init__(self):
        self.lines, self.count, self.failed = [], 0, []

    def say(self, text=""):
        self.lines.append(text)

    def check(self, passed, what):
        self.count += 1
        self.say("  %s %s" % ("ok  " if passed else "FAIL", what))
        if not passed:
            self.failed.append(what)


def main():
    args = sys.argv[1:]
    source = args[args.index("--from") + 1] if "--from" in args else os.path.join(ATTEMPT, "logs")
    target = args[args.index("--to") + 1] if "--to" in args else os.path.join(ATTEMPT, "logs")
    real = "--from" not in args
    fields_path = os.path.join(PARTICIPANT, "context", "trello", "update", "supported-fields.md") if real else os.path.join(target, "supported-fields.md")
    result_path = os.path.join(PARTICIPANT, "context", "trello", "results", "update-card.md") if real else os.path.join(source, "result.md")
    logs = {}
    for number, name in enumerate(STEPS, 1):
        path = os.path.join(source, "live-%02d-%s.txt" % (number, name))
        if not os.path.exists(path):
            print("STOPPED: the saved output of step %d (%s) is not there. The real run has not been made, or did not finish. Nothing was written." % (number, name))
            return 1
        with open(path, encoding="utf-8") as f:
            logs[name] = f.read()
    with open(os.path.join(source, "live-run-summary.txt"), encoding="utf-8") as f:
        summary = f.read()
    with open(result_path, encoding="utf-8") as f:
        result = f.read()
    which = "the real run against the sandbox board" if real else "A REHEARSAL AGAINST THE MADE-UP TRELLO, not the real run"
    at = STEPS.index("confirmation") + 1
    block = re.search(r"(?m)^The person at the terminal was shown the preview of step %d .*\n\nStep %d\. .*\n  \$ .*\n  at .*\n(?:  .*\n)*?  As expected: .*$" % (at - 1, at), summary)
    typed = block.group(0).split("\n") if block else ["(THE SUMMARY DOES NOT HOLD THESE LINES)"]

    def part(title, name):
        return [BAR, "%s  (step %d of the run: logs/live-%02d-%s.txt)" % (title, STEPS.index(name) + 1, STEPS.index(name) + 1, name), BAR, logs[name].rstrip("\n"), ""]

    def head(title, about):
        return ["%s" % title, "trello-update-card, attempt trello-attempt-016. Put together by scripts/assemble_records.py from the saved output of %s." % which,
                "Other people's text (the board's name, the list's name, the card's old title, the account) is not in it: it was shown on screen to the person running it.", about, ""]

    files = {
        "preview.txt": head("The preview that was confirmed", "The workflow stops here. Nothing is written until a person confirms this preview by its fingerprint.") + part("THE PREVIEW", "preview"),
        "confirmation.txt": head("The approved run, and four refusals with nothing written",
                                 "The approved run confirms the preview in preview.txt. The four refusals were made against the first preview of the run, with the command that can write, before the write.")
        + [BAR, "THE CONFIRMATION, as the run's own script recorded it (logs/live-run-summary.txt). The fingerprint was typed at the terminal, and the same script then ran the command below.", BAR] + typed + [""]
        + part("THE APPROVED RUN: the confirmation is tied to the preview's fingerprint, and the write is made by the same run of the command", "confirmation")
        + part("REFUSAL 1 OF 4: A MISSING CONFIRMATION", "refused-missing") + part("REFUSAL 2 OF 4: A CHANGE THAT DIFFERS FROM THE PREVIEW", "refused-differs")
        + part("REFUSAL 3 OF 4: A PREVIEW OLDER THAN THE STATED LIMIT OF 15 MINUTES (the test clock was put 16 minutes on)", "refused-expired")
        + part("REFUSAL 4 OF 4: A BOARD THAT IS NOT ON THE SANDBOX ALLOWLIST (the same confirmation, with an allowlist that lists no board)", "refused-allowlist-confirm")
        + part("AFTER THE FOUR REFUSALS, the board's snapshot is the one the first preview saw", "unchanged-preview")
        + part("ALSO: a preview with an allowlist that lists no board is refused before anything is shown", "refused-allowlist"),
        "stale-run.txt": head("An update refused because the field changed in Trello after the preview",
                              "The first preview was made. Then the person changed the card's due date by hand in their browser. Then the first preview was confirmed, and refused.")
        + part("THE PREVIEW, made before the change by hand", "first-preview") + part("A LATER PREVIEW, made after the change by hand: its OLD due date is the new one", "after-the-change-by-hand")
        + part("THE STALE RUN: the first preview is confirmed, and refused", "stale-run"),
        "rerun.txt": head("The approved workflow run a second time", "First the same fingerprint is confirmed again. Then the same request is previewed again.")
        + part("CONFIRMED AGAIN WITH THE SAME FINGERPRINT", "rerun-confirm") + part("THE SAME REQUEST PREVIEWED AGAIN", "rerun-preview"),
    }
    changes = logs["preview"].split("THE CHANGES, exactly.")[1].split("The token:")[0]
    kinds = re.findall(r"(?m)^CHANGE [0-9]+\. (THE NAME|THE DESCRIPTION|THE DUE DATE|THE LABEL|A MEMBER)", changes)
    words = {"THE NAME": "the name", "THE DESCRIPTION": "the description", "THE DUE DATE": "the due date", "THE LABEL": "a label", "A MEMBER": "a member"}
    rest = [w for k, w in (("THE NAME", "the name"), ("THE DESCRIPTION", "the description"), ("THE DUE DATE", "the due date"), ("THE LABEL", "labels"), ("A MEMBER", "members")) if k not in kinds]
    exercised = "Read from the preview that was confirmed: %s, on one card. %s" % (
        ", ".join(words[k] for k in kinds) or "NOTHING", "Not changed in that run: %s. Those are exercised against a made-up Trello only: see `made-up-run.txt` in the attempt's logs, and the tests." % ", ".join(rest) if rest else "All five kinds were changed.")
    fields = FIELDS_DOC % exercised + "\n## A run showing an unsupported change refused\n\nA request that would also move the card to another list (step %d of the run):\n\n```\n%s\n```\n\n" % (STEPS.index("refused-unsupported") + 1, logs["refused-unsupported"].strip("\n"))
    fields += "A request that would tick \"due complete\" (step %d):\n\n```\n%s\n```\n\nA request that adds a label the board does not have (step %d):\n\n```\n%s\n```\n\n" % (
        STEPS.index("refused-unsupported-field") + 1, logs["refused-unsupported-field"].strip("\n"), STEPS.index("refused-no-such-label") + 1, logs["refused-no-such-label"].strip("\n"))
    fields += "## The preview showing old and new values\n\nFrom the preview that was confirmed (step %d; the whole of it is `preview.txt` in the attempt's logs):\n\n```\nTHE CHANGES, exactly.%s```\n" % (STEPS.index("preview") + 1, changes)
    if not real:
        fields = fields.replace("the real run against the sandbox board", "A REHEARSAL AGAINST THE MADE-UP TRELLO")

    c = Check()
    c.say("What assemble_records.py checked, reading the saved files of %s" % which)
    c.say("trello-update-card, attempt trello-attempt-016. Nothing here reads Trello or runs the tool.")
    c.say("")
    steps = re.findall(r"^Step ([0-9]+)\. .*\n  \$ .*\n  at .* Exit status: ([0-9]+)\. Expected: ([0-9]+), .*\n(?:  The step also.*\n)?  As expected: (yes|NO)$", summary, re.M)
    c.check(len(steps) == len(STEPS) and all(a == b and ok == "yes" for _, a, b, ok in steps) and summary.rstrip().split("\n")[-1].startswith("DONE. The approved changes were written once."),
            "[summary] the run's own record has %d steps, each ended with the exit status expected, and its last line begins DONE" % len(STEPS))
    c.check("does it show the new name, due date and label? Answered: yes" in summary and ("(answered by the rehearsal" in summary) != real and kinds == ["THE NAME", "THE DUE DATE", "THE LABEL"],
            "[summary] the person at the terminal was asked what the card shows in their browser, and answered yes" + ("" if real else " (IN THIS REHEARSAL NO PERSON ANSWERED)"))
    code = re.findall(r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$", logs["preview"])
    first = re.findall(r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$", logs["first-preview"])
    c.check(len(code) == 1 and logs["confirmation"].startswith("CONFIRMATION for preview %s, given by: the participant" % code[0]) and "- Preview: fingerprint %s, made " % code[0] in result
            and ("typed, " in summary.lower() and "the fingerprint of that preview, %s" % code[0] in summary),
            "[logs] [result] [summary] THE CONFIRMATION IS TIED TO THE PREVIEW: the fingerprint the preview issued (%s) is the one the approved run names, the one the result record names, and the one that was typed" % (code[0] if code else "?"))
    snaps = [re.findall(r"Snapshot of the board, as Trello returned it, (?:before|after) the preview: +([0-9a-f]{16})", logs[name]) for name in ("first-preview", "unchanged-preview", "preview")]
    c.say("  note In each preview the tool prints the snapshot of the board before and after. They are always equal: the tool refuses to show a preview in which they differ. So that")
    c.say("       pair cannot be checked here. What can be is the next line: two previews, made at different times, with four confirmations between them.")
    c.check(all(len(pair) == 2 for pair in snaps) and snaps[0] == snaps[1] and len(first) == 1,
            "[logs] THE BOARD UNCHANGED, BEFORE AND AFTER: the snapshot in the preview made after the four refused confirmations is the first preview's: %s" % (snaps[0][0] if snaps[0] else "?"))
    c.check(len(snaps[2]) == 2 and snaps[2] != snaps[0], "[logs] the snapshot in the second preview is another one. (The stale run, below, is what shows that the difference is the due date.)")
    writes = {name: re.findall(r"(?m)^  (PUT|POST|DELETE) ", text) for name, text in logs.items()}
    listed = {name: re.findall(r"(?m)^Requests sent to Trello: ([0-9]+)\. ", text) for name, text in logs.items()}
    c.check(all(len(found) == 1 for found in listed.values()) and all(not found for name, found in writes.items() if name != "confirmation") and bool(writes["confirmation"]),
            "[logs] each of the %d steps prints the list of the requests it sent, refusals included, and only the approved run lists one that is not a GET. It lists %d: %s" % (
                len(STEPS), len(writes["confirmation"]), ", ".join(writes["confirmation"])))
    wanted = re.findall(r"(?m)^Write ([0-9]+) of ([0-9]+) \(.*\): Trello answered 200\.$", logs["confirmation"])
    c.check(bool(wanted) and len(wanted) == int(wanted[0][1]) == len(writes["confirmation"]) and ": NO" not in logs["confirmation"] and "ALL DONE: " in logs["confirmation"],
            "[logs] the approved run sent %s, each answered 200, and every line of its read-back says yes" % ("%d writes" % len(wanted)))
    for name, words in (("refused-missing", "REFUSED: no confirmation was given"), ("refused-differs", "REFUSED: the change is not the one that was previewed: the request is not the file the preview showed"),
                        ("refused-expired", "REFUSED: this preview is too old. It was made 16 minutes ago and the limit is 15"), ("refused-allowlist-confirm", "which is not on the sandbox allowlist")):
        c.check(words in logs[name] and "\nNothing has been written.\n" in logs[name] and listed[name] and not writes[name] and "Confirmed at" not in logs[name],
                "[logs] %s: refused, with the words \"%s\"; the %s requests it lists are all GETs; and it never reached the line \"Confirmed at\", after which writes are sent" % (name, words[:70], (listed[name] or ["?"])[0]))
    stale = logs["stale-run"]
    old = re.findall(r"(?m)^CHANGE [0-9]+\. THE DUE DATE\.\n  OLD  (\S+)$", logs["first-preview"])
    now = re.findall(r"(?m)^CHANGE [0-9]+\. THE DUE DATE\.\n  OLD  (\S+)$", logs["after-the-change-by-hand"])
    c.check(len(old) == 1 and len(now) == 1 and old != now and "THE DUE DATE HAS CHANGED IN TRELLO SINCE THE PREVIEW: the preview saw %s, and it is now %s" % (old[0], now[0]) in stale
            and "NOTHING WAS SENT" in stale and "Confirmed at" not in stale and first[0] != code[0],
            "[logs] THE STALE RUN: the first preview showed the due date as %s; after the change by hand a preview shows it as %s; the confirmation of the first preview is refused and names both values, and sends nothing" % (
                old[0] if old else "?", now[0] if now else "?"))
    c.check("  OLD  %s" % now[0] in logs["preview"] if now else False, "[logs] the preview that was confirmed shows the hand-set date as the OLD value, so the date that was replaced was on the screen before the fingerprint was typed")
    ids = {}
    for label, pattern in (("board", r"[Bb]oard id:? ([0-9a-f]{24})"), ("list", r"List:? +(?:list )?id:? ([0-9a-f]{24})|List id: ([0-9a-f]{24})"), ("card", r"[Cc]ard id:? ([0-9a-f]{24})")):
        ids[label] = [sorted(set("".join(found) if isinstance(found, tuple) else found for found in re.findall(pattern, text))) for text in (logs["preview"], logs["confirmation"], result)]
    c.check(all(len(found) == 1 for row in ids.values() for found in row) and all(row[0] == row[1] == row[2] for row in ids.values()),
            "[logs] [result] the preview, the approved run and the result record name one board, one list and one card, and the same ones")
    allow = os.path.join(PARTICIPANT, "context", "trello", "new-card", "sandbox-allowlist.json") if real else os.path.join(PARTICIPANT, "skills", "trello-update-card", "fixtures", "fake-allowlist.json")
    with open(allow, encoding="utf-8") as f:
        allowed = json.load(f)["sandbox_boards"]
    c.check(ids["board"][0] and ids["board"][0][0] in allowed, "[file] [logs] that board is in the sandbox allowlist file, %s, which lists %d" % (os.path.basename(allow), len(allowed)))
    change_rows = re.findall(r"(?m)^- Change [0-9]+, .*$", result)
    c.check(all(word in result for word in ("- Status: written", "- Written at: 2", "- Confirmed by: the participant, at 2", "- To reverse: ")) and len(change_rows) == len(kinds) > 0
            and all("written, and read back. Identifier of what was changed: " in row and "the value read back from the card after the writes, " in row for row in change_rows)
            and "- Read back from the card after the writes: as asked: every change is on the card, and nothing else on it changed" in result,
            "[result] THE RESULT RECORD holds the board, list and card ids; %d changes, each saying it was written and read back and giving the value read back; when it was written; and who confirmed. "
            "(\"Who\" is the fixed words \"the participant\": the records hold no person's name.)" % len(change_rows))
    rerun = logs["rerun-confirm"]
    c.check(rerun.startswith("ALREADY WRITTEN. Nothing is sent by this run.") and "Requests sent to Trello: 1. Every one was a GET" in rerun and "The card still has every value." in rerun
            and logs["rerun-preview"].startswith("NOTHING TO CHANGE. Nothing has been written.") and "Fingerprint of this preview" not in logs["rerun-preview"],
            "[logs] THE SECOND RUN: the same fingerprint confirmed again sends one request, a GET, and says the card still has every value; the same request previewed again says NOTHING TO CHANGE and issues no fingerprint")
    every = "\n".join(list(logs.values()) + [summary, result] + ["\n".join(rows) for rows in files.values()] + [fields])
    c.check(block is not None and "the fingerprint of that preview, %s" % (code[0] if code else "?") in "\n".join(typed) and "--fingerprint %s" % (code[0] if code else "?") in "\n".join(typed),
            "[summary] THE SAME SESSION: the run's script recorded the fingerprint as typed at the terminal, and the next thing it ran was the confirm command with that fingerprint")
    c.check(not re.search(r"member id [0-9a-f]{24}|idMembers/[0-9a-f]{24}|[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[a-z]{2,}", every) and "an account's id: shown on screen and not saved" in logs["preview"],
            "[logs] no saved file of the run holds an account's id after the words \"member id\", or an email address. The account is given as \"not saved\"")
    c.check("Its name: [other people's text, shown on screen and not saved: " in logs["preview"] and "  OLD  [other people's text, shown on screen and not saved: " in logs["preview"],
            "[logs] in the saved preview the board's name, the list's name and the card's old title are given as a length and a code, not as text")
    c.say("")
    c.say("WHAT THIS DOES NOT SHOW. That Trello holds what the tool says: the tool's read-back is the tool's own words, and the person's yes is the person's. That no")
    c.say("other request was sent than those the tool lists: the list is the tool's own. The made-up Trello, in made-up-run.txt, is where the requests are counted from outside.")
    c.say("")
    c.say("RESULT: ALL CHECKS PASSED. %d checks." % c.count if not c.failed else "RESULT: %d OF %d CHECKS FAILED: %s" % (len(c.failed), c.count, "; ".join(c.failed)))
    os.makedirs(target, exist_ok=True)
    for name, rows in files.items():
        with open(os.path.join(target, name), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(rows).rstrip("\n") + "\n")
    with open(fields_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(fields)
    with open(os.path.join(target, "records-check.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(c.lines) + "\n")
    print("\n".join(c.lines))
    return 0 if not c.failed else 1


if __name__ == "__main__":
    sys.exit(main())
