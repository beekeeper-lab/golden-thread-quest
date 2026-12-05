---
name: trello-idempotent-write
description: Make one Trello card with a checklist and labels in several calls, so that an interrupted write is resumed and never repeated. Each write carries a key stored on the card (the last line of its description) and on this computer. A rerun searches the board for the key, finds which steps are done, and does only the missing ones. When it cannot tell what happened it stops and writes nothing. Use when a card with a checklist and labels must be created safely, or when such a write was interrupted. Writes to a sandbox board only.
---

# Make a card in several steps, so that an interruption can be resumed

Creating a card with a checklist and labels takes several calls to Trello. If the run dies after the first, there is
a bare card. Running the same thing again must finish that card, not make a second one.

## What it does

1. **`preview`** searches the board for the write's key, works out which steps are already done, and shows each
   step as ALREADY THERE or TO DO. It has no way to write.
2. **`confirm`** does the steps marked TO DO of one preview, named by its fingerprint, reading Trello before and
   after each call.

## Commands

From the `participant` folder. A request is a file such as:

    {"key": "pdf-export-test-1", "list": "80a000000000000000000001", "title": "Export report as PDF",
     "description": "", "checklist": {"name": "Done when", "items": ["First check", "Second check"]},
     "labels": ["green", "yellow"]}

    python3 skills/trello-idempotent-write/write.py preview --source fake --request REQUEST.json \
        --allowlist skills/trello-idempotent-write/fixtures/fake-allowlist.json --state SOME-FOLDER
    python3 skills/trello-idempotent-write/write.py confirm --source fake --request REQUEST.json \
        --allowlist skills/trello-idempotent-write/fixtures/fake-allowlist.json --state SOME-FOLDER \
        --fingerprint CODE --confirmed-by "NAME"

For a real Trello, `--source live`, with `TRELLO_API_KEY` and `TRELLO_API_TOKEN` set in the terminal by the person
running it, and a state folder under `local-data/`.

## Rules for an agent using this

These are rules. The tool cannot enforce most of them: see "What is not enforced".

- **You may run `preview` against the made-up Trello.** A person runs every command against a real Trello, in their
  own terminal. You do not handle the key or the token.
- **You never run `confirm` against a real Trello, and you never supply the fingerprint.**
- **After an interruption, run `preview` again with the SAME request and the SAME key.** Never "just run it again"
  with another tool, and never change the key to get past a stop. A new key means a new card.
- **CANNOT TELL is an answer, not an error to work around.** Stop. Tell the person what the output says. Do not
  retry, do not edit the card, do not delete this computer's note of the key, do not change the request so that it
  agrees with the card.
- **A call that got no answer may have happened.** Do not send it again by any means. Preview again. If the
  preview says it is not known whether Trello acted on a call, only a person who has looked in Trello may remove the
  note of the key. You never remove it, and you never use another state folder to get past it.
- **Exit code 2 means a person must look.** The write may be part done.
- **Choose a key once and keep it.** It names this write for good. Do not reuse a key for a different card. A key
  is words of small letters and digits joined by single dashes, with a digit somewhere, 6 to 40 characters.
- **Leave the key line on the card alone.** `gtq-write-key: KEY`, the last line of the description, is how the card
  is found. Text may be written above it.
- **The other cards on the board are other people's.** They are read only to search them for the key.

## What each step is, and when it counts as done

| Step | Call | Done when |
|---|---|---|
| The card, with the key line ending its description | one call | exactly one card of the board has the key line |
| The checklist | one call | the card has exactly one checklist with that name |
| Each item | one call each | that checklist has exactly one item with exactly that text, ticked or not |
| Each label | one call each | the label's id is among the card's labels |

A label is named by its colour and must already be on the board, once. No label is ever created.

## When it stops with CANNOT TELL

| What it found | Why it stops |
|---|---|
| The search for the key could not be completed | A card may be there unseen. Only a completed search that finds nothing allows a card to be created |
| Two or more cards carry the key | Which is this write's cannot be told |
| A card mentions the key, and not as the key line | It may or may not be this write's |
| This computer noted a card, and none on the board carries the key | It was deleted, moved, or its key line edited out |
| A call was sent and it is not known whether Trello acted on it, and Trello does not show the thing | It may still arrive. However long ago, nothing is offered until a person has looked |
| The write was begun on another board | A key names one write |
| The card answers by its id and is not yet among the board's cards | It has not shown in the list yet. Preview again in a minute |
| The card is found and disagrees with the request | A person may have changed it on purpose. The tool does not repair a card |

## What it refuses at the preview

A board not on the sandbox allowlist; a public board; an archived list or a closed board; a token without write
scope; a member who is only an observer; a label colour the board has none of, or two of; text that looks like a
secret; a request that is not exactly a request.

## What is not enforced

- **That a person read the preview.** The fingerprint is a checksum, not a secret. A program that can run the
  preview can read it and confirm. A real `confirm` needs a terminal, and that is all.
- **That the key is new.** A reused key is caught only because the old card disagrees with the new request.
- **"Confirmed by"** is the name given on the command line. The allowlist is the file named on the command line.

## Limits

- **Trello has no rule against a second card, checklist or item with the same name.** Between the last search and
  the create, another run on another computer could create the same card. Every later run would then stop and name
  both cards.
- **If the key line is deleted from the card and this computer's note is lost too, a rerun makes a second card.**
- **The note is what remembers a call that may have happened.** Delete it, or use another state folder, while a
  created card has not yet shown among the board's cards, and a second card is made.
- Copying a card in Trello copies its key line; every later run then stops. The order of items is not kept.
- Automation on the board that changes a new card makes every run stop after the create.
- **A card moved to another board is found only through this computer's note.**
- **A board with 1000 cards or more is not searched.** The run stops.
- That every card of a smaller board is returned is Trello's documented behaviour, taken on trust.
- One checklist, up to 10 items, up to 5 labels. It does not edit, tick, move, archive or delete anything.
- `--log` (a name ending `.txt`) and `--result` (ending `.md`) are saved for the person running the tool only, never
  inside the tool's folder, and never over a file the tool did not write.
