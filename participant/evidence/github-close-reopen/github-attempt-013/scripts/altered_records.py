#!/usr/bin/env python3
"""Can the checks of assemble_records.py fail? This rehearses the run's sequence against the MADE-UP GitHub, then makes
one false change at a time to a copy of the rehearsal's saved files and runs assemble_records.py on the copy. A change
the checks do not notice is a hole in them. One change is an honest one, and must still pass.

An independent reader made such changes and found many that went unnoticed. The checks were tightened, and this is the
list of changes they are now run against. THE LIST IS ONE SOMEBODY CHOSE: "all noticed" means these were noticed.

No real GitHub is contacted. Everything is done in a temporary folder. Writes logs/altered-records.txt.

Run from anywhere:  python3 -B scripts/altered_records.py
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)


def refit(text):
    """An audit log with every checksum worked out again, as someone who knew how could do after changing an entry."""
    parts, last = text.split("\n## Entry "), "none"
    out = parts[0]
    for part in parts[1:]:
        rows = ("## Entry " + part).rstrip("\n").split("\n")[:-1]
        rows = ["- previous entry: " + last if row.startswith("- previous entry: ") else row for row in rows]
        body = "\n".join(rows) + "\n"
        last = hashlib.sha256(body.encode("utf-8")).hexdigest()
        out += "\n" + body + "- entry checksum: %s\n" % last
    return out


def swap(old, new, count=-1):
    return lambda text: text.replace(old, new, count)


def sub(pattern, new):
    return lambda text: re.sub(pattern, new, text)


COMMENT = "       | Closed as not planned. A test for the close-reopen quest: nothing is wrong with this issue.\n"
CHANGES = [    # (what is made false, the file, the change, whether the checks should still pass)
    ("AN HONEST CASE: the person took a minute to read, so the expired preview is 17 minutes old, not 16", "live-09-refused-expired.txt", swap("16 minutes ago", "17 minutes ago"), True),
    ("a refused confirmation says it sent a POST", "live-07-refused-missing.txt", swap("Requests sent to GitHub: 0. Nothing was asked of GitHub.", "Requests sent to GitHub: 1. Kinds: POST."), False),
    ("a refused confirmation lists a POST, indented with a tab", "live-15-stale-confirm.txt", lambda t: t + "\tPOST /repos/[owner]/sandbox/issues/2/comments\n", False),
    ("a preview says it sent 3 requests and lists 12", "live-06-preview-close.txt", swap("Requests sent to GitHub: 12.", "Requests sent to GitHub: 3."), False),
    ("the expired confirmation ended with status 0, and 0 is written as expected", "live-run-summary.txt", sub(r"(Step 9\..*\n.*\n  at .*Exit status: )1(\. Expected: )1", r"\g<1>0\g<2>0"), False),
    ("the approved close ended with status 2, and 2 is written as expected", "live-run-summary.txt", sub(r"(Step 12\..*\n.*\n  at .*Exit status: )0(\. Expected: )0", r"\g<1>2\g<2>2"), False),
    ("both writes of the close went to another issue", "live-12-confirm-close.txt",
     lambda t: t.replace("POST /repos/[owner]/sandbox/issues/2/comments", "POST /repos/[owner]/sandbox/issues/3/comments").replace("PATCH /repos/[owner]/sandbox/issues/2", "PATCH /repos/[owner]/sandbox/issues/3"), False),
    ("both writes of the close went to another repository", "live-12-confirm-close.txt",
     lambda t: t.replace("POST /repos/[owner]/sandbox/", "POST /repos/[owner]/team/").replace("PATCH /repos/[owner]/sandbox/", "PATCH /repos/[owner]/team/"), False),
    ("the result record's status is: written, and NOT READ BACK AS ASKED", "close-reopen-1-closed.md", swap("- Status: written\n", "- Status: written, and NOT READ BACK AS ASKED\n"), False),
    ("the result record says no audit entry was written", "close-reopen-1-closed.md", swap("- Audit log: entry 1", "- Audit log: NO ENTRY WAS WRITTEN"), False),
    ("the result record gives another reason", "close-reopen-1-closed.md", swap('Reason: "not planned"', 'Reason: "completed"'), False),
    ("the result record says the issue did not read back as asked", "close-reopen-2-reopened.md", swap("after the writes: as asked: the state, the reason, the comment once and one new event", "after the writes: NOT as asked. See the run's output"), False),
    ("the result record gives another state before", "close-reopen-1-closed.md", swap("- State before: open,", "- State before: closed,"), False),
    ("the result record's preview was made a year earlier", "close-reopen-1-closed.md", sub(r"(- Preview: fingerprint [0-9a-f]{12}, made )2026", r"\g<1>2025"), False),
    ("the result record's confirmation is an hour off", "close-reopen-1-closed.md", sub(r"(- Confirmed by: the participant, at [0-9-]{10} )[0-9]{2}", r"\g<1>99"), False),
    ("the audit log's note is another one, with the checksums made to fit", "audit-log.md", lambda t: refit(t.replace('- note: "A test for', '- note: "Another for')), False),
    ("the audit log names an account, with the checksums made to fit", "audit-log.md", lambda t: refit(t.replace("are not saved\n", "are not saved. It is a-made-up-name, id 9001\n", 1)), False),
    ("the audit log says the close was a duplicate of #7, with the checksums made to fit", "audit-log.md", lambda t: refit(t.replace("- duplicate of: none", "- duplicate of: #7", 1)), False),
    ("the audit log's second entry is dated before its first, with the checksums made to fit", "audit-log.md", lambda t: refit(re.sub(r"(## Entry 2\n\n- time: )2026", r"\g<1>2020", t)), False),
    ("the audit log has a third entry, with the checksums made to fit", "audit-log.md", lambda t: refit(t + "\n## Entry 3\n" + t.split("\n## Entry 2\n")[1]), False),
    ("an audit entry is changed and its checksum is not", "audit-log.md", swap("- reason: not planned", "- reason: completed"), False),
    ("the approved close ends A PERSON NEEDS TO LOOK", "live-12-confirm-close.txt", swap("ALL DONE: the issue", "A PERSON NEEDS TO LOOK: the issue"), False),
    ("the approved reopen does not say the writes were made by the same run", "live-17-confirm-reopen.txt", sub(r"Confirmed at .*\n", ""), False),
    ("the approved close says the preview was 99 minutes old", "live-12-confirm-close.txt", swap("the preview is 0 minutes old", "the preview is 99 minutes old"), False),
    ("the approved close found its comment twice", "live-12-confirm-close.txt", sub(r"on the issue once: comment id [0-9]+: yes", "on the issue once: found 2 times: yes"), False),
    ("a read-back line of the approved close says NO", "live-12-confirm-close.txt", swap("and closed was asked: yes", "and closed was asked: NO"), False),
    ("the reason read back is another one", "live-12-confirm-close.txt", swap('the reason GitHub gives is "not_planned"', 'the reason GitHub gives is "completed"'), False),
    ("the preview does not show the comment's text", "live-06-preview-close.txt", swap(COMMENT, ""), False),
    ("the preview says the account has no rights and did not open the issue", "live-06-preview-close.txt", sub(r"rights in the repository: [a-z, ]+\. It opened this issue: yes", "rights in the repository: pull. It opened this issue: no"), False),
    ("the preview is of another fingerprint", "live-06-preview-close.txt", sub(r"Fingerprint of this preview: [0-9a-f]{12}", "Fingerprint of this preview: 0123456789ab"), False),
    ("the allowlist refusal is some other refusal that quotes the same words", "live-10-refused-allowlist-confirm.txt", swap("REFUSED: worked out again", "ALREADY WRITTEN. Not: worked out again"), False),
    ("the expired refusal was made without the test clock", "live-09-refused-expired.txt", swap("TEST CLOCK: pretending it is 16 minutes later than it is.\n", ""), False),
    ("the tool's own check of the audit log reports a problem", "live-18-audit-check.txt", lambda t: t + "  PROBLEM: entry 1 has been changed\n", False),
    ("a fingerprint was typed 5000 seconds after the preview was shown", "live-run-summary.txt", swap("Typed, 0 seconds", "Typed, 5000 seconds", 1), False),
    ("the snapshot after the four refusals is another one", "live-11-unchanged-preview.txt", sub(r"(before the preview: +)[0-9a-f]{16}", r"\g<1>0123456789abcdef"), False),
    ("the rerun's preview counts a second comment", "live-14-rerun-preview.txt", swap("The issue's comments: 1.", "The issue's comments: 2."), False),
    ("the rerun says the issue no longer has the state", "live-13-rerun-confirm.txt", swap("Still so: yes", "Still so: NO"), False),
    ("the person answered no", "live-run-summary.txt", swap("with the two new comments? Answered: yes", "with the two new comments? Answered: no"), False),
    ("a saved log holds a path in a temporary folder", "live-13-rerun-confirm.txt", lambda t: t + "/private/var/folders/xx/T/file\n", False),
    ("a saved log holds an email address", "live-01-refused-no-reason.txt", lambda t: t + "Ask someone@example.com\n", False),
    ("a saved log holds the repository's id", "live-06-preview-close.txt", swap("(its id at GitHub is shown on screen and not saved; private)", "(repository id 600001, private)"), False),
    ("a saved preview holds the issue's title", "live-06-preview-close.txt", sub(r"\| \[other people's text, shown on screen and not saved: [0-9]+ characters\]", "| Made-up issue 2"), False),
    ("one command of a rehearsal was run with --source live", "live-run-summary.txt", swap("--source fake", "--source live", 1), False),
    ("the record is headed as the real run, and its commands were run against the made-up GitHub", "live-run-summary.txt", swap("A rehearsal against the made-up GitHub", "The steps of the real run, in order", 1), False),
    ("the tool that was run is not the tool in the skill folder", "live-run-summary.txt", sub(r"(state\.py, sha256 )[0-9a-f]{8}", r"\g<1>00000000"), False),
    ("the issue's number typed is another one", "live-run-summary.txt", swap("gave the issue's number: 2", "gave the issue's number: 3"), False),
]


def main():
    temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-cr-altered-"))
    lines = ["Can the checks of assemble_records.py fail? One false change at a time, to a copy of a rehearsal's saved files",
             "github-close-reopen, attempt github-attempt-013. Made by scripts/altered_records.py. Every file here is of a rehearsal against the made-up GitHub.", ""]
    wrong = []
    try:
        clean = os.path.join(temp, "clean")
        first = subprocess.run([sys.executable, "-B", os.path.join(HERE, "live_run.py"), "--rehearse", "--keep-logs", clean], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        check = subprocess.run([sys.executable, "-B", os.path.join(HERE, "assemble_records.py"), "--from", clean, "--to", os.path.join(temp, "clean-out")], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        last = check.stdout.strip().split("\n")[-1]
        lines += ["FIRST, THE REHEARSAL WITH NOTHING CHANGED: %s" % ("the checks pass  (%s)" % last if first.returncode == 0 and check.returncode == 0 else "THE CHECKS DO NOT PASS"), ""]
        if first.returncode != 0 or check.returncode != 0:
            print("\n".join(lines))
            return 1
        for number, (label, name, change, honest) in enumerate(CHANGES, 1):
            copy = os.path.join(temp, "copy-%02d" % number)
            shutil.copytree(clean, copy)
            with open(os.path.join(copy, name), encoding="utf-8") as f:
                before = f.read()
            after = change(before)
            if after == before:
                outcome = "COULD NOT BE MADE"
            else:
                with open(os.path.join(copy, name), "w", encoding="utf-8", newline="\n") as f:
                    f.write(after)
                done = subprocess.run([sys.executable, "-B", os.path.join(HERE, "assemble_records.py"), "--from", copy, "--to", os.path.join(copy, "out")], capture_output=True, text=True, stdin=subprocess.DEVNULL)
                failed = len(re.findall(r"(?m)^  FAIL ", done.stdout))
                passed = done.returncode == 0 and "RESULT: ALL CHECKS PASSED" in done.stdout
                outcome = ("still passes, as it should" if passed else "FAILS, AND SHOULD NOT") if honest else ("UNNOTICED" if passed else "noticed (%d check%s failed)" % (failed, "" if failed == 1 else "s") if failed else "NOTICED ONLY BY A CRASH")
            if outcome.isupper() or "UNNOTICED" in outcome or "SHOULD NOT" in outcome or "CRASH" in outcome or "COULD NOT" in outcome:
                wrong.append(label)
            lines.append("  %-28s %s  (%s)" % (outcome, label, name))
            shutil.rmtree(copy, ignore_errors=True)
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    false = sum(1 for row in CHANGES if not row[3])
    lines += ["", "FALSE CHANGES MADE: %d. NOTICED: %d. HONEST CASES: %d." % (false, false - len([w for w in wrong]), len(CHANGES) - false) if not wrong else "NOT AS IT SHOULD BE: %s" % "; ".join(wrong),
              "", "This is a list somebody chose. It says these changes are noticed. It does not say the checks are complete.",
              "NOT CHANGED HERE, and not checkable from saved files: whether what the tool printed was true. The checks compare the saved files with each other and with what this attempt expects."]
    with open(os.path.join(ATTEMPT, "logs", "altered-records.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0 if not wrong else 1


if __name__ == "__main__":
    sys.exit(main())
