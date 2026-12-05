#!/usr/bin/env python3
"""Shows that the checks of a run that STOPPED AT STEP 11 AND WAS CARRIED ON can fail. Written after the real run stopped there.

It rehearses that on the made-up GitHub (live_run.py --rehearse --as-it-happened, then --carry-on), checks the records
(assemble_records.py), and then makes false changes to a copy, one at a time, and checks each copy again. Every false
change must be noticed. It reads nothing of the real run and nothing of GitHub. It writes logs/altered-carried-on.txt.
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
LOGS = os.path.join(os.path.dirname(HERE), "logs")
NOTE = "CARRIED ON at "


def run(*args):
    return subprocess.run([sys.executable, "-B"] + list(args), capture_output=True, text=True)


def checked(folder):
    out = tempfile.mkdtemp(prefix="gtq-out-")
    try:
        done = run(os.path.join(HERE, "assemble_records.py"), "--from", folder, "--to", out)
        return done.returncode == 0 and "RESULT: ALL CHECKS PASSED." in done.stdout
    finally:
        shutil.rmtree(out, ignore_errors=True)


def change(folder, name, edit):
    path = os.path.join(folder, name)
    with open(path, encoding="utf-8") as f:
        before = f.read()
    after = edit(before)
    if after == before:
        raise SystemExit("A CHANGE CHANGED NOTHING: %s" % name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(after)


def without_note(text):
    rows = text.split("\n")
    at = [n for n, row in enumerate(rows) if row.startswith(NOTE)][0]
    return "\n".join(rows[:at] + rows[at + 4:])


SUMMARY, ELEVEN = "live-run-summary.txt", "live-11-stale-confirm.txt"
CHANGES = [
    ("the record says step 11 ended as expected", SUMMARY, lambda t: t.replace("  As expected: NO", "  As expected: yes")),
    ("the note that the run was carried on is taken out", SUMMARY, without_note),
    ("the line that the run stopped at step 11 is taken out", SUMMARY, lambda t: t.replace("STOPPED at step 11. A command that can write had been run by then, so a write may have been sent.\n\n", "")),
    ("the note is there twice", SUMMARY, lambda t: t.replace("\nStep 12. ", "\n" + "\n".join(row for row in t.split("\n") if row.startswith(NOTE)) + "\n\nStep 12. ")),
    ("another step, step 13, is also recorded as not as expected", SUMMARY, lambda t: "  As expected: NO".join(t.rsplit("  As expected: yes", 3)[:2]) + "  As expected: yes" + t.rsplit("  As expected: yes", 3)[2] + "  As expected: yes" + t.rsplit("  As expected: yes", 3)[3]),
    ("step 11's exit status is recorded as 0", SUMMARY, lambda t: t.replace("Exit status: 1. Expected: 1, and a line beginning: REFUSED: the change is not the one that was previewed: THE STEPS", "Exit status: 0. Expected: 1, and a line beginning: REFUSED: the change is not the one that was previewed: THE STEPS")),
    ("step 11's saved output is another refusal", ELEVEN, lambda t: t.replace("GITHUB'S ANSWERS DO NOT AGREE", "the request cannot be read")),
    ("step 11's saved output says ALL DONE", ELEVEN, lambda t: "ALL DONE: issue #4 carries the key\n" + t),
    ("step 11's saved output shows a POST", ELEVEN, lambda t: t.replace("  GET /user\n", "  GET /user\n  POST /repos/[owner]/sandbox/issues\n")),
    ("step 11's saved output does not say that nothing was written", ELEVEN, lambda t: t.replace("\nNothing has been written.\n", "\n")),
    ("step 11's refusal names another issue", ELEVEN, lambda t: t.replace("issue #4 carries the key", "issue #2 carries the key")),
]


def main():
    temp = tempfile.mkdtemp(prefix="gtq-carried-")
    rows = ["False changes to the records of a run that stopped at step 11 and was carried on", "github-idempotent-write, attempt github-attempt-014. Written by scripts/altered_carried_on.py.",
            "The records are of a REHEARSAL on the made-up GitHub, made to stop at step 11 as the real run did. Nothing of the real run is read or changed.", ""]
    try:
        first = run(os.path.join(HERE, "live_run.py"), "--rehearse", "--as-it-happened", "--in", temp)
        second = run(os.path.join(HERE, "live_run.py"), "--rehearse", "--carry-on", "--in", temp)
        logs = os.path.join(temp, "logs")
        shutil.copy(os.path.join(temp, "idempotent-write.md"), logs)
        honest = first.returncode == 1 and second.returncode == 0 and checked(logs)
        rows.append("%s   THE HONEST CASE: the rehearsal stopped at step 11 (exit status 1), was carried on (exit status 0), and its records pass every check" % ("passes, as it should " if honest else "DOES NOT PASS       "))
        noticed = 0
        for what, name, edit in CHANGES:
            copy = tempfile.mkdtemp(prefix="gtq-copy-")
            try:
                shutil.copytree(logs, copy, dirs_exist_ok=True)
                change(copy, name, edit)
                seen = not checked(copy)
            finally:
                shutil.rmtree(copy, ignore_errors=True)
            noticed += seen
            rows.append("%s   %s  (%s)" % ("noticed             " if seen else "NOT NOTICED         ", what, name))
        rows += ["", "FALSE CHANGES MADE: %d. NOTICED: %d. THE HONEST CASE PASSES: %s." % (len(CHANGES), noticed, "yes" if honest else "NO"),
                 "This is a list somebody chose. It says these changes are noticed. It does not say the checks are complete."]
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    with open(os.path.join(LOGS, "altered-carried-on.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(rows) + "\n")
    print("\n".join(rows[4:]))
    return 0 if honest and noticed == len(CHANGES) else 1


if __name__ == "__main__":
    sys.exit(main())
