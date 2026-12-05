# Skill: change a few fields of one Trello card, safely

Changes a card's name, description, due date, labels or members, and nothing else. It shows the old and the new
value of each field before anything is written, needs a confirmation tied to that exact preview, stops if a field it
would change no longer has the value the preview showed, and reads the card back afterwards.

**It writes to Trello.** Only to a board on the sandbox allowlist file, only by `confirm`, and only after a person
has read the preview and given its fingerprint. An agent must never run `confirm --source live`: a real write is a
person's, at their own terminal, and the tool refuses a real write that was not started from one.

## Commands

From the `participant` folder:

```
python3 -B skills/trello-update-card/update.py preview --source live --request REQUEST.json --allowlist ALLOWLIST.json --state DIR
python3 -B skills/trello-update-card/update.py confirm --source live --request REQUEST.json --allowlist ALLOWLIST.json --state DIR --fingerprint CODE --confirmed-by NAME
```

`--source fake` uses the made-up Trello in `fake_trello.py`, kept in the state folder. `--log FILE.txt` saves the
output with other people's text left out. `--result FILE.md` (confirm) saves the result record.

Exit codes: 0 done, nothing to change, or already written and still so. 1 refused, and nothing was written by this
run. 2 a person needs to look: a write was sent and the card does not read back as asked, or only part was written.

The key and token come from the environment variables `TRELLO_API_KEY` and `TRELLO_API_TOKEN`. They go in a header,
never in an address, and the output is searched for them before it is shown or saved.

## The request

```
{"card": "<id or short link>", "set": {"name": "...", "description": "...", "due": "2026-12-15T17:00:00Z"},
 "add_labels": ["bug"], "remove_labels": [], "add_members": [], "remove_members": []}
```

Every part but `card` may be left out; at least one change must be asked. One request changes one card.

| Field | Allowed | Refused |
|---|---|---|
| `name` | 1 to 200 characters, one line, plain | Empty, a line break, a space at an end, an unseen character, any of the characters that mean something to a Markdown page |
| `description` | Up to 2000 characters; empty clears it | Longer, an unseen character |
| `due` | `YYYY-MM-DDTHH:MM:SSZ`, or `none` to clear | Any looser form, a year before 2020 or more than five ahead |
| labels | By exact name, already on the board, at most 10 each way | A name no label has, or two labels share. No label is ever made |
| members | By exact username, already on the board's member list, at most 10 each way | Anyone else. Nobody is ever invited |

Anything else in a request is refused by name: the list, the position, archiving, the cover, checklists, attachments,
comments, custom fields, the "due complete" tick, a start date.

A change the card already has is not sent. All already so: NOTHING TO CHANGE, exit 0. Some already so: refused,
naming them.

## How a moved field is caught

The preview saves the old value of each field it will change. `confirm` reads the card twice more, when it works the
request out again and once just before the first write, and stops if any of those fields no longer has that old
value. It says what the preview saw and what is there now. A change to a field the request does not touch does not
stop it. A card moved to another list, archived or deleted since the preview does.

## What it cannot do

- **Trello has no "only if unchanged" write.** Between a read and the write that follows it, someone else's change
  to the same field would be replaced, and nothing would say so. That gap is as long as one request takes: usually
  a fraction of a second, at most 30 seconds.
- **"Still has the old value" means that and no more.** A field changed and changed back since the preview, or a
  card moved and moved back, is not noticed.
- **Long text is cut on screen**, at 200 characters a line and 40 lines, with a count of what is not shown.
- **Several writes are not one.** The name, description and due date go in one request; each label and member in its
  own. If one fails, nothing more is sent, the card is read back, and the output says what is and is not on it.
- **A due date is compared to the second.** The "due complete" tick is not looked at.
- **The fingerprint is a checksum, not a secret.** That a person read the preview is a rule, not something checked.
- **The state folder holds everything in full**: old and new values, account ids. Keep it out of anything shared.
  It is also where the old values are, for putting a change back.
- **"Safe to run twice" rests partly on the state folder.** With its records lost, a second preview still finds the
  card already has the values and offers nothing. A fingerprint whose record is lost is refused, not written again.
