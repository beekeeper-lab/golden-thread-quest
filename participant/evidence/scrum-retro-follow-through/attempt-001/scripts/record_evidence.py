#!/usr/bin/env python3
"""Run retro.py on fresh copies of the retrospective files and write down what it did.

    python3 -B record_evidence.py          writes ../logs/reconcile-run.txt
    python3 -B record_evidence.py --dry    prints the same text and writes nothing

Nothing here touches the real folder: every run is on a copy in a temporary folder, which is then removed.
The log holds no time and no path of this computer, so two runs of this script give the same text.
"By hand" means worked out without the tool, before the tool was run.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
TOOL = os.path.join(ROOT, "skills", "scrum-retro-follow-through", "retro.py")
REAL = os.path.join(ROOT, "context", "scrum", "retro")
LEDGER, REPORT = "action-ledger.md", "reconciliation.md"

FOURTH = """# Retrospective 4: the shop team

**Made up.**

- Team: the shop team
- Retrospective: 4
- Sprint: 15

## Actions

### build-time

- Said: Make the build faster
- Kind: carried
- Status: open
"""
AGAIN = "### build-time\n\n- Said: Improve the build time\n- Kind: new\n- Status: open\n\n### pair-rota"
REOPEN = "### retro-timebox\n\n- Said: Keep the retrospective to 45 minutes\n- Kind: carried\n- Status: open\n\n### pair-rota"

# what was changed, file, text to find once, what replaces it, by-hand answer, words the refusal must hold
BROKEN = [
    ("flaky-tests is completed, and its Evidence line is taken away", "retro-03.md",
     "- Evidence: evidence/flaky-tests-done.md\n", "", "refused, nothing written",
     "flaky-tests is completed and names no evidence"),
    ("flaky-tests cites the evidence file that belongs to retro-timebox", "retro-03.md",
     "evidence/flaky-tests-done.md", "evidence/retro-timebox-done.md", "refused, nothing written",
     "names the action retro-timebox, and this action is flaky-tests in the ledger"),
    ("onboarding-notes is dropped, and its 'Dropped by' line is taken away", "retro-03.md",
     "- Dropped by: unknown\n", "", "refused, nothing written",
     "onboarding-notes is dropped and does not say who dropped it"),
    ("retrospective 3 writes build-time again as a new action", "retro-03.md",
     "### pair-rota", AGAIN, "refused, nothing written",
     "the action build-time exists since retrospective 1"),
    ("the dashboard action loses its 'Not the same as' line", "retro-03.md",
     "- Not the same as: build-time\n", "", "refused, nothing written",
     "support-dashboard looks like build-time"),
    ("retro-timebox, completed at retrospective 2, is carried as open at retrospective 3", "retro-03.md",
     "### pair-rota", REOPEN, "refused, nothing written",
     "retro-timebox was completed at retrospective 2 and is closed"),
]
# The seventh copy is accepted. Worked out by hand: key -> (status, survived, not mentioned at)
FOURTH_BY_HAND = {
    "build-time": ("open", "4 retrospectives", "none"),
    "flaky-tests": ("completed", "2 retrospectives", "retrospective 2"),
    "retro-timebox": ("completed", "1 retrospective", "none"),
    "standup-length": ("dropped", "2 retrospectives", "none"),
    "onboarding-notes": ("dropped", "2 retrospectives", "retrospective 2"),
    "review-wait": ("open", "3 retrospectives", "retrospective 3, retrospective 4"),
    "support-dashboard": ("open", "2 retrospectives", "retrospective 4"),
    "pair-rota": ("open", "2 retrospectives", "retrospective 4"),
}
FOURTH_GROUPS = ["- Carried over, still open: 4", "- Completed at this retrospective: 0",
                 "- Dropped at this retrospective: 0", "- Newly created: 0", "- Closed before this retrospective: 4"]


def text_of(folder, name):
    with open(os.path.join(folder, name), encoding="utf-8") as handle:
        return handle.read()


def put(folder, name, text):
    with open(os.path.join(folder, name), "w", encoding="utf-8") as handle:
        handle.write(text)


def fresh(with_written):
    """A copy of the real folder. `with_written` keeps the ledger and report that are in it."""
    top = tempfile.mkdtemp()
    skip = [".claude"] + ([] if with_written else [LEDGER, REPORT])
    shutil.copytree(REAL, os.path.join(top, "retro"), ignore=shutil.ignore_patterns(*skip))
    return top, os.path.join(top, "retro")


def tool(command, folder):
    done = subprocess.run([sys.executable, "-B", TOOL, command, "--folder", folder], capture_output=True, text=True)
    return done.returncode, (done.stdout + done.stderr).rstrip("\n")


def shown(said):
    return ["    " + line for line in said.split("\n")]


def fingerprint(folder, name):
    return hashlib.sha256(text_of(folder, name).encode("utf-8")).hexdigest()


def keys_in(folder):
    return re.findall(r"(?m)^### A-[0-9]{3} · (\S+)$", text_of(folder, LEDGER))


def entry(folder, key):
    """The lines of one action in the ledger."""
    block = re.search(r"(?m)^### A-[0-9]{3} · %s\n\n((?:- .*\n)+)" % re.escape(key), text_of(folder, LEDGER))
    return block.group(1).rstrip("\n").split("\n") if block else []


def twice(out):
    out += ["1. The same input reconciled twice", "",
            "A fresh copy of the three retrospective files, with no ledger and no report in it.", ""]
    top, folder = fresh(False)
    try:
        after = []
        for run in (1, 2):
            code, said = tool("reconcile", folder)
            out += ["Run %d: python3 -B retro.py reconcile --folder [the copy]   (exit code %d)" % (run, code)] + shown(said)
            keys = keys_in(folder)
            repeated = sorted(set(k for k in keys if keys.count(k) > 1))
            after.append((len(keys), repeated, fingerprint(folder, LEDGER), fingerprint(folder, REPORT)))
            out += ["After run %d, counted by this script in the ledger file: %d actions. Keys written twice: %s." % (
                run, len(keys), ", ".join(repeated) or "none"),
                "After run %d, fingerprints worked out by this script: ledger %s, report %s" % (
                    run, after[-1][2][:16], after[-1][3][:16]), ""]
        same_real = all(text_of(folder, n) == text_of(REAL, n) for n in (LEDGER, REPORT))
        code, said = tool("check", folder)
        out += ["The check after both runs: python3 -B retro.py check --folder [the copy]   (exit code %d)" % code] + shown(said)
    finally:
        shutil.rmtree(top, True)
    good = after[0] == after[1] and after[0][0] == 8 and not after[0][1] and same_real and code == 0
    out += ["",
            "Second run made no duplicate action: %s (%d actions after run 1, %d after run 2)" % (
                "yes" if after[0][0] == after[1][0] and not after[1][1] else "NO", after[0][0], after[1][0]),
            "Both files after run 2 are the files after run 1, byte for byte: %s" % (
                "yes" if after[0][2:] == after[1][2:] else "NO"),
            "They are also the two files kept in context/scrum/retro, byte for byte: %s" % ("yes" if same_real else "NO"),
            ""]
    return good


def theme(out):
    out += ["2. A repeated theme linked to the action that exists", "",
            "At retrospective 3 the build came up again in new words, written as a new action under a new name.",
            "A person added one line saying which action it is. In retro-03.md:", ""]
    block = re.search(r"(?m)^### ci-speed\n\n((?:- .*\n)+)", text_of(REAL, "retro-03.md"))
    out += ["    ### ci-speed"] + shown(block.group(1).rstrip("\n")) + [""]
    top, folder = fresh(False)
    try:
        code, said = tool("reconcile", folder)
        keys = keys_in(folder)
        lines = entry(folder, "build-time")
        out += ["What the ledger then holds for build-time:", "", "    ### A-001 · build-time"] + shown("\n".join(lines))
        linked = any("written as new under 'ci-speed', linked by a person" in line for line in lines)
        said_line = [line for line in said.split("\n") if line.startswith("Linked, not made again")]
        out += ["", "What the run said:"] + shown("\n".join(said_line)) + [""]
        good = code == 0 and "ci-speed" not in keys and keys.count("build-time") == 1 and linked and len(keys) == 8
        out += ["The ledger has an action named ci-speed: %s" % ("NO, it has" if "ci-speed" in keys else "no"),
                "The ledger has build-time once, with the new wording under it: %s" % (
                    "yes" if keys.count("build-time") == 1 and linked else "NO"),
                "Actions in the ledger: %d, as worked out by hand (9 would mean the theme was made again)" % len(keys), ""]
    finally:
        shutil.rmtree(top, True)
    out += ["The same file with that one line taken away, so nobody has said which action it is:", ""]
    top, folder = fresh(True)
    try:
        before = (text_of(folder, LEDGER), text_of(folder, REPORT))
        old = "- Same as: build-time\n"
        text = text_of(folder, "retro-03.md")
        assert text.count(old) == 1
        put(folder, "retro-03.md", text.replace(old, ""))
        code, said = tool("reconcile", folder)
        untouched = before == (text_of(folder, LEDGER), text_of(folder, REPORT))
    finally:
        shutil.rmtree(top, True)
    asked = code == 1 and "ci-speed looks like build-time" in said and untouched
    out += ["    (exit code %d)" % code] + shown(said) + [
        "", "The tool stopped and asked, and did not guess: %s. The ledger and report were left as they were: %s" % (
            "yes" if asked else "NO", "yes" if untouched else "NO"), ""]
    return good and asked


def broken(out):
    out += ["3. Seven copies with one thing changed in each, and the answer agreed by hand before the tool was run", "",
            "Each copy starts as the real folder, with the ledger and report in it.", ""]
    good = True
    for number, (what, name, old, new, by_hand, words) in enumerate(BROKEN, 1):
        top, folder = fresh(True)
        try:
            before = (text_of(folder, LEDGER), text_of(folder, REPORT))
            text = text_of(folder, name)
            assert text.count(old) == 1, old
            put(folder, name, text.replace(old, new))
            code, said = tool("reconcile", folder)
            untouched = before == (text_of(folder, LEDGER), text_of(folder, REPORT))
        finally:
            shutil.rmtree(top, True)
        agreed = code == 1 and said.startswith("REFUSED: ") and words in said and untouched
        good = good and agreed
        out += ["Copy %d: %s." % (number, what), "  By hand: %s." % by_hand, "  The tool (exit code %d):" % code] + shown(said)
        out += ["  Ledger and report left as they were: %s. %s" % (
            "yes" if untouched else "NO", "AS AGREED BY HAND" if agreed else "NOT AS AGREED BY HAND"), ""]
    top, folder = fresh(True)
    try:
        put(folder, "retro-04.md", FOURTH)
        code, said = tool("reconcile", folder)
        keys = keys_in(folder)
        got = {}
        for key in keys:
            lines = dict(line[2:].split(": ", 1) for line in entry(folder, key))
            got[key] = (lines.get("Status"), lines.get("Survived"), lines.get("Not mentioned at"))
        report = text_of(folder, REPORT).split("\n")
        groups = [line for line in report if line in FOURTH_GROUPS]
    finally:
        shutil.rmtree(top, True)
    out += ["Copy 7: a fourth retrospective is added that carries only build-time, still open.",
            "  By hand: accepted; still 8 actions; the counts in the table below.",
            "  The tool (exit code %d):" % code] + shown(said) + [
            "", "  For each action: the first line is the answer by hand, the second is what the tool wrote."]
    for key, (status, survived, missed) in FOURTH_BY_HAND.items():
        mine = "%s, survived %s, not mentioned at %s" % (status, survived.split(" ")[0], missed.replace("retrospective ", ""))
        have = got.get(key, ("-", "- -", "-"))
        theirs = "%s, survived %s, not mentioned at %s" % (have[0], have[1].split(" ")[0], have[2].replace("retrospective ", ""))
        out.append("  %-18s %s" % (key, mine))
        out.append("  %-18s %s   %s" % ("", theirs, "same" if got.get(key) == (status, survived, missed) else "DIFFERENT"))
    agreed = code == 0 and got == FOURTH_BY_HAND and list(got) == list(FOURTH_BY_HAND) and groups == FOURTH_GROUPS
    out += ["", "  The report on retrospective 4, group counts as the tool wrote them:"] + ["    " + g for g in groups]
    out += ["  By hand: carried and still open 4, completed 0, dropped 0, new 0, closed before 4.",
            "  %s" % ("AS AGREED BY HAND" if agreed else "NOT AS AGREED BY HAND"), ""]
    return good and agreed


def main(argv):
    out = ["What retro.py did, written by scripts/record_evidence.py", "",
           "All data is made up. Every run below is on a copy in a temporary folder, shown as [the copy].",
           "'By hand' means worked out without the tool, before the tool was run.",
           "A fingerprint (sha256) is a short code worked out from a file: change one letter and the code changes.", ""]
    results = [twice(out), theme(out), broken(out)]
    out += ["Summary", "",
            "1. Reconciled twice from the same input, no duplicate action and no changed byte: %s" % ("yes" if results[0] else "NO"),
            "2. The repeated theme was linked to the existing action and not made again: %s" % ("yes" if results[1] else "NO"),
            "3. All seven changed copies came out as agreed by hand: %s" % ("yes" if results[2] else "NO")]
    text = "\n".join(out) + "\n"
    if "--dry" in argv:
        sys.stdout.write(text)
    else:
        with open(os.path.join(HERE, "..", "logs", "reconcile-run.txt"), "w", encoding="utf-8") as handle:
            handle.write(text)
        print("Wrote logs/reconcile-run.txt")
    return 0 if all(results) else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
