# The fixture: twenty-six made-up local records, and what became of each card

**Made by `fake_trello.py describe`. Every card, list and board here is made up.**

The records were made at the sync, 2026-11-20T08:00:00Z. Five were not refreshed by it and are older (6, 8, 15, 16 and 17). Since then, things were done on the made-up boards. The records were not touched.
The report is made as of 2026-11-21T04:00:00Z, so a record refreshed at the sync is 20 hours old. A record is stale when it is MORE than 24 hours old.

The last two columns are **typed as literals in `fake_trello.py`, not computed**: the state each record should be given under the rules. The tool does not read them.

Boards: `90b000000000000000000001` is the board the records are of. `90b000000000000000000002` is a second board on the allowlist. `90b000000000000000000003` is a board that is not on the allowlist.
The made-up Trello is at stage 3 of 3.

| # | Card | Short link | Recorded list | Record says archived | Record last refreshed | What was done on the board afterwards | State expected | Also true |
|---|---|---|---|---|---|---|---|---|
| 1 | `90c000000000000000000001` | `recon001` | `90d000000000000000000001` (Backlog) | no | 2026-11-20T08:00:00Z | nothing | **mapped** |  |
| 2 | `90c000000000000000000002` | `recon002` | `90d000000000000000000001` (Backlog) | no | 2026-11-20T08:00:00Z | nothing | **mapped** |  |
| 3 | `90c000000000000000000003` | `recon003` | `90d000000000000000000002` (Doing) | no | 2026-11-20T08:00:00Z | nothing | **mapped** |  |
| 4 | `90c000000000000000000004` | `recon004` | `90d000000000000000000003` (Review) | no | 2026-11-20T08:00:00Z | nothing | **mapped** |  |
| 5 | `90c000000000000000000005` | `recon005` | `90d000000000000000000004` (Done) | no | 2026-11-20T08:00:00Z | nothing | **mapped** |  |
| 6 | `90c000000000000000000006` | `recon006` | `90d000000000000000000002` (Doing) | no | 2026-11-20T04:00:00Z | nothing. Its record is exactly 24 hours old when the report is made, which is the limit and not over it | **mapped** |  |
| 7 | `90c000000000000000000007` | `recon007` | `90d000000000000000000001` (Backlog) | no | 2026-11-20T08:00:00Z | moved from Backlog to Doing | **moved** |  |
| 8 | `90c000000000000000000008` | `recon008` | `90d000000000000000000001` (Backlog) | no | 2026-11-19T22:00:00Z | moved from Backlog to Review. Its record is 30 hours old | **moved** | stale |
| 9 | `90c000000000000000000009` | `recon009` | `90d000000000000000000002` (Doing) | no | 2026-11-20T08:00:00Z | moved to the list Elsewhere on the second board | **moved** |  |
| 10 | `90c000000000000000000010` | `recon010` | `90d000000000000000000002` (Doing) | no | 2026-11-20T08:00:00Z | moved to a board that is not on the allowlist | **moved** |  |
| 11 | `90c000000000000000000011` | `recon011` | `90d000000000000000000003` (Review) | no | 2026-11-20T08:00:00Z | archived | **archived** |  |
| 12 | `90c000000000000000000012` | `recon012` | `90d000000000000000000005` (Icebox) | no | 2026-11-20T08:00:00Z | nothing was done to the card. Its list, Icebox, was archived | **archived** |  |
| 13 | `90c000000000000000000013` | `recon013` | `90d000000000000000000001` (Backlog) | no | 2026-11-20T08:00:00Z | moved from Backlog to Done, and then archived | **archived** | moved |
| 14 | `90c000000000000000000014` | `recon014` | `90d000000000000000000003` (Review) | no | 2026-11-20T08:00:00Z | deleted | **missing** |  |
| 15 | `90c000000000000000000015` | `recon015` | `90d000000000000000000003` (Review) | no | 2026-11-19T22:00:00Z | deleted. Its record is 30 hours old | **missing** | stale |
| 16 | `90c000000000000000000016` | `recon016` | `90d000000000000000000002` (Doing) | no | 2026-11-19T22:00:00Z | nothing. Its record is 30 hours old | **stale** |  |
| 17 | `90c000000000000000000017` | `recon017` | `90d000000000000000000002` (Doing) | no | 2026-11-20T03:59:59Z | nothing. Its record is 24 hours and one second old | **stale** |  |
| 18 | `90c000000000000000000018` | `recon018` | `90d000000000000000000001` (Backlog) | no | 2026-11-20T08:00:00Z | nothing. Trello answers 500 when asked about it | **failed** |  |
| 19 | `90c000000000000000000019` | `recon019` | `90d000000000000000000001` (Backlog) | no | 2026-11-20T08:00:00Z | nothing. Trello answers 429 (asked too often) when asked about it | **failed** |  |
| 20 | `90c000000000000000000020` | `recon020` | `90d000000000000000000001` (Backlog) | no | 2026-11-20T08:00:00Z | nothing. Trello cannot be reached when it is asked about | **failed** |  |
| 21 | `90c000000000000000000021` | `recon021` | `90d000000000000000000001` (Backlog) | no | 2026-11-20T08:00:00Z | nothing. Trello's answer about it cannot be read | **failed** |  |
| 22 | `90c000000000000000000022` | `recon022` | `90d000000000000000000001` (Backlog) | no | 2026-11-20T08:00:00Z | nothing. Trello answers 401 (not permitted) when asked about it | **failed** |  |
| 23 | `90c000000000000000000023` | `recon023` | `90d000000000000000000001` (Backlog) | no | 2026-11-20T08:00:00Z | nothing. Trello answers with a different card than the one asked about | **failed** |  |
| 24 | `90c000000000000000000024` | `recon024` | `90d000000000000000000005` (Icebox) | yes | 2026-11-20T08:00:00Z | nothing since. It was archived before the sync, and its record says so. (Its list was archived afterwards.) | **archived** |  |
| 25 | `90c000000000000000000025` | `recon025` | `90d000000000000000000002` (Doing) | no | 2026-11-20T08:00:00Z | moved to a NEW list that is also named Doing. A report that goes by the list's name would call it unchanged | **moved** |  |
| 26 | `90c000000000000000000026` | `recon026` | `90d000000000000000000004` (Done) | no | 2026-11-20T08:00:00Z | nothing was done to the card. Its list was renamed from Done to Shipped. A report that goes by the list's name would lose it | **mapped** |  |

Expected counts, typed as literals: mapped 7, moved 5, archived 4, missing 2, stale 2, failed 6. They sum to 26.

Which case each required kind of record is:

- **mapped**: 1 to 6, and 26 (its list was renamed, and it is still the same list).
- **moved to another list**: 7, 8 and 25 (the new list has the old list's name). **Moved to another board**: 9 and 10.
- **archived**: 11 (the card), 12 (its list), 13 (moved and archived), 24 (already archived when recorded).
- **missing**: 14 and 15.
- **stale**: 16 and 17. Card 6 is at the limit and is not stale.
- **failed to fetch**: 18 to 23, each for a different reason.
