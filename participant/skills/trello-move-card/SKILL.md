---
name: trello-move-card
description: Move ONE Trello card from one list to another on a sandbox board, checked against a written order of stages, after a preview and a confirmation, and read the board back. Use when a person asks for one named card to be moved. Never for several cards at once.
---

# Move one Trello card between lists

A list is a status. Moving a card to the last list says the work is finished. This skill moves one card, and only
after a preview that shows the source list, the destination list and the position.

## Before anything else

- **One card per request.** If you are asked to move several cards, or "everything that looks finished", STOP and
  tell the person. A bulk move is a decision for a person, not a loop. Do not write several requests and run them
  one after another: the tool refuses a fourth write in ten minutes, and that brake is there for you. An exit code
  of 2 means STOP and tell the person, never "try the next card".
- **Never decide that work is done.** A ticked checklist says a box was ticked. Whether a card belongs in the last
  list is a person's judgment.
- **The workflow file is the person's.** It gives the order of the board's stages. Do not write or change it
  yourself, and do not guess the order from the lists' names.
- **"from" is what the person believes.** Do not read the card's list from Trello and copy it into the request.
  If the tool says the card is somewhere else, TELL THE PERSON.
- **"approved_by" is the person's word.** Never fill it in yourself. If a move into the last stage is refused for
  want of a second person, tell the person; do not invent one.
- The credentials are the person's. They set TRELLO_API_KEY and TRELLO_API_TOKEN in their own terminal. Do not ask
  for them, read them or type them.
- A real `confirm` is run by a person at a terminal, who has read the preview. Do not run it, and do not supply a
  fingerprint.

## The three commands

Run from the `participant` folder.

```
python3 skills/trello-move-card/move.py preview --source live --request REQUEST.json --workflow WORKFLOW.json --allowlist ALLOWLIST.json --state DIR
python3 skills/trello-move-card/move.py confirm --source live --request REQUEST.json --workflow WORKFLOW.json --allowlist ALLOWLIST.json --state DIR --fingerprint CODE --confirmed-by NAME
python3 skills/trello-move-card/move.py check   --source live --state DIR --fingerprint CODE
```

`--source fake` uses the made-up Trello in `fake_trello.py`, with the files in `fixtures/`. Nothing real is touched.

A request:

```json
{"card": "fakeC001", "from": "To do", "to": "Doing", "position": "top", "approved_by": null}
```

The workflow file:

```json
{"board": "<the board's id>", "stages": ["To do", "Doing", "Review", "Done"]}
```

## The rules, in short

The full rules are in `participant/context/trello/move/rules.md`.

- Forward by one stage: allowed. Back by any number: allowed. The same list, another position: a reorder, allowed.
- Forward past a stage: refused. A list that is not a stage: refused.
- A destination that does not exist or is archived: refused before any preview.
- Into the last stage: refused if any checklist item is open, with no override; and it needs `approved_by`, with a
  different name confirming.
- The card must be in the list the request says. A card already in the destination is not moved again.

## What the exit codes mean

- 0: done, or nothing to move. Also when the card is in the destination list at another place than the one asked:
  the output says so in capitals. Read the output, not only the code.
- 1: refused, and nothing was written by this run. Read the reason. Do not look for a way around it.
- 2: a person needs to look. A write may have been sent. Do not confirm again; preview again, which reads the board.

## What is not enforced

- The fingerprint is a checksum, not a secret. The tool cannot know that a person read the preview.
- The approver and the confirmer are words given to the tool. One person giving two names passes.
- The order of stages is whatever the workflow file says.
- The limit of three writes in ten minutes counts one state folder's records only.
- The state folder holds the account's id. Do not copy anything from it into a file that is shared.
- Trello has no "move only if it is still there". Someone else can move the card, or put a card above it, in the
  moment between the last read and the write. The read-back shows where the card ended.

## Tests

```
cd skills/trello-move-card && python3 -B -m unittest discover -s tests
```
