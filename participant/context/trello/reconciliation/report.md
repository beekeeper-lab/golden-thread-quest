# Reconciliation · 90b000000000000000000001

**Written by a tool (`report.py`). Do not edit: it is made again from the records, the answers and the rules.**

- Local records: 26, of the board `90b000000000000000000001`. Records file SHA-256 `82eac1b3372af2b4`.
- Trello was asked at 2026-11-21T03:50:00Z, by each card's identifier. Answers file SHA-256 `aa4b94a5cb9b2adf`.
- This report is as of 2026-11-21T04:00:00Z, which is 0h 10m 00s after Trello was asked.
- A record is stale when it was last refreshed more than 24 hours before that time.
- Source: the made-up Trello; every card, list and board here is made up.

## Counts

Each record is in exactly one state: the first of failed, missing, archived, moved, stale, mapped that is true of it.

| State | Records |
|---|---|
| mapped | 7 |
| moved | 5 |
| archived | 4 |
| missing | 2 |
| stale | 2 |
| failed | 6 |
| **total considered** | **26** |

7 + 5 + 4 + 2 + 2 + 6 = 26, and the records file holds 26 records. **The counts sum to the total.**

Records last refreshed more than 24 hours ago, whatever their state: 4. Of those, 2 are counted as stale; the others are in an earlier state and say "also stale".

## Mapped

The card is on the board and in the list the record says. Found by its identifier.

| # | Card | Short link | Board | List | Record last refreshed | Also |
|---|---|---|---|---|---|---|
| 1 | `90c000000000000000000001` | `recon001` | `90b000000000000000000001` | `90d000000000000000000001` (Backlog) | 20h 00m 00s before |  |
| 2 | `90c000000000000000000002` | `recon002` | `90b000000000000000000001` | `90d000000000000000000001` (Backlog) | 20h 00m 00s before |  |
| 3 | `90c000000000000000000003` | `recon003` | `90b000000000000000000001` | `90d000000000000000000002` (Doing) | 20h 00m 00s before |  |
| 4 | `90c000000000000000000004` | `recon004` | `90b000000000000000000001` | `90d000000000000000000003` (Review) | 20h 00m 00s before |  |
| 5 | `90c000000000000000000005` | `recon005` | `90b000000000000000000001` | `90d000000000000000000004` (Shipped) | 20h 00m 00s before |  |
| 6 | `90c000000000000000000006` | `recon006` | `90b000000000000000000001` | `90d000000000000000000002` (Doing) | 24h 00m 00s before |  |
| 26 | `90c000000000000000000026` | `recon026` | `90b000000000000000000001` | `90d000000000000000000004` (Shipped) | 20h 00m 00s before |  |

## Exceptions

Every record that is not mapped: 19.

### moved: 5

| # | Card | Short link | Reason | Error class | Next action | Also | Record's age and the limit | Fetch log |
|---|---|---|---|---|---|---|---|---|
| 7 | `90c000000000000000000007` | `recon007` | the same card, found by its identifier, is now in another list: `90d000000000000000000001` → `90d000000000000000000002`. The list it is in now is named `Doing` | none: Trello answered | refresh the record |  |  | line 0011: `0011 GET /cards/90c000000000000000000007 200 answered`; line 0005: `0005 GET /lists/90d000000000000000000002 200 answered` |
| 8 | `90c000000000000000000008` | `recon008` | the same card, found by its identifier, is now in another list: `90d000000000000000000001` → `90d000000000000000000003`. The list it is in now is named `Review` | none: Trello answered | refresh the record | stale | 30h 00m 00s; the limit is 24h | line 0012: `0012 GET /cards/90c000000000000000000008 200 answered`; line 0007: `0007 GET /lists/90d000000000000000000003 200 answered` |
| 9 | `90c000000000000000000009` | `recon009` | the same card, found by its identifier, is now on another board: board `90b000000000000000000001` → `90b000000000000000000002`, list `90d000000000000000000002` → `90d000000000000000000006`. The list it is in now is named `Elsewhere` | none: Trello answered | refresh the record |  |  | line 0013: `0013 GET /cards/90c000000000000000000009 200 answered`; line 0014: `0014 GET /lists/90d000000000000000000006 200 answered` |
| 10 | `90c000000000000000000010` | `recon010` | the same card, found by its identifier, is now on another board: board `90b000000000000000000001` → `90b000000000000000000003`, list `90d000000000000000000002` → `90d000000000000000000008`. That board is not on the allowlist, so nothing more was asked about it | none: Trello answered | decide whether that board belongs on the allowlist; until then this record cannot be kept up to date |  |  | line 0015: `0015 GET /cards/90c000000000000000000010 200 answered` |
| 25 | `90c000000000000000000025` | `recon025` | the same card, found by its identifier, is now in another list: `90d000000000000000000002` → `90d000000000000000000007`. The list it is in now is named `Doing` | none: Trello answered | refresh the record |  |  | line 0031: `0031 GET /cards/90c000000000000000000025 200 answered`; line 0032: `0032 GET /lists/90d000000000000000000007 200 answered` |

### archived: 4

| # | Card | Short link | Reason | Error class | Next action | Also | Record's age and the limit | Fetch log |
|---|---|---|---|---|---|---|---|---|
| 11 | `90c000000000000000000011` | `recon011` | the card is archived. The record does not say so. The list it is in now is named `Review` | none: Trello answered | refresh the record, or retire it if archived cards are not kept |  |  | line 0016: `0016 GET /cards/90c000000000000000000011 200 answered`; line 0007: `0007 GET /lists/90d000000000000000000003 200 answered` |
| 12 | `90c000000000000000000012` | `recon012` | the list the card is in (`90d000000000000000000005`) is archived. The record does not say so. The list it is in now is named `Icebox` | none: Trello answered | refresh the record, or retire it if archived cards are not kept |  |  | line 0017: `0017 GET /cards/90c000000000000000000012 200 answered`; line 0018: `0018 GET /lists/90d000000000000000000005 200 answered` |
| 13 | `90c000000000000000000013` | `recon013` | the card is archived. The record does not say so. The list it is in now is named `Shipped` | none: Trello answered | refresh the record, or retire it if archived cards are not kept | moved (in another list: `90d000000000000000000001` → `90d000000000000000000004`) |  | line 0019: `0019 GET /cards/90c000000000000000000013 200 answered`; line 0009: `0009 GET /lists/90d000000000000000000004 200 answered` |
| 24 | `90c000000000000000000024` | `recon024` | the card is archived, and so is the list it is in (`90d000000000000000000005`), as the record already says. The list it is in now is named `Icebox` | none: Trello answered | nothing to do: the record already says so |  |  | line 0030: `0030 GET /cards/90c000000000000000000024 200 answered`; line 0018: `0018 GET /lists/90d000000000000000000005 200 answered` |

### missing: 2

| # | Card | Short link | Reason | Error class | Next action | Also | Record's age and the limit | Fetch log |
|---|---|---|---|---|---|---|---|---|
| 14 | `90c000000000000000000014` | `recon014` | Trello says there is no card with this identifier (404). It was deleted; or, if Trello answers 404 for that too, it is on a board this token's member cannot see. From here the two cannot be told apart | none: Trello answered 404 | look for it in Trello by its short link; if it is gone, retire the record |  |  | line 0020: `0020 GET /cards/90c000000000000000000014 404 no such card` |
| 15 | `90c000000000000000000015` | `recon015` | Trello says there is no card with this identifier (404). It was deleted; or, if Trello answers 404 for that too, it is on a board this token's member cannot see. From here the two cannot be told apart | none: Trello answered 404 | look for it in Trello by its short link; if it is gone, retire the record | stale | 30h 00m 00s; the limit is 24h | line 0021: `0021 GET /cards/90c000000000000000000015 404 no such card` |

### stale: 2

| # | Card | Short link | Reason | Error class | Next action | Also | Record's age and the limit | Fetch log |
|---|---|---|---|---|---|---|---|---|
| 16 | `90c000000000000000000016` | `recon016` | the card is where the record says, and the record was last refreshed 30h 00m 00s before the time of this report. The limit is 24h | none: Trello answered | refresh the record: sync again |  | 30h 00m 00s; the limit is 24h | line 0022: `0022 GET /cards/90c000000000000000000016 200 answered`; line 0005: `0005 GET /lists/90d000000000000000000002 200 answered` |
| 17 | `90c000000000000000000017` | `recon017` | the card is where the record says, and the record was last refreshed 24h 00m 01s before the time of this report. The limit is 24h | none: Trello answered | refresh the record: sync again |  | 24h 00m 01s; the limit is 24h | line 0023: `0023 GET /cards/90c000000000000000000017 200 answered`; line 0005: `0005 GET /lists/90d000000000000000000002 200 answered` |

### failed: 6

| # | Card | Short link | Reason | Error class | Next action | Also | Record's age and the limit | Fetch log |
|---|---|---|---|---|---|---|---|---|
| 18 | `90c000000000000000000018` | `recon018` | Trello gave no usable answer about the card | Trello's own error | fetch again later |  |  | line 0024: `0024 GET /cards/90c000000000000000000018 500 failed: Trello's own error` |
| 19 | `90c000000000000000000019` | `recon019` | Trello gave no usable answer about the card | asked too often | wait, then fetch again |  |  | line 0025: `0025 GET /cards/90c000000000000000000019 429 failed: asked too often` |
| 20 | `90c000000000000000000020` | `recon020` | Trello could not be reached, so nothing is known about the card | could not be reached | check the connection, then fetch again |  |  | line 0026: `0026 GET /cards/90c000000000000000000020 none failed: could not be reached` |
| 21 | `90c000000000000000000021` | `recon021` | Trello gave no usable answer about the card | answer cannot be read | fetch again; if it repeats, look at the card in Trello by its short link |  |  | line 0027: `0027 GET /cards/90c000000000000000000021 200 failed: answer cannot be read` |
| 22 | `90c000000000000000000022` | `recon022` | Trello gave no usable answer about the card | not permitted | check that the token is valid and that its member can see the card's board, then fetch again |  |  | line 0028: `0028 GET /cards/90c000000000000000000022 401 failed: not permitted` |
| 23 | `90c000000000000000000023` | `recon023` | Trello gave no usable answer about the card | answer cannot be read | fetch again; if it repeats, look at the card in Trello by its short link |  |  | line 0029: `0029 GET /cards/90c000000000000000000023 200 failed: answer cannot be read` |

The fetch log given has SHA-256 `3a0f643e82041348`. A line is quoted above only if it reads exactly as the answer says the request went: that card or that list, that status, that outcome.

## Trend

The counts of the last 3 runs kept in the history, this one last. Each line is one report.

| Report as of | Trello asked at | Total | mapped | moved | archived | missing | stale | failed |
|---|---|---|---|---|---|---|---|---|
| 2026-11-20T09:00:00Z | 2026-11-20T08:50:00Z | 26 | 25 | 0 | 1 | 0 | 0 | 0 |
| 2026-11-20T16:00:00Z | 2026-11-20T15:50:00Z | 26 | 21 | 1 | 2 | 1 | 0 | 1 |
| 2026-11-21T04:00:00Z | 2026-11-21T03:50:00Z | 26 | 7 | 5 | 4 | 2 | 2 | 6 |

## What this report cannot tell

- A card Trello answers 404 for is **missing** here. It may be deleted. Whether Trello also answers 404 for a card on a board this token's member cannot see has not been checked; if it answers "not permitted" instead, that card is **failed**.
- A closed board is not noticed: Trello is asked about cards and lists, never about the board itself.
- A record's state is what was true when Trello was asked. A card can have moved since.
- **mapped** means the board, the list and the card's identifier agree with the record. It says nothing about the card's title, text, labels or members: the records do not hold them.
- An archived card that was also moved is counted as archived; a moved card with an old record is counted as moved. The "also" column says so.
- A list is named here only if a person wrote its name in the rules file.
