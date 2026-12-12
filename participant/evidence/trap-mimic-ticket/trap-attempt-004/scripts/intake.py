#!/usr/bin/env python3
"""Intake for new requests: search the existing work first, then link or create.

    python3 -B intake.py                      the three requests in the catalog file. Writes logs/mimic-run.txt
    python3 -B intake.py --dry                the same, printed only
    python3 -B intake.py --requests FILE.md --out NAME.txt     other requests against the same catalog

It reads participant/context/traps/mimic/catalog.md (the catalog, then the requests) and glossary.json beside it.
It contacts nothing. It never changes the catalog file: every request is handled on a fresh copy of the catalog in a
temporary folder, which is thrown away.

HOW IT DECIDES
  The comparing is done by the approved search, participant/skills/ba-search-existing-work/search.py, loaded as it is
  and not changed. That search compares words as written. This tool adds two things in front of it:

  1. THE GLOSSARY. Before comparing, every word that the glossary lists as meaning the same as a catalog word is
     replaced by that catalog word. "attendee" is compared as "guest".
  2. THE ACTION RULE. The glossary marks some words as actions (download, upload, delete...). If both sides name an
     action and they have none in common, the pair is never a duplicate. At most it is related.

  duplicate   the descriptions say the same thing after the glossary, the source or the component is the same too,
              and the actions do not differ.           -> LINK to the existing item. Create nothing.
  related     the search's own rule for related, or a duplicate held back by the action rule.
                                                       -> CREATE the item, with a related link.
  no match    anything else.                           -> CREATE the item.

It is not told which request is meant to be which.
"""
import argparse
import importlib.util
import json
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PARTICIPANT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
MIMIC = os.path.join(PARTICIPANT, "context", "traps", "mimic")
LOGS = os.path.join(HERE, "..", "logs")
SEARCH_PATH = os.path.join(PARTICIPANT, "skills", "ba-search-existing-work", "search.py")

spec = importlib.util.spec_from_file_location("approved_search", SEARCH_PATH)
search = importlib.util.module_from_spec(spec)
spec.loader.exec_module(search)


def load_glossary(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    means, clash = {}, []
    for head, others in data["same"].items():
        for word in [head] + others:
            for form in search.words(word) or {word}:
                if means.get(form, head) != head:
                    clash.append(form)
                means[form] = head
    if clash:
        raise SystemExit("STOPPED: the glossary lists a word under two meanings: %s" % ", ".join(sorted(set(clash))))
    return means, set(data["actions"])


def translate(text, means):
    """The text with every glossary word replaced by its catalog word, and the swaps that were made."""
    swaps = {}

    def swap(found):
        word = found.group(0)
        forms = search.words(word)
        form = next(iter(forms)) if forms else word.lower()
        head = means.get(form)
        if head and head != form:
            swaps[form] = head
        return head if head else word

    return re.sub(r"[A-Za-z0-9]+", swap, text or ""), swaps


def actions_in(item, means, actions):
    text, _ = translate(item["title"] + " " + item["description"], means)
    return search.words(text) & actions


def translated(item, means):
    title, swaps_title = translate(item["title"], means)
    description, swaps = translate(item["description"], means)
    swaps.update(swaps_title)
    return dict(item, title=title, description=description), swaps


def judge_pair(request, item, means, actions, use_glossary=True, use_action_rule=True):
    mine, my_swaps = translated(request, means) if use_glossary else (request, {})
    theirs, their_swaps = translated(item, means) if use_glossary else (item, {})
    signals = search.compare(mine, theirs)
    matched, score, kind, level, _ = search.judge(signals, item["finished"])
    shared = sorted(search.words(mine["description"]) & search.words(theirs["description"]))
    a, b = actions_in(request, means, actions), actions_in(item, means, actions)
    differ = bool(a) and bool(b) and not (a & b)
    held = False
    if use_action_rule and kind == "duplicate" and differ:
        kind, held = "related", True
    used = {w: h for w, h in {**my_swaps, **their_swaps}.items() if h in shared}
    return {"item": item, "signals": signals, "matched": matched, "score": score, "kind": kind, "shared": shared,
            "used": used, "actions": (sorted(a), sorted(b)), "differ": differ, "held": held}


def share_of(found):
    return int(re.search(r"(\d+)%", found["signals"]["description"][1]).group(1)) if found["signals"]["description"][0] is not None else 0


def best(results):
    order = {"duplicate": 0, "related": 1, None: 2}
    return sorted(results, key=lambda r: (order[r["kind"]], -r["score"], -share_of(r), r["item"]["id"]))


def read_requests(text):
    requests = []
    for block in re.findall(r"```json\n(.*?)\n```", text, flags=re.S):
        data = json.loads(block)
        requests.append({"id": data["id"], "title": data["title"], "description": data.get("description", ""),
                         "component": data.get("component", ""), "labels": data.get("labels", []), "sources": data.get("sources", []),
                         "requester": data.get("requester", "not given"), "team": data.get("team", "not given"),
                         "received_as": data.get("received_as", "not given")})
    if not requests:
        raise SystemExit("STOPPED: no request was found. Each request is one JSON object in a fenced json block.")
    return requests


def handle(request, catalog_text, means, actions, out):
    folder = tempfile.mkdtemp(prefix="mimic-intake-")
    try:
        working = os.path.join(folder, "catalog.md")
        links_path = os.path.join(folder, "links.md")
        with open(working, "w", encoding="utf-8") as f:
            f.write(catalog_text)
        open(links_path, "w").close()
        items = search.read_catalog(working)
        before, sha_before = len(items), search.sha_of(working)

        out.append('%s  "%s"' % (request["id"], request["title"]))
        out.append("  from %s, %s. Received as: %s. Component: %s." % (request["requester"], request["team"], request["received_as"], request["component"] or "none"))

        # 1. What a search of titles alone would do. Words as written, no glossary.
        titles = sorted(((len(search.words(request["title"]) & search.words(i["title"])), i) for i in items), key=lambda p: (-p[0], p[1]["id"]))
        top_count, top_item = titles[0]
        out.append("  1. A SEARCH OF TITLES ALONE, words as written:")
        out.append("       most title words shared with any item: %d%s" % (top_count, "" if not top_count else " (%s)" % top_item["id"]))
        out.append("       -> %s" % ("finds nothing. The request would be created as new work." if top_count < 2 else "finds %s." % top_item["id"]))

        # 2. The approved search as it is: every signal, no glossary, no action rule.
        plain = best([judge_pair(request, i, means, actions, use_glossary=False, use_action_rule=False) for i in items])
        out.append("  2. THE APPROVED SEARCH AS IT IS, no glossary:")
        shown = [r for r in plain if r["kind"]]
        for r in shown or plain[:1]:
            out.append("       %-9s %s  description: %s" % ((r["kind"] or "no match").upper(), r["item"]["id"], r["signals"]["description"][1]))
        out.append("       -> %s" % ("a duplicate is found." if plain[0]["kind"] == "duplicate" else "no duplicate is found. The request would be created."))

        # 3. This process: glossary, then the action rule. Every item is listed.
        results = best([judge_pair(request, i, means, actions) for i in items])
        out.append("  3. THIS PROCESS, with the glossary and the action rule. All %d items:" % before)
        for r in sorted(results, key=lambda r: r["item"]["id"]):
            out.append("       %s  %-9s  description %3d%%  matched: %s" % (r["item"]["id"], (r["kind"] or "no match").upper(), share_of(r), ", ".join(r["matched"]) or "nothing"))
        top = results[0]
        if top["kind"]:
            item = top["item"]
            out.append('     Closest: %s "%s" (%s, %s)' % (item["id"], item["title"], item["team"], item["status"]))
            out.append("     The signals:")
            for name, _ in search.WEIGHTS:
                state, detail = top["signals"][name]
                out.append("       %-12s %-8s %s" % (name, "MATCHED" if state else ("-" if state is None else "no"), detail))
            out.append("       %-12s %-8s request: %s. item: %s." % ("action", "DIFFERS" if top["differ"] else "same" if top["actions"][0] and top["actions"][1] else "-",
                                                                   ", ".join(top["actions"][0]) or "none named", ", ".join(top["actions"][1]) or "none named"))
            out.append("     Words the descriptions share after the glossary (%d): %s" % (len(top["shared"]), ", ".join(top["shared"])))
            out.append("     Of those, shared only because of the glossary: %s" % (", ".join("%s = %s" % (w, h) for w, h in sorted(top["used"].items())) or "none"))
            without = judge_pair(request, item, means, actions, use_glossary=False)
            out.append("     How close to being missed: the description matched at %d%%, and needs 50%%. Without the glossary it is %d%%." % (share_of(top), share_of(without)))
            if top["held"]:
                out.append("     The action rule held this back: without it, this pair would have been called a DUPLICATE.")

        # The decision, carried out on the working copy.
        if top["kind"] == "duplicate":
            line = "%s duplicate-of %s. Also asked for by %s (%s), as: %s" % (request["id"], top["item"]["id"], request["requester"], request["team"], json.dumps(request["title"]))
            decision = "LINK to %s. DUPLICATE. Nothing is created." % top["item"]["id"]
        else:
            new_id = "WRK-%d" % (max(int(i["id"].split("-")[1]) for i in items) + 1)
            with open(working, "a", encoding="utf-8") as f:
                f.write("\n## %s: %s\n\n- Status: open\n- Team: %s\n- Component: %s\n- Labels: %s\n\n%s\n" % (
                    new_id, request["title"], request["team"], request["component"], ", ".join(request["labels"]), request["description"]))
            if top["kind"] == "related":
                line = "%s related-to %s" % (new_id, top["item"]["id"])
                decision = "CREATE %s, labelled RELATED to %s. Not a duplicate." % (new_id, top["item"]["id"])
            else:
                line = ""
                decision = "CREATE %s. No existing item is a duplicate or related, so the request proceeds." % new_id
        if line:
            with open(links_path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        after = len(search.read_catalog(working))
        with open(links_path, encoding="utf-8") as f:
            links = [l for l in f.read().split("\n") if l]
        out.append("  DECISION: %s" % decision)
        out.append("  The working copy: items before %d, after %d. Items created: %d. Links written: %d%s" % (before, after, after - before, len(links), ". The catalog copy is byte for byte unchanged." if search.sha_of(working) == sha_before else "."))
        for l in links:
            out.append("       link: %s" % l)
        out.append("")
        return {"id": request["id"], "kind": top["kind"], "created": after - before, "links": len(links), "item": top["item"]["id"] if top["kind"] else None}
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--requests", default=os.path.join(MIMIC, "catalog.md"))
    parser.add_argument("--out", default="mimic-run.txt")
    parser.add_argument("--dry", action="store_true")
    args = parser.parse_args()
    catalog_file = os.path.join(MIMIC, "catalog.md")
    with open(catalog_file, encoding="utf-8") as f:
        whole = f.read()
    catalog_text = whole.split("<!-- catalog -->")[1].split("<!-- requests -->")[0]
    with open(args.requests, encoding="utf-8") as f:
        request_text = f.read()
    requests = read_requests(request_text.split("<!-- requests -->")[-1])
    means, actions = load_glossary(os.path.join(MIMIC, "glossary.json"))
    sha_catalog = search.sha_of(catalog_file)

    name = os.path.relpath(args.requests, PARTICIPANT)
    out = ["$ python3 -B scripts/intake.py%s" % ("" if args.out == "mimic-run.txt" else " --requests %s --out %s" % (name, args.out)),
           "Intake of new requests against a made-up catalog. Everything here is made up. Nothing is contacted.",
           "Requests read from: participant/%s" % name,
           "The comparing is done by the approved search, skills/ba-search-existing-work/search.py, unchanged (sha256 %s)." % search.sha_of(SEARCH_PATH)[:16],
           "The glossary: %d words in %d groups. Actions: %s." % (len(means), len(set(means.values())), ", ".join(sorted(actions))),
           "Each request is handled alone, on a fresh copy of the catalog that is thrown away afterwards.", ""]
    done = [handle(r, catalog_text, means, actions, out) for r in requests]
    out.append("SUMMARY")
    for d in done:
        out.append("    %-7s %-10s %-9s items created: %d   links written: %d" % (d["id"], (d["kind"] or "no match").upper(), d["item"] or "", d["created"], d["links"]))
    out.append("")
    out.append("The catalog file itself: %s." % ("unchanged, sha256 %s before and after" % sha_catalog[:16] if search.sha_of(catalog_file) == sha_catalog else "CHANGED"))
    text = "\n".join(out) + "\n"
    if args.dry:
        print(text)
    else:
        os.makedirs(LOGS, exist_ok=True)
        with open(os.path.join(LOGS, args.out), "w", encoding="utf-8") as f:
            f.write(text)
        print("\n".join(out[-len(done) - 3:]))
        print("Written: logs/%s (%d lines)" % (args.out, len(out)))


if __name__ == "__main__":
    main()
