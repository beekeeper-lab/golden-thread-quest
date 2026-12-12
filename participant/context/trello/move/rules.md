# Rules for moving a card between lists

These are the rules the workflow `participant/skills/trello-move-card/move.py` applies. They are written here in
words, and tested in `participant/skills/trello-move-card/tests/test_move.py`.

## What a move means

A list is a status. A card in the last list says "this work is finished". The tool does not guess what a board's
lists mean. A person writes the order of the stages in a small file, the workflow file, and the last stage in that
file is the one that says the work is finished:

```json
{"board": "<the board's id>", "stages": ["To do", "Doing", "Review", "Done"]}
```

One request moves one card. A request that gives a list of cards is refused. A bulk move is a decision for a
person, not a loop.

## Which moves are allowed

| The move | Allowed? | Who is needed |
| --- | --- | --- |
| Forward by one stage, not into the last stage | Yes | One person, who confirms the preview |
| Back, by any number of stages | Yes | One person |
| The same list, another position (a reorder) | Yes. The status does not change | One person |
| Forward past one or more stages | **No.** The refusal names the stages skipped | - |
| Into or out of a list that is not a stage in the workflow file | **No.** The tool cannot tell what the move would mean | - |
| Into a list that does not exist, or is archived | **No.** Refused before any preview | - |
| Forward by one stage, into the last stage | Only under the two rules below | **Two people** |

Going back is always allowed because sending work back never claims progress that was not made. Going forward is
one stage at a time so that no stage's work is claimed without being done.

## Which moves need a second person

A move **into the last stage** needs a second person. The request must say who approved the move, by a role such as
"the pilot lead", in `approved_by`, and the person who confirms the preview must give a different name. A request
into the last stage with `approved_by` empty is refused. A confirmation that gives the approver's own name, in any
capitals or spacing, is refused.

For every other move `approved_by` must be empty, so that no record claims an approval nobody needed to give.

**What this does not do.** The tool cannot check that the approver exists or agreed. It records the words it is
given and refuses a confirmer who gives the same words. One person who gives two different names passes. The rule
makes the request say who approved, and puts that in the result record where a reviewer can ask them.

## What happens to a card with an incomplete checklist

- **Into the last stage: refused.** If any checklist item on the card is not ticked, the move is refused, and the
  refusal says how many are open, for example "THE CARD HAS 1 CHECKLIST ITEM NOT TICKED (2 of 3 are ticked)".
  There is no override in the tool. The way forward is to tick the items when the work is done, or to move the card
  by hand, which is then a person's own act.
- **Any other move: allowed, and shown.** The preview always says how many items are ticked, for example
  "1 of 3 items ticked, in 1 checklist. 2 ITEMS ARE OPEN." An unfinished checklist is normal for a card that is still being worked on.
- **A card with no checklist** has nothing open. It may go into the last stage with a second person. The preview
  says that nothing says the work was done either.
- **If the checklist changes after the preview**, in either direction, the confirmation is refused and a new
  preview is needed. That includes the same number of ticks on different items. The checklist is read once more
  just before the write.

A ticked box says a box was ticked, not that the work was done. That is why the last stage also needs a second
person.

## Other things that are refused

- The card is not in the list the request says it is in. The request states the list the person believes the card
  is in; a wrong belief stops the move, and the refusal says where the card is.
- The card is archived, or its board is closed or not on the sandbox allowlist.
- The workflow file is for another board.
- A fourth write sent from the same state folder within ten minutes. This is a brake on a loop. It counts every
  write that was sent, including one whose outcome is not known, and not one that Trello plainly refused. It counts
  only the records in that one folder, so a new folder, or a record removed by hand, is not counted.
- The source list is archived, or two open lists have the stage's name.
- The token's member is an observer of the board or not on it, or the token has expired or has no write scope.
- The board has 1000 cards or more.
- The card's title or the board's name, or the board's lists, changed after the preview.

## Position

"top" or "bottom", nothing finer. When a request asks to move a card from one list to another and the card is
already in the destination list, it is not moved again, wherever in that list it is; the tool says so, and says in
capitals if it is not at the position asked. To change its place there, a person makes a request from that list to
that same list, which is a reorder.

## Names

A stage's name is 1 to 40 plain characters. A list named with `[ ] < > |` a backtick or `@`, or with a character
that cannot be seen, cannot be a stage; the tool reports such a list as not existing.
