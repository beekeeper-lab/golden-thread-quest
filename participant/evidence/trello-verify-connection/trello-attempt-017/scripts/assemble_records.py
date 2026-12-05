#!/usr/bin/env python3
"""Puts together the two records the quest names, from the saved output of the steps of the real run
(logs/live-NN-*.txt), and checks them. It contacts nothing and runs no tool: it reads saved files and writes files.

    python3 -B scripts/assemble_records.py                         the real run's logs, into logs/
    python3 -B scripts/assemble_records.py --from DIR --to DIR     a rehearsal's logs, into a folder of your choosing

It writes verify-run.txt, denied-run.txt and records-check.txt.

Each check says in brackets what it read. [logs] is the saved output of the steps, which is the tool's own words.
[summary] is the record the run's script kept of each step. [file] is a file of the repository. Nothing here reads
Trello.
"""
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)
PARTICIPANT = os.path.abspath(os.path.join(ATTEMPT, "..", "..", ".."))
STEPS = ["check", "probe-denied", "probe-sandbox"]
BAR = "=" * 78


def main():
    args = sys.argv[1:]
    source = args[args.index("--from") + 1] if "--from" in args else os.path.join(ATTEMPT, "logs")
    target = args[args.index("--to") + 1] if "--to" in args else os.path.join(ATTEMPT, "logs")
    real = "--from" not in args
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
    which = "the real run against Trello" if real else "A REHEARSAL AGAINST THE MADE-UP TRELLO, not the real run"

    def part(title, name):
        return [BAR, "%s  (step %d of the run: logs/live-%02d-%s.txt)" % (title, STEPS.index(name) + 1, STEPS.index(name) + 1, name), BAR, logs[name].rstrip("\n"), ""]

    def head(title, about):
        return [title, "trello-verify-connection, attempt trello-attempt-017. Put together by scripts/assemble_records.py from the saved output of %s." % which,
                "The member's id, username and name are not in it: they were shown on screen to the person running it. Board names were never asked for.", about, ""]

    files = {"verify-run.txt": head("The verification of the connection", "Every request in it is a read.") + part("THE CHECK", "check")
             + [BAR, "THE RUN'S OWN RECORD of its steps (logs/live-run-summary.txt)", BAR, summary.rstrip("\n"), ""],
             "denied-run.txt": head("An attempt to read a board outside the connection's reach", "The board id asked for is an invented one that is nobody's. The second part is a board that IS reachable, for the contrast.")
             + part("THE BOARD OUTSIDE REACH: reported as inaccessible, not as empty", "probe-denied") + part("FOR CONTRAST, A BOARD THAT IS REACHABLE", "probe-sandbox")}
    lines, failed, count = ["What assemble_records.py checked, reading the saved files of %s" % which, "trello-verify-connection, attempt trello-attempt-017. Nothing here reads Trello or runs the tool.", ""], [], [0]

    def check(passed, what):
        count[0] += 1
        lines.append("  %s %s" % ("ok  " if passed else "FAIL", what))
        if not passed:
            failed.append(what)

    c = logs["check"]
    steps = re.findall(r"(?m)^Step ([0-9]+)\. .*\n  \$ .*\n  at .* Exit status: ([0-9]+)\. Expected: ([0-9 or]+), .*\n(?:  The step also.*\n)?  As expected: (yes|NO)$", summary)
    check(len(steps) == 3 and all(ok == "yes" and a in b.split(" or ") for _, a, b, ok in steps) and summary.rstrip().split("\n")[-1].startswith("DONE."),
          "[summary] the run's own record has 3 steps, each ended with a status expected, and its last line begins DONE")
    check("THE MEMBER THIS CONNECTION ACTS AS, read from Trello (GET /members/me), not typed in:" in c and re.search(r"(?m)^  member id \[an account's id: shown on screen and not saved\], code [0-9a-f]{12}\.", c) is not None
          and "  GET /members/me\n" in c, "[logs] CRITERION 1: the member is read from the connection. The saved copy gives it as a code, and lists the request that read it")
    scope = re.findall(r"(?m)^  Scope, boards: +read: (yes|no) +write: (YES|no) +(.+)$", c)
    expiry = re.findall(r"(?m)^  Expires: (NEVER|[0-9T:.Z-]+)\.", c)
    check(len(scope) == 1 and len(expiry) == 1 and "  GET /tokens/[the token]\n" in c,
          "[logs] CRITERION 2: the token's scope and expiry are reported. Boards: read %s, write %s, %s. Expires: %s" % (scope[0] + tuple(expiry) if scope and expiry else ("?", "?", "?", "?")))
    boards = re.findall(r"(?m)^  board id ([0-9a-f]{24})   (open  |closed)   (EXPECTED|not on the expected list)$", c)
    said = re.findall(r"Names are not asked for\. ([0-9]+) boards?:", c)
    check(bool(boards) and len(said) == 1 and int(said[0]) == len(boards) and len(set(b[0] for b in boards)) == len(boards),
          "[logs] CRITERION 3: the reachable boards are listed by id: %d of them, the number the check itself states, no id twice" % len(boards))
    allow = os.path.join(PARTICIPANT, "context", "trello", "verify-expected.json") if real else os.path.join(PARTICIPANT, "skills", "trello-verify-connection", "fixtures", "expected.json")
    with open(allow, encoding="utf-8") as f:
        expected = sorted(json.load(f)["sandbox_boards"])
    read = re.findall(r"(?m)^  board id ([0-9a-f]{24})   READ\. Open lists: ([0-9]+)\.", c)
    check(sorted(b[0] for b in boards if b[2] == "EXPECTED") == expected and sorted(r[0] for r in read) == expected,
          "[file] [logs] the boards marked EXPECTED are exactly the %d in the file %s, and ONE SAFE READ was made of each: %s" % (
              len(expected), os.path.basename(allow), "; ".join("%s open lists" % n for _, n in read)))
    d = logs["probe-denied"]
    asked = re.findall(r"One board is asked for by its id: ([0-9a-f]{24})\.", d)
    check(len(asked) == 1 and asked[0] not in [b[0] for b in boards] and re.search(r"(?m)^RESULT: INACCESSIBLE\. Trello answered (401|403|404)\. NOTHING WAS READ\.$", d) is not None
          and "THIS IS NOT AN EMPTY BOARD." in d and "Open lists" not in d and "EMPTY." not in d.replace("THIS IS NOT AN EMPTY BOARD.", ""),
          "[logs] CRITERION 4: the board asked for (%s) is not one of the boards the check listed; it is reported INACCESSIBLE, with Trello's status; and the record gives no count of lists or cards for it. "
          "THAT ID IS AN INVENTED ONE: a board that does not exist, not one that exists and is refused. The second is shown against the made-up Trello only" % (asked[0] if asked else "?"))
    check(re.search(r"(?m)^RESULT: REACHABLE(, AND EMPTY)?\. Trello answered 200\. The board is (open|closed)\. Open lists: [0-9]+\. Open cards: ", logs["probe-sandbox"]) is not None,
          "[logs] for contrast, a board that is reachable is reported with its counts")
    requests = {name: re.findall(r"(?m)^  ([A-Z]+) (/\S.*)$", text) for name, text in logs.items()}
    stated = {name: re.findall(r"ONLY READ OPERATIONS WERE ISSUED\. Requests sent to Trello: ([0-9]+)\. Every one was a GET", text) for name, text in logs.items()}
    check(all(len(stated[name]) == 1 and int(stated[name][0]) == len(requests[name]) > 0 and {m for m, _ in requests[name]} == {"GET"} for name in logs),
          "[logs] CRITERION 5: each step states that only read operations were issued, and lists them: %s requests, every one a GET. THE LIST IS THE TOOL'S OWN: nothing outside the tool watched what was sent" % " + ".join(str(len(requests[name])) for name in STEPS))
    every = "\n".join(list(logs.values()) + [summary])
    searched = [re.findall(r"SEARCHED FOR THE KEY AND THE TOKEN: the ([0-9]+) lines of this output, as shown and as saved, and the ([0-9]+) addresses this run built other than the one that reads the token's own record\. NEITHER WAS FOUND\.", text) for text in logs.values()]
    with open(os.path.join(PARTICIPANT, "skills", "trello-verify-connection", "verify.py"), "rb") as f:
        tool_sha = hashlib.sha256(f.read()).hexdigest()          # the summary gives the tool's checksum: 64 such characters that are known, and are no secret
    known = every.count(tool_sha)
    shapes = re.findall(r"/tokens/(?!\[the token\])\S|[?&](?:key|token)=|oauth_|Authorization|ATTA[0-9A-Za-z]{8}|https?://|(?<![0-9a-f])[0-9a-f]{32}(?![0-9a-f])|(?<![0-9a-f])[0-9a-f]{64,}", every.replace(tool_sha, "[the checksum of verify.py]"))
    if real:
        check(all(len(found) == 1 for found in searched) and "  GET /tokens/[the token]\n" in c,
              "[logs] CRITERION 6, THE TOOL'S OWN SEARCH: each step says it searched its output and the addresses it built for the key and the token, whole and in pieces, and found neither. "
              "That is the search that knows the two values. It is the tool's own word")
        check(not shapes,
              "[logs] CRITERION 6, THIS SCRIPT'S LOOK, which does not know the two values: no saved file of the run holds anything shaped like one, or like an address that could carry one. Looked for: /tokens/ followed "
              "by anything but the words [the token]; key= or token= in an address; the words oauth_ or Authorization; ATTA and eight more characters, which is how Trello's tokens begin; any whole address; "
              "a run of exactly 32 or of 64 or more of the characters 0-9 and a-f. Found: %d. (Left out of the look: the checksum of verify.py, which the run's summary gives %s, and which this script worked out "
              "again from the file. On the first try this check failed on exactly that.)" % (len(shapes), "once" if known == 1 else "%d times" % known))
    else:
        check(all("This run used the made-up Trello: there is no key or token to search for." in text for text in logs.values()), "[logs] CRITERION 6 CANNOT BE SHOWN IN A REHEARSAL: the made-up Trello has no key or token")
    check(not re.search(r"member id [0-9a-f]{24}|username [a-z0-9_]{3,}|[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[a-z]{2,}", every), "[logs] no saved file of the run holds a member's id, a username or an email address")
    lines += ["", "WHAT THIS DOES NOT SHOW. That Trello would refuse a write: none was tried. That the requests listed are the only ones sent: the list is the tool's own, and on a real",
              "run nothing outside the tool watches. That the tool sends only GETs is shown by a test that reads every request built for the real connection, with a stand-in for the network.",
              "Which member it was: the saved files give a code, not a name. The person who ran it saw the name on their screen.", "",
              "RESULT: ALL CHECKS PASSED. %d checks." % count[0] if not failed else "RESULT: %d OF %d CHECKS FAILED: %s" % (len(failed), count[0], "; ".join(failed))]
    os.makedirs(target, exist_ok=True)
    for name, rows in files.items():
        with open(os.path.join(target, name), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(rows).rstrip("\n") + "\n")
    with open(os.path.join(target, "records-check.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
