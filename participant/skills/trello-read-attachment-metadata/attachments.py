#!/usr/bin/env python3
"""Records what is attached to a Trello card WITHOUT FETCHING ANY OF IT, and fetches one uploaded file only when a
person names it, after checks. IT ONLY READS TRELLO.

    attachments.py sync     --source live|fake --card CARD --allowlist FILE --inside FILE --out-dir DIR --name NAME
                            [--state DIR] [--log FILE.txt]
    attachments.py download --source fake --index DIR/NAME.json --id ID --allowlist FILE --downloads DIR --state DIR
                            [--log FILE.txt]
    attachments.py limits

A CARD CAN HAVE TWO KINDS OF THING ATTACHED. An UPLOADED FILE is held by Trello. A LINK is an address somewhere else,
which somebody typed. Trello says which is which (`isUpload`).

A SYNC DOWNLOADS NOTHING AND VISITS NOTHING. It asks Trello for the card and for its list of attachments, and writes
two files in DIR:

    NAME.json    for each attachment: Trello's identifier, its name, whether it is an uploaded file or a link, the
                 type and size Trello states, when it was attached, and for a link where it points
    NAME.md      the same as an index, to be read

There is no code in `sync` that asks for a file's contents, and no code anywhere in this file that sends a request
to an address read from an attachment. Every request is built from Trello's own address and identifiers.

A LINK IS WRITTEN DOWN AND NEVER VISITED. Its address is taken apart as text and written again, cleaned, before it
is saved anywhere. What is saved is therefore not always letter for letter what Trello gave: the host is put in
small letters, and a host with letters that are not a to z is rewritten in plain letters (and said to be).
    - a sign-in before the host (user:password@) is cut
    - what follows a ? or a # is looked at part by part (parts are divided by & and ;). A part is cut to its name
      when one of these words is ANYWHERE in it, name or value, with its %-codes undone up to five times: key,
      token, secret, password, passwd, pwd, pass, sig, auth, credential, session, sid, jwt, code, otp, access,
      bearer, private. So is a part with an @ in its value (a sign-in, or an email address)
    - a piece of the path written as name=value with one of those words in it is cut
    - this run's own key and token are cut wherever they are, in any capitals; an address that still holds one in
      another spelling (%-codes) is not kept
    - AN ADDRESS WITH A BACKSLASH, A SPACE, A TAB, A LINE ENDING OR A CHARACTER THAT CANNOT BE SEEN IS NOT READ AT
      ALL, and is not kept: a browser and this program would not agree where it leads. It is flagged outside
    - an address that is not http or https (javascript:, data:, file:, mailto: and the rest) is NOT KEPT: only its
      scheme and its length are. So is an address that cannot be read
THAT IS A LIST OF WORDS. A secret in the path that is not written as name=value, or under a word not on the list,
is kept. In an attachment's NAME, every address (scheme://...) is cleaned the same way, because Trello names a link
after its address; elsewhere in a name, what follows a word with one of those words in it and a = or a : is cut,
and so is a sign-in written as user:password@. A secret written into a name in other ways is kept.

THE TYPE TRELLO STATES is somebody's text too. It is kept and printed only when it is shaped like a type
(`text/plain`): the part before any `;`, in small letters. Anything else is not kept: only its length is.

INSIDE OR OUTSIDE. --inside FILE is a list a person writes: {"inside_hosts": ["trello.com"]}. A link is INSIDE when
its host is one on the list or ends in a dot and one on the list. Every other link is OUTSIDE, and so is one whose
address cannot be read or is not a web address. This compares names. It does not show who runs the host.

A DOWNLOAD HAPPENS ONLY WHEN A PERSON NAMES ONE ATTACHMENT BY ITS IDENTIFIER, with --id. There is no "all", no
pattern and no list. One command fetches at most one file. The identifier must already be in the local index, as an
uploaded file. A LINK IS NEVER DOWNLOADED, whatever is asked: there is no code that could.

A DOWNLOAD FROM A REAL TRELLO IS REFUSED. This tool has never fetched a real attachment, and the way a real Trello
hands one over has not been tried. `download --source live` is refused before anything is asked.

THE NAME, THE TYPE AND THE SIZE ARE CLAIMS FROM A STRANGER. Before one byte is saved, in this order:

    0. the kind     it must be an uploaded file, by the index and by what Trello says now, with an address that is
                    Trello's. The card is read again and its board must still be on the allowlist. Everything
                    Trello says about the attachment now (uncut: a checksum of it is kept in the index) must be
                    what it said when the index was made: if not, sync again
    1. the name     REFUSED, NOT REPAIRED, if it has a path in it (/ or \\), a "..", a colon, a character that cannot
                    be seen, a dot at its start, a space or dot at its end, or is a name Windows keeps for a device.
                    Trello gives an upload two names: the one shown on the card, which anyone can change, and the
                    file's own (`fileName`). Both are checked, and THE FILE'S OWN NAME IS THE ONE JUDGED
    2. the type     the LAST extension of the name must be on the allowed list, and the type Trello states must be
                    one that goes with that extension. `limits` prints the list. Anything not on it is refused:
                    archives, programs, scripts, office documents, web pages, and names with no extension
    3. the size     Trello must state a size, and it must be within the limit
    ... only then is the file asked for ...
    4. the bytes    are counted as they arrive. If they pass the limit the fetch is stopped and nothing is kept.
                    If their number is not the size Trello stated, refused
    5. how they begin  the first bytes must be what the extension says. THIS LOOKS AT THE BEGINNING ONLY for a
                    picture or a PDF. Text must be text all through: readable as UTF-8, with no zero byte, no
                    control character but tab and line endings, and not beginning as an archive, a program or
                    another kind of file begins
    6. a scan       for a short list of known patterns. NOT ANTIVIRUS: a file that passes it is not thereby safe

A REFUSAL SAYS WHICH CHECK AND WHY, AND KEEPS NOTHING. The bytes are held in memory until every check has passed.

THE NAME FROM TRELLO IS NEVER USED AS A PATH. The name the file is saved under is built by this tool:

    <Trello's identifier>-<letters, digits and dashes taken from the name, at most 40>.<the allowed extension>

A file already there is not written over.

A DOWNLOADED FILE IS SAVED OUTSIDE SOURCE CONTROL. --downloads must be a folder that is in no repository this tool
can find, or a folder that Git says it ignores AS A FOLDER. Anywhere else is refused. The file is saved readable and
writable by its owner only, and never marked as a program. THIS TOOL NEVER OPENS OR RUNS WHAT IT SAVES.

EVERY ATTEMPT FOR WHICH TRELLO COULD BE ASKED ANYTHING IS WRITTEN TO A LOG in the downloads folder,
`download-log.jsonl`, one line each: the time (this computer's clock, in UTC), the card, the attachment's identifier
(at most 30 characters of what was typed), whether it was saved or refused and why, and for a saved file its name on
disk, its size and its SHA-256 checksum. THE LOG IS OPENED BEFORE ANYTHING IS ASKED OF TRELLO. If a file was saved
and its line cannot be written, the file is taken away again. A REFUSAL THAT COMES BEFORE THE LOG IS OPENED IS NOT IN
IT, and in each of these nothing has been asked of Trello: a command line that cannot be read (no --id, or two); a
--log place that is refused; a download from a real Trello; a made-up Trello that is not there; a downloads folder
that is missing or refused; an allowlist that cannot be read; an index that is missing, is not this tool's, or was
made from a real Trello; a log that cannot be opened.

THE CARD'S BOARD MUST BE ON THE ALLOWLIST: a file with {"sandbox_boards": [ids]}.

NAMES AND ADDRESSES ARE OTHER PEOPLE'S TEXT. They are kept in the index. A sync never prints them: its output names
attachments by identifier, with the kind, the size, the date, the stated type when it is shaped like a type, and
this tool's own words. A live sync writes its INDEX AND ITS PAGE only inside a folder named `local-data` that is
outside source control (in no repository, or ignored by Git). Its printed output, and so a --log of it, may be
saved anywhere. No person is kept: Trello's answer says who attached each thing, and that is dropped unread.

For a live sync the key and the token come from the environment variables TRELLO_API_KEY and TRELLO_API_TOKEN.
Neither is stored. They are sent in a header, never in an address. The output, the index and the page are searched
for both before anything is shown or saved.

Exit codes: 0 done; 1 REFUSED before the checks, or something could not be read or written; 2 a download REFUSED BY
A CHECK, or a command line that could not be read (then nothing ran at all). In a refusal no attachment is saved; a
download's refusal adds a line to the log. If a sync writes its index and then cannot write its page, it says so.
"""
import argparse
import datetime
import hashlib
import http.client
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

FORMAT = "trello-attachments/1"
API = "https://api.trello.com/1"
TRELLO_HOSTS = ("trello.com", "api.trello.com")
TRELLO_ID = re.compile(r"[0-9a-f]{24}")
SHORT = re.compile(r"[A-Za-z0-9]{8}")
NAME = re.compile(r"[a-z][a-z0-9-]{0,60}")
CREDENTIAL = re.compile(r"[A-Za-z0-9._~+/=-]{8,400}")
PAGE_HEADING = "# Attachments · "
LOG_STARTS = ("Card:", "REFUSED", "STOPPED:", "Download asked for:", "The limits")
LOG_NAME = "download-log.jsonl"
OTHER_REPOSITORIES = (".hg", ".svn", ".jj", ".bzr", ".fslckout", "_FOSSIL_", "CVS")
DEVICE_NAMES = ("con", "prn", "aux", "nul", "conin$", "conout$") + tuple("com%d" % n for n in range(1, 10)) + tuple("lpt%d" % n for n in range(1, 10))
SECRET_WORDS = ("key", "token", "secret", "password", "passwd", "pwd", "pass", "sig", "auth", "credential", "session", "sid", "jwt", "code", "otp", "access", "bearer", "private")
REMOVED = "[REDACTED]"
MAX_PIECES = 20000
SIZE_LIMIT = 5 * 1024 * 1024
TIMEOUT_SECONDS = 30
A_TYPE = re.compile(r"[A-Za-z0-9][A-Za-z0-9!#$&^_.+-]{0,100}/[A-Za-z0-9][A-Za-z0-9!#$&^_.+-]{0,100}")
MAX_ANSWER = 20 * 1024 * 1024
AN_ADDRESS = re.compile(r"[A-Za-z][A-Za-z0-9+.-]{0,20}://\S+")
SECRET_PAIR = re.compile(r"([A-Za-z0-9_.%%-]*(?:%s)[A-Za-z0-9_.%%-]*)\s*[=:]\s*(?!\[REDACTED\])[^\s&;]+" % "|".join(SECRET_WORDS), re.I)
SIGN_IN = re.compile(r"[^\s/@:]+:[^\s/@]+@")
KINDS = ("uploaded file", "link", "not stated")

# ---------------------------------------------------------------- the limits
# extension: (the types Trello may state for it, how its first bytes are judged). Anything not here is refused.
ALLOWED = {
    "txt": (("text/plain",), "text"),
    "md": (("text/plain", "text/markdown"), "text"),
    "csv": (("text/csv", "text/plain"), "text"),
    "json": (("application/json",), "json"),
    "png": (("image/png",), b"\x89PNG\r\n\x1a\n"),
    "jpg": (("image/jpeg",), b"\xff\xd8\xff"),
    "jpeg": (("image/jpeg",), b"\xff\xd8\xff"),
    "pdf": (("application/pdf",), b"%PDF-"),
}
# How other kinds of file begin. Text that begins like one of these is not text.
OTHER_KINDS = [(b"PK\x03\x04", "an archive (zip, or an office document)"), (b"MZ", "a Windows program"), (b"\x7fELF", "a Linux program"),
               (b"\xcf\xfa\xed\xfe", "a Mac program"), (b"\xfe\xed\xfa", "a Mac program"), (b"\xca\xfe\xba\xbe", "a program"),
               (b"%PDF-", "a PDF"), (b"\x89PNG", "a PNG picture"), (b"\xff\xd8\xff", "a JPEG picture"), (b"GIF8", "a GIF picture"),
               (b"Rar!", "an archive (rar)"), (b"7z\xbc\xaf", "an archive (7z)"), (b"\x1f\x8b", "a compressed file (gzip)"), (b"BZh", "a compressed file (bzip2)")]
TEST_STRING_HALVES = (b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$", b"EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*")

OWN_NAME_NOTE = ". This is about the file's own name, which is not the name shown on the card"

LINES = []


class Refused(Exception):
    """Something could not be read, or a place could not be used. The message is the reason."""


class Check(Exception):
    """One of the checks on an attachment refused it. `which` names the check; the message is the reason."""

    def __init__(self, which, reason):
        Exception.__init__(self, reason)
        self.which = which


def say(text=""):
    LINES.append(text)


def unseen(ch):
    """Whether a character cannot be seen on a screen or changes how its neighbours are shown: control characters,
    formatting characters, characters with no meaning, line and paragraph separators, and a list of blank ones."""
    code = ord(ch)
    return (unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp") or 0xFE00 <= code <= 0xFE0F or 0xE0100 <= code <= 0xE01EF
            or 0x180B <= code <= 0x180F or code in (0xFFA0, 0x115F, 0x1160, 0x3164, 0x2800, 0x034F, 0x00A0))


def has_unseen(text):
    return any(unseen(ch) for ch in text)


def seen(text):
    return "".join("?" if unseen(ch) else ch for ch in text)


def shown(text, limit=80):
    return seen(str(text))[:limit]


def type_word(value):
    """The type Trello states, as it may be saved or printed: the plain `type/subtype` and nothing after it. Text
    that is not shaped like a type is other people's text and is NOT KEPT."""
    if not isinstance(value, str) or not value.strip():
        return "none stated"
    head = value.split(";")[0].strip()
    return head.lower() if A_TYPE.fullmatch(head) else "[not a type; %d characters, not kept]" % len(value)


def fingerprint(raw):
    """One code for everything Trello says about an attachment, as Trello says it, uncut. A download compares it."""
    said = [raw.get(k) for k in ("id", "name", "fileName", "isUpload", "mimeType", "bytes", "date", "url")]
    return hashlib.sha256(json.dumps(said, sort_keys=True, default=str, ensure_ascii=True).encode("utf-8")).hexdigest()


def emit(text):
    """Prints, also on a terminal that cannot show every letter."""
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode("ascii", "backslashreplace").decode("ascii"))


def in_utc(value):
    if not isinstance(value, str):
        return None
    for shape in ("%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S%z"):
        try:
            return datetime.datetime.strptime(value, shape).astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        except (ValueError, OverflowError):
            continue
    return None


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def size_text(count):
    return "%d bytes" % count if count < 1024 else "%.1f KB" % (count / 1024.0) if count < 1024 * 1024 else "%.1f MB" % (count / 1048576.0)


def a_size(value):
    return type(value) is int and 0 <= value


def file_sum(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except FileNotFoundError:
        return None


def same_file(a, b):
    try:
        if os.path.exists(a) and os.path.exists(b):
            return os.path.samefile(a, b)
    except OSError:
        pass
    return os.path.realpath(a).casefold() == os.path.realpath(b).casefold()


def listing(folder):
    """Every file in a folder and below it, as sorted paths from the folder, with sizes."""
    out = []
    for root, _, names in os.walk(folder):
        for name in names:
            path = os.path.join(root, name)
            out.append((os.path.relpath(path, folder), os.lstat(path).st_size))
    return sorted(out)


# ---------------------------------------------------------------- a link's address: cleaned, never visited


def decoded(text):
    """%-codes undone, as many times as it takes (at most five)."""
    for _ in range(5):
        again = urllib.parse.unquote(text)
        if again == text:
            break
        text = again
    return text


def secret_word_in(text):
    plain = decoded(text).casefold()
    return any(word in plain for word in SECRET_WORDS)


def scrub_pairs(text, cut):
    """What follows a ? or a #, part by part. A part is cut to its name when a secret word is ANYWHERE in it, name
    or value, with its %-codes undone: so `redirect=https://x/?token=..` is cut as `token=..` is. A part with an @
    in its value is cut too: that is a sign-in or an email address."""
    out = []
    for piece in re.split(r"([&;])", text):
        name, equals, value = piece.partition("=")
        if piece in ("&", ";", ""):
            pass
        elif secret_word_in(piece):
            piece = name + "=" + REMOVED if equals else REMOVED
            cut.append("the value of a part named like a secret")
        elif "@" in decoded(value if equals else piece):
            piece = name + "=" + REMOVED if equals else REMOVED
            cut.append("a value with an @ in it")
        out.append(piece)
    return "".join(out)


def scrub_path(path, cut):
    """A piece of the path that is written as name=value with a secret word in it is cut."""
    out = []
    for piece in re.split(r"([/;])", path):
        if "=" in decoded(piece) and secret_word_in(piece):
            piece = REMOVED
            cut.append("a piece of the path named like a secret")
        out.append(piece)
    return "".join(out)


def scrub_address(raw, secrets=()):
    """An address as it may be saved. NOTHING HERE CONTACTS ANYTHING: the address is taken apart as text.
    Returns {"target": text or None, "host": host or None, "cut": [what was cut or changed], "web": bool}."""
    if not isinstance(raw, str) or not raw.strip():
        return {"target": None, "host": None, "cut": [], "web": False}
    text, cut = raw.strip(" "), []
    for secret in secrets:
        if secret and re.search(re.escape(secret), text, re.I):
            text = re.sub(re.escape(secret), REMOVED, text, flags=re.I)
            cut.append("this run's own key or token")
    found = re.match(r"([A-Za-z][A-Za-z0-9+.-]{0,20}):", text)
    scheme = found.group(1).lower() if found else None
    if scheme not in ("http", "https"):
        kept = "[no scheme; %d characters, not kept]" % len(text) if scheme is None else "%s: [not a web address; the %d characters after it are not kept]" % (scheme, len(text) - len(scheme) - 1)
        return {"target": kept, "host": None, "cut": cut + ["everything but the scheme: it is not a web address"], "web": False}
    unreadable = {"target": "%s://[an address that cannot be read; not kept]" % scheme, "host": None, "cut": cut + ["everything but the scheme: it cannot be read"], "web": False}
    # A backslash, a space, a tab, a line ending or anything that cannot be seen: a browser and this program would
    # not agree where such an address leads, so it is not read at all. So is one that still holds this run's key
    # or token in some other spelling.
    if "\\" in text or has_unseen(text) or any(ch.isspace() for ch in text) or any(secret and secret.casefold() in decoded(text).casefold() for secret in secrets):
        return unreadable
    try:
        parts = urllib.parse.urlsplit(text)
        host, port = parts.hostname, parts.port
        if not host:
            return unreadable
        host = host.rstrip(".").lower()
        if not host.isascii():
            host = host.encode("idna").decode("ascii").lower()
            cut.append("the host, rewritten in plain letters: it has letters that are not a to z")
    except (ValueError, UnicodeError):
        return unreadable
    if not re.fullmatch(r"[a-z0-9._:-]{1,253}", host):
        return unreadable
    if parts.username is not None or parts.password is not None:
        cut.append("a sign-in before the host")
    query = scrub_pairs(parts.query, cut) if parts.query else ""
    fragment = scrub_pairs(parts.fragment, cut) if "=" in parts.fragment else parts.fragment
    target = "%s://%s%s%s%s%s" % (scheme, "[%s]" % host if ":" in host else host, ":%d" % port if port is not None else "", scrub_path(parts.path, cut),
                                  "?" + query if query else "", "#" + fragment if fragment else "")
    if len(target) > 500:
        target = target[:500]
        cut.append("everything after 500 characters")
    return {"target": target, "host": host, "cut": sorted(set(cut)), "web": True}


def scrub_text(text, limit, secrets=()):
    """Other people's text (a name), safe to save: every address in it cleaned as a link's is; anywhere else, what
    follows a word with a secret word in it and a = or a : is cut, and so is what stands before an @ with a colon in
    it (a sign-in); what cannot be seen is replaced; and it is cut to a length."""
    if not isinstance(text, str):
        return None
    out = AN_ADDRESS.sub(lambda m: scrub_address(m.group(0), secrets)["target"] or "", seen(text))
    out = SECRET_PAIR.sub(lambda m: m.group(1) + "=" + REMOVED, out)
    out = SIGN_IN.sub(REMOVED + "@", out)
    for secret in secrets:
        if secret:
            out = re.sub(re.escape(secret), REMOVED, out, flags=re.I)
    return out[:limit]


def load_inside(path):
    try:
        with open(path, encoding="utf-8") as f:
            hosts = json.load(f)["inside_hosts"]
        ok = isinstance(hosts, list) and all(isinstance(h, str) and re.fullmatch(r"[a-z0-9]([a-z0-9.-]{0,250}[a-z0-9])?", h) and "." in h for h in hosts)
    except (OSError, ValueError, KeyError, TypeError):
        ok = False
    if not ok:
        raise Refused("the list of inside hosts could not be read. It is a file with {\"inside_hosts\": [\"trello.com\"]}: whole host names, in small letters")
    return sorted(set(hosts))


def where_of(address, inside_hosts):
    host = address["host"]
    if address["web"] and host and any(host == inside or host.endswith("." + inside) for inside in inside_hosts):
        return "inside"
    return "outside"


def load_allowlist(path):
    try:
        with open(path, encoding="utf-8") as f:
            boards = json.load(f)["sandbox_boards"]
        ok = isinstance(boards, list) and all(isinstance(b, str) and TRELLO_ID.fullmatch(b) for b in boards)
    except (OSError, ValueError, KeyError, TypeError):
        ok = False
    if not ok:
        raise Refused("the allowlist could not be read. It is a file with {\"sandbox_boards\": [board ids]}")
    return boards


# ---------------------------------------------------------------- the checks on one uploaded file


def check_hostile(name):
    """Refuses a name that is hostile. Says nothing about its type."""
    if not isinstance(name, str) or not name.strip():
        raise Check("the name", "the attachment has no name")
    if "/" in name or "\\" in name:
        raise Check("the name", "the name has a path in it (a slash). A name is not a place")
    if ".." in name:
        raise Check("the name", "the name has `..` in it, which is how a path climbs out of a folder")
    if ":" in name:
        raise Check("the name", "the name has a colon in it, which on some systems names a drive or a hidden part of a file")
    if has_unseen(name):
        raise Check("the name", "the name has a character in it that cannot be seen, which can make one name look like another")
    if name.startswith("."):
        raise Check("the name", "the name begins with a dot, which makes a hidden file, and often one that a program reads when it starts")
    if name != name.strip() or name.endswith("."):
        raise Check("the name", "the name begins or ends with a space or ends with a dot, which some systems silently drop")
    if len(name) > 255:
        raise Check("the name", "the name is longer than a file name may be")
    if any(piece.strip().casefold() in DEVICE_NAMES for piece in name.split(".")[:-1] or [name]):
        raise Check("the name", "the name is one that Windows keeps for a device")


def check_name(name):
    """Refuses a name that is hostile or whose type cannot be told. Returns the extension, in small letters."""
    check_hostile(name)
    if "." not in name:
        raise Check("the type", "the name has no extension, so its type cannot be told")
    extension = name.rsplit(".", 1)[1]
    if not re.fullmatch(r"[A-Za-z0-9]{1,10}", extension):
        raise Check("the type", "the name's extension is not plain letters and digits, so it is on no list")
    return extension.lower()


def check_type(extension, stated_type):
    if extension not in ALLOWED:
        raise Check("the type", "the name ends in an extension that is not on the allowed list. Allowed: %s" % ", ".join(sorted(ALLOWED)))
    stated = stated_type.split(";")[0].strip().casefold() if isinstance(stated_type, str) else ""
    if stated not in ALLOWED[extension][0]:
        raise Check("the type", "Trello states a type that does not go with the name's extension (.%s goes with %s)" % (extension, " or ".join(ALLOWED[extension][0])))
    return extension


def check_size(stated_size):
    if not a_size(stated_size):
        raise Check("the size", "Trello does not state a size that is a whole number of bytes")
    if stated_size > SIZE_LIMIT:
        raise Check("the size", "Trello states a size of %s, and the limit is %s" % (size_text(stated_size), size_text(SIZE_LIMIT)))


def own_name(raw):
    """The name that is judged: the file's own (`fileName`) when Trello gives one, else the name shown on the card."""
    return raw["fileName"] if isinstance(raw.get("fileName"), str) and raw["fileName"] else raw.get("name")


def check_kind(raw):
    """Check 0: an uploaded file, held by Trello."""
    if raw.get("isUpload") is False:
        raise Check("the kind", "it is a link. A link is never downloaded: its address is recorded and not visited")
    if raw.get("isUpload") is not True:
        raise Check("the kind", "Trello does not say whether it is an uploaded file or a link, so it is treated as a link and not downloaded")
    address = scrub_address(raw.get("url"))
    if not (address["web"] and address["host"] in TRELLO_HOSTS):
        raise Check("the kind", "Trello says it is an uploaded file, and its address is not Trello's. It is treated as a link and not downloaded")


def check_claims(raw):
    """Checks 0 to 3: what Trello says about the attachment, before any of it is fetched. Returns the extension."""
    check_kind(raw)
    if isinstance(raw.get("fileName"), str) and raw["fileName"] and raw["fileName"] != raw.get("name"):
        check_hostile(raw.get("name"))
        try:
            extension = check_type(check_name(raw["fileName"]), raw.get("mimeType"))
        except Check as no:
            raise Check(no.which, "%s%s" % (no, OWN_NAME_NOTE))
    else:
        extension = check_type(check_name(own_name(raw)), raw.get("mimeType"))
    check_size(raw.get("bytes"))
    return extension


def check_bytes(extension, data):
    """Check 5: the bytes are what the extension says."""
    how = ALLOWED[extension][1]
    if isinstance(how, bytes):
        if not data.startswith(how):
            raise Check("what the bytes are", "the file does not begin the way a .%s file begins%s" % (extension, begins_as(data)))
        return
    if b"\x00" in data:
        raise Check("what the bytes are", "the file is named as text and has a zero byte in it, which text does not%s" % begins_as(data))
    for start, what in OTHER_KINDS:
        if data.startswith(start):
            raise Check("what the bytes are", "the file is named as text and begins the way %s begins" % what)
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise Check("what the bytes are", "the file is named as text and is not readable as text (UTF-8)")
    if any(unicodedata.category(ch) == "Cc" and ch not in "\t\n\r" for ch in text):
        raise Check("what the bytes are", "the file is named as text and has a control character in it, of the kind that drives a terminal")
    if how == "json":
        try:
            json.loads(text)
        except (ValueError, RecursionError):
            raise Check("what the bytes are", "the file is named .json and is not JSON")


def begins_as(data):
    for start, what in OTHER_KINDS:
        if data.startswith(start):
            return ". It begins the way %s begins" % what
    return ""


def scan(extension, data):
    """Check 6: a short list of known patterns. NOT antivirus."""
    if TEST_STRING_HALVES[0] + TEST_STRING_HALVES[1] in data:
        raise Check("the scan", "the file holds the test string that antivirus makers publish")
    if b"This program cannot be run in DOS mode" in data or b"\x7fELF" in data:
        raise Check("the scan", "the file has a program inside it")
    if b"PK\x03\x04" in data or b"Rar!\x1a\x07" in data or b"7z\xbc\xaf\x27\x1c" in data:
        raise Check("the scan", "the file has an archive inside it")
    if re.search(rb"-----BEGIN [A-Z ]*PRIVATE KEY( BLOCK)?-----|PuTTY-User-Key-File", data):
        raise Check("the scan", "the file holds a private key")
    if extension == "pdf":
        # A PDF may write any letter of a name as # and two hex digits. Those are undone before the marks are looked for.
        undone = re.sub(rb"#([0-9A-Fa-f]{2})", lambda m: bytes([int(m.group(1), 16)]), data)
        for mark, what in ((b"/JavaScript", "a script"), (b"/JS", "a script"), (b"/OpenAction", "something set to run when it is opened"), (b"/AA", "something set to run by itself"),
                           (b"/Launch", "an instruction to start a program"), (b"/EmbeddedFile", "another file inside it"), (b"/SubmitForm", "an instruction to send what is typed into it"),
                           (b"/GoToR", "an instruction to open another file"), (b"/RichMedia", "media that plays by itself"), (b"/XFA", "a form that can run scripts")):
            if re.search(re.escape(mark) + rb"(?![A-Za-z])", undone):
                raise Check("the scan", "the PDF has %s in it" % what)
    elif ALLOWED[extension][1] in ("text", "json"):
        text = data.decode("utf-8", "replace")
        if text.lstrip("\ufeff \t\r\n").startswith("#!"):
            raise Check("the scan", "the file's first line starts a script")
        if re.search(r"<\s*script\b", text, re.I):
            raise Check("the scan", "the file has a script tag in it")
        if re.search(r"<\s*iframe\b|javascript\s*:", text, re.I):
            raise Check("the scan", "the file has a frame or a `javascript:` address in it")
        if extension == "csv":
            for cell in re.split(r"[,;\t\r\n]", text):
                bare = cell.strip(" \"'\u00a0")
                if bare[:1] in ("=", "+", "-", "@", "\uff1d", "\uff0b", "\uff0d", "\uff20") and not re.fullmatch(r"[+-]?[0-9]+([.,][0-9]+)?%?", bare):
                    raise Check("the scan", "the CSV has a cell that begins the way a formula begins")


def saved_name(ident, name, extension):
    """The name the file is saved under. Built here. Trello's name gives it some letters and nothing else."""
    stem = name.rsplit(".", 1)[0].casefold()
    slug = re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", stem)).strip("-")[:40].strip("-")
    return "%s-%s.%s" % (ident, slug or "attachment", "jpg" if extension == "jpeg" else extension)


# ---------------------------------------------------------------- the connection: GET only, to Trello only


class Connection:
    """Every request goes through `get` and is written down. `content` exists only where the made-up Trello is
    behind it. Neither takes a host or an address: a request can only go where the connection was made to go."""

    def __init__(self, get, host, content=None):
        self._get, self.host, self._content = get, host, content
        self.sent = []

    def get(self, path, params=None):
        try:
            answer = self._get(path, params)
        except (OSError, TimeoutError) as err:
            self.sent.append(("?", path, None))
            raise Refused("Trello could not be reached (%s)" % type(getattr(err, "reason", err)).__name__)
        method, body = (answer[2], answer[3]) if len(answer) == 4 else ("GET (asked of the made-up Trello)", False)
        self.sent.append((method, path, body))
        return answer[0], answer[1]

    def content(self, card, ident):
        if self._content is None:
            raise Refused("this connection has no way to ask for a file's contents")
        self.sent.append(("GET (asked of the made-up Trello)", "/cards/%s/attachments/%s/download" % (card, ident), False))
        return self._content(card, ident)

    def only_gets(self):
        return all(method.startswith("GET") and body is False for method, _, body in self.sent)

    def asked_for_contents(self):
        return sum(1 for _, path, _ in self.sent if path.endswith("/download"))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def make_live(opener=None):
    key, token = os.environ.get("TRELLO_API_KEY", ""), os.environ.get("TRELLO_API_TOKEN", "")
    for name, value in (("TRELLO_API_KEY", key), ("TRELLO_API_TOKEN", token)):
        if not value:
            raise Refused("the environment variable %s is not set" % name)
        if not CREDENTIAL.fullmatch(value):
            raise Refused("the environment variable %s holds a character that a key or a token never has, such as a space, a quote or a line ending. Set it again" % name)
    opener = opener or urllib.request.build_opener(NoRedirect)      # follows no redirect: the header goes to Trello only

    def get(path, params=None):
        # The card, and its list of attachments. Nothing about one attachment, and never a file's contents.
        if not re.fullmatch(r"/cards/[A-Za-z0-9]{8,24}(/attachments)?", path):
            raise Refused("against a real Trello this tool asks for a card and for its list of attachments, and nothing else")
        request = urllib.request.Request(API + path + ("?" + urllib.parse.urlencode(params) if params else ""), method="GET")
        request.add_header("Authorization", 'OAuth oauth_consumer_key="%s", oauth_token="%s"' % (key, token))      # in a header, never in the address
        request.add_header("Accept", "application/json")
        try:
            with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
                status, raw = response.status, response.read(MAX_ANSWER + 1)
            if len(raw) > MAX_ANSWER:
                raise OSError("AnswerTooLarge")
        except urllib.error.HTTPError as err:
            status, raw = err.code, b""
            err.close()
        except (http.client.HTTPException, ValueError) as err:          # the error's own words are dropped: they can hold the header
            raise OSError(type(err).__name__) from None
        try:
            parsed = json.loads(raw.decode("utf-8")) if raw.strip() else {}
        except (ValueError, RecursionError):
            parsed = {}
        return status, parsed, request.get_method(), request.data is not None

    return Connection(get, "api.trello.com"), [key, token]          # no `content`: there is no way to ask a real Trello for a file


# ---------------------------------------------------------------- reading Trello


def read_card(conn, ref, boards):
    status, body = conn.get("/cards/%s" % ref, {"fields": "idBoard,shortLink,closed"})
    if status == 401:
        raise Refused("Trello rejected the key or the token (401). Check TRELLO_API_KEY and TRELLO_API_TOKEN")
    if status == 404:
        raise Refused("Trello answered 404 for the card. It does not exist, or this token is not permitted to see it")
    if not (status == 200 and isinstance(body, dict) and isinstance(body.get("id"), str) and TRELLO_ID.fullmatch(body["id"])
            and isinstance(body.get("shortLink"), str) and SHORT.fullmatch(body["shortLink"]) and isinstance(body.get("idBoard"), str)):
        raise Refused("Trello's answer for the card could not be used (status %d)" % status)
    if ref not in (body["id"], body["shortLink"]):
        raise Refused("Trello answered with another card than the one asked for")
    if body["idBoard"] not in boards:
        raise Refused("the card is on a board that is not on the allowlist. Nothing more was asked about it")
    return {"id": body["id"], "short": body["shortLink"], "board": body["idBoard"]}


def read_listing(conn, card_id):
    status, body = conn.get("/cards/%s/attachments" % card_id)
    if status != 200 or not isinstance(body, list):
        raise Refused("Trello's answer for the card's attachments is not a list (status %d). An empty list would be an answer; no list is not" % status)
    return body


def one_attachment(raw, inside_hosts, live=False, secrets=()):
    """What is kept of one attachment as Trello describes it. Nothing is fetched and nothing is visited."""
    if not isinstance(raw, dict) or not isinstance(raw.get("id"), str) or not TRELLO_ID.fullmatch(raw["id"]):
        raise Refused("Trello sent an attachment without an identifier that can be used")
    kind = "uploaded file" if raw.get("isUpload") is True else "link" if raw.get("isUpload") is False else "not stated"
    name = raw.get("name") if isinstance(raw.get("name"), str) else ""
    file_name = raw.get("fileName") if isinstance(raw.get("fileName"), str) and raw["fileName"] and raw["fileName"] != name else None
    address = scrub_address(raw.get("url"), secrets)
    trellos = kind == "uploaded file" and address["web"] and address["host"] in TRELLO_HOSTS
    if kind == "link":
        verdict = "never downloaded: it is a link. Its address is recorded and not visited"
    elif kind == "not stated":
        verdict = "never downloaded: Trello does not say whether it is an uploaded file or a link, so it is treated as a link"
    else:
        try:
            check_claims(raw)
            verdict = ("could not be asked for: this tool does not download from a real Trello. Its kind, name, stated type and stated size would pass the first checks" if live else
                       "could be asked for: its kind, name, stated type and stated size pass the first checks")
        except Check as no:
            verdict = "would be refused by %s: %s" % (no.which, no)
    kept_name = scrub_text(name, 200, secrets)
    return {"id": raw["id"], "fingerprint": fingerprint(raw), "name": kept_name, "name_changed": kept_name != name,
            "file_name": scrub_text(file_name, 200, secrets) if file_name is not None else None,
            "kind": kind, "stated_type": type_word(raw.get("mimeType")), "stated_size": raw["bytes"] if a_size(raw.get("bytes")) else None,
            "attached": in_utc(raw.get("date")),
            "target": None if trellos else address["target"], "target_cut": [] if trellos else address["cut"],
            "where": "held by Trello" if trellos else where_of(address, inside_hosts), "if_asked_for": verdict}


# ---------------------------------------------------------------- the index


def cell(text):
    """Text inside code marks. A backtick, a bar and a backslash would end or bend the marks, and are written as ' ¦ and ⧵."""
    return "`%s`" % (str(text).replace("`", "'").replace("|", "¦").replace("\\", "⧵").replace("\n", " ") or "(nothing)")


def render(index):
    out = [PAGE_HEADING + index["card"]["short"], "",
           "**Written by a tool. Do not edit this file: the next sync writes it again from `%s`.**" % index["files"]["index"], "",
           "Source: %s." % ("the made-up Trello; every attachment and every address here is made up" if index["source"] == "fake" else "a real Trello"),
           "**No file was downloaded and no link was visited to make this.** It is what Trello says is attached. The name, the type, the size and a link's address are statements, not facts.",
           "In a name or an address, a backtick is written ' here, a bar ¦ and a backslash ⧵. A stated type that is not shaped like a type is not kept.",
           "A link's address is written as text and cannot be clicked here. Sign-ins and values named like secrets are cut from it. An address that is not a web address is not kept.",
           "A link is **inside** when its host is on the list a person wrote (%s), and **outside** otherwise. Dates are UTC. No person is named." % ", ".join("`%s`" % h for h in index["inside_hosts"]), ""]
    rows = index["attachments"]
    if not rows:
        return "\n".join(out + ["The card has no attachments.", ""])
    out += ["| Identifier | Name, as Trello gives it | Uploaded file or link | Stated type | Stated size | Attached | Where a link points | Inside or outside | If a person asked for it |",
            "|---|---|---|---|---|---|---|---|---|"]
    for a in rows:
        name = cell(a["name"]) + (" (changed or cut here)" if a["name_changed"] else "") + (" · the file's own name: %s" % cell(a["file_name"]) if a["file_name"] is not None else "")
        target = "" if a["target"] is None and a["kind"] == "uploaded file" else ("nothing stated" if a["target"] is None else cell(a["target"]) + (" (cut: %s)" % "; ".join(a["target_cut"]) if a["target_cut"] else ""))
        where = "**OUTSIDE**" if a["where"] == "outside" else a["where"]
        out.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            a["id"], name, a["kind"], cell(a["stated_type"]), "not stated" if a["stated_size"] is None else size_text(a["stated_size"]),
            a["attached"] or "not stated", target, where, a["if_asked_for"].replace("|", "¦")))
    counts = {kind: sum(1 for a in rows if a["kind"] == kind) for kind in KINDS}
    out += ["", "%d attachment%s: %d uploaded file%s, %d link%s, %d where Trello does not say which. %d point%s outside." % (
        len(rows), "" if len(rows) == 1 else "s", counts["uploaded file"], "" if counts["uploaded file"] == 1 else "s", counts["link"], "" if counts["link"] == 1 else "s",
        counts["not stated"], sum(1 for a in rows if a["where"] == "outside"), "s" if sum(1 for a in rows if a["where"] == "outside") == 1 else ""),
        "The last column is what the checks on what Trello states would say. The checks on the file itself are made only if a person asks for it.", ""]
    return "\n".join(out)


def good_index(index):
    keys = {"id", "fingerprint", "name", "name_changed", "file_name", "kind", "stated_type", "stated_size", "attached", "target", "target_cut", "where", "if_asked_for"}
    return (isinstance(index, dict) and index.get("format") == FORMAT and isinstance(index.get("card"), dict) and isinstance(index.get("attachments"), list)
            and isinstance(index["card"].get("id"), str) and TRELLO_ID.fullmatch(index["card"]["id"]) is not None and index.get("source") in ("fake", "live")
            and isinstance(index["card"].get("short"), str) and SHORT.fullmatch(index["card"]["short"]) is not None
            and isinstance(index.get("board"), str) and TRELLO_ID.fullmatch(index["board"]) is not None
            and isinstance(index.get("inside_hosts"), list) and all(isinstance(h, str) for h in index["inside_hosts"])
            and all(isinstance(a, dict) and set(a) == keys and isinstance(a["id"], str) and TRELLO_ID.fullmatch(a["id"]) and a["kind"] in KINDS
                    and isinstance(a["fingerprint"], str) for a in index["attachments"]))


def load_index(path):
    if os.path.lexists(path) and (not os.path.isfile(path) or os.path.getsize(path) > 20 * 1024 * 1024):
        raise Refused("the index on disk is not a plain file")
    try:
        with open(path, encoding="utf-8") as f:
            raw = f.read()
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError):
        raise Refused("the index on disk could not be read")
    try:
        index = json.loads(raw)
    except ValueError:
        index = None
    if not good_index(index):
        raise Refused("the index on disk is not one this tool wrote. It is left as it is")
    return index


def write_file(path, text, private=False):
    """Writes a whole file or none of it. A private file (a download) is never written over one that is there: it is
    given its name by linking, which fails if the name is taken, however lately it was taken."""
    handle, temporary = tempfile.mkstemp(prefix=".attachments-", suffix=".tmp", dir=os.path.dirname(path))
    try:
        with os.fdopen(handle, "wb") as f:
            f.write(text if isinstance(text, bytes) else text.encode("utf-8"))
        os.chmod(temporary, 0o600 if private else 0o644)
        if private:
            os.link(temporary, path)
            os.unlink(temporary)
        else:
            os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def places(out_dir, name, live):
    if not NAME.fullmatch(name):
        raise Refused("--name is lower-case letters, digits and dashes, starting with a letter")
    folder = os.path.realpath(out_dir)
    if not os.path.isdir(folder):
        raise Refused("--out-dir is not a folder that exists")
    if live:
        if "local-data" not in folder.split(os.sep):
            raise Refused("a live sync writes only inside a folder named `local-data`, which is not handed in, because the names and addresses of real attachments can be private")
        outside_source_control(folder, "--out-dir")
    index_path, page_path = os.path.join(folder, name + ".json"), os.path.join(folder, name + ".md")
    for path in (index_path, page_path):
        if os.path.islink(path) or os.path.isdir(path) or (os.path.exists(path) and os.stat(path).st_nlink > 1):
            raise Refused("%s in the folder is a link, a folder, or a file with a second name. This tool writes only a plain file of its own" % os.path.basename(path))
    if os.path.exists(page_path) and not os.path.exists(index_path):
        with open(page_path, "rb") as f:
            if f.read(len(PAGE_HEADING.encode("utf-8"))) != PAGE_HEADING.encode("utf-8"):
                raise Refused("a file named %s is already in the folder and it is not a page this tool wrote. It is left as it is" % shown(os.path.basename(page_path)))
    return index_path, page_path


# ---------------------------------------------------------------- outside source control


def outside_source_control(folder, option="--downloads"):
    """Returns a sentence saying why the folder is outside source control, or raises Refused. `folder` is a real path."""
    at, git_at = folder, None
    while True:
        for mark in OTHER_REPOSITORIES:
            if os.path.lexists(os.path.join(at, mark)):
                raise Refused("%s is inside a repository of a kind this tool cannot ask (%s was found above it), so it cannot be shown to be outside source control" % (option, mark))
        if git_at is None and os.path.lexists(os.path.join(at, ".git")):
            git_at = at
        parent = os.path.dirname(at)
        if parent == at:
            break
        at = parent
    if git_at is None:
        return "no repository was found in it or in any folder above it"
    if folder == git_at:
        raise Refused("%s is the top of a Git repository" % option)
    # Git is asked about the FOLDER ITSELF. When a folder is ignored as a folder, Git does not look inside it, and no
    # other pattern can take a file in it back. Git's own settings from the environment are set aside.
    clean = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    try:
        asked = subprocess.run(["git", "-C", git_at, "check-ignore", "-q", "--", folder], capture_output=True, timeout=20, env=clean)
    except (OSError, subprocess.SubprocessError):
        raise Refused("%s is inside a Git repository, and Git could not be asked whether it ignores that folder" % option)
    if asked.returncode != 0:
        raise Refused("%s is inside a Git repository and Git does not ignore that folder as a folder, so a file saved there could be committed. "
                      "Choose a folder outside the repository, or one Git ignores whole" % option)
    return "it is inside a Git repository, and Git says it ignores that folder whole"


def open_log(downloads):
    """Opens the download log for adding to, and returns the handle. Done BEFORE anything is asked of Trello."""
    path = os.path.join(downloads, LOG_NAME)
    if os.path.islink(path) or (os.path.lexists(path) and (not os.path.isfile(path) or os.stat(path).st_nlink > 1)):
        raise Refused("the download log in that folder is a link, or is not a plain file of this tool's. Nothing was asked of Trello")
    try:
        return os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    except OSError:
        raise Refused("the download log in that folder could not be opened for adding to. Nothing was asked of Trello")


def log_line(handle, entry):
    line = json.dumps(entry, sort_keys=True, ensure_ascii=True) + "\n"
    os.write(handle, line.encode("utf-8"))
    os.fsync(handle)
    return line.rstrip("\n")


# ---------------------------------------------------------------- the commands


def cmd_limits():
    say("The limits this tool applies before it saves an attachment.")
    say("")
    say("KIND: only an uploaded file, held by Trello, that is in the local index. A link is never downloaded.")
    say("")
    say("SIZE: at most %s, by what Trello states and again by counting the bytes as they arrive. No stated size: refused." % size_text(SIZE_LIMIT))
    say("")
    say("TYPE: only these. The last extension of the name, the type Trello states, and how the file's own bytes begin must all agree.")
    for extension in sorted(ALLOWED):
        types, how = ALLOWED[extension]
        say("  .%-5s Trello may state %-28s the bytes must %s" % (extension, " or ".join(types) + ";", "begin as that kind of file begins" if isinstance(how, bytes) else
                                                             "be JSON, readable as UTF-8 text" if how == "json" else "be text: readable as UTF-8, no zero byte, not beginning as another kind of file"))
    say("  Anything else is refused: archives, programs, scripts, office documents, web pages, SVG pictures, and a name with no extension.")
    say("")
    say("NAME: refused, not repaired, if it has a slash, a `..`, a colon, a character that cannot be seen, a dot at its start, a space or dot at its end, more than 255")
    say("characters, or is one of the common names Windows keeps for a device (con, nul, com1 and the like). It is never used as a path.")
    say("")
    say("TEXT must be text all through: readable as UTF-8, with no zero byte and no control character but tab and line endings.")
    say("")
    say("THE SCAN, a short list of patterns and NOT antivirus: the published antivirus test string; a Windows or Linux program, or a zip, rar or 7z archive, inside")
    say("the file; a private key; in a PDF, a script or something set to run; in text, a script's first line, a script tag or a frame; in a CSV, a cell a spreadsheet")
    say("would run as a formula. It is known to miss things: other programs and archives inside a picture, a web page saved as text, a PDF that hides its marks.")
    return 0


def cmd_sync(args, conn, live, secrets=()):
    if not (SHORT.fullmatch(args.card) or TRELLO_ID.fullmatch(args.card)):
        raise Refused("--card is a card's short link (the eight characters in its address) or its identifier")
    boards, inside_hosts = load_allowlist(args.allowlist), load_inside(args.inside)
    index_path, page_path = places(args.out_dir, args.name, live)
    folder = os.path.dirname(index_path)
    before = (file_sum(index_path), file_sum(page_path))
    files_before = listing(folder)
    old = load_index(index_path)
    source = "live" if live else "fake"

    card = read_card(conn, args.card, boards)
    if old is not None and (old["card"].get("id"), old.get("source")) != (card["id"], source):
        raise Refused("the index on disk is of another card, or was made from another Trello. It is left as it is. Use another --name")
    listed = read_listing(conn, card["id"])
    attachments = [one_attachment(raw, inside_hosts, live, secrets) for raw in listed]
    idents = [a["id"] for a in attachments]
    if len(set(idents)) != len(idents):
        raise Refused("Trello listed one attachment twice, so the list cannot be trusted to be whole")
    attachments.sort(key=lambda a: a["id"])
    index = {"format": FORMAT, "card": {"id": card["id"], "short": card["short"]}, "board": card["board"], "source": source, "inside_hosts": inside_hosts,
             "attachments": attachments, "files": {"index": args.name + ".json", "page": args.name + ".md"}}
    index_text = json.dumps(index, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
    page_text = render(index)

    counts = {kind: sum(1 for a in attachments if a["kind"] == kind) for kind in KINDS}
    links = [a for a in attachments if a["kind"] != "uploaded file" or a["target"] is not None]
    say("Card: %s" % card["short"])
    say("Read from: %s" % ("a real Trello" if live else "the made-up Trello. No real Trello was contacted"))
    say("")
    say("ATTACHMENTS LISTED BY TRELLO: %d. For each, the index now holds its identifier, name, kind, stated type, stated size and date, and for a link where it points." % len(attachments))
    say("  UPLOADED FILES: %d. LINKS: %d. TRELLO DOES NOT SAY WHICH: %d." % (counts["uploaded file"], counts["link"], counts["not stated"]))
    could = sum(1 for a in attachments if a["if_asked_for"].startswith("could be asked for"))
    say("  Of the uploaded files, by what Trello states alone: %d could be asked for, %d would be refused. NONE WAS ASKED FOR." % (could, counts["uploaded file"] - could))
    outside = sum(1 for a in links if a["where"] == "outside")
    say("  ADDRESSES RECORDED: %d. Inside: %d. OUTSIDE: %d. Cleaned before saving: %d. NONE WAS VISITED." % (
        len(links), len(links) - outside, outside, sum(1 for a in links if a["target_cut"])))
    for a in attachments:
        say("    %s  %-13s %-11s %-24s %-20s %-14s %s" % (a["id"], a["kind"], "not stated" if a["stated_size"] is None else size_text(a["stated_size"]), shown(a["stated_type"], 24) if A_TYPE.fullmatch(a["stated_type"]) else "not a type" if a["stated_type"] != "none stated" else "none stated",
                                                         a["attached"] or "no date", a["where"], a["if_asked_for"].split(":")[0]))
    say("  Names and addresses are in the index and are not printed here: they are other people's text.")
    if any(secret and secret.casefold() in ("\n".join(LINES) + index_text + page_text).casefold() for secret in secrets):
        raise Refused("a credential was found in what would be shown or saved")
    wrote = []
    try:
        if before[0] != hashlib.sha256(index_text.encode("utf-8")).hexdigest():
            write_file(index_path, index_text)
            wrote.append(os.path.basename(index_path))
        if before[1] != hashlib.sha256(page_text.encode("utf-8")).hexdigest():
            write_file(page_path, page_text)
            wrote.append(os.path.basename(page_path))
    except OSError:
        raise Refused("a file could not be written%s" % ("" if not wrote else ". The index was written and the page was not: run the sync again"))
    files_after = listing(folder)
    new_files = sorted(set(n for n, _ in files_after) - set(n for n, _ in files_before))
    say("")
    say("NO FILE WAS DOWNLOADED AND NO LINK WAS VISITED.")
    say("  Requests that ask for a file's contents: %d. This command has no code that makes one." % conn.asked_for_contents())
    say("  No request is built from an attachment's address. This command has no code that does: every request it builds goes to Trello's own address.")
    say("  Files in the folder given with --out-dir, before: %d. After: %d. New: %s." % (len(files_before), len(files_after), ", ".join(shown(n) for n in new_files) or "none"))
    say("  The only files this command writes are the index and its page: %s." % (", ".join(wrote) + " written" if wrote else "both were already as they should be, and neither was written"))
    say("")
    say("RESULT: INDEX %s. %d attachment%s recorded. No attachment was fetched and no link was followed." % ("WRITTEN" if wrote else "UNCHANGED", len(attachments), "" if len(attachments) == 1 else "s"))
    say_requests(conn)
    return 0


def say_requests(conn):
    say("")
    if conn.only_gets():
        say("Requests sent: %d, all to %s. Every one was a GET with no body, which reads and cannot change anything." % (len(conn.sent), conn.host))
    else:
        say("Requests sent: %d, to %s. NOT EVERY ONE COULD BE READ BACK AS A PLAIN GET:" % (len(conn.sent), conn.host))
    shapes = {}
    for method, path, _ in conn.sent:
        shape = method + " " + re.sub(r"/attachments/[0-9a-f]{24}", "/attachments/{id}", re.sub(r"/cards/[^/]+", "/cards/{card}", path))
        shapes[shape] = shapes.get(shape, 0) + 1
    for shape in sorted(shapes):
        say("  %s  x%d" % (shape, shapes[shape]))


def cmd_download(args, conn):
    downloads = os.path.realpath(args.downloads)
    if not os.path.isdir(downloads):
        raise Refused("--downloads is not a folder that exists")
    why_outside = outside_source_control(downloads)
    boards = load_allowlist(args.allowlist)
    index = load_index(args.index)
    if index is None:
        raise Refused("--index is not there. A download names an attachment that is already in the local index: sync first")
    if index["source"] != "fake":
        raise Refused("that index was made from a real Trello, and a download from a real Trello is not something this tool does")
    log = open_log(downloads)                       # before anything is asked of Trello
    try:
        return download_one(args, conn, index, boards, downloads, why_outside, log)
    finally:
        os.close(log)


def download_one(args, conn, index, boards, downloads, why_outside, log):
    before = listing(downloads)
    card = index["card"]
    say("Download asked for: attachment %s of the card %s. One attachment, named by its identifier." % (shown(args.id, 30), card["short"]))
    say("Asked of: the made-up Trello. No real Trello was contacted. Every file it serves is made up.")
    say("The downloads folder is outside source control: %s." % why_outside)
    say("The download log was opened before anything was asked of Trello.")
    say("")
    entry = {"time": now_utc(), "card": card["short"], "attachment": shown(args.id, 30), "outcome": "refused", "check": None, "reason": None,
             "saved_as": None, "bytes": None, "sha256": None, "stated_type": None, "stated_size": None}
    code, target, saved = 2, None, False
    try:
        if not TRELLO_ID.fullmatch(args.id):
            raise Refused("--id is ONE attachment's identifier, 24 characters, as the index gives it. There is no way to ask for more than one")
        recorded = [a for a in index["attachments"] if a["id"] == args.id]
        if not recorded:
            raise Refused("the local index has no attachment with that identifier. A download names an attachment already in the index: sync first")
        say("0. THE KIND. The index says: %s." % recorded[0]["kind"])
        if recorded[0]["kind"] != "uploaded file":
            raise Check("the kind", "the index says it is %s. A link is never downloaded: its address is recorded and not visited. Nothing was asked of Trello" % (
                "a link" if recorded[0]["kind"] == "link" else "an attachment of which Trello does not say whether it is an uploaded file or a link"))
        if read_card(conn, card["id"], boards)["id"] != card["id"]:          # the card is read again: it must still be on an allowlisted board
            raise Refused("Trello answered with another card than the one in the index")
        status, raw = conn.get("/cards/%s/attachments/%s" % (card["id"], args.id))
        if status != 200 or not isinstance(raw, dict) or raw.get("id") != args.id:
            raise Refused("Trello did not describe that attachment (status %d). It may have been taken off the card: sync again" % status)
        entry.update(stated_type=type_word(raw.get("mimeType")), stated_size=raw["bytes"] if a_size(raw.get("bytes")) else None)
        check_kind(raw)
        if fingerprint(raw) != recorded[0]["fingerprint"]:
            raise Check("the kind", "what Trello says about it now is not what the index says. Sync again, read the index, and then ask")
        say("     passed: an uploaded file, held by Trello, and what Trello says about it now is what the index says.")
        name = own_name(raw)
        say("1. THE NAME. Looked at, never used as a path.")
        note = OWN_NAME_NOTE if name != raw.get("name") else ""
        if note:
            say("     The file's own name is not the name shown on the card. Both are checked, and the file's own is the one judged.")
            check_hostile(raw.get("name"))
        try:
            extension = check_name(name)
        except Check as no:
            raise Check(no.which, "%s%s" % (no, note))
        say("     passed: no path, no `..`, no colon, no dot at its start, nothing that cannot be seen.")
        say("2. THE TYPE. The name's last extension is .%s, and Trello states %s." % (shown(extension, 12), type_word(raw.get("mimeType"))))
        try:
            check_type(extension, raw.get("mimeType"))
        except Check as no:
            raise Check(no.which, "%s%s" % (no, note))
        say("     passed: the extension is on the allowed list, and the stated type goes with it.")
        stated_size = raw.get("bytes")
        say("3. THE SIZE. Trello states %s. The limit is %s." % ("%d bytes" % stated_size if a_size(stated_size) else "nothing usable", size_text(SIZE_LIMIT)))
        check_size(stated_size)
        say("     passed: the stated size is within the limit.")
        target = os.path.join(downloads, saved_name(args.id, name, extension))
        if os.path.lexists(target):
            raise Check("the place", "a file is already saved under that name (%s). It is not written over" % os.path.basename(target))
        say("4. THE BYTES, counted as they arrive.")
        status, pieces = conn.content(card["id"], args.id)
        if status != 200:
            raise Refused("Trello did not send the file (status %d)" % status)
        held, count, taken = [], 0, 0
        for piece in pieces:
            taken += 1
            if not isinstance(piece, (bytes, bytearray)) or taken > MAX_PIECES:
                raise Check("the size", "the file did not arrive as a file does: in too many pieces, or in pieces that are not bytes. The fetch was stopped and nothing was kept")
            count += len(piece)
            if count > SIZE_LIMIT or count > stated_size:
                raise Check("the size", "more arrived than %s. The fetch was stopped and nothing was kept" % (
                    "the limit of %s, though Trello stated %d bytes" % (size_text(SIZE_LIMIT), stated_size) if count > SIZE_LIMIT else "the %d bytes Trello stated" % stated_size))
            held.append(bytes(piece))
        data = b"".join(held)
        if len(data) != stated_size:
            raise Check("the size", "%d bytes arrived and Trello stated %d. The file is not what was described" % (len(data), stated_size))
        say("     passed: %d bytes arrived, which is what Trello stated." % len(data))
        say("5. HOW THE BYTES BEGIN.")
        check_bytes(extension, data)
        say("     passed: %s" % ("the file is text all through: readable as UTF-8, no zero byte, and not beginning as another kind of file does." if ALLOWED[extension][1] == "text" else
                                "the file is JSON." if ALLOWED[extension][1] == "json" else
                                "the file BEGINS the way a .%s file begins. Only its beginning was looked at: what follows is not examined by this check." % extension))
        say("6. THE SCAN, a short list of known patterns. Not antivirus.")
        try:
            scan(extension, data)
        except (ValueError, RecursionError):
            raise Check("the scan", "the file could not be read well enough to be scanned")
        say("     passed: none of the patterns was found. That does not make the file safe.")
        try:
            write_file(target, data, private=True)
        except FileExistsError:
            raise Check("the place", "a file appeared under that name while this one was being fetched. It is not written over")
        except OSError:
            raise Refused("every check passed and the file could not be written to the downloads folder")
        saved = True
        entry.update(outcome="saved", saved_as=os.path.basename(target), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
        code = 0
    except Check as no:
        entry.update(check=no.which, reason=str(no))
        say("     REFUSED BY THIS CHECK.")
        say("")
        say("REFUSED by %s: %s." % (no.which, no))
        say("Nothing was saved. The checks after this one were not made.")
    except Refused as no:
        entry.update(check="before the checks", reason=str(no))
        say("")
        say("REFUSED: %s." % no)
        say("Nothing was saved.")
        code = 1
    except Exception as surprise:           # anything unforeseen is still an attempt, and is still logged
        entry.update(check="something unforeseen", reason=type(surprise).__name__)
        say("")
        say("REFUSED: the tool stopped on something it did not foresee (%s)." % type(surprise).__name__)
        say("Nothing was saved.")
        code = 1
    # The line is written now. If a file was saved and its line cannot be written, the file is taken away again.
    try:
        written = log_line(log, entry)
    except OSError:
        if saved:
            try:
                os.unlink(target)
            except OSError:
                raise Refused("the file %s was saved and its line could not be written to the log, and the file could not then be taken away. LOOK AT THE DOWNLOADS FOLDER" % os.path.basename(target))
        raise Refused("the line for this attempt could not be written to the download log%s" % (". The file that had been saved was taken away again, so that no file is there without a line" if saved else ""))
    if saved:
        say("")
        say("SAVED as %s, in the folder given with --downloads. That name was built by this tool: the identifier, letters and digits taken from Trello's name, and the allowed extension." % os.path.basename(target))
        say("  %d bytes. SHA-256 %s." % (entry["bytes"], entry["sha256"]))
        say("  Readable and writable by its owner only, and not marked as a program. THIS TOOL DID NOT OPEN OR RUN IT, AND NEVER DOES.")
    say("")
    say("THE LOG. One line was added to %s in the downloads folder:" % LOG_NAME)
    say("  %s" % written)
    after = listing(downloads)
    say("")
    say("FILES IN THE DOWNLOADS FOLDER. Before: %d. After: %d." % (len(before), len(after)))
    for name, size in after:
        say("  %-70s %10d bytes%s" % (shown(name, 70), size, "   NEW" if name not in [n for n, _ in before] else ""))
    say("")
    say("RESULT: %s" % ("SAVED. One file, after seven checks, and its line is in the log." if code == 0 else "NOT SAVED. Refused, and the reason is above and in the log."))
    say_requests(conn)
    return code


def check_log_place(args, log_to):
    """--log must be a .txt file that is none of this tool's own files, and is written over only if it is an output of this tool."""
    if not log_to.endswith(".txt"):
        raise Refused("--log must end in .txt")
    own = ([os.path.join(args.out_dir, args.name + ending) for ending in (".json", ".md")] + [args.allowlist, args.inside] if args.command == "sync"
           else [os.path.join(args.downloads, LOG_NAME), args.index, args.allowlist])
    inside = args.command == "download" and (os.path.realpath(os.path.dirname(os.path.abspath(log_to))) + os.sep).casefold().startswith((os.path.realpath(args.downloads) + os.sep).casefold())
    already = b""
    if os.path.isfile(log_to) and not os.path.islink(log_to):
        try:
            with open(log_to, "rb") as f:
                already = f.read(40)
        except OSError:
            raise Refused("--log names a file that is there and cannot be read, so it cannot be shown to be an output of this tool. It is left as it is")
    if (os.path.islink(log_to) or (os.path.isfile(log_to) and os.stat(log_to).st_nlink > 1) or any(same_file(log_to, path) for path in own) or inside
            or (os.path.lexists(log_to) and not already.startswith(tuple(start.encode("utf-8") for start in LOG_STARTS)))):
        raise Refused("--log names one of this tool's own files, a place in the downloads folder, a link, or something already there that is not an output of this tool")


class Once(argparse.Action):
    """An option that may be given once. `--id A --id B` names two attachments, and is refused."""

    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest, None) is not None:
            parser.error("%s was given more than once. A download names ONE attachment" % option_string)
        setattr(namespace, self.dest, values)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Record a Trello card's attachments without fetching them or visiting a link. Fetch one uploaded file only when named. Reads only.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("limits")
    sub = commands.add_parser("sync")
    sub.add_argument("--source", choices=("live", "fake"), required=True)
    sub.add_argument("--card", required=True, help="the card's short link or identifier")
    sub.add_argument("--allowlist", required=True, help="a file with {\"sandbox_boards\": [ids]}")
    sub.add_argument("--inside", required=True, help="a file with {\"inside_hosts\": [hosts]}")
    sub.add_argument("--out-dir", required=True)
    sub.add_argument("--name", required=True, help="the files are NAME.json and NAME.md")
    sub.add_argument("--state", help="with --source fake: the folder that holds the made-up Trello")
    sub.add_argument("--log", help="also save the output here. It holds no name and no address")
    sub = commands.add_parser("download")
    sub.add_argument("--source", choices=("live", "fake"), required=True)
    sub.add_argument("--index", required=True, help="the index a sync wrote, NAME.json")
    sub.add_argument("--id", required=True, action=Once, help="ONE attachment's identifier")
    sub.add_argument("--allowlist", required=True, help="a file with {\"sandbox_boards\": [ids]}: the card's board is checked again")
    sub.add_argument("--downloads", required=True, help="a folder outside source control")
    sub.add_argument("--state", help="the folder that holds the made-up Trello")
    sub.add_argument("--log", help="also save the output here")
    args = parser.parse_args(argv)
    del LINES[:]
    secrets, conn, code, log_to = [], None, 0, getattr(args, "log", None)
    try:
        if args.command == "limits":
            code = cmd_limits()
        else:
            if log_to:
                wanted, log_to = log_to, None           # nothing is saved there until the place has been accepted
                check_log_place(args, wanted)
                log_to = wanted
            if args.command == "download" and args.source == "live":
                raise Refused("a download from a real Trello is not something this tool does. It has never fetched a real attachment, and the way a real Trello hands one over "
                              "has not been tried. Nothing was asked of Trello")
            if args.source == "fake":
                if not args.state:
                    raise Refused("--source fake needs --state, the folder that holds the made-up Trello")
                import fake_trello
                try:
                    fake = fake_trello.FakeNet.open(args.state)
                except (OSError, ValueError):
                    raise Refused("--state does not hold a made-up Trello. `fake_trello.py new --state DIR` makes one")
                conn = Connection(lambda path, params=None: fake.request(fake_trello.API_HOST, "GET", path, params), fake_trello.API_HOST + " (the made-up Trello)",
                                  lambda card, ident: fake.request(fake_trello.API_HOST, "GET", "/cards/%s/attachments/%s/download" % (card, ident)))
                code = cmd_sync(args, conn, False) if args.command == "sync" else cmd_download(args, conn)
            else:
                if args.state:
                    raise Refused("--state is for the made-up Trello only")
                conn, secrets = make_live()
                code = cmd_sync(args, conn, True, secrets)
    except Refused as refusal:
        del LINES[:]
        say("REFUSED: %s." % refusal)
        say("Nothing was changed in Trello: this tool can only read.")
        say("Requests sent to Trello before this refusal: %d." % (len(conn.sent) if conn is not None else 0))
        code = 1
    except Exception as surprise:           # anything unforeseen
        del LINES[:]
        say("REFUSED: the tool stopped on something it did not foresee (%s)." % type(surprise).__name__)
        say("Nothing was changed in Trello: this tool can only read. Look at the folder before trusting what is in it.")
        code = 1
    text = "\n".join(LINES)
    if any(secret and secret.casefold() in text.casefold() for secret in secrets):
        print("STOPPED: a credential was found in the output, so the output was not shown or saved.")
        return 1
    if secrets:
        text += "\n\nThe output above was searched for the API key and the token: neither found."
    emit(text)
    if log_to:
        try:
            with open(log_to, "w", encoding="utf-8") as f:
                f.write(text + "\n")
        except OSError:
            print("\nTHE OUTPUT ABOVE COULD NOT BE SAVED where --log said. What it says stands.")
    return code


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.exit(main())
