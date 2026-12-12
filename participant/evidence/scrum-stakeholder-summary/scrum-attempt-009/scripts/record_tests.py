#!/usr/bin/env python3
"""Run the tool's tests under each Python found here and keep what they said.

    python3 -B record_tests.py            writes ../logs/tests.txt
    python3 -B record_tests.py --dry      prints the same text and writes nothing

Two things are changed in what the tests print, so that the file is the same on every run and holds
no home-folder path. Both are said again in the log itself:
  - the run time ("Ran 60 tests in 0.3s") becomes "(time not kept)";
  - lines Python itself prints at start-up, before any test (they begin "<frozen site>"), are dropped and counted.
Nothing else is changed. The tests only read the real files; they work on copies in a temporary folder.
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PARTICIPANT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
SKILL = os.path.join(PARTICIPANT, "skills", "scrum-stakeholder-summary")
# what the log calls each Python, and where it is
PYTHONS = [
    ("python3", sys.executable),
    (".venv/bin/python (the project's own)", os.path.normpath(os.path.join(PARTICIPANT, "..", ".venv", "bin", "python"))),
]


def version(python):
    done = subprocess.run([python, "-c", "import sys; print('%d.%d.%d' % sys.version_info[:3])"],
                          capture_output=True, text=True)
    return done.stdout.strip() or "unknown"


def one_run(python):
    """Give the lines the tests printed, how many start-up lines were dropped, how many ran, and whether all passed."""
    done = subprocess.run([python, "-B", "-m", "unittest", "-v", "tests.test_labels"],
                          cwd=SKILL, capture_output=True, text=True)
    lines = (done.stdout + done.stderr).splitlines()
    kept = [line for line in lines if not line.startswith("<frozen site>")]
    kept = [re.sub(r"^(Ran \d+ tests?) in .*$", r"\1 in (time not kept)", line) for line in kept]
    ran = re.search(r"^Ran (\d+) tests?", "\n".join(kept), re.M)
    passed = done.returncode == 0 and bool(kept) and kept[-1] == "OK"
    return kept, len(lines) - len(kept), (int(ran.group(1)) if ran else 0), passed


def main(argv):
    dry = "--dry" in argv
    out = ["The tool's tests, run under each Python found here",
           "",
           "Changed in what the tests printed, and nothing else: the run time is replaced by '(time not kept)',",
           "and lines Python prints at start-up before any test (they begin '<frozen site>') are dropped and counted.",
           "Run from the folder participant/skills/scrum-stakeholder-summary.",
           ""]
    results = []
    for name, python in PYTHONS:
        if not os.path.isfile(python):
            out += ["== %s: NOT FOUND on this computer, so not run. ==" % name, ""]
            results.append((name, None, 0, False))
            continue
        number = version(python)
        kept, dropped, ran, passed = one_run(python)
        out += ["== %s, which is Python %s ==" % (name, number),
                "$ %s -B -m unittest -v tests.test_labels" % name.split(" ")[0]]
        out += kept
        out += ["", "Start-up lines dropped: %d." % dropped, ""]
        results.append((name, number, ran, passed))
    out.append("SUMMARY")
    for name, number, ran, passed in results:
        if number is None:
            out.append("  %s: not run." % name)
        else:
            out.append("  Python %s: %d tests ran, %s." % (number, ran, "all passed" if passed else "NOT all passed"))
    good = all(passed for _, _, _, passed in results)
    same = len({ran for _, _, ran, _ in results}) == 1
    out.append("RESULT: %s" % ("every Python ran the same %d tests and all passed." % results[0][2] if good and same
                               else "NOT every Python ran the same tests and passed all of them."))
    text = "\n".join(out) + "\n"
    if dry:
        sys.stdout.write(text)
    else:
        with open(os.path.join(HERE, "..", "logs", "tests.txt"), "w", encoding="utf-8") as handle:
            handle.write(text)
        print("Wrote logs/tests.txt")
    return 0 if good and same else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
