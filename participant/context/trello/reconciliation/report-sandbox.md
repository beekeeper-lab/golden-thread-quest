# Reconciliation · 6afdf376f8b9111df7e27f99

**Written by a tool (`report.py`). Do not edit: it is made again from the records, the answers and the rules.**

- Local records: 9, of the board `6afdf376f8b9111df7e27f99`. Records file SHA-256 `41a4fa271dfada30`.
- Trello was asked at 2026-11-30T17:31:24Z, by each card's identifier. Answers file SHA-256 `1a08c0e7794783e5`.
- This report is as of 2026-11-30T17:31:28Z, which is 0h 00m 04s after Trello was asked.
- A record is stale when it was last refreshed more than 24 hours before that time.
- Source: a real Trello.

## Counts

Each record is in exactly one state: the first of failed, missing, archived, moved, stale, mapped that is true of it.

| State | Records |
|---|---|
| mapped | 6 |
| moved | 1 |
| archived | 2 |
| missing | 0 |
| stale | 0 |
| failed | 0 |
| **total considered** | **9** |

6 + 1 + 2 + 0 + 0 + 0 = 9, and the records file holds 9 records. **The counts sum to the total.**

Records last refreshed more than 24 hours ago, whatever their state: 0. Of those, 0 are counted as stale; the others are in an earlier state and say "also stale".

## Mapped

The card is on the board and in the list the record says. Found by its identifier.

| # | Card | Short link | Board | List | Record last refreshed | Also |
|---|---|---|---|---|---|---|
| 1 | `6afdf6548fe01fabfda31f8c` | `wIsPKbjw` | `6afdf376f8b9111df7e27f99` | `6afdf3911014b50669965df7` (Backlog) | 0h 00m 29s before |  |
| 5 | `6afdf65638df50999c980d80` | `p6m0OaAc` | `6afdf376f8b9111df7e27f99` | `6afdf3972df276a7f6779970` (Review) | 0h 00m 29s before |  |
| 6 | `6afdf6592253e548ed311415` | `AhemHZ4a` | `6afdf376f8b9111df7e27f99` | `6afdf3997e1fced74c8bfb57` (Done) | 0h 00m 29s before |  |
| 7 | `6afdf65a3f4459240c50778b` | `UWbR4ceR` | `6afdf376f8b9111df7e27f99` | `6afdf3997e1fced74c8bfb57` (Done) | 0h 00m 29s before |  |
| 8 | `6b00b32ea6e47268f6721469` | `9hsNtGfm` | `6afdf376f8b9111df7e27f99` | `6afdf3911014b50669965df7` (Backlog) | 0h 00m 29s before |  |
| 9 | `6b0b7d61a62bff2c5bc785ef` | `L9i2AdZk` | `6afdf376f8b9111df7e27f99` | `6afdf3957e2f7562515212f7` (Doing) | 0h 00m 29s before |  |

## Exceptions

Every record that is not mapped: 3.

### moved: 1

| # | Card | Short link | Reason | Error class | Next action | Also | Record's age and the limit | Fetch log |
|---|---|---|---|---|---|---|---|---|
| 2 | `6afdf6556fec70bd2959905f` | `cr8GCZw8` | the same card, found by its identifier, is now in another list: `6afdf3911014b50669965df7` → `6afdf3957e2f7562515212f7`. The list it is in now is named `Doing` | none: Trello answered | refresh the record |  |  | line 0003: `0003 GET /cards/6afdf6556fec70bd2959905f 200 answered`; line 0004: `0004 GET /lists/6afdf3957e2f7562515212f7 200 answered` |

### archived: 2

| # | Card | Short link | Reason | Error class | Next action | Also | Record's age and the limit | Fetch log |
|---|---|---|---|---|---|---|---|---|
| 3 | `6afdf655971ad373884d985b` | `TjQwTg9X` | the card is archived, as the record already says. The list it is in now is named `Backlog` | none: Trello answered | nothing to do: the record already says so |  |  | line 0005: `0005 GET /cards/6afdf655971ad373884d985b 200 answered`; line 0002: `0002 GET /lists/6afdf3911014b50669965df7 200 answered` |
| 4 | `6afdf656247d17022a5c57a8` | `NK9VSbsM` | the card is archived, as the record already says. The list it is in now is named `Backlog` | none: Trello answered | nothing to do: the record already says so |  |  | line 0006: `0006 GET /cards/6afdf656247d17022a5c57a8 200 answered`; line 0002: `0002 GET /lists/6afdf3911014b50669965df7 200 answered` |

### missing: 0

None.

### stale: 0

None.

### failed: 0

None.

The fetch log given has SHA-256 `8387ab84b8a1981f`. A line is quoted above only if it reads exactly as the answer says the request went: that card or that list, that status, that outcome.

## Trend

The counts of the last 2 runs kept in the history, this one last. Each line is one report.

| Report as of | Trello asked at | Total | mapped | moved | archived | missing | stale | failed |
|---|---|---|---|---|---|---|---|---|
| 2026-11-30T17:31:02Z | 2026-11-30T17:30:59Z | 9 | 7 | 0 | 2 | 0 | 0 | 0 |
| 2026-11-30T17:31:28Z | 2026-11-30T17:31:24Z | 9 | 6 | 1 | 2 | 0 | 0 | 0 |

## What this report cannot tell

- A card Trello answers 404 for is **missing** here. It may be deleted. Whether Trello also answers 404 for a card on a board this token's member cannot see has not been checked; if it answers "not permitted" instead, that card is **failed**.
- A closed board is not noticed: Trello is asked about cards and lists, never about the board itself.
- A record's state is what was true when Trello was asked. A card can have moved since.
- **mapped** means the board, the list and the card's identifier agree with the record. It says nothing about the card's title, text, labels or members: the records do not hold them.
- An archived card that was also moved is counted as archived; a moved card with an old record is counted as moved. The "also" column says so.
- A list is named here only if a person wrote its name in the rules file.
