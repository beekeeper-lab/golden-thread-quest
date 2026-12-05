#!/usr/bin/env python3
"""Can the checks of assemble_records.py fail? This rehearses the run's sequence against the MADE-UP GitHub, then makes
one false change at a time to a copy of the rehearsal's saved files and runs assemble_records.py on the copy. A change
the checks do not notice is a hole in them. One change is an honest one, and must still pass.

Independent readers of two earlier quests made such changes and found many that went unnoticed. The checks here were
written with those in mind, and this is the list of changes they are run against. THE LIST IS ONE SOMEBODY CHOSE: "all noticed" means these were noticed.

No real GitHub is contacted. Everything is done in a temporary folder. Writes logs/altered-records.txt.

Run from anywhere:  python3 -B scripts/altered_records.py
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)


def swap(old, new, count=-1):
    return lambda text: text.replace(old, new, count)


def sub(pattern, new):
    return lambda text: re.sub(pattern, new, text)


STEP1 = "Step 1 of 3 (the issue): GitHub answered 201. It made issue #4 (issue id"
CHANGES = [    # (what is made false, the file, the change, whether the checks should still pass)
    ("AN HONEST CASE: the person took a minute to read, so the expired preview is 17 minutes old, not 16", "live-07-refused-expired.txt", swap("16 minutes ago", "17 minutes ago"), True),
    ("THE RERUN MADE A SECOND ISSUE: it lists the request to make one", "live-13-resume.txt", swap("  POST /repos/[owner]/sandbox/issues/4/labels", "  POST /repos/[owner]/sandbox/issues\n  POST /repos/[owner]/sandbox/issues/4/labels"), False),
    ("THE RERUN MADE A SECOND ISSUE: its read-back counts one more issue", "live-13-resume.txt", swap("that were not there before this run: none. Of those, opened by this account with this title: none. This run made 0: yes", "that were not there before this run: #5. Of those, opened by this account with this title: #5. This run made 1: yes"), False),
    ("THE RERUN MADE A SECOND ISSUE: two issues carry the key", "live-13-resume.txt", swap("carries the key: #4: yes", "carries the key: #4, #5: yes"), False),
    ("the rerun did not find the issue: its preview shows the issue as TO DO", "live-12-resume-preview.txt", sub(r"  1\. THE ISSUE      ALREADY THERE: issue #4 \(issue id [0-9]+\) carries the key", "  1. THE ISSUE      TO DO. A NEW ISSUE would be made"), False),
    ("the rerun's preview did not look for the key in the list of issues", "live-12-resume-preview.txt", swap("  Issues that carry this key: one, #4.", "  Issues that carry this key: none."), False),
    ("the rerun's list of issues is no longer than the first preview's", "live-12-resume-preview.txt", swap("whole list of issues, 4 of them", "whole list of issues, 3 of them"), False),
    ("the rerun sent the labels to another issue", "live-13-resume.txt", swap("POST /repos/[owner]/sandbox/issues/4/labels", "POST /repos/[owner]/sandbox/issues/3/labels"), False),
    ("the rerun did not send the comment", "live-13-resume.txt", swap("  POST /repos/[owner]/sandbox/issues/4/comments\n", ""), False),
    ("the rerun's step 1 says it made the issue", "live-13-resume.txt", swap("Step 1 of 3 (the issue): NOT SENT. Issue #4 already carries the key.", "Step 1 of 3 (the issue): GitHub answered 201. It made issue #5 (issue id 700199)."), False),
    ("a read-back line of the rerun says NO", "live-13-resume.txt", swap("its title and text are what the request asks: yes", "its title and text are what the request asks: NO"), False),
    ("the rerun ends A PERSON NEEDS TO LOOK", "live-13-resume.txt", swap("ALL DONE: issue #4", "A PERSON NEEDS TO LOOK: issue #4"), False),
    ("the interrupted run went on to the labels", "live-10-interrupted.txt", swap("\nSTOPPED ON PURPOSE", "\nStep 2 of 3 (the labels): GitHub answered 200. Sent: \"documentation\", \"enhancement\".\n\nSTOPPED ON PURPOSE"), False),
    ("the interrupted run was not stopped on purpose: it ended A PERSON NEEDS TO LOOK", "live-10-interrupted.txt", sub(r"STOPPED ON PURPOSE after step 1 of 3 \(the issue\), by --stop-after\. THIS IS AN INTERRUPTION MADE FOR THE RECORD, NOT A FAILURE\.", "A PERSON NEEDS TO LOOK: the run stopped."), False),
    ("the interrupted run did not read the new issue back", "live-10-interrupted.txt", sub(r"     Read back: issue #4 carries the key, and its title and text are what was sent\.\n", ""), False),
    ("the interrupted run sent two writes", "live-10-interrupted.txt", swap("  POST /repos/[owner]/sandbox/issues\n", "  POST /repos/[owner]/sandbox/issues\n  POST /repos/[owner]/sandbox/issues/4/labels\n"), False),
    ("the interrupted run was not run with --stop-after", "live-run-summary.txt", swap(" --stop-after issue", ""), False),
    ("the first confirmation names another fingerprint than the one typed", "live-10-interrupted.txt", sub(r"CONFIRMATION for preview [0-9a-f]{12}", "CONFIRMATION for preview 0123456789ab"), False),
    ("the rerun was confirmed with the first run's fingerprint", "live-13-resume.txt", lambda t: t, None),
    ("the preview does not show the comment's text", "live-04-preview.txt", swap("       | A test comment, posted as the third step of the same write.\n", ""), False),
    ("the preview's text has no mark as its last line", "live-04-preview.txt", swap("       | \n       | <!-- gtq-write-key: gtq-idempotent-write-1 -->\n", ""), False),
    ("the preview shows the labels as already there", "live-04-preview.txt", sub(r"  2\. THE LABELS     TO DO: .*", "  2. THE LABELS     ALREADY THERE: \"documentation\", \"enhancement\". Nothing would be sent."), False),
    ("the preview says the account may only read", "live-04-preview.txt", sub(r"rights in the repository: [a-z, ]+\. ", "rights in the repository: pull. "), False),
    ("the preview found an issue with the key already", "live-04-preview.txt", swap("  Issues that carry this key: none.", "  Issues that carry this key: one, #2."), False),
    ("the preview lists a POST", "live-04-preview.txt", lambda t: t.replace("  GET /user\n", "  GET /user\n  POST /repos/[owner]/sandbox/issues\n", 1), False),
    ("the snapshot after the four refusals is another one", "live-09-unchanged-preview.txt", sub(r"(before the preview: +)[0-9a-f]{16}", r"\g<1>0123456789abcdef"), False),
    ("a refused confirmation says it sent a POST", "live-05-refused-missing.txt", swap("Requests sent to GitHub: 0. Nothing was asked of GitHub.", "Requests sent to GitHub: 1. Kinds: POST."), False),
    ("a refused confirmation lists a POST, indented with a tab", "live-08-refused-allowlist-confirm.txt", lambda t: t + "\tPOST /repos/[owner]/sandbox/issues\n", False),
    ("the expired confirmation ended with status 0, and 0 is written as expected", "live-run-summary.txt", sub(r"(Step 7\..*\n.*\n  at .*Exit status: )1(\. Expected: )1", r"\g<1>0\g<2>0"), False),
    ("the interrupted run ended with status 2, and 2 is written as expected", "live-run-summary.txt", sub(r"(Step 10\..*\n.*\n  at .*Exit status: )4(\. Expected: )4", r"\g<1>2\g<2>2"), False),
    ("the expired refusal was made without the test clock", "live-07-refused-expired.txt", swap("TEST CLOCK: pretending it is 16 minutes later than it is.\n", ""), False),
    ("the allowlist refusal is some other refusal that quotes the same words", "live-08-refused-allowlist-confirm.txt", swap("REFUSED: worked out again", "ALREADY WRITTEN. Not: worked out again"), False),
    ("the result record's status is not complete", "idempotent-write.md", swap("- Status: complete\n", "- Status: written, and NOT READ BACK AS ASKED\n"), False),
    ("the result record names another issue", "idempotent-write.md", swap("- Issue: number 4 ", "- Issue: number 5 "), False),
    ("the result record names another comment", "idempotent-write.md", sub(r"- Identifier of the comment: comment id [0-9]+", "- Identifier of the comment: comment id 1"), False),
    ("the result record says this run made the issue", "idempotent-write.md", swap("- Step 1, the issue: already there before this run.", "- Step 1, the issue: made by this run."), False),
    ("the result record names only one confirmation", "idempotent-write.md", sub(r"(in order: )[0-9a-f]{12}, ", r"\g<1>"), False),
    ("the result record's confirmation is an hour off", "idempotent-write.md", sub(r"(- Confirmed by: the participant, at [0-9-]{10} )[0-9]{2}", r"\g<1>99"), False),
    ("the result record names another key", "idempotent-write.md", swap("- Key: gtq-idempotent-write-1,", "- Key: gtq-idempotent-write-2,"), False),
    ("run again, the same fingerprint found a step still to do", "live-14-rerun-confirm.txt", swap("Steps still to do: none.", "Steps still to do: comment."), False),
    ("run again, the preview offered a fingerprint", "live-15-rerun-preview.txt", lambda t: t + "\nFingerprint of this preview: 0123456789ab\n", False),
    ("run again, the list has one issue more", "live-15-rerun-preview.txt", swap("whole list of issues, 4 of them", "whole list of issues, 5 of them"), False),
    ("run again, the comment is to do", "live-15-rerun-preview.txt", sub(r"  3\. THE COMMENT    ALREADY THERE: .*", "  3. THE COMMENT    TO DO. ONE COMMENT would be posted on the issue."), False),
    ("the first fingerprint, confirmed again, was not refused", "live-16-rerun-first.txt", sub(r"REFUSED: the preview [0-9a-f]{12} has been used", "ALL DONE: issue #4 carries the key"), False),
    ("the person answered no", "live-run-summary.txt", swap("with two labels and one comment? Answered: yes", "with two labels and one comment? Answered: no"), False),
    ("a fingerprint was typed 5000 seconds after the preview was shown", "live-run-summary.txt", swap("Typed, 0 seconds", "Typed, 5000 seconds", 1), False),
    ("a saved log holds a path in a temporary folder", "live-14-rerun-confirm.txt", lambda t: t + "/private/var/folders/xx/T/file\n", False),
    ("a saved log holds an email address", "live-01-refused-allowlist.txt", lambda t: t + "Ask someone@example.com\n", False),
    ("a saved log holds the repository's id", "live-04-preview.txt", swap("(its id at GitHub is shown on screen and not saved; private)", "(repository id 600001, private)"), False),
    ("one command of a rehearsal was run with --source live", "live-run-summary.txt", swap("--source fake", "--source live", 1), False),
    ("the record is headed as the real run, and its commands were run against the made-up GitHub", "live-run-summary.txt", swap("A rehearsal against the made-up GitHub", "The steps of the real run, in order", 1), False),
    ("READER 2: a second create in the rerun, listed with three spaces", "live-13-resume.txt", swap("  POST /repos/[owner]/sandbox/issues/4/labels", "   POST /repos/[owner]/sandbox/issues\n  POST /repos/[owner]/sandbox/issues/4/labels"), False),
    ("READER 2: a second create in the rerun, with two spaces after POST", "live-13-resume.txt", swap("  POST /repos/[owner]/sandbox/issues/4/labels", "  POST  /repos/[owner]/sandbox/issues\n  POST /repos/[owner]/sandbox/issues/4/labels"), False),
    ("READER 2: a second create in the rerun, with a note after it", "live-13-resume.txt", swap("  POST /repos/[owner]/sandbox/issues/4/labels", "  POST /repos/[owner]/sandbox/issues (again)\n  POST /repos/[owner]/sandbox/issues/4/labels"), False),
    ("READER 2: a second create in the rerun, written before its list of requests", "live-13-resume.txt", swap("\nRequests sent to GitHub: ", "\n  POST /repos/[owner]/sandbox/issues\n\nRequests sent to GitHub: "), False),
    ("READER 2: the rerun also says it made issue #5", "live-13-resume.txt", swap("Step 1 of 3 (the issue): NOT SENT. Issue #4 already carries the key.", "Step 1 of 3 (the issue): NOT SENT. Issue #4 already carries the key.\nStep 1 of 3 (the issue): GitHub answered 201. It made issue #5 (issue id 700199)."), False),
    ("READER 2: an extra step's log, holding a create, is in the folder", "live-13-resume.txt", lambda t: t, "extra"),
    ("READER 2: a step that should send nothing says mid-line that it sent a POST", "live-14-rerun-confirm.txt", swap("NOTHING WAS SENT:", "It sent a POST all the same. NOTHING WAS SENT:"), False),
    ("READER 2: the rerun's writes come before any of its reads", "live-13-resume.txt",
     lambda t: t.replace("  POST /repos/[owner]/sandbox/issues/4/labels\n", "").replace("  POST /repos/[owner]/sandbox/issues/4/comments\n", "").replace("  GET /user\n", "  POST /repos/[owner]/sandbox/issues/4/labels\n  POST /repos/[owner]/sandbox/issues/4/comments\n  GET /user\n", 1), False),
    ("READER 2: the first run's create comes before it read the list", "live-10-interrupted.txt", lambda t: t.replace("  POST /repos/[owner]/sandbox/issues\n", "").replace("  GET /user\n", "  POST /repos/[owner]/sandbox/issues\n  GET /user\n", 1), False),
    ("READER 2: the rerun says it found no issue with the key before it wrote", "live-13-resume.txt", sub(r"for the key: issue #4 carries it, as the preview showed: ok", "for the key: none carries it, as the preview showed: ok"), False),
    ("READER 2: the rerun did not read the labels back", "live-13-resume.txt", swap("     Read back: the issue has every label asked for.\n", ""), False),
    ("READER 2: the interrupted run was for another key", "live-10-interrupted.txt", swap("gtq-idempotent-write-1", "gtq-other-key-9"), False),
    ("READER 2: the interrupted run says an issue already carried the key", "live-10-interrupted.txt", swap("for the key: none carries it, as the preview showed: ok", "for the key: issue #2 carries it, as the preview showed: ok"), False),
    ("READER 2: the rerun was run with another request file", "live-run-summary.txt", sub(r"(live-13-resume\.txt --source fake --state \$STATE --request )\$REQUESTS/write-request\.json", r"\g<1>$REQUESTS/other-request.json"), False),
    ("READER 2: the rerun was run with another state folder", "live-run-summary.txt", sub(r"(live-13-resume\.txt --source fake --state )\$STATE", r"\g<1>$OTHER"), False),
    ("READER 2: the interrupted run was confirmed by another name", "live-run-summary.txt", sub(r"(live-10-interrupted\.txt .* --confirmed-by )\"the participant\"", r'\g<1>"someone else"'), False),
    ("READER 2: the expired step was run without the test clock", "live-run-summary.txt", swap(" --pretend-minutes-later 16", ""), False),
    ("READER 2: the step that must differ was run with the real request", "live-run-summary.txt", sub(r"(live-06-refused-differs\.txt --source fake --state \$STATE --request )\$MADE/write-request\.json", r"\g<1>$REQUESTS/write-request.json"), False),
    ("READER 2: the rerun is dated before the interrupted run", "live-run-summary.txt", sub(r"(Step 13\..*\n.*\n  at )[0-9]{4}", r"\g<1>2020"), False),
    ("READER 2: the logs of step 1 and step 8 are swapped", "live-01-refused-allowlist.txt", lambda t: t, "swap"),
    ("READER 2: the result record names another request file", "idempotent-write.md", swap("- Request: write-request.json", "- Request: other-request.json"), False),
    ("READER 2: the result record's labels are other labels", "idempotent-write.md", sub(r"the issue has \"documentation\", \"enhancement\"", 'the issue has "bug", "question"'), False),
    ("READER 2: the result record says the read-back was not as asked", "idempotent-write.md", sub(r"- Read back from GitHub after the last step: as asked.*", "- Read back from GitHub after the last step: NOT as asked"), False),
    ("READER 2: the result record has a second Issue line", "idempotent-write.md", swap("- Key: ", "- Issue: number 5 (issue id 700199)\n- Key: "), False),
    ("READER 2: the result record finished a year later", "idempotent-write.md", sub(r"(- Finished at: )2026", r"\g<1>2027"), False),
    ("READER 2: the rerun's own result record says it was not read back", "live-13-resume.txt", swap("  Status: complete", "  Status: written, and NOT READ BACK AS ASKED"), False),
    ("READER 2: the rerun sent other labels than the preview offered", "live-13-resume.txt", sub(r"Sent: \"documentation\", \"enhancement\"\.", 'Sent: "bug", "question".'), False),
    ("READER 2: the preview after the write names other labels", "live-15-rerun-preview.txt", sub(r"ALREADY THERE: \"documentation\", \"enhancement\"", 'ALREADY THERE: "bug", "question"'), False),
    ("READER 2: the rerun's preview shows another comment", "live-12-resume-preview.txt", swap("       | A test comment, posted as the third step of the same write.", "       | Another comment altogether."), False),
    ("READER 2: the rerun's read-back names two comments", "live-13-resume.txt", sub(r"(its text is what the request asks: comment id [0-9]+)", r"\g<1>, 800199"), False),
    ("the tool that was run is not the tool in the skill folder", "live-run-summary.txt", sub(r"(write\.py, sha256 )[0-9a-f]{8}", r"\g<1>00000000"), False),
]
CHANGES = [row for row in CHANGES if row[3] is not None and not (row[3] is True and row[0].startswith("READER 2"))]


def main():
    temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-iw-altered-"))
    lines = ["Can the checks of assemble_records.py fail? One false change at a time, to a copy of a rehearsal's saved files",
             "github-idempotent-write, attempt github-attempt-014. Made by scripts/altered_records.py. Every file here is of a rehearsal against the made-up GitHub.", ""]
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
            if honest == "extra":
                with open(os.path.join(copy, "live-13b-second-resume.txt"), "w", encoding="utf-8") as f:
                    f.write("Step 1 of 3 (the issue): GitHub answered 201.\n\nRequests sent to GitHub: 1. Kinds: POST.\n  POST /repos/[owner]/sandbox/issues\n")
                after, honest = before + "", False
            elif honest == "swap":
                other = os.path.join(copy, "live-08-refused-allowlist-confirm.txt")
                with open(other, encoding="utf-8") as f:
                    after = f.read()
                with open(other, "w", encoding="utf-8", newline="\n") as f:
                    f.write(before)
                honest = False
            if after == before and "second-resume" not in "".join(os.listdir(copy)):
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
    false = sum(1 for row in CHANGES if row[3] is not True)
    lines += ["", "FALSE CHANGES MADE: %d. NOTICED: %d. HONEST CASES: %d." % (false, false - len([w for w in wrong]), len(CHANGES) - false) if not wrong else "NOT AS IT SHOULD BE: %s" % "; ".join(wrong),
              "", "This is a list somebody chose. It says these changes are noticed. It does not say the checks are complete.",
              "NOT CHANGED HERE, and not checkable from saved files: whether what the tool printed was true. The checks compare the saved files with each other and with what this attempt expects."]
    with open(os.path.join(ATTEMPT, "logs", "altered-records.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0 if not wrong else 1


if __name__ == "__main__":
    sys.exit(main())
