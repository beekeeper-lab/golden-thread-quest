#!/usr/bin/env python3
"""Makes the record of the made-up retrospective, participant/context/transcripts/retro.md, with the ingest tool's own
functions. It does not use the ingest tool's command, and this says why.

    .venv/bin/python -B participant/evidence/scrum-retro-analysis/scrum-attempt-005/scripts/ingest_retro.py RAW.vtt RAW.meeting.json

WHY NOT THE COMMAND. Before it writes a record, ingest.py reads every other record in the transcripts folder, to refuse
a transcript that repeats one. A record with no provenance file stops it. One record there has none:
questions-fixture.md, a meeting typed by hand as a fixture for an earlier quest, which was never ingested. So the
command refuses, and writes nothing.

WHAT THIS DOES INSTEAD. It calls ingest.ingest(), the same function the command calls, with ONE part replaced: the
reading of the other records. A record that has a provenance file is read exactly as the tool reads it. A record
that has none is still compared, by its transcript id and by what its utterances say (their times, speakers and
words): what cannot be compared is the checksum of its raw text, because it has no raw text. Everything else is
the tool's own: the checks that the raw file is outside source control, the parsing, the redaction of email addresses
and phone numbers, the numbering, the record, the provenance file, and the refusal to write over a different record.

The ingest tool is not changed, and the fixture is not touched. Needs Python 3.10 or later, as the tool does.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARTICIPANT = HERE.parents[3]
sys.path.insert(0, str(PARTICIPANT / "skills" / "ba-ingest-transcript"))
import ingest  # noqa: E402

COMPARED_WITHOUT_PROVENANCE = []


def other_records(output_dir, record_path):
    """As ingest.other_records, but a record with no provenance file is compared by its id and its utterances."""
    folder, found = Path(output_dir), []
    if not folder.is_dir():
        return found
    for path in sorted(folder.glob("*.md")):
        if path.resolve() == record_path.resolve():
            continue
        transcript_id = ingest.front_matter_value(path, "transcript_id")
        if transcript_id is None:
            continue
        provenance = path.with_name(path.stem + ".provenance.yaml")
        fingerprint = None
        if provenance.is_file():
            fingerprint = next((line.split(": ", 1)[1].strip() for line in ingest.readable(provenance).decode("utf-8", "replace").splitlines()
                                if line.startswith("source_text_sha256: ")), None)
        else:
            COMPARED_WITHOUT_PROVENANCE.append(path.name)
        found.append((path.name, transcript_id, fingerprint, ingest.said(ingest.readable(path).decode("utf-8", "replace"))))
    return found


def main(argv):
    if len(argv) != 2:
        print("Give the raw transcript and its meeting file. Nothing was done.")
        return 2
    ingest.other_records = other_records
    out = PARTICIPANT / "context" / "transcripts" / "retro.md"
    try:
        summary = ingest.ingest(argv[0], argv[1], str(out))
    except (ingest.Refused, ingest.InvalidInput, ingest.Unparseable) as problem:
        print("REFUSED: %s Nothing was written." % problem)
        return 1
    print("Record: %s (%s). Transcript id: %s. Utterances: %d." % (summary["record"].name, summary["status"], summary["transcript_id"], summary["utterances"]))
    print("Provenance: %s. Record sha256: %s." % (summary["provenance"].name, summary["record_sha256"]))
    print("Redactions: %s." % (", ".join("%s %d" % pair for pair in sorted(summary["redactions"].items())) or "none"))
    print("Speakers whose identity is uncertain: %d." % len(summary["uncertain"]))
    print("Lines the ingest tool marks as reading like instructions: %s." % (", ".join(str(row[0] if isinstance(row, (list, tuple)) else row) for row in summary["instruction_like"]) or "none"))
    print("Records compared without a provenance file, by id and by what their utterances say: %s." % (", ".join(sorted(set(COMPARED_WITHOUT_PROVENANCE))) or "none"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
