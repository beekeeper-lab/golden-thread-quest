#!/usr/bin/env python3
"""Puts the saved outputs of the real run (logs/live-NN-*.txt) together into the four records the quest names:
logs/link-check.txt, logs/preview.txt, logs/confirmation.txt and logs/rerun.txt. It copies. It changes no line of
any output, and it runs nothing against GitHub. Each part is headed by the step it was, the command, the time and
the exit status, all taken from logs/live-run-summary.txt, and by the sha256 of the file it was copied from.

    python3 assemble_records.py
"""
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LOGS = os.path.join(os.path.dirname(HERE), "logs")
RULE = "=" * 110

RECORDS = {
    "link-check.txt": ("THE LINK CHECK, against the real GitHub sandbox repository. Every command here only reads.",
                       [("A. THE ISSUE READ BACK, after the comment was posted: each cross-reference is found in the comment and followed (see PART 2 of the output)", 17),
                        ("B. EVERY LINKED ARTIFACT EXISTS: the chain followed from the chain file, before anything was written (see PART 1)", 1),
                        ("C. A DELIBERATELY BROKEN LINK IS REPORTED, with the artifact it points to: a CI run that is not there", 2),
                        ("D. A SECOND DELIBERATELY BROKEN LINK: an evidence file that is not there", 3),
                        ("E. A PULL REQUEST THAT WAS CLOSED UNMERGED IS REPORTED AS THAT, and not as delivery", 4),
                        ("F. AND NO DELIVERY COMMENT IS OFFERED FOR IT: the preview is refused", 5)]),
    "preview.txt": ("THE PREVIEW, against the real GitHub sandbox repository. A preview has no way to write.",
                    [("A. THE PREVIEW THE PERSON WAS SHOWN AND CONFIRMED: the repository, the exact change, the permission check, the duplicate check, what GitHub cannot check, the snapshot before and after, the fingerprint", 7),
                     ("B. A SECOND PREVIEW, made after the four refused confirmations and before the write: its snapshot of the repository is the first one's, so nothing had been written", 12)]),
    "confirmation.txt": ("THE CONFIRMATION, against the real GitHub sandbox repository: the approved run, and the refusals.",
                         [("A. THE APPROVED RUN: the one write, confirmed with the fingerprint of the preview in preview.txt part A, and read back", 13),
                          ("B. REFUSED: a missing confirmation. Nothing written", 8),
                          ("C. REFUSED: a change that differs from the preview. Nothing written", 9),
                          ("D. REFUSED: a preview older than the stated time limit of 15 minutes (the tool's test clock was put 16 minutes on). Nothing written", 10),
                          ("E. REFUSED: a repository that is not on the sandbox allowlist, at confirmation. Nothing written", 11),
                          ("F. REFUSED: a repository that is not on the sandbox allowlist, at preview, before GitHub was asked anything", 6)]),
    "rerun.txt": ("THE RERUN, against the real GitHub sandbox repository: the approved workflow run again, three ways.",
                  [("A. THE SAME CONFIRMATION A SECOND TIME, with the same fingerprint: already written, nothing sent", 14),
                   ("B. THE WHOLE WORKFLOW AGAIN FROM THE START: a new preview finds the comment, has nothing to do, and issues no fingerprint", 15),
                   ("C. AN UNUSED PREVIEW MADE BEFORE THE WRITE, confirmed after it: refused, nothing sent", 16)]),
}


def main():
    with open(os.path.join(LOGS, "live-run-summary.txt"), encoding="utf-8") as f:
        summary = f.read()
    if not summary.rstrip().endswith("FINISHED. Every step ended as expected. One write was sent, and the person saw one delivery-chain comment on the issue."):
        print("STOPPED: the summary of the real run does not end as a finished run ends. Nothing was assembled.")
        return 1
    steps = {int(number): (what, command, facts) for number, what, command, facts in re.findall(r"(?m)^Step ([0-9]+)\. (.*)\n  \$ (.*)\n  (at .*)$", summary)}
    files = {int(name[5:7]): name for name in os.listdir(LOGS) if re.fullmatch(r"live-[0-9]{2}-.*\.txt", name)}
    typed = re.findall(r"(?m)^The person at the terminal was shown the preview.*$", summary)
    tool = re.findall(r"(?m)^The tool that was run: .*$", summary)
    for name, (title, parts) in RECORDS.items():
        out = [title, "github-link-delivery, attempt github-attempt-015. Put together by scripts/assemble_records.py from the saved outputs of the real run of 2026-12-02.",
               "Each part below is one step of that run, copied whole and unchanged from the file named, whose sha256 is given. The steps' numbers are their order in the run.",
               "The repository's owner is left out of every saved output by the tool: it is written [owner]. No token is in any command: it came from the environment.", tool[0]]
        if name == "confirmation.txt":
            out += ["", "THE CONFIRMATION WAS GIVEN IN THE SAME SESSION AS THE WRITE. From the run's own record, logs/live-run-summary.txt:", "  " + typed[0],
                    "  The script then ran steps 8 to 13 in that same run of the script, with no further stop. Steps 9, 10, 11 and 13 were given that fingerprint. Step 13 is the write.",
                    "  The time each output calls 'Confirmed at' is when that command started, not when the person typed."]
        for heading, number in parts:
            what, command, facts = steps[number]
            with open(os.path.join(LOGS, files[number]), "rb") as f:
                raw = f.read()
            out += ["", RULE, heading, "Step %d of the run: %s" % (number, what), "  $ %s" % command, "  %s" % facts,
                    "  Copied from logs/%s, sha256 %s" % (files[number], hashlib.sha256(raw).hexdigest()), RULE, raw.decode("utf-8").rstrip("\n")]
        with open(os.path.join(LOGS, name), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(out) + "\n")
        print("wrote logs/%s: %d parts" % (name, len(parts)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
