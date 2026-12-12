#!/usr/bin/env python3
"""A FIRST LOOK at the real sandbox repository, for the quest github-link-delivery. IT ONLY READS. A PERSON runs this, in
their own terminal, with GITHUB_TOKEN set there. The AI assistant does not run it.

    python3 live_check.py

It runs the one command of the tool that has no way to write, `check`, on the chain: issue 6, delivered by pull
request 8, with the evidence file evidence/issue-6-test-output.txt. It is here to show, before anything is built on
it, that the real GitHub answers as the tool expects.

The repository is read from local-data/github-add-comment/allowlist.json, which was made for an earlier quest and
which Git ignores. This script writes the chain file into local-data/github-link-delivery/, which Git ignores too.
The output is saved as logs/first-look.txt with the repository's owner left out.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)
PARTICIPANT = os.path.abspath(os.path.join(ATTEMPT, "..", "..", ".."))
REPO = os.path.dirname(PARTICIPANT)
TOOL = os.path.join(PARTICIPANT, "skills", "github-link-delivery", "link.py")
LOCAL = os.path.join(REPO, "local-data", "github-link-delivery")
ALLOWLIST = os.path.join(REPO, "local-data", "github-add-comment", "allowlist.json")
ISSUE, PULL, EVIDENCE = 6, 8, "evidence/issue-6-test-output.txt"


def main():
    if len(sys.argv) > 1:
        print("STOPPED: this script takes no words on the command line. Nothing was run.")
        return 1
    if not os.environ.get("GITHUB_TOKEN"):
        print("STOPPED: GITHUB_TOKEN is not set in this terminal. Nothing was run.")
        return 1
    try:
        with open(ALLOWLIST, encoding="utf-8") as f:
            repositories = json.load(f)["sandbox_repositories"]
        if len(repositories) != 1 or not isinstance(repositories[0], str):
            raise ValueError
    except (OSError, ValueError, KeyError, TypeError):
        print("STOPPED: the allowlist is not there, cannot be read, or does not list exactly one repository. Nothing was run. It is:\n  %s" % os.path.relpath(ALLOWLIST, REPO))
        return 1
    for path in (os.path.join("local-data", "github-link-delivery", "x"), os.path.join("local-data", "github-add-comment", "allowlist.json")):
        if subprocess.run(["git", "-C", REPO, "check-ignore", "-q", path]).returncode != 0:
            print("STOPPED: Git does not ignore %s, which holds the repository's owner. Nothing was run. Tell the assistant." % path)
            return 1
    os.makedirs(os.path.join(LOCAL, "state"), exist_ok=True)
    chain = os.path.join(LOCAL, "chain.json")
    with open(chain, "w", encoding="utf-8") as f:
        json.dump({"repository": repositories[0], "issue": ISSUE, "pull_request": PULL, "evidence": EVIDENCE}, f, indent=2)
        f.write("\n")
    log = os.path.join(ATTEMPT, "logs", "first-look.txt")
    if os.path.isfile(log) and not os.path.islink(log):
        os.remove(log)
    done = subprocess.run([sys.executable, "-B", TOOL, "check", "--source", "live", "--chain", chain, "--state", os.path.join(LOCAL, "state"), "--log", log])
    print("\nExit status %d (0: the chain is whole. 5: it is not. 1: refused). %s" % (done.returncode, "Saved as logs/first-look.txt, without the owner's name." if os.path.isfile(log) else "ITS OUTPUT WAS NOT SAVED."))
    print("This only read. Nothing was written to GitHub. Tell the assistant: done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
