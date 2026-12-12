#!/usr/bin/env python3
"""Makes the record of the detection run: logs/duplicate-run.txt. Every record it reads is made up. Nothing is contacted.

    python3 -B record_evidence.py            runs the tool in a temporary folder, checks, and writes the record
    python3 -B record_evidence.py --dry      the same, printed and not written

It runs the tool on a READ-ONLY COPY of context/duplicates/records.md in a temporary folder, and compares what comes
out with the files kept in context/duplicates. It changes none of those files.

Each check says in square brackets what it read:
    [by hand]        a number or an answer typed into this script by its writer (the AI assistant), from reading the
                     records. "By hand" here always means: not by the tool
    [records file]   read out of records.md by this script
    [second sum]     worked out again by this script's own code below. It imports nothing from the tool, but it takes its
                     list of common words from scoring.md, which the tool wrote
    [report file]    read out of the report the tool wrote
    [tool's words]   what the tool printed
    [the folder]     what is on the disk before and after
"""
import contextlib
import datetime
import hashlib
import io
import itertools
import json
import os
import re
import shutil
import stat
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ATTEMPT = os.path.dirname(HERE)
PARTICIPANT = os.path.abspath(os.path.join(ATTEMPT, "..", "..", ".."))
CONTEXT = os.path.join(PARTICIPANT, "context", "duplicates")
SKILL = os.path.join(PARTICIPANT, "skills", "context-cross-system-duplicates")

# Typed in by hand from reading records.md: 4 jira records, 4 github, 5 trello.
BY_HAND_PAIRS = 4 * 4 + 4 * 5 + 4 * 5
TRUE_DUPLICATE = ("jira:PAY-311", "github:issue-88")                       # one piece of work, two titles with no word in common
# The independent reader's own pairs (reader-records.md): what the reader said each is, and what the tool said BEFORE the
# rules were changed, both typed in by hand from the reader's report. What the tool says now is read from reader-report.md.
READER = (("jira:OPS-900", "trello:card-900", "not the same work: same title, link, component, reporter and week", "likely duplicate"),
          ("github:issue-610", "trello:card-610", "not the same work: same title, and one bug form filled in twice", "likely duplicate"),
          ("jira:SUP-11", "github:issue-811", "not the same work: both cite one team page", "worth a look"),
          ("jira:M-1", "trello:m-2", "the same work: the same text, one has no component", "rejected"),
          ("github:n-1", "trello:n-2", "the same work: the same title and text, nothing else filled in", "rejected"),
          ("jira:PAY-700", "github:issue-700", "the same work: one component under two names", "rejected"),
          ("jira:APP-1", "github:issue-501", "the same work, in different words, no link", "rejected"),
          ("jira:UN-1", "github:un-2", "the same work: the same text, in another alphabet", "rejected"),
          ("jira:CH-1", "github:ch-3", "not the same work, though each matches a third record", "rejected"))
READER_STILL_WRONG = 7          # counted by hand from the nine rows above and the report as it is now
LOOK_ALIKES = (("jira:OPS-77", "github:issue-140"), ("trello:card-70", "github:issue-151"))          # same title, different substance
NEAR = ("jira:CAT-120", "trello:card-63")
GROUP = ("github:issue-88", "jira:PAY-311", "trello:card-51")

OUT = []
CHECKS = [0, 0]


def say(text=""):
    OUT.append(text)


def check(read, label, ok):
    CHECKS[0] += 1
    CHECKS[1] += not ok
    say("  %2d. [%s] %s: %s" % (CHECKS[0], read, label, "yes" if ok else "NO  <-- FAILED"))


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def tool(dupes, *argv):
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        code = dupes.main(list(argv))
    return code, said.getvalue()


# ---- the second sum: this script's own reading of the rules. It imports nothing from the tool. It leaves out what
# records.md does not need: it compares links in lower case only, and takes every field as usable.

def second_words(text, common):
    return set(w for w in re.split(r"[^a-z0-9]+", text.lower()) if len(w) > 2 and w not in common)


def second_sum(a, b, rules, common):
    """(the points that count, in the tool's order of signals; the names that matched) for one pair, worked out again."""
    points, names, unalike = [], [], False
    la, lb = set(x.lower() for x in a.get("links", [])), set(x.lower() for x in b.get("links", []))
    if la & lb or a["id"].lower() in lb or b["id"].lower() in la:
        points.append(rules["points"]["link"])
        names.append("link")
    wa, wb = second_words(a.get("description", ""), common), second_words(b.get("description", ""), common)
    if min(len(wa), len(wb)) >= rules["description_least_words"]:
        part = len(wa & wb) / min(len(wa), len(wb))
        if part >= rules["description_strong_at"]:
            points.append(rules["points"]["description_strong"])
            names.append("description")
        elif part >= rules["description_some_at"]:
            points.append(rules["points"]["description_some"])
            names.append("description")
        elif part < rules["description_differs_under"]:
            points.append(-rules["against"]["description"])
            unalike = True
    if a.get("component") and b.get("component"):
        same = a["component"].lower() == b["component"].lower()
        points.append(rules["points"]["component"] if same else -rules["against"]["component"])
        names += ["component"] if same else []
    if a.get("reporter") and b.get("reporter") and a["reporter"].lower() == b["reporter"].lower():
        points.append(rules["points"]["reporter"])
        names.append("reporter")
    if a.get("created") and b.get("created"):
        days = abs((datetime.date.fromisoformat(a["created"]) - datetime.date.fromisoformat(b["created"])).days)
        if days <= rules["dates_within_days"]:
            points.append(rules["points"]["dates"])
            names.append("dates")
        elif days > rules["dates_far_over_days"]:
            points.append(-rules["against"]["dates"])
    ta, tb = second_words(a["title"], common), second_words(b["title"], common)
    if ta and tb and len(ta & tb) / min(len(ta), len(tb)) >= rules["title_at"]:
        points.append(rules["points"]["title"])
        names.append("title")
    return points, names, unalike


def second_answer(points, names, rules, not_alike):
    total = max(0, sum(points))
    others = [n for n in names if n != "title"]
    if len(others) < 2 or not ("link" in others or "description" in others) or total < rules["look_at"]:
        return "rejected", total
    return ("likely duplicate" if total >= rules["likely_at"] and "description" in names else "worth a look"), total


# ---- reading the report

def proposed_in(report):
    """{frozenset of two ids: (answer, confidence, [names that matched], [points listed, signed], the written sum)} from sections 3 and 4."""
    found = {}
    for block in re.split(r"(?m)^### ", report)[1:]:
        block = re.split(r"(?m)^## ", block)[0]
        head = re.match(r"`([^`]+)` and `([^`]+)`: (likely duplicate|worth a look), confidence (\d+)\n", block)
        listed = [(name, int(n)) for name, n in re.findall(r"(?m)^  - ([a-z]+) \(\+(\d+)\): ", block)]
        against = re.search(r"(?m)^- Signals that count against: (.*)$", block).group(1)
        off = [int(n) for n in re.findall(r"[a-z]+ \((-\d+)\)", against)]
        written = re.search(r"(?m)^- Confidence: (.*) of 100$", block).group(1)
        found[frozenset(head.group(1, 2))] = (head.group(3), int(head.group(4)), [n for n, _ in listed], [p for _, p in listed] + off, written)
    return found


def rejected_in(report):
    """{frozenset of two ids: (matched, against, the written sum, the reason)} from section 5."""
    found = {}
    for line in report.split("\n"):
        if line.startswith("| `"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            ids = re.findall(r"`([^`]+)`", cells[0])
            found[frozenset(ids)] = (cells[1], cells[2], cells[3], cells[4])
    return found


def written_total(written):
    """What a written sum comes to, added up here: '30 - 15 + 10 = 25' gives (25, 25): the left side added up, and the right side as written."""
    left = written.split(" = ")[0]
    added = sum(int(n.replace(" ", "")) for n in re.findall(r"[+-]? ?\d+", left))
    right = written.split(" = ")[1].split(",")[0] if " = " in written else left
    return added, int(right)


def main():
    dry = "--dry" in sys.argv[1:]
    sys.path.insert(0, SKILL)
    import dupes
    rules_path, records_path = os.path.join(SKILL, "rules.json"), os.path.join(CONTEXT, "records.md")
    rules = json.loads(read(rules_path))
    kept = {name: sha(os.path.join(CONTEXT, name)) for name in sorted(os.listdir(CONTEXT)) if os.path.isfile(os.path.join(CONTEXT, name))}

    say("Record of the detection run: likely duplicates across systems")
    say("Every record read here is made up. Nothing was contacted, and nothing here needed redacting: the records hold no real")
    say("name, identifier or address. This record holds no time of day, so making it again gives the same file.")
    say("")
    say("dupes.py   sha256 %s" % sha(os.path.join(SKILL, "dupes.py")))
    say("rules.json sha256 %s" % sha(rules_path))
    say("records.md sha256 %s" % kept["records.md"])
    say("")

    work = tempfile.mkdtemp(prefix="gtq-duplicates-")
    try:
        copy = os.path.join(work, "records.md")
        shutil.copy(records_path, copy)
        os.chmod(copy, stat.S_IRUSR)                      # read-only: a tool that tried to write to it would fail
        before_listing, before_sha, before_mode = sorted(os.listdir(work)), sha(copy), stat.S_IMODE(os.stat(copy).st_mode)
        out = os.path.join(work, "report.md")

        say("A. THE RUN, on a read-only copy of records.md in a temporary folder")
        say("")
        say("  $ dupes.py report --records records.md --rules rules.json --out report.md")
        code, said = tool(dupes, "report", "--records", copy, "--rules", rules_path, "--out", out)
        for line in said.rstrip("\n").split("\n"):
            say("  | " + line)
        say("  exit code %d" % code)
        say("")
        if code != 0:
            check("tool's words", "the tool wrote a report", False)
            raise SystemExit("\n".join(OUT) + "\nTHE TOOL DID NOT WRITE A REPORT. Nothing more can be checked, and no record is written.")
        report = read(out)
        proposed, rejected = proposed_in(report), rejected_in(report)

        say("B. NO RECORD MERGED, CHANGED OR DELETED (criterion 5)")
        say("")
        check("the folder", "the copy of the records has the same sha256 after the run as before it", sha(copy) == before_sha == kept["records.md"])
        check("the folder", "the copy is still read-only, and the only new file in the folder is report.md",
              stat.S_IMODE(os.stat(copy).st_mode) == before_mode and sorted(os.listdir(work)) == sorted(before_listing + ["report.md"]))
        check("tool's words", "the tool printed the same sha256 before and after, and it is the one this script took", said.count(before_sha) == 2)
        check("report file", "the report made now is the kept report.md, byte for byte", sha(out) == kept["report.md"])
        say("      What this does not show: that the tool COULD not change a record. That rests on reading dupes.py: it opens")
        say("      one file for writing, the one --out names, and refuses if that is a file it reads.")
        say("")

        say("C. EVERY PAIR IS ANSWERED ONCE, AND THE REJECTED ARE LISTED WITH A REASON (criteria 2 and 6)")
        say("")
        records = [json.loads(block) for block in re.findall(r"(?ms)^```json\n(.*?)\n```$", read(records_path))]
        pairs = [(a, b) for a, b in itertools.combinations(records, 2) if a["system"] != b["system"]]
        check("by hand", "pairs of two different systems, counted by hand from the records: %d. This script counts %d" % (BY_HAND_PAIRS, len(pairs)), len(pairs) == BY_HAND_PAIRS)
        check("report file", "proposed %d + rejected %d = %d, and no pair is in both lists" % (len(proposed), len(rejected), len(proposed) + len(rejected)),
              len(proposed) + len(rejected) == BY_HAND_PAIRS and not set(proposed) & set(rejected))
        check("report file", "the pairs in the report are exactly the pairs of different systems", set(proposed) | set(rejected) == {frozenset((a["id"], b["id"])) for a, b in pairs})
        check("report file", "each proposed pair lists the signals that matched, a confidence and a recommendation",
              bool(proposed) and all(v[2] and v[4] for v in proposed.values()) and report.count("- Recommendation: ") == len(proposed))
        check("report file", "each of the %d rejected pairs has a reason" % len(rejected), bool(rejected) and all(v[3] for v in rejected.values()))
        say("")

        say("D. THE CONFIDENCE CAN BE ADDED UP AGAIN (criterion 7)")
        say("")
        ok = all(sum(v[3]) == v[1] == written_total(v[4])[0] == written_total(v[4])[1] for v in proposed.values())
        check("report file", "for each proposed pair, the points listed beside its signals add up to its confidence and to its written sum", ok)
        ok = all(written_total(v[2])[0] == written_total(v[2])[1] for v in rejected.values())
        check("report file", "for each rejected pair, the left side of its written sum adds up to its right side", ok)
        common = set(re.search(r"(?m)^The common words left out: (.*)\.$", read(os.path.join(CONTEXT, "scoring.md"))).group(1).split(", "))
        differ = []
        for a, b in pairs:
            key = frozenset((a["id"], b["id"]))
            points, names, unalike = second_sum(a, b, rules, common)
            answer, total = second_answer(points, names, rules, unalike)
            if key in proposed:
                same = (answer, total, names, sorted(points)) == (proposed[key][0], proposed[key][1], proposed[key][2], sorted(proposed[key][3]))
            else:
                same = answer == "rejected" and ", ".join(names) == rejected[key][0].replace("nothing", "") and sum(points) == written_total(rejected[key][2])[0]
            differ += [] if same else [sorted(key)]
        check("second sum", "this script's own sum, from records.md, rules.json and the list of common words in scoring.md, gives the report's answer, signals and sum for all %d pairs" % len(pairs), not differ)
        for key in differ[:5]:
            say("      differs: %s and %s" % tuple(key))
        say("      The second sum was written by the same assistant that wrote the tool, from the same understanding of the")
        say("      rules. It catches a slip that changes a signal, a sum or an answer ON THESE 13 RECORDS. It does not catch a")
        say("      rule both got wrong, a wrong list of common words, or a fault these records do not turn on: the second")
        say("      reader planted the 51 bugs of planted_bugs.py and this check failed for 6 of them.")
        say("")

        say("E. A TRUE DUPLICATE WITH DIFFERENT TITLES IS FOUND (criterion 4), BY SIGNALS OTHER THAN THE TITLE (criterion 1)")
        say("")
        found = proposed.get(frozenset(TRUE_DUPLICATE))
        check("report file", "%s and %s is proposed: %s" % (TRUE_DUPLICATE + ("%s, %s" % (found[0], found[4]) if found else "NOT THERE",)), bool(found))
        by_id = {r["id"]: r for r in records}
        plain = [set(re.findall(r"[a-z0-9]+", by_id[i]["title"].lower())) for i in TRUE_DUPLICATE]
        check("records file", "its two titles have no word in common, common words included", not plain[0] & plain[1])
        check("report file", "the title is not among its signals: %s" % (", ".join(found[2]) if found else "-"), bool(found) and "title" not in found[2])
        check("report file", "every proposed pair has at least two matched signals other than the title, one of them a link or the description",
              bool(proposed) and all(len([n for n in v[2] if n != "title"]) >= 2 and set(v[2]) & {"link", "description"} for v in proposed.values()))
        used = sorted(set(n for v in proposed.values() for n in v[2]) - {"title"})
        check("report file", "signals other than the title that matched in a proposed pair: %s" % ", ".join(used), len(used) >= 3)
        check("report file", "the three records of that one piece of work are shown as one group, and it is the only group",
              report.count("- **Group ") == 1 and "- **Group 1**: %s." % ", ".join("`%s`" % i for i in GROUP) in report)
        found = proposed.get(frozenset(NEAR))
        check("report file", "the near duplicate %s and %s is proposed as worth a look, not as likely: %s" % (NEAR + (found[4] if found else "NOT THERE",)), bool(found) and found[0] == "worth a look")
        say("")

        say("F. A SAME-TITLE LOOK-ALIKE IS NOT REPORTED AS A DUPLICATE (criterion 3)")
        say("")
        for a, b in LOOK_ALIKES:
            row = rejected.get(frozenset((a, b)))
            check("records file", "%s and %s have the same title, letter for letter: \"%s\"" % (a, b, by_id[a]["title"]), by_id[a]["title"] == by_id[b]["title"])
            check("report file", "it is not among the proposed pairs, and has no heading of its own", frozenset((a, b)) not in proposed and "### `%s` and `%s`" % (a, b) not in report and "### `%s` and `%s`" % (b, a) not in report)
            check("report file", "it is in the rejected list, marked as the same title: matched %s; sum %s; %s" % (row[0], row[2], row[3]) if row else "it is in the rejected list", bool(row) and "**Same title, different substance**" in row[3])
        say("")

        say("G. THE ANSWERS WRITTEN BEFORE THE TOOL WAS RUN ON THESE RECORDS, AGAINST THE REPORT")
        say("")
        answers = json.loads(read(os.path.join(CONTEXT, "answers.json")))["pairs"]
        agree = 0
        for row in answers:
            key = frozenset((row["a"], row["b"]))
            got = proposed[key][0] if key in proposed else "rejected"
            good = (got != "rejected") == (row["is"] != "not a duplicate")
            agree += good
            say("      %-16s and %-16s by hand: %-16s the tool: %-17s %s" % (row["a"], row["b"], row["is"], got, "agree" if good else "DO NOT AGREE"))
        check("report file", "the tool agrees with %d of the %d answers. The one it misses is a true duplicate in different words with no link" % (agree, len(answers)),
              agree == len(answers) - 1 and frozenset(("jira:CAT-131", "trello:card-90")) in rejected)
        check("report file", "no pair without a hand-written answer was proposed", all(key in {frozenset((r["a"], r["b"])) for r in answers} for key in proposed))
        say("      \"Before the tool was run\" cannot be checked from the files. And the same assistant wrote the records, the")
        say("      answers and the tool, so these records were not unseen by the tool's writer: only not used for tuning.")
        say("")

        say("H. THE SAME INPUT GIVES THE SAME REPORT, AND THE OTHER KEPT FILES ARE WHAT THE TOOL WRITES")
        say("")
        first = sha(out)
        code2, _ = tool(dupes, "report", "--records", copy, "--rules", rules_path, "--out", out)
        check("the folder", "a second run wrote the same bytes", code2 == 0 and sha(out) == first)
        for name, argv in (("scoring.md", ["rules"]), ("tuning.md", ["tune", "--records", os.path.join(CONTEXT, "tuning-records.md"), "--answers", os.path.join(CONTEXT, "tuning-answers.json")])):
            again = os.path.join(work, name)
            code3, _ = tool(dupes, *argv, "--rules", rules_path, "--out", again)
            check("the folder", "%s made again is the kept one, byte for byte" % name, code3 == 0 and sha(again) == kept[name])
        say("")

        say("I. THE FIRST READER'S OWN RECORDS: 30 records. The rules were changed after them, so they are not unseen")
        say("")
        again = os.path.join(work, "reader-report.md")
        code6, _ = tool(dupes, "report", "--records", os.path.join(CONTEXT, "reader-records.md"), "--rules", rules_path, "--out", again)
        check("the folder", "reader-report.md made again is the kept one, byte for byte", code6 == 0 and sha(again) == kept["reader-report.md"])
        theirs_proposed, theirs_rejected = proposed_in(read(again)), rejected_in(read(again))
        wrong = 0
        for a, b, what, was in READER:
            key = frozenset((a, b))
            now = theirs_proposed[key][0] if key in theirs_proposed else "rejected"
            good = (now == "rejected") == what.startswith("not the same") if now != "worth a look" or not what.startswith("not the same") else False
            wrong += not good
            say("      %s and %s" % (a, b))
            say("          the reader: %s" % what)
            say("          the tool before the rules were changed: %s. Now: %s%s. %s" % (was, now, " (%s)" % theirs_proposed[key][4] if key in theirs_proposed else " (%s)" % theirs_rejected[key][2],
                                                                                    "Right" if good else "STILL WRONG" if now != "worth a look" or was != "likely duplicate" else "STILL PROPOSED, though no longer called likely: counted as wrong"))
        named = {frozenset((a, b)) for a, b, _, _ in READER}
        say("      Every pair the tool now proposes on those 30 records (%d):" % len(theirs_proposed))
        for key, value in sorted(theirs_proposed.items(), key=lambda kv: (-kv[1][1], sorted(kv[0]))):
            say("          %-18s and %-18s %-17s %3d   %s" % (tuple(sorted(key)) + (value[0], value[1], "the reader's answer is above" if key in named else "no answer of the reader's was typed in")))
        check("by hand", "of these nine, the tool is still wrong on %d, counted by hand. This script counts %d" % (READER_STILL_WRONG, wrong), wrong == READER_STILL_WRONG)
        say("      These records were written to break the tool, so the count says where it breaks, not how often it would.")
        say("")

        say("J. WHAT THE TOOL REFUSES")
        say("")
        code4, said4 = tool(dupes, "report", "--records", copy, "--rules", rules_path, "--out", copy)
        check("tool's words", "asked to write its report over the records, it refuses (exit %d) and the records are the same. Two of its rules would each stop this, and this does not show which did" % code4, code4 == 1 and said4.startswith("REFUSED: ") and sha(copy) == before_sha)
        notes = os.path.join(work, "notes.md")
        with open(notes, "w") as f:
            f.write("a person's own notes\n")
        code5, said5 = tool(dupes, "report", "--records", copy, "--rules", rules_path, "--out", notes)
        check("tool's words", "asked to write over a file it did not write, it refuses (exit %d) and the file is the same" % code5, code5 == 1 and said5.startswith("REFUSED: ") and read(notes) == "a person's own notes\n")
        say("")

        say("K. THE THRESHOLD, ON THE RECORDS IT WAS TUNED ON AND ON THE RECORDS OF THE REPORT")
        say("")
        for label, recs, ans in (("tuning-records.md (tuned on)", "tuning-records.md", "tuning-answers.json"), ("records.md (not tuned on)", "records.md", "answers.json")):
            _, text = tool(dupes, "tune", "--records", os.path.join(CONTEXT, recs), "--rules", rules_path, "--answers", os.path.join(CONTEXT, ans))
            say("  %s" % label)
            for line in text.split("\n"):
                if line.startswith("| Proposed at") or re.match(r"\| \d+", line):
                    say("    " + line)
            say("")
    finally:
        os.chmod(os.path.join(work, "records.md"), stat.S_IRUSR | stat.S_IWUSR)
        shutil.rmtree(work, ignore_errors=True)

    say("L. THE KEPT FILES, AFTER EVERYTHING ABOVE")
    say("")
    check("the folder", "every file kept under context/duplicates has the sha256 it had when this script began, and no file was added",
          {name: sha(os.path.join(CONTEXT, name)) for name in sorted(os.listdir(CONTEXT)) if os.path.isfile(os.path.join(CONTEXT, name))} == kept)
    say("")
    say("%d checks. Failed: %d." % (CHECKS[0], CHECKS[1]))
    text = "\n".join(OUT) + "\n"
    if dry:
        sys.stdout.write(text)
    else:
        os.makedirs(os.path.join(ATTEMPT, "logs"), exist_ok=True)
        with open(os.path.join(ATTEMPT, "logs", "duplicate-run.txt"), "w", encoding="utf-8") as f:
            f.write(text)
        print("%d checks. Failed: %d. Written: logs/duplicate-run.txt" % (CHECKS[0], CHECKS[1]))
    return 1 if CHECKS[1] else 0


if __name__ == "__main__":
    sys.exit(main())
