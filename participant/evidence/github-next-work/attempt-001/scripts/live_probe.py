#!/usr/bin/env python3
"""A LOOK at how the real GitHub lists the sandbox repository's issues, for the quest github-next-work. IT ONLY READS.
A PERSON runs this, in their own terminal, with GITHUB_TOKEN set there. The AI assistant does not run it.

    python3 -B live_probe.py

Why it is here: twice, the copy step listed the repository's issues two times a moment apart and the two listings
did not hold the same issues. This asks for the same list six times, three ways, and writes down for each answer ONLY
the numbers in it and which of them are pull requests. No title, no text, no person and no owner is printed or saved.

It uses the copy step's own way of sending a request, which can only send a GET. The output is saved as
logs/probe-of-the-real-listing.txt. (It was first saved as logs/live-probe.txt. The run script moves files named
live-*.txt out of the way when it starts, so the next real run moved it. It was copied back under this name.)
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)
PARTICIPANT = os.path.abspath(os.path.join(ATTEMPT, "..", "..", ".."))
REPO = os.path.dirname(PARTICIPANT)
sys.path.insert(0, os.path.join(PARTICIPANT, "skills", "github-next-work"))
import sync  # noqa: E402

ALLOWLIST = os.path.join(REPO, "local-data", "github-add-comment", "allowlist.json")
WAYS = (("as the copy step asks: state=all, sort=created, direction=asc, per_page=100", {"state": "all", "sort": "created", "direction": "asc", "per_page": "100"}),
        ("state=all, per_page=100, and no sort given", {"state": "all", "per_page": "100"}),
        ("state=all, sort=created, direction=asc, per_page=100, with one second's wait before each", {"state": "all", "sort": "created", "direction": "asc", "per_page": "100"}))


def main():
    if len(sys.argv) > 1:
        print("STOPPED: this script takes no words on the command line. Nothing was run.")
        return 1
    try:
        full = sync.full_name(ALLOWLIST, "gtq-sandbox")
        conn, secrets = sync.make_live()
    except sync.Refused as refusal:
        print("STOPPED: %s. Nothing was run." % refusal)
        return 1
    if subprocess.run(["git", "-C", REPO, "check-ignore", "-q", os.path.join("local-data", "github-add-comment", "allowlist.json")]).returncode != 0:
        print("STOPPED: Git does not ignore the allowlist. Nothing was run.")
        return 1
    out = ["A LOOK at how GitHub lists the issues of [owner]/gtq-sandbox. Reads only. Numbers only: no title, text, person or owner.",
           "Each line is one answer: how many it held, then the numbers, with p after a pull request and c after a closed one.", ""]
    try:
        for label, params in WAYS:
            out.append(label)
            for attempt in range(1, 3):
                if "wait" in label:
                    time.sleep(1)
                status, body = conn.get("/repos/%s/issues" % full, dict(params, page="1"))
                if status != 200 or not isinstance(body, list):
                    out.append("  answer %d: status %s, and not a list" % (attempt, status))
                    continue
                rows = ["%s%s%s" % (row.get("number"), "p" if isinstance(row, dict) and "pull_request" in row else "", "c" if isinstance(row, dict) and row.get("state") == "closed" else "") for row in body]
                out.append("  answer %d: status 200, %d of them: %s" % (attempt, len(rows), " ".join(rows) or "(none)"))
            out.append("")
        status, body = conn.get("/repos/%s/pulls" % full, {"state": "all", "per_page": "100"})
        out.append("The list of pull requests, asked for by itself: status %s%s" % (status, ", numbers %s" % " ".join(str(row.get("number")) for row in body if isinstance(row, dict)) if status == 200 and isinstance(body, list) else ""))
    except sync.Refused as refusal:
        out.append("STOPPED: %s." % refusal)
    kinds = sorted(set("%s%s" % (method, " with a body" if body else "") for method, _, body in conn.sent))
    out += ["", "Requests sent: %d. Kinds, read back from each request as it was built: %s." % (len(conn.sent), ", ".join(kinds))]
    text = "\n".join(out)
    owner = full.split("/", 1)[0]
    if any(secret and secret in text for secret in secrets) or owner.lower() in text.replace("[owner]", "").lower():
        print("STOPPED: the token or the owner's name was found in the output, so it was not shown or saved.")
        return 1
    print(text)
    with open(os.path.join(ATTEMPT, "logs", "probe-of-the-real-listing.txt"), "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print("\nSaved as logs/probe-of-the-real-listing.txt. This only read. Tell the assistant: done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
