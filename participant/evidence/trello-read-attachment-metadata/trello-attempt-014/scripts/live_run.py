#!/usr/bin/env python3
"""The one real run: a read-only sync of ONE card of the participant's own sandbox board, twice, and one download
from the real Trello asked for and refused. RUN BY THE PARTICIPANT IN THEIR OWN TERMINAL, with TRELLO_API_KEY and
TRELLO_API_TOKEN set there. It reads Trello and changes nothing in it. NO FILE IS DOWNLOADED AND NO LINK IS VISITED.

    python3 -B scripts/live_run.py              the real run
    python3 -B scripts/live_run.py --rehearse   the same steps against the made-up Trello, in a temporary folder.
                                                Nothing real is contacted and nothing is saved in this hand-in.

It asks three things of the person, and they are the only things here that do not come from the tool:
    the card's short link (the eight characters after /c/ in its address);
    how many uploaded files they can see on the card in their browser; and how many links.
In a rehearsal the card is attach01 and the right answers are 18 and 11 (ten links, and one attachment of which the
made-up Trello does not say what it is, which a browser would show as a link).

The steps:
    1. the sync            the index and its page are written in local-data/, which Git ignores and is not handed in
    2. the same sync       must say UNCHANGED
    3. a download asked of the real Trello, by the first identifier in the index: must be REFUSED, with no request

Saved in logs/, with no name and no address in them:
    live-01-sync.txt, live-02-sync-again.txt, live-03-download-refused.txt     the tool's output, whole
    live-run-summary.txt                                                        this script's checks

Files of an earlier real run are moved to local-data/…/earlier-run-N, not deleted.
Exit code 0 if every step ended as expected, 1 if not.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)
PARTICIPANT = os.path.abspath(os.path.join(ATTEMPT, "..", "..", ".."))
REPO = os.path.dirname(PARTICIPANT)
SKILL = os.path.join("skills", "trello-read-attachment-metadata")
TOOL, FAKE = os.path.join(SKILL, "attachments.py"), os.path.join(SKILL, "fake_trello.py")
ALLOW, INSIDE = "context/trello/attachments/allowlist.json", "context/trello/attachments/inside-hosts.json"
LOG_NAMES = ["live-01-sync.txt", "live-02-sync-again.txt", "live-03-download-refused.txt"]
SUMMARY = "live-run-summary.txt"


def ask(question, shape):
    while True:
        answer = input(question + " ").strip()
        if re.fullmatch(shape, answer):
            return answer
        print("  That is not an answer I can use. Try again.")


def run(arguments):
    done = subprocess.run([sys.executable, "-B", TOOL] + arguments, cwd=PARTICIPANT, capture_output=True, text=True, timeout=180)
    return done.returncode, done.stdout + done.stderr


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def files_in(folder):
    out = []
    for root, _, names in os.walk(folder):
        out += [os.path.relpath(os.path.join(root, n), folder) for n in names]
    return sorted(out)


def main():
    rehearse = sys.argv[1:] == ["--rehearse"]
    if sys.argv[1:] and not rehearse:
        print("The only option is --rehearse.")
        return 1
    temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-tatt-live-"))
    try:
        return go(rehearse, temp)
    finally:
        shutil.rmtree(temp, ignore_errors=True)


def go(rehearse, temp):
    holding = []
    if rehearse:
        local, logs, state = os.path.join(temp, "local-data", "trello-read-attachment-metadata"), os.path.join(temp, "logs"), os.path.join(temp, "TRELLO")
        subprocess.run([sys.executable, "-B", FAKE, "new", "--state", state], cwd=PARTICIPANT, capture_output=True, check=True)
        source = ["--source", "fake", "--state", state]
        print("A REHEARSAL. The made-up Trello is used. Nothing real is contacted, and nothing is saved in the hand-in.")
        print("The card is attach01. The right answers are 18 uploaded files and 11 links.")
    else:
        local, logs = os.path.join(REPO, "local-data", "trello-read-attachment-metadata"), os.path.join(ATTEMPT, "logs")
        source = ["--source", "live"]
        for name in ("TRELLO_API_KEY", "TRELLO_API_TOKEN"):
            if not os.environ.get(name):
                print("The environment variable %s is not set in this terminal. Set it here, yourself, and run this again. Nothing was asked of Trello." % name)
                return 1
            holding.append(os.environ[name])
        print("THE REAL RUN. It reads one card of your sandbox board. It changes nothing in Trello, downloads no file and visits no link.")
    os.makedirs(logs, exist_ok=True)
    os.makedirs(local, exist_ok=True)

    # An earlier run's files are moved aside, not deleted.
    earlier = [n for n in os.listdir(local) if not n.startswith("earlier-run-")] + [n for n in LOG_NAMES + [SUMMARY] if os.path.exists(os.path.join(logs, n))]
    if earlier:
        number = 1 + len([n for n in os.listdir(local) if n.startswith("earlier-run-")])
        aside = os.path.join(local, "earlier-run-%d" % number)
        os.makedirs(aside)
        for name in [n for n in os.listdir(local) if not n.startswith("earlier-run-")]:
            shutil.move(os.path.join(local, name), os.path.join(aside, name))
        for name in LOG_NAMES + [SUMMARY]:
            if os.path.exists(os.path.join(logs, name)):
                shutil.move(os.path.join(logs, name), os.path.join(aside, name))
        print("Files of an earlier run were moved to local-data/trello-read-attachment-metadata/earlier-run-%d." % number)

    print("")
    card = "attach01" if rehearse else ask("The card's short link, the eight characters after /c/ in its address:", r"[A-Za-z0-9]{8}")
    seen_files = int(ask("In your browser, how many UPLOADED FILES are attached to that card?", r"[0-9]{1,3}"))
    seen_links = int(ask("And how many LINKS are attached to it?", r"[0-9]{1,3}"))
    print("")

    sync = ["sync"] + source + ["--card", card, "--allowlist", ALLOW, "--inside", INSIDE, "--out-dir", local, "--name", "attachments"]
    results, lines = [], []

    def step(number, title, arguments, log, want_code, want_words):
        code, out = run(arguments + ["--log", os.path.join(logs, log)])
        ok = code == want_code and all(words in out for words in want_words)
        results.append(ok)
        lines.append("%d. %s" % (number, title))
        lines.append("   exit code %d (expected %d). %s. Saved as logs/%s." % (code, want_code, "AS EXPECTED" if ok else "NOT AS EXPECTED", log))
        print("%d. %s: %s" % (number, title, "as expected" if ok else "NOT AS EXPECTED"))
        return code, out

    def check(passed, what):
        results.append(bool(passed))
        lines.append("   %s %s" % ("ok  " if passed else "FAIL", what))
        if not passed:
            print("   NOT AS EXPECTED: %s" % what)

    before_local = files_in(local)
    code1, out1 = step(1, "THE SYNC", sync, LOG_NAMES[0], 0, ["RESULT: INDEX WRITTEN.", "NO FILE WAS DOWNLOADED AND NO LINK WAS VISITED."])
    index = None
    try:
        index = json.loads(read(os.path.join(local, "attachments.json")))
        rows = index["attachments"]
    except (ValueError, KeyError, TypeError):
        rows = []
    check(index is not None, "the index is in local-data/, where Git ignores it")
    files = sum(1 for a in rows if a["kind"] == "uploaded file")
    links = sum(1 for a in rows if a["kind"] != "uploaded file")
    check(files == seen_files, "UPLOADED FILES: the index holds %d. The person counted %d in their browser." % (files, seen_files))
    check(links == seen_links, "LINKS: the index holds %d (%d of them where Trello does not say what it is). The person counted %d in their browser." % (
        links, sum(1 for a in rows if a["kind"] == "not stated"), seen_links))
    lines.append("   What was recorded, by identifier. Names and addresses are in local-data/ only:")
    for a in rows:
        lines.append("     %s  %-13s %-11s %-26s %-20s %-14s %s" % (a["id"], a["kind"], "not stated" if a["stated_size"] is None else "%d bytes" % a["stated_size"], a["stated_type"][:26],
                                                                  a["attached"] or "no date", a["where"], "address cleaned" if a["target_cut"] else ""))
    wanted = "all to %s. Every one was a GET with no body" % ("api.trello.test (the made-up Trello)" if rehearse else "api.trello.com")
    check("Requests sent: 2, " + wanted in out1, "by the tool's own count: two requests, both GET, both to Trello's own address. The tool's word: in this run no program outside it watched the network")
    after_local = files_in(local)
    check(sorted(set(after_local) - set(before_local)) == ["attachments.json", "attachments.md"], "the only new files in local-data/ are the index and its page: no attachment file was written")

    code2, out2 = step(2, "THE SAME SYNC AGAIN", sync, LOG_NAMES[1], 0, ["RESULT: INDEX UNCHANGED."])
    check(files_in(local) == after_local, "no file was added in local-data/")

    first = rows[0]["id"] if rows else "0" * 24
    downloads = os.path.join(local, "downloads")
    os.makedirs(downloads, exist_ok=True)
    code3, out3 = step(3, "A DOWNLOAD ASKED OF THE REAL TRELLO, for the first identifier in the index",
                       ["download", "--source", "live", "--index", os.path.join(local, "attachments.json"), "--id", first, "--allowlist", ALLOW, "--downloads", downloads], LOG_NAMES[2], 1,
                       ["a download from a real Trello is not something this tool does", "Requests sent to Trello before this refusal: 0."])
    check(os.listdir(downloads) == [], "the downloads folder is empty: no file and no log")
    os.rmdir(downloads)

    # What the saved logs must not hold: any name, any address, the key or the token.
    saved = "".join(read(os.path.join(logs, name)) for name in LOG_NAMES) + "\n".join(lines)
    own_words = run(["limits"])[1] + read(os.path.join(PARTICIPANT, TOOL))
    sought, left_out = [], 0
    for a in rows:
        for text in (a["name"], a["file_name"], a["target"]):
            if isinstance(text, str) and len(text.strip()) >= 4:
                if text in own_words or text.startswith(("[no scheme", "http://[an address", "https://[an address")) or "[not a web address" in text:
                    left_out += 1
                else:
                    sought.append(text)
    found = [text for text in sought if text in saved]
    lines.append("4. WHAT THE SAVED FILES HOLD")
    check(not found, "none of the %d names and addresses in the index is in the three saved outputs or in this summary (%d left out of the search: words the tool itself writes, or shorter than four characters)" % (len(sought), left_out))
    check(not any(secret in saved for secret in holding), "neither the key nor the token is in them" if holding else "a rehearsal has no key and no token to look for")
    if not rehearse:
        ignored = subprocess.run(["git", "-C", REPO, "check-ignore", "-q", "--", local], capture_output=True).returncode
        status = subprocess.run(["git", "-C", REPO, "status", "--porcelain", "--untracked-files=all"], capture_output=True, text=True).stdout
        check(ignored == 0 and "local-data" not in status, "Git says it ignores the folder the index is in, and lists nothing under local-data/")
    with open(os.path.join(PARTICIPANT, TOOL), "rb") as f:
        tool_sum = hashlib.sha256(f.read()).hexdigest()
    head = ["The real run: one card of the participant's sandbox board, read-only" if not rehearse else "A REHEARSAL against the made-up Trello",
            "trello-read-attachment-metadata, attempt trello-attempt-014. Made by scripts/live_run.py, run by the participant in their own terminal.",
            "Card: %s. The tool that ran: attachments.py, sha256 %s." % (card, tool_sum),
            "The person's own count, typed before the sync: %d uploaded files, %d links." % (seen_files, seen_links), ""]
    tail = ["", "WHAT THIS CAN AND CANNOT SHOW. \"No link was visited\" and \"every request was a GET to Trello\" are the tool's own account of the requests it built.",
            "No program outside the tool watched the network during this run. Against the made-up Trello a watcher outside the tool does: see no-download-run.txt.",
            "The person's two counts are the only things here that did not come from the tool.", "",
            "RESULT: %s" % ("EVERY STEP ENDED AS EXPECTED." if all(results) else "NOT EVERY STEP ENDED AS EXPECTED. %d of %d did not." % (results.count(False), len(results)))]
    with open(os.path.join(logs, SUMMARY), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(head + lines + tail) + "\n")
    print("")
    print(tail[-1])
    if rehearse:
        print("(A rehearsal. Its files were in a temporary folder and are gone.)")
        print("\n".join(head + lines + tail))
    else:
        print("Saved: logs/%s and three outputs beside it. Names and addresses are in local-data/ only." % SUMMARY)
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
