# Result records: one issue closed, then reopened

Put together by `scripts/assemble_records.py` of the attempt `github-attempt-013` from the two records the tool saved, `close-reopen-1-closed.md` and
`close-reopen-2-reopened.md`, beside this file. Each is given whole and unchanged. They are of the real run against the sandbox repository.

"Confirmed by" is the fixed words "the participant": the records hold no person's name.

## 1. The close

- Repository: [owner]/gtq-sandbox (its id at GitHub is not saved: for a public repository it would lead to the owner's name)
- Issue: number 4 (issue id 6566628322)
- Request: close-request.json
- Action: close. Reason: "not planned"
- Note: "A test for the close-reopen quest: nothing is wrong with this issue."
- Status: written
- State before: open, with the reason none given. State asked: closed, with the reason "not_planned"
- Identifier of what was created: comment id 7298352535, the comment that says the reason
- Identifier of what was changed: GitHub's event id 37774588889, the change of state in the issue's own history
- The read-back value: state closed, with the reason "not_planned"
- Written at: 2026-12-01 02:12:08 UTC
- Confirmed by: the participant, at 2026-12-01 02:12:02 UTC
- Account: [the token's account], read from GitHub with the token
- Preview: fingerprint 3b5c879a5a06, made 2026-12-01 02:11:51 UTC
- Audit log: entry 1
- Read back from GitHub after the writes: as asked: the state, the reason, the comment once and one new event
- To reverse: reopen it with a request whose reason is "closed in error"

## 2. The reopen

- Repository: [owner]/gtq-sandbox (its id at GitHub is not saved: for a public repository it would lead to the owner's name)
- Issue: number 4 (issue id 6566628322)
- Request: reopen-request.json
- Action: reopen. Reason: "closed in error"
- Note: "The close was only a test for the close-reopen quest."
- Status: written
- State before: closed, with the reason "not_planned". State asked: open, with the reason "reopened"
- Identifier of what was created: comment id 7298359805, the comment that says the reason
- Identifier of what was changed: GitHub's event id 37774615775, the change of state in the issue's own history
- The read-back value: state open, with the reason "reopened"
- Written at: 2026-12-01 02:12:32 UTC
- Confirmed by: the participant, at 2026-12-01 02:12:26 UTC
- Account: [the token's account], read from GitHub with the token
- Preview: fingerprint 53b9ab7ffed7, made 2026-12-01 02:12:21 UTC
- Audit log: entry 2
- Read back from GitHub after the writes: as asked: the state, the reason, the comment once and one new event
- To reverse: close it again with a request that gives a reason to close it
