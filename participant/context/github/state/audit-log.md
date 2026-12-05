# Audit log: issues closed and reopened

Written by `participant/skills/github-close-reopen/state.py confirm`, one entry for each confirmation after which something was, or may have been,
written at GitHub. A write that GitHub plainly refused, with the issue read back unchanged, has no entry.
It is only added to. Each entry ends with a checksum of itself and of the entry before it: `state.py audit` checks them.
The owner's name is left out of the repository, and the account is never named.

## Entry 1

- time: 2026-12-01 02:12:08 UTC
- repository: [owner]/gtq-sandbox
- issue: 4
- action: close
- reason: not planned
- note: "A test for the close-reopen quest: nothing is wrong with this issue."
- duplicate of: none
- outcome: written
- state read back: closed
- reason read back: "not_planned"
- comment id: 7298352535
- event id: 37774588889
- actor: [the token's account], read from GitHub with the token (GET /user). The account's name and id are not saved
- confirmed by: the participant
- preview fingerprint: 3b5c879a5a06
- previous entry: none
- entry checksum: 2b844b3b601bd1e9a1ed2f90f25742e44dc8d168b73b9310818af0282b037fbb

## Entry 2

- time: 2026-12-01 02:12:32 UTC
- repository: [owner]/gtq-sandbox
- issue: 4
- action: reopen
- reason: closed in error
- note: "The close was only a test for the close-reopen quest."
- duplicate of: none
- outcome: written
- state read back: open
- reason read back: "reopened"
- comment id: 7298359805
- event id: 37774615775
- actor: [the token's account], read from GitHub with the token (GET /user). The account's name and id are not saved
- confirmed by: the participant
- preview fingerprint: 53b9ab7ffed7
- previous entry: 2b844b3b601bd1e9a1ed2f90f25742e44dc8d168b73b9310818af0282b037fbb
- entry checksum: 0ff1a667aac5495453f41ff412696d18a00e304a4f8b10bf57100c21c65e0e0a
