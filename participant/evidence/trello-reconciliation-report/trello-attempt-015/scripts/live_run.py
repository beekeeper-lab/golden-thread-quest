#!/usr/bin/env python3
"""The one real run: the participant's own sandbox board, read-only. RUN BY THE PARTICIPANT IN THEIR OWN TERMINAL,
with TRELLO_API_KEY and TRELLO_API_TOKEN set there. The tool reads Trello and changes nothing in it.

    python3 -B scripts/live_run.py              the real run
    python3 -B scripts/live_run.py --rehearse   the same steps against the made-up Trello, in a temporary folder.
                                                Nothing real is contacted and nothing is saved in this hand-in.

THE ONE CHANGE ON THE BOARD IS MADE BY THE PERSON, BY HAND, IN THEIR BROWSER: half way through, the script stops and
asks them to move one card to another list. That is what the second half then has to find, by the card's identifier.

It asks two things of the person, and they are the only things here that do not come from the tool:
    how many cards they can see on the board in their browser, not counting archived ones;
    the short link of the card they moved (the eight characters after /c/ in its address).
In a rehearsal the script moves a made-up card itself, and the right answers are 25 and recon007.

The steps:
    1. snapshot   local records are made from the board as it is                        (local-data/, not handed in)
    2. fetch, and the report: nothing has moved yet
       ... the person moves one card ...
    3. fetch again, and the report again: one record is moved, and it is the card the person named
    4. the same report once more: unchanged, byte for byte

Saved in logs/, with identifiers only: live-01-… to live-06-… (the tool's output, whole) and live-run-summary.txt.
Saved in participant/context/trello/reconciliation/: report-sandbox.md, history-sandbox.json, fetch-log-sandbox.txt.
The records and the answers stay in local-data/. Files of an earlier real run are moved aside, not deleted.
Exit code 0 if every step ended as expected, 1 if not.
"""
import datetime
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
SKILL = os.path.join("skills", "trello-reconciliation-report")
FETCH, REPORT, FAKE = os.path.join(SKILL, "fetch.py"), os.path.join(SKILL, "report.py"), os.path.join(SKILL, "fake_trello.py")
OUT = os.path.join("context", "trello", "reconciliation")
ALLOW = os.path.join(OUT, "allowlist.json")
SANDBOX_BOARD = "6afdf376f8b9111df7e27f99"          # the participant's own sandbox board, as in the allowlist
LOG_NAMES = ["live-01-snapshot.txt", "live-02-fetch.txt", "live-03-report.txt", "live-04-fetch-after-the-move.txt", "live-05-report-after-the-move.txt", "live-06-report-again.txt"]
SUMMARY = "live-run-summary.txt"
STATES = ("mapped", "moved", "archived", "missing", "stale", "failed")
sys.path.insert(0, os.path.join(PARTICIPANT, SKILL))


def ask(question, shape):
    while True:
        answer = input(question + " ").strip()
        if re.fullmatch(shape, answer):
            return answer
        print("  That is not an answer I can use. Try again.")


def run(tool, arguments):
    done = subprocess.run([sys.executable, "-B", tool] + arguments, cwd=PARTICIPANT, capture_output=True, text=True, timeout=600)
    return done.returncode, done.stdout + done.stderr


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def counts_in(output):
    return {s: int(found.group(1)) if found else None for s in STATES for found in [re.search(r"^  %s +([0-9]+)$" % s, output, re.M)]}


def rows_of(page):
    out, state = {}, None
    for line in page.split("\n"):
        if line == "## Mapped":
            state = "mapped"
        found = re.match(r"### ([a-z]+): [0-9]+$", line)
        if found:
            state = found.group(1)
        if line.startswith("## Trend"):
            state = None
        found = re.match(r"\| ([0-9]+) \| `([0-9a-f]{24})` \| `([A-Za-z0-9]{8})` \|", line)
        if found and state:
            out[found.group(3)] = (state, [cell.strip() for cell in line.strip("|").split("|")])
    return out


def main():
    rehearse = sys.argv[1:] == ["--rehearse"]
    if sys.argv[1:] and not rehearse:
        print("The only option is --rehearse.")
        return 1
    temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-trec-live-"))
    try:
        return go(rehearse, temp)
    finally:
        shutil.rmtree(temp, ignore_errors=True)


def go(rehearse, temp):
    holding = []
    if rehearse:
        import fake_trello
        local, logs, state, shown = os.path.join(temp, "local-data"), os.path.join(temp, "logs"), os.path.join(temp, "TRELLO"), os.path.join(temp, "context")
        os.makedirs(shown)
        subprocess.run([sys.executable, "-B", FAKE, "new", "--state", state, "--records", os.path.join(temp, "unused.json")], cwd=PARTICIPANT, capture_output=True, check=True)
        source, board, rules = ["--source", "fake", "--state", state], fake_trello.B1, os.path.join(OUT, "rules-demo.json")
        print("A REHEARSAL. The made-up Trello is used. Nothing real is contacted, and nothing is saved in the hand-in.")
        print("The right answers are 25 cards, and recon007 for the card that was moved (the script moves it itself).")
    else:
        local, logs, shown = os.path.join(REPO, "local-data", "trello-reconciliation-report"), os.path.join(ATTEMPT, "logs"), os.path.join(PARTICIPANT, OUT)
        source, board, rules = ["--source", "live"], SANDBOX_BOARD, os.path.join(OUT, "rules-sandbox.json")
        for name in ("TRELLO_API_KEY", "TRELLO_API_TOKEN"):
            if not os.environ.get(name):
                print("The environment variable %s is not set in this terminal. Set it here, yourself, and run this again. Nothing was asked of Trello." % name)
                return 1
            holding.append(os.environ[name])
        print("THE REAL RUN. The tool reads your sandbox board and changes nothing in Trello. Half way through you will be asked to move one card by hand.")
    os.makedirs(logs, exist_ok=True)
    os.makedirs(local, exist_ok=True)
    records, answers = os.path.join(local, "records.json"), os.path.join(local, "answers.json")
    page, history, flog = (os.path.join(shown, n) for n in ("report-sandbox.md", "history-sandbox.json", "fetch-log-sandbox.txt"))

    # An earlier run's files are moved aside, not deleted.
    old = ([os.path.join(local, n) for n in os.listdir(local) if not n.startswith("earlier-run-")] + [p for p in (page, history, flog) if os.path.exists(p)]
           + [os.path.join(logs, n) for n in LOG_NAMES + [SUMMARY] if os.path.exists(os.path.join(logs, n))])
    if old:
        aside = os.path.join(local, "earlier-run-%d" % (1 + len([n for n in os.listdir(local) if n.startswith("earlier-run-")])))
        os.makedirs(aside)
        for path in old:
            shutil.move(path, os.path.join(aside, os.path.basename(path)))
        print("Files of an earlier run were moved to %s." % os.path.relpath(aside, REPO if not rehearse else temp))

    print("")
    seen_cards = int(ask("In your browser, how many cards are on the board, NOT counting archived ones?", r"[0-9]{1,4}"))
    print("")
    results, lines = [], []

    def step(number, title, tool, arguments, want_code, want_words):
        log = LOG_NAMES[number - 1]
        code, out = run(tool, arguments + ["--log", os.path.join(logs, log)])
        ok = code == want_code and all(words in out for words in want_words)
        results.append(ok)
        lines.append("%d. %s" % (number, title))
        lines.append("   exit code %d (expected %d). %s. Saved as logs/%s." % (code, want_code, "AS EXPECTED" if ok else "NOT AS EXPECTED", log))
        print("%d. %s: %s" % (number, title, "as expected" if ok else "NOT AS EXPECTED"))
        return out

    def check(passed, what):
        results.append(bool(passed))
        lines.append("   %s %s" % ("ok  " if passed else "FAIL", what))
        if not passed:
            print("   NOT AS EXPECTED: %s" % what)

    def now_after(path):
        """This computer's clock, in UTC, and never earlier than the time the answers say Trello was asked."""
        clock = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        try:
            return max(clock, json.loads(read(path))["fetched_at"])
        except (ValueError, KeyError, TypeError):
            return clock

    fetch = ["fetch"] + source + ["--records", records, "--allowlist", ALLOW, "--out", answers, "--fetch-log", flog]

    def report(now):
        return ["report", "--records", records, "--answers", answers, "--rules", rules, "--now", now, "--out", page, "--fetch-log", flog, "--history", history]

    step(1, "THE SNAPSHOT: local records made from the board as it is", FETCH, ["snapshot"] + source + ["--board", board, "--allowlist", ALLOW, "--out", records], 0, ["RESULT: RECORDS WRITTEN."])
    try:
        recs = json.loads(read(records))["records"]
    except (ValueError, KeyError, TypeError):
        recs = []
    total, open_cards = len(recs), sum(1 for r in recs if not r["archived"])
    check(open_cards == seen_cards, "CARDS NOT ARCHIVED: the records hold %d. The person counted %d in their browser." % (open_cards, seen_cards))
    lines.append("   Records: %d in all, %d of them archived." % (total, total - open_cards))
    records_sum = sha(records) if recs else ""

    step(2, "THE FETCH: each record's card asked for by its identifier", FETCH, fetch, 0, ["RESULT: ANSWERS WRITTEN.", "Every one that was sent was a GET with no body"])
    now1 = now_after(answers)
    out = step(3, "THE REPORT, before anything was moved", REPORT, report(now1), 0, ["RESULT: REPORT WRITTEN.", "THE COUNTS SUM TO THE TOTAL"])
    before = counts_in(out)
    check(before["moved"] == before["missing"] == before["stale"] == before["failed"] == 0 and before["mapped"] == open_cards and before["archived"] == total - open_cards,
          "straight after the snapshot nothing has moved: %s. Mapped is the number of cards not archived, and archived is the rest." % ", ".join("%s %s" % (s, before[s]) for s in STATES))
    check(sum(v for v in before.values() if v is not None) == total, "the counts sum to the %d records" % total)

    print("")
    shorts = sorted(r["short"] for r in recs if not r["archived"])
    if rehearse:
        net = fake_trello.FakeTrello.open(state)
        net.state["cards"][fake_trello.cid(7)]["idList"] = fake_trello.lid(2)
        net.save()
        print("(Rehearsal: the script has moved the made-up card recon007 from Backlog to Doing.)")
    else:
        print("NOW, IN YOUR BROWSER: move ONE card to another list on the same board. Any card that is not archived. Then come back here.")
    while True:
        moved = ask("The short link of the card you moved, the eight characters after /c/ in its address:", r"[A-Za-z0-9]{8}")
        if moved in shorts:
            break
        print("  That is not the short link of a card in the records that is not archived. Look at the card's address and try again.")
    print("")

    step(4, "THE FETCH, after the person moved one card", FETCH, fetch, 0, ["RESULT: ANSWERS WRITTEN.", "Every one that was sent was a GET with no body"])
    check(recs and sha(records) == records_sum, "the records file has the checksum it had: the records were not refreshed in between")
    now2 = now_after(answers)
    out = step(5, "THE REPORT, after the move", REPORT, report(now2), 0, ["RESULT: REPORT WRITTEN.", "THE COUNTS SUM TO THE TOTAL"])
    after = counts_in(out)
    rows = rows_of(read(page))
    moved_rows = sorted(short for short, (state_, _) in rows.items() if state_ == "moved")
    check(after["moved"] == 1 and moved_rows == [moved], "ONE RECORD IS MOVED, AND IT IS THE CARD THE PERSON NAMED: the report's moved records are %s; the person typed %s" % (moved_rows or "none", moved))
    check(after["mapped"] == open_cards - 1 and after["archived"] == before["archived"] and after["missing"] == after["stale"] == after["failed"] == 0 and sum(v for v in after.values() if v is not None) == total,
          "the rest is as it was: %s. The counts sum to %d." % (", ".join("%s %s" % (s, after[s]) for s in STATES), total))
    if moved in rows and rows[moved][0] == "moved":
        lines.append("   The moved record's row: %s" % " | ".join(rows[moved][1][:4]))
        check("the same card, found by its identifier, is now in another list" in rows[moved][1][3], "its reason says it was found by its identifier, in another list, and names both lists by identifier")
    first_sum = sha(page) if os.path.exists(page) else ""
    out = step(6, "THE SAME REPORT ONCE MORE", REPORT, report(now2), 0, ["RESULT: REPORT UNCHANGED"])
    check(first_sum and sha(page) == first_sum, "the report has the same checksum as before: %s" % first_sum[:16])
    trend = [line for line in read(page).split("## Trend")[-1].split("\n") if line.startswith("| 20")]
    check(len(trend) == 2, "the report's trend has two lines: before the move and after it")

    saved = "".join(read(os.path.join(logs, n)) for n in LOG_NAMES) + read(page) + read(history) + read(flog) + "\n".join(lines)
    lines.append("7. WHAT THE SAVED FILES HOLD")
    check(not any(secret in saved for secret in holding), "neither the key nor the token is in the six outputs, the report, the history, the fetch log or this summary" if holding else "a rehearsal has no key and no token to look for")
    names = sorted(set(re.findall(r"`[0-9a-f]{24}` \(([^()|]+)\)", read(page))) | set(re.findall(r"is named `([^`]+)`", read(page))))
    allowed = set(json.loads(read(os.path.join(PARTICIPANT, rules)))["list_names_to_show"])
    check(set(names) <= allowed and "title" not in read(records) and "name" not in read(records),
          "the only names in the report are list names a person wrote in the rules file (%s), and the records hold no title" % (", ".join(n for n in names if n in allowed) or "none shown"))
    if not rehearse:
        ignored = subprocess.run(["git", "-C", REPO, "check-ignore", "-q", "--", local], capture_output=True).returncode
        status = subprocess.run(["git", "-C", REPO, "status", "--porcelain", "--untracked-files=all"], capture_output=True, text=True)
        check(ignored == 0 and status.returncode == 0 and "local-data" not in status.stdout, "Git says it ignores the folder the records and the answers are in, and lists nothing under local-data/")
    head = ["The real run: the participant's sandbox board, read-only, with one card moved by hand half way through" if not rehearse else "A REHEARSAL against the made-up Trello",
            "trello-reconciliation-report, attempt trello-attempt-015. Made by scripts/live_run.py%s." % ("" if rehearse else ", run by the participant in their own terminal"),
            "The tools that ran: fetch.py sha256 %s; report.py sha256 %s." % (sha(os.path.join(PARTICIPANT, FETCH)), sha(os.path.join(PARTICIPANT, REPORT))),
            "The person's own count, typed before the snapshot: %d cards not archived. The card they said they moved: %s." % (seen_cards, moved), ""]
    tail = ["", "WHAT THIS CAN AND CANNOT SHOW. That every request was a GET is the tool's own account of the requests it built: no program outside the tool watched the network",
            "during this run. The person's count and the card they named are the only things here that did not come from the tool.",
            "In this run no record was missing, stale or failed (the checks above would have said so). Those states are shown on the made-up board only.", "",
            "RESULT: %s" % ("EVERY STEP ENDED AS EXPECTED." if all(results) else "NOT EVERY STEP ENDED AS EXPECTED. %d of %d did not." % (results.count(False), len(results)))]
    with open(os.path.join(logs, SUMMARY), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(head + lines + tail) + "\n")
    print("")
    print(tail[-1])
    if rehearse:
        print("(A rehearsal. Its files were in a temporary folder and are gone.)")
        print("\n".join(head + lines + tail))
    else:
        print("Saved: logs/%s and six outputs beside it, and the report in participant/context/trello/reconciliation/report-sandbox.md." % SUMMARY)
        print("You may move the card back where it was. The run is over, and nothing reads the board again.")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
