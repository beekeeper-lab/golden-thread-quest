#!/usr/bin/env python3
"""Send a batch to the fake notice service, and resume it, without repeating or losing an item.

Written by an AI assistant (Claude) at the participant's direction. It talks only to service.py, beside this file.

    python3 batch_sender.py send     --batch FILE --store FILE --journal FILE
    python3 batch_sender.py resume   --batch FILE --store FILE --journal FILE
    python3 batch_sender.py careless --batch FILE --store FILE              the thing NOT to do: send it all again

THE KEY. Every item gets a key made from the item itself: the batch's name, a slash, the customer number. The same
item always has the same key, so the keys can be worked out again from the batch even if the journal is lost.

THREE STATES, NOT TWO. An item is CONFIRMED DONE only when the service answered that it stored it. It is CONFIRMED
NOT DONE when it was never sent, or when the service was asked and holds nothing under its key. Anything else is
UNKNOWN. An unknown item is never sent again and never skipped until the service has been asked about its key.

send     sends the items in order. At the first answer that is not a plain "stored", it stops sending, marks that item
         UNKNOWN, and reports. It never says the batch is complete.
resume   first asks the service about every UNKNOWN key (a lookup changes nothing, so it is tried up to 3 times).
           1 stored   -> it was done. It is not sent again.
           0 stored   -> it was not done. It joins the items to send.
           2 or more  -> a duplicate already exists. Stop and tell a person.
           no answer  -> STOP. Nothing at all is sent, not even the items known to be missing. Tell a person.
         Then it sends only the missing items. Then it asks the service for its count, and says COMPLETE only if the
         service holds exactly one notice for every key in the batch.
         With no journal, every item is treated as UNKNOWN and looked up first.

Exit codes: 0 the service confirms the batch is complete. 1 not complete, with a report. 2 could not run.
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SERVICE = os.path.join(HERE, "service.py")
LOOKUP_TRIES = 3
DONE, NOT_DONE, UNKNOWN = "confirmed done", "confirmed not done", "unknown"


def call(store, *request):
    """One request to the service. Returns (answer or None, what it said). None means no usable answer."""
    result = subprocess.run([sys.executable, "-B", SERVICE, "--store", store, *request], capture_output=True, text=True)
    if result.returncode == 0:
        try:
            return json.loads(result.stdout), result.stdout.strip()
        except ValueError:
            return None, "an answer that is not JSON"
    return None, (result.stderr.strip().split("\n") or ["no message"])[-1] + " (exit code %d)" % result.returncode


def read_batch(path):
    with open(path, encoding="utf-8") as f:
        batch = json.load(f)
    items = [{"key": "%s/%s" % (batch["batch"], one["customer"]), "body": one["notice"]} for one in batch["items"]]
    keys = [one["key"] for one in items]
    if len(set(keys)) != len(keys):
        raise SystemExit("STOPPED: two items in the batch have the same key, so they cannot be told apart. Nothing was sent.")
    return items


def read_journal(path):
    if not path or not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_journal(path, journal):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(journal, f, indent=1)
    os.replace(path + ".tmp", path)


def report(items, journal, say, complete=None, why=None):
    groups = {DONE: [], NOT_DONE: [], UNKNOWN: []}
    for one in items:
        groups[journal[one["key"]]].append(one["key"])
    say("REPORT")
    for name in (DONE, NOT_DONE, UNKNOWN):
        say("  %-19s %2d  %s" % (name + ":", len(groups[name]), ", ".join(key.split("/")[1] for key in groups[name]) or "none"))
    if complete:
        say("  COMPLETE. The service holds exactly one notice for each of the %d keys in the batch." % len(items))
    else:
        say("  NOT COMPLETE. %s" % why)
    return groups


def send_missing(items, journal, args, say):
    """Send, in order, the items known not to be done. Stop at the first answer that is not a plain 'stored'."""
    for one in items:
        if journal[one["key"]] != NOT_DONE:
            continue
        journal[one["key"]] = UNKNOWN            # written down BEFORE the request, so a crash here is not a silent gap
        write_journal(args.journal, journal)
        answer, said = call(args.store, "put", "--key", one["key"], "--body", one["body"])
        if answer and answer.get("stored") is True:
            journal[one["key"]] = DONE
            write_journal(args.journal, journal)
            say("  sent %s  ->  stored" % one["key"])
        else:
            say("  sent %s  ->  NO CLEAR ANSWER: %s" % (one["key"], said))
            say("  Stopped sending. That item may or may not have been stored. It is UNKNOWN, and nothing after it was sent.")
            return False
    return True


def main(argv=None, say=print):
    parser = argparse.ArgumentParser(description="Send a batch to the fake notice service, and resume it safely.")
    parser.add_argument("command", choices=("send", "resume", "careless"))
    parser.add_argument("--batch", required=True)
    parser.add_argument("--store", required=True)
    parser.add_argument("--journal")
    args = parser.parse_args(argv)
    items = read_batch(args.batch)

    if args.command == "careless":
        say("CARELESS RETRY: sending all %d items again, without asking the service anything." % len(items))
        for one in items:
            answer, said = call(args.store, "put", "--key", one["key"], "--body", one["body"])
            say("  sent %s  ->  %s" % (one["key"], "stored" if answer else said))
        return 1
    if not args.journal:
        raise SystemExit("STOPPED: send and resume need --journal")

    if args.command == "send":
        if read_journal(args.journal) is not None:
            raise SystemExit("STOPPED: this batch already has a journal. Use resume, so that nothing is sent twice.")
        journal = {one["key"]: NOT_DONE for one in items}
        write_journal(args.journal, journal)
        say("SEND: %d items, in order." % len(items))
        finished = send_missing(items, journal, args, say)
        report(items, journal, say, why="Every item got a plain answer, but this run does not check the service's count. Run resume to confirm."
               if finished else "One item's outcome is unknown and others were not sent. Run resume: it asks the service before it sends anything.")
        return 1

    journal = read_journal(args.journal)
    if journal is None:
        say("RESUME: there is no journal. Every key is worked out again from the batch and treated as UNKNOWN.")
        journal = {one["key"]: UNKNOWN for one in items}
    else:
        say("RESUME: read the journal.")
    unknown = [one for one in items if journal[one["key"]] == UNKNOWN]
    say("STEP 1. Ask the service about each unknown key before anything is sent. Unknown: %d." % len(unknown))
    sent_before_lookups_done = 0
    for one in unknown:
        answer = None
        for attempt in range(1, LOOKUP_TRIES + 1):
            answer, said = call(args.store, "get", "--key", one["key"])
            say("  asked about %s (try %d of %d)  ->  %s" % (one["key"], attempt, LOOKUP_TRIES, said if answer is None else "found %d" % answer["found"]))
            if answer is not None:
                break
        if answer is None:
            write_journal(args.journal, journal)
            say("  The service could not say whether %s exists. STOPPED. Nothing was sent, not even the items known to be missing." % one["key"])
            say("  Requests that store something, sent in this run: %d." % sent_before_lookups_done)
            report(items, journal, say, why="An unknown item could not be resolved. It was not sent again and not skipped. A person needs to look.")
            return 1
        if answer["found"] == 1:
            journal[one["key"]] = DONE
            say("  %s was already stored. It will NOT be sent again." % one["key"])
        elif answer["found"] == 0:
            journal[one["key"]] = NOT_DONE
            say("  %s is not in the service. It joins the items to send." % one["key"])
        else:
            write_journal(args.journal, journal)
            say("  %s is stored %d times already. STOPPED. Nothing was sent. A person needs to look." % (one["key"], answer["found"]))
            report(items, journal, say, why="The service already holds a duplicate.")
            return 1
        write_journal(args.journal, journal)
    missing = [one["key"] for one in items if journal[one["key"]] == NOT_DONE]
    say("STEP 2. Send only the missing items: %d (%s)." % (len(missing), ", ".join(key.split("/")[1] for key in missing) or "none"))
    if not send_missing(items, journal, args, say):
        report(items, journal, say, why="A request failed again during the resume. Run resume again: it will ask about the new unknown item first.")
        return 1
    say("STEP 3. Ask the service for its own count. The journal is not taken as proof.")
    count, said = call(args.store, "count")
    if count is None:
        say("  the count  ->  %s" % said)
        report(items, journal, say, why="Every item is marked done here, but the service could not confirm its count.")
        return 1
    wanted = sorted(one["key"] for one in items)
    exact = sorted(count["by_key"]) == wanted and not count["duplicates"] and count["total"] == len(items)
    say("  the service holds %d notices under %d keys. Duplicates: %s. The batch has %d items." % (
        count["total"], count["keys"], json.dumps(count["duplicates"]) if count["duplicates"] else "none", len(items)))
    report(items, journal, say, complete=exact, why="The service's count does not match the batch. A person needs to look.")
    return 0 if exact else 1


if __name__ == "__main__":
    sys.exit(main())
