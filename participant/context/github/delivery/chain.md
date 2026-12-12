# Delivery chain: issue 6, "Discount is not applied to the order total"

For the quest `github-link-delivery`. Repository: `[owner]/gtq-sandbox`, a private practice repository. The issue,
the two pull requests, the test and the evidence file were **made for this quest**. They are real objects on GitHub,
and nothing about them is a real product.

Every identifier, time and state **in the two tables below** was read from GitHub by the tool
`participant/skills/github-link-delivery/link.py` on 2026-12-02, and the output it was read in is named under each
table. The rest of this file (what the issue is about, what each pull request was for, how the evidence file came
to be) is the participant's own account and is in no saved output. The owner's name is left out of everything
saved here and is written `[owner]`.

## The question

A customer asks: was the fix for issue 6 tested? Two pull requests mention the issue. One of them was thrown away.

## The chain

| # | Link | Identifier | Where it is | State, as GitHub gave it |
|---|---|---|---|---|
| 1 | Pull request | `#8` | `[owner]/gtq-sandbox`, pull request 8 | **Merged** at 2026-12-02 15:32:15 UTC. Its text mentions `#6` |
| 2 | Commit | `03380bc76f30077964004de3f70c3f74365e80ea` | the merge commit of pull request 8, on the branch `main` | Exists, and `main` holds it |
| 3 | CI run | run id `46915801488` (workflow `tests`, run number 2) | `actions/runs/46915801488` | Ran **for that commit**. Completed, conclusion success |
| 4 | Test result | job id `143583297300` (job `unittest`) | `actions/runs/46915801488/job/143583297300` | Completed, conclusion success |
| 5 | Evidence file | sha256 `fd82cd803216aaa52e695a821a8a0e525b10e2ad69ef16284dddbf3c21e0bdc9`, 299 bytes | `evidence/issue-6-test-output.txt` as it stood at commit `03380bc7…` | Exists at that commit, and is not empty |

Read in: `participant/evidence/github-link-delivery/attempt-001/logs/link-check.txt`, part B.

The evidence file is pointed to by its **path and its hash**. Its text is not in the issue, not in the comment, and
not in any file of this quest. The tool read it from GitHub only to hash it.

## The pull request that is not delivery

| Pull request | State | What it is |
|---|---|---|
| `#7` | **Closed without merging** at 2026-12-02 15:28:14 UTC | A first try at the fix. It mentions `#6`, so the issue links to it. Nothing of it reached `main`. **Not delivery** |

Read in: `link-check.txt`, part E. A chain that names pull request 7 resolves 0 of 5 links, and the tool refuses to
offer a delivery comment for it (part F).

## How "merged" was told from "only opened"

A pull request's state is `closed` both when it was merged and when it was thrown away, so the state alone says
nothing. GitHub can also show a "merge commit" for a pull request that was never merged. The tool believes neither.
It asks three things, and all three must agree:

1. The pull request itself reads `merged: true`, with a time.
2. GitHub's own merge check for it (`GET .../pulls/8/merge`) answers 204. For pull request 7 it answers 404.
3. The merge commit exists, and comparing it with `main` shows that `main` holds everything it holds.

## What is on the issue now

One comment, comment id `7351902905`, posted by the tool on 2026-12-02 16:24:37 UTC after a preview and a typed
confirmation. It gives the five links above, and says that pull request 7 is not delivery. Its last line is a mark
that does not show on the page: `<!-- gtq-delivery-chain: issue-6-pull-8 -->`.

Read back from the issue after it was posted: all five cross-references were found in the comment's text, and each
resolved (`link-check.txt`, part A). The record of the write is `participant/context/github/results/link-delivery.md`.

## What this chain does and does not show

- It shows that five things exist and hang together: a merged pull request that mentions the issue, its commit on
  `main`, a green CI run for exactly that commit, a green test job in that run, and a file at that commit.
- **It does not show that the test tests the fix.** A green job shows that the job passed. What `test_total.py`
  checks is for a person to read.
- **The evidence file is not the CI run's output, and nothing proves what it is.** The participant pasted its text
  into GitHub's editor and committed it in pull request 8. The words are what the AI assistant got when it ran the
  same two-test file on the participant's machine, on a copy, before the pull request existed. No saved output
  shows that, and GitHub cannot. It could not be the CI run's output either: that run happened after the commit the
  file is in. The CI run (link 3) and the test job (link 4) are the machine's own record. The file is text a person
  put there, and of the five links it is the one that is easiest to fake.
- It is true as of 2026-12-02. A CI run can be deleted and a branch rewritten. Running `check` again shows it.

## To check it again

From the `participant` folder, with a token in `GITHUB_TOKEN` that may read the repository:

```
python3 -B skills/github-link-delivery/link.py check --source live --chain CHAIN.json --state DIR
```

`CHAIN.json` and `DIR` stand for a file and a folder of your own. `CHAIN.json` holds `{"repository":
"[owner]/gtq-sandbox", "issue": 6, "pull_request": 8, "evidence":
"evidence/issue-6-test-output.txt"}` with the owner's name in place of `[owner]`. It only reads.
