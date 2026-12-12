#!/usr/bin/env python3
"""Do the tests of the duplicate finder notice when a rule or a safeguard is taken out? For each line below, a COPY of
the skill (and of the two files under context/duplicates that the tests read) is made in a temporary folder, one thing
in the copy is broken, and the copy's tests are run. A bug the tests do not notice is reported as NOT NOTICED. The
real skill is never changed. Nothing is contacted.

    python3 -B planted_bugs.py            prints the record
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PARTICIPANT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
SKILL = os.path.join(PARTICIPANT, "skills", "context-cross-system-duplicates")
CONTEXT = os.path.join(PARTICIPANT, "context", "duplicates")
T = "dupes.py"

BUGS = [
    # the title, and the two conditions
    ("a title is counted among the two signals a pair needs", '    if len(others) < 2:', '    if len(matched) < 2:'),
    ("a pair with no link and no matching description can be proposed", '    elif not substance:', '    elif False:'),
    # the thresholds
    ("a pair exactly at the 'worth a look' threshold is rejected", 'elif confidence >= rules["look_at"]:', 'elif confidence > rules["look_at"]:'),
    ("a pair exactly at the 'likely' threshold is only worth a look", 'elif confidence >= rules["likely_at"] and not capped:', 'elif confidence > rules["likely_at"] and not capped:'),
    # the sum
    ("a sum under 0 is not counted as 0", '    confidence = max(0, raw)', '    confidence = raw'),
    ("the points of a link are fixed in the program, not read from the rules", 'signal("link", True, points["link"], why)', 'signal("link", True, 30, why)'),
    ("descriptions that share almost nothing take no points off", 'off["description"] if differs else 0)', '0)'),
    ("two different components take no points off", 'off["component"] if field == "component" else 0)', '0)'),
    ("two different reporters take points off", 'off["component"] if field == "component" else 0)', 'off["component"])'),
    ("dates exactly at the 'far apart' limit take points off", 'off["dates"] if apart > rules["dates_far_over_days"] else 0)', 'off["dates"] if apart >= rules["dates_far_over_days"] else 0)'),
    ("dates exactly at the 'close' limit do not match", 'signal("dates", apart <= rules["dates_within_days"]', 'signal("dates", apart < rules["dates_within_days"]'),
    # words
    ("the share is taken over the longer text", 'both, shorter = a & b, min(len(a), len(b))', 'both, shorter = a & b, max(len(a), len(b))'),
    ("common words are counted as distinctive", 'if len(w) >= 3 and w not in COMMON)', 'if len(w) >= 3)'),
    ("words of one or two letters are counted", 'if len(w) >= 3 and w not in COMMON)', 'if w not in COMMON)'),
    ("a share exactly at the strong level is not strong", '"strong" if part >= rules["description_strong_at"]', '"strong" if part > rules["description_strong_at"]'),
    ("a description too short to compare is compared", '    if shorter < rules["description_least_words"]:', '    if False:'),
    ("components are compared with capitals kept", 'made[field] = value.strip().lower() if', 'made[field] = value.strip() if'),
    # links
    ("one record citing the other's id is not a link", 'direct = [x["id"] for x, y in ((a, b), (b, a)) if x["id"].lower() in y["links"]]', 'direct = []'),
    ("a link's last slash is kept, so two forms of one link differ", 'text.strip().lower()).rstrip("/")', 'text.strip().lower())'),
    # what is compared, and groups
    ("two records of one system are compared", 'return [compare(a, b, rules) for a, b in itertools.combinations(records, 2) if a["system"] != b["system"]]', 'return [compare(a, b, rules) for a, b in itertools.combinations(records, 2)]'),
    ("a group is formed when only some of its pairs were proposed", 'grow(have | {one}, may & near[one], done & near[one])', 'grow(have | {one}, may - {one}, done & near[one])'),
    ("a group inside a larger group is listed again", '            done = done | {one}', '            done = done | set()'),
    ("two records are called a group", '            if len(have) >= 3:', '            if len(have) >= 2:'),
    ("a pair whose descriptions share almost nothing can be called likely", 'elif confidence >= rules["likely_at"] and not capped:', 'elif confidence >= rules["likely_at"]:'),
    ("a share is rounded up when written, so it can be shown as reaching a level it did not", 'return "%d.%02d" % divmod(part * 100 // whole, 100)', 'return "%.2f" % (part / whole)'),
    ("rejected pairs are ordered by the sum after it is counted as 0", 'order = lambda p: (-p["raw"],', 'order = lambda p: (-p["confidence"],'),
    ("the same-title mark goes by distinctive words, so 'form one' and 'form two' are the same title", 'return " ".join(p["a"]["title"].split()).casefold() == " ".join(p["b"]["title"].split()).casefold()', 'return words_of(p["a"]["title"]) == words_of(p["b"]["title"])'),
    ("a same title is called different substance though the descriptions match", '"" if not same_title(p) else ". **Same title, and the descriptions match: a person may want to look**" if "description" in got', '"" if not same_title(p) else ". **Same title, different substance**" if "description" in got'),
    ("a part after a hash is dropped, so two issues of one list are one link", 'return re.sub(r"^https?://", "", text.strip().lower()).rstrip("/")', 'return re.sub(r"^https?://", "", text.strip().lower()).split("#", 1)[0].rstrip("/")'),
    ("the cap goes by points taken off, so rules that take none off have no cap", 'capped = not any(s["name"] == "description" and s["matched"] for s in found)', 'capped = any(s["name"] == "description" and s["against"] for s in found)'),
    ("every group is listed, however many", '        if len(found) > MAX_GROUPS:\n            return', '        if False:\n            return'),
    ("an answer's id is printed as it came, line endings and all", ' and RECORD_ID.fullmatch(r["a"]) and RECORD_ID.fullmatch(r["b"])', ''),
    ("the answers can give one pair twice", '        if key in wanted:\n            raise Refused("the answers give', '        if False:\n            raise Refused("the answers give'),
    ("an empty description is reported as a field that could not be used", 'or len(made["description"]) != len(description or ""):', 'or not made["description"]:'),
    ("a block the tool cannot read is passed over in silence", '    if openers != len(blocks):', '    if False:'),
    ("only a block opened with three backticks and no space is counted", 're.match(r"\\s*(?:`{3,}|~{3,})\\s*json", line, re.I))', 're.match(r"\\s*```json", line, re.I))'),
    ("a records file that is not there ends in a crash, not a refusal", '            except OSError:\n                raise Refused("the records file cannot be read")\n            records', '            except KeyError:\n                raise Refused("the records file cannot be read")\n            records'),
    ("the temporary file is written through a link planted in its place", 'os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644)', 'os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)'),
    ("fields that were not used are not listed", '    noted = [(r["id"], note) for r in records for note in r["notes"]]', '    noted = []'),
    # nothing is changed
    ("the report can be written over the records file", '    if any(same_file(out, read) for read in reads):', '    if False:'),
    ("a file the tool did not write is written over", '        if not ok:\n            raise Refused("the file %s is there already', '        if False:\n            raise Refused("the file %s is there already'),
    ("--out can have any name", '    if not SAFE_NAME.fullmatch(name) or not name.endswith(".md"):', '    if False:'),
    # the inputs
    ("an id that is there twice is accepted", '        if rid.casefold() in seen:', '        if False:'),
    ("an id that does not begin with its system is accepted", 'if not named or raw.get("system") != named.group(1):', 'if not named:'),
    ("a field the tool does not know is passed over", '        if unknown:', '        if False:'),
    ("records all of one system give an empty report", '    if len(set(r["system"] for r in records)) < 2:', '    if False:'),
    ("points that do not sum to 100 are accepted", '("link", "description_strong", "component", "reporter", "dates", "title")) != 100:', '("link", "description_strong", "component", "reporter", "dates", "title")) < 0:'),
    ("true is taken as a number of points", 'return isinstance(value, int) and not isinstance(value, bool) and least <= value <= most', 'return isinstance(value, int) and least <= value <= most'),
    ("a name that is in a JSON object twice is accepted", '            raw = json.loads(block, object_pairs_hook=no_repeats)', '            raw = json.loads(block)'),
    # somebody else's words
    ("a title's backticks and bars are written as they are", '.strip().replace("`", "\'").replace("|", "/")', '.strip()'),
    ("a title's line endings are written as they are", 'text = "".join(ch if ch.isprintable() else " " for ch in unicodedata.normalize("NFC", text))\n    text = re.sub(r"\\s+", " ", text)', 'text = unicodedata.normalize("NFC", text)\n    text = re.sub(r"[ ]+", " ", text)'),
    ("a component that cannot be written plainly is used", 'made[field] = value.strip().lower() if isinstance(value, str) and PLAIN.fullmatch(value.strip()) else None', 'made[field] = value.strip().lower() if isinstance(value, str) else None'),
    ("a date that is not a date stops the tool instead of being left out", '            except ValueError:\n                pass', '            except KeyError:\n                pass'),
    # the check before writing
    ("the check does not add the points up again", 'if p["raw"] != sum(s["points"] for s in p["signals"]) or p["confidence"] != max(0, sum(s["points"] for s in p["signals"])) or not 0 <= p["confidence"] <= 100 or', 'if not 0 <= p["confidence"] <= 100 or'),
    ("the check does not count the pairs", '    if len(pairs) != expected or len({frozenset((p["a"]["id"], p["b"]["id"])) for p in pairs}) != expected:', '    if False:'),
    ("the check lets through a rejection with no reason", ' or (p["answer"] == "rejected") != bool(p["reason"]):', ':'),
    ("a failed check does not stop the report", '                if wrong:\n                    raise Refused("THE CHECK', '                if False:\n                    raise Refused("THE CHECK'),
]


def main():
    with open(os.path.join(SKILL, T), encoding="utf-8") as f:
        source = f.read()
    with open(os.path.join(SKILL, "tests", "test_dupes.py"), "rb") as f:
        tests_sha = hashlib.sha256(f.read()).hexdigest()
    print("Planted bugs: does the test set of the duplicate finder notice each one?")
    print("dupes.py sha256 %s." % hashlib.sha256(source.encode("utf-8")).hexdigest())
    print("tests/test_dupes.py sha256 %s." % tests_sha)
    print("Each bug is planted in a copy of the skill in a temporary folder. The real skill is not changed. Nothing is contacted.")
    print("")
    clean = run(None)
    print("  With no bug planted: %s" % ("every test passes (%s)" % clean[1] if clean[0] else "THE TESTS FAIL (%s): nothing below means anything" % clean[1]))
    missed = 0
    for number, (what, old, new) in enumerate(BUGS, 1):
        if source.count(old) != 1:
            print("  %2d. %s: COULD NOT BE PLANTED (the line to change is there %d times)" % (number, what, source.count(old)))
            missed += 1
            continue
        passed, said = run(source.replace(old, new))
        missed += passed
        print("  %2d. %s: %s" % (number, what, "NOT NOTICED: every test still passes" if passed else "noticed (%s)" % said))
    print("")
    print("%d bugs planted. Noticed: %d. Not noticed, or not planted: %d." % (len(BUGS), len(BUGS) - missed, missed))
    print("What this shows: for these %d ways of breaking the program, a test fails. It does not show that no other way exists." % len(BUGS))
    return 1 if missed or not clean[0] else 0


def run(source):
    folder = tempfile.mkdtemp(prefix="gtq-planted-")
    try:
        copy = os.path.join(folder, "skills", "context-cross-system-duplicates")
        shutil.copytree(SKILL, copy, ignore=shutil.ignore_patterns("__pycache__", ".claude"))
        os.makedirs(os.path.join(folder, "context", "duplicates"))
        for name in ("records.md", "scoring.md"):
            shutil.copy(os.path.join(CONTEXT, name), os.path.join(folder, "context", "duplicates", name))
        if source is not None:
            with open(os.path.join(copy, T), "w", encoding="utf-8") as f:
                f.write(source)
        done = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", os.path.join(copy, "tests")], capture_output=True, text=True, cwd=copy)
        last = [line for line in done.stderr.strip().split("\n") if line.strip()]
        ran = [line for line in last if line.startswith("Ran ")]
        return done.returncode == 0, "%s: %s" % (ran[0].split(" in ")[0] if ran else "the tests did not run", last[-1] if last else "")
    finally:
        shutil.rmtree(folder, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
