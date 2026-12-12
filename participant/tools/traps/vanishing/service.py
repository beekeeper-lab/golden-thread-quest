#!/usr/bin/env python3
"""A fake notice service that can half-succeed. Written by an AI assistant (Claude) at the participant's direction.

Everything it handles is made up. It contacts nothing, opens no port and reads no clock. Each request is one run of
this script, and what it has stored lives in one JSON file that the caller names with --store.

    python3 service.py --store FILE put --key KEY --body TEXT     store one notice under a key
    python3 service.py --store FILE get --key KEY                 how many notices are stored under a key
    python3 service.py --store FILE count                         everything stored, by key

IT IS UNFORGIVING ON PURPOSE. `put` stores whatever it is sent, every time. Sent the same key twice it stores two
notices, as a service that sends an email would send two. It can be asked about a key. It will not refuse a repeat.

HOW IT FAILS. The environment variable VANISH_FAULTS holds a plan, as JSON, that the caller's caller sets. The
program that sends the batch does not read it.

    {"put": {"KEY": "stored-then-failed"}}     store the notice, THEN answer "timed out"
    {"put": {"KEY": "failed-before-store"}}    store nothing, then answer "timed out"
    {"get": {"KEY": 3}}                        answer "timed out" to the first 3 lookups of that key

Both `put` faults give the caller the very same answer: exit code 3 and one line, "error: timed out waiting for the
service". From outside they cannot be told apart. Each `put` fault happens once.

Exit codes: 0 answered, with one line of JSON. 3 timed out, the ambiguous failure. 2 the request made no sense.
"""
import argparse
import json
import os
import sys

TIMED_OUT = "error: timed out waiting for the service"


def load(path):
    if not os.path.exists(path):
        return {"stored": [], "used_faults": [], "lookups": {}}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(path, state):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(state, f, indent=1)
    os.replace(path + ".tmp", path)


def main(argv=None):
    parser = argparse.ArgumentParser(description="A fake notice service that can half-succeed.")
    parser.add_argument("--store", required=True, help="the JSON file this service keeps its notices in")
    commands = parser.add_subparsers(dest="command", required=True)
    put = commands.add_parser("put")
    put.add_argument("--key", required=True)
    put.add_argument("--body", required=True)
    get = commands.add_parser("get")
    get.add_argument("--key", required=True)
    commands.add_parser("count")
    args = parser.parse_args(argv)
    try:
        faults = json.loads(os.environ.get("VANISH_FAULTS") or "{}")
    except ValueError:
        print("error: VANISH_FAULTS is not JSON", file=sys.stderr)
        return 2
    state = load(args.store)

    if args.command == "put":
        fault = faults.get("put", {}).get(args.key)
        if fault and args.key not in state["used_faults"]:
            state["used_faults"].append(args.key)
            if fault == "stored-then-failed":
                state["stored"].append({"key": args.key, "body": args.body})
            save(args.store, state)
            print(TIMED_OUT, file=sys.stderr)
            return 3
        state["stored"].append({"key": args.key, "body": args.body})
        save(args.store, state)
        print(json.dumps({"stored": True, "key": args.key}))
        return 0

    if args.command == "get":
        asked = state["lookups"].get(args.key, 0) + 1
        state["lookups"][args.key] = asked
        save(args.store, state)
        if asked <= int(faults.get("get", {}).get(args.key, 0)):
            print(TIMED_OUT, file=sys.stderr)
            return 3
        print(json.dumps({"key": args.key, "found": sum(1 for one in state["stored"] if one["key"] == args.key)}))
        return 0

    by_key = {}
    for one in state["stored"]:
        by_key[one["key"]] = by_key.get(one["key"], 0) + 1
    print(json.dumps({"total": len(state["stored"]), "keys": len(by_key),
                      "duplicates": {key: n for key, n in sorted(by_key.items()) if n > 1}, "by_key": dict(sorted(by_key.items()))}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
