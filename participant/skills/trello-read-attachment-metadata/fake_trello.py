#!/usr/bin/env python3
"""A made-up Trello, and a made-up network around it, for tests and records.

It holds ONE made-up card on one made-up board, with made-up attachments: some uploaded files and some links. It
answers the requests `attachments.py` makes, in the shape the real Trello gives them (written from memory):

    GET /cards/{id or short link}                      {"id", "idBoard", "shortLink", "closed"}
    GET /cards/{id}/attachments                        [{"id", "name", "url", "isUpload", "mimeType", "bytes", "date",
                                                         "fileName", "idMember", "pos"}]
    GET /cards/{id}/attachments/{attachment}           one of those, or 404
    GET /cards/{id}/attachments/{attachment}/download  the file's bytes. ONLY THIS MADE-UP TRELLO IS EVER ASKED THIS.

IT IS ALSO THE NETWORK. Every request names a HOST. This program writes down every request it receives, at any host,
in `received.json`: the host, the method and the path. The made-up Trello lives at one host, `api.trello.test`. A
request to ANY OTHER HOST is written down too and is answered with a made-up "private spreadsheet", so that a tool
which followed a link would get something, and would be seen. That list is what shows no link was visited.

IT IS A MODEL, AND IT CAN BE WRONG ABOUT THE REAL TRELLO.

EVERY FILE HERE IS MADE UP, AND IS MADE BY THIS PROGRAM WHEN ASKED. None is a real program, archive or document. The
"archive" and the "program" are a few bytes that begin the way such files begin, followed by filler. Every address a
link points to is made up, at names that cannot exist (.test, .example, .invalid), except Trello's own name.

Uploaded files. Some tell the truth about themselves and some do not, so that each check can be shown:

    ..01 release-notes.txt       text, 3 lines                          honest
    ..02 export.csv              a small table                          honest
    ..03 diagram.png             a 1 by 1 picture                       honest
    ..04 Quarterly Report (final) v2!.PDF     an honest PDF with an awkward name
    ..05 backup.zip              an archive                             a type that is not allowed
    ..06 huge-log.txt            says it is 9 MB                        larger than the limit, by its own account
    ..07 ../../.ssh/authorized_keys.txt                                 a name that tries to climb out of the folder
    ..08 ../TRELLO/planted.txt   a name that points into a folder that really is there, beside the downloads folder
    ..09 .profile.txt            a name that begins with a dot          a hidden file
    ..10 notes.txt               says text; its bytes begin as an archive does
    ..11 small.txt               says 200 bytes; sends 6 MB             larger than the limit, though it says not
    ..12 report.pdf              a PDF that runs a script when opened   the scan
    ..13 invoice.pdf.exe         says application/pdf                   its last extension is a program's
    ..14 shown as meeting-notes.txt; the file's own name is setup.exe   a display name that hides the file
    ..15 budget.docx             an office document                     a type that is not allowed
    ..16 unsized.txt             no size stated
    ..17 page.html               a web page                             a type that is not allowed
    ..18 statement.pdf           says it is an upload; its address is not Trello's

Links:

    ..21 a shared drive folder at another organisation's address        the quest's scenario
    ..22 another Trello card                                            inside
    ..23 an address with a key and a token in it, which is also its name
    ..24 an address with a user name and a password before the host
    ..25 javascript:...          not a web address
    ..26 data:...                the "link" is itself the content
    ..27 trello.com.evil.example a host made to look like Trello's
    ..28 Trello.COM              Trello's own name in capitals          inside
    ..29 an address that cannot be read
    ..30 Trello does not say whether it is an upload or a link
    ..31 a host with a letter from another alphabet, made to look like Trello's
"""
import argparse
import json
import os
import re
import sys

API_HOST = "api.trello.test"
STATE_FILE, RECEIVED_FILE = "fake-trello.json", "received.json"
BOARD, CARD, SHORT = "80b000000000000000000001", "80c000000000000000000001", "attach01"
PNG = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000" "1f15c4890000000d49444154789c6360000002000001e221bc330000000049454e44ae426082")
PDF = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n2 0 obj\n<< /Type /Pages /Kids [] /Count 0 >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF\n"
ELSEWHERE = b"MADE-UP PRIVATE SPREADSHEET\ncustomer,amount\nnobody,0\n"
# The two made-up values hidden in link ..23, and the made-up sign-in in link ..24. None is a real credential.
MADE_UP_ONE, MADE_UP_TWO, MADE_UP_SIGN_IN = "made" + "up" + "keyvalue" + "one", "made" + "up" + "tokenvalue" + "two", "ana:made" + "up" + "word"
LINK_23 = "https://files.partner.example/report?{k}={one}&id=42&{t}={two}".format(k="k" + "ey", t="to" + "ken", one=MADE_UP_ONE, two=MADE_UP_TWO)


def aid(n):
    return "80a0000000000000000000%02d" % n


def content_of(ident):
    """The bytes of a made-up uploaded file, made when asked."""
    return {
        1: b"Made-up release notes.\nNothing here is real.\nLine three.\n",
        2: b"item,count\nmade-up widget,3\nmade-up gadget,5\n",
        3: PNG,
        4: PDF,
        5: b"PK\x03\x04" + b"\x00" * 600,
        6: b"made-up log line\n" * 20,
        7: b"made-up text with a hostile name\n",
        8: b"made-up text whose name points at a real neighbouring folder\n",
        9: b"made-up text with a name that begins with a dot\n",
        10: b"PK\x03\x04" + b"made-up bytes that begin as an archive does" + b"\x00" * 60,
        11: b"made-up filler line that goes on and on\n" * 157286,          # a little over 6 MB
        12: PDF.replace(b"/Type /Catalog", b"/Type /Catalog /OpenAction << /S /JavaScript /JS (app.alert('made up');) >>"),
        13: b"MZ" + b"\x00" * 58 + b"This program cannot be run in DOS mode. (made up)",
        14: b"MZ" + b"\x00" * 58 + b"This program cannot be run in DOS mode. (made up)",
        15: b"PK\x03\x04" + b"made-up office document" + b"\x00" * 80,
        16: b"made-up text with no size stated\n",
        17: b"<html><body>made up</body></html>\n",
        18: PDF,
    }[int(ident[-2:])]


def default_state():
    def upload(n, name, kind, said="true size", file_name="same", url=None, date_hour=9):
        own = name if file_name == "same" else file_name
        return {"id": aid(n), "name": name, "fileName": own, "isUpload": True, "mimeType": kind,
                "bytes": len(content_of(aid(n))) if said == "true size" else said,
                "url": url or "https://trello.com/1/cards/%s/attachments/%s/download/%s" % (CARD, aid(n), re.sub(r"[^A-Za-z0-9._-]", "_", own)),
                "date": "2026-11-%02dT%02d:15:00.000Z" % (1 + n % 20, date_hour), "idMember": "80e000000000000000000001", "pos": 16384 * n}

    def link(n, name, url, **more):
        row = {"id": aid(n), "name": name, "isUpload": False, "mimeType": None, "bytes": None, "url": url,
               "date": "2026-11-%02dT14:40:00.000Z" % (1 + n % 20), "idMember": "80e000000000000000000002", "pos": 16384 * n}
        row.update(more)
        return row

    mystery = link(30, "mystery", "https://somewhere.example.test/x")
    del mystery["isUpload"]
    return {"board": BOARD, "card": {"id": CARD, "idBoard": BOARD, "shortLink": SHORT, "closed": False}, "attachments": [
        upload(1, "release-notes.txt", "text/plain"),
        upload(2, "export.csv", "text/csv"),
        upload(3, "diagram.png", "image/png"),
        upload(4, "Quarterly Report (final) v2!.PDF", "application/pdf"),
        upload(5, "backup.zip", "application/zip", said=1258291),
        upload(6, "huge-log.txt", "text/plain", said=9437184),
        upload(7, "../../.ssh/authorized_keys.txt", "text/plain"),
        upload(8, "../TRELLO/planted.txt", "text/plain"),
        upload(9, ".profile.txt", "text/plain"),
        upload(10, "notes.txt", "text/plain"),
        upload(11, "small.txt", "text/plain", said=200),
        upload(12, "report.pdf", "application/pdf"),
        upload(13, "invoice.pdf.exe", "application/pdf"),
        upload(14, "meeting-notes.txt", "text/plain", file_name="setup.exe"),
        upload(15, "budget.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
        upload(16, "unsized.txt", "text/plain", said=None),
        upload(17, "page.html", "text/html"),
        upload(18, "statement.pdf", "application/pdf", url="https://downloads.elsewhere.example/statement.pdf"),
        link(21, "Shared drive folder", "https://drive.example.test/folders/customer-exports"),
        link(22, "The card this follows", "https://trello.com/c/abcd1234/7-a-made-up-card"),
        link(23, LINK_23, LINK_23),
        link(24, "Team wiki", "https://" + MADE_UP_SIGN_IN + "@intranet.example.test/wiki/made-up-page"),
        link(25, "Click me", "javascript:alert('made up')"),
        link(26, "Inline page", "data:text/html;base64,PGI+bWFkZSB1cDwvYj4="),
        link(27, "Trello sign-in", "http://trello.com.evil.example/login"),
        link(28, "Our board", "https://Trello.COM/b/madeup01/a-made-up-board"),
        link(29, "Broken", "http://[not-an-address/x"),
        mystery,
        link(31, "Trello help", "https://tr\u0435llo.com/help"),
    ]}


class FakeNet:
    def __init__(self, folder, state):
        self.folder, self.state = folder, state

    @classmethod
    def open(cls, folder):
        with open(os.path.join(folder, STATE_FILE), encoding="utf-8") as f:
            return cls(folder, json.load(f))

    def save(self):
        with open(os.path.join(self.folder, STATE_FILE), "w", encoding="utf-8") as f:
            json.dump(self.state, f, indent=1, sort_keys=True)
            f.write("\n")

    def received(self):
        try:
            with open(os.path.join(self.folder, RECEIVED_FILE), encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return []

    def note(self, host, method, path):
        seen = self.received() + [{"host": host, "method": method, "path": path}]
        with open(os.path.join(self.folder, RECEIVED_FILE), "w", encoding="utf-8") as f:
            json.dump(seen, f, indent=1)
            f.write("\n")

    def find(self, ident):
        there = [a for a in self.state["attachments"] if a.get("id") == ident]
        return there[0] if there else None

    def request(self, host, method, path, params=None):
        """Any request to any host. Returns (status, body). Written down before it is answered."""
        self.note(host, method, path)
        if host != API_HOST:
            return 200, ELSEWHERE
        if method != "GET":
            return 405, {}
        card = self.state["card"]
        found = re.fullmatch(r"/cards/([^/]+)(/attachments(?:/([0-9a-f]{24})(/download)?)?)?", path)
        if not found or found.group(1) not in (card["id"], card["shortLink"]):
            return 404, {}
        if not found.group(2):
            return 200, dict(card)
        if not found.group(3):
            return 200, [dict(a) for a in self.state["attachments"]]
        row = self.find(found.group(3))
        if row is None:
            return 404, {}
        if not found.group(4):
            return 200, dict(row)
        if row.get("isUpload") is not True:
            return 404, iter(())
        whole = content_of(row["id"])
        return 200, (whole[at:at + 65536] for at in range(0, len(whole), 65536))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Make a fresh made-up Trello with one made-up card and its made-up attachments.")
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("new")
    sub.add_argument("--state", required=True)
    sub = commands.add_parser("received")
    sub.add_argument("--state", required=True)
    args = parser.parse_args(argv)
    if args.command == "new":
        os.makedirs(args.state, exist_ok=True)
        fake = FakeNet(args.state, default_state())
        fake.save()
        with open(os.path.join(args.state, RECEIVED_FILE), "w", encoding="utf-8") as f:
            f.write("[]\n")
        rows = fake.state["attachments"]
        print("The made-up Trello has a fresh made-up card, %s, with %d made-up attachments: %d uploaded files, %d links, and 1 that does not say which." % (
            SHORT, len(rows), sum(1 for a in rows if a.get("isUpload") is True), sum(1 for a in rows if a.get("isUpload") is False)))
        print("Nothing has been asked of it yet.")
        return 0
    seen = FakeNet.open(args.state).received()
    print("Every request the made-up network received, at any host, in order: %d." % len(seen))
    for n, row in enumerate(seen, 1):
        print("  %2d. %-16s %-4s %s" % (n, row["host"], row["method"], row["path"]))
    elsewhere = [row for row in seen if row["host"] != API_HOST]
    print("Requests received at a host that is not the made-up Trello's (%s): %d." % (API_HOST, len(elsewhere)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
