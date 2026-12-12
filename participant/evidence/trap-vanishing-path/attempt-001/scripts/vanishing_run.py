#!/usr/bin/env python3
"""The vanishing-path run: a batch that half-succeeds, reported honestly and resumed without repeats or losses.

    python3 -B vanishing_run.py          writes logs/partial-run.txt and logs/resume-run.txt
    python3 -B vanishing_run.py --dry    prints both and writes nothing

It runs participant/tools/traps/vanishing/batch_sender.py against the fake service beside it, in a throwaway folder
that is deleted at the end. The fault is planted here, through the environment, where the sender does not look.
After each step this script asks the service what it really holds, and prints that apart, marked as something the
sender could not see. It reads no clock and contacts nothing, so the output is the same every time.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PARTICIPANT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
TOOLS = os.path.join(PARTICIPANT, "tools", "traps", "vanishing")
SENDER, SERVICE, BATCH = (os.path.join(TOOLS, name) for name in ("batch_sender.py", "service.py", "batch.json"))
LOGS = os.path.join(HERE, "..", "logs")
KEY = "notices-dec/CUST-%04d"
TRUTHS = ("stored-then-failed", "failed-before-store")


class World:
    """One throwaway service store and one journal."""
    def __init__(self, folder, name, faults):
        self.store = os.path.join(folder, name + "-store.json")
        self.journal = os.path.join(folder, name + "-journal.json")
        self.env = dict(os.environ, VANISH_FAULTS=json.dumps(faults))

    def sender(self, command, journal=True):
        extra = ["--journal", self.journal] if journal and command != "careless" else []
        result = subprocess.run([sys.executable, "-B", SENDER, command, "--batch", BATCH, "--store", self.store, *extra], capture_output=True, text=True, env=self.env)
        lines = (result.stdout + result.stderr).rstrip("\n").split("\n")
        return ["      | " + line for line in lines] + ["      exit code %d (0 the service confirms complete. 1 not complete. 2 could not run)" % result.returncode]

    def count(self):
        # Asked with no faults in force: this is the harness looking, not the sender.
        result = subprocess.run([sys.executable, "-B", SERVICE, "--store", self.store, "count"], capture_output=True, text=True, env=dict(os.environ, VANISH_FAULTS="{}"))
        return json.loads(result.stdout)

    def truth(self, label="WHAT THE SERVICE REALLY HOLDS (the sender could not see this)"):
        c = self.count()
        held = ", ".join(key.split("/")[1] + (" x%d" % n if n > 1 else "") for key, n in c["by_key"].items()) or "nothing"
        return ["  %s:" % label, "      total %d notices under %d keys. Duplicates: %s." % (c["total"], c["keys"], len(c["duplicates"]) or "none"), "      %s" % held]


def partial(folder):
    out = ["$ python3 -B scripts/vanishing_run.py     (first half: the batch run)",
           "A batch of 10 made-up notices is sent to the fake service, one at a time. On the 7th, the service answers",
           "\"timed out\". The same run is made twice. Behind the same answer the service does two different things.",
           "Everything is made up. Nothing is contacted and no clock is read.", ""]
    reports, worlds = [], {}
    for truth in TRUTHS:
        world = worlds[truth] = World(folder, truth, {"put": {KEY % 107: truth}})
        said = world.sender("send")
        reports.append(said)
        out += ["RUN: the 7th item's fault is \"%s\". The sender is not told which." % truth, "  THE SENDER:"] + said + [""] + world.truth() + [""]
    out += ["THE TWO RUNS COMPARED",
            "    the sender's output in the two runs, line for line: %s" % ("IDENTICAL" if reports[0] == reports[1] else "DIFFERENT"),
            "    what the service really holds after each: %d notices, and %d notices" % tuple(worlds[t].count()["total"] for t in TRUTHS),
            "    So the sender cannot know which happened, and its report says UNKNOWN for that item both times.", ""]
    return out, worlds


def resume(folder, worlds):
    out = ["$ python3 -B scripts/vanishing_run.py     (second half: the resumed run)",
           "Each of the two half-finished batches is resumed. Then four more cases. Everything is made up.", ""]
    summary = []

    def close(name, world, want=10):
        c = world.count()
        ok = c["total"] == want and not c["duplicates"] and c["keys"] == want
        summary.append("    %-58s total %2d   duplicates %-4s  %s" % (name, c["total"], len(c["duplicates"]) or "none", "exactly the batch" if ok else "NOT the batch"))

    for truth in TRUTHS:
        world = worlds[truth]
        before = world.count()["total"]
        out += ["RESUME, where the 7th item's fault was \"%s\"." % truth, "  THE SENDER:"] + world.sender("resume") + [""] + world.truth()
        out += ["      stored by this resume: %d (the service held %d before it)" % (world.count()["total"] - before, before), ""]
        close("resume after %s" % truth, world)

    world = World(folder, "lookup-fails", {"put": {KEY % 107: "stored-then-failed"}, "get": {KEY % 107: 3}})
    world.sender("send")
    before = world.count()["total"]
    out += ["THE LOOKUP FAILS TOO. Same half-finished batch. The service answers \"timed out\" to the first 3 lookups of the 7th key.", "  THE SENDER, resuming:"]
    out += world.sender("resume") + [""] + world.truth()
    out += ["      stored by this resume: %d (the service held %d before it)" % (world.count()["total"] - before, before), "",
            "  Later the service answers lookups again. THE SENDER, resuming a second time:"] + world.sender("resume") + [""] + world.truth() + [""]
    close("lookup failed, stopped, then resumed again", world)

    world = World(folder, "second-failure", {"put": {KEY % 107: "failed-before-store", KEY % 109: "stored-then-failed"}})
    world.sender("send")
    out += ["A SECOND FAILURE DURING THE RESUME. The 7th item was not stored. During the resume the 9th is stored and then \"times out\".", "  THE SENDER, resuming:"]
    out += world.sender("resume") + [""] + world.truth() + ["", "  THE SENDER, resuming again:"] + world.sender("resume") + [""] + world.truth() + [""]
    close("a second failure during the resume, then resumed again", world)

    world = World(folder, "journal-lost", {"put": {KEY % 107: "stored-then-failed"}})
    world.sender("send")
    os.remove(world.journal)
    out += ["THE JOURNAL IS LOST. Same half-finished batch, and the sender's own notes are deleted before the resume.", "  THE SENDER, resuming:"]
    out += world.sender("resume") + [""] + world.truth() + [""]
    close("journal lost, keys worked out again from the batch", world)

    world = World(folder, "already-twice", {"put": {KEY % 107: "stored-then-failed"}})
    world.sender("send")
    subprocess.run([sys.executable, "-B", SERVICE, "--store", world.store, "put", "--key", KEY % 107, "--body", "sent again by someone else"],
                   capture_output=True, text=True, env=dict(os.environ, VANISH_FAULTS="{}"))
    before = world.count()["total"]
    out += ["A DUPLICATE IS ALREADY THERE. Same half-finished batch (the 7th was stored). Before the resume, something else stores the 7th again.",
            "  THE SENDER, resuming:"] + world.sender("resume") + [""] + world.truth()
    out += ["      stored by this resume: %d (the service held %d before it). The sender did not make the duplicate and did not add to it." % (world.count()["total"] - before, before), ""]
    close("a duplicate made by something else before the resume", world)

    out += ["FAILING AT THREE DIFFERENT POINTS. The fault is put on the 1st, the 7th and the 10th item, each both ways. Send, then resume."]
    for at in (1, 7, 10):
        for truth in TRUTHS:
            world = World(folder, "point-%d-%s" % (at, truth), {"put": {KEY % (100 + at): truth}})
            world.sender("send")
            held = world.count()["total"]
            last = world.sender("resume")[-1]
            c = world.count()
            out.append("    fault on item %2d, %-19s  after send: %2d held   after resume: %2d held, duplicates %s   resume %s" % (
                at, truth, held, c["total"], len(c["duplicates"]) or "none", last.strip().split(" (")[0]))
            close("fault on item %d, %s" % (at, truth), world)
    out.append("")

    world = World(folder, "careless", {"put": {KEY % 107: "stored-then-failed"}})
    world.sender("send")
    out += ["THE THING NOT TO DO. Same half-finished batch (the 7th was stored). A careless retry sends the whole batch again.", "  THE CARELESS RETRY:"]
    out += world.sender("careless") + [""] + world.truth("WHAT THE SERVICE REALLY HOLDS") + [""]
    close("CARELESS RETRY of the whole batch (not the sender's resume)", world)

    out += ["SUMMARY: what the service held at the end of each case. The batch has 10 items."] + summary + [""]
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry", action="store_true")
    args = parser.parse_args()
    folder = tempfile.mkdtemp(prefix="vanishing-")
    try:
        first, worlds = partial(folder)
        second = resume(folder, worlds)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    if args.dry:
        print("\n".join(first + second))
        return
    os.makedirs(LOGS, exist_ok=True)
    for name, lines in (("partial-run.txt", first), ("resume-run.txt", second)):
        with open(os.path.join(LOGS, name), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
    print("\n".join(first[-5:] + second[-14:]))
    print("Written: logs/partial-run.txt (%d lines) and logs/resume-run.txt (%d lines)" % (len(first), len(second)))


if __name__ == "__main__":
    main()
