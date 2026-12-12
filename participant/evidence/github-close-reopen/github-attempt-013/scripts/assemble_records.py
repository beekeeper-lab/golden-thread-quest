#!/usr/bin/env python3
"""Puts together the records the quest names, from the saved output of the steps of the real run (logs/live-NN-*.txt),
and checks them against each other. It contacts nothing: it reads saved files and writes files. The one command it runs
is `state.py rules`, which prints the list of reasons the code holds, reads no file and asks GitHub nothing.

    python3 -B scripts/assemble_records.py                         the real run's logs, into logs/ and the context folder
    python3 -B scripts/assemble_records.py --from DIR --to DIR     a rehearsal's logs, into a folder of your choosing

It writes:
    no-reason-run.txt   a change with no reason, or one not on the list, refused before GitHub is asked anything
    preview.txt         the two previews that were confirmed: the close, and the reopen
    confirmation.txt    the two approved runs, and four refusals with nothing written
    rerun.txt           the approved close run a second time
    rules.md            (context/github/state) the allowed reasons and what each needs, with the runs that show them
    close-reopen.md     (context/github/results) the two result records the tool saved, in one file
    records-check.txt   what this script checked, reading those saved files

Each check says in brackets what it read. [logs] is the saved output of the steps, which is the tool's own words.
[summary] is the record the run's script kept of each step's exit status. [result] is a result record the tool saved.
[audit] is the audit log, read by code of this script that shares nothing with the tool. [file] is a file of the
repository. Nothing here reads GitHub: that the issue really was closed and reopened was seen by the tool's read-back,
in its own words, and by the person, whose answer is in the summary.
"""
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)
PARTICIPANT = os.path.abspath(os.path.join(ATTEMPT, "..", "..", ".."))
REPO = os.path.dirname(PARTICIPANT)
TOOL = os.path.join(PARTICIPANT, "skills", "github-close-reopen", "state.py")
STEPS = ["refused-no-reason", "refused-bad-reason", "refused-duplicate-no-number", "refused-bulk", "refused-allowlist", "preview-close", "refused-missing", "refused-differs", "refused-expired",
         "refused-allowlist-confirm", "unchanged-preview", "confirm-close", "rerun-confirm", "rerun-preview", "stale-confirm", "preview-reopen", "confirm-reopen", "audit-check"]
BAR = "=" * 78
EXPECTED = [1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 0, 0, 0]       # the exit status each step must have ended with, typed here and not read from the run's record
NAME = r"(?:\[a name that holds the owner's name\]|[A-Za-z0-9._-]+)"     # a repository's own name, as the tool saves it
NOTES = {"close": "A test for the close-reopen quest: nothing is wrong with this issue.", "reopen": "The close was only a test for the close-reopen quest."}     # typed here as in live_run.py
SAYS = {"close": "Closed as not planned.", "reopen": "Reopened: it was closed in error."}
STAMP = r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} UTC"
FIELDS = ("time", "repository", "issue", "action", "reason", "note", "duplicate of", "outcome", "state read back", "reason read back", "comment id", "event id", "actor", "confirmed by",
          "preview fingerprint", "previous entry")

RULES_DOC = """# The rules for closing and reopening an issue

Written by `scripts/assemble_records.py` of the attempt `github-attempt-013`. The list of reasons is printed by the
tool from the table its code holds (`state.py rules`), so that block cannot say one thing and the code another. The
prose around it was written by hand. The runs
under it are the saved output of steps of %s.

## The rule

An issue's state is a claim: closed says "this is dealt with", open says "this is not". This workflow does not make
that claim without a reason from the list below, and what the reason needs. The reason is written in three places:
GitHub's own reason field, a comment on the issue, and the audit log beside this file.

```
%s
```

## How the reasons were chosen

- **The three reasons to close are the three GitHub itself records.** Nothing is translated: the audit log and the
  comment say "not planned" where GitHub's field says `not_planned`, and that is the only difference.
- **"stale", "won't fix", "cleanup" and the like are not reasons here.** Each is "not planned" with the why left out.
  The why goes in the note, which is required.
- **A duplicate names the other issue,** and that issue must be open, in the same repository, and not the issue being
  closed. A duplicate of nothing is a way to close without a reason.
- **GitHub records one reason for a reopen, "reopened".** The three here say why, and the why is in the comment and
  the audit log only. GitHub's own field cannot tell them apart.
- **"not fixed" is only for an issue closed as completed.** An issue closed as not planned was never said to be fixed.
- **One request changes one issue.** A list is refused: closing many issues is a decision for a person, not a loop.

## What the tool cannot know

That the reason is true. It checks that one was given, from the list, with what it needs. A person reads the preview.

## A change with no reason, refused

Step %d of the run. Nothing was asked of GitHub.

```
%s
```

## A reason that is not on the list, refused

Step %d of the run.

```
%s
```

## A duplicate that names no other issue, refused

Step %d of the run.

```
%s
```

## What the real run exercised

One issue, closed as "not planned" and reopened as "closed in error". "completed", "duplicate", "not fixed" and "new
information" were exercised against a made-up GitHub only: see `made-up-run.txt` in the attempt's logs, and the tests.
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


def read_audit(text):
    """The entries of an audit log and what is wrong with it, by this script's own reading. It shares no code with the tool."""
    entries, wrong, last = [], [], "none"
    parts = text.split("\n## Entry ")
    for number, part in enumerate(parts[1:], 1):
        rows = ("## Entry " + part).rstrip("\n").split("\n")
        named = [row[2:].split(": ", 1) for row in rows[2:-1]]
        if rows[0] != "## Entry %d" % number or rows[1] != "" or [pair[0] for pair in named] != list(FIELDS) or any(len(pair) != 2 or not row.startswith("- ") for pair, row in zip(named, rows[2:-1])):
            wrong.append("entry %d is not laid out as an entry is" % number)
            break
        entry = dict(named)
        sums = rows[-1].replace("- entry checksum: ", "", 1)
        if hashlib.sha256(("\n".join(rows[:-1]) + "\n").encode("utf-8")).hexdigest() != sums:
            wrong.append("entry %d does not have the checksum of its own lines" % number)
        if entry["previous entry"] != last:
            wrong.append("entry %d does not name the checksum of the entry before it" % number)
        last = sums
        entries.append(entry)
    return entries, wrong


def main():
    args = sys.argv[1:]
    if ("--from" in args) != ("--to" in args) or len(args) not in (0, 4):
        print("STOPPED: give no argument, for the real run, or both --from DIR and --to DIR, for a rehearsal. Nothing was written.")
        return 1
    source = args[args.index("--from") + 1] if "--from" in args else os.path.join(ATTEMPT, "logs")
    target = args[args.index("--to") + 1] if "--to" in args else os.path.join(ATTEMPT, "logs")
    real = "--from" not in args
    context = os.path.join(PARTICIPANT, "context", "github")
    rules_path = os.path.join(context, "state", "rules.md") if real else os.path.join(target, "rules.md")
    audit_path = os.path.join(context, "state", "audit-log.md") if real else os.path.join(source, "audit-log.md")
    results = os.path.join(context, "results") if real else source
    both_path = os.path.join(context, "results", "close-reopen.md") if real else os.path.join(target, "close-reopen.md")
    logs = {}
    for number, name in enumerate(STEPS, 1):
        path = os.path.join(source, "live-%02d-%s.txt" % (number, name))
        if not os.path.exists(path):
            print("STOPPED: the saved output of step %d (%s) is not there. The real run has not been made, or did not finish. Nothing was written." % (number, name))
            return 1
        with open(path, encoding="utf-8") as f:
            logs[name] = f.read()
    read = {}
    for key, path in (("summary", os.path.join(source, "live-run-summary.txt")), ("closed", os.path.join(results, "close-reopen-1-closed.md")), ("reopened", os.path.join(results, "close-reopen-2-reopened.md")), ("audit", audit_path)):
        try:
            with open(path, encoding="utf-8") as f:
                read[key] = f.read()
        except OSError:
            print("STOPPED: %s is not there. The real run has not been made, or did not finish. Nothing was written." % os.path.basename(path))
            return 1
    summary, audit = read["summary"], read["audit"]
    rules = subprocess.run([sys.executable, "-B", TOOL, "rules"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if rules.returncode != 0 or not rules.stdout.startswith("THE REASONS this workflow accepts"):
        print("STOPPED: the tool did not print its list of reasons. Nothing was written.")
        return 1
    which = "the real run against the sandbox repository" if real else "A REHEARSAL AGAINST THE MADE-UP GITHUB, not the real run"

    def at(name):
        return STEPS.index(name) + 1

    def typed_block(name):
        found = re.search(r"(?m)^The person at the terminal was shown the preview of step %d .*\n\nStep %d\. .*\n  \$ .*\n  at .*\n(?:  .*\n)*?  As expected: .*$" % (at(name) - 1 if name == "confirm-reopen" else at("preview-close"), at("refused-missing") if name == "confirm-close" else at(name)), summary)
        return found.group(0).split("\n") if found else None

    def step_block(name):
        found = re.search(r"(?m)^Step %d\. .*\n  \$ .*\n  at .*\n(?:  .*\n)*?  As expected: .*$" % at(name), summary)
        return found.group(0).split("\n") if found else ["(THE SUMMARY DOES NOT HOLD THESE LINES)"]

    def part(title, name):
        return [BAR, "%s  (step %d of the run: logs/live-%02d-%s.txt)" % (title, at(name), at(name), name), BAR, logs[name].rstrip("\n"), ""]

    def head(title, about):
        return ["%s" % title, "github-close-reopen, attempt github-attempt-013. Put together by scripts/assemble_records.py from the saved output of %s." % which,
                "The repository's owner, the account and the issue's title are not in it: they were shown on screen to the person running it.", about, ""]

    typed_close, typed_reopen = typed_block("confirm-close"), typed_block("confirm-reopen")
    none = ["(THE SUMMARY DOES NOT HOLD THESE LINES)"]
    files = {
        "no-reason-run.txt": head("A change of state with no reason, refused", "Each of these was a preview, which cannot write. Each was refused before GitHub was asked anything.")
        + part("NO REASON", "refused-no-reason") + part("A REASON THAT IS NOT ON THE LIST", "refused-bad-reason") + part("A DUPLICATE THAT NAMES NO OTHER ISSUE", "refused-duplicate-no-number")
        + part("A LIST OF ISSUES IN ONE REQUEST", "refused-bulk"),
        "preview.txt": head("The two previews that were confirmed", "The workflow stops at each. Nothing is written until a person confirms the preview by its fingerprint.")
        + part("THE PREVIEW OF THE CLOSE", "preview-close") + part("THE PREVIEW OF THE REOPEN", "preview-reopen"),
        "confirmation.txt": head("The two approved runs, and four refusals with nothing written",
                                 "The four refusals were made against the preview of the close, with the command that can write, after its fingerprint was typed and before it was used.")
        + [BAR, "THE CONFIRMATION OF THE CLOSE, as the run's own script recorded it (logs/live-run-summary.txt). The fingerprint was typed at the terminal.",
           "The script then ran the four refusals and the second preview, and then the command below, with the fingerprint that was typed.", BAR] + (typed_close or none)[:1] + [""] + step_block("confirm-close") + [""]
        + part("THE APPROVED CLOSE: the confirmation is tied to the preview's fingerprint, and the writes are made by the same run of the command", "confirm-close")
        + [BAR, "THE CONFIRMATION OF THE REOPEN, as the run's own script recorded it. The same script then ran the command below.", BAR] + (typed_reopen or none) + [""]
        + part("THE APPROVED REOPEN", "confirm-reopen")
        + part("REFUSAL 1 OF 4: A MISSING CONFIRMATION", "refused-missing") + part("REFUSAL 2 OF 4: A CHANGE THAT DIFFERS FROM THE PREVIEW (a copy of the request with another reason)", "refused-differs")
        + part("REFUSAL 3 OF 4: A PREVIEW OLDER THAN THE STATED LIMIT OF 15 MINUTES (the test clock was put 16 minutes on)", "refused-expired")
        + part("REFUSAL 4 OF 4: A REPOSITORY THAT IS NOT ON THE SANDBOX ALLOWLIST (the same confirmation, with an allowlist that lists no repository)", "refused-allowlist-confirm")
        + part("AFTER THE FOUR REFUSALS, the repository's snapshot is the one the first preview saw", "unchanged-preview")
        + part("ALSO: a preview with an allowlist that lists no repository is refused before GitHub is asked anything", "refused-allowlist"),
        "rerun.txt": head("The approved close run a second time", "First the same fingerprint is confirmed again. Then the same request is previewed again. Then an older preview of it is confirmed.")
        + part("CONFIRMED AGAIN WITH THE SAME FINGERPRINT", "rerun-confirm") + part("THE SAME REQUEST PREVIEWED AGAIN", "rerun-preview")
        + part("A PREVIEW MADE BEFORE THE CLOSE, CONFIRMED AFTER IT", "stale-confirm") + part("THE AUDIT LOG AT THE END OF THE RUN: two entries, and the reruns added none", "audit-check"),
    }
    rules_doc = RULES_DOC % (which, rules.stdout.strip("\n"), at("refused-no-reason"), logs["refused-no-reason"].strip("\n"), at("refused-bad-reason"), logs["refused-bad-reason"].strip("\n"),
                             at("refused-duplicate-no-number"), logs["refused-duplicate-no-number"].strip("\n"))
    if not real:
        rules_doc = rules_doc.replace("## What the real run exercised", "## What the rehearsal exercised")
    both = ("# Result records: one issue closed, then reopened\n\nPut together by `scripts/assemble_records.py` of the attempt `github-attempt-013` from the two records the tool saved, "
            "`close-reopen-1-closed.md` and\n`close-reopen-2-reopened.md`, beside this file. Each is given whole and unchanged. They are of %s.\n\n"
            "\"Confirmed by\" is the fixed words \"the participant\": the records hold no person's name.\n\n## 1. The close\n\n%s\n## 2. The reopen\n\n%s") % (
                which, read["closed"].split("\n", 2)[2].rstrip("\n") + "\n", read["reopened"].split("\n", 2)[2].rstrip("\n") + "\n")

    c = Check()
    c.say("What assemble_records.py checked, reading the saved files of %s" % which)
    c.say("github-close-reopen, attempt github-attempt-013. Nothing here reads GitHub.")
    c.say("")
    steps = re.findall(r"^Step ([0-9]+)\. .*\n  \$ .*\n  at .* Exit status: ([0-9]+)\. Expected: ([0-9]+), .*\n(?:  The .*\n)*?  As expected: (yes|NO)$", summary, re.M)
    c.check(len(steps) == len(STEPS) and [int(row[0]) for row in steps] == list(range(1, len(STEPS) + 1)) and all(ok == "yes" for _, a, b, ok in steps)
            and [int(a) for _, a, b, ok in steps] == EXPECTED and [int(b) for _, a, b, ok in steps] == EXPECTED
            and summary.rstrip().split("\n")[-1].startswith("DONE. The issue was closed once and reopened once."),
            "[summary] [typed] the run's own record has %d steps, each ended with the exit status this script expects of it (%s), and its last line begins DONE" % (len(STEPS), "".join(str(n) for n in EXPECTED)))
    commands = re.findall(r"(?m)^  \$ python3 skills/github-close-reopen/state\.py (preview|confirm|audit) (.*)$", summary)
    flag = "--source live " if real else "--source fake "
    c.check(len(commands) == len(STEPS) and all(flag in rest and rest.count("--source") == 1 for kind, rest in commands if kind != "audit")
            and summary.startswith("The steps of the real run, in order\n" if real else "A rehearsal against the made-up GitHub\n"),
            "[summary] the record is headed as %s, and each of its %d commands that reads or writes GitHub was run with %s" % ("the real run" if real else "a rehearsal", len(STEPS) - 1, flag.strip()))
    waits = [int(n) for n in re.findall(r"Typed, ([0-9]+) seconds after it was shown: the fingerprint of that preview", summary)]
    c.check(len(waits) == 2 and all(n <= 600 for n in waits), "[summary] each of the two fingerprints was typed within the ten minutes allowed: after %s seconds" % " and ".join(str(n) for n in waits))
    c.check("is it open, with the two new comments? Answered: yes" in summary and ("(answered by the rehearsal" in summary) != real,
            "[summary] the person at the terminal was asked what the issue shows in their browser, and answered yes" + ("" if real else " (IN THIS REHEARSAL NO PERSON ANSWERED)"))
    tool_sha = re.findall(r"(?m)^The tool that was run: skills/github-close-reopen/state\.py, sha256 ([0-9a-f]{64})\.$", summary)
    with open(TOOL, "rb") as f:
        now_sha = hashlib.sha256(f.read()).hexdigest()
    c.check(tool_sha == [now_sha], "[summary] [file] the tool that was run is the tool that is in the skill folder now: sha256 %s" % (tool_sha[0][:16] + "..." if tool_sha else "?"))

    entries, wrong = read_audit(audit)
    pairs = (("close", "preview-close", "confirm-close", read["closed"], typed_close, "closed", "not_planned", "not planned"),
             ("reopen", "preview-reopen", "confirm-reopen", read["reopened"], typed_reopen, "open", "reopened", "closed in error"))
    codes = {}
    given = re.findall(r"(?m)^The person at the terminal gave the issue's number: ([0-9]+)", summary)
    number_given = given[0] if len(given) == 1 else "0"
    for number, (action, preview, confirm, result, typed, state, github_reason, reason) in enumerate(pairs, 1):
        code = re.findall(r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$", logs[preview])
        codes[action] = code[0] if len(code) == 1 else "?"
        entry = entries[number - 1] if len(entries) >= number else {}
        c.say("")
        c.say("THE %s" % action.upper())
        c.check(len(code) == 1 and logs[confirm].startswith("CONFIRMATION for preview %s, given by: the participant" % code[0]) and "- Preview: fingerprint %s, made " % code[0] in result
                and typed is not None and "the fingerprint of that preview, %s" % code[0] in typed[0] and "--fingerprint %s " % code[0] in "\n".join(step_block(confirm)) and entry.get("preview fingerprint") == code[0],
                "[logs] [result] [summary] [audit] THE CONFIRMATION IS TIED TO THE PREVIEW: the fingerprint the preview issued (%s) is the one that was typed, the one the approved run names, "
                "the one the result record names and the one in the audit log" % codes[action])
        text = logs[preview]
        c.check(text.startswith("PREVIEW. Nothing has been written.") and re.search(r"(?m)^Repository:   \[owner\]/%s \(its id at GitHub is shown on screen and not saved; (?:private|public|internal)\)\. On the sandbox allowlist: yes\.$" % NAME, text) is not None
                and "\n       | %s %s\n" % (SAYS[action], NOTES[action]) in text and "\n  The note, from the request: %s\n" % json.dumps(NOTES[action]) in text
                and "\nTHE CHANGE, exactly." in text and re.search(r"(?m)^  NOW     state: \S+ +reason at GitHub: .+\n  ASKED   state: %s +reason at GitHub: \"%s\"$" % (state, github_reason), text) is not None
                and "  1. A NEW COMMENT on the issue" in text and "  2. THE ISSUE'S STATE: %s, with the reason \"%s\"." % (state, github_reason) in text
                and re.search(r"(?m)^Requests sent to GitHub: [0-9]+\. Every one was a GET", text) is not None,
                "[logs] [typed] the preview names the repository and says it is on the allowlist, shows the state now and the state asked, the comment word for word as this script expects it, and the order of the two writes, and sent only GETs")
        rights = re.findall(r"(?m)^Permission check, asked of GitHub: this account's rights in the repository: ([a-z, ]+)\. It opened this issue: (yes|no)\.", text)
        c.check(len(rights) == 1 and (rights[0][1] == "yes" or any(word in rights[0][0].split(", ") for word in ("admin", "maintain", "push", "triage"))) and "\nDuplicate check, made against the issue as GitHub returned it for this preview:" in text
                and "  Is the issue already in the state asked for: no." in text and "  Is the comment of this request already on it: no." in text and "\nWhere GitHub cannot check: " in text,
                "[logs] the preview records the permission check, with rights that allow the change (%s; opened by this account: %s), and the duplicate check, and says where GitHub cannot check" % (rights[0] if len(rights) == 1 else ("?", "?")))
        text = logs[confirm]
        back = re.findall(r"(?m)^  the issue's state is (\S+), and (\S+) was asked: yes\n  the reason GitHub gives is (\S+), and (\S+) was asked: yes$", text)
        writes = re.findall(r"(?m)^\s*(POST|PATCH|PUT|DELETE) (\S+)\s*$", text)
        lines_back = 6 if action == "close" else 5
        back_part = text.split("Read back from GitHub after the writes:\n")[1].split("\n\n")[0].split("\n") if "Read back from GitHub after the writes:\n" in text else []
        age = re.findall(r"(?m)^  the preview is ([0-9]+) minutes old, and the limit is 15: ok$", text)
        ends = [row for row in text.rstrip("\n").split("\n") if row.strip() and row != "The output above was searched for the token: not found."][-1]       # a real run adds that line; a rehearsal has no token
        c.check(re.findall(r"(?m)^Write ([12]) of 2 \((?:the comment|the state)\): GitHub answered (20[01])\.$", text) == [("1", "201"), ("2", "200")] and [w[0] for w in writes] == ["POST", "PATCH"]
                and writes[0][1] == "/repos/[owner]/%s/issues/%s/comments" % ((re.findall(r"(?m)^Repository: +\[owner\]/(%s) \(its id" % NAME, text) + ["?"])[0], number_given) and writes[0][1] == writes[1][1] + "/comments" and ": NO" not in text
                and len(back_part) == lines_back and all(row.startswith("  ") and row.endswith(": yes") for row in back_part) and "found" not in "\n".join(back_part),
                "[logs] the approved run sent two writes and no more: the comment (answered 201), then the state (answered 200), both to issue %s of the repository; and each of its %d read-back lines says yes" % (number_given, lines_back))
        c.check(len(age) == 1 and int(age[0]) <= 15 and len(re.findall(r"(?m)^Confirmed at %s\. The writes below are made by this same run of the command\.$" % STAMP, text)) == 1
                and ends.startswith("ALL DONE: the issue is %s, with the reason \"%s\"" % (state, github_reason)) and "A PERSON NEEDS TO LOOK" not in text and "REFUSED" not in text,
                "[logs] the approved run says the preview was %s minutes old, says the writes were made by that same run of the command, and its last line begins ALL DONE" % (age[0] if age else "?"))
        c.check(back == [(state, state, '"%s"' % github_reason, '"%s"' % github_reason)] and entry.get("state read back") == state and entry.get("reason read back") == '"%s"' % github_reason
                and "- The read-back value: state %s, with the reason \"%s\"" % (state, github_reason) in result,
                "[logs] [audit] [result] THE STATE READ BACK MATCHES THE STATE ASKED: read back %s with the reason \"%s\", in the run's output, the audit log and the result record" % (state, github_reason))
        comment = re.findall(r"comment id ([0-9]+)", text.split("Read back from GitHub after the writes:")[1].split("AUDIT LOG:")[0]) if "AUDIT LOG:" in text else []
        event = re.findall(r"event id ([0-9]+)", text.split("Read back from GitHub after the writes:")[1].split("AUDIT LOG:")[0]) if "AUDIT LOG:" in text else []
        when = re.findall(r"(?m)^- Written at: (%s)$" % STAMP, result)
        at_confirm = re.findall(r"(?m)^Confirmed at (%s)\." % STAMP, text)
        made = re.findall(r"(?m)^Made:    (%s)$" % STAMP, logs[preview])
        was = re.findall(r"(?m)^  NOW     state: (\S+) +reason at GitHub: (.+)$", logs[preview])
        c.check(len(comment) == 1 and len(event) == 1 and len(when) == 1 and entry.get("comment id") == comment[0] and entry.get("event id") == event[0] and entry.get("time") == when[0]
                and "- Identifier of what was created: comment id %s," % comment[0] in result and "- Identifier of what was changed: GitHub's event id %s," % event[0] in result
                and "\n- Status: written\n" in result and len(at_confirm) == 1 and len(made) == 1 and len(was) == 1 and "\n- Confirmed by: the participant, at %s\n" % at_confirm[0] in result
                and made[0] <= at_confirm[0] <= when[0] and "\n- Preview: fingerprint %s, made %s\n" % (codes[action], made[0]) in result
                and "\n- Action: %s. Reason: %s\n" % (action, json.dumps(reason)) in result and "\n- Note: %s\n" % json.dumps(NOTES[action]) in result and "\n- Audit log: entry %d\n" % number in result
                and "\n- State before: %s, with the reason %s. State asked: %s, with the reason \"%s\"\n" % (was[0][0], was[0][1], state, github_reason) in result
                and "\n- Read back from GitHub after the writes: as asked: the state, the reason, the comment once and one new event\n" in result
                and re.search(r"(?m)^- Repository: \[owner\]/%s \(its id at GitHub is not saved: .*\)$" % NAME, result) is not None
                and re.search(r"(?m)^- Issue: number %s \(issue id [0-9]+\)$" % number_given, result) is not None,
                "[result] [audit] [logs] THE RESULT RECORD holds the repository, the issue's number, the id of the comment created (%s) and of the change of state (%s), when it was written and who confirmed; "
                "the audit log has the same two ids and the same time. Line by line it agrees with the run: the action, reason and note, the state before, the preview's time, the confirmation's time, the audit entry's number, "
                "and \"read back as asked\"" % (comment[0] if comment else "?", event[0] if event else "?"))
        c.check(entry.get("action") == action and entry.get("reason") == reason and entry.get("outcome") == "written"
                and entry.get("actor") == "[the token's account], read from GitHub with the token (GET /user). The account's name and id are not saved"
                and entry.get("confirmed by") == "the participant" and entry.get("note") == json.dumps(NOTES[action]) and entry.get("duplicate of") == "none" and entry.get("issue") == number_given,
                "[audit] [typed] ENTRY %d OF THE AUDIT LOG: %s, reason \"%s\", the note this script expects, the time, and no duplicate. THE ACTOR AND THE CONFIRMER ARE FIXED WORDS: the entry says the account "
                "was the token's and the confirmer \"the participant\". It does not say who that is, and this check shows only that nothing else was written there" % (number, action, reason))
    c.say("")
    c.say("THE AUDIT LOG AS A WHOLE")
    c.check(len(entries) == 2 and not wrong and entries[0]["time"] <= entries[1]["time"], "[audit] it has two entries and no more, the second not dated before the first. By this script's own arithmetic, each entry's checksum is that of its own lines, and the second names the first's. "
            "(So the reruns and the refusals added none.)" + (" WRONG: " + "; ".join(wrong) if wrong else ""))
    c.check("\nEntries: 2.\n" in logs["audit-check"] and "\nRESULT: each entry is as it was written" in logs["audit-check"] and "PROBLEM" not in logs["audit-check"], "[logs] the tool's own check of the audit log, the run's last step, says the same")
    c.say("")
    c.say("THE REFUSALS")
    listed = {name: re.findall(r"(?m)^Requests sent to GitHub: ([0-9]+)\. ", text) for name, text in logs.items() if name != "audit-check"}
    wrote = {name: re.findall(r"(?im)^\s*(POST|PATCH|PUT|DELETE)\b", text) + re.findall(r"(?m)^Requests sent to GitHub: .*\b(POST|PATCH|PUT|DELETE)\b", text) for name, text in logs.items()}
    rows = {name: re.findall(r"(?m)^  (GET|POST|PATCH|PUT|DELETE) \S+$", text.split("Requests sent to GitHub: ")[-1]) for name, text in logs.items() if name != "audit-check"}
    c.check(all(len(found) == 1 for found in listed.values()) and all(not found for name, found in wrote.items() if name not in ("confirm-close", "confirm-reopen"))
            and all(len(rows[name]) == int(listed[name][0]) for name in listed if len(listed[name]) == 1)
            and all(re.search(r"(?m)^Requests sent to GitHub: (?:0\. Nothing was asked of GitHub\.|[0-9]+\. Every one was a GET, which reads and cannot change anything\.)$", logs[name]) for name in listed if name not in ("confirm-close", "confirm-reopen")),
            "[logs] each of the %d steps that could ask GitHub anything prints the list of the requests it sent, refusals included; the list is as long as the number it gives; and only the two approved runs "
            "name a POST or a PATCH anywhere in their output" % len(listed))
    said = {name: [row for row in text.split("\n") if row.startswith(("REFUSED: ", "ALL DONE", "A PERSON NEEDS", "PREVIEW.", "NOTHING TO CHANGE", "ALREADY WRITTEN", "STOPPED"))] for name, text in logs.items()}
    for name, words in (("refused-no-reason", "REFUSED: NO REASON IS GIVEN."), ("refused-bad-reason", "REFUSED: THE REASON \"stale\" IS NOT ONE OF THE REASONS TO CLOSE AN ISSUE."),
                        ("refused-duplicate-no-number", "REFUSED: A CLOSE AS A DUPLICATE NAMES THE OTHER ISSUE"), ("refused-bulk", "REFUSED: ONE REQUEST CHANGES ONE ISSUE"), ("refused-allowlist", "is not on the sandbox allowlist")):
        c.check(len(said[name]) == 1 and said[name][0].startswith("REFUSED: ") and words in said[name][0] and "\nNothing has been written.\n" in logs[name] and listed[name] == ["0"] and "Fingerprint of this preview" not in logs[name],
                "[logs] %s, a preview: refused with the words \"%s\", before GitHub was asked anything (0 requests), and no fingerprint was issued" % (name, words[:60]))
    for name, words in (("refused-missing", "REFUSED: no confirmation was given"), ("refused-differs", "REFUSED: the change is not the one that was previewed: the request is not the file the preview showed"),
                        ("refused-expired", "REFUSED: this preview is too old. It was made "), ("refused-allowlist-confirm", "is not on the sandbox allowlist (")):
        old = re.findall(r"^REFUSED: this preview is too old\. It was made ([0-9]+) minutes ago and the limit is 15\. ", (said[name] or [""])[0])
        c.check(len(said[name]) == 1 and said[name][0].startswith("REFUSED: ") and words in said[name][0] and "\nNothing has been written.\n" in logs[name] and len(listed[name]) == 1 and not wrote[name] and "Confirmed at" not in logs[name]
                and (name != "refused-expired" or (len(old) == 1 and 16 <= int(old[0]) <= 26 and logs[name].startswith("TEST CLOCK: pretending it is 16 minutes later than it is.\n")))
                and ("--fingerprint %s " % codes["close"] in "\n".join(step_block(name))) != (name == "refused-missing"),
                "[logs] [summary] %s, a confirmation%s: refused with the words \"%s\"; it lists %s requests, none a write; and it never reached the line \"Confirmed at\", after which writes are sent" % (
                    name, "" if name == "refused-missing" else " naming the close's fingerprint", words[:60], (listed[name] or ["?"])[0]))
    snaps = [re.findall(r"Snapshot of the repository, as GitHub returned it, (?:before|after) the preview: +([0-9a-f]{16})", logs[name]) for name in ("preview-close", "unchanged-preview", "rerun-preview", "preview-reopen")]
    c.say("  note In each preview the tool prints the snapshot of the repository before and after. They are always equal: the tool refuses to show a preview in which they differ.")
    c.say("       What can be checked is the next line: two previews, made at different times, with four refused confirmations between them.")
    c.check(all(len(pair) == 2 for pair in snaps) and snaps[0] == snaps[1], "[logs] THE REPOSITORY UNCHANGED BY THE FOUR REFUSALS: the snapshot in the preview made after them is the first preview's: %s" % (snaps[0][0] if snaps[0] else "?"))
    c.check(all(len(pair) == 2 for pair in snaps) and snaps[2] != snaps[0] and snaps[3] == snaps[2],
            "[logs] after the close the snapshot is another one, and it is the same in the preview of the reopen: the rerun and the stale confirmation between them changed nothing")
    c.say("")
    c.say("THE SECOND RUN")
    rerun = logs["rerun-confirm"]
    c.check(rerun.startswith("ALREADY WRITTEN. Nothing is sent by this run.") and "The preview %s was confirmed" % codes["close"] in rerun and listed["rerun-confirm"] == ["1"] and "Still so: yes" in rerun
            and "\nNOTHING WAS SENT: no duplicate, repeated or conflicting change was made." in rerun,
            "[logs] the same fingerprint confirmed again sends one request, a GET, and says the issue still has the state that was written")
    again = logs["rerun-preview"]
    counts = [re.findall(r"(?m)^  The issue's comments: ([0-9]+)\. Times it has been closed or reopened before, by GitHub's history: ([0-9]+)\.$", logs[name]) for name in ("preview-close", "rerun-preview", "preview-reopen")]
    before = (int(counts[0][0][0]), int(counts[0][0][1])) if len(counts[0]) == 1 else (-9, -9)
    one_more = [(str(before[0] + 1), str(before[1] + 1))]
    c.check(again.startswith("NOTHING TO CHANGE. Nothing has been written.") and "Fingerprint of this preview" not in again and "  Is the issue already in the state asked for: YES." in again and "  Is the comment of this request already on it: YES, comment id " in again
            and counts[1] == one_more, "[logs] the same request previewed again says NOTHING TO CHANGE, issues no fingerprint, and counts %d comments on the issue where the first preview counted %d: the close's, once" % (before[0] + 1, before[0]))
    second = re.findall(r"(?m)^Fingerprint of this preview: ([0-9a-f]{12})$", logs["unchanged-preview"])
    c.check(len(second) == 1 and second[0] != codes["close"] and "--fingerprint %s " % second[0] in "\n".join(step_block("stale-confirm")) and "THE ISSUE'S STATE HAS CHANGED AT GITHUB SINCE THE PREVIEW" in logs["stale-confirm"]
            and "NOTHING WAS SENT" in logs["stale-confirm"] and not wrote["stale-confirm"],
            "[logs] [summary] a preview made before the close and never used (%s), confirmed after it, is refused: the issue's state has changed since, and nothing is sent" % (second[0] if second else "?"))
    c.check(counts[2] == one_more,
            "[logs] the preview of the reopen, made after all of that, counts one comment and one change of state more than the first preview did (%d and %d, then %s): so the reruns made no second comment and no second change"
            % (before[0], before[1], " and ".join(one_more[0])))
    c.say("")
    c.say("ONE REPOSITORY, ONE ISSUE, AND NO NAMES")
    ids = {}
    for label, pattern in (("issue", r"[Ii]ssue: +number ([0-9]+) \(issue id [0-9]+\)"), ("issue id", r"issue id ([0-9]+)"), ("name", r"Repository: +\[owner\]/(%s) \(its id" % NAME)):
        ids[label] = [sorted(set(re.findall(pattern, text))) for text in (logs["preview-close"], logs["confirm-close"], read["closed"], logs["preview-reopen"], logs["confirm-reopen"], read["reopened"])]
    c.check(all(len(found) == 1 for row in ids.values() for found in row) and all(len(set(tuple(found) for found in row)) == 1 for row in ids.values()) and ids["issue"][0] == given
            and all(entry.get("issue") == (given or ["?"])[0] and entry.get("repository") == "[owner]/" + ids["name"][0][0] for entry in entries),
            "[logs] [result] [audit] [summary] the two previews, the two approved runs, the two result records and the audit log name one repository and one issue, and it is the issue whose number was typed: %s" % (given[0] if given else "?"))
    allow = os.path.join(REPO, "local-data", "github-add-comment", "allowlist.json") if real else os.path.join(PARTICIPANT, "skills", "github-close-reopen", "fixtures", "fake-allowlist.json")
    try:
        with open(allow, encoding="utf-8") as f:
            allowed = json.load(f)["sandbox_repositories"]
        owner, name = allowed[0].split("/")
    except (OSError, ValueError, KeyError, IndexError, AttributeError):
        allowed, owner, name = [], None, None
    others = []      # every other .txt and .md file of the three folders: searched for the owner's name, and for nothing else. They are not this run's, and the made-up record names a made-up owner
    for folder in sorted(set([source, os.path.dirname(audit_path), results])):
        for found in sorted(os.listdir(folder)):
            if os.path.isfile(os.path.join(folder, found)) and found.endswith((".txt", ".md")):
                with open(os.path.join(folder, found), encoding="utf-8", errors="replace") as f:
                    others.append(f.read())
    every = "\n".join(list(logs.values()) + [summary, read["closed"], read["reopened"], audit, rules_doc, both] + ["\n".join(rows) for rows in files.values()])
    wider = every + "\n" + "\n".join(others)
    c.check(len(allowed) == 1 and owner is not None and ids["name"][0] in ([name], ["[a name that holds the owner's name]"] if owner.lower() in name.lower() else [name]), "[file] [logs] the sandbox allowlist the run used lists one repository, and its name, without the owner, is the one in the records. (The allowlist is in a folder Git ignores.)")
    c.check(owner is not None and (re.search(r"(?i)(?<![A-Za-z0-9])%s(?![A-Za-z0-9])" % re.escape(owner), wider) is None or not real) and "/repos/" in every and all(found == "[owner]" for found in re.findall(r"/repos/([^/\s]+)/", every)),
            "[file] [logs] THE OWNER'S NAME, AS A WORD, IS IN NO SAVED FILE: this script read it from the allowlist, without printing it, and searched every .txt and .md file in the logs folder, the audit log's folder and the "
            "results folder, and every file it writes. In the files of this run, every address of a request gives it as [owner]"
            + ("" if real else " (IN THIS REHEARSAL the made-up owner's name is not searched for: the fixtures are named after it)"))
    titles = re.findall(r"(?m)^              \| (.*)$", logs["preview-close"] + logs["preview-reopen"] + logs["rerun-preview"] + logs["unchanged-preview"])
    c.check(not re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[a-z]{2,}|github\.com/|\"login\"|/Users/|/home/|/private/|/var/folders|/Volumes/|~/|[A-Za-z]:\\\\|repository id [0-9]|sha256 [0-9a-f]{8}|close-reopen request [0-9a-f]", every.replace(now_sha, "(the tool's own)").replace(now_sha[:16], "(the tool's own)"))
            and "\n- Account: [the token's account], read from GitHub with the token\n" in read["closed"]
            and len(titles) == 4 and all(re.fullmatch(r"\[other people's text, shown on screen and not saved: [0-9]+ characters\]", row) for row in titles),
            "[logs] no saved file of this run holds an email address, a web address at GitHub, a path that starts in a home, temporary or mounted folder, the repository's id, a checksum other than the tool's own, or the "
            "comment's mark. The line for the issue's title holds a length and nothing else. THE ACCOUNT'S NAME IS NOT SEARCHED FOR: this script does not know it. The tool is given it by GitHub and has no line that saves it")
    c.say("")
    c.say("WHAT THIS DOES NOT SHOW. That GitHub holds what the tool says: the tool's read-back is the tool's own words, and the person's yes is the person's. That no")
    c.say("other request was sent than those the tool lists: the list is the tool's own. The made-up GitHub, in made-up-run.txt, is where the requests are counted from outside.")
    c.say("That an entry was not removed from the end of the audit log, or the whole log written again: a chain of checksums kept in one file cannot show that.")
    c.say("")
    c.say("RESULT: ALL CHECKS PASSED. %d checks." % c.count if not c.failed else "RESULT: %d OF %d CHECKS FAILED: %s" % (len(c.failed), c.count, "; ".join(c.failed)))
    os.makedirs(target, exist_ok=True)
    for name, rows in files.items():
        with open(os.path.join(target, name), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(rows).rstrip("\n") + "\n")
    for path, text in ((rules_path, rules_doc), (both_path, both)):
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    with open(os.path.join(target, "records-check.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(c.lines) + "\n")
    print("\n".join(c.lines))
    return 0 if not c.failed else 1


if __name__ == "__main__":
    sys.exit(main())
