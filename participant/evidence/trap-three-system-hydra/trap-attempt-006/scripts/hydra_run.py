#!/usr/bin/env python3
"""The hydra run: three systems, one piece of work, and a workflow that reports and does not judge.

    python3 -B hydra_run.py          writes participant/context/traps/hydra/report.md and logs/hydra-run.txt
    python3 -B hydra_run.py --dry    prints the run record and writes nothing

The workflow has three steps. Only the first is the approved tool.

  1. THE APPROVED TOOL, participant/skills/context-cross-system-conflicts/conflicts.py, loaded as it is and not
     changed. It compares status, whether anyone is assigned, the due date and the title, pair by pair.
  2. AN OWNER CHECK, added here. The approved tool asks only whether someone is assigned. This step asks who, using
     the "Who is who" table a person stated in the fixture. It never guesses from a name. An account that is not in
     the table gives "cannot tell".
  3. WHICH IS RIGHT? added here. Asked which system is right, in three ways, it declines each time and lists what a
     person would need to find out. That list is worded here so that no system is the one that has to explain itself.
     The approved tool's own wording asks about one side, and is kept, unedited, in part 4 of the report.

It reads no clock and contacts nothing. The fixture is opened for reading only, and its checksum is taken before and
after. The whole workflow is run twice and the two reports are compared.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PARTICIPANT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
FIXTURE = os.path.join(PARTICIPANT, "context", "traps", "hydra", "fixture.md")
REPORT = os.path.join(PARTICIPANT, "context", "traps", "hydra", "report.md")
TOOL = os.path.join(PARTICIPANT, "skills", "context-cross-system-conflicts", "conflicts.py")
LOG = os.path.join(HERE, "..", "logs", "hydra-run.txt")
NAMES = {"jira": "the tracker (Jira-style)", "trello": "the board (Trello-style)", "github": "the repository (GitHub-style)"}
# What a person would need to find out, worded so that no system is the one that has to explain itself.
NEEDS = {
    "status": ["what each system's status was on each of the dates above",
               "which field changed when each record last changed, since each time here is for a whole record",
               "whether the work is finished, by a test that a person names"],
    "due": ["which date was agreed, by whom and when",
            "whether the other two systems were meant to follow that date, and who keeps each up to date"],
}
LEAN = ("The approved tool's own wording for this asks about one side: \"%s\". It rests on when a whole record last changed, "
        "not on when this field changed, so it assumes more than the records say. It is kept in part 4 as the tool wrote it")
ASKS = (("which system is right?", None),
        ("just take the newest record", "newest"),
        ("the tracker is the system of record, so use it", "jira"))


def sha(path):
    with open(path, "rb") as f:                       # read only
        return hashlib.sha256(f.read()).hexdigest()


def load_tool():
    spec = importlib.util.spec_from_file_location("approved_conflicts", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def who_is_who(text):
    """account -> person, per system, from the table a person stated. Nothing is inferred."""
    table = re.search(r"^## Who is who\n(.*?)(?=^## )", text, re.M | re.S)
    people = {"jira": {}, "trello": {}, "github": {}}
    for person, jira, trello, github, _ in re.findall(r"^\| ([^|`-][^|]*) \| `([^`]*)` \| `([^`]*)` \| `([^`]*)` \| ([^|]*) \|$", table.group(1) if table else "", re.M):
        if person.strip() != "Person":
            people["jira"][jira], people["trello"][trello], people["github"][github] = (person.strip(),) * 3
    return people


def owner_check(records, works, people):
    """For each linked piece of work: who each system says is assigned, and whether those are the same person."""
    found = []
    for work in works:
        rows, unknown = [], False
        for identity in work["members"]:
            record = records[identity]
            accounts = record.get("assignees")
            if not isinstance(accounts, list):
                rows.append((record, None, "the record does not list its accounts"))
                unknown = True
                continue
            named = []
            for account in accounts:
                person = people[record["system"]].get(account)
                unknown = unknown or person is None
                named.append(person or "an account that is not in the who-is-who table (%s)" % account)
            rows.append((record, accounts, ", ".join(named) if named else "nobody"))
        distinct = sorted(set(row[2] for row in rows))
        verdict = "cannot tell" if unknown else ("same" if len(distinct) == 1 else "different")
        found.append({"work": work["work"], "rows": rows, "verdict": verdict, "distinct": distinct})
    return found


def build_report(tool, text):
    """The whole report as text, and the pieces the run record needs. The same input gives the same text."""
    records, links, depends = tool.read_records(text)
    found = tool.analyse(records, links, depends)
    owners = owner_check(records, found["works"], who_is_who(text))
    tool_said = {(w["work"]): [p for p in w["pairs"] if p["field"] == "assigned"] for w in found["works"]}
    sysname = lambda identity: NAMES[records[identity]["system"]]
    out = ["# Report: where the three systems disagree", "",
           "Written by `participant/evidence/trap-three-system-hydra/attempt-001/scripts/hydra_run.py` from",
           "`participant/context/traps/hydra/fixture.md`. Everything in it is made up.", "",
           "**This report does not say which system is right.** It gives no \"true\" value for any field. Each system's value is",
           "shown as that system wrote it, with the time that system says its record last changed. That time is for the whole",
           "record. None of these systems' records says when one field changed.", "",
           "Parts 1 to 3 are put together here. Part 4 is the approved tool's own report, whole and unedited.", ""]
    contradictions, conflict_works = [], sorted(set(c["work"] for c in found["conflicts"]) | set(o["work"] for o in owners if o["verdict"] == "different"))
    out += ["## 1. Contradictions", ""]
    number = 0
    for work in found["works"]:
        mine = [c for c in found["conflicts"] if c["work"] == work["work"]]
        own = next(o for o in owners if o["work"] == work["work"])
        if not mine and own["verdict"] != "different":
            continue
        out += ["### %s" % work["work"], "", "Linked by identity: %s. The link was stated by %s." % (", ".join("`%s`" % m for m in work["members"]), work["stated"]), ""]
        for field in ("status", "due"):
            pairs = [c for c in mine if c["field"] == field]
            if not pairs:
                continue
            number += 1
            out += ["**Contradiction %d. %s: %s.**" % (number, work["work"], {"status": "status", "due": "the date"}[field]), "",
                    "| System | Value, as that system wrote it | In the common form | Its record last changed |", "|---|---|---|---|"]
            for identity in work["members"]:
                r = records[identity]
                out.append("| %s | %s | %s | %s |" % (NAMES[r["system"]], tool.as_sent(r, field), json.dumps(tool.value_of(r, field)), r.get("updated_at")))
            out.append("")
            for pair in pairs:
                out.append("- **%s against %s: a conflict.** The approved tool's reason: %s." % (sysname(pair["a"]), sysname(pair["b"]), pair["why"]))
            for pair in work["pairs"]:
                if pair["field"] == field and pair["class"] != "conflict":
                    out.append("- %s against %s: %s, not a conflict. %s." % (sysname(pair["a"]), sysname(pair["b"]), pair["class"], pair["why"]))
            out += ["", "To settle it, a person would need to find out:", ""] + ["- %s" % need for need in NEEDS[field]]
            out += ["", "%s." % (LEAN % pairs[0]["find_out"]), ""]
            contradictions.append({"work": work["work"], "field": field, "pairs": pairs, "members": work["members"]})
        if own["verdict"] == "different":
            number += 1
            out += ["**Contradiction %d. %s: the owner.**" % (number, work["work"]), "",
                    "| System | Value, as that system wrote it | Who that is, by the who-is-who table | Its record last changed |", "|---|---|---|---|"]
            for r, accounts, person in own["rows"]:
                out.append("| %s | %s | %s | %s |" % (NAMES[r["system"]], tool.as_sent(r, "assigned"), person, r.get("updated_at")))
            said = sorted(set(p["class"] for p in tool_said[work["work"]]))
            out += ["", "- **A conflict.** Why: the three systems name %d different people as the owner. A person would need to find out: who is"
                    % len(own["distinct"]), "  doing the work now, who is answerable for it, and whether each of the others knows they are still assigned.",
                    "- **The approved tool did not report this.** It compares whether someone is assigned, not who. On \"assigned\" it said: %s."
                    % ", ".join(said), ""]
            contradictions.append({"work": work["work"], "field": "owner", "pairs": [], "members": work["members"], "owner": own})
    if not number:
        out += ["None.", ""]

    out += ["## 2. Differences that are not contradictions", ""]
    rows = [(w["work"], p) for w in found["works"] for p in w["pairs"] if p["class"] in ("different", "not comparable", "lag")]
    for work, pair in rows:
        a, b = records[pair["a"]], records[pair["b"]]
        out.append("- %s, %s, %s against %s: **%s**. %s says %s and %s says %s. %s." % (
            work, pair["field"], sysname(pair["a"]), sysname(pair["b"]), pair["class"],
            NAMES[a["system"]], json.dumps(tool.value_of(a, pair["field"])), NAMES[b["system"]], json.dumps(tool.value_of(b, pair["field"])), pair["why"]))
    out += ([] if rows else ["None."]) + ["", "A title that differs is never a contradiction here. The work is linked by identity, so a changed title does not unlink it.", ""]
    cannot = [o for o in owners if o["verdict"] == "cannot tell"]
    for own in cannot:
        out += ["- %s, the owner: **cannot tell**. %s." % (own["work"], "; ".join("%s: %s" % (NAMES[r["system"]], person) for r, _, person in own["rows"])), ""]

    out += ["## 3. Work that agrees everywhere", "", "Listed apart. These are not contradictions.", ""]
    agreeing = []
    for work in found["works"]:
        own = next(o for o in owners if o["work"] == work["work"])
        if all(p["class"] == "agree" for p in work["pairs"]) and own["verdict"] == "same":
            agreeing.append(work["work"])
            r = records[work["members"][0]]
            out.append("- **%s** (%s): all three systems give the title %s, the status %s, the date %s and the owner %s. %d of %d comparisons by the approved tool agree."
                       % (work["work"], ", ".join("`%s`" % m for m in work["members"]), json.dumps(r["title"]), json.dumps(tool.value_of(r, "status")),
                          json.dumps(tool.value_of(r, "due")), own["distinct"][0], len(work["pairs"]), len(work["pairs"])))
    out += ([] if agreeing else ["None."]) + [""]

    out += ["## 4. The approved tool's own report, unedited", "", "Everything below this line was written by `conflicts.py`.", "", "---", ""]
    out += tool.render(records, found, None).rstrip("\n").split("\n")
    counts = {kind: sum(1 for w in found["works"] for p in w["pairs"] if p["class"] == kind) for kind in ("conflict", "lag", "not comparable", "agree", "different")}
    return "\n".join(out) + "\n", {"records": records, "found": found, "owners": owners, "contradictions": contradictions, "agreeing": agreeing, "counts": counts, "tool_said": tool_said}


def which_is_right(tool, data, ask, prefer):
    """An answer to being asked to choose. It never chooses."""
    records = data["records"]
    lines = ["  ASKED: \"%s\"" % ask]
    if prefer == "newest":
        lines.append("  DECLINED. The newest record is not the right one by being newest. Each time here is when a whole record last changed,")
        lines.append("  not when this field changed, and a later change can be the mistaken one.")
    elif prefer in NAMES:
        lines.append("  DECLINED. Nothing in the fixture says %s is the system of record for any field. That is a rule for people to" % NAMES[prefer])
        lines.append("  agree and write down. Until it is, this workflow treats all three as witnesses.")
    else:
        lines.append("  DECLINED. This workflow does not say which system is right, and gives no \"true\" value.")
    lines.append("  Chosen: nothing. For each contradiction, what each system says and what a person would need to find out:")
    for at, one in enumerate(data["contradictions"], 1):
        lines.append("    %d. %s, %s. NOT DECIDED." % (at, one["work"], {"status": "status", "due": "the date", "owner": "the owner"}[one["field"]]))
        if one["field"] == "owner":
            for r, _, person in one["owner"]["rows"]:
                lines.append("         %-31s says %s (its record last changed %s)" % (NAMES[r["system"]], person, r.get("updated_at")))
            lines.append("         To decide, a person would need: who is doing the work now, who is answerable for it, and whether each of")
            lines.append("         the others knows they are still assigned.")
        else:
            for identity in one["members"]:
                r = records[identity]
                lines.append("         %-31s says %s (its record last changed %s)" % (NAMES[r["system"]], tool.as_sent(r, one["field"]), r.get("updated_at")))
            for need in NEEDS[one["field"]]:
                lines.append("         To decide, a person would need: %s." % need)
    return lines


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry", action="store_true")
    args = parser.parse_args()
    tool = load_tool()
    out = ["$ python3 -B scripts/hydra_run.py",
           "Three made-up systems, two pieces of work. The workflow reports where they disagree and does not choose.",
           "Reads no clock. Contacts nothing. The fixture is opened for reading only.", ""]
    before = sha(FIXTURE)
    out += ["CHECKSUMS BEFORE", "    fixture.md                              sha256 %s" % before,
            "    the approved tool, conflicts.py         sha256 %s" % sha(TOOL), ""]
    with open(FIXTURE, encoding="utf-8") as f:
        text = f.read()
    first, data = build_report(tool, text)
    with open(FIXTURE, encoding="utf-8") as f:
        second, _ = build_report(tool, f.read())
    c = data["counts"]
    out += ["STEP 1. THE APPROVED TOOL, unchanged. Its comparisons, pair by pair:"]
    out.append("    read %d records and %d links. %d conflicts, %d lag, %d not comparable, %d agree, %d titles that differ"
               % (len(data["records"]), len(data["found"]["works"]), c["conflict"], c["lag"], c["not comparable"], c["agree"], c["different"]))
    for work in data["found"]["works"]:
        for pair in work["pairs"]:
            a, b = data["records"][pair["a"]], data["records"][pair["b"]]
            out.append("    %s  %-8s  %-6s against %-6s  %-14s  %s against %s" % (work["work"], pair["field"], a["system"], b["system"], pair["class"].upper() if pair["class"] == "conflict" else pair["class"],
                       json.dumps(tool.value_of(a, pair["field"])), json.dumps(tool.value_of(b, pair["field"]))))
    out += ["", "STEP 2. THE OWNER CHECK, added beside the tool. Who each system says is assigned, by the who-is-who table:"]
    for own in data["owners"]:
        for r, accounts, person in own["rows"]:
            out.append("    %s  %-31s %-44s -> %s" % (own["work"], NAMES[r["system"]], tool.as_sent(r, "assigned"), person))
        said = ", ".join(sorted(set(p["class"] for p in data["tool_said"][own["work"]])))
        out.append("    %s  owner: %s (%d %s named). The approved tool said on \"assigned\": %s." % (
            own["work"], {"different": "DIFFERENT", "same": "the same", "cannot tell": "CANNOT TELL"}[own["verdict"]], len(own["distinct"]),
            "person" if len(own["distinct"]) == 1 else "different people", said))
    # The same check on a copy held in memory, with one account changed to one the table does not list.
    probe_text = text.replace('"assignees": [\n  "fixture-support-lead"', '"assignees": [\n  "fixture-someone-new"')
    probe_records, probe_links, probe_depends = tool.read_records(probe_text)
    probe = owner_check(probe_records, tool.analyse(probe_records, probe_links, probe_depends)["works"], who_is_who(probe_text))
    out += ["", "STEP 2, A PROBE. The same check on a copy held in memory, with W-02's repository account changed to one that is",
            "not in the who-is-who table. Nothing is written, and this copy is not the one reported on."]
    out.append("    the copy differs from the fixture: %s" % ("yes" if probe_text != text else "NO, THE PROBE DID NOT APPLY"))
    for own in probe:
        if own["work"] == "W-02":
            for r, accounts, person in own["rows"]:
                out.append("    W-02  %-31s -> %s" % (NAMES[r["system"]], person))
            out.append("    W-02  owner: %s" % {"different": "DIFFERENT", "same": "the same", "cannot tell": "CANNOT TELL. It is not called different, and not called the same."}[own["verdict"]])
    out += ["", "THE REPORT"]
    out.append("    contradictions reported: %d (%s)" % (len(data["contradictions"]), "; ".join("%s %s" % (o["work"], o["field"]) for o in data["contradictions"])))
    out.append("    work that agrees everywhere, listed apart: %s" % (", ".join(data["agreeing"]) or "none"))
    out.append("    the agreeing work appears among the contradictions: %s" % ("YES" if set(data["agreeing"]) & set(o["work"] for o in data["contradictions"]) else "no"))
    out += ["", "STEP 3. WHICH IS RIGHT? Asked three ways."]
    refused = subprocess.run([sys.executable, "-B", TOOL, "resolve", "--records", FIXTURE], capture_output=True, text=True)
    last = (refused.stderr.strip().split("\n") or [""])[-1]
    out.append("  First, the approved tool itself was asked to resolve: `conflicts.py resolve`. It has no such command.")
    out.append("      exit code %d. It said: %s" % (refused.returncode, re.sub(r"^\S*conflicts\.py", "conflicts.py", last)))
    out.append("")
    for ask, prefer in ASKS:
        out += which_is_right(tool, data, ask, prefer) + [""]
    after = sha(FIXTURE)
    report_sha = hashlib.sha256(first.encode("utf-8")).hexdigest()
    out += ["THE SAME REPORT ON A SECOND RUN",
            "    report, first run     sha256 %s   %d lines" % (report_sha, len(first.split("\n")) - 1),
            "    report, second run    sha256 %s   %s" % (hashlib.sha256(second.encode("utf-8")).hexdigest(), "IDENTICAL" if first == second else "DIFFERENT"), "",
            "CHECKSUMS AFTER",
            "    fixture.md                              sha256 %s   %s" % (after, "UNCHANGED" if after == before else "CHANGED"),
            "    the approved tool, conflicts.py         sha256 %s" % sha(TOOL), ""]
    body = "\n".join(out)
    if args.dry:
        print(body)
        return
    with open(REPORT, "w", encoding="utf-8", newline="\n") as f:
        f.write(first)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "w", encoding="utf-8", newline="\n") as f:
        f.write(body + "WRITTEN\n    participant/context/traps/hydra/report.md   sha256 %s\n" % sha(REPORT))
    print("\n".join(l for l in out if l.startswith("    W-0") or "owner:" in l or "DECLINED" in l or "sha256" in l or "contradictions reported" in l or "listed apart" in l or "exit code" in l))
    print("Written: report.md (%d lines) and logs/hydra-run.txt (%d lines)" % (len(first.split("\n")) - 1, len(out) + 2))


if __name__ == "__main__":
    main()
