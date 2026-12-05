#!/usr/bin/env python3
"""Runs the attachments tool against the made-up Trello and records what it printed. Makes two records in logs/:

    no-download-run.txt         a normal sync: every attachment's details recorded, no file fetched or written, and
                                the made-up network's own list of requests, with none to any link's address
    explicit-download-run.txt   the limits; explicit downloads that pass every check; others that are refused, by
                                kind, name, type, size, the bytes and the scan; a link asked for and refused; "all"
                                refused; a downloads folder inside a repository refused; a download from a real
                                Trello refused; the download log in full; the request list; every file written

It also leaves the index where the quest asks for it: participant/context/trello/attachments.md, with the index it
is written from beside it, attachments.json. Both are deleted at the start, so that the sync below is a first sync.

Each command is run as a person would run it, from the `participant` folder, and its output is copied in whole.
TRELLO is a temporary folder that holds the made-up Trello and its list of requests received. DOWNLOADS is a
temporary folder OUTSIDE ANY GIT REPOSITORY, where a downloaded file is saved. Both are deleted afterwards.
NO REAL TRELLO IS CONTACTED, and every file and every address in the made-up Trello is made up.

EVERY TOOL COMMAND IS RUN THROUGH tests/watch_sockets.py, which replaces every way Python has of opening a network
connection with a watcher that writes the attempt to the file SOCKETS and refuses it. That file is read by this
script. It is the one thing here that watches the tool from outside its own code.

THIS SCRIPT RUNS ONLY INSIDE THE REPOSITORY. In a copy with no Git above it, it stops before writing anything.

EVERY CHECK SAYS IN BRACKETS WHAT IT READ:
    [socket watcher]          the file SOCKETS: every attempt to open a network connection, whatever code made it
    [made-up network's list]  the requests the made-up network wrote down. THE PATH of each is what the tool asked
                              for. THE HOST of each is what the tool's own connection passed: it shows what the
                              tool's one connection does, not that no other connection was opened
    [made-up Trello's file]   the made-up Trello's own data, compared with what the tool wrote
    [by hand]                 an expectation typed into this script by hand, not worked out by any program
    [index] [page] [disk]     the tool's files, or the folders, read by this script
    [tool's words]            only what the tool printed. The weakest kind
A record ends with RESULT: ALL CHECKS PASSED, or says which did not.

Run from anywhere:  python3 -B scripts/record_evidence.py        Exit code 0 if every check passed, 1 if not.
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
SKILL = "skills/trello-read-attachment-metadata"
TOOL, FAKE, WATCHER = SKILL + "/attachments.py", SKILL + "/fake_trello.py", SKILL + "/tests/watch_sockets.py"
OUT, NAME = "context/trello", "attachments"
ALLOW, INSIDE = "context/trello/attachments/allowlist.json", "context/trello/attachments/inside-hosts.json"
LOG = "download-log.jsonl"
BAR = "-" * 78
sys.path.insert(0, os.path.join(PARTICIPANT, SKILL))


def A(n):
    return "80a0000000000000000000%02d" % n


# ---- TYPED BY HAND from the list of made-up attachments at the top of fake_trello.py. Not worked out by a program.
UPLOADS = list(range(1, 19))
LINKS = [21, 22, 23, 24, 25, 26, 27, 28, 29, 31]
EXPECTED_LINKS = {       # number: (where it points, as it should be saved; inside or outside)
    21: ("https://drive.example.test/folders/customer-exports", "outside"),
    22: ("https://trello.com/c/abcd1234/7-a-made-up-card", "inside"),
    23: ("https://files.partner.example/report?key=[REDACTED]&id=42&token=[REDACTED]", "outside"),
    24: ("https://intranet.example.test/wiki/made-up-page", "outside"),
    25: ("javascript: [not a web address; the 16 characters after it are not kept]", "outside"),
    26: ("data: [not a web address; the 37 characters after it are not kept]", "outside"),
    27: ("http://trello.com.evil.example/login", "outside"),
    28: ("https://trello.com/b/madeup01/a-made-up-board", "inside"),
    29: ("http://[an address that cannot be read; not kept]", "outside"),
    30: ("https://somewhere.example.test/x", "outside"),
    31: ("https://xn--trllo-0we.com/help", "outside"),
}
EXPECTED_IF_ASKED = {    # number: how the last column should begin
    1: "could be asked for", 2: "could be asked for", 3: "could be asked for", 4: "could be asked for", 5: "would be refused by the type", 6: "would be refused by the size",
    7: "would be refused by the name", 8: "would be refused by the name", 9: "would be refused by the name", 10: "could be asked for", 11: "could be asked for", 12: "could be asked for",
    13: "would be refused by the type", 14: "would be refused by the type", 15: "would be refused by the type", 16: "would be refused by the size", 17: "would be refused by the type",
    18: "would be refused by the kind"}
LINK_HOSTS = ["drive.example.test", "files.partner.example", "intranet.example.test", "trello.com.evil.example", "somewhere.example.test", "downloads.elsewhere.example", "trello.com",
              "xn--trllo-0we.com", "trеllo.com"]
SECRETS_IN_THE_FIXTURE = ["made" + "upkeyvalueone", "made" + "uptokenvaluetwo", "made" + "upword", "ana:"]
NAMES_NOT_TO_PRINT = ["release-notes", "authorized_keys", "Shared drive", "drive.example.test", "customer-exports", "files.partner", "intranet", "evil.example", "setup.exe", "Quarterly"]


def path_of(ending):
    return os.path.join(PARTICIPANT, OUT, NAME + ending)


def everything_under(folder):
    """{path from the folder: sha256} for every file in it and below."""
    out = {}
    for root, _, names in os.walk(folder):
        for name in names:
            path = os.path.join(root, name)
            with open(path, "rb") as f:
                out[os.path.relpath(path, folder)] = hashlib.sha256(f.read()).hexdigest()
    return out


class Record:
    def __init__(self, name, title, temp):
        self.name, self.temp, self.checks, self.failed = name, temp, 0, []
        self.trello, self.downloads, self.sockets = os.path.join(temp, "TRELLO"), os.path.join(temp, "DOWNLOADS"), os.path.join(temp, "SOCKETS")
        self.lines = [title, "trello-read-attachment-metadata, attempt trello-attempt-014. Recorded by scripts/record_evidence.py.",
                      "Read from the made-up Trello (%s): one made-up card with 29 made-up attachments. No real Trello was contacted." % FAKE,
                      "Commands are run from the `participant` folder. TRELLO and DOWNLOADS are temporary folders outside the repository, deleted afterwards.",
                      "Each tool command is run through tests/watch_sockets.py, which writes every attempt to open a network connection to the file SOCKETS and refuses it.", ""]

    def say(self, text=""):
        self.lines.append(text)

    def run(self, tool, arguments):
        watched = [WATCHER, "SOCKETS", tool] if tool == TOOL else [tool]
        real = [sys.executable, "-B"] + [a.replace("SOCKETS", self.sockets) for a in watched] + [a.replace("TRELLO", self.trello).replace("DOWNLOADS", self.downloads) for a in arguments]
        done = subprocess.run(real, cwd=PARTICIPANT, capture_output=True, text=True, timeout=120)
        output = (done.stdout + done.stderr).replace(self.trello, "TRELLO").replace(self.downloads, "DOWNLOADS").replace(self.temp, "TEMP")
        self.say("$ python3 -B %s %s" % (" ".join(watched), " ".join(arguments)))
        self.say(BAR)
        self.lines += output.rstrip("\n").split("\n")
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

    def sockets_seen(self):
        """Every attempt to open a network connection that the watcher wrote down, over all the commands so far."""
        try:
            with open(self.sockets, encoding="utf-8") as f:
                return [line for line in f.read().split("\n") if line]
        except FileNotFoundError:
            return None

    def state(self):
        with open(os.path.join(self.trello, "fake-trello.json"), encoding="utf-8") as f:
            return json.load(f)

    def received(self):
        with open(os.path.join(self.trello, "received.json"), encoding="utf-8") as f:
            return json.load(f)

    def contents_asked_for(self):
        """The identifiers the made-up Trello was asked for the contents of, in order, from its own list."""
        return [r["path"].split("/")[4] for r in self.received() if r["path"].endswith("/download")]

    def close(self):
        self.say("")
        self.say("RESULT: ALL CHECKS PASSED. %d checks." % self.checks if not self.failed else "RESULT: %d OF %d CHECKS FAILED: %s" % (len(self.failed), self.checks, "; ".join(self.failed)))
        with open(os.path.join(ATTEMPT, "logs", self.name), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(self.lines) + "\n")
        print("%s: %s" % (self.name, self.lines[-1]))
        return not self.failed


SYNC = ["sync", "--source", "fake", "--card", "attach01", "--allowlist", ALLOW, "--inside", INSIDE, "--out-dir", OUT, "--name", NAME, "--state", "TRELLO"]


def no_download(temp):
    import fake_trello
    r = Record("no-download-run.txt", "A normal sync: every attachment's details recorded, no file fetched or written, and no link visited", temp)
    for ending in (".json", ".md"):
        if os.path.exists(path_of(ending)):
            os.unlink(path_of(ending))
    r.part("0. A FRESH MADE-UP CARD, AND AN EMPTY DOWNLOADS FOLDER. The index and its page were deleted first, so the sync below is a first sync.")
    r.run(FAKE, ["new", "--state", "TRELLO"])
    os.makedirs(r.downloads)
    before_out, before_participant = everything_under(os.path.join(PARTICIPANT, OUT)), set(everything_under(PARTICIPANT))
    r.say("Files in DOWNLOADS: %d. Files in %s and below: %d." % (len(everything_under(r.downloads)), OUT, len(before_out)))

    r.part("1. THE SYNC")
    code, out = r.run(TOOL, SYNC)
    with open(path_of(".json"), encoding="utf-8") as f:
        index = json.load(f)
    with open(path_of(".md"), encoding="utf-8") as f:
        page = f.read()
    made = {a["id"]: a for a in r.state()["attachments"]}          # the made-up Trello's own file, as it stands in TRELLO
    got = {a["id"]: a for a in index["attachments"]}
    r.check(code == 0 and "RESULT: INDEX WRITTEN. 29 attachments recorded." in out, "[tool's words] exit code 0, and the output says 29 attachments were recorded")
    r.check(sorted(got) == sorted(made) and len(got) == 29,
            "[made-up Trello's file] METADATA FOR EVERY ATTACHMENT AND LINK (criterion 1): the index holds each of the 29 identifiers the made-up Trello has, and no other")
    r.check(all((got[A(n)]["name"], got[A(n)]["stated_type"], got[A(n)]["stated_size"], got[A(n)]["attached"]) ==
                (made[A(n)]["name"], made[A(n)]["mimeType"], made[A(n)]["bytes"], made[A(n)]["date"].replace(".000Z", "Z")) for n in UPLOADS),
            "[made-up Trello's file] for each of the 18 uploaded files, the name, type, size and date in the index are the ones the made-up Trello states, compared one by one")
    r.check(all(got[A(n)]["attached"] == made[A(n)]["date"].replace(".000Z", "Z") for n in LINKS + [30]) and all(got[A(n)]["name"] == made[A(n)]["name"] for n in LINKS + [30] if n != 23)
            and got[A(23)]["name"] == EXPECTED_LINKS[23][0] and all((got[A(n)]["stated_type"], got[A(n)]["stated_size"]) == ("none stated", None) for n in LINKS + [30]),
            "[made-up Trello's file] for each of the 11 others, the date and the name are the made-up Trello's (but for ..23, whose name is its address and is saved cleaned), "
            "and the type and size, which the made-up Trello does not state for them, are recorded as not stated")
    r.check([n for n in UPLOADS + LINKS + [30] if got[A(n)]["kind"] == "uploaded file"] == UPLOADS and [n for n in UPLOADS + LINKS + [30] if got[A(n)]["kind"] == "link"] == LINKS
            and got[A(30)]["kind"] == "not stated",
            "[by hand] UPLOADED FILE OR LINK: the 18 numbers typed into this script as uploads are uploaded files in the index, the 10 typed as links are links, and number 30, "
            "of which the made-up Trello does not say, is \"not stated\"")
    wrong = [n for n, (target, where) in EXPECTED_LINKS.items() if (got[A(n)]["target"], got[A(n)]["where"]) != (target, where)]
    r.check(not wrong, "[by hand] WHERE EACH LINK POINTS (criterion 2), AND INSIDE OR OUTSIDE (stretch): for each of the 11 addresses, the index holds the text and the word typed into "
            "this script by hand. Wrong: %s" % (wrong or "none"))
    for n in sorted(EXPECTED_LINKS):
        r.say("       %s  %-8s %s" % (A(n), EXPECTED_LINKS[n][1], EXPECTED_LINKS[n][0]))
    r.check(got[A(18)]["target"] == "https://downloads.elsewhere.example/statement.pdf" and got[A(18)]["where"] == "outside" and all(got[A(n)]["target"] is None for n in range(1, 18)),
            "[by hand] number 18 says it is an uploaded file and its address is not Trello's: the address is recorded and flagged outside. The other 17 uploads have no address recorded")
    wrong = [n for n, begins in EXPECTED_IF_ASKED.items() if not got[A(n)]["if_asked_for"].startswith(begins)]
    r.check(not wrong and all(got[A(n)]["if_asked_for"].startswith("never downloaded") for n in LINKS + [30]),
            "[by hand] the last column begins, for each of the 18 uploads, as typed into this script (7 could be asked for, 11 would be refused and by which check); and for every link, \"never downloaded\"")
    everything = json.dumps(index, ensure_ascii=False) + page + out
    r.check(not any(secret in everything for secret in SECRETS_IN_THE_FIXTURE),
            "[index] [page] SCRUBBED: the made-up key, the made-up token and the made-up sign-in that two links carry are in the made-up Trello, and are nowhere in the index, the page or the output")
    r.check("alert" not in everything and "PGI+" not in everything, "[index] [page] the `javascript:` link and the `data:` link are recorded by scheme and length only: their contents are not in the index or the page")
    rows = [line for line in page.split("\n") if re.match(r"\| 80a0[0-9a-f]{20} \|", line)]
    r.check(len(rows) == 29 and all(line.count("|") == 10 for line in rows) and sorted(line.split(" | ")[0].strip("| ") for line in rows) == sorted(made),
            "[page] the page has one row of nine cells for each of the 29")
    r.check("](" not in page and "://" not in re.sub(r"`[^`\n]*`", "", page), "[page] no address in the page can be clicked: every one is inside code marks, and the page has no Markdown link")
    r.check(not any(words in out for words in NAMES_NOT_TO_PRINT), "[tool's words] the output prints no name and no address: ten words from the fixture's names and addresses were looked for. "
            "(A test goes further: it reads every line the sync prints for an attachment.)")
    r.check("7 could be asked for, 11 would be refused. NONE WAS ASKED FOR." in out and "ADDRESSES RECORDED: 12. Inside: 2. OUTSIDE: 10. Cleaned before saving: 6. NONE WAS VISITED." in out
            and "UPLOADED FILES: 18. LINKS: 10. TRELLO DOES NOT SAY WHICH: 1." in out,
            "[by hand] the numbers the tool prints are the ones counted by hand from the fixture: 18, 10 and 1; 7 and 11; 12 addresses (10 links, ..30 and ..18), 2 inside, 10 outside, 6 cleaned")

    r.part("2. THE REQUEST LOG, TWICE OVER. First the watcher outside the tool, then the made-up network's own list.")
    seen_sockets = r.sockets_seen()
    r.say("The file SOCKETS, whole, after the sync: %s" % ("(empty: no attempt to open a network connection)" if seen_sockets == [] else seen_sockets))
    r.check(seen_sockets == [],
            "[socket watcher] NO LINK WAS FOLLOWED (criterion 2): during the sync the tool made NO attempt to open a network connection or look up a host, to any link's address or anywhere else. "
            "This does not rest on anything the tool says or passes. Part 4 shows the watcher does see a visit")
    r.run(FAKE, ["received", "--state", "TRELLO"])
    seen = r.received()
    r.check([row["path"] for row in seen] == ["/cards/attach01", "/cards/%s/attachments" % fake_trello.CARD],
            "[made-up network's list] WHAT THE TOOL ASKED FOR: two things and no more, by their paths. The card, and its list of attachments. So: no request for a file's contents, "
            "none about one attachment, and none whose path is a link's address")
    r.say("  note The host and the method in that list are the ones the tool's own connection passed to the made-up network, so they could not have come out otherwise here.")
    r.say("       That the tool opened no OTHER connection is what the socket watcher shows, above.")
    after_out = everything_under(os.path.join(PARTICIPANT, OUT))
    new = sorted(set(after_out) - set(before_out))
    r.check(new == [NAME + ".json", NAME + ".md"] and all(after_out[k] == v for k, v in before_out.items()),
            "[disk] NO ATTACHMENT FILE WAS WRITTEN (criterion 3): in %s and below, the only new files are the index and its page, and every file that was there has the checksum it had" % OUT)
    r.check(everything_under(r.downloads) == {} and set(everything_under(PARTICIPANT)) - before_participant == {os.path.join(OUT, NAME + ".json"), os.path.join(OUT, NAME + ".md")}
            and sorted(everything_under(temp)) == ["SOCKETS", os.path.join("TRELLO", "fake-trello.json"), os.path.join("TRELLO", "received.json")],
            "[disk] DOWNLOADS is still empty; in the whole `participant` folder the only new files are those two; and the temporary folder holds the made-up Trello's two files and the watcher's file and nothing else. "
            "Those are the places this script can watch. It does not watch the rest of the disk")
    r.check("Requests that ask for a file's contents: 0." in out and "NONE WAS VISITED." in out and "/download" not in out, "[tool's words] the tool's own output says the same")

    r.part("3. THE SAME SYNC AGAIN")
    sums = everything_under(os.path.join(PARTICIPANT, OUT))
    code, out = r.run(TOOL, SYNC)
    r.check(code == 0 and "RESULT: INDEX UNCHANGED" in out and everything_under(os.path.join(PARTICIPANT, OUT)) == sums,
            "[disk] nothing was written: every checksum in the folder is the same")
    r.check([row["path"] for row in r.received()] == ["/cards/attach01", "/cards/%s/attachments" % fake_trello.CARD] * 2,
            "[made-up network's list] two more requests, with the same two paths")
    r.check(r.sockets_seen() == [], "[socket watcher] and still no attempt to open a network connection")

    r.part("4. COULD THE WATCHER HAVE SHOWN A VISIT? A COPY of the tool is made in the temporary folder with ONE BUG PLANTED: it follows every link, with a connection of its own.")
    copy = os.path.join(temp, "COPY")
    os.makedirs(copy)
    with open(os.path.join(PARTICIPANT, TOOL), encoding="utf-8") as f:
        source = f.read()
    old = "    kept_name = scrub_text(name, 200, secrets)\n"
    follow = ("    if kind == 'link' and address['web']:\n        try:\n            urllib.request.build_opener(NoRedirect).open(raw['url'], timeout=5)\n"
              "        except Exception:\n            pass\n")
    planted = source.count(old) == 1
    with open(os.path.join(copy, "attachments.py"), "w", encoding="utf-8") as f:
        f.write(source.replace(old, follow + old))
    shutil.copy(os.path.join(PARTICIPANT, FAKE), copy)
    shutil.copytree(r.trello, os.path.join(copy, "TRELLO"))
    os.makedirs(os.path.join(copy, "OUT"))
    watch = os.path.join(copy, "SOCKETS")
    done = subprocess.run([sys.executable, "-B", WATCHER, watch, os.path.join(copy, "attachments.py"), "sync", "--source", "fake", "--card", "attach01", "--allowlist", ALLOW, "--inside", INSIDE,
                           "--out-dir", os.path.join(copy, "OUT"), "--name", NAME, "--state", os.path.join(copy, "TRELLO")], cwd=PARTICIPANT, capture_output=True, text=True, timeout=120)
    with open(watch, encoding="utf-8") as f:
        attempts = [line for line in f.read().split("\n") if line]
    with open(os.path.join(copy, "TRELLO", "received.json"), encoding="utf-8") as f:
        copy_hosts = sorted({row["host"] for row in json.load(f)})
    shutil.rmtree(copy)
    r.say("The same sync, run with the copy. Exit code %d. Its file SOCKETS, whole:" % done.returncode)
    for line in attempts:
        r.say("    %s" % line)
    r.say("The hosts in the copy's made-up network list: %s" % ", ".join(copy_hosts))
    r.check(planted and done.returncode == 0 and len(attempts) >= 5 and all(any(host in line for line in attempts) for host in ("drive.example.test", "files.partner.example", "trello.com.evil.example")),
            "[socket watcher] THE WATCHER SEES A TOOL THAT FOLLOWS LINKS: with the bug planted it wrote down an attempt for the shared drive folder and for the other links, and refused each. "
            "So the empty file in part 2 could have been otherwise")
    r.check(copy_hosts == [fake_trello.API_HOST],
            "[made-up network's list] AND THE MADE-UP NETWORK'S LIST DOES NOT: with the same bug it still shows only the made-up Trello. That list alone would not have caught this bug")
    r.say("")
    r.say("WHAT THIS DOES NOT SHOW. What a real Trello sends for a card's attachments: that is the real run, recorded separately, of the sync only.")
    r.say("The socket watcher sees what Python opens in the tool's own process. It does not see a connection made by a program the tool starts. The tool starts one, and only")
    r.say("for a download: Git, asked whether a folder is ignored. A test reads the tool's source for that, and for any other way out.")
    return r.close()


def explicit_download(temp):
    import fake_trello
    r = Record("explicit-download-run.txt", "Explicit downloads: ones that pass every check, and others that are refused", temp)
    index_arg = OUT + "/" + NAME + ".json"
    dl = lambda ident: ["download", "--source", "fake", "--index", index_arg, "--id", ident, "--allowlist", ALLOW, "--downloads", "DOWNLOADS", "--state", "TRELLO"]       # noqa: E731

    def utc_now():
        return datetime.datetime.now(datetime.timezone.utc)

    def within(entry, before, after):
        """Whether the time in a log line lies between two readings of this script's own clock, in UTC."""
        try:
            at = datetime.datetime.strptime(entry["time"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
        except (KeyError, TypeError, ValueError):
            return False
        return before.replace(microsecond=0) <= at <= after

    def log_now():
        path = os.path.join(r.downloads, LOG)
        if not os.path.exists(path):
            return []
        with open(path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]

    r.say("This record follows no-download-run.txt: the same made-up Trello, the same index, the same empty DOWNLOADS folder.")
    r.part("0. THE LIMITS, as the tool states them")
    code, out = r.run(TOOL, ["limits"])
    r.check(code == 0 and "at most 5.0 MB" in out and all("  ." + e in out for e in ("csv", "jpeg", "jpg", "json", "md", "pdf", "png", "txt")) and "A link is never downloaded." in out,
            "[tool's words] the size limit, the eight allowed extensions and the rule about links are printed")

    r.part("1. WHERE DOWNLOADS GO. DOWNLOADS is a temporary folder. This script asks Git about it, itself.")
    asked = subprocess.run(["git", "-C", r.downloads, "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    r.say("$ git -C DOWNLOADS rev-parse --show-toplevel")
    r.say("  exit code %d: %s" % (asked.returncode, "Git says this folder is in no repository" if asked.returncode != 0 else "GIT SAYS IT IS IN A REPOSITORY"))
    r.say("  note This is about the folder this script made, and could not have come out otherwise. It shows where the files below are saved (criterion 6).")
    r.say("       That the TOOL refuses a folder inside a repository is parts 19 and 20.")
    r.check(asked.returncode == 128 and "not a git repository" in asked.stderr and not os.path.realpath(r.downloads).startswith(os.path.realpath(REPO) + os.sep),
            "[disk] Git answers \"not a git repository\" for the downloads folder, and the folder is not under this repository")
    r.check(everything_under(r.downloads) == {}, "[disk] DOWNLOADS is empty to begin with")

    r.part("2. ONE EXPLICIT DOWNLOAD THAT PASSES: attachment ..01, named by its identifier.")
    clock_before = utc_now()
    code, out = r.run(TOOL, dl(A(1)))
    clock_after = utc_now()
    files = everything_under(r.downloads)
    want = hashlib.sha256(fake_trello.content_of(A(1))).hexdigest()
    found = [n for n in os.listdir(r.downloads) if n != LOG]
    name = found[0] if len(found) == 1 else ""
    r.check(code == 0 and "RESULT: SAVED. One file, after seven checks, and its line is in the log." in out and out.count("passed:") == 7 and all("\n%d. " % n in out for n in range(7)),
            "[tool's words] exit code 0; each of the seven numbered checks says passed (the kind, the name, the type, the size, the bytes, how they begin, the scan)")
    r.check(len(found) == 1 and sorted(files) == [name, LOG] and files.get(name) == want,
            "[disk] SAVED: DOWNLOADS now holds one file besides the log, and its SHA-256 is that of the bytes the made-up Trello serves for ..01, taken by this script")
    r.say("  The one file found in DOWNLOADS besides the log, by listing the folder: %s" % name)
    r.check(name == A(1) + "-release-notes.txt" and re.fullmatch(r"[0-9a-f]{24}-[a-z0-9]+(-[a-z0-9]+)*\.txt", name) is not None and os.stat(os.path.join(r.downloads, name)).st_mode & 0o777 == 0o600,
            "[disk] A SANITIZED NAME (criterion 6): the name read from the folder is the identifier, plain small letters and dashes, and the allowed extension; "
            "it is readable by its owner only and is not marked as a program")
    entry = log_now()[-1] if log_now() else {}
    r.check(entry.get("attachment") == A(1) and entry.get("outcome") == "saved" and entry.get("sha256") == want and entry.get("bytes") == 57 and entry.get("saved_as") == name,
            "[disk] THE LOG (criterion 7): its last line has the identifier, the outcome, the name on disk, the size, and the same SHA-256 checksum (stretch)")
    r.check(within(entry, clock_before, clock_after),
            "[disk] AND THE TIME (criterion 7): the time in that line (%s) lies between this script's own clock read just before the command and just after it, in UTC" % entry.get("time"))
    r.check(r.contents_asked_for() == [A(1)],
            "[made-up network's list] AN EXPLICIT REQUEST (criterion 4): the identifiers the made-up Trello was asked for the contents of are: ..01, once, the one named")

    r.part("3. AN AWKWARD NAME, SANITIZED: attachment ..04, which Trello calls \"Quarterly Report (final) v2!.PDF\".")
    code, out = r.run(TOOL, dl(A(4)))
    r.check(code == 0 and A(4) + "-quarterly-report-final-v2.pdf" in everything_under(r.downloads),
            "[disk] saved as <identifier>-quarterly-report-final-v2.pdf: no space, bracket, capital or mark from the name Trello gave (criterion 6)")
    r.check("the file BEGINS the way a .pdf file begins. Only its beginning was looked at" in out, "[tool's words] the output says the check on the bytes looked at how the file begins, and no further")

    refused = [(5, "the type", "not on the allowed list", "A TYPE THAT IS NOT ALLOWED: attachment ..05, an archive.", False),
               (15, "the type", "not on the allowed list", "AN OFFICE DOCUMENT: attachment ..15, budget.docx.", False),
               (6, "the size", "Trello states a size of 9.0 MB, and the limit is 5.0 MB", "TOO LARGE BY ITS OWN ACCOUNT: attachment ..06, which Trello states is 9 MB.", False),
               (16, "the size", "does not state a size", "NO SIZE STATED: attachment ..16.", False),
               (7, "the name", "the name has a path in it", "A HOSTILE NAME: attachment ..07, which Trello calls \"../../.ssh/authorized_keys.txt\".", False),
               (8, "the name", "the name has a path in it", "A HOSTILE NAME THAT POINTS AT A FOLDER WHICH IS REALLY THERE: attachment ..08, called \"../TRELLO/planted.txt\". TRELLO is beside DOWNLOADS.", False),
               (9, "the name", "begins with a dot", "A HIDDEN FILE: attachment ..09, called \".profile.txt\".", False),
               (14, "the type", "the file's own name, which is not the name shown on the card", "A NAME ON THE CARD THAT HIDES THE FILE: attachment ..14 is shown as meeting-notes.txt, and the file's own name is setup.exe.", False),
               (18, "the kind", "its address is not Trello's", "AN \"UPLOAD\" THAT IS NOT HELD BY TRELLO: attachment ..18 says it is an uploaded file, at another host's address.", False),
               (10, "what the bytes are", "begins the way an archive", "A FILE THAT IS NOT WHAT ITS NAME SAYS: attachment ..10, named as text, whose bytes begin as an archive does.", True),
               (11, "the size", "more arrived than the 200 bytes Trello stated", "A FILE THAT IS LARGER THAN IT SAID: attachment ..11, stated as 200 bytes, which sends over 6 MB.", True),
               (12, "the scan", "the PDF has", "A FILE THE SCAN STOPS: attachment ..12, an honest PDF by name, type and first bytes, that runs a script when opened.", True)]
    for number, (n, check, words, title, fetched) in enumerate(refused, 4):
        r.part("%d. %s" % (number, title))
        before_files, before_asked, before_log = everything_under(r.downloads), r.contents_asked_for(), len(log_now())
        clock_before = utc_now()
        code, out = r.run(TOOL, dl(A(n)))
        clock_after = utc_now()
        after = everything_under(r.downloads)
        r.check(code == 2 and "REFUSED by %s: " % check in out and words in out and "RESULT: NOT SAVED." in out and "SAVED as" not in out,
                "[tool's words] REFUSED WITH THE REASON (criterion 5): exit code 2, refused by %s, and the output gives the reason: \"%s\"" % (check, words))
        r.check(sorted(after) == sorted(before_files) and all(after[k] == v for k, v in before_files.items() if k != LOG),
                "[disk] nothing was saved: DOWNLOADS holds the same files as before, with the same checksums, apart from one more line in the log")
        entry = log_now()[-1]
        r.check(len(log_now()) == before_log + 1 and (entry["attachment"], entry["outcome"], entry["check"], entry["saved_as"]) == (A(n), "refused", check, None) and words[:20] in entry["reason"]
                and within(entry, clock_before, clock_after),
                "[disk] the refusal is in the log, with the identifier, a time that lies between this script's clock before and after the command, the check that refused it and the reason")
        r.check(r.contents_asked_for() == before_asked + ([A(n)] if fetched else []),
                "[made-up network's list] the made-up Trello was asked for the file's contents, once" if fetched else
                "[made-up network's list] the made-up Trello was NOT asked for the file's contents: what it stated was enough to refuse")
    r.say("")
    r.check(sorted(os.listdir(r.trello)) == ["fake-trello.json", "received.json"] and sorted(os.listdir(temp)) == ["DOWNLOADS", "SOCKETS", "TRELLO"],
            "[disk] THE HOSTILE NAMES WROTE NOTHING (criterion 6): the folder TRELLO, which \"../TRELLO/planted.txt\" points at from DOWNLOADS and which is really there, holds its two own files "
            "and no `planted.txt`; and the temporary folder holds DOWNLOADS, TRELLO and the watcher's file and nothing else")
    r.say("  note The other hostile name points two levels up at a folder that does not exist, so by itself it could not have shown much: a write there would have failed anyway.")

    r.part("16. A LINK, ASKED FOR BY ITS IDENTIFIER: attachment ..21, the shared drive folder of the quest's scenario. And ..30, of which Trello does not say what it is.")
    before_seen, before_files = r.received(), everything_under(r.downloads)
    code, out = r.run(TOOL, dl(A(21)))
    code2, out2 = r.run(TOOL, dl(A(30)))
    r.check(code == 2 and "REFUSED by the kind: the index says it is a link. A link is never downloaded" in out and code2 == 2 and "REFUSED by the kind" in out2,
            "[tool's words] both refused by the kind, with exit code 2")
    r.check(r.received() == before_seen, "[made-up network's list] the made-up Trello received NOTHING during these two commands. It was not asked: the index was enough")
    r.check(r.sockets_seen() == [], "[socket watcher] A LINK IS NEVER FOLLOWED (criterion 2): and no attempt was made to open a network connection, to the link's address or anywhere")
    after = everything_under(r.downloads)
    r.check(sorted(after) == sorted(before_files) and [e["attachment"] for e in log_now()[-2:]] == [A(21), A(30)], "[disk] nothing was saved, and both attempts are in the log")

    r.part("17. THERE IS NO WAY TO ASK FOR MORE THAN ONE. `--id all`, and no --id at all.")
    before_files, before_seen = everything_under(r.downloads), r.received()
    code, out = r.run(TOOL, dl("all"))
    r.check(code == 1 and "--id is ONE attachment's identifier" in out and r.received() == before_seen and log_now()[-1]["attachment"] == "all" and log_now()[-1]["outcome"] == "refused",
            "[tool's words] [made-up network's list] [disk] `--id all` is refused with exit code 1, nothing at all was asked of the made-up Trello, and the attempt is in the log")
    code, out = r.run(TOOL, ["download", "--source", "fake", "--index", index_arg, "--allowlist", ALLOW, "--downloads", "DOWNLOADS", "--state", "TRELLO"])
    after = everything_under(r.downloads)
    r.check(code == 2 and "--id" in out and r.received() == before_seen and sorted(k for k in after if k != LOG) == sorted(k for k in before_files if k != LOG),
            "[tool's words] [made-up network's list] [disk] with no --id the command does not run at all (the usage message, exit code 2), and nothing was asked for or saved (criterion 4)")
    code, out = r.run(TOOL, ["download", "--source", "fake", "--index", index_arg, "--id", A(5), "--id", A(2), "--allowlist", ALLOW, "--downloads", "DOWNLOADS", "--state", "TRELLO"])
    r.check(code == 2 and "--id was given more than once" in out and r.received() == before_seen and sorted(k for k in everything_under(r.downloads) if k != LOG) == sorted(k for k in before_files if k != LOG),
            "[tool's words] [made-up network's list] [disk] with --id given twice the command does not run either, and nothing was asked for or saved")

    r.part("18. AN IDENTIFIER THAT IS NOT IN THE LOCAL INDEX: refused before Trello is asked.")
    code, out = r.run(TOOL, dl(A(99)))
    r.check(code == 1 and "the local index has no attachment with that identifier" in out and r.received() == before_seen,
            "[tool's words] [made-up network's list] refused with exit code 1; nothing was asked of the made-up Trello")

    r.part("19. A DOWNLOADS FOLDER INSIDE THIS REPOSITORY, where Git would pick the file up: refused.")
    before_tree = everything_under(PARTICIPANT)
    code, out = r.run(TOOL, ["download", "--source", "fake", "--index", index_arg, "--id", A(1), "--allowlist", ALLOW, "--downloads", OUT, "--state", "TRELLO"])
    r.check(code == 1 and "Git does not ignore that folder as a folder" in out and everything_under(PARTICIPANT) == before_tree and r.received() == before_seen,
            "[disk] refused with exit code 1; no file was added or changed anywhere in `participant`; and the made-up Trello was asked nothing")

    r.part("20. A FOLDER GIT IGNORES THE CONTENTS OF, WITH TEXT FILES TAKEN BACK.")
    repo = os.path.join(temp, "REPO")
    os.makedirs(os.path.join(repo, "dl"))
    subprocess.run(["git", "init", "-q", repo], check=True, capture_output=True)
    with open(os.path.join(repo, ".gitignore"), "w", encoding="utf-8") as f:
        f.write("dl/*\n!dl/*.txt\n")
    r.say("A temporary Git repository, REPO, made by this script, with a .gitignore of two lines:  dl/*  and  !dl/*.txt")
    probe = subprocess.run(["git", "-C", repo, "check-ignore", "-q", "--", "dl/probe"], capture_output=True).returncode
    r.say("$ git -C REPO check-ignore dl/probe      exit code %d: Git %s a file called `probe` there, though it would not ignore a .txt file" % (probe, "ignores" if probe == 0 else "does not ignore"))
    code, out = r.run(TOOL, ["download", "--source", "fake", "--index", index_arg, "--id", A(1), "--allowlist", ALLOW, "--downloads", "TRELLO/../REPO/dl", "--state", "TRELLO"])
    r.check(probe == 0 and code == 1 and "does not ignore that folder as a folder" in out and os.listdir(os.path.join(repo, "dl")) == [] and r.received() == before_seen,
            "[disk] Git does ignore `dl/probe`, and the tool still refuses the folder: it asks about the folder itself. Nothing was saved in it, and the made-up Trello was asked nothing")
    shutil.rmtree(repo)

    r.part("21. A DOWNLOAD FROM A REAL TRELLO: refused. No connection is made, so no credentials are needed to show it.")
    before_files = everything_under(r.downloads)
    code, out = r.run(TOOL, ["download", "--source", "live", "--index", index_arg, "--id", A(1), "--allowlist", ALLOW, "--downloads", "DOWNLOADS"])
    r.check(code == 1 and "a download from a real Trello is not something this tool does" in out and "Nothing was asked of Trello" in out and everything_under(r.downloads) == before_files,
            "[tool's words] [disk] refused with exit code 1, saying nothing was asked of Trello; DOWNLOADS is unchanged, the log included")

    r.part("22. THE DOWNLOAD LOG, whole, as it stands in DOWNLOADS/%s" % LOG)
    with open(os.path.join(r.downloads, LOG), encoding="utf-8") as f:
        raw = f.read().rstrip("\n").split("\n")
    r.lines += raw
    entries = log_now()
    r.check([(e["attachment"], e["outcome"]) for e in entries] == [(A(1), "saved"), (A(4), "saved")] + [(A(n), "refused") for n, _, _, _, _ in refused]
            + [(A(21), "refused"), (A(30), "refused"), ("all", "refused"), (A(99), "refused")],
            "[disk] eighteen lines, in the order the eighteen attempts were made: two saved, sixteen refused. The refusals in parts 19, 20 and 21, and the commands with no --id and with two, "
            "came before the log is opened, and are not in it")
    times = [e["time"] for e in entries]
    r.check(all(re.fullmatch(r"20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9:]{8}Z", t) for t in times) and times == sorted(times) and all(e["attachment"] for e in entries),
            "[disk] EVERY LINE HAS AN IDENTIFIER AND A TIME (criterion 7), and the times do not go backwards. That each is the time of its command was checked command by command above")
    r.check(all(len(e["sha256"] or "") == 64 for e in entries if e["outcome"] == "saved") and all(e["sha256"] is None for e in entries if e["outcome"] == "refused"),
            "[disk] each saved file's line has its SHA-256 checksum (stretch); a refused attempt has none, because nothing was kept")
    r.check(not any(name in "\n".join(raw) for name in ("Quarterly Report (final) v2!.PDF", "authorized_keys", "planted", ".profile", "setup.exe", "drive.example")),
            "[disk] the log does not hold the names Trello gave the hostile or the awkward files, nor a link's address. It does hold the names files were SAVED under, which carry letters taken from Trello's names")

    r.part("23. THE REQUEST LOG, over both records: the watcher outside the tool, then everything the made-up network received")
    seen_sockets = r.sockets_seen()
    r.say("The file SOCKETS, whole, after every command of both records: %s" % ("(empty: no attempt to open a network connection)" if seen_sockets == [] else seen_sockets))
    r.check(seen_sockets == [], "[socket watcher] in the two syncs and in every download above, the tool made no attempt to open a network connection or look up a host. No link was visited")
    r.run(FAKE, ["received", "--state", "TRELLO"])
    seen = r.received()
    wanted_paths = {"/cards/attach01", "/cards/%s" % fake_trello.CARD, "/cards/%s/attachments" % fake_trello.CARD}
    r.check(all(row["path"] in wanted_paths or re.fullmatch(r"/cards/%s/attachments/80a0[0-9a-f]{20}(/download)?" % fake_trello.CARD, row["path"]) for row in seen),
            "[made-up network's list] every path the tool asked for is the card, its list of attachments, one attachment by its identifier, or one attachment's contents. None is a link's address")
    r.check(r.contents_asked_for() == [A(1), A(4), A(10), A(11), A(12)],
            "[made-up network's list] the contents of five files were asked for: the two that were saved, and the three whose fault is inside the file. For the other thirteen attempts no contents were asked for")

    r.part("24. EVERY FILE IN DOWNLOADS, listed by this script")
    final = everything_under(r.downloads)
    for name in sorted(final):
        path = os.path.join(r.downloads, name)
        r.say("  %-62s %8d bytes   mode %o   sha256 %s" % (name, os.path.getsize(path), os.stat(path).st_mode & 0o777, final[name][:16]))
    r.check(sorted(final) == [A(1) + "-release-notes.txt", A(4) + "-quarterly-report-final-v2.pdf", LOG],
            "[disk] three files: the two that were saved, and the log. Nothing from the sixteen refused attempts, and no temporary file")
    r.check(all(os.stat(os.path.join(r.downloads, name)).st_mode & 0o111 == 0 for name in final), "[disk] none is marked as a program")
    status = subprocess.run(["git", "-C", REPO, "status", "--porcelain", "--untracked-files=all"], capture_output=True, text=True)
    r.check(status.returncode == 0 and "attachments.md" in status.stdout and not any(word in status.stdout for word in ("release-notes", "quarterly-report", LOG)),
            "[disk] Git answered when asked for this repository's state (its answer names the index page, so it is a real answer), and lists none of those three files. "
            "It would list one only if a copy had been saved inside the repository")
    r.say("")
    r.say("WHAT THIS DOES NOT SHOW. A download from a real Trello: this tool refuses one. The scan is a short list of patterns and not antivirus.")
    r.say("DOWNLOADS is deleted when this script ends, the two made-up files with it.")
    return r.close()


def main():
    inside = subprocess.run(["git", "-C", PARTICIPANT, "rev-parse", "--is-inside-work-tree"], capture_output=True, text=True)
    if inside.returncode != 0 or inside.stdout.strip() != "true":
        print("This script runs only inside the repository: some of its checks ask Git. Git does not find a repository here. Nothing was run and nothing was written.")
        return 1
    temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-tatt-record-"))
    try:
        ok = [no_download(temp), explicit_download(temp)]
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    tests = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=os.path.join(PARTICIPANT, SKILL), capture_output=True, text=True, timeout=600)
    tail = (tests.stdout + tests.stderr).strip().split("\n")
    passed = tests.returncode == 0 and tail[-1] == "OK"
    with open(os.path.join(ATTEMPT, "logs", "tests.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("$ cd %s && python3 -B -m unittest discover -s tests\n%s\n\n%s\n" % (SKILL, "\n".join(tail), "THE TESTS PASSED." if passed else "THE TESTS DID NOT PASS. Exit code %d." % tests.returncode))
    print("tests.txt: %s" % (tail[-3] + " " + tail[-1] if passed else "THE TESTS DID NOT PASS"))
    return 0 if all(ok) and passed else 1


if __name__ == "__main__":
    sys.exit(main())
