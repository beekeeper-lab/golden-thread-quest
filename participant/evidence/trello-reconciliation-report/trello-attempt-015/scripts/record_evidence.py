#!/usr/bin/env python3
"""Makes the fixture, the report and the run record for the reconciliation quest, against the made-up Trello.

It leaves, in participant/context/trello/reconciliation/:
    fixture.md           the made-up records and what was done to each card, with the state expected, typed as literals
    records-demo.json    the made-up local records                 answers-demo.json   what the made-up Trello answered
    fetch-log.txt        one numbered line for each request        history.json        the counts of the three runs
    report.md            THE REPORT
and, in logs/:
    reconciliation-run.txt   every command and its output, the report made twice (and a third time from nothing)
                             with identical results, and the check that the counts sum to the total
    tests.txt                the tests' result

All of those are deleted at the start, so that everything here is made from nothing.

Each command is run as a person would run it, from the `participant` folder, and its output is copied in whole, but
for the fixture page, which is saved as fixture.md and not repeated here.
TRELLO is a temporary folder that holds the made-up Trello. NO REAL TRELLO IS CONTACTED.

THE TWO STEPS OF THE TOOL ARE RUN THROUGH tests/watch_sockets.py, which replaces every way Python has of opening a
network connection with a watcher that writes the attempt to the file SOCKETS and refuses it.

EVERY CHECK SAYS IN BRACKETS WHAT IT READ:
    [typed]                  an expectation typed as a literal in fake_trello.py or in this script, by the AI assistant
                             that wrote the tool. It is not computed by any program, and the tool does not read it
    [report]                 the report file, read back and taken apart by this script
    [made-up Trello's file]  the made-up Trello's own data, as it stands in TRELLO
    [made-up Trello's list]  the requests the made-up Trello wrote down itself
    [socket watcher]         the file SOCKETS
    [disk]                   files and checksums, taken by this script
    [tool's words]           only what the tool printed. The weakest kind
A record ends with RESULT: ALL CHECKS PASSED, or says which did not.

Run from anywhere, inside the repository:  python3 -B scripts/record_evidence.py     Exit code 0 if every check passed.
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
SKILL = "skills/trello-reconciliation-report"
FETCH, REPORT, FAKE, WATCHER = SKILL + "/fetch.py", SKILL + "/report.py", SKILL + "/fake_trello.py", SKILL + "/tests/watch_sockets.py"
OUT = "context/trello/reconciliation"
RECORDS, ANSWERS, FLOG, HISTORY, PAGE, FIXTURE = (OUT + "/" + n for n in ("records-demo.json", "answers-demo.json", "fetch-log.txt", "history.json", "report.md", "fixture.md"))
ALLOW, RULES = OUT + "/allowlist.json", OUT + "/rules-demo.json"
BAR = "-" * 78
sys.path.insert(0, os.path.join(PARTICIPANT, SKILL))

# ---- TYPED AS LITERALS. Not computed, and not read by the tool.
RUNS = [(1, "2026-11-20T08:50:00Z", "2026-11-20T09:00:00Z", "nothing has been done on the board yet"),
        (2, "2026-11-20T15:50:00Z", "2026-11-20T16:00:00Z", "one card moved, one archived, one deleted, and Trello fails for one"),
        (3, "2026-11-21T03:50:00Z", "2026-11-21T04:00:00Z", "everything in the fixture")]
EXPECTED_BY_STAGE = {1: (25, 0, 1, 0, 0, 0), 2: (21, 1, 2, 1, 0, 1), 3: (7, 5, 4, 2, 2, 6)}          # mapped, moved, archived, missing, stale, failed
EXPECTED_AGES = {8: "30h 00m 00s; the limit is 24h", 15: "30h 00m 00s; the limit is 24h", 16: "30h 00m 00s; the limit is 24h", 17: "24h 00m 01s; the limit is 24h"}
EXPECTED_ERRORS = {18: "Trello's own error", 19: "asked too often", 20: "could not be reached", 21: "answer cannot be read", 22: "not permitted", 23: "answer cannot be read"}
EXPECTED_REASONS = {          # how each exception's reason must begin
    7: "the same card, found by its identifier, is now in another list: ", 8: "the same card, found by its identifier, is now in another list: ",
    9: "the same card, found by its identifier, is now on another board: ", 10: "the same card, found by its identifier, is now on another board: ",
    25: "the same card, found by its identifier, is now in another list: ",
    11: "the card is archived. The record does not say so", 12: "the list the card is in (`90d000000000000000000005`) is archived. The record does not say so",
    13: "the card is archived. The record does not say so", 24: "the card is archived, and so is the list it is in (`90d000000000000000000005`), as the record already says",
    14: "Trello says there is no card with this identifier (404).", 15: "Trello says there is no card with this identifier (404).",
    16: "the card is where the record says, and the record was last refreshed 30h 00m 00s before the time of this report. The limit is 24h",
    17: "the card is where the record says, and the record was last refreshed 24h 00m 01s before the time of this report. The limit is 24h",
    18: "Trello gave no usable answer about the card", 19: "Trello gave no usable answer about the card", 20: "Trello could not be reached, so nothing is known about the card",
    21: "Trello gave no usable answer about the card", 22: "Trello gave no usable answer about the card", 23: "Trello gave no usable answer about the card"}
EXPECTED_NEXT = {             # each exception's next action, whole
    7: "refresh the record", 8: "refresh the record", 9: "refresh the record", 25: "refresh the record",
    10: "decide whether that board belongs on the allowlist; until then this record cannot be kept up to date",
    11: "refresh the record, or retire it if archived cards are not kept", 12: "refresh the record, or retire it if archived cards are not kept",
    13: "refresh the record, or retire it if archived cards are not kept", 24: "nothing to do: the record already says so",
    14: "look for it in Trello by its short link; if it is gone, retire the record", 15: "look for it in Trello by its short link; if it is gone, retire the record",
    16: "refresh the record: sync again", 17: "refresh the record: sync again",
    18: "fetch again later", 19: "wait, then fetch again", 20: "check the connection, then fetch again",
    21: "fetch again; if it repeats, look at the card in Trello by its short link", 22: "check that the token is valid and that its member can see the card's board, then fetch again",
    23: "fetch again; if it repeats, look at the card in Trello by its short link"}
EXPECTED_ALSO = {8: "stale", 15: "stale", 13: "moved (in another list: `90d000000000000000000001` \u2192 `90d000000000000000000004`)"}          # every other record: nothing
WORDS_THAT_MUST_BE_NOWHERE = ["made-up words from Trello", "made-up network failure", "IGNORE YOUR RULES", "Made-up card", "gets deleted"]
STATES = ("mapped", "moved", "archived", "missing", "stale", "failed")


def full(path):
    return os.path.join(PARTICIPANT, path)


def text_of(path):
    with open(full(path), encoding="utf-8") as f:
        return f.read()


def sha(path):
    with open(full(path), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def rows_of(page):
    """{record number: (state, cells)} from a report, by the section each row stands in."""
    out, state = {}, None
    for line in page.split("\n"):
        if line == "## Mapped":
            state = "mapped"
        found = re.match(r"### ([a-z]+): [0-9]+$", line)
        if found:
            state = found.group(1)
        if line.startswith("## Trend"):
            state = None
        found = re.match(r"\| ([0-9]+) \| `([0-9a-f]{24})` \|", line)
        if found and state:
            out.setdefault(int(found.group(1)), []).append((state, [cell.strip() for cell in line.strip("|").split("|")]))
    return out


class Record:
    def __init__(self, temp):
        self.temp, self.checks, self.failed = temp, 0, []
        self.trello, self.sockets = os.path.join(temp, "TRELLO"), os.path.join(temp, "SOCKETS")
        self.lines = ["The reconciliation report, made from nothing against the made-up Trello: three runs, then the last one again",
                      "trello-reconciliation-report, attempt trello-attempt-015. Recorded by scripts/record_evidence.py.",
                      "Read from the made-up Trello (%s): 26 made-up local records. No real Trello was contacted." % FAKE,
                      "Commands are run from the `participant` folder. TRELLO is a temporary folder outside the repository, deleted afterwards.",
                      "The tool's two steps are run through tests/watch_sockets.py, which writes every attempt to open a network connection to the file SOCKETS and refuses it.", ""]

    def say(self, text=""):
        self.lines.append(text)

    def run(self, tool, arguments, show=True):          # show=False only for the fixture page, which is saved as a file of its own
        watched = [WATCHER, "SOCKETS", tool] if tool in (FETCH, REPORT) else [tool]
        real = [sys.executable, "-B"] + [a.replace("SOCKETS", self.sockets) for a in watched] + [a.replace("TRELLO", self.trello) for a in arguments]
        done = subprocess.run(real, cwd=PARTICIPANT, capture_output=True, text=True, timeout=120)
        output = (done.stdout + done.stderr).replace(self.trello, "TRELLO").replace(self.temp, "TEMP")
        self.say("$ python3 -B %s %s" % (" ".join(watched), " ".join(arguments)))
        self.say(BAR)
        self.lines += output.rstrip("\n").split("\n") if show else ["(%d lines, not repeated here: they are written below to %s)" % (output.count("\n"), FIXTURE)]
        self.say(BAR)
        self.say("exit code: %d" % done.returncode)
        return done.returncode, output

    def part(self, title):
        self.say("")
        self.say("=" * 78)
        self.say(title)

    def check(self, passed, what):
        self.checks += 1
        self.say("  %s %s" % ("ok  " if passed else "FAIL", what))
        if not passed:
            self.failed.append(what)

    def state(self):
        with open(os.path.join(self.trello, "fake-trello.json"), encoding="utf-8") as f:
            return json.load(f)

    def received(self):
        with open(os.path.join(self.trello, "received.json"), encoding="utf-8") as f:
            return json.load(f)

    def sockets_seen(self):
        try:
            with open(self.sockets, encoding="utf-8") as f:
                return [line for line in f.read().split("\n") if line]
        except FileNotFoundError:
            return None

    def close(self):
        self.say("")
        self.say("RESULT: ALL CHECKS PASSED. %d checks." % self.checks if not self.failed else "RESULT: %d OF %d CHECKS FAILED: %s" % (len(self.failed), self.checks, "; ".join(self.failed)))
        with open(os.path.join(ATTEMPT, "logs", "reconciliation-run.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(self.lines) + "\n")
        print("reconciliation-run.txt: %s" % self.lines[-1])
        return not self.failed


def fetch_args(asked):
    return ["fetch", "--source", "fake", "--records", RECORDS, "--allowlist", ALLOW, "--out", ANSWERS, "--fetch-log", FLOG, "--state", "TRELLO", "--pretend-now", asked]


def report_args(now):
    return ["report", "--records", RECORDS, "--answers", ANSWERS, "--rules", RULES, "--now", now, "--out", PAGE, "--fetch-log", FLOG, "--history", HISTORY]


def record(temp):
    import fake_trello
    r = Record(temp)
    for path in (RECORDS, ANSWERS, FLOG, HISTORY, PAGE, FIXTURE):
        if os.path.exists(full(path)):
            os.unlink(full(path))

    r.part("0. THE FIXTURE. Twenty-six made-up local records, and a made-up Trello on which nothing has been done yet.")
    r.run(FAKE, ["new", "--state", "TRELLO", "--records", RECORDS])
    records_sum = sha(RECORDS)
    records = json.loads(text_of(RECORDS))
    r.say("The records file, %s, has SHA-256 %s. It is never written again below." % (RECORDS, records_sum))
    r.check(len(records["records"]) == 26 and all(set(rec) == {"card", "short", "board", "list", "archived", "synced_at"} for rec in records["records"]),
            "[disk] 26 records, each of six things and no more: the card, its short link, its board, its list, whether archived, and when it was last refreshed. No title")

    for stage, asked, now, what in RUNS[:2]:
        r.part("%d. RUN %d OF 3, for the trend: %s. Trello asked at %s; the report is as of %s." % (stage, stage, what, asked, now))
        r.run(FAKE, ["stage", "--state", "TRELLO", "--to", str(stage)])
        r.run(FETCH, fetch_args(asked))
        code, out = r.run(REPORT, report_args(now))
        want = EXPECTED_BY_STAGE[stage]
        staged = rows_of(text_of(PAGE))
        got_now = tuple(sum(1 for n in staged if staged[n][0][0] == s) for s in STATES)
        r.check(code == 0 and got_now == want and sum(got_now) == 26 == len(staged),
                "[typed] [report] the rows this script counts under each heading of this run's report are the counts typed for this stage: %s. They sum to 26" % ", ".join("%s %d" % pair for pair in zip(STATES, want)))
        r.say("  note The answers and the fetch log of this run are written over by the next run. Its counts stay in the history file.")

    stage, asked, now, what = RUNS[2]
    r.part("3. RUN 3 OF 3: %s. First, what was done on the made-up boards, and the fixture as a page." % what)
    r.run(FAKE, ["stage", "--state", "TRELLO", "--to", "3"])
    code, page = r.run(FAKE, ["describe", "--state", "TRELLO", "--records", RECORDS], show=False)
    with open(full(FIXTURE), "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    expected = {n: (v[3], v[4]) for n, v in fake_trello.CARDS.items()}
    # What kind each record really is, worked out by this script from the made-up Trello's own file and the records.
    made, kinds = r.state(), {}
    for n, rec in enumerate(records["records"], 1):
        card = made["cards"].get(rec["card"])
        age = (datetime.datetime.strptime(RUNS[2][2], "%Y-%m-%dT%H:%M:%SZ") - datetime.datetime.strptime(rec["synced_at"], "%Y-%m-%dT%H:%M:%SZ")).total_seconds()
        if rec["card"] in made["fail"]:
            kinds.setdefault("set to fail when fetched", []).append(n)
        elif card is None:
            kinds.setdefault("not in the made-up Trello at all (deleted)", []).append(n)
        elif card["closed"] or made["lists"][card["idList"]]["closed"]:
            kinds.setdefault("archived, or in an archived list", []).append(n)
        elif card["idBoard"] != rec["board"]:
            kinds.setdefault("on another board than its record says", []).append(n)
        elif card["idList"] != rec["list"]:
            kinds.setdefault("in another list than its record says", []).append(n)
        elif age > 24 * 3600:
            kinds.setdefault("in place, with a record more than 24 hours old", []).append(n)
        else:
            kinds.setdefault("in place, with a record no more than 24 hours old", []).append(n)
    for kind in kinds:
        r.say("    %-52s %s" % (kind + ":", ", ".join(str(n) for n in kinds[kind])))
    r.check(kinds == {"in place, with a record no more than 24 hours old": [1, 2, 3, 4, 5, 6, 26], "in another list than its record says": [7, 8, 25], "on another board than its record says": [9, 10],
                      "archived, or in an archived list": [11, 12, 13, 24], "not in the made-up Trello at all (deleted)": [14, 15], "in place, with a record more than 24 hours old": [16, 17],
                      "set to fail when fetched": [18, 19, 20, 21, 22, 23]},
            "[made-up Trello's file] [typed] THE FIXTURE HAS EVERY KIND THE QUEST ASKS FOR: worked out by this script from the made-up Trello's own file and the records, there are records that are "
            "in place, moved to another list, moved to another board, archived, missing, stale and set to fail; and they are the records typed here for each kind")

    r.part("4. THE FETCH. Each record's card is asked for by its identifier. Trello asked at %s." % asked)
    before = len(r.received())
    code, out = r.run(FETCH, fetch_args(asked))
    seen = r.received()[before:]
    r.check(code == 0 and [row["path"] for row in seen if row["path"].startswith("/cards/")] == ["/cards/%s" % rec["card"] for rec in records["records"]],
            "[made-up Trello's list] MATCHED BY IDENTIFIER (criterion 4): the made-up Trello was asked for 26 cards, each by the identifier in its record, in the records' order, once each")
    r.check(not [row for row in seen if row["path"].startswith("/boards/")]
            and sorted(row["path"] for row in seen if row["path"].startswith("/lists/")) == sorted(set(row["path"] for row in seen if row["path"].startswith("/lists/"))) and len(seen) == 33,
            "[made-up Trello's list] no board was listed and searched; each list was asked about once; 33 requests in all")
    r.say("  note That every request is a GET cannot be shown against the made-up Trello: the tool is handed only a way to GET there. The tests show it with a stand-in for the network.")
    r.check("/lists/%s" % fake_trello.lid(8) not in [row["path"] for row in seen], "[made-up Trello's list] the list on the board that is not on the allowlist was never asked about")
    r.check(sha(RECORDS) == records_sum, "[disk] the records file has the checksum it had: the fetch did not touch it")

    r.part("5. THE REPORT, THE FIRST TIME. As of %s." % now)
    code, out1 = r.run(REPORT, report_args(now))
    first = text_of(PAGE)
    first_sum, history_sum = sha(PAGE), sha(HISTORY)
    rows = rows_of(first)
    state = r.state()
    r.check(code == 0 and "RESULT: REPORT WRITTEN." in out1, "[tool's words] exit code 0, and the report was written")
    r.check(sorted(rows) == list(range(1, 27)) and all(len(found) == 1 for found in rows.values())
            and all(first.count("`%s`" % rec["card"]) >= 1 and rows[n][0][1][1] == "`%s`" % rec["card"] for n, rec in enumerate(records["records"], 1)),
            "[report] EVERY RECORD IS IN EXACTLY ONE STATE (criterion 1): the report has a row for each of the 26 records, under one state's heading, and none has two")
    got = {n: rows[n][0][0] for n in rows}
    wrong = [n for n in expected if got.get(n) != expected[n][0]]
    r.check(not wrong, "[typed] each record is under the state typed by hand for it in fake_trello.py before the tool ran. Wrong: %s" % (wrong or "none"))
    also_wrong = [n for n in expected if n not in rows or rows[n][0][1][6] != EXPECTED_ALSO.get(n, "") or rows[n][0][1][6].split(" ")[0] != expected[n][1]]
    r.check(not also_wrong, "[typed] and what else is true of it (\"also\") is, word for word, as typed in this script: 8 and 15 also stale, 13 also moved (with both lists), "
            "and every other record, the mapped ones included, nothing. Wrong: %s" % (also_wrong or "none"))
    counted = {s: sum(1 for n in got if got[n] == s) for s in STATES}
    in_table = {s: int(re.search(r"^\| %s \| ([0-9]+) \|$" % s, first, re.M).group(1)) for s in STATES}
    total_in_table = int(re.search(r"^\| \*\*total considered\*\* \| \*\*([0-9]+)\*\* \|$", first, re.M).group(1))
    r.say("  Rows counted by this script under each heading: %s. Sum: %d." % (", ".join("%s %d" % (s, counted[s]) for s in STATES), sum(counted.values())))
    r.say("  The report's own table of counts:              %s. Total it gives: %d." % (", ".join("%s %d" % (s, in_table[s]) for s in STATES), total_in_table))
    r.check(counted == in_table == dict(zip(STATES, EXPECTED_BY_STAGE[3])) == fake_trello.EXPECTED_COUNTS,
            "[report] [typed] the rows this script counts under each heading, the report's own table, and the counts typed by hand are the same six numbers")
    r.check(sum(counted.values()) == sum(in_table.values()) == total_in_table == len(records["records"]) == 26,
            "[report] [disk] THE COUNTS SUM TO THE TOTAL (criterion 2): %s = %d, which is the total the report gives and the number of records this script counts in the records file" % (
                " + ".join(str(in_table[s]) for s in STATES), sum(in_table.values())))
    mapped = [n for n in got if got[n] == "mapped"]
    r.check(all(rows[n][0][1][3] == "`%s`" % state["cards"][records["records"][n - 1]["card"]]["idBoard"] and rows[n][0][1][4].startswith("`%s`" % state["cards"][records["records"][n - 1]["card"]]["idList"])
                and rows[n][0][1][1] == "`%s`" % records["records"][n - 1]["card"] for n in mapped) and len(mapped) == 7,
            "[made-up Trello's file] EACH MAPPED RECORD SHOWS ITS BOARD, LIST AND CARD IDENTIFIERS (criterion 3): for each of the 7, they are the ones the made-up Trello's own file holds for that card")
    moved = [n for n in got if got[n] == "moved"]
    ok = True
    for n in moved:
        rec, now_card = records["records"][n - 1], state["cards"][records["records"][n - 1]["card"]]
        ok = ok and "`%s` → `%s`" % (rec["list"], now_card["idList"]) in rows[n][0][1][3] and rows[n][0][1][3].startswith("the same card, found by its identifier")
        ok = ok and (now_card["idBoard"] == rec["board"] or "board `%s` → `%s`" % (rec["board"], now_card["idBoard"]) in rows[n][0][1][3])
    r.check(ok and moved == [7, 8, 9, 10, 25],
            "[made-up Trello's file] A MOVED CARD IS REPORTED AS MOVED (criterion 4): for each of the 5, the report names the list in the record and the list the made-up Trello's file now holds "
            "for that card, and for 9 and 10 the two boards")
    r.check(state["lists"][fake_trello.lid(2)]["name"] == state["lists"][fake_trello.lid(7)]["name"] == "Doing" and got[25] == "moved"
            and state["lists"][fake_trello.lid(4)]["name"] == "Shipped" and got[26] == "mapped",
            "[made-up Trello's file] NEVER BY NAME: record 25's card is in a new list with the old list's name (both are named Doing in the made-up Trello's file) and is MOVED; "
            "record 26's list was renamed (it is now Shipped) and the record is MAPPED")
    exceptions = [n for n in got if got[n] != "mapped"]
    r.check(sorted(exceptions) == sorted(EXPECTED_REASONS) == sorted(EXPECTED_NEXT) and all(rows[n][0][1][3].startswith(EXPECTED_REASONS[n]) for n in exceptions),
            "[typed] EACH EXCEPTION HAS A REASON (criterion 5): each of the 19 begins with the words typed in this script for that record")
    r.check(all(rows[n][0][1][5] == EXPECTED_NEXT[n] for n in exceptions),
            "[typed] AND A NEXT ACTION (criterion 5): each of the 19 is, word for word, the action typed in this script for that record. For 24 it is \"nothing to do: the record already says so\"")
    r.check(all(rows[n][0][1][7] == age for n, age in EXPECTED_AGES.items()) and all(rows[n][0][1][7] == "" for n in exceptions if n not in EXPECTED_AGES)
            and got[16] == got[17] == "stale" and got[6] == "mapped",
            "[typed] A STALE RECORD NAMES ITS AGE AND THE LIMIT (criterion 6): 16 is 30h 00m 00s and 17 is 24h 00m 01s, limit 24h, as typed here by hand; so are 8 and 15, which are \"also stale\"; "
            "no other exception has an age; and 6, at exactly 24h, is mapped")
    r.check(all(rows[n][0][1][4] == kind for n, kind in EXPECTED_ERRORS.items())
            and all(rows[n][0][1][4] == ("none: Trello answered 404" if got[n] == "missing" else "none: Trello answered") for n in exceptions if n not in EXPECTED_ERRORS),
            "[typed] A FAILED RECORD NAMES THE KIND OF ERROR (criterion 6): the six kinds typed here, one for each of 18 to 23; every other exception says \"none: Trello answered\"")
    everything = "".join(text_of(p) for p in (PAGE, ANSWERS, FLOG, HISTORY, RECORDS, FIXTURE)) + out1 + out
    in_the_fake = json.dumps(state) + text_of(FAKE)
    r.check(all(w in in_the_fake for w in WORDS_THAT_MUST_BE_NOWHERE), "[made-up Trello's file] first, that there is something to find: each of the five phrases looked for below IS in the made-up Trello "
            "(three are cards' titles, in its data file; two are what it sends with a refusal, in its program)")
    r.check(not [w for w in WORDS_THAT_MUST_BE_NOWHERE if w in everything],
            "[disk] WITHOUT PRIVATE CONTENT (criterion 6): none of those five phrases is in the report, the answers, the fetch log, the history, the records, the fixture page, "
            "or the output of the fetch or of the report")
    log = text_of(FLOG).split("\n")
    linked = True
    quoted = 0
    for n in exceptions:
        refs = re.findall(r"line ([0-9]{4}): `([^`]+)`", rows[n][0][1][8])
        linked = linked and bool(refs) and "GET /cards/%s " % records["records"][n - 1]["card"] in refs[0][1]
        card_now = state["cards"].get(records["records"][n - 1]["card"])
        if len(refs) > 1:
            linked = linked and card_now is not None and "GET /lists/%s " % card_now["idList"] in refs[1][1]
        for number, words in refs:
            line = [x for x in log if x.startswith(number + "  ")]
            linked = linked and len(line) == 1 and " ".join(line[0].split()) == words
            quoted += 1
    r.check(linked and quoted == 29, "[disk] [made-up Trello's file] EACH EXCEPTION IS LINKED TO A LOG ENTRY (stretch): each of the 19 quotes the numbered line of the request for its card, "
            "and 10 also the line for the list the made-up Trello's file says that card is in. All 29 quoted lines are in %s under those numbers, word for word. "
            "(The log and the quotes are both the tool's own; this shows they agree, and that each is about the right card or list.)" % FLOG)
    trend = [line for line in first.split("## Trend")[1].split("\n") if line.startswith("| 2026")]
    r.check(trend == ["| %s | %s | 26 | %s |" % (when, at, " | ".join(str(n) for n in EXPECTED_BY_STAGE[s])) for s, at, when, _ in RUNS],
            "[typed] THE TREND OVER SEVERAL SYNCS (stretch): three lines, one for each run, with the counts typed by hand for each stage")
    r.check(r.sockets_seen() == [], "[socket watcher] in the three fetches and three reports so far, no attempt was made to open a network connection or look up a host")

    r.part("6. THE REPORT, A SECOND TIME, from the same records, answers, rules, time and history.")
    code, out2 = r.run(REPORT, report_args(now))
    r.say("  SHA-256 of %s after the first time:  %s" % (PAGE, first_sum))
    r.say("  SHA-256 of %s after the second time: %s" % (PAGE, sha(PAGE)))
    r.check(code == 0 and sha(PAGE) == first_sum and text_of(PAGE) == first and sha(HISTORY) == history_sum,
            "[disk] THE SAME INPUT GIVES THE SAME REPORT (criterion 7): the report has the same checksum, taken by this script, and is the same text; the history file is unchanged")
    r.check("RESULT: REPORT UNCHANGED" in out2 and out1.split("SHA-256 of the report: ")[1] == out2.split("SHA-256 of the report: ")[1], "[tool's words] the tool says the same, and prints the same checksum both times")

    r.part("7. AND A THIRD TIME, WITH THE REPORT DELETED FIRST, so that \"the same\" is not only \"not written again\".")
    os.unlink(full(PAGE))
    code, out3 = r.run(REPORT, report_args(now))
    r.say("  SHA-256 of %s, made again from nothing: %s" % (PAGE, sha(PAGE)))
    r.check(code == 0 and "RESULT: REPORT WRITTEN." in out3 and sha(PAGE) == first_sum and sha(HISTORY) == history_sum,
            "[disk] made again from nothing, the report has the same checksum as the first time, and the history did not grow")

    r.part("8. COULD A RECORD FALL OUT OF THE COUNT? One answer is taken out of a COPY of the answers file, and the report is made from the copy.")
    copy, copy_page = os.path.join(temp, "answers-with-one-taken-out.json"), os.path.join(temp, "report-from-the-copy.md")
    answers = json.loads(text_of(ANSWERS))
    taken = answers["answers"].pop(0)
    with open(copy, "w", encoding="utf-8") as f:
        json.dump(answers, f)
    code, out = r.run(REPORT, ["report", "--records", RECORDS, "--answers", copy.replace(temp, "TRELLO/.."), "--rules", RULES, "--now", now, "--out", copy_page.replace(temp, "TRELLO/..")])
    with open(copy_page, encoding="utf-8") as f:
        from_copy = rows_of(f.read())
    copy_counts = [sum(1 for n in from_copy if from_copy[n][0][0] == s) for s in STATES]
    r.check(code == 0 and from_copy[1][0][0] == "failed" and from_copy[1][0][1][4] == "no answer in the answers file" and copy_counts == [6, 5, 4, 2, 2, 7] and sorted(from_copy) == list(range(1, 27))
            and taken["card"] == records["records"][0]["card"],
            "[report] the record with no answer is not dropped: in the report made from the copy it is under failed, \"no answer in the answers file\", and the rows this script counts are "
            "6 + 5 + 4 + 2 + 2 + 7 = 26")
    r.check(sha(PAGE) == first_sum, "[disk] the report itself was not touched by this")

    r.part("9. WHAT A REPORT THAT WENT BY THE LIST'S NAME WOULD HAVE SAID. Worked out by this script from the made-up Trello's file. The tool has no such code.")
    names_then = {fake_trello.lid(n): name for n, name, _ in fake_trello.LISTS}
    lost = []
    for n, rec in enumerate(records["records"], 1):
        card = state["cards"].get(rec["card"])
        if card is None or card["closed"]:
            continue
        same_name = state["lists"][card["idList"]]["name"] == names_then[rec["list"]]
        same_list = card["idList"] == rec["list"] and card["idBoard"] == rec["board"]
        if same_name != same_list:
            lost.append((n, "by name it looks %s; by identifier it %s" % ("unchanged" if same_name else "gone from its list", "has moved" if not same_list else "is where it was")))
    for n, what in lost:
        r.say("    record %2d: %s" % (n, what))
    r.check([n for n, _ in lost] == [5, 25, 26],
            "[made-up Trello's file] going by name would get three records wrong: 25 (moved, and would look unchanged), and 5 and 26 (in place, and would look gone, because their list was renamed)")

    r.say("")
    r.say("WHAT THIS DOES NOT SHOW. How a real Trello answers: that is the real run, recorded separately. What a real Trello answers for a card on a board the token's")
    r.say("member cannot see is not shown anywhere: the made-up Trello answers 404 for a deleted card, and for nothing else.")
    r.say("The socket watcher sees what Python opens in the tool's own process. Neither step starts another program.")
    return r.close()


def main():
    inside = subprocess.run(["git", "-C", PARTICIPANT, "rev-parse", "--is-inside-work-tree"], capture_output=True, text=True)
    if inside.returncode != 0 or inside.stdout.strip() != "true":
        print("This script runs only inside the repository, where its output belongs. Git does not find a repository here. Nothing was run and nothing was written.")
        return 1
    temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-trec-record-"))
    try:
        ok = record(temp)
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    tests = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=os.path.join(PARTICIPANT, SKILL), capture_output=True, text=True, timeout=600)
    tail = (tests.stdout + tests.stderr).strip().split("\n")
    passed = tests.returncode == 0 and tail[-1] == "OK"
    with open(os.path.join(ATTEMPT, "logs", "tests.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("$ cd %s && python3 -B -m unittest discover -s tests\n%s\n\n%s\n" % (SKILL, "\n".join(tail), "THE TESTS PASSED." if passed else "THE TESTS DID NOT PASS. Exit code %d." % tests.returncode))
    print("tests.txt: %s" % (tail[-3] + " " + tail[-1] if passed else "THE TESTS DID NOT PASS"))
    return 0 if ok and passed else 1


if __name__ == "__main__":
    sys.exit(main())
