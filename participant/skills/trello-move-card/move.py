#!/usr/bin/env python3
"""Moves ONE Trello card from one list to another, after checking the move against a written order of stages, a
preview, and a confirmation. Then reads the board back.

    move.py preview --source live|fake --request REQUEST.json --workflow FILE --allowlist FILE --state DIR
    move.py confirm --source live|fake --request REQUEST.json --workflow FILE --allowlist FILE --state DIR \
                    --fingerprint CODE --confirmed-by NAME
    move.py check   --source live|fake --state DIR --fingerprint CODE

A LIST IS A STATUS. Moving a card to the last list says the work is done. So this tool does not decide what a list
means: A PERSON WRITES THE ORDER OF THE STAGES DOWN, in the workflow file:

    {"board": "<the board's id>", "stages": ["To do", "Doing", "Review", "Done"]}

Each stage is the exact name of a list on that board. The last one is the stage that says the work is finished.

A REQUEST names one card, the list the person BELIEVES it is in, the list it goes to, and where in that list:

    {"card": "fakeC001", "from": "To do", "to": "Doing", "position": "top", "approved_by": null}

"card" is the card's id or short link. "from" and "to" are stages. "position" is "top" or "bottom", nothing finer.
"approved_by" is null, except for a move into the last stage (see below). ONE REQUEST MOVES ONE CARD. There is no
way to give this tool a list of cards: a bulk move is a decision for a person, not a loop.

WHICH MOVES ARE ALLOWED. The rules are applied to the request before the card's place is looked at:
    forward by one stage                 allowed
    back, by any number of stages        allowed. Sending work back never claims progress that was not made.
    forward past a stage                 REFUSED. The refusal names the stages that would be skipped.
    the same list, another position      allowed. It is shown as a reorder: the card's status does not change.
    a list that is not a stage           REFUSED. The tool cannot tell what such a move would mean.
INTO THE LAST STAGE, two more rules:
    A CARD WITH AN UNTICKED CHECKLIST ITEM IS REFUSED. The refusal says how many are open. There is no override:
    tick the items, or move the card by hand.
    IT NEEDS A SECOND PERSON. "approved_by" must name who approved the move, by a role, such as "the pilot lead",
    and the person confirming must be someone else. THE TOOL CANNOT CHECK THAT THE APPROVER EXISTS OR AGREED: it
    records the words it was given, and refuses only a confirmer who gives the same words.

THE DESTINATION is checked first, before anything else about the move: a list that is not on the board, or is
archived, is refused, and the refusal says which. Two open lists with the stage's name are refused too.

THE SOURCE. If the card is not in the list the request says it is in, the run is refused and says where it is.
If it is already in the destination list, nothing is offered: NOTHING TO MOVE. (The rules come first: a request the
rules refuse is refused even if the card is already there. So a rerun, after a move into the last stage, of a card
that has since had an item unticked is REFUSED and not NOTHING TO MOVE. Either way nothing is moved.)

NAMES. A stage's name is 1 to 40 plain characters. A board whose lists are named with [ ] < > | ` or @, with a
character that cannot be seen (some emoji carry one), or with a space at either end, cannot be used with this tool:
such a list is reported as not existing. Two lists whose names only LOOK alike (a Latin o and a Cyrillic one) are
two lists to this tool, and it does not warn of them.

confirm   moves the card of one preview, named by its fingerprint, and only if all of this holds at that moment:
            a fingerprint and the confirming person's name are given;
            the saved preview is unaltered, unused and at most 15 minutes old;
            the request, worked out again against Trello, is exactly what the preview showed: the card's list, the
            cards of the destination list and their order, the card's checklists, and the lists of the board;
            the card, read once more just before the write, is still in the source list and is not archived; the
            board's lists are as previewed, none renamed or archived; the destination list holds the same cards in
            the same order; and the card's checklists have the same items ticked;
            the card's title and the board's name are what the preview showed;
            this state folder's records do not show 3 writes sent in the last 10 minutes. A write whose outcome is
            not known IS counted; one that Trello plainly refused is not.
          The move is sent once: the card's list and its position, and nothing else. Then the card and the board
          are read back: the card must be in the destination list, at the position asked, found once among all the
          board's cards, and gone from the source list.
          If Trello accepts the write and the card does not show it yet, it is read again, up to three times, two
          seconds apart. The write is never sent again.

check     reads the card of a confirmed preview back from the board. It writes nothing.

What this cannot do. TRELLO HAS NO "MOVE ONLY IF IT IS STILL THERE" CONDITION. Between the last read and the write
there is a moment in which someone else could move the card, or put another card on top. The read-back shows where
the card ended. Sending the same move twice does not make a second card, and it puts the card at the top again,
above anything added since; the tool never sends it twice. "Found once" is read from the board's list of all its
cards: Trello gives a card one list, so this can only fail if Trello's answers disagree with each other. A COPY of
the card is another card with another id, and is not seen as the same card; the preview counts other cards on the
board with the same title. A board with 1000 cards or more is refused. The card's move history is read where
Trello gives it; where it does not, or does not show the move after four reads, the tool says so, records no action
id, and goes on: the read-back of the card and the board is what decides.
WHAT IS NOT ENFORCED. Anyone who can write in the state folder can make, re-open or re-date a saved preview: the
fingerprint is a checksum, not a secret, and a program that can run the preview can read it and confirm. That a
PERSON read the preview is a rule for whoever runs this, not something the tool can know. The approver and the
confirmer are words given to the tool. The order of the stages is the file named on the command line: whoever
writes that file decides which list is the last. The limit of 3 writes in 10 minutes counts this state folder's
own records, so another state folder, or a record edited or removed, is not counted. A ticked checklist says a box was ticked, not that the work
was done. The allowlist is the file named on the command line.

Other people's text (the board's name, the card's title) is shown on screen so that a person can check it. It is
NOT saved in the files --log and --result name, and nothing in it is acted on. The names of the stages come from the
workflow file, and are saved. THE STATE FOLDER is another matter: its saved previews and write records hold the
account's id, and short codes worked out from the title and the board's name. Keep it out of anything shared.

--pretend-minutes-later N (confirm) is for tests: it moves "now" forward. It can only make a preview older.
--log FILE saves the output with other people's text left out. A name ending in .txt.
--result FILE saves the result record as Markdown. A name ending in .md.
Both are saved readable by the person running the tool only, and never inside the tool's own folder.

For a live run the connection comes from the environment variables TRELLO_API_KEY and TRELLO_API_TOKEN. Neither is
stored. They are sent in a header, never in an address. The token's own record is read from an address that holds
the token; that address is never shown or saved. The output is searched for the key and the token before it is shown.

A write that got NO ANSWER is reported as done only if the card is in place AND its history shows this run's own
move. If the history cannot say whose move it was, a person needs to look.

Exit codes (a command line this tool cannot read ends with 2 as well, from the argument parser, with nothing sent).
0 done, or nothing to move (ALSO when the card is in the destination list at another place than the one
asked: the output says so in capitals); 1 refused or not found, nothing written by this run; 2 a person needs to look.
"""
import argparse
import datetime
import hashlib
import http.client
import json
import os
import re
import secrets as random_source
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.trello.com/1"
LIMIT_MINUTES = 15
CLAIM_MINUTES = 10
TIMEOUT_SECONDS = 30
MAX_JSON = 256 * 1024     # a request or an allowlist larger than this is not read
MAX_STAGES = 12
MAX_NAME = 40              # a stage's name, an approver, a confirmer
BURST = 3                  # this many moves written from one state folder ...
BURST_MINUTES = 10         # ... within this many minutes, and the next is refused
READ_LIMIT = 1000          # how many of a board's cards are read
MOVES_READ = 50            # how many of a card's latest moves between lists are read
POSITIONS = ("top", "bottom")
REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,60}")
TRELLO_ID = re.compile(r"[0-9a-f]{24}")
CARD_REF = re.compile(r"[0-9a-f]{24}|[A-Za-z0-9]{8}")
TIME_FORMAT = "%Y-%m-%d %H:%M:%S UTC"
SHOWN_FOR_IT = "/tokens/[the token]"
WRITE_PATH = re.compile(r"/cards/[0-9a-f]{24}")
REFUSALS = (400, 401, 403, 404)   # answers that mean Trello did not take the write. Any other failure is not taken to mean that
UNSEEN = re.compile("[\\x00-\\x1f\\x7f-\\xa0\\u00ad\\u034f\\u061c\\u115f\\u1160\\u2000-\\u200f\\u2028\\u2029\\u202a-\\u202e\\u205f-\\u2069\\u2800\\u3000\\u3164\\ufeff\\ud800-\\udfff\\U000e0000-\\U000e007f]")
MARKUP = re.compile(r"[|`<>\[\]]")       # characters that mean something to a Markdown page. Shown as a question mark
NOT_SAVED = "[shown on screen and not saved: %d characters]"

READ_AGAIN = 3       # how many times the card is read again after a write that Trello accepted, if it does not show the move yet
PAUSE_SECONDS = 2

LINES = []      # each is (what is shown on screen, what is saved)
PENDING = {}    # files written by main() only after the output has been searched for credentials


class Refused(Exception):
    """Nothing was written by this run. The message is the reason. `theirs` holds lines of other people's text that are
    shown on screen with the refusal and are not saved."""

    def __init__(self, message, theirs=()):
        Exception.__init__(self, message)
        self.theirs = list(theirs)


class NotWritten(Refused):
    """A write was sent, and Trello's answer and a read afterwards show that nothing was written."""


class NeedsLooking(Exception):
    """A person needs to look. The message says what is and is not known."""


def pause():
    time.sleep(PAUSE_SECONDS)


def say(text="", saved=None):
    LINES.append((text, text if saved is None else saved))


def quoted(text, limit=60):
    return json.dumps(MARKUP.sub("?", UNSEEN.sub("?", str(text)))[:limit], ensure_ascii=False)


def plural(count, word):
    return "%d %s%s" % (count, word, "" if count == 1 else "s")


def unseen(ch):
    """Whether a character cannot be seen on a screen, or changes how its neighbours are shown: controls, formatting
    characters, variation selectors, fillers, private-use and unassigned code points, lone surrogates."""
    code = ord(ch)
    return (UNSEEN.match(ch) is not None or unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Co", "Cn") or 0xFE00 <= code <= 0xFE0F or 0xE0100 <= code <= 0xE01EF
            or 0x180B <= code <= 0x180F or code in (0xFFA0, 0x115F, 0x1160, 0x3164, 0x2800))


FOLDED = {ord(ch): "'" for ch in "\u2018\u2019\u201a\u201b\u2032\u02bc\uff07"}
FOLDED.update({ord(ch): '"' for ch in "\u201c\u201d\u201e\u201f\u2033\uff02"})
FOLDED.update({ord(ch): "-" for ch in "\u2010\u2011\u2012\u2013\u2014\u2015\u2212\ufe58\ufe63\uff0d"})


def tidy(text):
    """The form in which two names or two titles are compared. Look-alike forms of a character are made one (Unicode
    NFKC, before and after capitals are folded away); capitals are ignored; characters that cannot be seen are dropped;
    curly quotes and apostrophes are made straight and every kind of dash a hyphen; line breaks and runs of spaces are
    made one space, and spaces at the ends removed."""
    folded = unicodedata.normalize("NFKC", unicodedata.normalize("NFKC", text).casefold())
    return " ".join("".join(ch for ch in folded if not unseen(ch) or ch.isspace()).translate(FOLDED).split())


def clean_line(text, limit):
    """Other people's text made safe to show on one line of a terminal. A character that cannot be seen is shown as a
    question mark, so that a person can see that something is there."""
    if not isinstance(text, str):
        return "(Trello gave no text)"
    return " ".join("".join("?" if unseen(ch) and not ch.isspace() else ch for ch in text).split())[:limit]


def good_name(text):
    """A stage's name, or a person's role: 1 to 40 characters on one line, plain, with nothing unseen, no character
    that means something to a Markdown page, and no @."""
    return (isinstance(text, str) and 1 <= len(text) <= MAX_NAME and text == text.strip() and "@" not in text and "\n" not in text
            and not any(unseen(ch) for ch in text) and not MARKUP.search(text))


# ---------------------------------------------------------------- the connection


class Connection:
    """Every request goes through here and is written down. Only `confirm` is given a way to write."""

    def __init__(self, get, put, token_path):
        self._get, self._put, self._token_path = get, put, token_path
        self.sent = []

    def wrote(self):
        return any(method == "PUT" for method, _ in self.sent)

    def get(self, path, params=None):
        self.sent.append(("GET", SHOWN_FOR_IT if path == self._token_path else path))
        try:
            status, _, body = self._get(path, params)
        except (OSError, TimeoutError) as err:
            reason = "could not reach Trello (%s)" % type(getattr(err, "reason", err)).__name__
            if self.wrote():
                raise NeedsLooking("after a write was sent, a read failed: %s" % reason)
            raise Refused(reason)
        return status, body

    def token(self):
        """The token's own record. The path holds the token, so it is never written down."""
        return self.get(self._token_path, {"fields": "permissions,dateExpires,idMember"})

    def move_card(self, card_id, list_id, position):
        """One card to one list, at the top or the bottom. Nothing else."""
        if self._put is None:
            raise Refused("this command has no way to write")
        if not (isinstance(card_id, str) and TRELLO_ID.fullmatch(card_id) and isinstance(list_id, str) and TRELLO_ID.fullmatch(list_id) and position in POSITIONS):
            raise Refused("a write names the card and the list by their ids, and gives the position as top or bottom")
        path = "/cards/%s" % card_id
        self.sent.append(("PUT", path))
        status, _, body = self._put(path, None, {"idList": list_id, "pos": position})
        return status, body


def make_live(may_write, opener=None):
    key, token = os.environ.get("TRELLO_API_KEY", ""), os.environ.get("TRELLO_API_TOKEN", "")
    for name, value in (("TRELLO_API_KEY", key), ("TRELLO_API_TOKEN", token)):
        if not value:
            raise Refused("the environment variable %s is not set" % name)
    opener = opener or urllib.request.build_opener(NoRedirect)

    def send(method, path, params, body):
        url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
        data = json.dumps(body).encode("utf-8") if body is not None else None
        request = urllib.request.Request(url, data=data, method=method)
        request.add_header("Authorization", 'OAuth oauth_consumer_key="%s", oauth_token="%s"' % (key, token))      # in a header, never in the address
        request.add_header("Accept", "application/json")
        if data is not None:
            request.add_header("Content-Type", "application/json")
        try:
            with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
                status, raw = response.status, response.read()
        except urllib.error.HTTPError as err:
            status, raw = err.code, b""              # what Trello says in refusing is not read
            err.close()
        except http.client.HTTPException as err:
            raise OSError(type(err).__name__)
        try:
            parsed = json.loads(raw.decode("utf-8")) if raw.strip() else {}
        except (ValueError, RecursionError):
            parsed = {}
        return status, {}, parsed

    def get(path, params=None):
        return send("GET", path, params, None)

    def put(path, params, body):
        ok = (WRITE_PATH.fullmatch(path) is not None and not params and isinstance(body, dict) and set(body) == {"idList", "pos"}
              and isinstance(body["idList"], str) and TRELLO_ID.fullmatch(body["idList"]) is not None and body["pos"] in POSITIONS)
        if not ok:
            raise Refused("the only write this workflow sends is one card's list and its position, top or bottom, and nothing else")
        return send("PUT", path, params, body)

    return Connection(get, put if may_write else None, "/tokens/%s" % token), [key, token]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


# ---------------------------------------------------------------- local files


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0, tzinfo=None)


def stamp(moment):
    return moment.strftime(TIME_FORMAT)


def parse(text):
    return datetime.datetime.strptime(text, TIME_FORMAT)


def canonical(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha_of(text):
    return hashlib.sha256(text.encode("utf-8", "backslashreplace")).hexdigest()


def save_json(path, data):
    """Written whole or not at all: to a file of this run's own, pushed to the disk, then renamed over the first."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False, sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def no_repeats(pairs):
    seen = set()
    for name, _ in pairs:
        if name in seen:
            raise Refused("the file gives the name %s twice in one place" % json.dumps(name)[:60])
        seen.add(name)
    return dict(pairs)


def read_json(path, what):
    try:
        if os.path.getsize(path) > MAX_JSON:
            raise Refused("the %s is larger than this workflow reads" % what)
        with open(path, encoding="utf-8") as f:
            return json.load(f, object_pairs_hook=no_repeats)
    except FileNotFoundError:
        raise Refused("there is no %s at the path given" % what)
    except (OSError, ValueError, UnicodeDecodeError, RecursionError):
        raise Refused("the %s is not JSON that can be read" % what)


def load_allowlist(path):
    data = read_json(path, "sandbox allowlist")
    entries = data.get("sandbox_boards") if isinstance(data, dict) else None
    if not isinstance(entries, list) or not all(isinstance(entry, str) and TRELLO_ID.fullmatch(entry) for entry in entries):
        raise Refused("the sandbox allowlist must hold a list of board ids named sandbox_boards")
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    return set(entries), "the file %s, sha256 %s, which lists %s" % (os.path.basename(path), sha[:16], plural(len(set(entries)), "board"))


def load_workflow(path):
    """The order of the stages, written by a person: {"board": id, "stages": [names]}."""
    data = read_json(path, "workflow file")
    if not isinstance(data, dict) or set(data) != {"board", "stages"}:
        raise Refused("the workflow file must have exactly 'board' and 'stages'")
    stages = data["stages"]
    if not isinstance(data["board"], str) or not TRELLO_ID.fullmatch(data["board"]):
        raise Refused("the workflow file's 'board' is the board's id (24 characters)")
    if not isinstance(stages, list) or not 2 <= len(stages) <= MAX_STAGES or not all(good_name(name) for name in stages):
        raise Refused("the workflow file's 'stages' is a list of 2 to %d list names, in order, each 1 to %d plain characters" % (MAX_STAGES, MAX_NAME))
    if len(set(tidy(name) for name in stages)) != len(stages):
        raise Refused("the workflow file names one stage twice, or two stages that differ only in capitals or spacing")
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    return {"board": data["board"], "stages": list(stages), "note": "the file %s, sha256 %s, which gives %d stages" % (os.path.basename(path), sha[:16], len(stages))}


def read_request(path):
    name = os.path.basename(path)
    if not name.endswith(".json") or not REF.fullmatch(name[:-5]):
        raise Refused("a request is a file whose name is letters, digits and dashes, ending in .json")
    data = read_json(path, "request")
    if isinstance(data, list) or (isinstance(data, dict) and ("cards" in data or isinstance(data.get("card"), list))):
        raise Refused("ONE REQUEST MOVES ONE CARD. This request gives a list. A bulk move is a decision for a person, not a loop: this workflow has no way to do one")
    if not isinstance(data, dict) or set(data) != {"card", "from", "to", "position", "approved_by"}:
        raise Refused("the request must have exactly 'card', 'from', 'to', 'position' and 'approved_by'")
    if not isinstance(data["card"], str) or not CARD_REF.fullmatch(data["card"]):
        raise Refused("'card' is the card's id (24 characters) or its short link (8 characters). A title is not accepted")
    if not good_name(data["from"]) or not good_name(data["to"]):
        raise Refused("'from' and 'to' are each the name of a stage: 1 to %d plain characters" % MAX_NAME)
    if data["position"] not in POSITIONS or not isinstance(data["position"], str):
        raise Refused("'position' is \"top\" or \"bottom\". Nothing finer is offered")
    approver = data["approved_by"]
    if approver is not None and not good_name(approver):
        raise Refused("'approved_by' is null, or who approved the move: a role, 1 to %d plain characters, and not an email address" % MAX_NAME)
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    return {"name": name[:-5], "card": data["card"], "from": data["from"], "to": data["to"], "position": data["position"], "approved_by": approver, "source": name, "source_sha": sha}


def claim_request(state, name):
    """Only one run at a time may confirm a request. The claim is a file made with 'create only if absent', holding the
    time and a mark of this run's own. Returns (path, mark)."""
    path, mark = os.path.join(state, "claims", name), random_source.token_hex(8)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for _ in range(2):
        try:
            handle = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(handle, ("%s|%s" % (stamp(now_utc()), mark)).encode("ascii"))
            os.close(handle)
            return path, mark
        except FileExistsError:
            try:
                with open(path, encoding="ascii") as f:
                    since = parse(f.read().split("|")[0].strip())
            except (OSError, ValueError):
                since = None
            if since is None or since > now_utc():
                raise Refused("there is a claim on this request that cannot be read, or is dated in the future. If no run is confirming it, remove the file "
                              "%s from the claims folder of the state folder by hand, and preview again" % json.dumps(name))
            if now_utc() - since <= datetime.timedelta(minutes=CLAIM_MINUTES):
                raise Refused("another run is confirming this request at this moment (its claim was made at %s). If no run is, that "
                              "run was killed: wait until %d minutes after that time, then preview again" % (stamp(since), CLAIM_MINUTES))
            try:
                os.remove(path)
            except OSError:
                pass
    raise Refused("another run took this request at the same moment")


def holds(claim):
    """True if the claim file is still this run's own."""
    try:
        with open(claim[0], encoding="ascii") as f:
            return f.read().split("|")[-1].strip() == claim[1]
    except OSError:
        return False


def release(claim):
    if holds(claim):            # never another run's
        try:
            os.remove(claim[0])
        except OSError:
            pass


def recent_moves(state, now):
    """How many writes this state folder's own records say were SENT in the last BURST_MINUTES: every record of a write,
    whatever became of it, but one that Trello plainly refused. A write whose outcome is not known is counted."""
    folder, count = os.path.join(state, "written"), 0
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return 0
    for name in names:
        try:
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                record = json.load(f)
            refused_plainly = isinstance(record["status"], str) and record["status"].startswith("Trello refused it (")
            when = None if refused_plainly else parse(record["written_at"] or record["confirmed_at"])
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            when = None
        if when is not None and datetime.timedelta(0) <= now - when <= datetime.timedelta(minutes=BURST_MINUTES):
            count += 1
    return count


# ---------------------------------------------------------------- reading Trello


def read_me(conn):
    status, body = conn.get("/members/me", {"fields": "id"})
    if status == 401:
        raise Refused("Trello rejected the key or the token (401). Check TRELLO_API_KEY and TRELLO_API_TOKEN")
    if status != 200 or not isinstance(body, dict) or not isinstance(body.get("id"), str) or not TRELLO_ID.fullmatch(body["id"]):
        raise Refused("Trello did not say which member this token belongs to (status %d)" % status)
    return body["id"]


def read_card(conn, ref):
    status, body = conn.get("/cards/%s" % ref, {"fields": "name,idBoard,idList,closed,shortLink,pos"})
    if status == 401:
        raise Refused("Trello rejected the key or the token (401), or this token may not see the card")
    if status in (400, 403, 404):
        raise Refused("Trello answered %d for the card %s. It does not exist, or this token's member may not see it" % (status, quoted(ref)))
    ok = (status == 200 and isinstance(body, dict) and all(isinstance(body.get(k), str) and TRELLO_ID.fullmatch(body[k]) for k in ("id", "idBoard", "idList"))
          and isinstance(body.get("shortLink"), str) and re.fullmatch(r"[A-Za-z0-9]{8}", body["shortLink"]) and isinstance(body.get("closed"), bool) and a_number(body.get("pos")))
    if not ok or ref not in (body["id"], body["shortLink"]):
        raise Refused("Trello's answer for the card %s could not be used (status %d)" % (quoted(ref), status))
    return {"id": body["id"], "short": body["shortLink"], "board_id": body["idBoard"], "list_id": body["idList"], "closed": body["closed"], "title": clean_line(body.get("name"), 100), "pos": body["pos"]}


def a_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value == value and abs(value) != float("inf")


def read_board(conn, board_id):
    status, body = conn.get("/boards/%s" % board_id, {"fields": "name,closed"})
    if status != 200 or not isinstance(body, dict) or body.get("id") != board_id or not isinstance(body.get("closed"), bool):
        raise Refused("Trello did not give the card's board (status %d), so nothing is assumed" % status)
    return {"id": board_id, "closed": body["closed"], "name": clean_line(body.get("name"), 80)}


def read_lists(conn, board_id):
    """Every list of the board, ARCHIVED ONES INCLUDED: [{"id", "name", "closed"}], in the board's order."""
    status, body = conn.get("/boards/%s/lists" % board_id, {"filter": "all", "fields": "name,closed,pos"})
    ok = status == 200 and isinstance(body, list) and bool(body) and all(
        isinstance(row, dict) and isinstance(row.get("id"), str) and TRELLO_ID.fullmatch(row["id"]) and isinstance(row.get("name"), str) and isinstance(row.get("closed"), bool) and a_number(row.get("pos"))
        for row in body)
    if not ok or len(set(row["id"] for row in body)) != len(body):
        raise Refused("Trello did not give the board's lists (status %d), so it is not known which lists exist or are archived. Nothing is assumed" % status)
    return [{"id": row["id"], "name": row["name"], "closed": row["closed"]} for row in sorted(body, key=lambda row: (row["pos"], row["id"]))]


def read_role(conn, board_id, me):
    """What the token's member is on the board: "admin", "normal", "observer", or "not an active member"."""
    status, body = conn.get("/boards/%s/memberships" % board_id, {"filter": "all"})
    if status != 200 or not isinstance(body, list) or not all(isinstance(row, dict) for row in body):
        raise Refused("Trello did not give the board's memberships (status %d), so it is not known whether this member may move a card. Nothing is assumed" % status)
    mine = [row for row in body if row.get("idMember") == me]
    if len(mine) != 1 or mine[0].get("deactivated") is not False or mine[0].get("memberType") not in ("admin", "normal", "observer"):
        return "not an active member"
    return mine[0]["memberType"]


def read_board_cards(conn, board_id):
    """Every card of the board, ARCHIVED ONES INCLUDED: [{"id", "list_id", "closed", "pos", "title"}]. A board with as
    many cards as are read, or more, is refused: with some unread, "nowhere else" could not be said."""
    status, body = conn.get("/boards/%s/cards" % board_id, {"filter": "all", "fields": "name,idList,closed,pos", "limit": str(READ_LIMIT)})
    ok = status == 200 and isinstance(body, list) and all(
        isinstance(row, dict) and isinstance(row.get("id"), str) and TRELLO_ID.fullmatch(row["id"]) and isinstance(row.get("idList"), str) and TRELLO_ID.fullmatch(row["idList"])
        and isinstance(row.get("closed"), bool) and a_number(row.get("pos")) for row in body)
    if not ok:
        raise Refused("Trello did not give the board's cards (status %d), so the card's place among them cannot be read. Nothing is assumed" % status)
    if len(body) >= READ_LIMIT:
        raise Refused("the board has %d cards or more, which is as many as this workflow reads. With some unread it could not say where the card would stand, "
                      "or that it is in one place only. Move cards on this board by hand" % READ_LIMIT)
    return [{"id": row["id"], "list_id": row["idList"], "closed": row["closed"], "pos": row["pos"], "title": row.get("name") if isinstance(row.get("name"), str) else ""} for row in body]


def in_list(cards, list_id):
    """The ids of the open cards of one list, in the order Trello shows them: by position, top first."""
    return [row["id"] for row in sorted((row for row in cards if row["list_id"] == list_id and not row["closed"]), key=lambda row: (row["pos"], row["id"]))]


def read_checklists(conn, card_id):
    """The card's checklists, counted: {"lists", "items", "ticked"}."""
    status, body = conn.get("/cards/%s/checklists" % card_id, {"checkItems": "all", "checkItem_fields": "state", "fields": "idCard"})
    if status != 200 or not isinstance(body, list):
        raise Refused("Trello did not give the card's checklists (status %d), so it is not known whether any item is open. Nothing is assumed" % status)
    items = []
    for row in body:
        rows = row.get("checkItems") if isinstance(row, dict) and row.get("idCard") == card_id else None
        if not isinstance(rows, list) or not all(isinstance(item, dict) and item.get("state") in ("complete", "incomplete") and isinstance(item.get("id"), str) for item in rows):
            raise Refused("Trello's list of the card's checklists could not be read, so it is not known whether any item is open. Nothing is assumed")
        items.extend((item["id"], item["state"]) for item in rows)
    states = [state for _, state in items]
    return {"lists": len(body), "items": len(items), "ticked": states.count("complete"), "which": state_of(sorted(items))}


def read_moves(conn, card_id):
    """The card's latest moves between lists, newest first: [{"id", "by", "from", "to"}]. None if Trello does not
    give them in the shape expected; the tool then says so and goes on without them."""
    status, body = conn.get("/cards/%s/actions" % card_id, {"filter": "updateCard:idList", "limit": str(MOVES_READ), "fields": "type,date,data,idMemberCreator", "memberCreator": "false"})
    if status != 200 or not isinstance(body, list):
        return None
    found = []
    for raw in body:
        data = raw.get("data") if isinstance(raw, dict) else None
        before, after = (data.get("listBefore"), data.get("listAfter")) if isinstance(data, dict) else (None, None)
        ok = (isinstance(raw, dict) and isinstance(raw.get("id"), str) and TRELLO_ID.fullmatch(raw["id"]) and isinstance(raw.get("idMemberCreator"), str) and isinstance(raw.get("date"), str)
              and isinstance(before, dict) and isinstance(after, dict) and isinstance(before.get("id"), str) and isinstance(after.get("id"), str))
        if not ok:
            return None
        found.append({"id": raw["id"], "by": raw["idMemberCreator"], "from": before["id"], "to": after["id"], "date": raw["date"]})
    if len(set(row["id"] for row in found)) != len(found):
        return None
    found.sort(key=lambda row: (row["date"], row["id"]), reverse=True)
    return [{"id": row["id"], "by": row["by"], "from": row["from"], "to": row["to"]} for row in found]


def check_token(conn, board_id, me):
    """(facts about the token, reasons the write may not go ahead). Asked of Trello, not assumed."""
    facts, reasons = {"token_read": None, "token_write": None, "token_expires": None}, []
    status, body = conn.token()
    permissions = body.get("permissions") if status == 200 and isinstance(body, dict) else None
    if not isinstance(permissions, list) or body.get("idMember") != me:
        reasons.append("Trello did not say what this token may do (status %d), so it is not assumed that it may write" % status)
        return facts, reasons
    boards = [row for row in permissions if isinstance(row, dict) and row.get("modelType") == "Board" and row.get("idModel") in ("*", board_id)]
    facts["token_read"], facts["token_write"] = any(row.get("read") is True for row in boards), any(row.get("write") is True for row in boards)
    expires = body.get("dateExpires")
    if expires is None:
        facts["token_expires"] = "never (Trello gives no expiry)"
    elif isinstance(expires, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,6})?Z", expires):
        facts["token_expires"] = expires
        if expires[:19] <= now_utc().strftime("%Y-%m-%dT%H:%M:%S"):
            reasons.append("this token expired at %s. Make a new one" % expires)
    else:
        reasons.append("Trello gave the token's expiry in a form that could not be read, so it is not assumed that the token is still good")
    if not facts["token_write"]:
        reasons.append("this token may not write to this board. A move sent with it would be refused by Trello. A write needs a token made with write scope")
    return facts, reasons


def own_move(new, me, dest_id):
    """Of the moves that are new in a card's history, the one that is this run's: (its action id or None, how many
    new moves are someone else's or go somewhere else). An id is given only if there is exactly one new move, made
    by the token's member, into the destination list."""
    ours = [row for row in new if row["by"] == me and row["to"] == dest_id]
    return (ours[0]["id"] if len(ours) == 1 and len(new) == 1 else None), len(new) - len(ours)


# ---------------------------------------------------------------- the rules


def judge(stages, at, to, checklist, approver):
    """The rules, applied to a request: `at` and `to` are places in the order of stages, counted from 0. Returns the
    kind of move: "forward", "back" or "reorder". Raises Refused, with the reason, for a move the rules do not allow."""
    last = len(stages) - 1
    if to > at + 1:
        skipped = stages[at + 1:to]
        raise Refused("THE RULES DO NOT ALLOW THIS MOVE: it goes forward past %s (%s). A card moves forward one stage at a time, so that no stage's work is claimed without being done. "
                      "Move it to %s first" % (plural(len(skipped), "stage"), ", ".join(json.dumps(name) for name in skipped), json.dumps(stages[at + 1])))
    kind = "reorder" if to == at else "back" if to < at else "forward"
    into_last = kind == "forward" and to == last
    if not into_last:
        if approver is not None:
            raise Refused("'approved_by' is for a move into the last stage, %s. For any other move it is null, so that no request claims an approval nobody needed to give" % json.dumps(stages[last]))
        return kind
    open_items = checklist["items"] - checklist["ticked"]
    if open_items:
        raise Refused("THE RULES DO NOT ALLOW THIS MOVE: THE CARD HAS %s NOT TICKED (%d of %d are ticked), and %s is the last stage. A card with an open item is not moved there by this workflow, "
                      "and there is no override. Tick the items when the work is done, or move the card by hand" % (
                          "1 CHECKLIST ITEM" if open_items == 1 else "%d CHECKLIST ITEMS" % open_items, checklist["ticked"], checklist["items"], json.dumps(stages[last])))
    if approver is None:
        raise Refused("THE RULES DO NOT ALLOW THIS MOVE AS ASKED: A MOVE INTO THE LAST STAGE, %s, NEEDS A SECOND PERSON. The request's 'approved_by' is null. "
                      "It must say who approved the move, by a role, and the person confirming must be someone else" % json.dumps(stages[last]))
    return kind


def resolve(lists, name, what):
    """The one open list of the board with this exact name. `what` is "destination" or "source"."""
    named = [row for row in lists if row["name"] == name]
    live = [row for row in named if not row["closed"]]
    if not named:
        raise Refused("THE %s LIST DOES NOT EXIST: no list on the board is named %s, open or archived. A name is matched exactly" % (what.upper(), json.dumps(name)))
    if not live:
        raise Refused("THE %s LIST IS ARCHIVED: the board's only list named %s is archived (list id %s). A card is not moved %s an archived list" % (
            what.upper(), json.dumps(name), named[0]["id"], "into" if what == "destination" else "by this workflow out of"))
    if len(live) > 1:
        raise Refused("TWO OPEN LISTS ON THE BOARD ARE NAMED %s (list ids %s), so the %s is not one list. Rename one of them" % (json.dumps(name), ", ".join(row["id"] for row in live), what))
    return live[0]


# ---------------------------------------------------------------- what a request means


def state_of(ids):
    """One short code for some cards in an order. Any card added, removed or put elsewhere changes it."""
    return sha_of(canonical(list(ids)))[:16]


def build_proposal(conn, request, workflow_path, allowlist_path):
    """The one place that decides what a request means. The preview shows its result; confirm compares with it.
    Returns (proposal, what was read)."""
    allowed, note = load_allowlist(allowlist_path)
    flow = load_workflow(workflow_path)
    stages = flow["stages"]
    me = read_me(conn)
    card = read_card(conn, request["card"])
    if card["board_id"] not in allowed:
        raise Refused("the card %s is on the board %s, which is not on the sandbox allowlist (%s). This workflow writes only to a board listed there"
                      % (card["short"], card["board_id"], os.path.basename(allowlist_path)))
    if flow["board"] != card["board_id"]:
        raise Refused("the workflow file gives the order of stages for the board %s, and the card %s is on the board %s. The order of one board's lists says nothing about another's"
                      % (flow["board"], card["short"], card["board_id"]))
    board = read_board(conn, card["board_id"])
    if board["closed"]:
        raise Refused("the card %s is on a closed board. Nothing is moved on it" % card["short"])
    lists = read_lists(conn, board["id"])
    dest = resolve(lists, request["to"], "destination")            # the destination first, before anything else about the move
    for key in ("to", "from"):
        if request[key] not in stages:
            raise Refused("THE RULES DO NOT ALLOW THIS MOVE: '%s' names %s, which is not a stage in the workflow file. The tool cannot tell what a move %s such a list would mean. "
                          "The stages are: %s" % (key, json.dumps(request[key]), "into" if key == "to" else "out of", ", ".join(json.dumps(name) for name in stages)))
    source = resolve(lists, request["from"], "source")
    if card["closed"]:
        raise Refused("the card %s is archived. An archived card is not moved" % card["short"])
    checklist = read_checklists(conn, card["id"])
    at, to = stages.index(request["from"]), stages.index(request["to"])
    kind = judge(stages, at, to, checklist, request["approved_by"])
    cards = read_board_cards(conn, board["id"])
    mine = [row for row in cards if row["id"] == card["id"]]
    if len(mine) != 1 or (mine[0]["list_id"], mine[0]["closed"]) != (card["list_id"], card["closed"]):
        raise Refused("Trello's list of the board's cards does not hold the card %s once, in the list Trello gives for the card itself. Its answers disagree, so nothing is assumed" % card["short"])
    dest_cards = in_list(cards, dest["id"])
    wanted_at = 0 if request["position"] == "top" else -1
    if card["list_id"] == dest["id"] and (kind != "reorder" or dest_cards[wanted_at] == card["id"]):
        action = "present"
    elif card["list_id"] == source["id"]:
        action = "move"
    else:
        here = [row for row in lists if row["id"] == card["list_id"]]
        raise Refused("THE CARD IS NOT IN THE LIST THE REQUEST SAYS IT IS IN. The request says %s (list id %s). The card is in list id %s%s. Nothing is moved on a wrong belief about where a card is"
                      % (json.dumps(request["from"]), source["id"], card["list_id"], ", which is ARCHIVED" if here and here[0]["closed"] else ""),
                      ["  That list's name: %s" % clean_line(here[0]["name"], 80)] if here else [])
    role = read_role(conn, board["id"], me)
    facts, reasons = check_token(conn, board["id"], me)
    facts["role"] = role
    if role not in ("admin", "normal"):
        reasons.insert(0, "the token's member is %s of the board, and only an ordinary member or an admin may move a card with this workflow" % ("an observer" if role == "observer" else role))
    if reasons:
        raise Refused("; ".join(reasons))
    moves = read_moves(conn, card["id"])
    others = [card_id for card_id in dest_cards if card_id != card["id"]]
    same_title = sum(1 for row in cards if row["id"] != card["id"] and not row["closed"] and tidy(row["title"]) == tidy(mine[0]["title"]))
    proposal = {"request": request["name"], "source": request["source"], "source_sha": request["source_sha"], "allowlist": note, "workflow": flow["note"], "stages": stages, "member": me,
                "board_id": board["id"], "card": {"id": card["id"], "short": card["short"]}, "here": card["list_id"], "names": state_of([card["title"], board["name"]]), "read": {"cards": len(cards), "archived": sum(1 for row in cards if row["closed"])},
                "from": {"stage": request["from"], "number": at + 1, "list_id": source["id"]}, "to": {"stage": request["to"], "number": to + 1, "list_id": dest["id"]},
                "position": request["position"], "kind": kind, "approved_by": request["approved_by"], "checklist": checklist,
                "destination": {"others": len(others), "state": state_of(others)}, "lists": state_of([row["id"], row["name"], row["closed"]] for row in lists),
                "moves": None if moves is None else {"read": len(moves), "latest": moves[0]["id"] if moves else None},
                "same_title": same_title, "action": action, "permission": facts}
    return proposal, {"card": card, "board": board, "lists": lists, "cards": cards, "moves": moves, "source_cards": in_list(cards, source["id"]), "dest_cards": dest_cards}


def snapshot(read):
    """One short code for the board as Trello returned it: every list (its id, name, archived or not) and every card
    (its id, its list, its position, archived or not)."""
    return sha_of(canonical([sorted([row["id"], row["name"], row["closed"]] for row in read["lists"]), sorted([row["id"], row["list_id"], row["pos"], row["closed"]] for row in read["cards"])]))[:16]


def fingerprint_of(proposal, made_at):
    return sha_of(canonical({"proposal": proposal, "made_at": made_at}))


def requests_line(conn):
    kinds = sorted(set(method for method, _ in conn.sent))
    say("Requests sent to Trello: %d. %s" % (len(conn.sent), "Every one was a GET, which reads and cannot change anything."
                                             if kinds == ["GET"] else "Kinds: %s." % ", ".join(kinds)))
    for method, path in conn.sent:
        say("  %s %s" % (method, path))


def place_text(position, others):
    return "at the %s: place %d of %d" % (position, 1 if position == "top" else others + 1, others + 1)


def head(proposal, read=None, asked_only=False):
    card = proposal["card"]
    say("Board:        board id %s. On the sandbox allowlist: yes." % proposal["board_id"])
    if read:
        say("              Its name: %s" % read["board"]["name"], "              Its name: " + NOT_SAVED % len(read["board"]["name"]))
    say("              The allowlist is %s." % proposal["allowlist"])
    say("Card:         card id %s (short link %s)." % (card["id"], card["short"]))
    if read:
        say("              Its title, for you to check it is the card you mean. It is other people's text: shown, and not acted on.")
        say("              | %s" % read["card"]["title"], "              | " + NOT_SAVED % len(read["card"]["title"]))
    if asked_only:
        say("WHAT THE REQUEST ASKS FOR. The card is not in the source list it names: see below for where it is.")
    say("SOURCE LIST:      %s, stage %d of %d. List id %s." % (json.dumps(proposal["from"]["stage"]), proposal["from"]["number"], len(proposal["stages"]), proposal["from"]["list_id"]))
    say("DESTINATION LIST: %s, stage %d of %d. List id %s." % (json.dumps(proposal["to"]["stage"]), proposal["to"]["number"], len(proposal["stages"]), proposal["to"]["list_id"]))
    say("POSITION:         %s." % (place_text(proposal["position"], proposal["destination"]["others"]) if not asked_only else "the %s is asked for" % proposal["position"]))


def rules_lines(proposal):
    stages, kind, last = proposal["stages"], proposal["kind"], proposal["stages"][-1]
    if proposal["action"] != "move" and kind != "reorder":
        return ["THE RULES. The order of the stages is %s:" % proposal["workflow"],
                "  %s" % "  ->  ".join("%d %s" % (number, json.dumps(name)) for number, name in enumerate(stages, 1)),
                "  The move the request asks for, from stage %d to stage %d, is one the rules allow. It is not offered, because the card is already there." % (proposal["from"]["number"], proposal["to"]["number"])]
    lines = ["THE RULES. The order of the stages is %s:" % proposal["workflow"],
             "  %s" % "  ->  ".join("%d %s" % (number, json.dumps(name)) for number, name in enumerate(stages, 1)),
             "  The last stage, %s, is the one that says the work is finished." % json.dumps(last)]
    if kind == "reorder":
        lines.append("  This is A REORDER within one list. The card's status does not change. Allowed.")
    elif kind == "back":
        lines.append("  This move goes BACK, from stage %d to stage %d. Sending work back is allowed, by any number of stages. One person is enough." % (proposal["from"]["number"], proposal["to"]["number"]))
    elif proposal["to"]["number"] == len(stages):
        lines.append("  This move goes FORWARD ONE STAGE, INTO THE LAST STAGE. It says the work is finished. Two more rules apply, and both are met:")
        lines.append("    no checklist item is open (see below);")
        lines.append("    A SECOND PERSON IS NAMED AS HAVING APPROVED IT: %s. THE TOOL CANNOT CHECK THAT THIS PERSON EXISTS OR AGREED." % json.dumps(proposal["approved_by"]))
        lines.append("    It records the words the request gives, and will refuse a confirmation by someone who gives the same words.")
    else:
        lines.append("  This move goes FORWARD ONE STAGE, from stage %d to stage %d. Allowed. One person is enough: it is not into the last stage." % (proposal["from"]["number"], proposal["to"]["number"]))
    return lines


def checklist_line(checklist):
    if not checklist["items"]:
        return "THE CARD'S CHECKLISTS: %s, with no items. Nothing is open, and nothing says the work was done either." % ("none" if not checklist["lists"] else plural(checklist["lists"], "checklist"))
    open_items = checklist["items"] - checklist["ticked"]
    return "THE CARD'S CHECKLISTS: %d of %d items ticked, in %s. %s" % (checklist["ticked"], checklist["items"], plural(checklist["lists"], "checklist"),
                                                                     "%s OPEN." % ("1 ITEM IS" if open_items == 1 else "%d ITEMS ARE" % open_items) if open_items else "None is open. A tick says a box was ticked, not that the work was done.")


# ---------------------------------------------------------------- preview


def cmd_preview(args, conn):
    request = read_request(args.request)
    proposal, read = build_proposal(conn, request, args.workflow, args.allowlist)
    before = snapshot(read)
    again, read_again = build_proposal(conn, request, args.workflow, args.allowlist)
    after = snapshot(read_again)
    if after != before or canonical(again) != canonical(proposal):
        raise Refused("the board changed in Trello while the preview was being made. Preview again")
    moving, facts, card = proposal["action"] == "move", proposal["permission"], proposal["card"]
    say("PREVIEW. Nothing has been written." if moving else "NOTHING TO MOVE. Nothing has been written.")
    say("")
    head(proposal, read, asked_only=not moving and proposal["kind"] != "reorder")
    say("Request:      %s, sha256 %s." % (proposal["source"], proposal["source_sha"][:16]))
    say("")
    here = read["dest_cards"] if proposal["here"] == proposal["to"]["list_id"] else read["source_cards"]
    say("WHERE THE CARD IS NOW, as Trello has it: in list id %s, at place %d of %d." % (proposal["here"], here.index(card["id"]) + 1, len(here)))
    if moving:
        say("  That is the source list the request names. The request's belief about where the card is, is right.")
    say("")
    for line in rules_lines(proposal):
        say(line)
    say("")
    say(checklist_line(proposal["checklist"]))
    say("")
    if moving:
        say("THE CHANGE, exactly: card id %s goes from list id %s to list id %s, %s." % (card["id"], proposal["from"]["list_id"], proposal["to"]["list_id"], proposal["position"] == "top" and "to the top" or "to the bottom"))
        say("  The destination list holds %s now%s. After the move it would hold %d, with this card %s." % (
            plural(proposal["destination"]["others"], "other open card"), "" if proposal["destination"]["others"] else ", so the card would be alone in it",
            proposal["destination"]["others"] + 1, "first" if proposal["position"] == "top" else "last"))
        say("  Exactly what is sent to Trello, and nothing else:  idList = %s, pos = %s" % (proposal["to"]["list_id"], proposal["position"]))
        say("  Not changed: the card's title, description, members, labels, dates, comments and checklists. Trello may tell people watching the card or the lists.")
    elif proposal["kind"] == "reorder":
        say("THE CARD IS ALREADY AT THE %s OF THAT LIST. It is not moved again." % proposal["position"].upper())
    else:
        at = read["dest_cards"].index(card["id"]) + 1
        say("THE CARD IS ALREADY IN THE DESTINATION LIST, at place %d of %d. It is not moved again." % (at, len(read["dest_cards"])))
        if read["dest_cards"][0 if proposal["position"] == "top" else -1] != card["id"]:
            say("  IT IS NOT AT THE %s, which the request asks for. Other cards have been put there, or it was moved by hand. To put it there, make a request" % proposal["position"].upper())
            say("  from this list to this list: that is a reorder, and is previewed as one.")
    say("")
    scope_line = "The token:  it belongs to member id %s. Write scope for this board: %s. Read: %s. It expires: %s."
    scope = ("yes" if facts["token_write"] else "NO", "yes" if facts["token_read"] else "NO", facts["token_expires"])
    say(scope_line % ((proposal["member"],) + scope), scope_line % (("[an account's id: shown on screen and not saved]",) + scope))
    say("Permission check, asked of Trello: the token's member is on this board as: %s. An ordinary member or an admin may move a card." % facts["role"])
    say("Duplicate check, made against the board as Trello returned it for this preview (the requests are listed below; this tool reads no saved")
    say("  copy of a board). Cards read from the board: %d, of which archived: %d." % (len(read["cards"]), sum(1 for row in read["cards"] if row["closed"])))
    say("  Is this card already in the destination list: %s." % ("YES" if proposal["here"] == proposal["to"]["list_id"] else "no"))
    say("  Other open cards on the board with the same title as this one, which is what a copy of it would be: %d.%s" % (proposal["same_title"], " A COPY IS ANOTHER CARD: look at the board before moving this one." if proposal["same_title"] else ""))
    say("  The card's own id is in that list of cards once. Trello gives a card one list, so that can only be otherwise if its answers disagree.")
    if proposal["moves"] is None:
        say("  The card's history of moves: TRELLO DID NOT GIVE IT in the shape expected, so it is not used.")
    else:
        say("  The card's history of moves between lists, as Trello gives it: %s read%s." % (plural(proposal["moves"]["read"], "move"), ". The latest is action id %s" % proposal["moves"]["latest"] if proposal["moves"]["latest"] else ""))
    say("Where Trello cannot check: its request to move a card has no 'only if it is still there' condition. The confirmation reads the card and the")
    say("  destination list again just before the write and stops if either is not what this preview saw. After the write it reads the board back.")
    say("")
    say("Snapshot of the board, as Trello returned it, before the preview: %s" % before)
    say("Snapshot of the board, as Trello returned it, after the preview:  %s" % after)
    say("The two are the same: a preview whose two reads differ is refused, and not shown. Both reads are this preview's own, made before and after")
    say("  everything else it read. A snapshot is of every list of the board (its id, name, archived or not) and every card (its id, its list,")
    say("  its position, archived or not). It is not of titles, descriptions, labels, members, comments or what a checklist says.")
    requests_line(conn)
    say("")
    if not moving:
        say("No fingerprint is issued, because there is nothing to confirm, and nothing was sent.")
        return 0
    made = now_utc()
    made_at, expires_at = stamp(made), stamp(made + datetime.timedelta(minutes=LIMIT_MINUTES))
    fingerprint = fingerprint_of(proposal, made_at)
    code = fingerprint[:12]
    path = os.path.join(args.state, "previews", code + ".json")
    if os.path.exists(path):
        raise Refused("a preview with this fingerprint was made a moment ago. Wait a second and preview again")
    save_json(path, {"fingerprint": fingerprint, "made_at": made_at, "expires_at": expires_at, "proposal": proposal, "state": "open"})
    say("Fingerprint of this preview: %s" % code)
    say("Made:    %s" % made_at)
    say("Expires: %s (%d minutes after it was made)" % (expires_at, LIMIT_MINUTES))
    say("")
    say("Nothing has been written. To move this card, a person who has read this preview confirms it by its fingerprint.")
    say("The fingerprint is a checksum, not a secret: that a person read this is a rule for whoever runs the tool, and is not checked by it.")
    return 0


# ---------------------------------------------------------------- confirm


def good_record(record):
    """Whether a saved preview's proposal, or a saved write, names things in the shapes this tool writes. A record is
    read from a file, and a file can be edited."""
    try:
        ids = [record["board_id"], record["card"]["id"], record["member"], record["from"]["list_id"], record["to"]["list_id"]]
        return (all(isinstance(value, str) and TRELLO_ID.fullmatch(value) for value in ids) and re.fullmatch(r"[A-Za-z0-9]{8}", record["card"]["short"]) is not None
                and record["position"] in POSITIONS and good_name(record["from"]["stage"]) and good_name(record["to"]["stage"])
                and (record["approved_by"] is None or good_name(record["approved_by"])) and record["kind"] in ("forward", "back", "reorder"))
    except (KeyError, TypeError):
        return False


def read_preview_record(state, code):
    path = os.path.join(state, "previews", code + ".json")
    try:
        with open(path, encoding="utf-8") as f:
            saved = json.load(f)
        made = parse(saved["made_at"])
        genuine = fingerprint_of(saved["proposal"], saved["made_at"])
        status = saved["state"]
    except FileNotFoundError:
        raise Refused("there is no preview with the fingerprint %s. Make a preview, read it, and confirm that one" % code)
    except (OSError, ValueError, KeyError, TypeError):
        raise Refused("the saved preview %s cannot be read, so it cannot be confirmed" % code)
    if genuine != saved.get("fingerprint") or genuine[:12] != code:
        raise Refused("the saved preview %s has been altered since it was made, so it cannot be confirmed" % code)
    if not (isinstance(status, str) and good_record(saved["proposal"])):
        raise Refused("the saved preview %s does not hold what a preview holds, so it cannot be confirmed" % code)
    return path, saved, made, status


def differences(before, now):
    """How the request worked out now differs from the preview: a list of words, empty if it is the same."""
    if before["source_sha"] != now["source_sha"] or before["source"] != now["source"]:
        return ["the request is not the file the preview showed"]
    if before["allowlist"] != now["allowlist"]:
        return ["the allowlist file is not the one the preview used"]
    if before["workflow"] != now["workflow"] or before["stages"] != now["stages"]:
        return ["the workflow file, which gives the order of the stages, is not the one the preview used"]
    said = []
    if (before["card"], before["board_id"]) != (now["card"], now["board_id"]):
        said.append("the card is not the card the preview found, or is on another board")
    if before["names"] != now["names"]:
        said.append("THE CARD'S TITLE, OR THE BOARD'S NAME, HAS CHANGED SINCE THE PREVIEW. The title is what you were shown to check that it is the card you mean")
    if before["here"] != now["here"]:
        said.append("THE CARD HAS BEEN MOVED SINCE THE PREVIEW: it was in list id %s then and is in list id %s now%s" % (
            before["here"], now["here"], ". IT IS IN THE DESTINATION LIST NOW, so it is not moved" if before["action"] == "move" and now["action"] == "present" else ""))
    if (before["from"], before["to"]) != (now["from"], now["to"]) or before["lists"] != now["lists"]:
        said.append("the board's lists are not what the preview showed: one has been added, renamed, archived or brought back")
    if before["destination"] != now["destination"]:
        said.append("THE DESTINATION LIST HAS CHANGED SINCE THE PREVIEW: it held %s then and holds %s now, or their order changed. The place the card would take is not the place previewed"
                    % (plural(before["destination"]["others"], "other card"), now["destination"]["others"]))
    if before["checklist"] != now["checklist"]:
        said.append("THE CARD'S CHECKLISTS HAVE CHANGED SINCE THE PREVIEW: %d of %d items were ticked then, and %d of %d are now%s"
                    % (before["checklist"]["ticked"], before["checklist"]["items"], now["checklist"]["ticked"], now["checklist"]["items"],
                       ". The numbers are the same, and the items ticked are not the same items" if (before["checklist"]["ticked"], before["checklist"]["items"]) == (now["checklist"]["ticked"], now["checklist"]["items"]) else ""))
    if before["read"] != now["read"] and not said:
        said.append("the board holds another number of cards, or of archived cards, than the preview read: one has been added, deleted, archived or brought back")
    if before["moves"] != now["moves"]:
        said.append("the card's history of moves is not what the preview saw: it has been moved, perhaps away and back")
    if before["permission"] != now["permission"] or before["member"] != now["member"]:
        said.append("the token, or what its member may do on the board, is not what the preview showed")
    if not said and canonical(before) != canonical(now):
        said.append("what Trello returns for this request is not what the preview showed")
    return said


def cmd_confirm(args, conn):
    code = (args.fingerprint or "").strip().lower()
    if not code:
        raise Refused("no confirmation was given. A confirmation names the fingerprint of the preview it approves, and there is no way to write without one")
    if len(code) != 12 or any(ch not in "0123456789abcdef" for ch in code):
        raise Refused("a fingerprint is 12 characters, each 0 to 9 or a to f")
    name = (args.confirmed_by or "").strip()
    if not name:
        raise Refused("no confirmation was given. A confirmation gives the name of the person confirming")
    if not good_name(name):
        raise Refused("the confirming person's name must be short plain text, and not an email address")
    request = read_request(args.request)
    if request["approved_by"] is not None and tidy(request["approved_by"]) == tidy(name):
        raise Refused("THE PERSON CONFIRMING GIVES THE SAME NAME AS THE APPROVER IN THE REQUEST (%s). A move that needs a second person is approved by one person and confirmed by another. "
                      "The tool compares the words it is given; it cannot know who is typing" % json.dumps(name))
    claim = claim_request(args.state, request["name"])
    try:
        return confirm_claimed(args, conn, request, code, name, claim)
    finally:
        release(claim)


def confirm_claimed(args, conn, request, code, name, claim):
    preview_file, saved, made, status = read_preview_record(args.state, code)      # read AFTER the claim
    if status != "open":
        raise Refused("the preview %s has been used (recorded as '%s'). A fingerprint is used once. Preview again: a card that is "
                      "in the destination list will be found, and not moved again" % (code, status))
    confirmed = now_utc()
    now = confirmed + datetime.timedelta(minutes=args.pretend_minutes_later or 0)
    if args.pretend_minutes_later:
        say("TEST CLOCK: pretending it is %d minutes later than it is." % args.pretend_minutes_later)
    age = now - made
    if age < datetime.timedelta(0):
        raise Refused("the preview %s is dated later than the clock says it is now" % code)
    if age > datetime.timedelta(minutes=LIMIT_MINUTES):
        raise Refused("this preview is too old. It was made %d minutes ago and the limit is %d. Make a new preview and read it" % (age.total_seconds() // 60, LIMIT_MINUTES))
    before = saved["proposal"]
    if before.get("request") != request["name"]:
        raise Refused("the preview %s was made for another request file. Make a new preview and read it" % code)
    if (before["source"], before["source_sha"]) != (request["source"], request["source_sha"]):
        raise Refused("the change is not the one that was previewed: the request is not the file the preview showed. Make a new preview and read it")
    burst = recent_moves(args.state, confirmed)
    if burst >= BURST:
        raise Refused("THIS WOULD BE WRITE NUMBER %d SENT FROM THIS STATE FOLDER IN %d MINUTES, and the limit is %d. A bulk move is a decision for a person, not a loop. "
                      "If each of these moves was looked at by a person, wait and confirm a new preview; if not, stop here" % (burst + 1, BURST_MINUTES, BURST))
    proposal, read = build_proposal(conn, request, args.workflow, args.allowlist)
    differs = differences(before, proposal)
    if differs:
        raise Refused("the change is not the one that was previewed: %s. Make a new preview and read it" % "; ".join(differs))
    card_id, me, source_id, dest_id, position = proposal["card"]["id"], proposal["member"], proposal["from"]["list_id"], proposal["to"]["list_id"], proposal["position"]
    reorder = proposal["kind"] == "reorder"

    say("CONFIRMATION for preview %s, given by: %s (the name given with the confirmation)." % (code, name))
    if proposal["approved_by"] is not None:
        say("APPROVED BY, as the request says: %s. This is a second name, and not the confirmer's. The tool cannot check that this person exists or agreed." % json.dumps(proposal["approved_by"]))
    say("")
    head(proposal)
    say("")
    say("Checked in this run, before writing. The run stops at the first check that fails, so each line below was passed:")
    say("  the preview is %s old, and the limit is %d: ok" % (plural(int(age.total_seconds() // 60), "minute"), LIMIT_MINUTES))
    say("  what the saved preview holds still matches its fingerprint, and it is marked as not used: ok")
    say("  writes sent from this state folder in the last %d minutes, by its own records: %d, and the limit is %d: ok" % (BURST_MINUTES, burst, BURST))
    say("  the request, worked out again against Trello, is exactly what the preview showed: ok")
    say("  the card's board is on the sandbox allowlist, and the workflow file is the one the preview used: ok")
    say("  the rules allow the move: %s: ok" % ("a reorder within one list" if reorder else "back" if proposal["kind"] == "back" else "forward one stage" + (", into the last stage, with no open checklist item and a second person named" if proposal["approved_by"] is not None else "")))
    say("  worked out again, the card is in the source list and the destination list holds the same %s in the same order: ok" % plural(proposal["destination"]["others"], "other card"))
    say("  the token may write to this board, and its member may move a card: ok")

    result = {"fingerprint": saved["fingerprint"], "confirmed_by": name, "approved_by": proposal["approved_by"], "confirmed_at": stamp(confirmed), "preview_made_at": saved["made_at"],
              "source": proposal["source"], "source_sha": proposal["source_sha"], "board_id": proposal["board_id"], "card": proposal["card"], "member": me,
              "from": proposal["from"], "to": proposal["to"], "position": position, "kind": proposal["kind"], "stages": proposal["stages"], "checklist": proposal["checklist"],
              "status": "sending", "action_id": None, "written_at": None, "read_back": None}
    written_file = os.path.join(args.state, "written", code + ".json")
    if not holds(claim):
        raise Refused("this run's claim on the request has been taken by another run, so it sends nothing")

    def look(lists_too=True):
        """The card, the board's cards and the card's checklists, as Trello has them now; and the board's lists, as one
        short code: any list added, renamed, archived or brought back changes it."""
        card = read_card(conn, card_id)
        cards = read_board_cards(conn, proposal["board_id"])
        look.lists = state_of([row["id"], row["name"], row["closed"]] for row in read_lists(conn, proposal["board_id"])) if lists_too else None
        return card, cards, read_checklists(conn, card_id)

    def others_in(cards, list_id):
        return [found for found in in_list(cards, list_id) if found != card_id]

    base_dest, base_source = others_in(read["cards"], dest_id), others_in(read["cards"], source_id)
    try:
        card, cards, checklist = look()             # the last read before the write
    except Refused as gone:
        raise Refused("just before the write: %s. Nothing was sent" % gone)
    if (card["board_id"], card["list_id"], card["closed"]) != (proposal["board_id"], source_id, False):
        raise Refused("just before the write, THE CARD WAS NOT WHERE THE PREVIEW FOUND IT: it has been moved to another list or board, or archived, since this run began its checks. Nothing was sent")
    if look.lists != proposal["lists"]:
        raise Refused("just before the write, THE BOARD'S LISTS WERE NOT WHAT THE PREVIEW SAW: one has been added, renamed, archived or brought back since this run began its checks. Nothing was sent")
    if others_in(cards, dest_id) != base_dest or checklist != proposal["checklist"] or (reorder and in_list(cards, dest_id) != read["dest_cards"]):
        raise Refused("just before the write, the destination list or the card's checklists were not what the preview saw. Someone has changed them. Nothing was sent")
    known = set(row["id"] for row in read["moves"]) if read["moves"] is not None else None
    say("  read once more, just before the write: the card is still in the source list and not archived, the board's lists are as previewed (none")
    say("    renamed or archived), the destination list holds the same cards in the same order, and the card's checklists are as previewed: ok")
    say("")
    saved["state"] = "writing"
    save_json(preview_file, saved)
    save_json(written_file, result)            # written down BEFORE the request goes
    say("Confirmed at %s. The write below is made by this same run of the command." % stamp(confirmed))
    say("")
    current = {"sent": False}

    def moved(card, cards):
        ordered = in_list(cards, dest_id)
        return card["list_id"] == dest_id and bool(ordered) and ordered[0 if position == "top" else -1] == card_id

    try:
        answered = None
        current["sent"] = True
        try:
            answered, _ = conn.move_card(card_id, dest_id, position)
        except (OSError, TimeoutError) as err:
            say("The write was sent and NO ANSWER came back (%s). It was not sent again. Reading the card to see:" % type(getattr(err, "reason", err)).__name__)
        accepted = answered == 200
        if accepted:
            say("Trello answered 200.")
        card, cards, checklist = look()
        for _ in range(READ_AGAIN):
            if not accepted or moved(card, cards):
                break
            say("Trello accepted the write and the card does not show the move yet. Reading it again in %d seconds. The write is not sent again." % PAUSE_SECONDS)
            pause()
            card, cards, checklist = look()
        def as_it_was(card, cards):
            return card["list_id"] == source_id and in_list(cards, dest_id) == read["dest_cards"] and in_list(cards, source_id) == read["source_cards"]

        unchanged = as_it_was(card, cards)
        if answered in REFUSALS:
            for _ in range(READ_AGAIN):             # one read is not trusted to say that a refused write changed nothing
                if not unchanged:
                    break
                say("Trello answered %d. Reading the card again in %d seconds, to see that nothing was moved. The write is not sent again." % (answered, PAUSE_SECONDS))
                pause()
                card, cards, checklist = look()
                unchanged = as_it_was(card, cards)
        if answered is not None and not accepted:
            current["sent"] = False
            if answered in REFUSALS and unchanged:
                result["status"] = "Trello refused it (%d) and nothing was written" % answered
                raise NotWritten("Trello answered %d to the write, and read back afterwards, %d times over %d seconds, the card is where it was and both lists are as they were, so it was not moved. "
                                 "What Trello said in refusing is not repeated here" % (answered, READ_AGAIN + 1, READ_AGAIN * PAUSE_SECONDS))
            result["status"] = "sent, and Trello answered %d" % answered
            raise NeedsLooking("Trello answered %d to the write. Read back afterwards, the card is in list id %s. IT IS NOT KNOWN whether this run changed anything. Look at the board" % (answered, card["list_id"]))
        if not moved(card, cards):
            current["sent"] = False
            result["status"] = "sent%s, and read back in list id %s, not at the place asked" % (", and Trello accepted it" if accepted else ", and no answer came", card["list_id"])
            raise NeedsLooking("the write was sent%s, and read back afterwards the card is in list id %s%s. %s" % (
                " and Trello accepted it" if accepted else " and no answer came", card["list_id"], "" if card["list_id"] != dest_id else ", the destination, and NOT at the %s" % position,
                "IT IS NOT KNOWN whether the move will still arrive. Preview again in a minute: a card that is in the destination list will be found" if unchanged
                else "Someone else may have moved a card at the same moment. Look at the board"))
        new, action_id, foreign = None, None, 0
        for attempt in range(READ_AGAIN + 1):
            moves = read_moves(conn, card_id)
            new = [row for row in moves if row["id"] not in known] if moves is not None and known is not None else None
            action_id, foreign = own_move(new, me, dest_id) if new is not None else (None, 0)
            if new is None or new or reorder or attempt == READ_AGAIN:
                break
            say("The card's history does not show the move yet. Reading it again in %d seconds." % PAUSE_SECONDS)
            pause()
        if not accepted and action_id is None:
            current["sent"] = False
            result["status"] = "sent, no answer came, and the card is in place; whose move that was is not known"
            raise NeedsLooking("the write was sent and NO ANSWER came. Read back afterwards, the card IS in the destination list at the %s. But %s, so IT IS NOT KNOWN whether this run moved it "
                               "or someone else did at that moment. Look at the board" % (position, "the card's history could not be read" if new is None else "a reorder leaves nothing in the card's history" if reorder
                                                                                           else "the card's history does not show one new move by the token's member into that list"))
        result.update(status="written", action_id=action_id, written_at=stamp(now_utc()))
        save_json(written_file, result)        # kept at once
        current["sent"] = False
        say("WRITTEN to Trello: card id %s is in list id %s.%s" % (card_id, dest_id, "" if accepted else " No answer came to the write; the move was found by reading the card."))
        if new is None:
            say("  The card's history of moves could not be read, so no action id is recorded. The read-back below is the record.")
        elif reorder:
            say("  A reorder within one list is not a move between lists, so Trello's history has no action for it. The read-back below is the record.")
        elif action_id:
            say("  Trello's own record of the move: action id %s, by the token's member, from list id %s to list id %s." % (action_id, new[0]["from"], new[0]["to"]))
        elif not new:
            say("  THE CARD'S HISTORY DOES NOT SHOW THE MOVE, after %d reads. No action id is recorded. The read-back below is the record." % (READ_AGAIN + 1))
        else:
            say("  New moves in the card's history since the preview: %d. Exactly one, by the token's member, into the destination, was wanted, so no action id is recorded." % len(new))
        say("")
        say("Read back from Trello after the write, from the card and from the board's list of all its cards:")
        holding = sorted(set(row["list_id"] for row in cards if row["id"] == card_id))
        ordered = in_list(cards, dest_id)
        place = ordered.index(card_id) + 1 if card_id in ordered else 0
        checks = [("the card is in the destination list, list id %s" % dest_id, card["list_id"] == dest_id),
                  ("it is at the %s: place %d of %d, and place %d was wanted" % (position, place, len(ordered), 1 if position == "top" else len(ordered)), place == (1 if position == "top" else len(ordered)) and place > 0),
                  ("the card id is found once among all the board's cards, archived ones included: found %d, in %s" % (sum(1 for row in cards if row["id"] == card_id), plural(len(holding), "list")),
                   sum(1 for row in cards if row["id"] == card_id) == 1 and holding == [dest_id])]
        if not reorder:
            checks.append(("the source list, list id %s, no longer holds it, and its other cards are as they were" % source_id, card_id not in in_list(cards, source_id) and in_list(cards, source_id) == base_source))
        checks += [("the other cards of the destination list are the ones the preview saw, in the same order", others_in(cards, dest_id) == base_dest),
                   ("the card is not archived, and is on the same board", (card["closed"], card["board_id"]) == (False, proposal["board_id"])),
                   ("the card's checklists are as the preview saw them: %d of %d ticked" % (checklist["ticked"], checklist["items"]), checklist == proposal["checklist"]),
                   ("the board's lists are as the preview saw them: the destination is still open and still has its name", look.lists == proposal["lists"])]
        if new is not None and not reorder:
            checks.append(("the card's history since the preview has no move by anyone else, and none to another list: new moves %d, of which this run's %d" % (len(new), len(new) - foreign), foreign == 0 and len(new) <= 1))
        for what, ok in checks:
            say("  %s: %s" % (what, "yes" if ok else "NO"))
        result["read_back"] = [[what, ok] for what, ok in checks]
        save_json(written_file, result)
        if not all(ok for _, ok in checks):
            raise NeedsLooking("the card was moved, and the board does not read back as asked. See the lines marked NO")
    except (Refused, NeedsLooking, KeyboardInterrupt, Exception) as stopped:
        if current["sent"]:                         # a write was sent and the run stopped before it was read back
            result.update(status="sent, and NOT READ BACK")
        saved["state"] = "stopped part way"
        try:
            save_json(written_file, result)
            save_json(preview_file, saved)
        except OSError:
            pass
        if conn.wrote() and not isinstance(stopped, NotWritten):
            say("")
            finish(args, result)                     # what is and is not known is recorded, whatever stopped the run
            if isinstance(stopped, Refused):
                raise NeedsLooking("a write was sent, and a step after it could not be done: %s" % stopped)
        raise
    saved["state"] = "written"
    save_json(preview_file, saved)
    say("")
    finish(args, result)
    say("")
    requests_line(conn)
    say("")
    say("ALL DONE: the card was moved once, and the board reads back as asked.")
    return 0


def result_lines(result):
    back = result["read_back"]
    return ["Board id: %s, on the sandbox allowlist" % result["board_id"],
            "Card id: %s (short link %s)" % (result["card"]["id"], result["card"]["short"]),
            "Source list id: %s (%s, stage %d of %d)" % (result["from"]["list_id"], json.dumps(result["from"]["stage"]), result["from"]["number"], len(result["stages"])),
            "Destination list id: %s (%s, stage %d of %d)" % (result["to"]["list_id"], json.dumps(result["to"]["stage"]), result["to"]["number"], len(result["stages"])),
            "Position asked: %s. Kind of move: %s" % (result["position"], {"forward": "forward one stage", "back": "back", "reorder": "a reorder within one list"}[result["kind"]]),
            "Request: %s (file sha256 %s)" % (result["source"], result["source_sha"]),
            "Identifier of what was changed: %s. Status: %s" % ("Trello action id %s, the move in the card's own history" % result["action_id"] if result["action_id"] else
                                                               "no action id; the read-back value is the card's list id, %s" % (result["to"]["list_id"] if back else "not read back"), result["status"]),
            "The card's checklists at the move: %d of %d items ticked" % (result["checklist"]["ticked"], result["checklist"]["items"]),
            "Written at: %s" % (result["written_at"] or "not written by this run"),
            "Confirmed by: %s, at %s" % (result["confirmed_by"], result["confirmed_at"]),
            "Approved by, as the request says: %s" % (json.dumps(result["approved_by"]) + ". The tool cannot check that this person exists or agreed" if result["approved_by"] is not None
                                                      else "nobody. The rules ask for a second person only for a move into the last stage"),
            "Preview: fingerprint %s, made %s" % (result["fingerprint"][:12], result["preview_made_at"]),
            "Read back from the board after the write: %s" % ("as asked: in the destination list, at the place asked, found once" if back and all(ok for _, ok in back)
                                                               else ("not read back by this run" if not back else "NOT as asked. See the run's output")),
            "To reverse: by hand. The card's old place in the list was not recorded" if result["kind"] == "reorder" else
            "To reverse: move the card back by a request from %s to %s, %s, or by hand. Its old place in the list is not restored" % (
                json.dumps(result["to"]["stage"]), json.dumps(result["from"]["stage"]), "which the rules allow" if result["kind"] == "forward" else "which the rules allow only one stage at a time")]


def finish(args, result):
    lines = result_lines(result)
    say("RESULT RECORD")
    for line in lines:
        say("  " + line)
    if getattr(args, "result", None):
        PENDING["result"] = (args.result, "\n".join(["# Result record: one Trello card moved between lists", ""] + ["- " + line for line in lines]) + "\n")
        say("")
        say("The result record is to be saved as Markdown where --result said, once this output has been searched for credentials.")


OWN_FILES = {      # how each kind of file this tool saves begins. A file that is there and begins otherwise is not written over
    "log": re.compile(rb"(PREVIEW\. Nothing has been written\.|NOTHING TO MOVE\. Nothing has been written\.|CONFIRMATION for preview [0-9a-f]{12}, given by: |"
                      rb"MOVE CHECK for the write of preview |TEST CLOCK: pretending it is |\nREFUSED: |\nA PERSON NEEDS TO LOOK: )"),
    "result": re.compile(rb"# Result record: one Trello card moved between lists\n"),
}


ENDINGS = {"log": ".txt", "result": ".md"}


def same_file(a, b):
    try:
        if os.path.exists(a) and os.path.exists(b):
            return os.path.samefile(a, b)
    except OSError:
        pass
    return os.path.realpath(a).casefold() == os.path.realpath(b).casefold()


def check_places(args):
    """Before anything is asked of Trello: every place this run was told to save a file is one it may write. A place is
    refused if its name does not end in .txt (a log) or .md (a result record), if it is inside the tool's own folder,
    if its folder is not there, if it is a link, a folder or a file with a second name, if it is inside the state
    folder, if it is the request, the workflow file or the allowlist, if two of them are one file, or if a file is
    already there that does not begin as this tool's own file of that kind begins."""
    places = [(kind, getattr(args, option, None), "--" + option) for kind, option in (("log", "log"), ("result", "result")) if getattr(args, option, None)]
    inputs = [path for path in (getattr(args, "request", None), getattr(args, "allowlist", None), getattr(args, "workflow", None)) if path]
    state = os.path.realpath(args.state) if getattr(args, "state", None) else None
    for number, (kind, path, option) in enumerate(places):
        full = os.path.realpath(path)
        problem = None
        if "\x00" in path:
            raise Refused("%s names a place this tool will not write: it is not a path. Nothing was asked of Trello" % option)
        own = os.path.realpath(os.path.dirname(os.path.abspath(__file__)))
        if not path.endswith(ENDINGS[kind]):
            problem = "its name does not end in %s" % ENDINGS[kind]
        elif full.casefold() == own.casefold() or full.casefold().startswith(own.casefold() + os.sep):
            problem = "it is inside the tool's own folder"
        if problem:
            raise Refused("%s names a place this tool will not write: %s. Nothing was asked of Trello" % (option, problem))
        if not os.path.isdir(os.path.dirname(os.path.abspath(path))):
            problem = "its folder is not there"
        elif os.path.islink(path) or os.path.isdir(path) or (os.path.exists(path) and (not os.path.isfile(path) or os.stat(path).st_nlink > 1)):
            problem = "it is a link, a folder, or a file with a second name"
        elif state and (full.casefold() == state.casefold() or full.casefold().startswith(state.casefold() + os.sep)):
            problem = "it is inside the state folder"
        elif any(same_file(path, other) for other in inputs) or any(same_file(path, other) for _, other, _ in places[:number]):
            problem = "it is the request, the workflow file, the allowlist, or another file this run saves"
        elif os.path.exists(path):
            with open(path, "rb") as f:
                if not OWN_FILES[kind].match(f.read(200)):
                    problem = "a file is already there, and it does not begin as this tool's own file of that kind begins"
        if problem:
            raise Refused("%s names a place this tool will not write: %s. Nothing was asked of Trello" % (option, problem))


def write_whole(path, text):
    handle, tmp = tempfile.mkstemp(prefix=".move-", suffix=".tmp", dir=os.path.dirname(os.path.abspath(path)))      # a new file of this run's own, never one that was waiting there
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        os.replace(tmp, path)           # the file stays as it was made: readable and writable by the person running the tool, and nobody else
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def write_pending():
    """Saves the result record. Called only after the output has been searched for credentials."""
    for which in list(PENDING):
        path, text = PENDING.pop(which)
        write_whole(path, text)


def show(text):
    """Prints, and does not fail if the terminal cannot show a character or has gone away. What was sent to Trello has
    been sent by now; the output must not be lost to a terminal's limits."""
    try:
        print(text)
    except UnicodeEncodeError:
        encoding = getattr(sys.stdout, "encoding", None) or "ascii"
        print(text.encode(encoding, "backslashreplace").decode(encoding, "replace"))
    except (BrokenPipeError, ValueError):
        pass


# ---------------------------------------------------------------- check


def cmd_check(args, conn):
    code = (args.fingerprint or "").strip().lower()
    if len(code) != 12 or any(ch not in "0123456789abcdef" for ch in code):
        raise Refused("a fingerprint is 12 characters, each 0 to 9 or a to f")
    try:
        with open(os.path.join(args.state, "written", code + ".json"), encoding="utf-8") as f:
            result = json.load(f)
        if not good_record(result) or not isinstance(result["status"], str):
            raise ValueError("not a record of a write")
    except FileNotFoundError:
        raise Refused("there is no record of a write for the fingerprint %s" % code)
    except (OSError, ValueError, KeyError, TypeError):
        raise Refused("the record of the write %s cannot be read" % code)
    card_id, dest_id, source_id, position = result["card"]["id"], result["to"]["list_id"], result["from"]["list_id"], result["position"]
    say("MOVE CHECK for the write of preview %s. Nothing is written by this command." % code)
    say("")
    say("Card:         card id %s (short link %s), on board id %s." % (card_id, result["card"]["short"], result["board_id"]))
    say("The record says: %s. Asked: from list id %s to list id %s, at the %s." % (shown_status(result["status"]), source_id, dest_id, position))
    card = read_card(conn, card_id)
    cards = read_board_cards(conn, result["board_id"])
    there = [row for row in read_lists(conn, result["board_id"]) if row["id"] == dest_id]
    ordered = in_list(cards, dest_id)
    place = ordered.index(card_id) + 1 if card_id in ordered else 0
    holding = sorted(set(row["list_id"] for row in cards if row["id"] == card_id))
    say("")
    say("Read from Trello now, from the card, the board's lists and the board's list of all its cards:")
    checks = [("the card is in the destination list, list id %s%s" % (dest_id, "" if card["list_id"] == dest_id else ": it is in list id %s" % card["list_id"]), card["list_id"] == dest_id),
              ("it is at the %s: place %d of %d" % (position, place, len(ordered)), place > 0 and place == (1 if position == "top" else len(ordered))),
              ("the card id is found once among all the board's cards, archived ones included: found %d, in %s" % (sum(1 for row in cards if row["id"] == card_id), plural(len(holding), "list")),
               sum(1 for row in cards if row["id"] == card_id) == 1 and holding == [dest_id]),
              ("the card is not archived", card["closed"] is False),
              ("the destination list is open, and is still named %s" % json.dumps(result["to"]["stage"]), len(there) == 1 and not there[0]["closed"] and there[0]["name"] == result["to"]["stage"])]
    if result["kind"] != "reorder":
        checks.insert(3, ("the source list, list id %s, does not hold it" % source_id, card_id not in in_list(cards, source_id)))
    good = True
    for what, ok in checks:
        say("  %s: %s" % (what, "yes" if ok else "NO"))
        good = good and ok
    say("")
    requests_line(conn)
    say("")
    if good and result["status"] != "written":
        say("FOUND, AND THE RECORD DOES NOT SAY IT WAS WRITTEN: the card is in the destination list at the place asked, and this tool's record of the write says: %s." % shown_status(result["status"]))
        say("A write that got no answer may have arrived, or a person may have moved the card. A person needs to look.")
        return 2
    say("FOUND: the card is in the destination list, at the place asked, and nowhere else." if good else "NOT AS ASKED: see above. The card, or the cards around it, may have been moved since.")
    return 0 if good else 1


def shown_status(status):
    return clean_line(status, 120)


# ---------------------------------------------------------------- running


def whole_number(text):
    if not text.isascii() or not text.isdigit() or len(text) > 6:
        raise argparse.ArgumentTypeError("must be a whole number, 0 or more")
    return int(text)


def refused(refusal):
    say("")
    say("REFUSED: %s." % refusal)
    for line in getattr(refusal, "theirs", ()):
        say(line, NOT_SAVED % len(line))
    say("Nothing has been written.")
    return 1


def run(args, conn):
    """One command, start to finish. Returns the exit code; what it said is in LINES."""
    try:
        try:
            return {"preview": cmd_preview, "confirm": cmd_confirm, "check": cmd_check}[args.command](args, conn)
        except NotWritten as refusal:
            say("")
            say("REFUSED: %s." % refusal)
            return 1
        except Refused as refusal:
            if conn.wrote():
                raise NeedsLooking("a write was sent, and a step after it could not be done: %s" % refusal)
            PENDING.clear()
            return refused(refusal)
        except NeedsLooking:
            raise
        except KeyboardInterrupt:
            if conn.wrote():
                raise NeedsLooking("a write was sent, and the run was then interrupted. The card may have been moved")
            PENDING.clear()
            return refused("the run was interrupted before anything was sent")
        except Exception as failure:  # nothing may hide what was already sent
            if conn.wrote():
                raise NeedsLooking("a write was sent, and the program then failed (%s). The card may have been moved" % type(failure).__name__)
            PENDING.clear()
            return refused("the program failed before anything was sent (%s)" % type(failure).__name__)
    except NeedsLooking as problem:
        say("")
        say("A PERSON NEEDS TO LOOK: %s." % problem)
        if args.command == "confirm":
            say("Do not confirm again with this fingerprint. Preview again: it reads the board and finds where the card is.")
        return 2


def person_present(stream):
    """True if the run was started from a terminal. It keeps out a program that has none. It does not prove who typed."""
    try:
        return bool(stream.isatty())
    except (AttributeError, ValueError):
        return False


def main(argv=None):
    parser = argparse.ArgumentParser(description="Preview the move of one card between lists, against a written order of stages, confirm, and read the board back.")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("preview", "confirm", "check"):
        sub = commands.add_parser(command)
        sub.add_argument("--source", choices=("live", "fake"), required=True)
        sub.add_argument("--state", required=True, help="the folder where previews and write records are kept")
        sub.add_argument("--log", help="also save the output here, with other people's text left out")
        if command in ("preview", "confirm"):
            sub.add_argument("--request", required=True, help="the request file")
            sub.add_argument("--workflow", required=True, help="the order of the stages, written by a person")
            sub.add_argument("--allowlist", required=True, help="the sandbox allowlist")
        if command in ("confirm", "check"):
            sub.add_argument("--fingerprint")
        if command == "confirm":
            sub.add_argument("--confirmed-by")
            sub.add_argument("--result", help="save the result record here, as Markdown")
            sub.add_argument("--pretend-minutes-later", type=whole_number, default=0, metavar="N", help="tests only")
    args = parser.parse_args(argv)
    del LINES[:]
    PENDING.clear()
    writes = args.command == "confirm"       # the one command that is given a way to write, whatever the source
    secrets, conn, fake, fake_path = [], None, None, os.path.join(args.state, "fake-trello.json")
    try:
        try:
            check_places(args)
        except (OSError, ValueError):
            raise Refused("a place given for a file cannot be used: it names a file that cannot be read, or is not a path. Nothing was asked of Trello")
        if args.source == "fake":
            import fake_trello
            fake = fake_trello.FakeTrello.open(fake_path)
            conn = Connection(fake.get, fake.put if writes else None, fake_trello.TOKEN_PATH)
        else:
            if writes and not person_present(sys.stdin):
                raise Refused("a real write is confirmed by a person at a terminal, and this run was not started from one")
            conn, secrets = make_live(writes)
        code = run(args, conn)
    except Refused as refusal:
        PENDING.clear()
        if "names a place this tool will not write" in str(refusal) or "a place given for a file cannot be used" in str(refusal):
            args.log = None                 # the refusal is not saved where the run was refused for
        code = refused(refusal)
    if fake is not None:
        fake.save(fake_path)
    text = "\n".join(shown for shown, _ in LINES)
    kept = "\n".join(saved for _, saved in LINES)
    if any(secret and secret in text + "".join(pending[1] for pending in PENDING.values()) for secret in secrets):
        wrote = bool(conn) and conn.wrote()
        show("STOPPED: a credential was found in the output, so the output was not shown or saved.%s"
             % (" A WRITE WAS SENT TO TRELLO in this run. Preview again before doing anything else: it reads the board." if wrote else ""))
        return 2 if wrote else 1
    notes = []
    try:
        write_pending()
    except (OSError, ValueError):
        notes.append("\nA FILE COULD NOT BE SAVED where --result said. What the output above says stands.")
    if secrets:
        notes.append("\nThe output above was searched for the API key and the token: neither found.")
    if args.log:                # saved BEFORE it is shown, so that a terminal that fails does not lose it
        try:
            write_whole(args.log, "\n".join([kept] + notes) + "\n")
        except (OSError, ValueError):
            notes.append("\nTHE OUTPUT ABOVE COULD NOT BE SAVED where --log said. What it says stands.")
    show("\n".join([text] + notes))
    return code


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.exit(main())
