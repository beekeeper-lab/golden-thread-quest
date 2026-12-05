#!/usr/bin/env python3
"""Plants one bug at a time in a COPY of the attachments tool and runs the tests against the copy. A bug the tests do
not notice is a hole in the tests. The real files are never changed: every copy is in a temporary folder.

Each bug is one piece of `attachments.py` replaced by another. If a piece is not found exactly once, the bug could
not be planted and the script says so and fails: a bug that was never planted would otherwise count as caught.

THE LIST IS ONE SOMEBODY CHOSE. "All caught" means these were caught. It is not a measure of the tests.

Run from anywhere:  python3 -B scripts/planted_bugs.py      Writes logs/planted-bugs.txt at the end.
Exit code 0 if every bug was planted and caught, 1 if not. Nothing is written in the repository while it runs.
"""
import concurrent.futures
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)
PARTICIPANT = os.path.abspath(os.path.join(ATTEMPT, "..", "..", ".."))
SKILL = os.path.join(PARTICIPANT, "skills", "trello-read-attachment-metadata")

BUGS = [
    # ---- a sync that fetches or visits
    ("a sync visits every link", '    listed = read_listing(conn, card["id"])\n', '    listed = read_listing(conn, card["id"])\n    [conn.get(raw["url"]) for raw in listed if isinstance(raw, dict) and raw.get("isUpload") is False]\n'),
    ("a sync fetches the first file's contents", '    listed = read_listing(conn, card["id"])\n', '    listed = read_listing(conn, card["id"])\n    [conn.content(card["id"], raw["id"]) for raw in listed[:1]]\n'),
    ("a sync asks about each attachment one by one", '    listed = read_listing(conn, card["id"])\n', '    listed = read_listing(conn, card["id"])\n    [conn.get("/cards/%s/attachments/%s" % (card["id"], raw["id"])) for raw in listed[:2]]\n'),
    ("a second sync writes the index again", '        if before[0] != hashlib.sha256(index_text.encode("utf-8")).hexdigest():', '        if True:'),
    ("a sync prints each address", 'a["attached"] or "no date", a["where"],', 'a["attached"] or "no date", a["target"] or a["where"],'),
    # ---- a link's address
    ("`token` is not a secret word", '"key", "token", "secret",', '"key", "secret",'),
    ("`key` is not a secret word", 'SECRET_WORDS = ("key", "token",', 'SECRET_WORDS = ("token",'),
    ("`sig` is not a secret word", '"pass", "sig", "auth",', '"pass", "auth",'),
    ("`pass` and `password` are not secret words", '"password", "passwd", "pwd", "pass", ', '"passwd", "pwd", '),
    ("parts split by ; are not looked at", 'for piece in re.split(r"([&;])", text):', 'for piece in re.split(r"([&])", text):'),
    ("the part after # is never cleaned", 'fragment = scrub_pairs(parts.fragment, cut) if "=" in parts.fragment else parts.fragment', 'fragment = parts.fragment'),
    ("the query is never cleaned", 'query = scrub_pairs(parts.query, cut) if parts.query else ""', 'query = parts.query'),
    ("what is not a web address is kept whole", '''        kept = "[no scheme; %d characters, not kept]" % len(text) if scheme is None else''', '''        kept = text if True else'''),
    ("javascript: counts as a web address", 'if scheme not in ("http", "https"):', 'if scheme not in ("http", "https", "javascript"):'),
    ("an address that cannot be read is kept whole", '''    unreadable = {"target": "%s://[an address that cannot be read; not kept]" % scheme,''', '''    unreadable = {"target": text,'''),
    ("an address is never cut short", '    if len(target) > 500:', '    if len(target) > 500000:'),
    ("a host with odd letters is kept as it is", '            host = host.encode("idna").decode("ascii").lower()\n', '            pass\n'),
    ("a dot at the end of a host is kept", 'host = host.rstrip(".").lower()', 'host = host.lower()'),
    ("the port is dropped", '":%d" % port if port is not None else ""', '""'),
    # ---- inside or outside
    ("a host that only ends in the letters of an inside host is inside", 'host.endswith("." + inside)', 'host.endswith(inside)'),
    ("a host that contains an inside host is inside", 'any(host == inside or', 'any(inside in host or'),
    ("only the exact host is inside", 'any(host == inside or host.endswith("." + inside) for inside in inside_hosts)', 'any(host == inside for inside in inside_hosts)'),
    ("everything is inside", '        return "inside"\n    return "outside"', '        return "inside"\n    return "inside"'),
    ("the list of inside hosts accepts anything", '        ok = isinstance(hosts, list) and all(isinstance(h, str) and re.fullmatch(r"[a-z0-9]([a-z0-9.-]{0,250}[a-z0-9])?", h) and "." in h for h in hosts)', '        ok = isinstance(hosts, list)'),
    # ---- what is recorded
    ("an attachment that does not say what it is counts as a link", '"link" if raw.get("isUpload") is False else "not stated"', '"link"'),
    ("an attachment that does not say what it is counts as an upload", 'kind = "uploaded file" if raw.get("isUpload") is True else', 'kind = "uploaded file" if raw.get("isUpload") is not False else'),
    ("an upload's Trello address is saved", '"target": None if trellos else address["target"],', '"target": address["target"],'),
    ("an upload at another host counts as held by Trello", 'trellos = kind == "uploaded file" and address["web"] and address["host"] in TRELLO_HOSTS', 'trellos = kind == "uploaded file"'),
    ("a date is not rewritten in UTC", '.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")\n        except (ValueError, OverflowError):\n            continue', '.strftime("%Y-%m-%dT%H:%M:%SZ")\n        except (ValueError, OverflowError):\n            continue'),
    ("a size that is not a number is recorded", '"stated_size": raw["bytes"] if a_size(raw.get("bytes")) else None,', '"stated_size": raw.get("bytes"),'),
    ("true counts as a size", '    return type(value) is int and 0 <= value', '    return isinstance(value, int) and 0 <= value'),
    ("a negative size counts", '    return type(value) is int and 0 <= value', '    return type(value) is int'),
    ("a name is saved uncleaned", '    kept_name = scrub_text(name, 200, secrets)', '    kept_name = name'),
    ("the file's own name is not recorded", '"file_name": scrub_text(file_name, 200, secrets) if file_name is not None else None,', '"file_name": None,'),
    ("the list is not sorted", '    attachments.sort(key=lambda a: a["id"])\n', ''),
    ("one attachment listed twice is accepted", '    if len(set(idents)) != len(idents):', '    if False:'),
    ("a listing that is not a list is accepted", '    if status != 200 or not isinstance(body, list):', '    if status != 200:'),
    ("a live verdict says the file could be asked for", '("could not be asked for: this tool does not download from a real Trello. Its kind, name, stated type and stated size would pass the first checks" if live else', '("could be asked for" if live else'),
    # ---- the page
    ("an address is written where it can be clicked", 'cell(a["target"]) + (" (cut: %s)"', 'a["target"] + (" (cut: %s)"'),
    ("a name is written without code marks", '        name = cell(a["name"]) +', '        name = a["name"] +'),
    ("outside is not marked", 'where = "**OUTSIDE**" if a["where"] == "outside" else a["where"]', 'where = a["where"]'),
    # ---- the card and the lists
    ("a board that is not on the allowlist is read", '    if body["idBoard"] not in boards:', '    if False:'),
    ("an answer about another card is accepted", '    if ref not in (body["id"], body["shortLink"]):', '    if False:'),
    ("any text is taken as a card", '    if not (SHORT.fullmatch(args.card) or TRELLO_ID.fullmatch(args.card)):', '    if False:'),
    ("an index of another card is written over", '    if old is not None and (old["card"].get("id"), old.get("source")) != (card["id"], source):', '    if False:'),
    ("any file is taken for an index", '    if not good_index(index):\n        raise Refused("the index on disk is not one this tool wrote. It is left as it is")', '    if False:\n        pass'),
    ("a link in place of the index is written through", '        if os.path.islink(path) or os.path.isdir(path) or (os.path.exists(path) and os.stat(path).st_nlink > 1):', '        if False:'),
    ("a page that is not ours is written over", '            if f.read(len(PAGE_HEADING.encode("utf-8"))) != PAGE_HEADING.encode("utf-8"):', '            if False:'),
    ("--name may hold a path", '    if not NAME.fullmatch(name):', '    if False:'),
    # ---- the checks on what Trello states
    ("a slash in a name is accepted", '    if "/" in name or "\\\\" in name:', '    if False:'),
    ("only a forward slash is refused", '    if "/" in name or "\\\\" in name:', '    if "/" in name:'),
    ("`..` in a name is accepted", '    if ".." in name:', '    if False:'),
    ("a colon in a name is accepted", '    if ":" in name:', '    if False:'),
    ("a name that begins with a dot is accepted", '    if name.startswith("."):', '    if False:'),
    ("a name that ends with a space or a dot is accepted", '    if name != name.strip() or name.endswith("."):', '    if False:'),
    ("a name of any length is accepted", '    if len(name) > 255:', '    if False:'),
    ("a hostile name is repaired, not refused", '''    check_hostile(name)
    if "." not in name:''', '''    name = os.path.basename(name.replace("\\\\", "/")).lstrip(".") or name
    if "." not in name:'''),
    ("the name shown on the card is not checked (what Trello states)", '        check_hostile(raw.get("name"))\n        try:\n            extension = check_type(check_name(raw["fileName"]), raw.get("mimeType"))', '        try:\n            extension = check_type(check_name(raw["fileName"]), raw.get("mimeType"))'),
    ("the name shown on the card is not checked (at download)", '            check_hostile(raw.get("name"))\n        try:\n            extension = check_name(name)', '            pass\n        try:\n            extension = check_name(name)'),
    ("the name shown on the card is the one judged", '    return raw["fileName"] if isinstance(raw.get("fileName"), str) and raw["fileName"] else raw.get("name")', '    return raw.get("name")'),
    ("programs are allowed", 'ALLOWED = {\n', 'ALLOWED = {\n    "exe": (("application/pdf", "text/plain", "application/octet-stream"), "text"),\n'),
    ("archives are allowed", 'ALLOWED = {\n', 'ALLOWED = {\n    "zip": (("application/zip",), b"PK"),\n'),
    ("office documents are allowed", 'ALLOWED = {\n', 'ALLOWED = {\n    "docx": (("application/vnd.openxmlformats-officedocument.wordprocessingml.document",), b"PK"),\n'),
    ("web pages are allowed", 'ALLOWED = {\n', 'ALLOWED = {\n    "html": (("text/html",), "text"),\n'),
    ("the stated type need not go with the extension", '    if stated not in ALLOWED[extension][0]:', '    if False:'),
    ("the stated type is matched by its beginning", '    if stated not in ALLOWED[extension][0]:', '    if not any(stated.startswith(t) for t in ALLOWED[extension][0]):'),
    ("the limit is 50 MB", 'SIZE_LIMIT = 5 * 1024 * 1024', 'SIZE_LIMIT = 50 * 1024 * 1024'),
    ("a file of exactly the limit is refused", '    if stated_size > SIZE_LIMIT:', '    if stated_size >= SIZE_LIMIT:'),
    ("no stated size is accepted", '    if not a_size(stated_size):\n        raise Check("the size", "Trello does not state a size that is a whole number of bytes")', '    if stated_size is None:\n        return'),
    ("a link passes the check of the kind", '    if raw.get("isUpload") is False:\n        raise Check', '    if False:\n        raise Check'),
    ("an attachment that does not say what it is passes the check of the kind", '    if raw.get("isUpload") is not True:', '    if raw.get("isUpload") not in (True, None):'),
    ("an upload at any address passes the check of the kind", '    if not (address["web"] and address["host"] in TRELLO_HOSTS):', '    if False:'),
    ("a host under trello.com counts as Trello's own", 'address["host"] in TRELLO_HOSTS):', 'address["host"].endswith("trello.com")):'),
    # ---- the checks on the file
    ("how a picture or PDF begins is not looked at", '        if not data.startswith(how):', '        if False:'),
    ("a zero byte in text is accepted", '    if b"\\x00" in data:', '    if False:'),
    ("text that begins as another kind of file is accepted", '    for start, what in OTHER_KINDS:\n        if data.startswith(start):\n            raise Check("what the bytes are", "the file is named as text and begins', '    for start, what in ():\n        if data.startswith(start):\n            raise Check("what the bytes are", "the file is named as text and begins'),
    ("text that is not UTF-8 is accepted", '''        raise Check("what the bytes are", "the file is named as text and is not readable as text (UTF-8)")''', '''        text = ""'''),
    ("a .json file need not be JSON", '    if how == "json":\n        try:', '    if how == "nothing":\n        try:'),
    ("the scan does not look for the antivirus test string", '    if TEST_STRING_HALVES[0] + TEST_STRING_HALVES[1] in data:', '    if False:'),
    ("the scan does not look for a program", '    if b"This program cannot be run in DOS mode" in data or b"\\x7fELF" in data:', '    if False:'),
    ("the scan does not look for a Linux program", ' or b"\\x7fELF" in data:', ':'),
    ("the scan does not look for a private key", '''    if re.search(rb"-----BEGIN [A-Z ]*PRIVATE KEY( BLOCK)?-----|PuTTY-User-Key-File", data):''', '    if False:'),
    ("the scan does not look inside a PDF", '    if extension == "pdf":\n        # A PDF', '    if extension == "nothing":\n        # A PDF'),
    ("a PDF's #-codes are not undone", '''        undone = re.sub(rb"#([0-9A-Fa-f]{2})", lambda m: bytes([int(m.group(1), 16)]), data)''', '        undone = data'),
    ("the scan misses /Launch in a PDF", '(b"/Launch", "an instruction to start a program"), ', ''),
    ("the scan misses /AA in a PDF", '(b"/AA", "something set to run by itself"),', ''),
    ("a PDF mark is found inside a longer word", '''            if re.search(re.escape(mark) + rb"(?![A-Za-z])", undone):''', '            if mark in undone:'),
    ("the scan does not look for a script's first line", '''        if text.lstrip("\\ufeff \\t\\r\\n").startswith("#!"):''', '        if False:'),
    ("the scan does not look for a script tag", '''        if re.search(r"<\\s*script\\b", text, re.I):''', '        if False:'),
    ("the scan does not look for a frame or javascript:", '''        if re.search(r"<\\s*iframe\\b|javascript\\s*:", text, re.I):''', '        if False:'),
    ("the scan does not look for a formula in a CSV", '        if extension == "csv":', '        if extension == "nothing":'),
    ("a formula after a semicolon is missed", '''            for cell in re.split(r"[,;\\t\\r\\n]", text):''', '''            for cell in re.split(r"[,\\r\\n]", text):'''),
    ("a formula that begins with @ is missed", 'if bare[:1] in ("=", "+", "-", "@",', 'if bare[:1] in ("=", "+", "-",'),
    # ---- the download
    ("a download from a real Trello is tried", '            if args.command == "download" and args.source == "live":', '            if False:'),
    ("an index made from a real Trello is accepted", '    if index["source"] != "fake":', '    if False:'),
    ("`--id` may be anything", '        if not TRELLO_ID.fullmatch(args.id):', '        if False:'),
    ("an attachment that is not in the index is fetched from Trello's list", '''        if not recorded:
            raise Refused("the local index has no attachment with that identifier. A download names an attachment already in the index: sync first")''', '''        if not recorded:
            recorded = [one_attachment(conn.get("/cards/%s/attachments/%s" % (card["id"], args.id))[1], index["inside_hosts"])]'''),
    ("the index's word that it is a link is not looked at", '        if recorded[0]["kind"] != "uploaded file":', '        if False:'),
    ("an attachment Trello no longer describes is still fetched", '''        if status != 200 or not isinstance(raw, dict) or raw.get("id") != args.id:
            raise Refused("Trello did not describe''', '''        if status != 200 and False:
            raise Refused("Trello did not describe'''),
    ("the type is not checked at download", '        try:\n            check_type(extension, raw.get("mimeType"))\n        except Check as no:\n            raise Check(no.which, "%s%s" % (no, note))', '        pass'),
    ("the stated size is not checked at download", '        check_size(stated_size)\n        say("     passed: the stated size is within the limit.")', '        say("     passed: the stated size is within the limit.")'),
    ("a file already there is written over (the first look)", '        if os.path.lexists(target):', '        if False:'),
    ("a file already there is written over (the write)", '            os.link(temporary, path)\n            os.unlink(temporary)', '            os.replace(temporary, path)'),
    ("bytes are counted against the limit only", '            if count > SIZE_LIMIT or count > stated_size:', '            if count > SIZE_LIMIT:'),
    ("bytes are not counted as they arrive", '            if count > SIZE_LIMIT or count > stated_size:', '            if False:'),
    ("fewer bytes than stated are accepted", '        if len(data) != stated_size:', '        if len(data) > stated_size:'),
    ("pieces that are not bytes are accepted", '            if not isinstance(piece, (bytes, bytearray)) or taken > MAX_PIECES:', '            if taken > MAX_PIECES:'),
    ("any number of pieces is accepted", '            if not isinstance(piece, (bytes, bytearray)) or taken > MAX_PIECES:', '            if not isinstance(piece, (bytes, bytearray)):'),
    ("a file Trello refuses to send is saved empty", '        if status != 200:\n            raise Refused("Trello did not send the file (status %d)" % status)', '        if False:\n            pass'),
    ("how the bytes begin is not checked at download", '        check_bytes(extension, data)\n', ''),
    ("the scan is not run at download", '            scan(extension, data)\n        except (ValueError, RecursionError):', '            pass\n        except (ValueError, RecursionError):'),
    ("the saved name is Trello's name", '    return "%s-%s.%s" % (ident, slug or "attachment", "jpg" if extension == "jpeg" else extension)', '    return "%s-%s" % (ident, name)'),
    ("the saved name does not begin with the identifier", '    return "%s-%s.%s" % (ident, slug or "attachment", "jpg" if extension == "jpeg" else extension)', '    return "%s.%s" % (slug or "attachment", "jpg" if extension == "jpeg" else extension)'),
    ("the saved name keeps capitals", '    stem = name.rsplit(".", 1)[0].casefold()', '    stem = name.rsplit(".", 1)[0]'),
    ("the saved name may be any length", '.strip("-")[:40].strip("-")', '.strip("-")'),
    ("a saved name can end in a dash", '.strip("-")[:40].strip("-")', '.strip("-")[:40]'),
    ("a saved file can be read by everyone", '        os.chmod(temporary, 0o600 if private else 0o644)', '        os.chmod(temporary, 0o644)'),
    ("a saved file is marked as a program", '        os.chmod(temporary, 0o600 if private else 0o644)', '        os.chmod(temporary, 0o700 if private else 0o644)'),
    ("a refused download exits 0", '    code, target, saved = 2, None, False', '    code, target, saved = 0, None, False'),
    ("a saved download exits 2", '        code = 0\n    except Check as no:', '        code = 2\n    except Check as no:'),
    # ---- outside source control
    ("a folder Git does not ignore is accepted", '    if asked.returncode != 0:\n        raise Refused("%s is inside a Git repository and Git does not ignore', '    if False:\n        raise Refused("%s is inside a Git repository and Git does not ignore'),
    ("Git is asked about a file in the folder, not the folder", 'check-ignore", "-q", "--", folder]', 'check-ignore", "-q", "--", os.path.join(folder, "probe")]'),
    ("Git's settings from the environment are used", 'capture_output=True, timeout=20, env=clean)', 'capture_output=True, timeout=20)'),
    ("the top of a repository is accepted", '    if folder == git_at:', '    if False:'),
    ("other kinds of repository are not looked for", '        for mark in OTHER_REPOSITORIES:', '        for mark in ():'),
    ("only the folder itself is looked at for a repository", '        parent = os.path.dirname(at)\n        if parent == at:\n            break', '        break'),
    ("Git failing counts as outside", '        raise Refused("%s is inside a Git repository, and Git could not be asked whether it ignores that folder" % option)', '        return "Git could not be asked"'),
    ("a live sync may write anywhere", '        if "local-data" not in folder.split(os.sep):', '        if False:'),
    ("a live sync may write inside source control", '        outside_source_control(folder, "--out-dir")\n', ''),
    # ---- the log
    ("the log line has no time", '    entry = {"time": now_utc(),', '    entry = {"time": None,'),
    ("the log line has no identifier", '"attachment": shown(args.id, 30), "outcome": "refused",', '"attachment": None, "outcome": "refused",'),
    ("the log line has no checksum", 'bytes=len(data), sha256=hashlib.sha256(data).hexdigest())', 'bytes=len(data), sha256=None)'),
    ("the checksum is of something else", 'bytes=len(data), sha256=hashlib.sha256(data).hexdigest())', 'bytes=len(data), sha256=hashlib.sha256(b"").hexdigest())'),
    ("the log line does not say where the file was saved", 'entry.update(outcome="saved", saved_as=os.path.basename(target),', 'entry.update(outcome="saved", saved_as=None,'),
    ("a refusal by a check is not given its reason in the log", '        entry.update(check=no.which, reason=str(no))\n        say("     REFUSED BY THIS CHECK.")', '        say("     REFUSED BY THIS CHECK.")'),
    ("a refusal before the checks is not logged with its reason", '        entry.update(check="before the checks", reason=str(no))', '        pass'),
    ("the words of an unforeseen error go into the log", 'entry.update(check="something unforeseen", reason=type(surprise).__name__)', 'entry.update(check="something unforeseen", reason=str(surprise))'),
    ("a file whose line could not be written is left there", '''        if saved:
            try:
                os.unlink(target)
            except OSError:''', '''        if saved:
            try:
                pass
            except OSError:'''),
    ("a link in place of the log is written through", '''    if os.path.islink(path) or (os.path.lexists(path) and (not os.path.isfile(path) or os.stat(path).st_nlink > 1)):
        raise Refused("the download log in that folder is a link''', '''    if False:
        raise Refused("the download log in that folder is a link'''),
    ("the log can be read by everyone", 'getattr(os, "O_NOFOLLOW", 0), 0o600)', 'getattr(os, "O_NOFOLLOW", 0), 0o644)'),
    # ---- a real Trello
    ("a real Trello can be asked anything", '''        if not re.fullmatch(r"/cards/[A-Za-z0-9]{8,24}(/attachments)?", path):''', '        if False:'),
    ("a real Trello can be asked about one attachment", '''r"/cards/[A-Za-z0-9]{8,24}(/attachments)?"''', '''r"/cards/[A-Za-z0-9]{8,24}(/attachments(/[0-9a-f]{24})?)?"'''),
    ("a real request is a POST", 'urllib.parse.urlencode(params) if params else ""), method="GET")', 'urllib.parse.urlencode(params) if params else ""), method="POST")'),
    ("the key and the token go in the address", '''        request = urllib.request.Request(API + path + ("?" + urllib.parse.urlencode(params) if params else ""), method="GET")''',
     '''        request = urllib.request.Request(API + path + "?" + urllib.parse.urlencode(dict(params or {}, key=key, token=token)), method="GET")'''),
    ("redirects are followed", 'opener = opener or urllib.request.build_opener(NoRedirect)', 'opener = opener or urllib.request.build_opener()'),
    ("a redirect is allowed by the handler", '    def redirect_request(self, *args, **kwargs):\n        return None', '    def redirect_request(self, *args, **kwargs):\n        return urllib.request.HTTPRedirectHandler.redirect_request(self, *args, **kwargs)'),
    ("a real connection can ask for a file's contents", '''    return Connection(get, "api.trello.com"), [key, token]''', '''    return Connection(get, "api.trello.com", lambda card, ident: (200, iter(()))), [key, token]'''),
    ("a credential with a stray character is used", '        if not CREDENTIAL.fullmatch(value):', '        if False:'),
    ("a failed request's words are shown", '''raise Refused("Trello could not be reached (%s)" % type(getattr(err, "reason", err)).__name__)''', '''raise Refused("Trello could not be reached (%s)" % err)'''),
    ("the output does not say it was searched", '''        text += "\\n\\nThe output above was searched for the API key and the token: neither found."''', '        pass'),
    ("--state is accepted against a real Trello", '''                if args.state:
                    raise Refused("--state is for the made-up Trello only")''', '''                if False:
                    pass'''),
    # ---- what the output says about requests
    ("a request that is not a GET is not noticed", '        return all(method.startswith("GET") and body is False for method, _, body in self.sent)', '        return True'),
    ("a request with a body is not noticed", 'method.startswith("GET") and body is False for', 'method.startswith("GET") for'),
    ("requests for contents are not counted", '''        return sum(1 for _, path, _ in self.sent if path.endswith("/download"))''', '        return 0'),
    ("a failed request is not counted", '            self.sent.append(("?", path, None))\n', ''),
    ("a request for contents is not written down", '''        self.sent.append(("GET (asked of the made-up Trello)", "/cards/%s/attachments/%s/download" % (card, ident), False))\n''', ''),
    # ---- --log
    ("--log may have any ending", '    if not log_to.endswith(".txt"):', '    if False:'),
    ("--log may be written over anything", '''            or (os.path.lexists(log_to) and not already.startswith(tuple(start.encode("utf-8") for start in LOG_STARTS)))):''', '            or False):'),
    ("--log may be in the downloads folder", 'any(same_file(log_to, path) for path in own) or inside\n', 'any(same_file(log_to, path) for path in own)\n'),
    # ---- brought up to date, and added, after the two readers
    ("a sync prints each name", 'shown(a["stated_type"], 24) if A_TYPE.fullmatch(a["stated_type"])', 'shown(a["name"], 24) if True'),
    ("%-codes are never undone", '        again = urllib.parse.unquote(text)\n', '        again = text\n'),
    ("a secret word is matched with capitals as they are", '    plain = decoded(text).casefold()', '    plain = decoded(text)'),
    ("the sign-in before the host is kept", '"[%s]" % host if ":" in host else host, ":%d" % port if port is not None else "", scrub_path(parts.path, cut),', 'parts.netloc, "", scrub_path(parts.path, cut),'),
    ("this run's own key and token are not cut from an address", '            text = re.sub(re.escape(secret), REMOVED, text, flags=re.I)\n', '            pass\n'),
    ("this run's own key and token are not cut from a name", '            out = re.sub(re.escape(secret), REMOVED, out, flags=re.I)', '            pass'),
    ("an address in a name is not cleaned", 'out = AN_ADDRESS.sub(lambda m: scrub_address(m.group(0), secrets)["target"] or "", seen(text))', 'out = seen(text)'),
    ("a | in a name breaks the table", '''(str(text).replace("`", "'").replace("|", "¦")''', '''(str(text).replace("`", "'")'''),
    ("a backtick in a name ends the code marks", '''(str(text).replace("`", "'").replace("|", "¦")''', '''(str(text).replace("|", "¦")'''),
    ("an unseen character in a name is accepted", '    if has_unseen(name):\n        raise Check("the name", "the name has a character', '    if False:\n        raise Check("the name", "the name has a character'),
    ("a device's name is accepted", '    if any(piece.strip().casefold() in DEVICE_NAMES for piece in name.split(".")[:-1] or [name]):', '    if False:'),
    ("the scan does not look for a zip archive", '    if b"PK\\x03\\x04" in data or b"Rar!', '    if b"Rar!'),
    ("what Trello says now is not checked for its kind", '        check_kind(raw)\n        if fingerprint(raw) != recorded[0]["fingerprint"]:', '        if fingerprint(raw) != recorded[0]["fingerprint"]:'),
    ("what Trello says now is not compared with the index", '        if fingerprint(raw) != recorded[0]["fingerprint"]:', '        if False:'),
    ("the log is opened after Trello is asked", '    log = open_log(downloads)                       # before anything is asked of Trello\n', '    conn.get("/cards/%s" % index["card"]["id"])\n    log = open_log(downloads)\n'),
    ("a credential about to be saved does not stop the run", '    if any(secret and secret.casefold() in ("\\n".join(LINES) + index_text + page_text).casefold() for secret in secrets):', '    if False:'),
    ("a credential in the output is shown", '    if any(secret and secret.casefold() in text.casefold() for secret in secrets):\n        print("STOPPED', '    if False:\n        print("STOPPED'),
    ("a sync follows every link with a connection of its own", '    kept_name = scrub_text(name, 200, secrets)\n', "    if kind == 'link' and address['web']:\n        try:\n            urllib.request.build_opener(NoRedirect).open(raw['url'], timeout=5)\n        except Exception:\n            pass\n    kept_name = scrub_text(name, 200, secrets)\n"),
    ("an address with a backslash is read", '    if "\\\\" in text or has_unseen(text) or', '    if has_unseen(text) or'),
    ("an address with something unseen in it is read", ' or has_unseen(text) or any(ch.isspace() for ch in text) or', ' or any(ch.isspace() for ch in text) or'),
    ("an address with a space, a tab or a line ending in it is read", ' or any(ch.isspace() for ch in text) or', ' or'),
    ("an address that still holds this run's token in %-codes is kept", ' or any(secret and secret.casefold() in decoded(text).casefold() for secret in secrets):\n        return unreadable', ':\n        return unreadable'),
    ("%-codes are undone once only", '    for _ in range(5):\n        again = urllib.parse.unquote(text)', '    for _ in range(1):\n        again = urllib.parse.unquote(text)'),
    ("a secret word is looked for in a part's name only", '        elif secret_word_in(piece):\n', '        elif equals and secret_word_in(name):\n'),
    ("a value with an @ in it is kept", '        elif "@" in decoded(value if equals else piece):', '        elif False:'),
    ("a secret written into the path is kept", '        if "=" in decoded(piece) and secret_word_in(piece):', '        if False:'),
    ("a secret after a word and = or : in a name is kept", '    out = SECRET_PAIR.sub(lambda m: m.group(1) + "=" + REMOVED, out)\n', ''),
    ("a secret after a word and : in a name is kept", 'A-Za-z0-9_.%%-]*)\\s*[=:]\\s*', 'A-Za-z0-9_.%%-]*)\\s*[=]\\s*'),
    ("a sign-in in a name is kept", '    out = SIGN_IN.sub(REMOVED + "@", out)\n', ''),
    ("a stated type that is not a type is kept", '    return head.lower() if A_TYPE.fullmatch(head) else "[not a type; %d characters, not kept]" % len(value)', '    return head.lower() if A_TYPE.fullmatch(head) else value[:80]'),
    ("what follows a ; in a stated type is kept", '    head = value.split(";")[0].strip()\n', '    head = value.strip()\n'),
    ("a stated type may have a space in it", '{0,100}/[A-Za-z0-9][A-Za-z0-9!#$&^_.+-]{0,100}")', '{0,100}/[A-Za-z0-9][A-Za-z0-9!#$&^_.+ -]{0,100}")'),
    ("the checksum of what Trello says leaves out the name", 'for k in ("id", "name", "fileName",', 'for k in ("id", "fileName",'),
    ("the checksum of what Trello says leaves out the address", '"bytes", "date", "url")]', '"bytes", "date")]'),
    ("the checksum of what Trello says leaves out the date", '"bytes", "date", "url")]', '"bytes", "url")]'),
    ("what Trello says now is compared after cutting", '        if fingerprint(raw) != recorded[0]["fingerprint"]:', '        if one_attachment(raw, index["inside_hosts"])["name"] != recorded[0]["name"]:'),
    ("the card's board is not checked again at download", '        if read_card(conn, card["id"], boards)["id"] != card["id"]:', '        if False:'),
    ("`--id` may be given twice", '        if getattr(namespace, self.dest, None) is not None:\n            parser.error', '        if False:\n            parser.error'),
    ("a control character in text is accepted", '    if any(unicodedata.category(ch) == "Cc" and ch not in "\\t\\n\\r" for ch in text):', '    if False:'),
    ("the escape character in text is accepted", 'unicodedata.category(ch) == "Cc" and ch not in "\\t\\n\\r" for', 'unicodedata.category(ch) == "Cc" and ch not in "\\t\\n\\r\\x1b" for'),
    ("the scan does not look for a rar archive", ' or b"Rar!\\x1a\\x07" in data', ''),
    ("the scan does not look for a 7z archive", ' or b"7z\\xbc\\xaf\\x27\\x1c" in data', ''),
    ("formatting characters count as seen", 'unicodedata.category(ch) in ("Cc", "Cf", "Cs",', 'unicodedata.category(ch) in ("Cc", "Cs",'),
    ("the blank Hangul letter counts as seen", 'code in (0xFFA0, 0x115F,', 'code in (0x115F,'),
    ("variation selectors count as seen", '0xFE00 <= code <= 0xFE0F or 0xE0100 <= code <= 0xE01EF', '0xE0100 > code'),
    ("a device name is judged at the start of the name only", '    if any(piece.strip().casefold() in DEVICE_NAMES for piece in name.split(".")[:-1] or [name]):', '    if name.split(".")[0].casefold() in DEVICE_NAMES:'),
    ("a backslash in a cell is kept", '.replace("\\\\", "⧵")', ''),
    ("an index without the card's short link is accepted", '            and isinstance(index["card"].get("short"), str) and SHORT.fullmatch(index["card"]["short"]) is not None\n', ''),
    ("an index without a checksum for each attachment is accepted", '\n                    and isinstance(a["fingerprint"], str) for a in', ' for a in'),
    ("an answer of any size is read", '            if len(raw) > MAX_ANSWER:', '            if False:'),
    ("a log place that cannot be checked is still written", '                wanted, log_to = log_to, None           # nothing is saved there until the place has been accepted\n', '                wanted = log_to\n'),
    ("the folder for --log is made if it is not there", '            with open(log_to, "w", encoding="utf-8") as f:', '            os.makedirs(os.path.dirname(os.path.abspath(log_to)), exist_ok=True)\n            with open(log_to, "w", encoding="utf-8") as f:'),
    ("printing fails on a terminal that cannot show a letter", '    except UnicodeEncodeError:\n        print(text.encode("ascii", "backslashreplace").decode("ascii"))', '    except UnicodeEncodeError:\n        raise'),
    ("a made-up Trello that is not there is not a plain refusal", '                except (OSError, ValueError):\n                    raise Refused("--state does not hold', '                except ZeroDivisionError:\n                    raise Refused("--state does not hold'),
    ("the time in the log is not the clock", '    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")', '    return "2000-01-01T00:00:00Z"'),
    ("the time in the log is five hours off and called UTC", '    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")', '    return (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=5)).strftime("%Y-%m-%dT%H:%M:%SZ")'),
    ("what is typed as --id goes into the log uncut", '"attachment": shown(args.id, 30), "outcome": "refused",', '"attachment": args.id, "outcome": "refused",'),
    ("an index made from the other Trello is written over", '(old["card"].get("id"), old.get("source")) != (card["id"], source)', '(old["card"].get("id"),) != (card["id"],)'),
    ("`access` is not a secret word", '"otp", "access", "bearer",', '"otp", "bearer",'),
    ("`private` is not a secret word", '"bearer", "private")', '"bearer")'),
    ("a JPEG is judged by two bytes", '"jpg": (("image/jpeg",), b"\\xff\\xd8\\xff"),', '"jpg": (("image/jpeg",), b"\\xff\\xd8"),'),
    ("text that begins as a GIF is accepted", '(b"GIF8", "a GIF picture"),', ''),
    ("text that begins as a Windows program is accepted", '(b"MZ", "a Windows program"), ', ''),
    ("text that begins as a rar archive is accepted", '(b"Rar!", "an archive (rar)"), ', ''),
    ("the scan misses a PGP private key block", 'PRIVATE KEY( BLOCK)?-----', 'PRIVATE KEY-----'),
    ("Jujutsu repositories are not looked for", '".svn", ".jj", ".bzr"', '".svn", ".bzr"'),
    ("CVS repositories are not looked for", '"_FOSSIL_", "CVS")', '"_FOSSIL_")'),
    ("the count of cleaned addresses is wrong", 'sum(1 for a in links if a["target_cut"])))', 'sum(1 for a in links if a["target_cut"] and a["kind"] == "link")))'),
    ("the card's short link may be any text", 'isinstance(body.get("shortLink"), str) and SHORT.fullmatch(body["shortLink"]) and', 'isinstance(body.get("shortLink"), str) and'),
    ("spaces around an address make it unreadable", '    text, cut = raw.strip(" "), []', '    text, cut = raw, []'),
]

NOT_PLANTED = [
    ("a host with a space in it is accepted", "an address with a space anywhere in it is refused before its host is looked at, so the later look at the host never decides alone."),
    ("this run's token in other capitals is left in an address", "an address that still holds the token in any spelling is then not kept at all, so the token is not saved either way."),
    ("bytes are counted against the stated size only", "the stated size has already been checked against the limit, so counting against the limit as well is a second guard that never decides alone."),
    ("a network error's own words are passed on", "they are dropped a second time where the refusal is worded, so they are not shown either way."),
    ("what Trello says in refusing is read", "the words of a refusal would be read into memory and never used: only the status is."),
    ("--log may be one of the tool's own files", "every one of those files ends in .json or .md or does not begin as an output of this tool, so two other rules already refuse it."),
    ("--log may be a link (one of the two places that say no)", "a link is refused in two places: by name, and because what it points at is not read as an earlier output. Taking one away leaves the other."),
    ("the host is not put in small letters", "Python's own reading of an address already gives the host in small letters, so nothing changes that can be seen."),
    ("an address with no host that is not Trello's passes `where_of`", "`where_of` asks for a host before it compares; an address without one has no host to compare."),
]


BASELINE = [0]          # how many tests run against the copy with no bug in it


def run_tests(folder):
    done = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=folder, capture_output=True, text=True, timeout=900)
    tail = (done.stdout + done.stderr).strip().split("\n")
    return done.returncode, tail


def plant(source, bug, temp, number):
    label, old, new = bug
    if source.count(old) != 1:
        return label, "COULD NOT BE PLANTED (the piece was found %d times)" % source.count(old), ""
    folder = os.path.join(temp, "bug-%03d" % number, "skill")
    os.makedirs(os.path.join(folder, "tests"))
    shutil.copy(os.path.join(SKILL, "fake_trello.py"), folder)
    shutil.copy(os.path.join(SKILL, "tests", "test_attachments.py"), os.path.join(folder, "tests"))
    shutil.copy(os.path.join(SKILL, "tests", "watch_sockets.py"), os.path.join(folder, "tests"))
    with open(os.path.join(folder, "attachments.py"), "w", encoding="utf-8") as f:
        f.write(source.replace(old, new))
    code, tail = run_tests(folder)
    shutil.rmtree(os.path.dirname(folder), ignore_errors=True)
    if code == 0:
        return label, "MISSED", ""
    ran = [line for line in tail if line.startswith("Ran ")]
    if not ran or int(ran[-1].split()[1]) < BASELINE[0]:
        return label, "COULD NOT BE PLANTED (the copy with this bug could not be loaded, so the tests never ran against it)", ""
    return label, "caught", tail[-1]


def git_state():
    done = subprocess.run(["git", "-C", PARTICIPANT, "status", "--porcelain", "--untracked-files=all"], capture_output=True, text=True)
    return done.returncode, done.stdout


def main():
    only = sys.argv[1:]
    with open(os.path.join(SKILL, "attachments.py"), encoding="utf-8") as f:
        source = f.read()
    before = git_state()
    temp = os.path.realpath(tempfile.mkdtemp(prefix="gtq-tatt-bugs-"))
    lines = ["Planted bugs: one at a time, in a copy of attachments.py, with the tests run against the copy",
             "trello-read-attachment-metadata, attempt trello-attempt-014. Made by scripts/planted_bugs.py.", ""]
    try:
        clean = os.path.join(temp, "clean", "skill")
        shutil.copytree(SKILL, clean, ignore=shutil.ignore_patterns("__pycache__"))
        code, tail = run_tests(clean)
        lines.append("FIRST, THE COPY WITH NO BUG IN IT: %s  (%s)" % ("the tests pass" if code == 0 else "THE TESTS FAIL", tail[-3] if len(tail) > 2 else ""))
        lines.append("  One test is skipped in a copy: it asks about a folder of this repository, which a copy is not in.")
        lines.append("  A bug counts as caught only if every test ran against the copy and one failed. A copy that could not be loaded counts as not planted.")
        lines.append("")
        if code != 0:
            print("\n".join(lines + tail[-30:]))
            return 1
        BASELINE[0] = int([line for line in tail if line.startswith("Ran ")][-1].split()[1])
        bugs = [b for b in BUGS if not only or any(word in b[0] for word in only)]
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(lambda pair: plant(source, pair[1], temp, pair[0]), enumerate(bugs)))
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    after = git_state()
    caught = [r for r in results if r[1] == "caught"]
    missed = [r for r in results if r[1] == "MISSED"]
    unplanted = [r for r in results if r[1].startswith("COULD NOT")]
    for label, outcome, how in results:
        lines.append("  %-8s %s%s" % (outcome if outcome in ("caught", "MISSED") else "NOT PLANTED", label, "" if outcome in ("caught", "MISSED") else "   " + outcome))
    lines += ["", "PLANTED: %d. CAUGHT BY THE TESTS: %d. MISSED: %d. COULD NOT BE PLANTED: %d." % (len(results) - len(unplanted), len(caught), len(missed), len(unplanted))]
    if missed:
        lines.append("MISSED: " + "; ".join(r[0] for r in missed))
    lines += ["", "THOUGHT OF AND NOT PLANTED, because the change cannot be seen from outside:"]
    lines += ["  %s: %s" % pair for pair in NOT_PLANTED]
    same = before == after and before[0] == 0
    lines += ["", "Git was asked for the state of the repository before and after, and answered both times: %s." % (
        "the same state, so no bug was left in a real file" if same else "NOT THE SAME STATE, OR GIT COULD NOT ANSWER"),
        "", "This is a list somebody chose. It says these bugs are caught. It does not say the tests are complete."]
    text = "\n".join(lines) + "\n"
    if not only:
        with open(os.path.join(ATTEMPT, "logs", "planted-bugs.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    print("\n".join(line for line in lines if not line.startswith("  caught")))
    return 0 if not missed and not unplanted and same else 1


if __name__ == "__main__":
    sys.exit(main())
