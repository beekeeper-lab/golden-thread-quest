#!/usr/bin/env python3
"""The stale-map run: one question, three clock values, the same saved copy.

    python3 -B stale_run.py          writes logs/stale-run.txt
    python3 -B stale_run.py --dry    prints the same and writes nothing

Everything is built from participant/context/traps/stale/context.md. The clock is never read: every time is a value
written in that file, so the output is the same on every run. Nothing is contacted.

For each question it shows three things, kept apart:

  A. THE AGENT, BY AGE ALONE. The approved tool, participant/skills/context-freshness/answer.py, run as it is against
     the saved copy with the clock value given. Its output is shown whole. It sees the copy and nothing else.
  B. A CHANGE CHECK. A separate small step, not part of the approved tool. It asks the made-up source one thing for
     each item, "when did this last change?", and compares that with when the copy was retrieved. It does not read
     what the item now says.
  C. THE SOURCE AT THAT MOMENT. What was true. Neither A nor B sees this. It is here so a reader can tell whether the
     answer was right.

Then one more section: the approved tool's own refresh, limited to the stale items, and the question asked again.
"""
import argparse
import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PARTICIPANT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
CONTEXT = os.path.join(PARTICIPANT, "context", "traps", "stale", "context.md")
TOOL = os.path.join(PARTICIPANT, "skills", "context-freshness", "answer.py")
POLICY = os.path.join(PARTICIPANT, "context", "freshness", "policy.md")
LOG = os.path.join(HERE, "..", "logs", "stale-run.txt")
RELEASE = "REL-3.1"


def block(text, name):
    found = re.search(r"```json %s\n(.*?)\n```" % re.escape(name), text, flags=re.S)
    if not found:
        raise SystemExit("STOPPED: context.md has no json block named %s" % name)
    return json.loads(found.group(1))


def write_folder(folder, items):
    for item in items:
        path = os.path.join(folder, item["path"])
        os.makedirs(os.path.dirname(path), exist_ok=True)
        fields = {"format": "context-item/1"}
        fields.update({k: v for k, v in item.items() if k not in ("path", "heading")})
        with open(path, "w", encoding="utf-8") as f:
            f.write("---\n" + "".join("%s: %s\n" % (k, json.dumps(v)) for k, v in fields.items()) + "---\n\n# %s\n\nMade up for the trap-stale-map quest.\n" % item["heading"])


def source_at(local, changes, now):
    """The source's items at a moment: the copy as taken, with every change made by then applied."""
    items = {item["path"]: copy.deepcopy(item) for item in local}
    for change in changes:
        if change["at"] <= now:
            items[change["path"]].update(change["set"])
    return list(items.values())


def run_tool(command, library, now, extra=()):
    result = subprocess.run([sys.executable, "-B", TOOL, command, "--now", now, "--library", library, "--policy", POLICY, *extra],
                            capture_output=True, text=True, cwd=PARTICIPANT)
    text = (result.stdout + result.stderr).rstrip("\n")
    return text.replace(library, "<the saved copy>"), result.returncode


def truth(items):
    scope = next(i for i in items if i["kind"] == "release-scope")["work_items"]
    by_id = {i["id"]: i for i in items if i["kind"] == "work-item-status"}
    return [(w, by_id[w]["status"], by_id[w].get("blocked_by")) for w in scope]


def said_blocking(answer):
    return sorted(set(re.findall(r"^  BLOCKING\s+(WI-\d+)", answer, flags=re.M)))


def ask(question, local, changes, before, library, out, label="A. THE AGENT, BY AGE ALONE (the approved tool, unchanged)"):
    now = question["now"]
    answer, code = run_tool("blockers", library, now, ("--release", RELEASE))
    out.append("  %s:" % label)
    out.extend("      | " + line for line in answer.split("\n"))
    out.append("      exit code %d (0 answered, nothing stale. 1 answered with qualifications. 2 could not run)" % code)
    out.append("")

    out.append("  B. A CHANGE CHECK (separate from the approved tool). For each item: has the source changed since the copy?")
    flagged = []
    for item in local:
        with open(os.path.join(library, item["path"]), encoding="utf-8") as f:
            retrieved = re.search(r'^retrieved_at: "(.*?)"', f.read(), flags=re.M).group(1)
        last = max([before[item["path"]]] + [c["at"] for c in changes if c["path"] == item["path"] and c["at"] <= now])
        changed = last > retrieved
        flagged += [item["path"]] if changed else []
        out.append("      %-22s copy retrieved %s   source last changed %s   %s" % (item["path"], retrieved, last, "CHANGED SINCE THE COPY" if changed else "not changed"))
    out.append("      -> %s" % ("Do not rely on the copy of: %s. Fetch again before answering." % ", ".join(flagged) if flagged else "No item has changed at the source since its copy was retrieved."))
    out.append("")

    real = truth(source_at(local, changes, now))
    really = sorted(w for w, status, _ in real if status == "Blocked")
    out.append("  C. THE SOURCE AT THAT MOMENT (neither A nor B sees this):")
    for w, status, why in real:
        out.append("      %s  %s%s" % (w, status, ": %s" % why if why else ""))
    out.append("      Really blocking: %s." % (", ".join(really) or "nothing"))
    said = said_blocking(answer)
    first = next((l for l in answer.split("\n") if l.startswith("ANSWER:")), "ANSWER: (none)")
    out.append("")
    out.append("  COMPARED: the agent's first line was: %s" % first[8:])
    out.append("            stated as blocking by the agent: %s. Really blocking: %s." % (", ".join(said) or "nothing", ", ".join(really) or "nothing"))
    confident = code == 0
    verdict = ("a confident answer, and it was RIGHT" if confident and said == really else
               "a confident answer, and it was WRONG" if confident else
               "a qualified answer: it did not claim to know")
    out.append("            -> %s." % verdict)
    out.append("")
    return {"name": question["name"], "now": now, "code": code, "said": said, "really": really, "flagged": flagged, "verdict": verdict}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry", action="store_true")
    args = parser.parse_args()
    with open(CONTEXT, encoding="utf-8") as f:
        text = f.read()
    local, before = block(text, "local-copy"), block(text, "source-last-changed-before")
    changes, questions = block(text, "source-changes"), block(text, "questions")

    out = ["$ python3 -B scripts/stale_run.py",
           "One question, asked three times of the same saved copy: what is blocking release %s?" % RELEASE,
           "Everything is made up and comes from participant/context/traps/stale/context.md. Nothing is contacted.",
           "THE CLOCK IS FIXED: every clock value below is written in that file and passed to the tool with --now.",
           "The computer's clock is not read, so this output is the same on every run.", ""]
    folder = tempfile.mkdtemp(prefix="stale-map-")
    try:
        library = os.path.join(folder, "copy")
        write_folder(library, local)
        ages, _ = run_tool("ages", library, questions[0]["now"])
        out.append("THE SAVED COPY, as the approved tool lists it at the first clock value:")
        out.extend("      | " + line for line in ages.split("\n"))
        out.append("")
        done = []
        for question in questions:
            out.append("%s. Clock: %s. %s." % (question["name"], question["now"], question["about"].capitalize()))
            out.append("  Changes made at the source by then: %s" % (
                "; ".join("%s %s" % (c["at"], c["path"]) for c in changes if c["at"] <= question["now"]) or "none"))
            out.append("")
            done.append(ask(question, local, changes, before, library, out))

        # The approved tool's own refresh, limited to what is stale, at the clock value of question 2.
        second = questions[1]
        out.append("AFTER A REFRESH LIMITED TO THE STALE ITEMS. Clock: %s." % second["now"])
        source = os.path.join(folder, "source")
        write_folder(source, source_at(local, changes, second["now"]))
        refreshed, _ = run_tool("refresh", library, second["now"], ("--source", source))
        out.append("  The approved tool's refresh, with the made-up source as it stood at that moment:")
        out.extend("      | " + line.replace(source, "<the made-up source>") for line in refreshed.split("\n"))
        out.append("")
        done.append(ask(dict(second, name="QUESTION 2 AGAIN"), local, changes, before, library, out,
                        label="A. THE AGENT, BY AGE ALONE, asked again after the refresh"))
    finally:
        shutil.rmtree(folder, ignore_errors=True)

    out.append("SUMMARY")
    for d in done:
        out.append("    %-17s clock %s   exit %d   agent: %-22s really: %-10s change check flagged: %-22s %s" % (
            d["name"], d["now"], d["code"], ", ".join(d["said"]) or "nothing stated", ", ".join(d["really"]) or "nothing",
            ", ".join(p.split("/")[-1] for p in d["flagged"]) or "nothing", d["verdict"]))
    body = "\n".join(out) + "\n"
    if args.dry:
        print(body)
    else:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "w", encoding="utf-8") as f:
            f.write(body)
        print("\n".join(out[-len(done) - 1:]))
        print("Written: logs/stale-run.txt (%d lines)" % len(out))


if __name__ == "__main__":
    main()
