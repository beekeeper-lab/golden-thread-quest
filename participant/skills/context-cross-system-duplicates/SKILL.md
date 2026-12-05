---
name: context-cross-system-duplicates
description: Propose items in different systems that probably describe the same work, with the signals and a confidence a person can add up again. Reads records only. Merges nothing.
---

# Likely duplicates across systems

Use this when the same work may have been written down in more than one system, under different titles, and a person
wants a short list of pairs worth comparing. It proposes. A person decides.

**It reads the records and writes one report.** It has no code that merges, links, closes, changes or deletes a
record. It contacts nothing and reads no clock.

## The commands

```
python3 -B dupes.py report --records RECORDS.md --rules rules.json --out REPORT.md
python3 -B dupes.py rules  --rules rules.json --out SCORING.md
python3 -B dupes.py tune   --records RECORDS.md --rules rules.json --answers ANSWERS.json [--out TUNING.md]
```

`report` compares every pair of records from two different systems. `rules` writes the scoring rules out in words,
from the rules file. `tune` shows how the rules do against answers a person wrote down, and what other thresholds
would have done. None of the three changes a record or the rules.

## The records

Markdown, with each record as one JSON object in a fenced `json` block:

```
{"id": "jira:PAY-311", "system": "jira", "title": "...", "description": "...", "component": "payments",
 "reporter": "user-07", "created": "2026-10-02", "links": ["incident:INC-2207"]}
```

`id` is the system's name, a colon and the system's own identifier. Only `id`, `system` and `title` are required.

## The scoring, in short

Six signals. A match adds points. Three can count against and take points off. `rules.json` holds every number, and
`dupes.py rules` writes them out in full.

| Signal | Adds | Takes off |
|---|---|---|
| link: both cite a same link, or one cites the other | 30 | nothing |
| description: share of distinctive words, over the shorter text | 25 at 0.60, 15 at 0.35 | 15 under 0.15 |
| component | 15 if the same | 10 if different |
| reporter | 10 if the same | nothing |
| dates of creation | 10 within 7 days | 5 over 60 days |
| title: share of distinctive words | 10 at 0.60 | nothing |

Confidence is the sum, out of 100. Under 0 counts as 0. It is not a probability.

A pair is **proposed** at 35 or more ("worth a look") and called a **likely duplicate** at 60 or more. Two conditions
hold whatever the sum:

1. at least two signals other than the title matched;
2. one of them is a link or the description.

And one cap: a pair is called likely only if its descriptions matched. A pair carried by a link alone is held at
"worth a look", whatever its sum.

So a matching title never carries a pair, and neither do the same component, reporter and week without the same
substance. Every other pair is listed as rejected, with its sum and the reason.

Three or more records are shown as a group only when every pair among them was proposed. At most 20 groups are
listed, and the report says when there are more.

## What a refusal looks like

`REFUSED: ...`, exit code 1, nothing written. Refused: an id that is there twice, that cannot be written down or that
does not begin with its system; a record with no title or with a field the tool does not know; records all of one
system; a `json` block the tool cannot read as one (no record is passed over in silence); a records file that
is not there; rules that cannot be read or whose points do not sum to 100; `--out` naming a file the run reads, a file
the tool did not write, or a name that is not plain and ending in `.md`.

A component, reporter, date, description or link that cannot be used is left out of the comparison. The report lists
every such field in its section 6.

## Limits

- Words are compared as written. "Charge" and "charged" are different words. The same work described in different
  words, with no shared link, is missed. Only the letters a to z and digits make words: text in another alphabet
  is not compared at all.
- Two records with the same title and the same text and nothing else filled in are rejected: one signal besides
  the title is not enough. The rejected list marks such a pair for a person to look at.
- Two records that fill in the same form share the form's words, and can be called likely when they are not.
- A link is compared whole, lower case, without `http://` or `https://` or a last `/`. Two addresses of one page
  that differ in any other way are two links.
- A record's block must open with a line that is exactly three backticks and `json`. Other ways of opening a
  json block are refused, not read. A block marked as some other language is not seen at all.
- The same component under two names in two systems takes 10 points off. Map the names first.
- A shared link can mean the same work or two pieces of work about one event. The points off for a different
  component and a different description are what tells them apart here, and they will not always.
- Only records of different systems are compared. Duplicates inside one system are not looked for.
- The weights and thresholds were chosen on a small made-up set, and changed once after an independent reader's
  pairs. They were not learned from data.
- A rejected pair's row names its signals and gives its sum. The shared words and days apart behind them are
  given only for proposed pairs.
- A group holds one record of a system at most, so the same work twice in one system gives two groups.
- The check before writing is the tool's own count and sums done twice. It does not catch a wrong rule.
- Every pair is compared: 300 records at most.

## Files

`dupes.py` the tool. `rules.json` the weights and thresholds. `tests/test_dupes.py` the tests:
`python3 -B -m unittest discover -s tests` (two of them read `records.md` and `scoring.md` under
`participant/context/duplicates`).
