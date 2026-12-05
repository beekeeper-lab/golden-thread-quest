# Skill: check a Trello connection before trusting it

Reads, and only reads: which member the connection acts as, what its token may do and when the token expires, which
boards it reaches, and whether one board can be read. A board it cannot read is reported as INACCESSIBLE and never
as empty.

**It cannot write.** The tool has one way to send a request, and it sends a GET. An agent may run it with
`--source fake`. A run with `--source live` uses a person's key and token, from their own terminal.

## Commands

From the `participant` folder:

```
python3 -B skills/trello-verify-connection/verify.py check --source live --expected BOARDS.json
python3 -B skills/trello-verify-connection/verify.py check --source live --expected BOARDS.json --purpose write --warn-days 30
python3 -B skills/trello-verify-connection/verify.py probe --source live --board BOARD_ID
```

`--expected` is the boards the connection is meant to reach: `{"sandbox_boards": ["<board id>", ...]}`.
`--purpose` is `read` (the default) or `write`: what the connection is for, which decides whether write scope is more
than it needs. `--warn-days` is how many days before expiry to start warning (default 14). `--log FILE.txt` saves
the output with account details left out. `--source fake --state DIR` uses the made-up Trello in `fake_trello.py`.

## What the exit code means

| | `check` | `probe` |
|---|---|---|
| 0 | USABLE: nothing to look at | REACHABLE. If it has no list and no card: REACHABLE, AND EMPTY |
| 1 | NOT USABLE: rejected, expired, another member's token, may not read, an expected board not seen or not readable, or Trello could not be reached | INACCESSIBLE: Trello answered 401, 403 or 404. Nothing was read |
| 2 | The program failed, or the key or token was found in the output | COULD NOT BE CHECKED: no answer, or another answer |
| 3 | USABLE, WITH WARNINGS: each is named | |

**A warning is never a pass.** A job that goes on only at exit code 0 stops on a warning. The warnings: the token
expires within the warning days; it never expires; it may write and the purpose is to read; it may write to the
account or an organisation; it is for every board, or reaches boards the expected file does not list.

## What to tell a person

- **INACCESSIBLE is not EMPTY.** An expired or revoked token makes every board inaccessible. Run `check` to tell a
  bad token from one board that is out of reach.
- **Trello does not say why.** "Does not exist" and "not allowed" get the same kind of answer, and the tool does
  not guess.
- **What a token may do is read from Trello, with that token.** No write is tried, so that it could write is not
  shown, only that Trello says it may.
- **One address holds the token:** the one that reads the token's own record. Trello's API requires it. It is never
  shown or saved. Every other address, and the whole output, is searched for the key and the token before anything
  is shown or saved.
- **The member's id, username and name are shown on screen and not saved.** Board ids are saved. Board, list and
  card names are never asked for.
- **"Only reads were sent" is the tool's own list** on a real run. Against the made-up Trello, that Trello's own
  list of what it received can be compared with it.
