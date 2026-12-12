# Rules for recommending the next Trello card

Written by `participant/skills/trello-next-work/rank.py rules`. Do not edit it: run it again. These are the rules
the ranking follows, stated from the same file that does the ranking.

**The recommendation is advice.** It moves nothing, assigns nothing and changes nothing in Trello. It is worked out
from a local copy of the board, made earlier by `sync.py copy`, which only reads.

## What goes in

- **One local records file.** For each card: `id`, its short link, `idList`, `closed`, `pos`, `due`, `dueComplete`,
  the names of its `labels` and how many have no name, two facts from `idMembers` (is the token's member on it, how
  many others are), the checklist counts from `badges`, the short links its description names in "Blocked by:"
  lines and how many such lines could not be read, which of these Trello gave in a shape that could not be read,
  `dateLastActivity` (kept and not used), and its title. The title is kept for a person to read on screen. **The
  ranking never reads a title.** Descriptions are not kept.
- **One rules file, written by a person.** The board, its stages in order, the labels that matter in order, the
  label that means blocked, and the order of the criteria. A different rules file gives a different ranking.
- **One clock value,** given with `--now`. The computer's clock is never read. The same records, the same rules file
  and the same clock value always give the same recommendation, byte for byte.

## The three groups

Every card goes in exactly one.

| Group | When | Field |
|---|---|---|
| **Excluded: never recommended** | The card is archived, its list is archived, its list is not a stage, or it is in the last stage | `closed`, `idList` |
| **Ranked last: never the recommendation** | The card is blocked, or it has members and the token's member is not one of them | the description's "Blocked by:" lines, `labels`, `idMembers` |
| **Ranked** | Everything else | |

**An archived card is never recommended.** It is listed under Excluded with the reason, so that it can be seen that
it was read and left out.

## Blocked

A card is blocked when any of these holds. The reason says which.

1. **Its description has a line `Blocked by: <short link>`** (or the card's address, `https://trello.com/c/<short link>`).
   The blocker is looked up **in the local copy**. The card is blocked unless the blocker is archived or in the last
   stage. **The blocker is named**, with where it is.
2. **The blocker is not in the local copy.** It cannot be checked, so the card is treated as blocked, and the reason
   says CANNOT CHECK.
3. **A line of the description says "blocked by" and cannot be read as a short link.** Treated as blocked. The
   reason says the board does not name the blocker in a form that can be checked.
4. **The card has the label the rules file names as meaning blocked.** Blocked; the board does not say by what.

A blocked card is ranked last and is never the recommendation. If it would have ranked above the recommendation, it
is listed beside the recommendation, because unblocking it may matter more.

A description can only move **its own card down**, which moves the cards below it up one place. Nothing written in
a title or a description can move its own card up, switch off a warning or change a rule: titles are not read, and
the only thing read from a description is that one line. Anyone who can edit a card can make it look blocked.

A line counts as saying "blocked by" when it has those two words, in any capitals, with anything that is not a
letter between or around them. A blocker written in other words is not seen.

A label on a card is matched with a label in the rules file with capitals ignored. The local copy keeps only plain
characters of a label's name, so a label "blocked" followed by a symbol still counts as the label `blocked`.

## The order of the ranked cards

The first criterion on which two cards differ decides. There are no weights and no score. This is the order unless
the rules file gives another.

| # | Criterion | Field | Order |
|---|---|---|---|
| 1 | stage | `idList` | A card in a stage after the first (started) before a card in the first stage (not started) |
| 2 | due | `due`, `dueComplete` | Earliest first, so overdue first. A date marked complete is not pending and counts as none |
| 3 | labels | `labels` | The card's best label on the rules file's priority list |
| 4 | members | `idMembers` | A card the token's member is on before a card nobody is on |
| 5 | checklist | `badges` | The larger share of checklist items ticked first |
| 6 | position | `pos` | Nearer the top of its own list first |
| | then | `id` | Lower first: the older card |

**Position is a signal, not an order.** The top of one list is not comparable with the top of another, and a card is
often at the top because it was added last. So it is the last criterion. Two cards of one list with the same `pos`
share a place, and the `id` decides between them.

## Ties

**A tie on one criterion is broken by the next one.** The last is the card's `id`, lower first, which is the older
card: the first eight characters of a Trello id are the time the card was made. No two cards have the same id, so
there is never an undecided tie, and the order never depends on the order of the cards in the file. Where a later
criterion decided, the reason names the criteria on which the two cards are equal and says "this is the tie-break".

## Missing fields

- A missing field is **never filled in** and never guessed.
- On that criterion the card goes **after every card that has a value**.
- **Confidence falls one step for each:** no due date, no label on the priority list, no member, no checklist item.
  High, then medium, then low. The scale stops at low.
- Every missing field is listed under "Missing fields" in the recommendation, and in the card's own reasons.
- A due date marked complete is not missing. It is not pending, and the reason says so.
- A field Trello gave in a shape that could not be read when the copy was made is reported as "could not be read",
  and lowers confidence the same way.

Confidence says how complete and how fresh the data is. **It does not say the advice is good.**

## A stale local copy

- The local copy is **stale** when its `copied_at` is more than **24 hours** before the clock value. Exactly 24
  hours is not stale. One second more is.
- When it is stale, **every card carries a warning**: the recommendation, every ranked card, every card ranked last
  and every excluded card. The warning says how old the copy is and what may have changed.
- A stale copy costs every card one step of confidence.
- A recommendation is still written. It says to copy the board again before acting on it.
- `copied_at` is a field of the local file, not of Trello. Every other reason cites a Trello field.

## What every reason must have

**Each reason names the recorded field it came from.** A reason with no field behind it is not written.

## What the rules do not do

- They do not weigh a due date against a label. The order is strict, and another rules file gives another answer.
- They do not know what a card is about, how large it is, or who is asking.
- They do not know a blocker that nobody wrote down as a "Blocked by:" line or a label.
- They do not tell a card that was just started from one that has sat in a started stage for a month.
- They do not refresh a stale copy.

## What the rules file `rules-demo.json` says

- Board: `80b000000000000000000001`.
- Stages, in order: `To do`, `Doing`, `Review`, `Done`. `To do` is "not started". `Done` is the last stage: its cards are excluded.
- Label priority: `bug`, `feature`.
- The label that means blocked: `blocked`.
- The order of the criteria: stage, due, labels, members, checklist, position, then `id`.
