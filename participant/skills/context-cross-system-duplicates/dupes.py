#!/usr/bin/env python3
"""Finds items in DIFFERENT systems that probably describe the same work, and says why. It proposes. It never merges.

    dupes.py report --records RECORDS.md --rules RULES.json --out REPORT.md
    dupes.py rules  --rules RULES.json --out SCORING.md
    dupes.py tune   --records RECORDS.md --rules RULES.json --answers ANSWERS.json [--out TUNING.md]

IT READS THE RECORDS AND WRITES ONE FILE. It has no code that changes, merges or deletes a record, in a file or in
any system. It opens the records file for reading only, and refuses to write over it. It contacts nothing and reads
no clock, so the same records and rules give the same report, byte for byte.

THE RECORDS FILE is Markdown. Each record is one block of JSON in a ```json fence:

    {"id": "tracker:TK-301", "system": "tracker", "title": "...", "description": "...", "component": "checkout",
     "reporter": "user-07", "created": "2026-10-02", "links": ["incident:INC-2207"]}

  `id` is the system's name, a colon and the system's own identifier. Any field but id, system and title may be missing.
  A `status` field is accepted and not used.

WHAT IS COMPARED. Every pair of records from two DIFFERENT systems. Two records of one system are never compared.

THE SIX SIGNALS. Each matches, counts against, or does neither. A match adds the points the rules file gives.
Three of them can count against, and then take points off: descriptions that share almost no word, two different
components, and dates of creation far apart. Different reporters, links or titles take nothing off.

    link          the two records cite a same link, or one cites the other's id                    (substance)
    description   the two descriptions share enough of their distinctive words                     (substance)
    component     both name the same component
    reporter      both name the same reporter
    dates         the two were created within so many days of each other
    title         the two titles share enough of their distinctive words

  "Distinctive words" are the words of 3 or more letters or digits, in lower case, less a fixed list of common words.
  The share is: words in both, divided by the words of the SHORTER of the two. A description has two levels, strong
  and some. The rules file gives every number.

THE CONFIDENCE is the points of the signals that matched, less the points of those that count against, out of 100.
A sum under 0 counts as 0. The report writes the sum out.

THE THREE ANSWERS for a pair
    likely duplicate   confidence at or over the first threshold, the two conditions below hold, and the
                       descriptions matched (a pair carried by a link alone is never "likely")
    worth a look       confidence at or over the second threshold, and the two conditions hold
    rejected           anything else, with the reason

  The two conditions, which no number of points can buy off:
    1. at least two signals OTHER THAN THE TITLE matched. A title never carries a pair.
    2. at least one of them is a SUBSTANCE signal: a link or the description. Component, reporter and dates say
       where, who and when. Only the links and the description say what.

GROUPS. Three or more records are shown as one group when EVERY pair among them was proposed. One weak pair never
chains two groups together.

EVERY ANSWER IS A PROPOSAL TO A PERSON. Nothing is linked, merged, closed or changed, here or anywhere.

THE CHECK BEFORE WRITING is the tool's own count of pairs and its own sums added a second time. It catches a pair
left out or a sum that is not its parts. It does not catch a wrong rule: the tests are what do that.

Exit codes: 0 the file was written (or, for tune without --out, printed). 1 refused, and nothing was written.
"""
import argparse
import datetime
import hashlib
import itertools
import json
import os
import re
import sys
import unicodedata

RULES_FORMAT = "duplicate-rules/1"
ANSWERS_FORMAT = "duplicate-answers/1"
SIGNALS = ("link", "description", "component", "reporter", "dates", "title")
SUBSTANCE = ("link", "description")
RECORD_ID = re.compile(r"([a-z][a-z0-9-]{1,19}):([A-Za-z0-9][A-Za-z0-9._#-]{0,39})")
PLAIN = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._:/#@-]{0,79}")
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
SAFE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}")
MAX_RECORDS = 300
MAX_TEXT = 2000
MAX_GROUPS = 20
# Words too common to tell two pieces of work apart. Fixed, and listed in the scoring rules.
COMMON = frozenset("""the and for with that this from are was were has have had not but when then than they them their there here
into onto out off over under about after before again also any all can cannot could should would will does did doing done
get gets got its our you your who what which while where why how one two some more most very just only still too yet
see seen per via each both either neither use used using user users issue issues bug bugs problem problems error errors
please need needs needed want wants make makes made happen happens happened report reported""".split())
OWN_HEAD = {"report": "# Likely duplicates across systems", "rules": "# Scoring rules for likely duplicates", "tune": "# Tuning the thresholds"}


class Refused(Exception):
    """Nothing was written. The message is the reason."""


def a_count(value, least=0, most=10 ** 6):
    return isinstance(value, int) and not isinstance(value, bool) and least <= value <= most


def a_share(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 < value <= 1


def no_repeats(pairs):
    found = {}
    for key, value in pairs:
        if key in found:
            raise ValueError("a name is there twice")
        found[key] = value
    return found


def read_text(path):
    with open(path, encoding="utf-8") as f:          # for reading only
        return f.read()


def sha_of(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def in_code(text):
    """Somebody else's words, made safe to show: one line, in a code span, with nothing that could end the span."""
    text = "".join(ch if ch.isprintable() else " " for ch in unicodedata.normalize("NFC", text))
    text = re.sub(r"\s+", " ", text).strip().replace("`", "'").replace("|", "/")
    return "`%s`" % (text[:120] + ("…" if len(text) > 120 else "")) if text else "(empty)"


def words_of(text):
    return frozenset(w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) >= 3 and w not in COMMON)


def link_key(text):
    """A link in one common form: lower case, no scheme, no trailing slash. A part after a # is kept: it can be an issue's number."""
    return re.sub(r"^https?://", "", text.strip().lower()).rstrip("/")


# ---------------------------------------------------------------- the inputs


def load_rules(path):
    try:
        data = json.loads(read_text(path), object_pairs_hook=no_repeats)
        points = data["points"]
        ok = (isinstance(data, dict) and data["format"] == RULES_FORMAT and set(data) == {"format", "points", "against", "description_strong_at", "description_some_at", "description_differs_under",
                                                                                         "description_least_words", "title_at", "dates_within_days", "dates_far_over_days", "likely_at", "look_at"}
              and isinstance(data["against"], dict) and set(data["against"]) == {"description", "component", "dates"} and all(a_count(n, 0, 100) for n in data["against"].values())
              and a_share(data["description_differs_under"]) and data["description_differs_under"] <= data["description_some_at"]
              and a_count(data["dates_far_over_days"], 0, 36500) and data["dates_far_over_days"] >= data["dates_within_days"]
              and isinstance(points, dict) and set(points) == {"link", "description_strong", "description_some", "component", "reporter", "dates", "title"}
              and all(a_count(n, 1, 100) for n in points.values()) and points["description_some"] < points["description_strong"]
              and a_share(data["description_strong_at"]) and a_share(data["description_some_at"]) and data["description_some_at"] < data["description_strong_at"] and a_share(data["title_at"])
              and a_count(data["description_least_words"], 1, 50) and a_count(data["dates_within_days"], 0, 3650) and a_count(data["likely_at"], 1, 100) and a_count(data["look_at"], 1, 100)
              and data["look_at"] < data["likely_at"])
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        ok = False
    if not ok:
        raise Refused("the rules file cannot be read as rules of format %s" % RULES_FORMAT)
    if sum(points[k] for k in ("link", "description_strong", "component", "reporter", "dates", "title")) != 100:
        raise Refused("the points of the six signals (with the description at its strong level) must sum to 100, so that a confidence is out of 100")
    return data


def load_records(path):
    """The records, in the file's order. The file is read and never written."""
    try:
        text = read_text(path)
    except (OSError, ValueError):
        raise Refused("the records file cannot be read")
    blocks = re.findall(r"(?ms)^```json\n(.*?)\n```$", text)
    openers = sum(1 for line in text.split("\n") if re.match(r"\s*(?:`{3,}|~{3,})\s*json", line, re.I))
    if openers != len(blocks):
        raise Refused("the records file has %d lines that open a ```json block, and %d blocks could be read. A block must begin with a line that is exactly ```json and end with a line that is exactly ```. "
                      "No record is passed over in silence, so nothing is reported" % (openers, len(blocks)))
    if not blocks:
        raise Refused("the records file holds no record: a record is a block of JSON in a ```json fence")
    if len(blocks) > MAX_RECORDS:
        raise Refused("the records file holds %d records, and this program compares at most %d" % (len(blocks), MAX_RECORDS))
    records, seen = [], set()
    for place, block in enumerate(blocks, 1):
        try:
            raw = json.loads(block, object_pairs_hook=no_repeats)
            ok = isinstance(raw, dict)
        except (ValueError, RecursionError):
            ok = False
        if not ok:
            raise Refused("record %d of the records file is not one JSON object" % place)
        rid = raw.get("id")
        named = RECORD_ID.fullmatch(rid) if isinstance(rid, str) else None
        if not named or raw.get("system") != named.group(1):
            raise Refused("record %d has no id this program can write down, or its id does not begin with its system: an id is the system's name, a colon, and the system's own identifier" % place)
        if rid.casefold() in seen:
            raise Refused("the id %s is in the records file twice. Two records under one id cannot be told apart, so nothing is reported" % rid)
        seen.add(rid.casefold())
        if not isinstance(raw.get("title"), str) or not raw["title"].strip() or len(raw["title"]) > MAX_TEXT:
            raise Refused("record %s has no title, or one that is too long" % rid)
        unknown = set(raw) - {"id", "system", "title", "description", "component", "reporter", "created", "links", "status"}
        if unknown:
            raise Refused("record %s has a field this program does not know (%d of them). It is not guessed at" % (rid, len(unknown)))
        made = {"id": rid, "system": named.group(1), "title": raw["title"], "notes": []}
        description = raw.get("description")
        made["description"] = description if isinstance(description, str) and len(description) <= MAX_TEXT else ""
        if description is not None and not isinstance(description, str) or len(made["description"]) != len(description or ""):
            made["notes"].append("its description is not text, or is too long, and was not used")
        for field in ("component", "reporter"):
            value = raw.get(field)
            made[field] = value.strip().lower() if isinstance(value, str) and PLAIN.fullmatch(value.strip()) else None
            if value is not None and made[field] is None:
                made["notes"].append("its %s cannot be written down plainly, and was not used" % field)
        made["created"] = None
        if isinstance(raw.get("created"), str) and DATE.fullmatch(raw["created"]):
            try:
                made["created"] = datetime.date.fromisoformat(raw["created"])
            except ValueError:
                pass
        if raw.get("created") is not None and made["created"] is None:
            made["notes"].append("its date of creation cannot be read as a date like 2026-10-02, and was not used")
        links = raw.get("links") if isinstance(raw.get("links"), list) else []
        made["links"] = sorted(set(link_key(row) for row in links if isinstance(row, str) and PLAIN.fullmatch(row.strip()) and len(link_key(row)) >= 3))
        if raw.get("links") is not None and (not isinstance(raw["links"], list) or len(made["links"]) != len(set(link_key(r) for r in raw["links"] if isinstance(r, str)))
                                             or any(not isinstance(r, str) for r in raw["links"])):
            made["notes"].append("one or more of its links cannot be written down plainly, and was not used")
        records.append(made)
    if len(set(r["system"] for r in records)) < 2:
        raise Refused("the records are all from one system. This program compares records of different systems only")
    return records


# ---------------------------------------------------------------- one pair


def share(a, b):
    """(words in both, words of the shorter, the share) for two sets of words."""
    both, shorter = a & b, min(len(a), len(b))
    return sorted(both), shorter, (len(both) / shorter if shorter else 0.0)


def cut(part, whole):
    """A share written with two decimals, cut and not rounded up: 25 of 42 is 0.59, so it is never shown as reaching a level it did not reach."""
    return "%d.%02d" % divmod(part * 100 // whole, 100)


def compare(a, b, rules):
    """Everything about one pair: each signal, whether it matched, its points and the words that say why."""
    points, off, found = rules["points"], rules["against"], []

    def signal(name, matched, got, why, against=0):
        against = 0 if matched else against
        found.append({"name": name, "matched": matched, "against": against > 0, "points": got if matched else -against, "why": why})

    cited = sorted(set(a["links"]) & set(b["links"]))
    direct = [x["id"] for x, y in ((a, b), (b, a)) if x["id"].lower() in y["links"]]
    if cited or direct:
        why = "; ".join((["both cite %s" % ", ".join(in_code(c) for c in cited)] if cited else []) + (["%s is cited by the other" % ", ".join("`%s`" % d for d in direct)] if direct else []))
        signal("link", True, points["link"], why)
    else:
        signal("link", False, 0, "no link in common" if a["links"] and b["links"] else "one or both cite no link")

    both, shorter, part = share(words_of(a["description"]), words_of(b["description"]))
    if shorter < rules["description_least_words"]:
        signal("description", False, 0, "one or both descriptions have fewer than %d distinctive words, too few to compare" % rules["description_least_words"])
    else:
        level = "strong" if part >= rules["description_strong_at"] else "some" if part >= rules["description_some_at"] else None
        why = "%d shared word%s of %d in the shorter: %s%s" % (len(both), "" if len(both) == 1 else "s", shorter, cut(len(both), shorter), " (%s)" % ", ".join(both) if both else "")
        differs = level is None and part < rules["description_differs_under"]
        signal("description", level is not None, points["description_%s" % level] if level else 0, why + (", the %s level" % level if level else ", almost nothing shared" if differs else ""),
               off["description"] if differs else 0)

    for field in ("component", "reporter"):
        if a[field] is None or b[field] is None:
            signal(field, False, 0, "one or both name no %s" % field)
        else:
            signal(field, a[field] == b[field], points[field], "both `%s`" % a[field] if a[field] == b[field] else "`%s` and `%s`" % (a[field], b[field]),
                   off["component"] if field == "component" else 0)

    if a["created"] is None or b["created"] is None:
        signal("dates", False, 0, "one or both have no date of creation")
    else:
        apart = abs((a["created"] - b["created"]).days)
        signal("dates", apart <= rules["dates_within_days"], points["dates"], "created %d day%s apart" % (apart, "" if apart == 1 else "s"),
               off["dates"] if apart > rules["dates_far_over_days"] else 0)

    both, shorter, part = share(words_of(a["title"]), words_of(b["title"]))
    signal("title", shorter > 0 and part >= rules["title_at"], points["title"],
           "%d shared word%s of %d in the shorter: %s" % (len(both), "" if len(both) == 1 else "s", shorter, cut(len(both), shorter)) if shorter else "one or both titles have no distinctive word")

    matched = [s for s in found if s["matched"]]
    raw = sum(s["points"] for s in found)
    confidence = max(0, raw)
    capped = not any(s["name"] == "description" and s["matched"] for s in found)
    others = [s["name"] for s in matched if s["name"] != "title"]
    substance = [name for name in others if name in SUBSTANCE]
    if len(others) < 2:
        answer, reason = "rejected", ("only the title matched" if matched and not others else "nothing matched" if not matched else "only one signal besides the title matched (%s), and two are needed" % others[0])
    elif not substance:
        answer, reason = "rejected", "no substance signal matched: neither a link nor the description. %s say where, who and when, not what" % (", ".join(others[:-1]) + " and " + others[-1]).capitalize()
    elif confidence >= rules["likely_at"] and not capped:
        answer, reason = "likely duplicate", None
    elif confidence >= rules["look_at"]:
        answer, reason = "worth a look", None
    else:
        answer, reason = "rejected", "confidence %d is under %d" % (confidence, rules["look_at"])
    held = answer == "worth a look" and capped and confidence >= rules["likely_at"]
    return {"a": a, "b": b, "signals": found, "confidence": confidence, "raw": raw, "answer": answer, "reason": reason, "held": held}


def all_pairs(records, rules):
    return [compare(a, b, rules) for a, b in itertools.combinations(records, 2) if a["system"] != b["system"]]


def groups_of(pairs):
    """Sets of three or more records in which EVERY pair was proposed. Only the largest such sets: a set inside another is left out."""
    near = {}
    for p in pairs:
        if p["answer"] != "rejected":
            near.setdefault(p["a"]["id"], set()).add(p["b"]["id"])
            near.setdefault(p["b"]["id"], set()).add(p["a"]["id"])
    found = []

    def grow(have, may, done):                     # Bron and Kerbosch's way of listing the largest sets, with a pivot
        if len(found) > MAX_GROUPS:
            return
        if not may and not done:
            if len(have) >= 3:
                found.append(tuple(sorted(have)))
            return
        pivot = max(sorted(may | done), key=lambda i: len(near[i] & may))
        for one in sorted(may - near[pivot]):
            grow(have | {one}, may & near[one], done & near[one])
            may = may - {one}
            done = done | {one}
    grow(set(), set(near), set())
    return sorted(found, key=lambda combo: (-len(combo), combo))


def check(records, pairs, rules):
    """Before anything is written: every pair of different systems is answered once, and each confidence is the sum of its listed points."""
    wrong = []
    expected = sum(1 for a, b in itertools.combinations(records, 2) if a["system"] != b["system"])
    if len(pairs) != expected or len({frozenset((p["a"]["id"], p["b"]["id"])) for p in pairs}) != expected:
        wrong.append("the pairs answered are not the pairs of different systems, each once")
    for p in pairs:
        if p["raw"] != sum(s["points"] for s in p["signals"]) or p["confidence"] != max(0, sum(s["points"] for s in p["signals"])) or not 0 <= p["confidence"] <= 100 or [s["name"] for s in p["signals"]] != list(SIGNALS):
            wrong.append("a confidence is not the sum of its six signals' points")
        if any(s["matched"] and s["against"] or (s["points"] > 0) != s["matched"] or (s["points"] < 0) != s["against"] for s in p["signals"]):
            wrong.append("a signal's points do not agree with whether it matched or counts against")
        if p["a"]["system"] == p["b"]["system"] or p["answer"] not in ("likely duplicate", "worth a look", "rejected") or (p["answer"] == "rejected") != bool(p["reason"]):
            wrong.append("a pair is of one system, has no answer, or is rejected with no reason")
    return sorted(set(wrong))


# ---------------------------------------------------------------- writing


def sum_words(p):
    got = [s["points"] for s in p["signals"] if s["points"]]
    if not got:
        return "0"
    if len(got) == 1 and got[0] > 0:
        return str(got[0])
    text = str(got[0]) + "".join(" %s %d" % ("+" if n > 0 else "-", abs(n)) for n in got[1:])
    return "%s = %d%s" % (text, sum(got), ", counted as 0" if sum(got) < 0 else "")


def same_title(p):
    """The two titles are the same as written, but for capitals and spacing."""
    return " ".join(p["a"]["title"].split()).casefold() == " ".join(p["b"]["title"].split()).casefold()


def write_report(records, pairs, groups, rules, records_name, records_sha, rules_sha):
    out = []
    w = out.append
    systems = sorted(set(r["system"] for r in records))
    likely = [p for p in pairs if p["answer"] == "likely duplicate"]
    look = [p for p in pairs if p["answer"] == "worth a look"]
    rejected = [p for p in pairs if p["answer"] == "rejected"]
    order = lambda p: (-p["raw"], p["a"]["id"], p["b"]["id"])          # noqa: E731
    w("# Likely duplicates across systems")
    w("")
    w("**Written by a tool. Do not edit this file.** Every answer here is a proposal for a person to decide. Nothing was linked, merged, closed or changed.")
    w("Records: `%s` (%d records from %d systems: %s; sha256 `%s`). Rules: sha256 `%s`." % (records_name, len(records), len(systems), ", ".join(systems), records_sha[:16], rules_sha[:16]))
    w("")
    w("## 1. The count")
    w("")
    w("- Pairs compared: **%d**. That is every pair of records from two different systems. Two records of one system are not compared." % len(pairs))
    w("- Likely duplicate: **%d**. Worth a look: **%d**. Rejected: **%d**. %d + %d + %d = %d." % (len(likely), len(look), len(rejected), len(likely), len(look), len(rejected), len(pairs)))
    w("- A pair is proposed at confidence %d or more (\"worth a look\") and called likely at %d or more, and only if at least two signals other than the title matched, one of them a link or the description."
      % (rules["look_at"], rules["likely_at"]))
    w("- A pair is called likely only if its descriptions matched. Without that it is held at \"worth a look\", whatever its sum.")
    w("- Points off: descriptions that share almost no word %d, two different components %d, dates far apart %d." % (rules["against"]["description"], rules["against"]["component"], rules["against"]["dates"]))
    w("- The points: %s. A confidence is the points of the signals that matched, less the points off, out of 100."
      % ", ".join("%s %s" % (n, "%d (strong) or %d (some)" % (rules["points"]["description_strong"], rules["points"]["description_some"]) if n == "description" else rules["points"][n]) for n in SIGNALS))
    w("")
    w("## 2. Groups: the same work in three or more records")
    w("")
    if groups:
        w("A group is shown only when every pair inside it was proposed. A group is still a proposal.")
        if len(groups) > MAX_GROUPS:
            w("**There are more than %d groups. Only %d are listed, and they are not chosen as the largest.** That happens when one piece of work is many times in one system. Go by the pairs below."
              % (MAX_GROUPS, MAX_GROUPS))
        w("")
        for number, combo in enumerate(groups[:MAX_GROUPS], 1):
            inside = [p for p in pairs if {p["a"]["id"], p["b"]["id"]} <= set(combo)]
            w("- **Group %d**: %s. Its pairs: %s." % (number, ", ".join("`%s`" % i for i in combo), "; ".join("`%s` and `%s` %d (%s)" % (p["a"]["id"], p["b"]["id"], p["confidence"], p["answer"]) for p in sorted(inside, key=order))))
    else:
        w("None.")
    for number, (title, rows, advice) in enumerate((
            ("Likely duplicates", likely, "Compare the two. If they are the same work, link them and agree which one carries it. This tool has linked nothing."),
            ("Worth a look", look, "Probably related, and possibly the same work. Read both before deciding. This tool has linked nothing.")), 3):
        w("")
        w("## %d. %s: %d" % (number, title, len(rows)))
        for p in sorted(rows, key=order):
            w("")
            w("### `%s` and `%s`: %s, confidence %d" % (p["a"]["id"], p["b"]["id"], p["answer"], p["confidence"]))
            w("")
            w("- Titles: %s and %s" % (in_code(p["a"]["title"]), in_code(p["b"]["title"])))
            w("- Signals that matched:")
            for s in p["signals"]:
                if s["matched"]:
                    w("  - %s (+%d): %s" % (s["name"], s["points"], s["why"]))
            against = [s for s in p["signals"] if s["against"]]
            w("- Signals that count against: %s" % ("; ".join("%s (%d): %s" % (s["name"], s["points"], s["why"]) for s in against) if against else "none"))
            missed = [s for s in p["signals"] if not s["matched"] and not s["against"]]
            w("- Signals that did neither: %s" % ("; ".join("%s (%s)" % (s["name"], s["why"]) for s in missed) if missed else "none"))
            w("- Confidence: %s of 100" % sum_words(p))
            if p["held"]:
                w("- Held at \"worth a look\": the sum reaches %d, but the two descriptions did not match, and a pair is called likely only when they do." % rules["likely_at"])
            w("- Recommendation: %s" % advice)
            for r in (p["a"], p["b"]):
                for note in r["notes"]:
                    w("- Note on `%s`: %s." % (r["id"], note))
        if not rows:
            w("")
            w("None.")
    w("")
    w("## 5. Rejected: %d" % len(rejected))
    w("")
    w("Every pair that was compared and not proposed, with its sum and the reason. Highest sum first, before a sum under 0 is counted as 0. A pair with the same title is marked.")
    w("The rows name the signals and give the sum. The counts behind a signal (shared words, days apart) are given only for proposed pairs: for a rejected pair they have to be worked out from the records.")
    w("")
    w("| Pair | Matched | Against | Sum | Why it was rejected |")
    w("|---|---|---|---|---|")
    for p in sorted(rejected, key=order):
        got = [s["name"] for s in p["signals"] if s["matched"]]
        w("| `%s` and `%s` | %s | %s | %s | %s%s |" % (p["a"]["id"], p["b"]["id"], ", ".join(got) or "nothing", ", ".join(s["name"] for s in p["signals"] if s["against"]) or "nothing", sum_words(p), p["reason"].replace("|", "/"),
                                                 "" if not same_title(p) else ". **Same title, and the descriptions match: a person may want to look**" if "description" in got
                                                 else ". **Same title, different substance**" if any(s["name"] == "description" and s["against"] for s in p["signals"])
                                                 else ". **Same title**"))
    w("")
    w("## 6. Fields that were not used")
    w("")
    noted = [(r["id"], note) for r in records for note in r["notes"]]
    if noted:
        w("A field that cannot be used is left out of every comparison of its record. It then neither adds points nor takes any off.")
        w("")
        for rid, note in noted:
            w("- `%s`: %s." % (rid, note))
    else:
        w("None. Every field of every record could be used.")
    w("")
    w("## 7. What this report cannot tell")
    w("")
    w("- Whether two records ARE the same work. A confidence is a sum of points a person chose. It is not a probability.")
    w("- Duplicates inside one system. Only records of different systems are compared.")
    w("- Two records of the same work that share no link and are described in different words. Words are compared as written: \"fails\" and \"failing\" are different words.")
    w("- Two records that copy the same form or template. Its words count as shared words, and can make different work look alike.")
    w("- The same component under two names in two systems. The names are compared as written, and different names take points off.")
    w("- A group never holds two records of one system, because those are not compared.")
    w("- Whether a shared link means the same work, or two pieces of work about one event. Such a pair is proposed, and a person may well say no.")
    w("- Whether a reporter or a component named the same in two systems is the same person or the same part. The names are compared as written.")
    return "\n".join(out) + "\n"


def write_rules(rules, rules_sha):
    p = rules["points"]
    out = ["# Scoring rules for likely duplicates", "",
           "**Written by a tool from the rules file (sha256 `%s`). Do not edit this file: change the rules file and write it again.**" % rules_sha[:16], "",
           "Every pair of records from two DIFFERENT systems is compared. Each of six signals matches, counts against, or does neither. A match adds its points. Three signals can take points off.", "",
           "## The signals and their weights", "",
           "| Signal | Points | It matches when | Kind |", "|---|---|---|---|",
           "| link | %d | the two records cite a same link, or one cites the other's id exactly as that record gives it. Links are compared and shown in lower case, without `http://` or `https://` or a last `/`. A part after a `#` is kept: it can be an issue's number | substance |" % p["link"],
           "| description | %d or %d | the share of distinctive words is %.2f or more (strong, %d points), or %.2f or more (some, %d points). Not compared if either has fewer than %d distinctive words | substance |"
           % (p["description_strong"], p["description_some"], rules["description_strong_at"], p["description_strong"], rules["description_some_at"], p["description_some"], rules["description_least_words"]),
           "| component | %d | both name a component, and it is the same, compared in lower case | where |" % p["component"],
           "| reporter | %d | both name a reporter, and it is the same, compared in lower case | who |" % p["reporter"],
           "| dates | %d | both have a date of creation, and they are %d days apart or fewer | when |" % (p["dates"], rules["dates_within_days"]),
           "| title | %d | the share of distinctive words in the two titles is %.2f or more | name |" % (p["title"], rules["title_at"]), "",
           "The most a pair can get is %d + %d + %d + %d + %d + %d = 100." % (p["link"], p["description_strong"], p["component"], p["reporter"], p["dates"], p["title"]), "",
           "## What counts against a pair", "",
           "| Signal | Points off | It counts against when |", "|---|---|---|",
           "| description | %d | both have %d distinctive words or more, and the share is under %.2f |" % (rules["against"]["description"], rules["description_least_words"], rules["description_differs_under"]),
           "| component | %d | both name a component, and the two are different |" % rules["against"]["component"],
           "| dates | %d | both have a date of creation, and they are more than %d days apart |" % (rules["against"]["dates"], rules["dates_far_over_days"]), "",
           "Different reporters take nothing off: two people often report the same thing. Different links and different titles take nothing off.",
           "A signal that one of the two records does not have (no component, no date) neither adds nor takes off.", "",
           "## Distinctive words, and the share", "",
           "Take the text in lower case. Its words are the runs of the letters a to z and the digits: anything else, a hyphen included, ends a word. Text in another alphabet has no words here and is not compared.",
           "Keep the words of 3 characters or more that are not on the list of common words below. Each word counts once. Words are compared as written: \"charge\" and \"charged\" are two words.",
           "The share of two texts is: the number of words in both, divided by the number of words of the SHORTER text.", "",
           "Example: one description has 8 distinctive words, the other 12, and 5 are in both. The share is 5 / 8 = 0.625, written 0.62: a share is written cut to two decimals, never rounded up.",
           "The share is compared with a level exactly, not as written. A title needs no least number of words: two one-word titles that are the same share 1.00.", "",
           "The common words left out: %s." % ", ".join(sorted(COMMON)), "",
           "## How the confidence is computed", "",
           "Add the points of the signals that matched. Take off the points of the signals that count against. That is the confidence, out of 100. A sum under 0 counts as 0.",
           "It is a sum of points a person chose. It is not a probability.", "",
           "Example: a link (30), the same component (15) and descriptions sharing almost nothing (15 off, if the rules say 15) give 30 + 15 - 15 = 30.", "",
           "The report writes the sum out for every pair, proposed or rejected, and names each signal that matched or counted against, so the confidence can be added up again by hand.", "",
           "## The thresholds, and the two conditions", "",
           "| Answer | When |", "|---|---|",
           "| likely duplicate | confidence %d or more, both conditions hold, and the descriptions matched |" % rules["likely_at"],
           "| worth a look | confidence %d to %d and both conditions hold; or %d or more with descriptions that did not match |" % (rules["look_at"], rules["likely_at"] - 1, rules["likely_at"]),
           "| rejected | anything else. The reason is given |", "",
           "**A pair is proposed at %d or more.** Both \"likely duplicate\" and \"worth a look\" are proposals to a person." % rules["look_at"], "",
           "The two conditions, which no number of points can buy off:", "",
           "1. At least two signals other than the title matched. A matching title never carries a pair.",
           "2. At least one of them is a substance signal: a link, or the description at either level. Component, reporter and dates say where, who and when. Only links and descriptions say what.", "",
           "And one cap: a pair is called a likely duplicate only if its descriptions matched, at either level. A pair carried by a link, with descriptions that are missing, too short,",
           "in between or unalike, is held at \"worth a look\". A shared link can mean two pieces of work about one event.", "",
           "When a pair fails a condition and is also under the threshold, the reason given is the condition.", "",
           "## Groups", "",
           "Three or more records are shown as one group only when every pair among them was proposed. Two records of one system are never compared, so a group holds one record of a system at most.",
           "At most %d groups are listed. If there are more, the report says so." % MAX_GROUPS, "",
           "## When a field is not used", "",
           "A field the tool cannot use is left out of every comparison of its record: it neither adds points nor takes any off. The report lists each one in its section 6. A field is not used when:", "",
           "- a description is not text, or is longer than %d characters;" % MAX_TEXT,
           "- a component or reporter is not text, is longer than 80 characters, does not begin with a letter or digit, or holds a character other than the letters a to z, digits, spaces and `. _ : / # @ -`;",
           "- a link fails that same test, or is shorter than 3 characters. The other links of the record are still used;",
           "- a date of creation is not exactly a date written like 2026-10-02.", "",
           "Components and reporters are compared without spaces at their ends.", "",
           "## What is never done", "",
           "No record is merged, linked, closed, changed or deleted. The tool reads the records file and writes a report."]
    return "\n".join(out) + "\n"


def tune_text(records, rules, answers, records_name, answers_name):
    """How the rules do against answers a person wrote down, and what other thresholds would have done. Changes nothing."""
    pairs = all_pairs(records, rules)
    by_pair = {frozenset((p["a"]["id"], p["b"]["id"])): p for p in pairs}
    wanted = {}
    for row in answers:
        key = frozenset((row["a"], row["b"]))
        if key not in by_pair:
            raise Refused("the answers name a pair (%s, %s) that is not a pair of records of two different systems in the records file" % (row["a"], row["b"]))
        if key in wanted:
            raise Refused("the answers give the pair (%s, %s) twice" % (row["a"], row["b"]))
        wanted[key] = row["is"]
    kinds = ("duplicate", "near duplicate", "not a duplicate")
    out = ["# Tuning the thresholds", "", "**Written by a tool. Do not edit this file.** Records: `%s`. Answers written by hand: `%s`. Nothing here changes a record or the rules." % (records_name, answers_name), "",
           "%d pairs were compared. %d have an answer written by hand. Every other pair counts as \"not a duplicate\"." % (len(pairs), len(wanted)), "",
           "## Each pair that has a hand-written answer", "", "| Pair | By hand | Confidence | Conditions hold | The tool says | Agree |", "|---|---|---|---|---|---|"]
    agree = 0
    for key, p in sorted(by_pair.items(), key=lambda kv: (-kv[1]["confidence"], sorted(kv[0]))):
        if key in wanted:
            others = [s["name"] for s in p["signals"] if s["matched"] and s["name"] != "title"]
            holds = len(others) >= 2 and any(n in SUBSTANCE for n in others)
            good = (p["answer"] != "rejected") == (wanted[key] != "not a duplicate")
            agree += good
            out.append("| `%s` and `%s` | %s | %s | %s | %s | %s |" % (p["a"]["id"], p["b"]["id"], wanted[key], sum_words(p), "yes" if holds else "no", p["answer"], "yes" if good else "**NO**"))
    out += ["", "\"Agree\" means: a duplicate or a near duplicate was proposed, and a pair that is not a duplicate was not. %d of %d agree." % (agree, len(wanted)), "",
            "## What other thresholds for \"proposed\" would have done", "",
            "The two conditions are kept as they are. Only the confidence at which a pair is proposed is moved.", "",
            "| Proposed at | Duplicates found | Near duplicates found | Pairs that are not duplicates, proposed |", "|---|---|---|---|"]
    totals = {kind: sum(1 for v in wanted.values() if v == kind) for kind in kinds}
    for at in range(20, 85, 5):
        got = {kind: 0 for kind in kinds}
        for key, p in by_pair.items():
            others = [s["name"] for s in p["signals"] if s["matched"] and s["name"] != "title"]
            if p["confidence"] >= at and len(others) >= 2 and any(n in SUBSTANCE for n in others):
                got[wanted.get(key, "not a duplicate")] += 1
        out.append("| %d%s | %d of %d | %d of %d | %d |" % (at, " (the rules' value)" if at == rules["look_at"] else "", got["duplicate"], totals["duplicate"], got["near duplicate"], totals["near duplicate"], got["not a duplicate"]))
    return "\n".join(out) + "\n"


def load_answers(path):
    try:
        data = json.loads(read_text(path), object_pairs_hook=no_repeats)
        rows = data["pairs"]
        ok = data["format"] == ANSWERS_FORMAT and isinstance(rows, list) and all(isinstance(r, dict) and isinstance(r.get("a"), str) and isinstance(r.get("b"), str)
                                                                                 and RECORD_ID.fullmatch(r["a"]) and RECORD_ID.fullmatch(r["b"])
                                                                                 and r.get("is") in ("duplicate", "near duplicate", "not a duplicate") for r in rows)
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        ok = False
    if not ok:
        raise Refused("the answers file cannot be read as answers of format %s" % ANSWERS_FORMAT)
    return rows


def same_file(a, b):
    try:
        if os.path.samefile(a, b):
            return True
    except OSError:
        pass
    return os.path.realpath(a).casefold() == os.path.realpath(b).casefold()


def out_place(out, reads, head):
    """Where the one file is written. Never a file this run reads, and never a file that is there and is not this program's."""
    name = os.path.basename(out)
    if not SAFE_NAME.fullmatch(name) or not name.endswith(".md"):
        raise Refused("--out names the file to write. Its name must end in .md and hold only letters, digits, dots, hyphens and underscores")
    if any(same_file(out, read) for read in reads):
        raise Refused("--out names a file this run reads. The records, the rules and the answers are never written over")
    if os.path.lexists(out):
        try:
            lines = read_text(out)[:400].split("\n")
            ok = not os.path.islink(out) and len(lines) > 2 and lines[0] == head and lines[1] == "" and lines[2].startswith("**Written by a tool")
        except (OSError, ValueError):
            ok = False
        if not ok:
            raise Refused("the file %s is there already and was not written by this program. It is not written over" % name)
    folder = os.path.dirname(os.path.abspath(out))
    if not os.path.isdir(folder) or not os.access(folder, os.W_OK):
        raise Refused("the folder --out names is not there, or cannot be written to")


def write_file(path, text):
    tmp = "%s.%d.tmp" % (path, os.getpid())
    try:
        made = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644)       # never through a link, never over a file
        with os.fdopen(made, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        os.replace(tmp, path)
    except OSError as err:
        if not isinstance(err, FileExistsError):
            try:
                os.remove(tmp)
            except OSError:
                pass
        raise Refused("the file could not be written where --out says (%s)" % type(err).__name__)


def shown(path):
    name = os.path.basename(path)
    return name if SAFE_NAME.fullmatch(name) else "(name not shown)"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Propose likely duplicates across systems. Reads the records and writes one report. Merges nothing.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("report", "rules", "tune"):
        sub = commands.add_parser(name)
        sub.add_argument("--rules", required=True)
        sub.add_argument("--out", required=name != "tune")
        if name != "rules":
            sub.add_argument("--records", required=True)
        if name == "tune":
            sub.add_argument("--answers", required=True)
    args = parser.parse_args(argv)
    lines = []
    try:
        reads = [args.rules] + ([args.records] if args.command != "rules" else []) + ([args.answers] if args.command == "tune" else [])
        if args.out:
            out_place(args.out, reads, OWN_HEAD[args.command])
        rules = load_rules(args.rules)
        if args.command == "rules":
            write_file(args.out, write_rules(rules, sha_of(args.rules)))
            lines.append("WRITTEN: the scoring rules, from the rules file. %s" % shown(args.out))
        else:
            try:
                before = sha_of(args.records)
            except OSError:
                raise Refused("the records file cannot be read")
            records = load_records(args.records)
            if args.command == "tune":
                text = tune_text(records, rules, load_answers(args.answers), shown(args.records), shown(args.answers))
                if args.out:
                    write_file(args.out, text)
                    lines.append("WRITTEN: how the rules do against the hand-written answers. %s" % shown(args.out))
                else:
                    lines.append(text.rstrip("\n"))
            else:
                pairs = all_pairs(records, rules)
                wrong = check(records, pairs, rules)
                if wrong:
                    raise Refused("THE CHECK BEFORE WRITING FAILED: %s. This is a fault in the tool. No report is written" % "; ".join(wrong))
                groups = groups_of(pairs)
                write_file(args.out, write_report(records, pairs, groups, rules, shown(args.records), before, sha_of(args.rules)))
                count = {answer: sum(1 for p in pairs if p["answer"] == answer) for answer in ("likely duplicate", "worth a look", "rejected")}
                lines.append("COMPARED %d records from %d systems: %d pairs, each of two different systems." % (len(records), len(set(r["system"] for r in records)), len(pairs)))
                lines.append("Likely duplicate: %d. Worth a look: %d. Rejected: %d. Sum: %d." % (count["likely duplicate"], count["worth a look"], count["rejected"], sum(count.values())))
                lines.append("Groups of three or more: %s." % (len(groups) if len(groups) <= MAX_GROUPS else "more than %d, of which %d are listed" % (MAX_GROUPS, MAX_GROUPS)))
                lines.append("Written: %s" % shown(args.out))
            after = sha_of(args.records)
            lines.append("The records file: sha256 before %s" % before)
            lines.append("                  sha256 after  %s" % after)
            lines.append("NO RECORD WAS MERGED, CHANGED OR DELETED: the records file is the same, byte for byte." if before == after
                         else "THE RECORDS FILE CHANGED WHILE THIS RAN. This program does not write to it: something else did.")
            if before != after:
                print("\n".join(lines))
                return 1
    except Refused as refusal:
        print("REFUSED: %s.\nNothing was written, and no record was changed." % refusal)
        return 1
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
