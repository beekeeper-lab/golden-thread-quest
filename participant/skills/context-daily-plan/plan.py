#!/usr/bin/env python3
"""Fits a ranked list of work into one day's free time, and says what did not fit and why. It is advice. It books nothing.

    plan.py plan   --inputs INPUTS.md --out PLAN.md
    plan.py replan --inputs INPUTS.md --previous PLAN.plan.json --out PLAN-2.md

IT READS THE INPUTS (AND, FOR `replan`, AN EARLIER PLAN'S RECORD) AND WRITES TWO FILES: the plan, and beside it a small record of what the plan scheduled
(PLAN.plan.json), which `replan` reads. It contacts nothing, changes no calendar, and reads no clock: the day is the
one the inputs name, so the same inputs give the same plan, byte for byte.

THE INPUTS are Markdown with two blocks of JSON, each in a ```json fence:

    {"kind": "day", "date": "2026-12-10", "start": "09:00", "end": "15:00", "buffer_percent": 10,
     "least_piece_minutes": 25, "commitments": [{"name": "Stand-up", "start": "09:30", "end": "10:00"}]}

    {"kind": "work", "items": [{"id": "W-01", "title": "...", "estimate_minutes": 60, "due": "2026-12-11",
                                "can_split": false}]}

  The items are in rank order: the first is the most important. `estimate_minutes`, `due` and `can_split` may be
  left out. An item cannot be split unless it says `"can_split": true`.

THE RULES

  1. THE DAY IS A CLOCK. The free time is the gaps between the commitments, inside the working day. Commitments come
     off first. Commitments that overlap or touch count as one. A part of one outside the working day is ignored.
  2. THE BUFFER. From each gap, the stated percent is held back for interruptions, rounded up to a whole minute, at
     the END of the gap. The rest is the gap's plannable time. Only plannable time is ever scheduled.
  3. RANK ORDER. Items are taken in the order given. Each goes WHOLE into the EARLIEST gap with room for it. Work in
     a gap starts where the last piece of work in that gap ended.
  4. AN ITEM THAT DOES NOT FIT IS LEFT OUT, with the reason and how short it was, and the next item is tried. That is
     the only way a lower item gets in ahead of a higher one. Nothing is squeezed in and no estimate is changed.
  5. AN ITEM WITH NO ESTIMATE that can be used is never scheduled. It is listed as needing one.
  6. AN ITEM THAT SAYS IT CAN BE SPLIT, and fits whole in no gap, is put in pieces into the gaps in order of time.
     No piece is shorter than the stated least. If all of it can go into today's gaps in such pieces, it does, with
     as much as can be in the earlier gaps. If not, every gap with room for a piece is filled and the rest is
     CARRIED: reported, not booked. If what would be carried is shorter than the least piece, the item is not
     split at all, and is left out.
  7. AN ITEM WITH A DUE DATE THAT IS LEFT OUT is put at the top, under "Needs a decision". For each single
     commitment the whole day is planned again without it, and the commitment is named only if that plan holds
     the item. Nothing is moved. A due item only partly in today's plan, or with no estimate, is raised there too.

REPLAN: A DAY THAT CHANGED. `replan` reads the record of an earlier plan and schedules ONLY items that plan had
scheduled, by the same rules. It never brings a new item in. So against the earlier plan it can only keep or drop:
it never schedules more items. Items that would now fit in the room left are LISTED for a person to decide, and
the plan says how many items a plan made from nothing would hold.

THE CHECK BEFORE WRITING works the free time out again from the day, by other code than the planner, and stops
unless: no work overlaps a commitment, other work, or a buffer; every piece lies inside a gap's plannable time; no
gap and no day holds more than its plannable time; every item is in exactly one list; and no left-out item would
still fit whole in a gap. It does not check rank order, or any sentence the plan says.

Exit codes: 0 both files were written. 1 refused, and nothing was written.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys
import unicodedata

HEAD = "# Daily plan"
RECORD_FORMAT = "daily-plan-record/1"
ITEM_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}")
CLOCK = re.compile(r"([01][0-9]|2[0-3]):([0-5][0-9])")
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
SAFE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}")
MAX_ITEMS = 200
MAX_COMMITMENTS = 100


class Refused(Exception):
    """Nothing was written. The message is the reason."""


def a_count(value, least=0, most=10 ** 6):
    return isinstance(value, int) and not isinstance(value, bool) and least <= value <= most


def no_repeats(pairs):
    found = {}
    for key, value in pairs:
        if key in found:
            raise ValueError("a name is there twice")
        found[key] = value
    return found


def read_bytes(path):
    with open(path, "rb") as f:                      # for reading only
        return f.read()


def read_text(path):
    return read_bytes(path).decode("utf-8")


def in_code(text):
    """Somebody else's words, made safe to show: one line, in a code span, with nothing that could end the span."""
    text = "".join(ch if ch.isprintable() else " " for ch in unicodedata.normalize("NFC", text))
    text = re.sub(r"\s+", " ", text).strip().replace("`", "'").replace("|", "/")
    return "`%s`" % (text[:100] + ("…" if len(text) > 100 else "")) if text else "(no title)"


def minutes_of(text):
    found = CLOCK.fullmatch(text) if isinstance(text, str) else None
    return int(found.group(1)) * 60 + int(found.group(2)) if found else None


def clock(minutes):
    return "%02d:%02d" % divmod(minutes, 60)


def span(start, end):
    return "%s to %s" % (clock(start), clock(end))


def mins(n):
    return "%d minute%s" % (n, "" if n == 1 else "s")


def a_date(text):
    if isinstance(text, str) and DATE.fullmatch(text):
        try:
            return datetime.date.fromisoformat(text)
        except ValueError:
            return None
    return None


# ---------------------------------------------------------------- the inputs


def load_inputs(path):
    """(day, items, the text's sha256). The file is read and never written."""
    try:
        raw = read_bytes(path)
        text = raw.decode("utf-8").replace("\r\n", "\n")
    except (OSError, ValueError):
        raise Refused("the inputs file cannot be read")
    if any(re.match(r"\s*(?:`{4,}|~{3,})", line) for line in text.split("\n")):
        raise Refused("the inputs file has a fence of four or more backticks, or of tildes. A block inside such a fence could be an example and not the inputs, so the file is not read")
    blocks = re.findall(r"(?ms)^```json\n(.*?)\n```$", text)
    openers = sum(1 for line in text.split("\n") if re.match(r"\s*(?:`{3,}|~{3,})\s*json", line, re.I))
    if openers != len(blocks):
        raise Refused("the inputs file has %d lines that open a json block, and %d blocks could be read. A block begins with a line that is exactly ```json and ends with a line that is exactly ```"
                      % (openers, len(blocks)))
    found = {}
    for block in blocks:
        try:
            data = json.loads(block, object_pairs_hook=no_repeats)
            kind = data.get("kind") if isinstance(data, dict) else None
        except (ValueError, RecursionError):
            kind = None
        if kind not in ("day", "work") or kind in found:
            raise Refused("the inputs file must hold exactly two blocks of JSON that can be read: one with \"kind\": \"day\" and one with \"kind\": \"work\"")
        found[kind] = data
    if set(found) != {"day", "work"}:
        raise Refused("the inputs file must hold exactly two blocks of JSON that can be read: one with \"kind\": \"day\" and one with \"kind\": \"work\"")
    return load_day(found["day"]), load_items(found["work"]), hashlib.sha256(raw).hexdigest()


def load_day(raw):
    if set(raw) - {"kind", "date", "start", "end", "buffer_percent", "least_piece_minutes", "commitments"}:
        raise Refused("the day has a field this program does not know. It is not guessed at")
    date, start, end = a_date(raw.get("date")), minutes_of(raw.get("start")), minutes_of(raw.get("end"))
    if date is None:
        raise Refused("the day's date cannot be read as a date like 2026-12-10")
    if start is None or end is None or start >= end:
        raise Refused("the day's start and end must be times like 09:00, with the start before the end")
    buffer, least = raw.get("buffer_percent", 0), raw.get("least_piece_minutes", 1)
    if not a_count(buffer, 0, 90):
        raise Refused("buffer_percent must be a whole number from 0 to 90")
    if not a_count(least, 1, 480):
        raise Refused("least_piece_minutes must be a whole number from 1 to 480")
    rows = raw.get("commitments", [])
    if not isinstance(rows, list) or len(rows) > MAX_COMMITMENTS:
        raise Refused("the commitments must be a list of at most %d" % MAX_COMMITMENTS)
    commitments = []
    for place, row in enumerate(rows, 1):
        ok = isinstance(row, dict) and set(row) == {"name", "start", "end"} and isinstance(row["name"], str) and row["name"].strip() and len(row["name"]) <= 200
        a, b = (minutes_of(row.get("start")), minutes_of(row.get("end"))) if ok else (None, None)
        if not ok or a is None or b is None or a >= b:
            raise Refused("commitment %d must have a name, a start and an end, as times like 09:30, with the start before the end" % place)
        commitments.append({"name": row["name"], "start": a, "end": b})
    commitments.sort(key=lambda c: (c["start"], c["end"], c["name"]))
    return {"date": date, "start": start, "end": end, "buffer": buffer, "least": least, "commitments": commitments}


def load_items(raw):
    rows = raw.get("items")
    if set(raw) != {"kind", "items"} or not isinstance(rows, list) or not rows:
        raise Refused("the work must be a list of items, with at least one")
    if len(rows) > MAX_ITEMS:
        raise Refused("the work holds %d items, and this program plans at most %d" % (len(rows), MAX_ITEMS))
    items, seen = [], set()
    for rank, row in enumerate(rows, 1):
        rid = row.get("id") if isinstance(row, dict) else None
        if not isinstance(rid, str) or not ITEM_ID.fullmatch(rid):
            raise Refused("item %d has no id this program can write down: letters, digits, hyphens and underscores, 40 at most" % rank)
        if rid.casefold() in seen:
            raise Refused("the id %s is in the work twice. Two items under one id cannot be told apart" % rid)
        seen.add(rid.casefold())
        if set(row) - {"id", "title", "estimate_minutes", "due", "can_split"}:
            raise Refused("item %s has a field this program does not know. It is not guessed at" % rid)
        if not isinstance(row.get("title"), str) or not row["title"].strip() or len(row["title"]) > 500:
            raise Refused("item %s has no title, or one that is too long" % rid)
        if not isinstance(row.get("can_split", False), bool):
            raise Refused("item %s: can_split must be true or false" % rid)
        estimate = row.get("estimate_minutes")
        made = {"id": rid, "rank": rank, "title": row["title"], "estimate": estimate if a_count(estimate, 1, 1440) else None,
                "bad_estimate": estimate is not None and not a_count(estimate, 1, 1440), "split": row.get("can_split", False) is True,
                "due": a_date(row.get("due")), "bad_due": row.get("due") is not None and a_date(row.get("due")) is None,
                "due_as_given": row.get("due") if isinstance(row.get("due"), str) else "(not text)"}
        items.append(made)
    return items


# ---------------------------------------------------------------- the day's free time


def gaps_of(day):
    """The gaps of the day, in order of time, each with its length, what is held back and its plannable time."""
    busy = []
    for c in day["commitments"]:
        a, b = max(c["start"], day["start"]), min(c["end"], day["end"])
        if a < b:
            if busy and a <= busy[-1][1]:
                busy[-1][1] = max(busy[-1][1], b)
            else:
                busy.append([a, b])
    gaps, at = [], day["start"]
    for a, b in busy + [[day["end"], day["end"]]]:
        if a > at:
            length = a - at
            held = -(-length * day["buffer"] // 100)          # rounded up to a whole minute
            gaps.append({"start": at, "end": a, "length": length, "held": held, "plannable": length - held, "used": 0})
        at = max(at, b)
    return gaps


def left(gap):
    return gap["plannable"] - gap["used"]


# ---------------------------------------------------------------- planning


def place(item, gaps, day):
    """Puts one item into the gaps if the rules allow, and says what happened. Changes `gaps` only when it schedules."""
    need = item["estimate"]
    passed = []
    for number, gap in enumerate(gaps, 1):
        if left(gap) >= need:
            at = gap["start"] + gap["used"]
            gap["used"] += need
            return {"state": "scheduled", "pieces": [(at, at + need, number)], "carried": 0, "passed": passed}
        passed.append((number, left(gap), gap["length"] - gap["used"]))
    most = max((left(g) for g in gaps), default=0)
    most_before_buffer = max((g["length"] - g["used"] for g in gaps), default=0)
    if item["split"]:
        least = day["least"]
        room = [(number, gap, left(gap)) for number, gap in enumerate(gaps, 1) if left(gap) >= least]      # gaps that can take a piece
        in_all = sum(r[2] for r in room)
        shares = split_into(need, [r[2] for r in room], least) if need <= in_all else [r[2] for r in room] if need - in_all >= least else None
        if shares and any(shares):
            pieces = []
            for (number, gap, _), take in zip(room, shares):
                if take:
                    pieces.append((gap["start"] + gap["used"], gap["start"] + gap["used"] + take, number))
                    gap["used"] += take
            return {"state": "scheduled", "pieces": pieces, "carried": need - sum(shares), "passed": passed}
        if not room:
            why = "It can be split, but no gap has %s left, the least a piece may be" % mins(least)
        elif need <= in_all:
            why = "It can be split, but there is no way to put all of it into today's gaps in pieces of at least %s. The gaps with room for a piece hold %s" % (mins(least), mins(in_all))
        else:
            why = ("It can be split, but filling every gap that has room for a piece would put %s today and leave %s to carry, and no piece may be shorter than %s. It is not split, and waits for a gap that takes it whole"
                   % (mins(in_all), mins(need - in_all), mins(least)))
        return {"state": "left out", "reason": "Needs %s. %s. The most left in one gap is %s." % (mins(need), why, mins(most)), "short": need - most, "most": most, "most_before_buffer": most_before_buffer}
    reason = "Needs %s in one piece. The most left in one gap is %s: short by %s." % (mins(need), mins(most), mins(need - most))
    if most_before_buffer >= need:
        reason += " It would fit in the time held back: before the buffer, one gap has %s left." % mins(most_before_buffer)
    return {"state": "left out", "reason": reason, "short": need - most, "most": most, "most_before_buffer": most_before_buffer}


def split_into(need, room, least):
    """How much of `need` to put into each of the gaps `room` (minutes left in each, in order of time), all of it today: every share
    is 0 or at least `least` and at most the gap's room, and the shares add up to `need`. As much as can be goes into the earliest
    gaps. None if there is no such way."""
    can = {}

    def reach(place, rest):                                 # can the gaps from `place` on hold exactly `rest`?
        if rest == 0:
            return True
        if place == len(room) or rest < least:
            return False
        if (place, rest) not in can:
            can[(place, rest)] = reach(place + 1, rest) or any(reach(place + 1, rest - take) for take in range(min(room[place], rest), least - 1, -1))
        return can[(place, rest)]

    if not reach(0, need):
        return None
    shares, rest = [], need
    for place in range(len(room)):
        take = next((t for t in range(min(room[place], rest), least - 1, -1) if reach(place + 1, rest - t)), 0) if rest else 0
        shares.append(take)
        rest -= take
    return shares


def make_plan(day, items, only=None):
    """Every item's outcome, in rank order, and the gaps as they end up. `only` is the ids a replan may schedule."""
    gaps = gaps_of(day)
    outcomes = []
    for item in items:
        if item["estimate"] is not None and only is not None and item["id"] not in only:
            outcomes.append(dict(item=item, state="left out", earlier=True,
                                 reason="The earlier plan had left it out, and a plan cut down from that one brings nothing new in."))
        elif item["estimate"] is None:
            why = "The estimate given cannot be used: it must be a whole number of minutes from 1 to 1440." if item["bad_estimate"] else "It has no estimate."
            outcomes.append(dict(item=item, state="needs an estimate", reason=why + " It is not scheduled, and no estimate is made up for it."))
        else:
            outcomes.append(dict(place(item, gaps, day), item=item))
    if only is not None:                                    # said only after everything kept has been placed
        could = {found["item"]["id"] for found in extras(day, items, gaps, only)}
        for o in outcomes:
            if o.get("earlier"):
                most = max((left(g) for g in gaps), default=0)
                o["now_fits"] = o["item"]["id"] in could
                o["reason"] += (" It would now fit in the time left: see \"Against the earlier plan\"." if o["now_fits"]
                                else " There is room for it alone in the time left, but items ranked above it would take that room first: see \"Against the earlier plan\"."
                                if place(o["item"], [dict(g) for g in gaps], day)["state"] == "scheduled"
                                else " It would not fit in the time left either: it needs %s and the most left in one gap is %s." % (mins(o["item"]["estimate"]), mins(most)))
    return outcomes, gaps


def openings(day, items, item, now):
    """For a left-out item with a due date: each single commitment such that a plan made from nothing for the day WITHOUT it holds the item.

    The whole day is planned again each time, so higher-ranked work takes its room first. `now` is the ids this plan schedules:
    each answer says which of them the other plan would leave out."""
    found = []
    for number, c in enumerate(day["commitments"]):
        if max(c["start"], day["start"]) >= min(c["end"], day["end"]):
            continue                                        # not in the working day: moving it changes nothing
        other = dict(day, commitments=day["commitments"][:number] + day["commitments"][number + 1:])
        outcomes, _ = make_plan(other, items)
        got = next(o for o in outcomes if o["item"]["id"] == item["id"])
        if got["state"] == "scheduled":
            then = {o["item"]["id"] for o in outcomes if o["state"] == "scheduled"}
            found.append((c, got, [i for i in now if i not in then]))
    return found


def audit(day, items, outcomes, gaps):
    """The check before writing. It works the free time out again from the day, minute by minute, by other code than the planner."""
    wrong = []
    kind = {}                                              # every minute of the working day: what it is
    for minute in range(day["start"], day["end"]):
        kind[minute] = "commitment" if any(c["start"] <= minute < c["end"] for c in day["commitments"]) else "free"
    stretches, minute = [], day["start"]
    while minute < day["end"]:
        if kind[minute] == "free":
            end = minute
            while end < day["end"] and kind[end] == "free":
                end += 1
            stretches.append((minute, end))
            minute = end
        else:
            minute += 1
    for start, end in stretches:
        length = end - start
        held = (length * day["buffer"] + 99) // 100
        for m in range(end - held, end):
            kind[m] = "buffer"
    if [(g["start"], g["end"]) for g in gaps] != stretches:
        wrong.append("the gaps the planner used are not the day's free stretches")
    total = 0
    for o in outcomes:
        if o["state"] == "scheduled":
            piece_total = 0
            for start, end, _ in o["pieces"]:
                if end <= start:
                    wrong.append("a piece of work has no length")
                for m in range(start, end):
                    if kind.get(m) != "free":
                        wrong.append("work is placed on %s" % ("a minute outside the working day" if m not in kind else "a commitment" if kind[m] == "commitment"
                                                             else "the buffer" if kind[m] == "buffer" else "other work"))
                        break
                    kind[m] = "work"
                piece_total += end - start
                if o["item"]["split"] and len(o["pieces"]) + bool(o["carried"]) > 1 and end - start < day["least"]:
                    wrong.append("a piece is shorter than the least piece")
            if piece_total + o["carried"] != o["item"]["estimate"] or (len(o["pieces"]) > 1 or o["carried"]) and not o["item"]["split"]:
                wrong.append("an item's pieces do not add up to its estimate, or an item that cannot be split was split")
            if 0 < o["carried"] < day["least"]:
                wrong.append("less than the least piece is carried")
            total += piece_total
        elif o["state"] == "left out" and o["item"]["estimate"] is not None and not o.get("earlier") and any(g["plannable"] - g["used"] >= o["item"]["estimate"] for g in gaps):
            wrong.append("an item is left out though a gap still has room for it whole")
        elif (o["state"] == "needs an estimate") != (o["item"]["estimate"] is None):
            wrong.append("an item with no estimate is not in the list of those needing one")
    plannable = sum(1 for m in kind if kind[m] in ("free", "work"))
    if total != sum(1 for m in kind if kind[m] == "work") or total > plannable or total != sum(g["used"] for g in gaps):
        wrong.append("the scheduled minutes are more than the plannable minutes, or do not add up")
    for g in gaps:
        if g["used"] > g["plannable"] or g["plannable"] + g["held"] != g["length"]:
            wrong.append("a gap holds more than its plannable time")
    if [o["item"]["id"] for o in outcomes] != [i["id"] for i in items] or any(o["state"] not in ("scheduled", "left out", "needs an estimate") for o in outcomes):
        wrong.append("the items answered are not the items given, each once")
    return sorted(set(wrong))


# ---------------------------------------------------------------- writing


def label(item):
    return "**%s** %s" % (item["id"], in_code(item["title"]))


def write_plan(day, items, outcomes, gaps, inputs_name, inputs_sha, earlier=None):
    out = []
    w = out.append
    scheduled = [o for o in outcomes if o["state"] == "scheduled"]
    left_out = [o for o in outcomes if o["state"] == "left out"]
    no_estimate = [o for o in outcomes if o["state"] == "needs an estimate"]
    free, held, plannable = sum(g["length"] for g in gaps), sum(g["held"] for g in gaps), sum(g["plannable"] for g in gaps)
    used = sum(g["used"] for g in gaps)
    busy = day["end"] - day["start"] - free
    w("%s: %s %s" % (HEAD, day["date"].strftime("%A"), day["date"].isoformat()))
    w("")
    w("**Written by a tool. Do not edit this file.** This plan is advice. Nothing was booked, and no calendar was read or changed.")
    w("Inputs: `%s` (sha256 `%s`)." % (inputs_name, inputs_sha[:16]))
    if earlier:
        w("**This is an earlier plan cut down to a day that changed.** It schedules only what that plan (inputs sha256 `%s`) had scheduled. It brings nothing new in." % earlier["inputs_sha256"][:16])
    w("")
    w("## 1. The day's capacity, and how it was spent")
    w("")
    w("Working day: %s, which is %s. Commitments take %s of it. That leaves **%s free**, in %d gap%s."
      % (span(day["start"], day["end"]), mins(day["end"] - day["start"]), mins(busy), mins(free), len(gaps), "" if len(gaps) == 1 else "s"))
    w("From each gap, %d%% is held back for interruptions, rounded up to a whole minute. Only the rest is ever scheduled." % day["buffer"])
    w("")
    w("| Gap | Time | Length | Held back | Plannable | Scheduled | Unused |")
    w("|---|---|---|---|---|---|---|")
    for number, g in enumerate(gaps, 1):
        w("| %d | %s | %d | %d | %d | %d | %d |" % (number, span(g["start"], g["end"]), g["length"], g["held"], g["plannable"], g["used"], left(g)))
    w("| **All** | | **%d** | **%d** | **%d** | **%d** | **%d** |" % (free, held, plannable, used, plannable - used))
    w("")
    w("- Scheduled: **%s**, in %d item%s. Plannable: **%s**. %d is not more than %d." % (mins(used), len(scheduled), "" if len(scheduled) == 1 else "s", mins(plannable), used, plannable))
    w("- Free time accounted for: %d scheduled + %d unused + %d held back = %d." % (used, plannable - used, held, free))
    w("- Of the %d item%s given: %d scheduled, %d left out, %d needing an estimate%s."
      % (len(items), "" if len(items) == 1 else "s", len(scheduled), len(left_out), len(no_estimate), ". %d + %d + %d = %d" % (len(scheduled), len(left_out), len(no_estimate), len(items))))
    w("")
    w("## 2. Needs a decision")
    w("")
    urgent = [o for o in left_out if o["item"]["due"]]
    part_done = [o for o in scheduled if o["item"]["due"] and o["carried"]]
    unplanned = [o for o in no_estimate if o["item"]["due"]]

    def when(item):
        days = (item["due"] - day["date"]).days
        return "today" if days == 0 else "tomorrow" if days == 1 else "in %d days" % days if days > 0 else "%s ago: it is overdue" % ("%d day%s" % (-days, "" if days == -1 else "s"))

    if urgent:
        w("These have a due date and are NOT in today's plan. Nothing below has been done: each is for a person to decide.")
        for o in urgent:
            item = o["item"]
            w("")
            w("### %s, rank %d, due %s (%s)" % (label(item), item["rank"], item["due"].isoformat(), when(item)))
            w("")
            w("- %s" % o["reason"])
            inside_day = [c for c in day["commitments"] if max(c["start"], day["start"]) < min(c["end"], day["end"])]
            found = openings(day, items, item, [x["item"]["id"] for x in scheduled]) if not o.get("now_fits") else []
            for c, got, lost in found:
                w("- If %s (%s) were moved out of the day, a plan made from nothing for that day would hold it: %s%s.%s"
                  % (in_code(c["name"]), span(c["start"], c["end"]), ", ".join(span(a, b) for a, b, _ in got["pieces"]), ", with %s carried" % mins(got["carried"]) if got["carried"] else "",
                     " That plan would leave out %s, which this one holds." % ", ".join(lost) if lost else ""))
            if o.get("now_fits"):
                pass                                        # it only needs asking for: no commitment has to move
            elif not inside_day:
                w("- There is no commitment in the working day to move.")
            elif not found:
                w("- Taking any one commitment out of the day and planning it again would still leave it out.")
            if not item["split"]:
                w("- It is marked as one piece. If it can in truth be split, say so in the inputs and plan again.")
            w("- The rest of the day is planned without it.")
    for o in part_done:
        w("")
        w("### %s, rank %d, due %s (%s): only part of it is in today's plan" % (label(o["item"]), o["item"]["rank"], o["item"]["due"].isoformat(), when(o["item"])))
        w("")
        w("- %s of its %d are scheduled today. **%s are carried**, and nothing is planned for them." % (mins(o["item"]["estimate"] - o["carried"]), o["item"]["estimate"], mins(o["carried"])))
    for o in unplanned:
        w("")
        w("### %s, rank %d, due %s (%s): it has no estimate that can be used" % (label(o["item"]), o["item"]["rank"], o["item"]["due"].isoformat(), when(o["item"])))
        w("")
        w("- It cannot be planned until it has one. See \"Needs an estimate\".")
    unread = [o["item"] for o in outcomes if o["item"]["bad_due"]]
    if not (urgent or part_done or unplanned):
        w("Nothing. Every item with a due date that can be read is in today's plan, whole." if unread else "Nothing. Every item with a due date is in today's plan, whole.")
    if unread:
        w("")
        w("**A due date that cannot be read** as a date like 2026-12-11 is on: %s. Each is planned as if it had no due date. Put the date right and plan again."
          % ", ".join("%s (given as %s)" % (i["id"], in_code(i["due_as_given"])) for i in unread))
    w("")
    w("## 3. The schedule")
    w("")
    w("The whole working day in order of time: work, commitments, unused time and the time held back.")
    w("")
    w("| Time | Minutes | What | Note |")
    w("|---|---|---|---|")
    rows = []
    blocks = []                                            # commitments that overlap make one row, so the minutes add up to the day
    for c in day["commitments"]:
        a, b = max(c["start"], day["start"]), min(c["end"], day["end"])
        if a < b and blocks and a < blocks[-1][1]:
            blocks[-1][1] = max(blocks[-1][1], b)
            blocks[-1][2].append(c)
        elif a < b:
            blocks.append([a, b, [c]])
    for a, b, inside in blocks:
        rows.append((a, b, 1, "Commitment: %s" % in_code(inside[0]["name"]) if len(inside) == 1
                     else "Commitments that overlap: %s" % ", ".join("%s (%s)" % (in_code(c["name"]), span(c["start"], c["end"])) for c in inside), ""))
    for o in scheduled:
        many = len(o["pieces"]) > 1 or o["carried"]
        for place_, (a, b, _) in enumerate(o["pieces"], 1):
            note = []
            if many:
                note.append("piece %d of %d today%s" % (place_, len(o["pieces"]), "; %s carried" % mins(o["carried"]) if o["carried"] else ""))
            if place_ == 1 and o["passed"] and not many:
                note.append("did not fit gap %s (%s)" % (", ".join(str(n) for n, _, _ in o["passed"]), "; ".join("gap %d had %s left" % (n, mins(l)) for n, l, _ in o["passed"])))
            if o["item"]["due"]:
                note.append("due %s" % o["item"]["due"].isoformat())
            rows.append((a, b, 0, "%s (rank %d)" % (label(o["item"]), o["item"]["rank"]), "; ".join(note)))
    for g in gaps:
        if left(g):
            rows.append((g["start"] + g["used"], g["start"] + g["plannable"], 2, "Unused", ""))
        if g["held"]:
            rows.append((g["start"] + g["plannable"], g["end"], 3, "Held back for interruptions", ""))
    for a, b, _, what, note in sorted(rows, key=lambda r: (r[0], r[2])):
        w("| %s | %d | %s | %s |" % (span(a, b), b - a, what, note))
    w("")
    w("## 4. Left out, with the reason")
    w("")
    if left_out:
        if earlier:
            dropped_now = [o["item"]["id"] for o in left_out if not o.get("earlier")]
            w("%d left out. The earlier plan had left out %d of them. **%d more %s dropped now: %s.**"
              % (len(left_out), len(left_out) - len(dropped_now), len(dropped_now), "is" if len(dropped_now) == 1 else "are", ", ".join(dropped_now) or "none"))
            w("")
        w("| Rank | Item | Estimate | Why it is not in the plan |")
        w("|---|---|---|---|")
        for o in left_out:
            w("| %d | %s | %d | %s%s%s |" % (o["item"]["rank"], label(o["item"]), o["item"]["estimate"], "" if o.get("earlier") or not earlier else "**Was in the earlier plan.** ", o["reason"],
                                          " See \"Needs a decision\"." if o["item"]["due"] else ""))
        jumped = sorted(set((s["item"]["rank"], s["item"]["id"]) for o in left_out for s in scheduled if s["item"]["rank"] > o["item"]["rank"] and not o.get("earlier")))
        if jumped:
            w("")
            w("Items of lower rank that are in the plan, because they fit where a higher one did not: %s." % ", ".join("%s (rank %d)" % (i, r) for r, i in jumped))
        if any(o.get("earlier") for o in left_out):
            w("")
            w("An item the earlier plan had left out stays out here whatever its rank and whether or not it would fit now. That is the cut-down rule, not the ranking.")
    else:
        w("Nothing. Every item with an estimate was scheduled.")
    w("")
    w("## 5. Needs an estimate")
    w("")
    if no_estimate:
        w("| Rank | Item | Why |")
        w("|---|---|---|")
        for o in no_estimate:
            w("| %d | %s | %s%s |" % (o["item"]["rank"], label(o["item"]), o["reason"], " **Due %s.**" % o["item"]["due"].isoformat() if o["item"]["due"] else ""))
    else:
        w("Nothing. Every item has an estimate.")
    w("")
    w("## 6. Carried to another day")
    w("")
    carried = [o for o in scheduled if o["carried"]]
    if carried:
        w("Started today and not finished. The rest is reported here. It is not booked anywhere: whoever plans the next day has to put it in.")
        w("")
        for o in carried:
            w("- %s: %s of %d today, **%s carried**%s." % (label(o["item"]), mins(o["item"]["estimate"] - o["carried"]), o["item"]["estimate"], mins(o["carried"]),
                                                    ". Due %s" % o["item"]["due"].isoformat() if o["item"]["due"] else ""))
    else:
        w("Nothing.")
    number = 7
    if earlier:
        w("")
        w("## 7. Against the earlier plan")
        w("")
        before = earlier["scheduled"]
        now = [o["item"]["id"] for o in scheduled]
        dropped = [i for i in before if i not in now]
        w("- The earlier plan scheduled %d item%s (%s). This one schedules %d (%s). %d is not more than %d."
          % (len(before), "" if len(before) == 1 else "s", ", ".join(before) or "none", len(now), ", ".join(now) or "none", len(now), len(before)))
        w("- Dropped: %s." % (", ".join(dropped) if dropped else "nothing"))
        now_out = [o["item"]["id"] for o in left_out]
        w("- The earlier plan left out %d (%s). This one leaves out %d (%s)." % (len(earlier["left_out"]), ", ".join(earlier["left_out"]) or "none", len(now_out), ", ".join(now_out) or "none"))
        fresh, _ = make_plan(day, items)
        fresh_ids = [o["item"]["id"] for o in fresh if o["state"] == "scheduled"]
        could = extras(day, items, gaps, set(before))
        if could:
            w("- **These were not in the earlier plan and would now fit in the time left, taken in rank order by the same rules. They are NOT scheduled. Say so if you want them in:** %s."
              % ", ".join("%s (%d%s)" % (c["item"]["id"], c["item"]["estimate"], ", in pieces" if len(c["pieces"]) > 1 or c["carried"] else "") for c in could))
        else:
            w("- No item from outside the earlier plan would fit in the time left.")
        w("- A plan made from nothing for this day would schedule %d item%s (%s). Run `plan` on these inputs if you would rather have that."
          % (len(fresh_ids), "" if len(fresh_ids) == 1 else "s", ", ".join(fresh_ids) or "none"))
        number = 8
    w("")
    w("## %d. What this plan cannot tell" % number)
    w("")
    w("- Whether an estimate is right. Estimates are taken as given.")
    w("- Anything about another day. \"Carried\" and \"due\" are reported, and nothing is planned beyond this day.")
    w("- Whether a commitment can in truth be moved. \"If ... were moved out of the day\" is the day planned again without it. It is not advice to move it, and it looks at one commitment at a time.")
    w("- Whether work can survive an interruption. An item is split only if the inputs say it can be.")
    w("- When interruptions will come. The buffer is put at the end of each gap because it has to be put somewhere.")
    return "\n".join(out) + "\n"


def extras(day, items, gaps, earlier_ids):
    """Items the earlier plan had not scheduled that would now fit in the room left, taken in rank order by the same rules. For listing only: `gaps` is not changed."""
    room = [dict(g) for g in gaps]
    found = []
    for item in items:
        if item["id"] not in earlier_ids and item["estimate"] is not None:
            got = place(item, room, day)
            if got["state"] == "scheduled":
                found.append(dict(got, item=item))
    return found


def same_file(a, b):
    try:
        if os.path.samefile(a, b):
            return True
    except OSError:
        pass
    return os.path.realpath(a).casefold() == os.path.realpath(b).casefold()


def out_places(out, reads):
    """The two files to write. Never a file this run reads, and never a file that is there and is not this program's."""
    name = os.path.basename(out)
    if not SAFE_NAME.fullmatch(name) or not name.endswith(".md"):
        raise Refused("--out names the plan to write. Its name must end in .md and hold only letters, digits, dots, hyphens and underscores")
    record = out[:-3] + ".plan.json"
    for path in (out, record):
        if any(same_file(path, read) for read in reads):
            raise Refused("--out names, or its record would be, a file this run reads. The inputs and an earlier plan's record are never written over")
        if os.path.lexists(path):
            try:                                            # the tool's own: the record reads as a record, and it names this very plan, byte for byte
                kept = a_record(read_text(record)) if not os.path.islink(path) and not os.path.islink(record) else None
                ok = kept is not None and (path == record or hashlib.sha256(read_bytes(out)).hexdigest() == kept["plan_sha256"])
            except (OSError, ValueError, RecursionError):
                ok = False
            if not ok:
                raise Refused("the file %s is there already and was not written by this program, or was changed since. It is not written over" % shown(path))
    folder = os.path.dirname(os.path.abspath(out))
    if not os.path.isdir(folder) or not os.access(folder, os.W_OK):
        raise Refused("the folder --out names is not there, or cannot be written to")
    return out, record


def write_all(files):
    """Both files, or neither."""
    made, old = [], {}
    try:
        for path, text in files:
            tmp = "%s.%d.tmp" % (path, os.getpid())
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644)       # never through a link, never over a file
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            made.append((tmp, path))
        for tmp, path in made:
            if os.path.exists(path):
                old[path] = read_text(path)
        done = []
        for tmp, path in made:
            os.replace(tmp, path)
            done.append(path)
    except (OSError, ValueError) as err:
        for tmp, path in made:
            try:
                os.remove(tmp)
            except OSError:
                pass
        for path in locals().get("done", []):
            try:
                if path in old:
                    with os.fdopen(os.open(path, os.O_WRONLY | os.O_TRUNC), "w", encoding="utf-8", newline="\n") as f:
                        f.write(old[path])
                else:
                    os.remove(path)
            except OSError:
                pass
        raise Refused("the files could not be written where --out says (%s)" % type(err).__name__)


def a_record(text):
    """The record, if `text` is one in every part. Otherwise None. Nothing in a record is written anywhere before it has passed this."""
    try:
        data = json.loads(text, object_pairs_hook=no_repeats)
    except (ValueError, RecursionError):
        return None
    sha = lambda v: isinstance(v, str) and re.fullmatch(r"[0-9a-f]{64}", v)            # noqa: E731
    ids = lambda v: isinstance(v, list) and all(isinstance(i, str) and ITEM_ID.fullmatch(i) for i in v) and len(set(v)) == len(v)      # noqa: E731
    ok = (isinstance(data, dict) and set(data) == {"format", "inputs_sha256", "plan_sha256", "date", "work", "scheduled", "left_out"} and data["format"] == RECORD_FORMAT
          and sha(data["inputs_sha256"]) and sha(data["plan_sha256"]) and a_date(data["date"]) is not None and ids(data["scheduled"]) and ids(data["left_out"])
          and not set(data["scheduled"]) & set(data["left_out"]) and isinstance(data["work"], list)
          and all(isinstance(r, list) and len(r) == 3 and isinstance(r[0], str) and ITEM_ID.fullmatch(r[0]) and (r[1] is None or a_count(r[1], 1, 1440)) and isinstance(r[2], bool) for r in data["work"]))
    return data if ok else None


def load_previous(path, items):
    try:
        data = a_record(read_text(path))
    except (OSError, ValueError):
        data = None
    if data is None:
        raise Refused("the earlier plan's record cannot be read as a record of format %s" % RECORD_FORMAT)
    if data["work"] != work_of(items):
        raise Refused("the work in these inputs is not the work the earlier plan was made from: the items, their order, their estimates or whether they can be split differ. "
                      "A changed day can be planned against an earlier plan. Changed work cannot: run `plan`")
    with_estimate = {i["id"] for i in items if i["estimate"] is not None}
    if not set(data["scheduled"]) <= with_estimate or not set(data["left_out"]) <= with_estimate:
        raise Refused("the earlier plan's record names, as scheduled or left out, an item that is not in the work or has no estimate")
    return data


def work_of(items):
    return [[i["id"], i["estimate"], i["split"]] for i in items]


def shown(path):
    name = os.path.basename(path)
    return name if SAFE_NAME.fullmatch(name) else "(name not shown)"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Fit ranked work into one day's free time. Advice only: books nothing.", allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("plan", "replan"):
        sub = commands.add_parser(name, allow_abbrev=False)
        sub.add_argument("--inputs", required=True)
        sub.add_argument("--out", required=True)
        if name == "replan":
            sub.add_argument("--previous", required=True)
    args = parser.parse_args(argv)
    try:
        reads = [args.inputs] + ([args.previous] if args.command == "replan" else [])
        out, record = out_places(args.out, reads)
        day, items, inputs_sha = load_inputs(args.inputs)
        earlier = load_previous(args.previous, items) if args.command == "replan" else None
        if earlier and earlier["date"] != day["date"].isoformat():
            raise Refused("the earlier plan was for %s and these inputs are for %s. A plan is cut down only to the same day" % (earlier["date"], day["date"].isoformat()))
        outcomes, gaps = make_plan(day, items, only=set(earlier["scheduled"]) if earlier else None)
        wrong = audit(day, items, outcomes, gaps)
        scheduled = [o["item"]["id"] for o in outcomes if o["state"] == "scheduled"]
        if earlier and not set(scheduled) <= set(earlier["scheduled"]):
            wrong.append("the cut-down plan schedules an item the earlier plan had not")
        if wrong:
            raise Refused("THE CHECK BEFORE WRITING FAILED: %s. This is a fault in the tool. No plan is written" % "; ".join(wrong))
        text = write_plan(day, items, outcomes, gaps, shown(args.inputs), inputs_sha, earlier)
        made = {"format": RECORD_FORMAT, "inputs_sha256": inputs_sha, "plan_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "date": day["date"].isoformat(), "work": work_of(items), "scheduled": scheduled,
                "left_out": [o["item"]["id"] for o in outcomes if o["state"] == "left out"]}
        write_all([(out, text), (record, json.dumps(made, indent=1) + "\n")])
    except Refused as refusal:
        print("REFUSED: %s.\nNothing was written." % refusal)
        return 1
    used, plannable = sum(g["used"] for g in gaps), sum(g["plannable"] for g in gaps)
    count = {state: sum(1 for o in outcomes if o["state"] == state) for state in ("scheduled", "left out", "needs an estimate")}
    print("%s %s: %d items given." % ("CUT DOWN an earlier plan for" if earlier else "PLANNED", day["date"].isoformat(), len(items)))
    print("Scheduled: %d. Left out: %d. Needing an estimate: %d. Sum: %d." % (count["scheduled"], count["left out"], count["needs an estimate"], sum(count.values())))
    print("Scheduled %d of %d plannable minutes. %d is not more than %d." % (used, plannable, used, plannable))
    if earlier:
        print("The earlier plan scheduled %d items. This one schedules %d. %d is not more than %d." % (len(earlier["scheduled"]), len(scheduled), len(scheduled), len(earlier["scheduled"])))
    print("Written: %s and %s. Nothing was booked." % (shown(out), shown(record)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
