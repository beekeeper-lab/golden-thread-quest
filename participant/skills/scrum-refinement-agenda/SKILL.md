# Skill: a refinement agenda from a backlog

Reads a backlog file and writes an agenda for a refinement meeting: the items that most need discussion, in order,
each with its reasons and the recorded values behind them. Items that are ready are left off. It fits a time box and
says what did not fit.

It reads one or two local files and writes one. It contacts nothing and posts nothing to any tracker, channel or
email. It reads no clock and uses no chance: the same files under the same names give the same file out, byte for
byte. The names of the files read are printed in the agenda, so they must be plain: letters, digits, dots, hyphens
and underscores, ending in `.md`.

**It counts and compares recorded fields. It does not read descriptions and does not judge how clear an item is.**
An item whose fields are tidy and whose wording is vague looks ready to it. A field that is wrong puts an item in the
wrong place, and nothing here can tell.

## Commands

From the `participant` folder:

```
python3 -B skills/scrum-refinement-agenda/agenda.py build --backlog BACKLOG.md --out AGENDA.md
python3 -B skills/scrum-refinement-agenda/agenda.py build --backlog BACKLOG.md --pins PINS.md --out AGENDA.md
python3 -B skills/scrum-refinement-agenda/agenda.py build --backlog BACKLOG.md --out AGENDA.md --time-box 45
python3 -B skills/scrum-refinement-agenda/agenda.py ready --backlog BACKLOG.md
```

`build` writes the agenda and prints its order and its checksum. `ready` prints the items left off as ready, with
their values, and writes nothing. Exit code 0 means done; 1 means refused, with the reason on a line beginning
`REFUSED:`, and no agenda written.

## The backlog file

Markdown. Two sections are read, `## Outside dependencies` and `## Items`. Anything before them is not read, and an
item's heading there is refused. Once they begin, no other `## ` section may follow, and each may appear once.

- An item is `### RB-07 · Title`, then lines `- name: value`. The sentence of description after them is not read.
- An outside dependency is `### DEP-01 · Title`, then `- state: done` or `- state: not done`.

| Field | Value | If it is left out |
|---|---|---|
| `position` | A whole number. No two items share one | Refused |
| `planned_for` | `next sprint` or `later` | Refused |
| `acceptance_criteria` | A whole number | The item is not ready; the reason says "not recorded" |
| `open_questions` | A whole number | The same |
| `waits_on` | `none`, or identifiers with commas between | The same |
| `estimate_points` | `none`, or a number such as 5 or 0.5 | The same |
| `risk_level` | `low`, `medium`, `high` | The same |
| `risk_mitigation` | `none`, or at least ten characters saying what will be done. Words that begin by saying there is none (`none so far`, `not applicable`, `tbd`, `to be decided`) are refused | Counts as none |

A field given twice, a field with another name, a value in another form, a title with characters other than letters,
digits and `, . ' ( ) / & -`: each is refused, and the message names the line. So is any row in the two sections that
begins like a list entry (`-`, `*`, `+`, with or without spaces or `>` before it) or with a field's name and a colon,
and is not exactly `- name: value`. A description may not use a list. A comment mark (`<!--`) is refused. Nothing is
guessed.

The program sees that a mitigation has words. It does not judge whether they would lessen the risk. An estimate of 0
is an estimate.

## The readiness standard

Ready, and left off, only if all five hold: at least 2 acceptance criteria; 0 open questions; everything it waits on
is done (another backlog item never is); an estimate, of 8 points or less; risk low, or a mitigation written down.

## The order

No points. Four comparisons, each used only when the one before is equal: planned for the next sprint before later;
then the worst reason, in the order blocked, risk, unclear, size; then more reasons first; then backlog position.

## The time box, the minutes and pins

- Default 60 minutes; `--time-box` takes 5 to 240.
- Minutes are a fixed rule: 10 blocked, 10 risk, 5 unclear plus 2 for each open question, 10 size, at most 20 an item.
- Items are taken in order until one does not fit. Nothing further down is moved up.
- A pins file has lines `- RB-05: why`. Pinned items go first, in the file's order. The agenda says where each would
  have been, and which items the pins pushed out. A ready item, an unknown item or a repeated one is refused. So is
  a pins file that pins nothing, and a row that is nearly a pin.

## What to tell a person who uses the agenda

- The order was chosen, and the minutes were chosen. Neither is measured.
- The agenda is only as right as the fields. Read the reasons before trusting the order.
- Where the agenda may be written: a new file ending `.md`, or an agenda this program wrote. Never a file it reads.
  An earlier agenda, of this backlog or another, is written over without asking.
- A title or a pin's reason is copied into the agenda. It cannot carry Markdown, but it can carry a misleading
  sentence. Read it as the backlog's words, not the program's.
