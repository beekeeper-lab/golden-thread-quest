# Result record: one GitHub issue made in steps

- Repository: [owner]/gtq-sandbox (its id at GitHub is not saved: for a public repository it would lead to the owner's name)
- Issue: number 5 (issue id 6725372148)
- Key: gtq-idempotent-write-1, stored as the last line of the issue's text and of the comment
- Request: write-request.json
- Status: complete
- Step 1, the issue: already there before this run. Identifier: issue id 6725372148
- Step 2, the labels: added by this run: documentation, enhancement. The read-back value: the issue has "documentation", "enhancement"
- Step 3, the comment: posted by this run: comment id 7317914631
- Identifier of the comment: comment id 7317914631
- Finished at: 2026-12-01 16:37:32 UTC
- Confirmed by: the participant, at 2026-12-01 16:37:22 UTC
- Account: [the token's account], read from GitHub with the token
- Preview: fingerprint c8d610190b24, made 2026-12-01 16:37:16 UTC
- Every confirmation that sent a write for this key, by this state folder's record, in order: 9acfbf89c74a, c8d610190b24
- Read back from GitHub after the last step: as asked: one issue with the key, its title and text, its labels, and one comment with the key
- To reverse: close the issue by hand. GitHub does not let an issue be deleted with a token of this kind
