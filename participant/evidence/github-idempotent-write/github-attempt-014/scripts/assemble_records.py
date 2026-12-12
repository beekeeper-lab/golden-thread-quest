#!/usr/bin/env python3
"""Puts together the records the quest names, from the saved output of the steps of the real run (logs/live-NN-*.txt),
and checks them against each other. It contacts nothing and runs no tool: it reads saved files and writes files.

    python3 -B scripts/assemble_records.py                         the real run's logs, into logs/
    python3 -B scripts/assemble_records.py --from DIR --to DIR     a rehearsal's logs, into a folder of your choosing

It writes:
    partial-run.txt     the write interrupted after the issue was made, and the rerun that did only the missing steps
    preview.txt         the preview of the whole write, and the preview of the resume
    confirmation.txt    the two approved runs, and four refusals with nothing written
    rerun.txt           the approved workflow run again, changing nothing
    records-check.txt   what this script checked, reading those saved files

Each check says in brackets what it read. [logs] is the saved output of the steps, which is the tool's own words.
[summary] is the record the run's script kept of each step's command and exit status. [result] is the result record
the tool saved. [typed] is an expectation typed here by the AI assistant that built the tools: the exit status each
step must have had, and the title, text and comment the run was to publish. [file] is a file of the repository.

Nothing here reads GitHub. That there is one issue, with its labels and comment, was seen by the tool's read-back,
in its own words, and by the person, whose answer is in the summary.
"""
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)
PARTICIPANT = os.path.abspath(os.path.join(ATTEMPT, "..", "..", ".."))
REPO = os.path.dirname(PARTICIPANT)
TOOL = os.path.join(PARTICIPANT, "skills", "github-idempotent-write", "write.py")
STEPS = ["refused-allowlist", "refused-bulk", "refused-no-such-label", "preview", "refused-missing", "refused-differs", "refused-expired", "refused-allowlist-confirm", "unchanged-preview", "interrupted",
         "stale-confirm", "resume-preview", "resume", "rerun-confirm", "rerun-preview", "rerun-first"]
EXPECTED = [1, 1, 1, 0, 1, 1, 1, 1, 0, 4, 1, 0, 0, 0, 0, 1]       # the exit status each step must have ended with, typed here and not read from the run's record
KEY = "gtq-idempotent-write-1"
TITLE = "A test issue for the idempotent-write quest"
BODY = ["Made by a quest about writes that can be interrupted and resumed.", "Nothing here needs doing. It is safe to close."]
COMMENT = "A test comment, posted as the third step of the same write."
MARK, COMMENT_MARK = "<!-- gtq-write-key: %s -->" % KEY, "<!-- gtq-write-key: %s comment -->" % KEY
NAME = r"(?:\[a name that holds the owner's name\]|[A-Za-z0-9._-]+)"
STAMP = r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} UTC"
BAR = "=" * 78
SEARCHED_NOTE = "The output above was searched for the token: not found."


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
    if ("--from" in args) != ("--to" in args) or len(args) not in (0, 4):
        print("STOPPED: give no argument, for the real run, or both --from DIR and --to DIR, for a rehearsal. Nothing was written.")
        return 1
    real = not args
    source = args[args.index("--from") + 1] if args else os.path.join(ATTEMPT, "logs")
    target = args[args.index("--to") + 1] if args else os.path.join(ATTEMPT, "logs")
    result_path = os.path.join(PARTICIPANT, "context", "github", "results", "idempotent-write.md") if real else os.path.join(source, "idempotent-write.md")
    logs = {}
    for number, name in enumerate(STEPS, 1):
        path = os.path.join(source, "live-%02d-%s.txt" % (number, name))
        if not os.path.exists(path):
            print("STOPPED: the saved output of step %d (%s) is not there. The real run has not been made, or did not finish. Nothing was written." % (number, name))
            return 1
        with open(path, encoding="utf-8") as f:
            logs[name] = f.read()
    try:
        with open(os.path.join(source, "live-run-summary.txt"), encoding="utf-8") as f:
            summary = f.read()
        with open(result_path, encoding="utf-8") as f:
            result = f.read()
    except OSError:
        print("STOPPED: the run's summary or the result record is not there. The real run has not been made, or did not finish. Nothing was written.")
        return 1
    which = "the real run against the sandbox repository" if real else "A REHEARSAL AGAINST THE MADE-UP GITHUB, not the real run"

    def at(name):
        return STEPS.index(name) + 1

    def step_block(name):
        found = re.search(r"(?m)^Step %d\. .*\n  \$ .*\n  at .*\n(?:  .*\n)*?  As expected: .*$" % at(name), summary)
        return found.group(0).split("\n") if found else ["(THE SUMMARY DOES NOT HOLD THESE LINES)"]

    def typed_line(name):
        found = re.search(r"(?m)^The person at the terminal was shown the preview of step %d .*$" % at(name), summary)
        return found.group(0) if found else "(THE SUMMARY DOES NOT HOLD THIS LINE)"

    def part(title, name):
        return [BAR, "%s  (step %d of the run: logs/live-%02d-%s.txt)" % (title, at(name), at(name), name), BAR, logs[name].rstrip("\n"), ""]

    def head(title, about):
        return [title, "github-idempotent-write, attempt github-attempt-014. Put together by scripts/assemble_records.py from the saved output of %s." % which,
                "The repository's owner and the account are not in it: they were shown on screen to the person running it. The title, the text and the comment are the run's own fixed words.", about, ""]

    files = {
        "partial-run.txt": head("A write interrupted after the issue was made, and the rerun that did only the missing steps",
                                "The interruption was made on purpose, with --stop-after issue, after the issue had been made and read back. It is not a failure of GitHub or of the network: none was arranged. The rerun is a new preview and a new confirmation.")
        + [BAR, "THE CONFIRMATION OF THE FIRST RUN, as the run's own script recorded it (logs/live-run-summary.txt)", BAR, typed_line("preview"), ""] + step_block("interrupted") + [""]
        + part("THE FIRST RUN: THE ISSUE IS MADE, AND THE RUN STOPS BEFORE THE LABELS AND THE COMMENT", "interrupted")
        + part("THE RERUN, FIRST PART: IT LOOKS FOR THE KEY, FINDS THE ISSUE, AND OFFERS ONLY THE MISSING STEPS", "resume-preview")
        + [BAR, "THE CONFIRMATION OF THE RERUN, as the run's own script recorded it", BAR, typed_line("resume-preview"), ""] + step_block("resume") + [""]
        + part("THE RERUN, SECOND PART: ONLY THE LABELS AND THE COMMENT ARE SENT. NO SECOND ISSUE", "resume"),
        "preview.txt": head("The preview of the whole write", "The workflow stops here. Nothing is written until a person confirms this preview by its fingerprint.")
        + part("THE PREVIEW: one issue, two labels, one comment, each TO DO", "preview")
        + part("THE SAME REQUEST PREVIEWED AGAIN AFTER FOUR REFUSED CONFIRMATIONS: the repository's snapshot is the same", "unchanged-preview"),
        "confirmation.txt": head("The two approved runs, and four refusals with nothing written",
                                 "The four refusals were made against the first preview, with the command that can write, after its fingerprint was typed and before it was used.")
        + [BAR, "THE CONFIRMATION, as the run's own script recorded it. The fingerprint was typed at the terminal.", "The script then ran the four refusals and a second preview, and then the command below, with the fingerprint that was typed.", BAR,
           typed_line("preview"), ""] + step_block("interrupted") + [""]
        + part("THE FIRST APPROVED RUN: tied to the preview's fingerprint. It makes the issue, and is stopped on purpose", "interrupted")
        + [BAR, "THE SECOND CONFIRMATION, of the preview made after the interruption", BAR, typed_line("resume-preview"), ""] + step_block("resume") + [""]
        + part("THE SECOND APPROVED RUN: it finishes the write", "resume")
        + part("REFUSAL 1 OF 4: A MISSING CONFIRMATION", "refused-missing") + part("REFUSAL 2 OF 4: A CHANGE THAT DIFFERS FROM THE PREVIEW (a copy of the request with another comment)", "refused-differs")
        + part("REFUSAL 3 OF 4: A PREVIEW OLDER THAN THE STATED LIMIT OF 15 MINUTES (the test clock was put 16 minutes on)", "refused-expired")
        + part("REFUSAL 4 OF 4: A REPOSITORY THAT IS NOT ON THE SANDBOX ALLOWLIST (the same confirmation, with an allowlist that lists no repository)", "refused-allowlist-confirm")
        + part("ALSO: a preview with an allowlist that lists no repository is refused before GitHub is asked anything", "refused-allowlist"),
        "rerun.txt": head("The approved workflow run again", "After the write was complete. Nothing is sent by any of these.")
        + part("THE SAME FINGERPRINT CONFIRMED AGAIN", "rerun-confirm") + part("THE SAME REQUEST PREVIEWED AGAIN: nothing to do, and no fingerprint", "rerun-preview")
        + part("THE FIRST RUN'S FINGERPRINT CONFIRMED AGAIN: it has been used", "rerun-first")
        + part("EARLIER: an unused preview made BEFORE the issue, confirmed after it. A second issue is what it would have made", "stale-confirm"),
    }

    c = Check()
    c.say("What assemble_records.py checked, reading the saved files of %s" % which)
    c.say("github-idempotent-write, attempt github-attempt-014. Nothing here reads GitHub.")
    c.say("")
    steps = re.findall(r"^Step ([0-9]+)\. .*\n  \$ .*\n  at .* Exit status: ([0-9]+)\. Expected: ([0-9]+), .*\n(?:  The .*\n|  This .*\n)*?  As expected: (yes|NO)$", summary, re.M)
    # THE REAL RUN STOPPED AT STEP 11 AND WAS CARRIED ON. Its record says so in three places, and they must all be there or none: step 11 "As expected: NO", the line STOPPED at step 11, and the
    # note CARRIED ON between steps 11 and 12. Then step 11's saved output must be the other refusal: GITHUB'S ANSWERS DO NOT AGREE.
    carried = re.findall(r"(?m)^CARRIED ON at %s by a second run of this script, with --carry-on\. " % STAMP, summary)
    between = re.search(r"(?ms)^Step 11\. .*?^  As expected: NO\n\nSTOPPED at step 11\. A command that can write had been run by then, so a write may have been sent\.\n\nCARRIED ON at [^\n]*\nGITHUB'S ANSWERS DO NOT AGREE\. [^\n]*\n"
                        r"The tool was not changed: its sha256 is the one given above\.\n\nStep 12\. ", summary)
    stopped_once = len(carried) == 1 and between is not None and summary.count("\nSTOPPED at step") == 1 and "\nStep " not in between.group(0)[8:-9]
    plain = not carried and "\nSTOPPED at step" not in summary and "CARRIED ON" not in summary
    as_expected = [row[3] for row in steps]
    c.check(len(steps) == len(STEPS) and [int(row[0]) for row in steps] == list(range(1, len(STEPS) + 1)) and (plain or stopped_once)
            and as_expected == (["yes"] * len(STEPS) if plain else ["yes"] * 10 + ["NO"] + ["yes"] * 5) and [int(row[1]) for row in steps] == EXPECTED
            and [int(row[2]) for row in steps] == EXPECTED and summary.rstrip().split("\n")[-1].startswith("DONE. One issue was made, in two runs with an interruption between them."),
            "[summary] [typed] the run's own record has %d steps, each ended with the exit status this script expects of it (%s), and its last line begins DONE. %s" % (len(STEPS), "".join(str(n) for n in EXPECTED),
            "Every step ended as the run's script expected" if plain else "THE RUN STOPPED AT STEP 11 AND WAS CARRIED ON BY A SECOND RUN OF ITS SCRIPT: step 11 was refused, with status 1 as expected, "
            "in other words than the script then expected. The record says so itself, once, between steps 11 and 12. The other fifteen steps ended as expected"))
    commands = re.findall(r"(?m)^  \$ python3 skills/github-idempotent-write/write\.py (preview|confirm) (.*)$", summary)
    flag = "--source live " if real else "--source fake "
    c.check(len(commands) == len(STEPS) and all(flag in rest and rest.count("--source") == 1 for _, rest in commands) and [kind for kind, _ in commands] == ["preview" if "preview" in name or name in STEPS[:3] else "confirm" for name in STEPS]
            and summary.startswith("The steps of the real run, in order\n" if real else "A rehearsal against the made-up GitHub\n"),
            "[summary] the record is headed as %s, each of its %d commands was run with %s, and each is the command (preview or confirm) its step names" % ("the real run" if real else "a rehearsal", len(STEPS), flag.strip()))
    def command_of(step):
        rows = step_block(step)
        return rows[1][4:] if len(rows) > 1 and rows[1].startswith("  $ ") else ""

    made_up = "$MADE/"
    wanted = {step: ("preview", "$REQUESTS/write-request.json", False, "") for step in STEPS}
    wanted.update({"refused-allowlist": ("preview", made_up + "write-request.json", True, ""), "refused-bulk": ("preview", made_up + "bulk.json", False, ""), "refused-no-such-label": ("preview", made_up + "no-such-label.json", False, ""),
                   "refused-missing": ("confirm", "$REQUESTS/write-request.json", False, ' --confirmed-by "the participant"'),
                   "refused-differs": ("confirm", made_up + "write-request.json", False, ' --fingerprint ONE --confirmed-by "the participant"'),
                   "refused-expired": ("confirm", "$REQUESTS/write-request.json", False, ' --fingerprint ONE --confirmed-by "the participant" --pretend-minutes-later 16'),
                   "refused-allowlist-confirm": ("confirm", "$REQUESTS/write-request.json", True, ' --fingerprint ONE --confirmed-by "the participant"'),
                   "interrupted": ("confirm", "$REQUESTS/write-request.json", False, ' --fingerprint ONE --confirmed-by "the participant" --stop-after issue'),
                   "stale-confirm": ("confirm", "$REQUESTS/write-request.json", False, ' --fingerprint NINE --confirmed-by "the participant"'),
                   "resume": ("confirm", "$REQUESTS/write-request.json", False, ' --fingerprint TWO --confirmed-by "the participant" --result RESULT'),
                   "rerun-confirm": ("confirm", "$REQUESTS/write-request.json", False, ' --fingerprint TWO --confirmed-by "the participant"'),
                   "rerun-first": ("confirm", "$REQUESTS/write-request.json", False, ' --fingerprint ONE --confirmed-by "the participant"')})

    waits = [int(n) for n in re.findall(r"Typed, ([0-9]+) seconds after it was shown: the fingerprint of that preview", summary)]
    c.check(len(waits) == 2 and all(n <= 600 for n in waits), "[summary] each of the two fingerprints was typed within the ten minutes allowed: after %s seconds" % " and ".join(str(n) for n in waits))
    c.check("is there exactly one issue with the title, with two labels and one comment? Answered: yes" in summary and ("(answered by the rehearsal" in summary) != real,
            "[summary] the person at the terminal was asked what the repository shows in their browser, and answered yes" + ("" if real else " (IN THIS REHEARSAL NO PERSON ANSWERED)"))
    tool_sha = re.findall(r"(?m)^The tool that was run: skills/github-idempotent-write/write\.py, sha256 ([0-9a-f]{64})\.$", summary)
    with open(TOOL, "rb") as f:
        now_sha = hashlib.sha256(f.read()).hexdigest()
    c.check(tool_sha == [now_sha], "[summary] [file] the tool that was run is the tool that is in the skill folder now: sha256 %s" % (tool_sha[0][:16] + "..." if tool_sha else "?"))

    def code_of(name):
        found = re.findall(r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$", logs[name])
        return found[0] if len(found) == 1 else "?" * 12

    def said(name):
        return [row for row in logs[name].split("\n") if row.startswith(("REFUSED: ", "ALL DONE", "A PERSON NEEDS", "IT IS NOT KNOWN", "STOPPED ON PURPOSE", "PREVIEW.", "NOTHING TO DO", "ALREADY WRITTEN"))]

    def sent(name):
        """The requests a step lists, as (method, path), read from the list at its end."""
        tail = logs[name].split("Requests sent to GitHub: ")[-1]
        return re.findall(r"(?m)^  (GET|POST|PATCH|PUT|DELETE) (\S+)$", tail)

    def loose(name):
        """Every place in a step's output that looks like a request at all: a method and then an address, however it is spaced, wherever it stands."""
        return re.findall(r"(?i)\b(GET|POST|PATCH|PUT|DELETE)\b[ \t]+(/\S*)", logs[name])

    def counted(name):
        found = re.findall(r"(?m)^Requests sent to GitHub: ([0-9]+)\. ", logs[name])
        return int(found[0]) if len(found) == 1 else -1

    def last_line(name):
        return [row for row in logs[name].rstrip("\n").split("\n") if row.strip() and row != SEARCHED_NOTE][-1]

    one, two, nine = code_of("preview"), code_of("resume-preview"), code_of("unchanged-preview")
    shape = re.compile(r"python3 skills/github-idempotent-write/write\.py (preview|confirm) --log (\S*/)?logs/(live-[0-9]{2}-[a-z-]+\.txt) --source (?:live|fake) --state \$STATE --request (\S+) --allowlist (\S+)(.*)")
    off = []
    for number_, step in enumerate(STEPS, 1):
        found = shape.fullmatch(command_of(step))
        kind, request_, empty, more = wanted[step]
        more = re.sub(r" --result RESULT$", "", more.replace("ONE", one).replace("TWO", two).replace("NINE", nine))
        got_more = re.sub(r" --result \S+/idempotent-write\.md$", "", found.group(6)) if found else None
        if not found or (found.group(1), found.group(3), found.group(4)) != (kind, "live-%02d-%s.txt" % (number_, step), request_) or ("empty-allowlist.json" in found.group(5)) != empty or got_more != more \
                or (step == "resume") != bool(found and " --result " in found.group(6)):
            off.append(step)
    c.check(not off, "[summary] [typed] each step's command is the one this script expects of it, word for word: the kind, the log it saved, the one state folder, the request file (the real one, or the copy made to be refused), "
            "the allowlist (the real one, or the empty one), and the fingerprint, the confirmer, --stop-after, the test clock and --result where each belongs, and nowhere else%s" % ("" if not off else ". NOT SO: " + ", ".join(off)))
    times = re.findall(r"(?m)^  at (%s)\. Exit status" % STAMP, summary)
    c.check(len(times) == len(STEPS) and times == sorted(times), "[summary] the %d steps were run in order of time: from %s to %s" % (len(STEPS), times[0] if times else "?", times[-1] if times else "?"))
    repo_names = sorted(set(re.findall(r"(?m)^Repository: +\[owner\]/(%s) \(its id" % NAME, "\n".join(logs.values()))))
    name = repo_names[0] if len(repo_names) == 1 else "?"
    issues = "/repos/[owner]/%s/issues" % name
    number = (re.findall(r"(?m)^Step 1 of 3 \(the issue\): GitHub answered 201\. It made issue #([0-9]+) \(issue id ([0-9]+)\)\.$", logs["interrupted"]) + [("0", "0")])[0]

    c.say("")
    c.say("THE PREVIEW (criteria 4 and 5)")
    text = logs["preview"]
    c.check(text.startswith("PREVIEW. Nothing has been written.") and re.search(r"(?m)^Repository:   \[owner\]/%s \(its id at GitHub is shown on screen and not saved; (?:private|public)\)\. On the sandbox allowlist: yes\.$" % NAME, text) is not None
            and "\nKey:          %s\n" % KEY in text and "  1. THE ISSUE      TO DO. A NEW ISSUE would be made" in text and "\n       | %s\n" % TITLE in text
            and "\n       | %s\n       | %s\n       | \n       | %s\n" % (BODY[0], BODY[1], MARK) in text and re.search(r"(?m)^  2\. THE LABELS     TO DO: \"[^\"]+\", \"[^\"]+\" would be put on the issue\.", text) is not None
            and "  3. THE COMMENT    TO DO. ONE COMMENT would be posted" in text and "\n       | %s\n       | \n       | %s\n" % (COMMENT, COMMENT_MARK) in text,
            "[logs] [typed] the preview names the repository and says it is on the allowlist; shows the key; and shows the three steps as TO DO, with the title, the text and the comment word for word as this script expects, "
            "each ending with the key's mark, and two labels")
    rights = re.findall(r"(?m)^Permission check, asked of GitHub: this account's rights in the repository: ([a-z, ]+)\. ", text)
    c.check(len(rights) == 1 and any(word in rights[0].split(", ") for word in ("admin", "maintain", "push", "triage")) and "\nDuplicate check, made against the repository as GitHub returned it for this preview:\n  Issues that carry this key: none.\n" in text
            and "  Open issues with this title and no key: none." in text and "  What this state folder remembers of the key: nothing." in text and "\nWhere GitHub cannot check: it has no 'create only if it is not there'." in text,
            "[logs] the preview records the permission check, with rights that allow it (%s), and the duplicate check (no issue carries the key, none has the title), and says where GitHub cannot check" % (rights[0] if rights else "?"))
    snaps = {step: re.findall(r"Snapshot of the repository, as GitHub returned it, (?:before|after) the preview: +([0-9a-f]{16})", logs[step]) for step in ("preview", "unchanged-preview", "resume-preview", "rerun-preview")}
    c.check(len(code_of("preview")) == 12 and one != "?" * 12 and all(method == "GET" for method, _ in sent("preview")) and counted("preview") == len(sent("preview")) > 0
            and "\nNothing has been written. To do the steps marked TO DO, a person who has read this preview confirms it by its fingerprint.\n" in text,
            "[logs] the preview gives a fingerprint (%s), says nothing has been written, and lists %d requests, every one a GET" % (one, counted("preview")))
    c.say("  note In each preview the tool prints the snapshot of the repository before and after. They are always equal: the tool refuses to show a preview in which they differ.")
    c.say("       What can be checked is the next line: two previews, made at different times, with four refused confirmations between them.")
    c.check(all(len(pair) == 2 for pair in snaps.values()) and snaps["preview"] == snaps["unchanged-preview"] and nine not in (one, two, "?" * 12),
            "[logs] THE REPOSITORY UNCHANGED, BEFORE AND AFTER: the snapshot in the preview made after the four refused confirmations is the first preview's: %s" % (snaps["preview"][0] if snaps["preview"] else "?"))

    c.say("")
    c.say("THE FOUR REFUSALS, AND THE OTHERS (criteria 6 and 7)")
    wrote = {step: [row for row in sent(step) if row[0] != "GET"] + re.findall(r"\b(POST|PATCH|PUT|DELETE)\b", logs[step]) for step in STEPS}
    quiet = [step for step in STEPS if step not in ("interrupted", "resume")]
    c.check(all(not wrote[step] for step in quiet) and all(counted(step) == len(sent(step)) == len(loose(step)) and logs[step].count("Requests sent to GitHub: ") == 1 for step in STEPS)
            and [row for step in STEPS for row in loose(step)] == [row for step in STEPS for row in sent(step)]
            and all(re.search(r"(?m)^Requests sent to GitHub: (?:0\. (?:Nothing was asked of GitHub|This run was refused before any connection was made)\.|[0-9]+\. Every one was a GET, which reads and cannot change anything\.)$", logs[step]) for step in quiet),
            "[logs] each of the %d steps prints one list of the requests it sent, as long as the number it gives; nothing else in its output has the form of a request, however spaced; "
            "and only the two approved runs have the word POST anywhere in their output" % len(STEPS))
    found_files = sorted(name_ for name_ in os.listdir(source) if name_.startswith("live-") and name_.endswith(".txt") and name_ != "live-run-summary.txt")
    c.check(found_files == ["live-%02d-%s.txt" % (number_, name_) for number_, name_ in enumerate(STEPS, 1)], "[logs] the folder holds the saved output of those %d steps and of no other step" % len(STEPS))
    made_lines = [step for step in STEPS for _ in re.findall(r"It made issue #[0-9]+", logs[step])]
    c.check(made_lines == ["interrupted"], "[logs] the words \"It made issue\" are in the output of one step, once: the interrupted run")
    c.check(all(("\n" + SEARCHED_NOTE + "\n" in logs[step]) == real for step in STEPS), "[logs] %s" % (
        "every step's output ends with the line a run against the real GitHub adds, saying its output was searched for the token" if real else "no step's output has the line a run against the real GitHub adds: this is a rehearsal"))
    for step, words, asked in (("refused-allowlist", "REFUSED: the repository [owner]/%s is not on the sandbox allowlist (" % name, 0), ("refused-bulk", "REFUSED: ONE REQUEST MAKES ONE ISSUE", 0), ("refused-no-such-label", "REFUSED: THE LABEL \"gtq-no-such-label\" IS NOT IN THE REPOSITORY", None)):
        c.check(len(said(step)) == 1 and said(step)[0].startswith("REFUSED: ") and words in said(step)[0] and "\nNothing has been written.\n" in logs[step] and "Fingerprint of this preview" not in logs[step]
                and (asked is None or counted(step) == asked), "[logs] %s, a preview: refused with the words \"%s\"; no fingerprint was issued%s" % (step, words[:62], "; and GitHub was asked nothing (0 requests)" if asked == 0 else ""))
    for step, words in (("refused-missing", "REFUSED: no confirmation was given"), ("refused-differs", "REFUSED: the change is not the one that was previewed: the request is not the file the preview showed"),
                        ("refused-expired", "REFUSED: this preview is too old. It was made "),
                        ("refused-allowlist-confirm", "REFUSED: worked out again against GitHub, the request can no longer be made as previewed: the repository [owner]/%s is not on the sandbox allowlist (" % name)):
        old = re.findall(r"^REFUSED: this preview is too old\. It was made ([0-9]+) minutes ago and the limit is 15\. ", (said(step) or [""])[0])
        c.check(len(said(step)) == 1 and said(step)[0].startswith("REFUSED: ") and words in said(step)[0] and "\nNothing has been written.\n" in logs[step] and "Confirmed at" not in logs[step]
                and ("--fingerprint %s " % one in "\n".join(step_block(step))) != (step == "refused-missing")
                and (step != "refused-expired" or (len(old) == 1 and 16 <= int(old[0]) <= 26 and logs[step].startswith("TEST CLOCK: pretending it is 16 minutes later than it is.\n"))),
                "[logs] [summary] %s, a confirmation%s: refused with the words \"%s\"; it sent no write; and it never reached the line \"Confirmed at\", after which writes are sent" % (
                    step, "" if step == "refused-missing" else " naming the first preview's fingerprint", words[:62]))

    c.say("")
    c.say("THE INTERRUPTED RUN (criteria 1, 7)")
    text = logs["interrupted"]
    c.check(text.startswith("CONFIRMATION for preview %s, given by: the participant" % one) and "the fingerprint of that preview, %s" % one in typed_line("preview") and "--fingerprint %s " % one in "\n".join(step_block("interrupted"))
            and "--stop-after issue" in "\n".join(step_block("interrupted")) and len(re.findall(r"(?m)^Confirmed at %s\. The writes below are made by this same run of the command\.$" % STAMP, text)) == 1,
            "[logs] [summary] THE CONFIRMATION IS TIED TO THE PREVIEW: the fingerprint the preview issued (%s) is the one that was typed and the one the run names. The run says its writes were made by that same run of the command. "
            "It was run with --stop-after issue" % one)
    order = sent("interrupted")
    c.check("\nKey:          %s\n" % KEY in text and "\n  the whole list of issues was read again, for the key: none carries it, as the preview showed: ok\n" in text
            and ("POST", issues) in order and ("GET", issues) in order[:order.index(("POST", issues))] and order[order.index(("POST", issues)) + 1:] == [("GET", "%s/%s" % (issues, number[0]))]
            and re.findall(r"(?m)^  the preview is ([0-9]+) minutes old, and the limit is 15: ok$", text) and int(re.findall(r"(?m)^  the preview is ([0-9]+) minutes old", text)[0]) <= 15,
            "[logs] THE RUN LOOKED BEFORE IT WROTE: it names the key, says it read the whole list of issues again and found none with the key, and its list of requests has the reading of the list BEFORE the request to make the issue, "
            "and after it only the reading of the new issue")
    c.check(number[0] != "0" and [row for row in sent("interrupted") if row[0] != "GET"] == [("POST", issues)] and "\n     Read back: issue #%s carries the key, and its title and text are what was sent.\n" % number[0] in text
            and said("interrupted") == ["STOPPED ON PURPOSE after step 1 of 3 (the issue), by --stop-after. THIS IS AN INTERRUPTION MADE FOR THE RECORD, NOT A FAILURE."]
            and "Step 2 of 3" not in text and "Step 3 of 3" not in text and "  Done and read back: the issue. NOT DONE: the labels, the comment." in text,
            "[logs] THE WRITE WAS INTERRUPTED AFTER THE ISSUE: the run sent one write, the request to make the issue; GitHub made issue #%s; read back, it carries the key; the run then stopped, and says the labels and the comment were not done. "
            "(The stop was made on purpose, by --stop-after. It is not a failure of GitHub or the network)" % number[0])

    c.say("")
    c.say("THE RERUN (criteria 2 and 3)")
    text = logs["resume-preview"]
    listed = {step: re.findall(r"by reading the repository's whole list of issues, ([0-9]+) of them", logs[step]) for step in ("preview", "resume-preview", "rerun-preview")}
    c.check("  1. THE ISSUE      ALREADY THERE: issue #%s (issue id %s) carries the key" % number in text and re.search(r"(?m)^  2\. THE LABELS     TO DO: \"[^\"]+\", \"[^\"]+\" would be put on the issue\. Each", text) is not None
            and "  3. THE COMMENT    TO DO." in text and "  Issues that carry this key: one, #%s." % number[0] in text and "  What this state folder remembers of the key: the issue was made." in text
            and "for the key's mark, and then that issue and its comments. Not by GitHub's search." in text and all(method == "GET" for method, _ in sent("resume-preview")),
            "[logs] THE RERUN LOOKED FOR THE KEY BEFORE ACTING: its preview read the whole list of issues, found issue #%s by its key, and shows the issue as ALREADY THERE and the labels and the comment as TO DO. It sent only GETs" % number[0])
    c.check(all(len(found) == 1 for found in listed.values()) and int(listed["resume-preview"][0]) == int(listed["preview"][0]) + 1 and snaps["resume-preview"] != snaps["preview"],
            "[logs] the list the rerun read has one issue more than the list the first preview read (%s, then %s)" % (listed["preview"][0] if listed["preview"] else "?", listed["resume-preview"][0] if listed["resume-preview"] else "?"))
    text = logs["resume"]
    writes = [row for row in sent("resume") if row[0] != "GET"]
    back = text.split("Read back from GitHub after the last step:\n")[1].split("\n\n")[0].split("\n") if "Read back from GitHub after the last step:\n" in text else []
    c.check(text.startswith("CONFIRMATION for preview %s, given by: the participant" % two) and "the fingerprint of that preview, %s" % two in typed_line("resume-preview") and "--fingerprint %s " % two in "\n".join(step_block("resume"))
            and "--stop-after" not in "\n".join(step_block("resume")) and two != one,
            "[logs] [summary] the rerun was confirmed by the fingerprint of its own preview (%s), typed at the terminal: another fingerprint than the first run's" % two)
    c.check("\nStep 1 of 3 (the issue): NOT SENT. Issue #%s already carries the key.\n" % number[0] in text and writes == [("POST", "%s/%s/labels" % (issues, number[0])), ("POST", "%s/%s/comments" % (issues, number[0]))]
            and re.search(r"(?m)^Step 2 of 3 \(the labels\): GitHub answered 200\. Sent: \"[^\"]+\", \"[^\"]+\"\.$", text) is not None and "\nStep 3 of 3 (the comment): GitHub answered 201.\n" in text,
            "[logs] ONLY THE MISSING STEPS WERE PERFORMED: the rerun did not send the request to make an issue. It sent two writes, both to issue #%s: its labels (answered 200) and its comment (answered 201)" % number[0])
    order, n = sent("resume"), "%s/%s" % (issues, number[0])
    places = [index for index, row in enumerate(order) if row[0] == "POST"]
    c.check(len(places) == 2 and ("GET", issues) in order[:places[0]] and order[places[0] - 1] == ("GET", n) and ("GET", n + "/comments") in order[places[0] + 1:places[1]]
            and order[places[1] + 1:] == [("GET", n + "/comments"), ("GET", issues), ("GET", n), ("GET", n + "/comments")]
            and "\n  the whole list of issues was read again, for the key: issue #%s carries it, as the preview showed: ok\n" % number[0] in text and "\n     Read back: the issue has every label asked for.\n" in text and "\nKey:          %s\n" % KEY in text,
            "[logs] THE RERUN READ BEFORE EACH WRITE (criterion 2): its list of requests has the reading of the whole list before any write; the reading of the issue just before the labels are sent; the reading of the comments between the two writes; "
            "and after the last write the comments, the whole list, the issue and the comments again. It says it found issue #%s by the key before writing" % number[0])
    labels = {"offered": re.findall(r"(?m)^  2\. THE LABELS     TO DO: (\"[^\"]+\", \"[^\"]+\") would be put on the issue\. Each", logs["preview"]),
              "offered again": re.findall(r"(?m)^  2\. THE LABELS     TO DO: (\"[^\"]+\", \"[^\"]+\") would be put on the issue\. Each", logs["resume-preview"]),
              "sent": re.findall(r"(?m)^Step 2 of 3 \(the labels\): GitHub answered 200\. Sent: (\"[^\"]+\", \"[^\"]+\")\.$", text),
              "read back": re.findall(r"(?m)^  the issue has every label asked for: (\"[^\"]+\", \"[^\"]+\"): yes$", text),
              "in the record": re.findall(r"(?m)^- Step 2, the labels: added by this run: .+\. The read-back value: the issue has (\"[^\"]+\", \"[^\"]+\")$", result),
              "there afterwards": re.findall(r"(?m)^  2\. THE LABELS     ALREADY THERE: (\"[^\"]+\", \"[^\"]+\")\. Nothing would be sent\.$", logs["rerun-preview"])}
    c.check(all(len(found) == 1 for found in labels.values()) and len(set(found[0] for found in labels.values() if found)) == 1
            and "\n       | %s\n       | \n       | %s\n" % (COMMENT, COMMENT_MARK) in logs["resume-preview"],
            "[logs] [result] [typed] THE SAME TWO LABELS throughout: offered by the first preview, offered again by the rerun's, sent, read back, in the result record, and found there afterwards: %s. "
            "The rerun's preview shows the comment word for word as this script expects" % (labels["sent"][0] if labels["sent"] else "?"))
    one_comment = re.findall(r"(?m)^     Read back: one comment on the issue carries the key: comment id ([0-9]+)\.$", text)
    c.check(len(back) == 5 and all(row.startswith("  ") and row.endswith(": yes") for row in back)
            and len(one_comment) == 1 and "  exactly one comment on the issue carries the key, and its text is what the request asks: comment id %s: yes" % one_comment[0] in back and "  exactly one issue of the repository carries the key: #%s: yes" % number[0] in back
            and "  issues in the list now that were not there before this run: none. Of those, opened by this account with this title: none. This run made 0: yes" in back
            and last_line("resume").startswith("ALL DONE: issue #%s carries the key %s" % (number[0], KEY)) and "A PERSON NEEDS" not in text and "IT IS NOT KNOWN" not in text,
            "[logs] NO SECOND ISSUE: read back after the last step, exactly one issue carries the key, #%s; no issue is in the list that was not there before the rerun; and all five read-back lines say yes" % number[0])
    creates = sum(1 for step in STEPS for row in sent(step) if row == ("POST", issues))
    c.check(creates == 1 and sum(len([row for row in sent(step) if row[0] != "GET"]) for step in STEPS) == 3,
            "[logs] in all %d steps of the run, the request to make an issue was sent once, and three writes were sent in all: the issue, the labels, the comment" % len(STEPS))

    c.say("")
    c.say("THE RESULT RECORD (criterion 8)")
    comment = re.findall(r"(?m)^     Read back: one comment on the issue carries the key: comment id ([0-9]+)\.$", text)
    at_confirm = re.findall(r"(?m)^Confirmed at (%s)\." % STAMP, text)
    made = re.findall(r"(?m)^Made:    (%s)$" % STAMP, logs["resume-preview"])
    finished = re.findall(r"(?m)^- Finished at: (%s)$" % STAMP, result)
    c.check(result.startswith("# Result record: one GitHub issue made in steps\n\n- Repository: [owner]/%s (its id at GitHub is not saved" % name) and "\n- Issue: number %s (issue id %s)\n" % number in result
            and "\n- Key: %s, stored as the last line of the issue's text and of the comment\n" % KEY in result and "\n- Status: complete\n" in result and len(comment) == 1
            and "\n- Step 1, the issue: already there before this run. Identifier: issue id %s\n" % number[1] in result and re.search(r"(?m)^- Step 2, the labels: added by this run: .+\. The read-back value: the issue has \"", result) is not None
            and "\n- Step 3, the comment: posted by this run: comment id %s\n- Identifier of the comment: comment id %s\n" % (comment[0], comment[0]) in result,
            "[result] [logs] the result record holds the repository, the issue's number (%s), the key, and for each step what was done and its identifier or read-back value: issue id %s, the labels, comment id %s. "
            "They are the numbers the two runs printed" % (number[0], number[1], comment[0] if comment else "?"))
    lines_wanted = [r"- Repository: \[owner\]/%s \(its id at GitHub is not saved: for a public repository it would lead to the owner's name\)" % re.escape(name), r"- Issue: number %s \(issue id %s\)" % number,
                    r"- Key: %s, stored as the last line of the issue's text and of the comment" % KEY, r"- Request: write-request\.json", r"- Status: complete", r"- Step 1, the issue: already there before this run\. Identifier: issue id %s" % number[1],
                    r"- Step 2, the labels: added by this run: .+\. The read-back value: the issue has \"[^\"]+\", \"[^\"]+\"", r"- Step 3, the comment: posted by this run: comment id [0-9]+", r"- Identifier of the comment: comment id [0-9]+",
                    r"- Finished at: %s" % STAMP, r"- Confirmed by: the participant, at %s" % STAMP, r"- Account: \[the token's account\], read from GitHub with the token", r"- Preview: fingerprint [0-9a-f]{12}, made %s" % STAMP,
                    r"- Every confirmation that sent a write for this key, by this state folder's record, in order: [0-9a-f]{12}, [0-9a-f]{12}",
                    r"- Read back from GitHub after the last step: as asked: one issue with the key, its title and text, its labels, and one comment with the key", r"- To reverse: close the issue by hand\. .*"]
    rows = result.rstrip("\n").split("\n")[2:]
    block = text.split("\nRESULT RECORD\n")[1].split("\n\n")[0].split("\n") if "\nRESULT RECORD\n" in text else []
    c.check(len(rows) == len(lines_wanted) and all(re.fullmatch(pattern, row) for pattern, row in zip(lines_wanted, rows)) and ["- " + row[2:] for row in block] == rows,
            "[result] [logs] the result record has %d lines, each of the form this script expects and no other, and they are, line for line, the result record the rerun printed" % len(lines_wanted))
    c.check(len(at_confirm) == 1 and len(made) == 1 and len(finished) == 1 and made[0] <= at_confirm[0] <= finished[0] and "\n- Confirmed by: the participant, at %s\n" % at_confirm[0] in result
            and "\n- Preview: fingerprint %s, made %s\n" % (two, made[0]) in result and "\n- Every confirmation that sent a write for this key, by this state folder's record, in order: %s, %s\n" % (one, two) in result
            and "\n- Account: [the token's account], read from GitHub with the token\n" in result,
            "[result] [logs] it holds when it finished, who confirmed and when, and the preview's fingerprint and time, in that order of time; and it names both confirmations that wrote for the key, the interrupted one first. "
            "(\"Who\" is the fixed words \"the participant\", and the account is \"[the token's account]\": the records hold no person's name, and so do not say who)")

    c.say("")
    c.say("RUN AGAIN (criterion 9)")
    text = logs["rerun-confirm"]
    c.check(text.startswith("ALREADY WRITTEN. Nothing is sent by this run.") and "The preview %s was confirmed" % two in text and "issue #%s carries the key %s. Steps still to do: none." % (number[0], KEY) in text
            and last_line("rerun-confirm") == "NOTHING WAS SENT: no duplicate, repeated or conflicting change was made. The write is still complete." and all(method == "GET" for method, _ in sent("rerun-confirm")),
            "[logs] the same fingerprint confirmed again sends only GETs, finds issue #%s with no step left to do, and says nothing was sent" % number[0])
    text = logs["rerun-preview"]
    c.check(text.startswith("NOTHING TO DO. Nothing has been written.") and "Fingerprint of this preview" not in text and "  1. THE ISSUE      ALREADY THERE: issue #%s " % number[0] in text and "  2. THE LABELS     ALREADY THERE: " in text
            and "  3. THE COMMENT    ALREADY THERE: comment id %s carries the key, and this account posted it. It is not posted again." % (comment[0] if comment else "?") in text
            and "  Issues that carry this key: one, #%s." % number[0] in text and listed["rerun-preview"] == listed["resume-preview"],
            "[logs] the same request previewed again says NOTHING TO DO and issues no fingerprint: all three steps are ALREADY THERE, one issue carries the key, and the repository has as many issues as when the rerun began (%s)"
            % (listed["rerun-preview"][0] if listed["rerun-preview"] else "?"))
    c.check(said("rerun-first") and said("rerun-first")[0].startswith("REFUSED: the preview %s has been used (recorded as 'stopped part way')" % one) and not wrote["rerun-first"]
            and len(said("stale-confirm")) == 1 and not wrote["stale-confirm"]
            and ((plain and said("stale-confirm")[0].startswith("REFUSED: the change is not the one that was previewed: THE STEPS ARE NOT AS THE PREVIEW SHOWED.") and "NOTHING WAS SENT" in said("stale-confirm")[0])
                 or (not plain and said("stale-confirm")[0].startswith("REFUSED: worked out again against GitHub, the request can no longer be made as previewed: GITHUB'S ANSWERS DO NOT AGREE: issue #%s carries the key %s when it is read alone, "
                                                                        "and the list of the repository's issues, read a moment before, does not show it." % (number[0], KEY))
                     and "\nNothing has been written.\n" in logs["stale-confirm"] and "Every one was a GET, which reads and cannot change anything." in logs["stale-confirm"]))
            and "--fingerprint %s " % code_of("unchanged-preview") in "\n".join(step_block("stale-confirm")) and code_of("unchanged-preview") not in (one, two),
            "[logs] [summary] two old fingerprints are refused, and send no write: the interrupted run's own, which has been used; and that of a preview made before the issue and never used, which would have made a second issue"
            + ("" if plain else ". THAT SECOND ONE WAS REFUSED BECAUSE GITHUB'S LIST OF ISSUES DID NOT YET SHOW THE ISSUE MADE TWO SECONDS BEFORE, while the issue read alone carried the key: the tool says GitHub's answers do not agree, and offers nothing"))

    c.say("")
    c.say("ONE REPOSITORY, AND NO NAMES")
    allow = os.path.join(REPO, "local-data", "github-add-comment", "allowlist.json") if real else os.path.join(PARTICIPANT, "skills", "github-idempotent-write", "fixtures", "fake-allowlist.json")
    try:
        with open(allow, encoding="utf-8") as f:
            allowed = json.load(f)["sandbox_repositories"]
        owner, repo = allowed[0].split("/")
    except (OSError, ValueError, KeyError, IndexError, AttributeError):
        allowed, owner, repo = [], None, None
    every = "\n".join(list(logs.values()) + [summary, result] + ["\n".join(rows) for rows in files.values()])
    others = []
    for folder in sorted(set([source, os.path.dirname(result_path)])):
        for found in sorted(os.listdir(folder)):
            if os.path.isfile(os.path.join(folder, found)) and found.endswith((".txt", ".md")):
                with open(os.path.join(folder, found), encoding="utf-8", errors="replace") as f:
                    others.append(f.read())
    c.check(len(allowed) == 1 and owner is not None and repo_names in ([repo], ["[a name that holds the owner's name]"] if owner.lower() in repo.lower() else [repo]),
            "[file] [logs] every step names one repository, and it is the one repository of the sandbox allowlist the run used. (The allowlist is in a folder Git ignores.)")
    c.check(owner is not None and (re.search("(?i)" + re.escape(owner), every + "\n" + "\n".join(others)) is None or not real) and "/repos/" in every
            and all(found == "[owner]" for found in re.findall(r"/repos/([^/\s]+)/", every)),
            "[file] [logs] THE OWNER'S NAME IS IN NO SAVED FILE, alone or inside a longer word, in any capitals: this script read it from the allowlist, without printing it, and searched every .txt and .md file in the logs folder and the results folder, and every file it writes. "
            "In the files of this run, every address of a request gives it as [owner]" + ("" if real else " (IN THIS REHEARSAL the made-up owner's name is not searched for: the fixtures are named after it)"))
    c.check(not re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[a-z]{2,}|github\.com/|\"login\"|/Users/|/home/|/private/|/var/|/tmp/|/opt/|/Volumes/|~/|[A-Za-z]:\\|repository id [0-9]|sha256 [0-9a-f]{8}", every.replace(now_sha, "(the tool's own)").replace(now_sha[:16], "(the tool's own)")),
            "[logs] no saved file of this run holds an email address, a web address at GitHub, a path that starts in a home, temporary or mounted folder, the repository's id, or a checksum other than the tool's own. "
            "THE ACCOUNT'S NAME IS NOT SEARCHED FOR: this script does not know it. The tool is given it by GitHub and has no line that saves it")
    c.say("")
    c.say("WHAT THIS DOES NOT SHOW. That GitHub holds what the tool says: the read-back is the tool's own words, and the person's yes is the person's. That no other request")
    c.say("was sent than those the tool lists: the list is the tool's own. The made-up GitHub, in made-up-run.txt, is where the requests are counted from outside. That the")
    c.say("resume works after a REAL failure: the interruption here was made on purpose, after a step that had been read back. A lost answer is shown on the made-up GitHub only.")
    c.say("That these files are of a real run and not of a rehearsal dressed as one: a person who rewrote the summary and every log could make them agree. What ties them to")
    c.say("GitHub is the issue itself, which a reviewer can open, with its number, its mark as the last line of its text, and the comment's id.")
    c.say("How long the person read each preview before typing: the seconds are recorded above as they were, and a fingerprint typed at once is accepted.")
    c.say("")
    c.say("RESULT: ALL CHECKS PASSED. %d checks." % c.count if not c.failed else "RESULT: %d OF %d CHECKS FAILED: %s" % (len(c.failed), c.count, "; ".join(c.failed)))
    os.makedirs(target, exist_ok=True)
    for name_, rows in files.items():
        with open(os.path.join(target, name_), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(rows).rstrip("\n") + "\n")
    with open(os.path.join(target, "records-check.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(c.lines) + "\n")
    print("\n".join(c.lines))
    return 0 if not c.failed else 1


if __name__ == "__main__":
    sys.exit(main())
