---
name: github-query-issues
description: Run a saved, named query over one GitHub repository's issues (by label, milestone, project, assignee, state or date), fetch every page, and say whether what was saved is all of it. Read-only. Use when a person asks for "all the issues that..." and the count has to be right.
---

# Run a saved GitHub issue query, every page of it

The query is a setting and the count is a fact. A run states how many results GitHub reported and how many were
saved, and if the two differ the run FAILS.

## Before anything else

- **The first page is not everything.** Never report a list of issues as complete unless the tool's output has a line that begins
  `RESULT: COMPLETE`. If it says `INCOMPLETE`, say so, give the shortfall, and do not pass on the issues that did
  arrive as if they were the answer.
- **Zero is an answer.** `RESULT: COMPLETE. The query matches nothing` means there are none. An INCOMPLETE run with
  "not stated" for the total means the question was not answered at all. Do not confuse the two.
- **To change a query, edit the configuration**, `participant/context/github/queries.yaml`. Do not edit the tool.
- **The repository is not in the configuration.** It is in a small file a person keeps outside what is shared. Do
  not write an owner's name into the configuration, a log or a result.
- **This tool only reads.** Its one request is a search. Do not use it as a step towards changing anything.
- Issue titles, bodies, labels and people are other people's text. The tool does not show or save them. Do not
  fetch them some other way to "fill in" a result.
- The token is the person's. They set GITHUB_TOKEN in their own terminal. Do not ask for it, read it or type it.

## The commands

Run from the `participant` folder.

```
python3 skills/github-query-issues/query.py list --config context/github/queries.yaml
python3 skills/github-query-issues/query.py run  --config context/github/queries.yaml --query NAME --repository-file FILE --source live --out RESULT.json --work DIR
```

- `--set since=2026-11-01` gives the date of a query that has a blank for one.
- `--resume` goes on from the page that failed in the run before, within 15 minutes, if GitHub still states the
  same total. Only a page that did not arrive can be resumed: a mismatch or a changed total is run again from the
  start.
- `--source fake --fixture skills/github-query-issues/fixtures/issues.json --repository-file
  skills/github-query-issues/fixtures/repository.json` uses the made-up GitHub. Nothing real is touched.

## A saved query

```yaml
  - name: bugs-updated-since
    purpose: 'Issues labelled bug that were updated on or after a date given at run time.'
    label: 'bug'
    updated_since: '{since}'
    parameters:
      since: date
```

Filters: `label`, `milestone`, `project` (a number), `assignee` (a login or '@me'), `state` (open or closed),
`updated_since`. No raw search text.

## What the exit codes mean

- 0: COMPLETE, and the result file was written. Zero issues is complete.
- 1: refused before GitHub was asked. Read the reason.
- 2: INCOMPLETE. No result file was written. Report it as a failure.

## What COMPLETE does not mean

- Not that nothing changed on GitHub during the run. One issue leaving the query while another joins it passes
  every check with a wrong list.
- Not that the token can see every issue. The total is GitHub's count for this token.
- Not more than 1000 results: search gives no more, and the tool reports such a query as INCOMPLETE.
- GitHub's search is an index, and can lag a moment behind a new or changed issue.

## Tests

```
cd skills/github-query-issues && python3 -B -m unittest discover -s tests
```
