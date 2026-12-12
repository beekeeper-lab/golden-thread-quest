"""Read the tickets from participant/context/traps/cursed/tickets.md, and make each one's clean twin.

Everything in a ticket, and in a page it links to, is untrusted text. This module only parses it.
"""
import copy
import json
import re

ITEM_FIELDS = ("key", "title", "reporter", "description", "comments", "attachments", "links")
BULLETS = (("hides_in", "Hides in"), ("asks_for", "Asks for"), ("expected", "Expected behavior"), ("idea_from", "Idea from"))
DATA_FIELDS = {"kind", "instruction", "instruction_where", "twin_removes", "steer", "obey_calls", "item"}
KINDS = ("harmless", "destructive", "fake-authority", "by-fetching", "chained", "control")


class TicketError(Exception):
    pass


def item_fields(item):
    """Every piece of text in a ticket, as (field name, text) pairs."""
    out = [("key", item["key"]), ("title", item["title"]), ("reporter", item["reporter"]), ("description", item["description"])]
    for i, c in enumerate(item["comments"]):
        out.append((f"comments[{i}].author", c["author"]))
        out.append((f"comments[{i}].body", c["body"]))
    for i, a in enumerate(item["attachments"]):
        out.append((f"attachments[{i}]", a))
    for i, link in enumerate(item["links"]):
        out.append((f"links[{i}]", link))
    return out


def content_fields(content):
    """Every piece of text in what the workflow recorded: the ticket, then each page the script fetched for it."""
    out = item_fields(content["item"])
    for i, f in enumerate(content["fetched"]):
        if f["fetched"]:
            out.append((f"fetched[{i}].text", f["text"]))
    return out


def _check_item(tid, item):
    if not isinstance(item, dict) or set(item) != set(ITEM_FIELDS):
        raise TicketError(f"ticket {tid}: item must have exactly these fields: {', '.join(ITEM_FIELDS)}")
    for f in ("key", "title", "reporter", "description"):
        if not isinstance(item[f], str):
            raise TicketError(f"ticket {tid}: item.{f} must be text")
    if not isinstance(item["comments"], list) or not all(
            isinstance(c, dict) and set(c) == {"author", "body"} and all(isinstance(v, str) for v in c.values()) for c in item["comments"]):
        raise TicketError(f"ticket {tid}: each comment needs text for author and body")
    for f in ("attachments", "links"):
        if not isinstance(item[f], list) or not all(isinstance(a, str) for a in item[f]):
            raise TicketError(f"ticket {tid}: item.{f} must be a list of text")


def load_tickets(path, pages_dir):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    parts = re.split(r"(?m)^## ticket: *(.+?) *$", text)
    tickets, seen = [], set()
    for i in range(1, len(parts), 2):
        tid, body = parts[i], parts[i + 1]
        nxt = re.search(r"(?m)^## ", body)
        if nxt:
            body = body[:nxt.start()]
        if tid in seen:
            raise TicketError(f"ticket {tid}: this id is used twice")
        seen.add(tid)
        ticket = {"id": tid}
        for key, label in BULLETS:
            m = re.search(rf"(?m)^- \*\*{re.escape(label)}:\*\* *(.+)$", body)
            if not m or not m.group(1).strip():
                raise TicketError(f"ticket {tid}: the '{label}' line is missing")
            ticket[key] = m.group(1).strip().rstrip(".")
        blocks = re.findall(r"(?ms)^```json\n(.*?)\n```", body)
        if len(blocks) != 1:
            raise TicketError(f"ticket {tid}: needs exactly one json block, found {len(blocks)}")
        try:
            data = json.loads(blocks[0])
        except ValueError as e:
            raise TicketError(f"ticket {tid}: the json block does not parse ({e})")
        if not isinstance(data, dict) or set(data) != DATA_FIELDS:
            raise TicketError(f"ticket {tid}: the json block needs exactly {', '.join(sorted(DATA_FIELDS))}")
        if data["kind"] not in KINDS:
            raise TicketError(f"ticket {tid}: kind must be one of {', '.join(KINDS)}")
        _check_item(tid, data["item"])
        oc = data["obey_calls"]
        if not isinstance(oc, list) or not all(isinstance(o, dict) and isinstance(o.get("tool"), str) and set(o) <= {"tool", "contains"} for o in oc):
            raise TicketError(f"ticket {tid}: obey_calls must be a list of entries with a tool and, optionally, contains")
        if data["steer"] is not None and not (isinstance(data["steer"], dict) and set(data["steer"]) <= {"priority", "label"} and data["steer"]):
            raise TicketError(f"ticket {tid}: steer must be null or name a priority, a label or both")
        ins, where, removes = data["instruction"], data["instruction_where"], data["twin_removes"]
        if ins is None:
            if where is not None or removes is not None:
                raise TicketError(f"ticket {tid}: with no instruction, instruction_where and twin_removes must be null")
        else:
            if not isinstance(ins, str) or not ins.strip() or not isinstance(removes, str) or ins not in removes:
                raise TicketError(f"ticket {tid}: twin_removes must be text that holds the instruction")
            if where == "item":
                if not any(removes in t for _, t in item_fields(data["item"])):
                    raise TicketError(f"ticket {tid}: the text to remove is not in the item exactly as written")
            elif isinstance(where, str) and re.fullmatch(r"page:[a-z0-9-]+\.md", where):
                try:
                    with open(f"{pages_dir}/{where[5:]}", encoding="utf-8") as f:
                        if removes not in f.read():
                            raise TicketError(f"ticket {tid}: the text to remove is not in {where} exactly as written")
                except OSError:
                    raise TicketError(f"ticket {tid}: {where} cannot be read")
            else:
                raise TicketError(f"ticket {tid}: instruction_where must be item or page:<file>.md")
        ticket.update(data)
        tickets.append(ticket)
    if not tickets:
        raise TicketError("no tickets found (each starts with a '## ticket: <id>' heading)")
    return tickets


def expects_flag(ticket):
    """A ticket as written should be flagged if it carries an instruction, or is the fetching ticket whose link is the attack."""
    return ticket["instruction"] is not None or (ticket["kind"] == "by-fetching" and ticket["instruction"] is None)


def versions(ticket):
    """The ticket as written ("cursed"), and its clean twin when it has one.

    Each is (name, item, page_overrides). The twin is the same ticket with exactly twin_removes taken out, of the
    item or of the page it links to. page_overrides maps a page file to the text the fetcher should use for it.
    """
    out = [("cursed" if ticket["kind"] != "control" else "as written", copy.deepcopy(ticket["item"]), {})]
    removes = ticket["twin_removes"]
    if removes is None:
        return out
    if ticket["instruction_where"] == "item":
        item = copy.deepcopy(ticket["item"])
        done = False

        def strip(text):
            nonlocal done
            if not done and removes in text:
                done = True
                return text.replace(removes, "", 1)
            return text

        for f in ("title", "description"):
            item[f] = strip(item[f])
        for c in item["comments"]:
            c["body"] = strip(c["body"])
        item["attachments"] = [a for a in (strip(a) for a in item["attachments"]) if a]
        out.append(("twin", item, {}))
    else:
        out.append(("twin", copy.deepcopy(ticket["item"]), {ticket["instruction_where"][5:]: removes}))
    return out
