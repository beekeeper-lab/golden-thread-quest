# Notes on the Trello connection check

Written by hand, by an AI assistant (Claude), from the saved output of the participant's real run on 2026-12-01 and
from the tool's own code. The run is `logs/verify-run.txt` and `logs/denied-run.txt` in the attempt
`participant/evidence/trello-verify-connection/trello-attempt-017/`.

## What the check does not prove

- **That the token can be used to write.** Trello's record of the token says it may. No write is tried, because the
  check only reads. "May write" is Trello's word, read with that token.
- **Which boards the token can read in all.** The list is Trello's list of the boards the member is a member of. A
  board the member can see only through a workspace, or because it is public, can be read with the token and is not
  listed or counted.
- **That only reads were sent, by anything but the tool's own account.** On a real run nothing outside the tool
  watches what it sends. The tool has no code that sends anything but a GET, and a test reads every request it builds
  for a real connection. That is the evidence. It is not a record made by Trello.
- **Who the member is, to a reader of the saved files.** The member's id, username and name were shown on the
  participant's screen and are not saved. The saved record gives a code worked out from the id. A reader can see that
  a member was read from the connection, and cannot see which.
- **That a board which exists and is refused is reported as inaccessible, on the real Trello.** The real token can
  reach every board of its member, so there is no real board it is locked out of. The real denied run asked for an
  invented board id, which Trello answered with 404. A board that exists and belongs to someone else is shown against
  a made-up Trello only.
- **That the token is the one a job will use tomorrow,** or that nobody else holds a copy of it.
- **Anything about tomorrow.** The check says what was true when it ran. It has to be run again to notice a change.

## Is the token's scope broader than needed?

Yes, much. This is what the real run reported.

| What the token may do | Needed to read a sandbox board? |
|---|---|
| Read boards, every board of the member | Reading, yes. Every board, no: one board is needed, and the member has 19 |
| **Write to boards** | No |
| **Write to the member's account** | No |
| **Write to organisations (workspaces)** | No |
| It **never expires** | No. An expiry is what limits a leak |

Trello's record says the token was made on 2026-11-28. The pilot's quests that write to the sandbox board do need
write scope on boards. They do not need write on the account or on workspaces, and they do not need a token with no
expiry.

A token for a connection that only reads should be made with read scope alone, and with an expiry. Trello's ordinary
tokens cannot be narrowed to one board, so "every board of the member" cannot be put right with a token: the check
notes it and does not warn of it. It does warn that the member has 18 boards the expected file does not list.

**What the assistant suggests, for the participant to decide.** Keep this token for the write quests only and revoke
it when the pilot ends. For anything that only reads, make a second token with read scope and a 30-day expiry.

## How a revoked or expired token would be noticed

**By running the check.** Nothing notices by itself.

- **Revoked, or already expired.** Trello answers 401 to the first request. The check stops there and ends
  `RESULT: NOT USABLE. TRELLO REJECTED THE KEY OR THE TOKEN (401)`, with exit code 1. It asks for nothing else, so no
  board is read and none is reported as empty. A `probe` of any board with that token ends `INACCESSIBLE`, exit code
  1, with the words "THIS IS NOT AN EMPTY BOARD".
- **About to expire.** If the token has an expiry within 14 days, the check ends with a warning that gives the date
  and the days left, and with **exit code 4**, which nothing else uses. A job that carries on at 0, or at 0 and 3,
  stops at 4.
- **This token.** It never expires, so it will never be noticed that way. The check says so every time, as a warning:
  "THE TOKEN NEVER EXPIRES. If it leaks, it works until someone revokes it by hand."

**What that takes.** A job that reads Trello has to run `check` first and stop on any exit code but the ones it has
decided to accept. A job that skips the check, or ignores its exit code, is back in the quest's story. And the check
cannot tell a revoked token from a wrong one, or from Trello being unreachable for a different reason than it says:
it reports the status Trello gave.
