# Skill: check that a GitHub issue leads to what delivered it, and say so on the issue

Follows one issue's delivery chain (pull request, commit, CI run, test result, evidence file), reports every link
that does not resolve, and posts the chain on the issue as one comment, after a preview and a confirmation. A pull
request that was closed without merging is reported as that, and is never presented as delivery.

**It writes to GitHub.** One comment, only to a repository on the sandbox allowlist file, only by `confirm`, and only
after a person has read the preview and given its fingerprint. An agent must never run `confirm --source live`: a
real write is a person's, at their own terminal, and the tool refuses a real write that was not started from one.

## Commands

From the `participant` folder:

```
python3 -B skills/github-link-delivery/link.py check   --source live --chain CHAIN.json --state DIR
python3 -B skills/github-link-delivery/link.py preview --source live --chain CHAIN.json --allowlist ALLOWLIST.json --state DIR
python3 -B skills/github-link-delivery/link.py confirm --source live --chain CHAIN.json --allowlist ALLOWLIST.json --state DIR --fingerprint CODE --confirmed-by NAME
```

`--source fake` uses the made-up GitHub in `fake_github.py`, kept in the state folder. `--log FILE.txt` saves the
output with the owner's name left out. `--result FILE.md` (confirm) saves the result record.

Exit codes: 0 done, whole, or nothing to do. 1 refused, and nothing was written by this run. 2 a person needs to
look. 3 a write was sent and it is not known whether it happened. 5 (`check`) the chain is not whole, or a
cross-reference in the comment does not resolve. 6 (`check`) every link resolves, and the comment is not the text the
chain gives now: it is out of date, or was edited.

The token comes from the environment variable `GITHUB_TOKEN`. It goes in a header, never in an address, and the
output is searched for it before it is shown or saved. A fine-grained token needs: Issues read and write; Pull
requests, Contents and Actions read-only.

## The chain file

```
{"repository": "owner/name", "issue": 6, "pull_request": 8, "evidence": "evidence/issue-6-test-output.txt"}
```

It may also hold `ci_run` (a run's id), `test` (the job's name) and `evidence_sha256`. What it leaves out is found.
It holds the owner's name: keep it where Git does not look.

## The five links, and when each resolves

| Link | Resolves when |
|---|---|
| Pull request | It is **merged**: the pull request reads merged, GitHub's merge check answers 204, and both agree. Its title or text mentions the issue, as `#6` or by the issue's address |
| Commit | The pull request's merge commit exists, and the main branch holds it |
| CI run | It ran **for that commit**, is completed, and its conclusion is success. If not named, it is the one run started by the commit reaching the main branch |
| Test result | One job of that run, completed, with the conclusion success |
| Evidence file | A file is at that path **as it stood at that commit**, is not empty, and has the hash named, if one is named |

**How merged is told from only opened.** A pull request's `state` is `closed` both when it was merged and when it
was thrown away. GitHub can also give a closed, unmerged pull request a `merge_commit_sha`. So neither is believed.
The tool reads `merged`, asks GitHub's own merge check, and then looks for the merge commit on the main branch.

Every other pull request that mentions the issue is listed with its state. One that is closed without merging, or
still open, is named in the comment as **not delivery**.

## What `check` does

Part 1 follows the chain the chain file gives. Part 2 reads the issue back: it finds the delivery comment, reads
each cross-reference out of the comment's text, and follows those. A link that does not resolve is reported with
what it points to. `check` has no way to write.

## What the comment holds

Numbers, a commit, a path, a hash, times and states, all read from GitHub, and the workflow's and the job's names.
Those two names are written by whoever can change the workflow file. They must be plain keyboard text with no
backtick, or the chain does not resolve, and they are put between backticks, where GitHub makes no link and
tells nobody. The preview tells the person to read them. The comment holds no text of the issue, of a pull request
or of the evidence file. The evidence file is pointed to by its path and its sha256 and is never copied.

Its last line is a mark that does not show on the page: `<!-- gtq-delivery-chain: issue-6-pull-8 -->`.

## Running it again

A rerun reads every comment on the issue for the mark, and counts a comment only if this account posted it.

| What is found | What happens |
|---|---|
| One, with exactly the text the chain gives now | Nothing to do. No fingerprint is issued |
| One, with another text | Refused. It is not written over, and no second one is posted |
| One by another account | Refused. Anyone can type a mark |
| Another delivery-chain comment by this account, for another pull request or with its mark altered | Refused. One issue carries one delivery comment from this tool |
| Two or more | Refused |
| None, and this state folder remembers a comment's id | Refused. It was deleted, and a person decides |
| A write was sent and no answer came | The issue is read four times over six seconds. If the comment is there, the run carries on. If not: exit 3, and the next preview says so in capitals |

## What it cannot do

- **GitHub has no "post only if it is not there".** Another run with another state folder could post the same
  comment between the last read and the write. A person would see two comments on the issue, and `check` reports
  two marks.
- **GitHub adds something by itself.** Because the comment names pull requests by number, GitHub shows on each of
  those pull requests that the issue mentions it. The preview says so. The tool cannot prevent it or read it back.
- **Only the title and text of a pull request are read** for a mention of the issue. A link made only in GitHub's
  sidebar or in a commit message is not seen, and such a pull request is reported as not referring to the issue.
- **A reverted merge still reads as merged.** The commit is still on the branch.
- **A new pull request that mentions the issue makes the comment out of date**, because the comment lists them.
  `check` then ends with 6 and no second comment is offered. A person deletes the old one first.
- **Only this account's comment is read back.** A reviewer with another token sees the chain checked, and the
  comment counted but not followed.
- **A fine-grained token does not say what it may do.** Whether the token may comment is shown only by the write.
- **The comment is true when posted.** A run can be deleted and a branch rewritten later. `check` notices.
- **A green job shows that the job passed.** It does not show that the job tested the fix.
- **The fingerprint is a checksum, not a secret.** Anyone who can write in the state folder can remake a preview.
  That a person read the preview is a rule for whoever runs the tool.
- The made-up GitHub is a model. What the real one does is shown by a real run.

## Tests

```
python3 -B -m unittest discover -s skills/github-link-delivery/tests
```

No network. Every repository, account, commit and run in them is made up.
