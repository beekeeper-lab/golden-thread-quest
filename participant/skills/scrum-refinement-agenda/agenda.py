#!/usr/bin/env python3
"""Builds a refinement agenda from a backlog file: which items the team should talk about, in what order, and why.

It reads one backlog file (and, if asked, one file of pinned items) and writes one agenda file. It contacts nothing,
posts nothing, reads no clock and uses no chance, so the same files under the same names give the same file out, byte
for byte. (The names of the files read are printed in the agenda.)

It COUNTS AND COMPARES RECORDED FIELDS. It does not read an item's description and does not judge how clear an item
is. An item whose fields are tidy and whose wording is vague looks ready to it.

    python3 -B agenda.py build --backlog B.md --out AGENDA.md [--pins PINS.md] [--time-box 60]
    python3 -B agenda.py ready --backlog B.md
"""
import argparse
import hashlib
import os
import re
import sys
from fractions import Fraction

# ---------------------------------------------------------------- the rules, in one place

MIN_CRITERIA = 2                      # ready needs at least this many acceptance criteria
MAX_POINTS = 8                        # ready needs an estimate no larger than this
DEFAULT_TIME_BOX = 60                 # minutes
CAP_MINUTES = 20                      # no item is given more than this
CLASSES = ("blocked", "risk", "unclear", "size")          # worst first: this IS the weighting
CLASS_WORDS = {"blocked": "waits on something that is not done", "risk": "a risk with no mitigation written down",
               "unclear": "too few acceptance criteria, or open questions", "size": "too big, or no estimate"}
MINUTES = {"blocked": 10, "risk": 10, "unclear": 5, "size": 10}
MINUTES_PER_QUESTION = 2
WHEN = ("next sprint", "later")       # next sprint first
FIELDS = ("position", "planned_for", "acceptance_criteria", "open_questions", "waits_on", "estimate_points", "risk_level", "risk_mitigation")
RISKS = ("low", "medium", "high")
ITEM_ID = re.compile(r"[A-Z]{2,5}-[0-9]{2,4}")
TITLE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ,.'()/&-]{1,78}[A-Za-z0-9.)]")
HEADING = re.compile(r"### (\S+) · (.+)")
FIELD = re.compile(r"- ([a-z_]+): (.*)")
MARK = "Written by `participant/skills/scrum-refinement-agenda/agenda.py build`."
NOT_RECORDED = "not recorded"
FILE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,60}\.md")
BULLET = re.compile(r"\s*(>\s*)*[-*+\u2022]")                    # a row that begins like a list entry
NO_MITIGATION = re.compile(r"(none|no|not|n/a|na|tbd|tba|to be|unknown|nothing|nil)\b", re.I)
SECTIONS = {"## Outside dependencies": "outside", "## Items": "items"}


class Refused(Exception):
    pass


# ---------------------------------------------------------------- reading


def read_text(path, what):
    if what in ("backlog", "pins file") and not FILE_NAME.fullmatch(os.path.basename(path)):
        raise Refused("the %s must have a plain name ending in .md: letters, digits, dots, hyphens and underscores. Its name is printed in the agenda" % what)
    try:
        with open(path, "rb") as f:
            raw = f.read()
        return raw.decode("utf-8"), hashlib.sha256(raw).hexdigest()
    except (OSError, UnicodeDecodeError):
        raise Refused("the %s %s could not be read" % (what, os.path.basename(path)))


def number(text, what, where):
    if not re.fullmatch(r"[0-9]{1,3}", text):
        raise Refused("%s: %s is %r, which is not a whole number from 0 to 999" % (where, what, text))
    return int(text)


def read_backlog(path):
    """{"items": [...], "outside": {id: state}, "sha256", "file"}. Anything it cannot read exactly is refused: a
    field it half understood would put an item in the wrong place without saying so."""
    text, digest = read_text(path, "backlog")
    section, current, items, outside, seen, met = None, None, [], {}, set(), set()
    for n, row in enumerate(text.split("\n"), 1):
        where = "%s line %d" % (os.path.basename(path), n)
        if "<!--" in row or "-->" in row:
            raise Refused("%s: a comment mark. Whatever is inside a comment would still be read, so take the comment out" % where)
        if row.startswith("## "):
            if row.strip() not in SECTIONS and section is not None:
                raise Refused("%s: a section the backlog does not have. After `## Outside dependencies` and `## Items` begin, no other section may follow: its items would be left out without a word" % where)
            if row.strip() in SECTIONS and SECTIONS[row.strip()] in met:
                raise Refused("%s: that section is in the backlog twice" % where)
            section = SECTIONS.get(row.strip())
            met.add(section)
            current = None
            continue
        if section is None:
            if HEADING.fullmatch(row.strip()) and ITEM_ID.fullmatch(HEADING.fullmatch(row.strip()).group(1)):
                raise Refused("%s: an item's heading stands before `## Outside dependencies` and `## Items`, where nothing is read. It would be left out without a word" % where)
            continue
        if row.startswith("### "):
            found = HEADING.fullmatch(row.strip())
            if not found or not ITEM_ID.fullmatch(found.group(1)) or not TITLE.fullmatch(found.group(2).strip()):
                raise Refused("%s: a heading is not `### ID · Title`, with an ID such as RB-07 and a title of plain letters, digits and , . ' ( ) / & -" % where)
            if found.group(1) in seen:
                raise Refused("%s: %s is in the backlog twice" % (where, found.group(1)))
            seen.add(found.group(1))
            current = {"id": found.group(1), "title": found.group(2).strip(), "fields": {}, "kind": section}
            if section == "items":
                items.append(current)
            else:
                outside[current["id"]] = current
            continue
        if row.startswith("#"):
            raise Refused("%s: a heading of a kind the backlog does not have" % where)
        loose = re.match(r"\s*([A-Za-z_]+)\s*:", row)
        if BULLET.match(row) or (loose and loose.group(1).lower() in FIELDS + ("state",)):
            found = FIELD.fullmatch(row.rstrip())
            if not found or current is None:
                raise Refused("%s: a row begins like a list entry or like a field, and is not exactly `- name: value` under an item's heading. Every such row must be a field: one that is nearly a field would be passed over" % where)
            name, value = found.group(1), found.group(2).strip()
            allowed = FIELDS if current["kind"] == "items" else ("state",)
            if name not in allowed:
                raise Refused("%s: %s has a field called %r. The fields are: %s" % (where, current["id"], name, ", ".join(allowed)))
            if name in current["fields"]:
                raise Refused("%s: %s gives %s twice" % (where, current["id"], name))
            if value == "":
                raise Refused("%s: %s gives %s with no value. Write `none`, or leave the line out" % (where, current["id"], name))
            current["fields"][name] = value
    if not items:
        raise Refused("%s has no items under a heading `## Items`" % os.path.basename(path))
    for dep in outside.values():
        if dep["fields"].get("state") not in ("done", "not done"):
            raise Refused("%s: the outside dependency %s needs `- state: done` or `- state: not done`" % (os.path.basename(path), dep["id"]))
    ids = {i["id"] for i in items}
    positions = {}
    for item in items:
        f, where = item["fields"], "%s %s" % (os.path.basename(path), item["id"])
        if "position" not in f or "planned_for" not in f:
            raise Refused("%s: position and planned_for are needed to order anything, and one is missing" % where)
        item["position"] = number(f["position"], "position", where)
        if item["position"] in positions:
            raise Refused("%s: position %d is also the position of %s" % (where, item["position"], positions[item["position"]]))
        positions[item["position"]] = item["id"]
        if f["planned_for"] not in WHEN:
            raise Refused("%s: planned_for is %r. It is `next sprint` or `later`" % (where, f["planned_for"]))
        item["when"] = f["planned_for"]
        item["criteria"] = number(f["acceptance_criteria"], "acceptance_criteria", where) if "acceptance_criteria" in f else None
        item["questions"] = number(f["open_questions"], "open_questions", where) if "open_questions" in f else None
        if "estimate_points" not in f:
            item["estimate"] = None
        elif f["estimate_points"] == "none":
            item["estimate"] = "none"
        elif re.fullmatch(r"[0-9]{1,3}(\.[0-9])?", f["estimate_points"]):
            item["estimate"] = Fraction(f["estimate_points"])
        else:
            raise Refused("%s: estimate_points is %r. It is `none` or a number such as 5 or 0.5" % (where, f["estimate_points"]))
        if "risk_level" in f and f["risk_level"] not in RISKS:
            raise Refused("%s: risk_level is %r. It is low, medium or high" % (where, f["risk_level"]))
        item["risk"] = f.get("risk_level")
        mitigation = f.get("risk_mitigation")
        if mitigation is not None and mitigation != "none" and (len(mitigation) < 10 or NO_MITIGATION.match(mitigation)):
            raise Refused("%s: risk_mitigation is too short to be a mitigation, or begins with a word that says there is none. Write exactly `none`, or say what will be done" % where)
        item["mitigated"] = None if mitigation is None else mitigation != "none"
        if "waits_on" not in f:
            item["waits"] = None
        elif f["waits_on"] == "none":
            item["waits"] = []
        else:
            item["waits"] = [w.strip() for w in f["waits_on"].split(",")]
            for w in item["waits"]:
                if w == item["id"] or (w not in ids and w not in outside):
                    raise Refused("%s: waits_on names %r, which is neither another item nor an outside dependency of this backlog" % (where, w))
            if len(set(item["waits"])) != len(item["waits"]):
                raise Refused("%s: waits_on names the same thing twice" % where)
        item["unfinished"] = None if item["waits"] is None else [
            (w, "still in the backlog" if w in ids else "not done") for w in item["waits"] if w in ids or outside[w]["fields"]["state"] != "done"]
    return {"items": items, "outside": outside, "sha256": digest, "file": os.path.basename(path)}


def read_pins(path, backlog):
    text, digest = read_text(path, "pins file")
    pins, by_id = [], {i["id"]: i for i in backlog["items"]}
    for n, row in enumerate(text.split("\n"), 1):
        if not BULLET.match(row):
            continue
        found = re.fullmatch(r"- (\S+): (.+)", row.rstrip())
        where = "%s line %d" % (os.path.basename(path), n)
        if not found or not TITLE.fullmatch(found.group(2).strip()):
            raise Refused("%s: a row begins like a list entry and is not exactly `- ID: why`, the why in plain letters, digits and , . ' ( ) / & -" % where)
        ident = found.group(1)
        if ident not in by_id:
            raise Refused("%s: %s is pinned and is not an item of the backlog" % (where, ident))
        if ident in [p[0] for p in pins]:
            raise Refused("%s: %s is pinned twice" % (where, ident))
        if not reasons_for(by_id[ident]):
            raise Refused("%s: %s is pinned and meets the readiness standard. A ready item is not put on a refinement agenda" % (where, ident))
        pins.append((ident, found.group(2).strip()))
    if not pins:
        raise Refused("%s was given as the pins file and pins nothing. Leave --pins out, or pin an item" % os.path.basename(path))
    return pins, digest


# ---------------------------------------------------------------- the readiness standard


def points(value):
    return str(value.numerator) if value.denominator == 1 else "%.1f" % float(value)


def reasons_for(item):
    """Every condition of the readiness standard this item fails, each with the recorded signal behind it. An item
    with none is ready. A field that is not recorded fails its condition, and the reason says it is not recorded."""
    out = []

    def fail(cls, signal, value, limit, words):
        out.append({"class": cls, "signal": signal, "value": value, "limit": limit, "words": words})

    if item["criteria"] is None:
        fail("unclear", "acceptance_criteria", NOT_RECORDED, "at least %d" % MIN_CRITERIA, "The number of acceptance criteria is not recorded")
    elif item["criteria"] < MIN_CRITERIA:
        fail("unclear", "acceptance_criteria", str(item["criteria"]), "at least %d" % MIN_CRITERIA, "Too few acceptance criteria")
    if item["questions"] is None:
        fail("unclear", "open_questions", NOT_RECORDED, "0", "The number of open questions is not recorded")
    elif item["questions"] > 0:
        fail("unclear", "open_questions", str(item["questions"]), "0", "Open questions")
    if item["waits"] is None:
        fail("blocked", "waits_on", NOT_RECORDED, "nothing unfinished", "What it waits on is not recorded")
    elif item["unfinished"]:
        fail("blocked", "waits_on", ", ".join("%s (%s)" % w for w in item["unfinished"]), "nothing unfinished", "It waits on something that is not done")
    if item["estimate"] is None:
        fail("size", "estimate_points", NOT_RECORDED, "a number, %d or less" % MAX_POINTS, "The estimate is not recorded")
    elif item["estimate"] == "none":
        fail("size", "estimate_points", "none", "a number, %d or less" % MAX_POINTS, "It has no estimate")
    elif item["estimate"] > MAX_POINTS:
        fail("size", "estimate_points", points(item["estimate"]), "%d or less" % MAX_POINTS, "The estimate is above the limit")
    if item["risk"] is None:
        fail("risk", "risk_level", NOT_RECORDED, "low, or a mitigation written down", "The risk level is not recorded")
    elif item["risk"] != "low" and not item["mitigated"]:
        fail("risk", "risk_level, risk_mitigation", "%s, %s" % (item["risk"], NOT_RECORDED if item["mitigated"] is None else "none"),
             "low, or a mitigation written down", "A %s risk with no mitigation written down" % item["risk"])
    out.sort(key=lambda r: CLASSES.index(r["class"]))          # worst first; equal ones stay in the standard's order
    return out


def signals(item):
    """Every recorded value the standard looks at, for one item, as words."""
    waits = NOT_RECORDED if item["waits"] is None else "none" if not item["waits"] else ", ".join(
        "%s (%s)" % (w, dict(item["unfinished"]).get(w, "done")) for w in item["waits"])
    estimate = NOT_RECORDED if item["estimate"] is None else "none" if item["estimate"] == "none" else points(item["estimate"])
    mitigation = NOT_RECORDED if item["mitigated"] is None else "written down" if item["mitigated"] else "none"
    return [("acceptance_criteria", NOT_RECORDED if item["criteria"] is None else str(item["criteria"])),
            ("open_questions", NOT_RECORDED if item["questions"] is None else str(item["questions"])),
            ("waits_on", waits), ("estimate_points", estimate),
            ("risk_level", item["risk"] or NOT_RECORDED), ("risk_mitigation", mitigation)]


# ---------------------------------------------------------------- the order, the minutes, the time box


def classes_of(reasons):
    return [c for c in CLASSES if any(r["class"] == c for r in reasons)]


def order_key(item):
    reasons = item["reasons"]
    return (WHEN.index(item["when"]), CLASSES.index(classes_of(reasons)[0]), -len(reasons), item["position"], item["id"])


def minutes_for(item):
    """(minutes, how they were worked out). A stated rule, not a measurement of anything."""
    parts, total = [], 0
    for cls in classes_of(item["reasons"]):
        add = MINUTES[cls]
        note = "%s %d" % (cls, add)
        if cls == "unclear" and item["questions"]:
            add += MINUTES_PER_QUESTION * item["questions"]
            note = "unclear %d + %d for each of %d open question%s" % (MINUTES[cls], MINUTES_PER_QUESTION, item["questions"], "" if item["questions"] == 1 else "s")
        parts.append(note)
        total += add
    if total > CAP_MINUTES:
        return CAP_MINUTES, "%s = %d, held to the most any item is given, %d" % ("; ".join(parts), total, CAP_MINUTES)
    return total, "; ".join(parts) + (" = %d" % total if len(parts) > 1 else "")


def why_below(above, item):
    """The first thing in the stated order on which this item and the one above it differ."""
    a, b = order_key(above), order_key(item)
    if a[0] != b[0]:
        return "`planned_for`: %s is planned for %s and this for %s" % (above["id"], above["when"], item["when"])
    if a[1] != b[1]:
        return "the worst reason: %s has `%s` and this has `%s`, which comes after it" % (above["id"], CLASSES[a[1]], CLASSES[b[1]])
    if a[2] != b[2]:
        return "the number of reasons: %s has %d and this has %d" % (above["id"], -a[2], -b[2])
    return "`position`: %s is at %d in the backlog and this at %d" % (above["id"], above["position"], item["position"])


def plan(backlog, pins, time_box):
    """Sorts the items that are not ready, puts the pinned ones first, and fills the time box in order. It stops at
    the first item that does not fit and does not look further down for a smaller one."""
    ready, needing = [], []
    for item in backlog["items"]:
        item["reasons"] = reasons_for(item)
        (needing if item["reasons"] else ready).append(item)
    needing.sort(key=order_key)
    for n, item in enumerate(needing, 1):
        item["place"] = n
        item["minutes"], item["minutes_how"] = minutes_for(item)
    pinned_ids = [p[0] for p in pins]
    by_id = {i["id"]: i for i in needing}
    ordered = [by_id[i] for i in pinned_ids] + [i for i in needing if i["id"] not in pinned_ids]
    if sum(by_id[i]["minutes"] for i in pinned_ids) > time_box:
        raise Refused("the pinned items need %d minutes and the time box is %d" % (sum(by_id[i]["minutes"] for i in pinned_ids), time_box))
    on, left, used = [], [], 0
    for item in ordered:
        if not left and used + item["minutes"] <= time_box:
            on.append(item)
            used += item["minutes"]
        else:
            left.append(item)
    return {"ready": sorted(ready, key=lambda i: i["position"]), "needing": needing, "on": on, "left": left, "used": used}


# ---------------------------------------------------------------- the agenda file


def item_block(item, n, above, pin_why, running):
    out = ["### %d. %s · %s" % (n, item["id"], item["title"]), "",
           "- Minutes: %d (%s). Running total: %d." % (item["minutes"], item["minutes_how"], running)]
    if pin_why is not None:
        out.append("- PINNED by the team: \"%s\". Without the pin it would be number %d of the items needing refinement." % (pin_why, item["place"]))
    out.append("- Reasons it is here:")
    for r in item["reasons"]:
        out.append("  - %s. Signal `%s` is %s. Ready needs: %s. (`%s`)" % (r["words"], r["signal"], r["value"], r["limit"], r["class"]))
    out.append("- %s: `planned_for` is %s; its worst reason is `%s`; it has %d reason%s; `position` is %d." % (
        "What put it in this position" if pin_why is None else "The pin put it here. What its signals alone give",
        item["when"], classes_of(item["reasons"])[0], len(item["reasons"]), "" if len(item["reasons"]) == 1 else "s", item["position"]))
    if pin_why is None and above is not None:
        out.append("- It is below %s on %s." % (above["id"], why_below(above, item)))
    out.append("- Every signal recorded for it: %s." % "; ".join("`%s` %s" % s for s in signals(item)))
    return out + [""]


def render(backlog, result, pins, pins_sha, time_box, pins_file):
    on, left, ready = result["on"], result["left"], result["ready"]
    pin_why = dict(pins)
    out = ["# Refinement agenda", "", MARK + " Made from `%s`%s." % (backlog["file"], " and the pins in `%s`" % pins_file if pins else ""), "",
           "- backlog_sha256: `%s`" % backlog["sha256"]]
    if pins:
        out.append("- pins_sha256: `%s`" % pins_sha)
    out += ["- time_box_minutes: %d" % time_box, "",
            "The program counted and compared the fields recorded on each item. It did not read any description and it did",
            "not judge how clear an item is. An item with tidy fields and vague wording is ready as far as it can tell.", "",
            "## Counts", "", "| | Count |", "|---|---|",
            "| Items in the backlog | %d |" % len(backlog["items"]),
            "| Ready, so left off | %d |" % len(ready),
            "| Needing refinement | %d |" % len(result["needing"]),
            "| On the agenda | %d |" % len(on),
            "| Left out for lack of time | %d |" % len(left),
            "| Minutes used, of %d | %d |" % (time_box, result["used"]), "",
            "## The readiness standard", "",
            "An item is ready, and is left off, only if all five are true. Failing any one puts it among the items needing",
            "refinement, with that failure as a reason. A field that is not recorded fails its condition, and counts under",
            "that condition's kind of reason: a risk level nobody recorded is a `risk` reason. The one exception is",
            "`risk_mitigation`: left out, it counts as none.", "",
            "1. `acceptance_criteria` is at least %d." % MIN_CRITERIA,
            "2. `open_questions` is 0.",
            "3. Everything in `waits_on` is done. Another item of this backlog is never done: it is still in the backlog.",
            "4. `estimate_points` is a number, and is %d or less." % MAX_POINTS,
            "5. `risk_level` is low, or `risk_mitigation` is written down. The program sees that words are there. It does not",
            "   judge whether they would lessen the risk.", "",
            "## The order and its weighting", "",
            "There are no points and nothing is added up. The order is these four comparisons, each used only when the one",
            "before it is equal:", "",
            "1. `planned_for`: items planned for the next sprint come before items planned for later.",
            "2. The worst reason the item has, in this fixed order: %s." % ", then ".join("`%s` (%s)" % (c, CLASS_WORDS[c]) for c in CLASSES),
            "3. The number of reasons, more first. A reason is one condition of the standard that the item fails, so too few",
            "   criteria and open questions are two reasons, though both are `unclear`.",
            "4. `position` in the backlog, lower first. No two items have the same position, so there is never a tie.", "",
            "So a clear item with a risk nobody has a plan for is discussed before a vague item with a low risk. Medium and",
            "high risk are not told apart. One serious reason outranks several lesser ones. This order was chosen. It is",
            "not a fact about the items, and another team could fairly choose another.", "",
            "## The time box and the minutes", "",
            "The time box is %d minutes. Each item's minutes come from a fixed rule applied to its reasons, not from anyone's" % time_box,
            "estimate of the discussion: %s, each counted once; and %d more for" % (", ".join("%d for `%s`" % (MINUTES[c], c) for c in CLASSES), MINUTES_PER_QUESTION),
            "each open question. No item is given more than %d. These numbers were chosen, not measured. Items are taken in" % CAP_MINUTES,
            "order until the next one does not fit. Nothing further down is moved up to fill the minutes left over.", ""]
    if pins:
        out += ["## Pinned by the team", "",
                "A pinned item goes first, in the order of the pins file, whatever its signals say. Each says below where it",
                "would have been without the pin.", ""] + ["- %s: \"%s\"" % p for p in pins] + [""]
    out += ["## The agenda", "", "| # | Item | Worst reason | Reasons | Minutes | Running total |", "|---|---|---|---|---|---|"]
    running = 0
    for n, item in enumerate(on, 1):
        running += item["minutes"]
        out.append("| %d | %s%s | %s | %d | %d | %d |" % (n, item["id"], " (pinned)" if item["id"] in pin_why else "", classes_of(item["reasons"])[0], len(item["reasons"]), item["minutes"], running))
    if not on:
        out.append("| | Nothing needs refinement, or nothing fits | | | | |")
    out.append("")
    running, above = 0, None
    for n, item in enumerate(on, 1):
        running += item["minutes"]
        out += item_block(item, n, above, pin_why.get(item["id"]), running)
        above = item if item["id"] not in pin_why else None
    out += ["## Left out: not enough time", ""]
    if left:
        spare = time_box - result["used"]
        out += ["These need refinement and did not fit in %d minutes. They are in the same order, so the first is next." % time_box,
                ("The time box is full." if spare == 0 else "%d minute%s of the time box %s not used:" % (spare, "" if spare == 1 else "s", "is" if spare == 1 else "are"))
                + " The next item needs %d." % left[0]["minutes"], ""]
        for item in left:
            out.append("- %s · %s. Number %d of the items needing refinement. %d minutes. Worst reason `%s`. Planned for %s. Reasons: %s." % (
                item["id"], item["title"], item["place"], item["minutes"], classes_of(item["reasons"])[0], item["when"],
                "; ".join("`%s` is %s" % (r["signal"], r["value"]) for r in item["reasons"])))
    else:
        out.append("Nothing. Every item that needs refinement is on the agenda.")
    out += ["", "## Left off: ready", "", "These meet all five conditions of the readiness standard, so they are not discussed.", ""]
    for item in ready:
        out.append("- %s · %s. %s." % (item["id"], item["title"], "; ".join("`%s` %s" % s for s in signals(item))))
    if not ready:
        out.append("None.")
    if pins:
        without = plan(backlog, [], time_box)
        was_on, now_on = [i["id"] for i in without["on"]], [i["id"] for i in on]
        out += ["", "## What the pins changed", "",
                "- On the agenda without the pins: %s." % (", ".join(was_on) or "nothing"),
                "- On the agenda with them: %s." % (", ".join(now_on) or "nothing"),
                "- Brought on by the pins: %s." % (", ".join(i for i in now_on if i not in was_on) or "nothing"),
                "- PUSHED OUT of the time box by the pins: %s." % (", ".join(i for i in was_on if i not in now_on) or "nothing"),
                "- Minutes used without the pins: %d. With them: %d." % (without["used"], result["used"])]
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- the commands


def same_file(a, b):
    return os.path.realpath(a) == os.path.realpath(b) or (os.path.exists(a) and os.path.exists(b) and os.path.samefile(a, b))


def cmd_build(args):
    if not 5 <= args.time_box <= 240:
        raise Refused("the time box is from 5 to 240 minutes")
    if not args.out.endswith(".md"):
        raise Refused("--out must be a file ending in .md")
    for other in [args.backlog] + ([args.pins] if args.pins else []):
        if same_file(args.out, other):
            raise Refused("--out is a file this run reads. Nothing was written")
    if os.path.lexists(args.out):
        if os.path.islink(args.out) or not os.path.isfile(args.out):
            raise Refused("--out is there already and is not an ordinary file. Nothing was written")
        old, _ = read_text(args.out, "file at --out")
        if not old.startswith("# Refinement agenda\n\n" + MARK):
            raise Refused("--out is there already and is not an agenda this program wrote. Nothing was written")
    backlog = read_backlog(args.backlog)
    pins, pins_sha = read_pins(args.pins, backlog) if args.pins else ([], None)
    result = plan(backlog, pins, args.time_box)
    text = render(backlog, result, pins, pins_sha, args.time_box, os.path.basename(args.pins) if args.pins else None)
    try:
        with open(args.out, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    except OSError:
        raise Refused("the agenda could not be written to --out")
    print("Backlog: %s, %d items. Ready and left off: %d. Needing refinement: %d." % (backlog["file"], len(backlog["items"]), len(result["ready"]), len(result["needing"])))
    print("Time box: %d minutes. On the agenda: %d, using %d minutes. Left out for lack of time: %d." % (args.time_box, len(result["on"]), result["used"], len(result["left"])))
    for n, item in enumerate(result["on"], 1):
        print("  %d. %s  %-8s %2d min%s" % (n, item["id"], classes_of(item["reasons"])[0], item["minutes"], "  (pinned)" if item["id"] in dict(pins) else ""))
    print("Agenda sha256: %s" % hashlib.sha256(text.encode("utf-8")).hexdigest())
    return 0


def cmd_ready(args):
    backlog = read_backlog(args.backlog)
    result = plan(backlog, [], DEFAULT_TIME_BOX)
    print("Ready by the standard, and left off the agenda: %d of %d items." % (len(result["ready"]), len(backlog["items"])))
    for item in result["ready"]:
        print("  %s  %s" % (item["id"], "; ".join("%s %s" % s for s in signals(item))))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build a refinement agenda from a backlog file. Reads and writes local files only.")
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("build")
    sub.add_argument("--backlog", required=True)
    sub.add_argument("--out", required=True)
    sub.add_argument("--pins")
    sub.add_argument("--time-box", type=int, default=DEFAULT_TIME_BOX)
    sub = commands.add_parser("ready")
    sub.add_argument("--backlog", required=True)
    args = parser.parse_args(argv)
    try:
        return cmd_build(args) if args.command == "build" else cmd_ready(args)
    except Refused as no:
        print("REFUSED: %s" % no)
        return 1
    except Exception as surprise:           # anything unforeseen is a refusal in words, never an agenda
        print("REFUSED: the program stopped on something it did not foresee (%s). Nothing here is to be relied on." % type(surprise).__name__)
        return 1


if __name__ == "__main__":
    sys.exit(main())
