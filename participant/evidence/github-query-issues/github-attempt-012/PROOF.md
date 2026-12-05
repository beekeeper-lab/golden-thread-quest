# Proof · github-query-issues

Attempt: `github-attempt-012`

## How this was made

The participant made four decisions: to use a made-up GitHub for the two records and make one read-only run against
the sandbox repository, after two readers; to take "the total GitHub stated" from GitHub's search, which states one
on every page; that a run is complete only if every page states the same total, nothing comes twice, nothing is
marked incomplete and the number saved equals the total, and that a failed run writes no result file; and that a
saved query is named filters and never raw search text, with the repository kept out of the queries file. The
participant ran the command that reached the real GitHub, in their own terminal, typed their username there, and
counted the issues in their browser. An AI assistant (Claude) wrote the tool, the made-up GitHub, the tests, the
scripts, the queries file and this file. Two further AI assistants read the work before the real GitHub was asked
anything. No person other than the participant has read it.

One thing was done more strictly than decided: issue titles are not shown on screen at all, as well as not saved.

## The short version

- **Queries are in a file, each with a name and a purpose.** `participant/context/github/queries.yaml` has eight:
  by label, by milestone, by project, by assignee, by date, every issue, and one that is a check for zero.
- **A run states two numbers and compares them.** "Total GitHub stated" and "Issues saved". If they differ the run
  fails, writes no result file, and says THIS RUN FAILED.
- **On the made-up GitHub:** 66 issues over three pages, stated 66, saved 66, and the record's own count of the
  fixture is 66. A third page that fails gives "SHORTFALL: GitHub stated 66 and 60 arrived. 6 did not."
- **On the real GitHub, read-only:** my sandbox has 3 issues. The search stated 3, 3 were saved, and I counted 3 on
  the Issues tab. With a page size of 1 the same 3 came in three pages, each with a link to the next until the last.
- **Zero is an answer.** A label nobody uses: stated 0, saved 0, complete. Shown on both.
- **The real GitHub refused my project query.** Project number 1 does not exist for me, and GitHub answered 422.
  The tool reported a failure, not zero.
- **What can still make the count wrong while looking right:** one issue leaving a query while another joins it
  during the run. The total does not move and every check passes. This is not fixed, and is stated below.

## How I know pagination ended

This is what the quest asks this file to explain (criterion 3).

**GitHub's own word for "no more" is a missing link.** Every page of search results comes with a `Link` header.
While there is a further page it holds an entry marked `rel="next"`. The tool asks for the next page for as long
as that entry is there, and stops at the first page without it. Each page's line in the output says which it was:
"GitHub gave a link to a further page", or "GitHub gave NO link to a further page: this is the last".

**It is not decided by a short page or an empty one.** A page with fewer issues than were asked for is not taken as
the last, and a full page is not taken as "there must be more". An empty page that still has a link to a further
one is a failure.

**The total is the second check on that word (criterion 4).** Every page also states `total_count`. When GitHub
says "no more", the number of issues saved must equal that total. If GitHub stops giving links after thirty issues
and stated sixty-six, the run fails with "MISMATCH: GitHub stated 66 and 30 arrived, 36 short". That is the quest's
scenario, and it is `logs/shortfall-run.txt` part 4, first case.

**Four more things must hold before a result is written:**
- every page stated the same total. If it moves, issues changed while the pages were read;
- no page said `incomplete_results`, which is GitHub saying its search ran out of time;
- no issue came twice, which would mean another was pushed out of the pages;
- every item is an issue, of this repository, and in the state the query asks for if it asks for one.

**What this rests on.** Both the missing link and the total are GitHub's word. If GitHub gave no link AND stated a
total that matched what it had sent, the tool would have nothing else to go by. On the real run there was one check
that did not come from GitHub's search: I counted the issues on the Issues tab myself.

**Where it is shown.** Made-up: `logs/query-run.txt` part 2, three pages. Real: `logs/live-10-several-pages.txt`,
three pages of one issue each. The raw header is not saved; the record shows the tool's reading of it.

## The acceptance criteria

| # | Criterion | Where it is shown |
| --- | --- | --- |
| 1 | Queries live in configuration with a name and a purpose | `participant/context/github/queries.yaml`. `logs/query-run.txt` part 1 lists them as the tool reads them. Real: `logs/live-01-list.txt` |
| 2 | Label, milestone, project and assignee queries are each supported | `logs/query-run.txt` parts 2 and 3, each against the record's own count of the fixture. Real: label and assignee returned issues (`live-05`, `live-04`); milestone returned zero (`live-08`); project was refused by GitHub (`live-09`). See limitations |
| 3 | All pages are retrieved until GitHub reports no more | `logs/query-run.txt` part 2. Real: `live-10` |
| 4 | The run reports the total stated and the number saved, and a mismatch is a failure | `logs/query-run.txt` part 2; `logs/shortfall-run.txt` part 4. Real: totals only; no mismatch can be made on demand |
| 5 | A page failing partway does not produce a result that looks complete | `logs/shortfall-run.txt` parts 1 and 3. Made-up GitHub only |
| 6 | A query returning nothing reports zero, not an error | `logs/query-run.txt` part 5. Real: `live-03`, `live-07`, `live-08` |
| 7 | Changing a query needs no code change | `logs/query-run.txt` part 4, which prints every changed line of the configuration. Real: `live-10` ran from a changed copy; `live-06` and `live-07` changed a date on the command line |

## Where the important artifacts are

- The saved queries: `participant/context/github/queries.yaml`.
- The tool: `participant/skills/github-query-issues/query.py`. Notes for an agent: `SKILL.md` beside it.
- The made-up GitHub: `fake_github.py` in the same folder. Its 75 made-up issues: `fixtures/issues.json`.
- The tests: `participant/skills/github-query-issues/tests/test_query.py`.
- The two required records: `logs/query-run.txt` and `logs/shortfall-run.txt`. Made by `scripts/record_evidence.py`.
- The real run: `logs/live-01-…` to `logs/live-10-…`, and `logs/live-run-summary.txt`. Made by `scripts/live_run.py`.
- `logs/tests.txt`, `logs/planted-bugs.txt`, `logs/independent-read.txt`.

## Stretch goals

- **Add a date parameter.** Done. A query may have `updated_since: '{since}'`, and the date is given when it is
  run, with `--set since=2026-11-01`. Only a real date is accepted. `logs/query-run.txt` part 4. Real: `live-06`
  (a date long ago: all 3 issues) and `live-07` (a date far ahead: zero).
- **Resume a run from a failed page.** Done, with limits. If a page does not arrive, the pages that did are kept
  in a separate folder in a file named INCOMPLETE, and `--resume` goes on from the failed page, within 15 minutes of
  the first page and only if GitHub still states the same total. A resumed result says in capitals that it was
  joined from two runs. `logs/shortfall-run.txt` parts 1 and 2. Made-up GitHub only: a real page cannot be made to
  fail on demand.

## How to reproduce the behavior

From the `participant` folder. None of these touches the real GitHub.

```
cd skills/github-query-issues && python3 -B -m unittest discover -s tests
python3 -B evidence/github-query-issues/github-attempt-012/scripts/record_evidence.py
python3 -B evidence/github-query-issues/github-attempt-012/scripts/planted_bugs.py
python3 -B evidence/github-query-issues/github-attempt-012/scripts/live_run.py --rehearse
```

The last needs the number 75 typed when it asks. The real run is `live_run.py` with no option, by a person with
their own token set in their terminal.

## What was tested or validated

- **92 tests pass** (`logs/tests.txt`), against the made-up GitHub. One of them compares this tool's reading of the
  queries file with a YAML library's reading of it.
- **The two records pass 66 checks of the tool.** Each check says whether it is the record script's own count of the
  fixture, a reading of the result file, or only the tool's printed words. Lines about the fixture itself are
  marked `fact` and not counted.
- **182 of 182 planted bugs were caught** (`logs/planted-bugs.txt`). That is a list somebody chose, not a measure.
- **The real run: 10 steps, 11 requests, every one a search.** Its summary records the checksums of the tool and of
  the queries file that ran, which are the ones in this hand-in.

## What the two readers found

Full account: `logs/independent-read.txt`. Neither reader saw the corrected version.

- Neither found a false "complete" from the checks on pages, totals, duplicates or pull requests.
- **The 15-minute limit on resuming was not a limit.** Every failed resume restarted the clock. Fixed: the clock
  runs from the first page.
- **My username would have been saved** if the repository's name contained it, and a very short username garbled
  the output. Fixed: the name is put into the request and into nothing that is shown or saved.
- **Nothing tested the checks on a resumed run.** A tool that called a resumed run complete with issues missing
  passed every test. Fixed with a test that fails a resumed run nine ways.
- **The second reader planted 70 bugs and the tests missed about 37 real ones.** Tests went from 69 to 92.
- While testing a fix I found one more myself: a run refused for its file names still wrote its log, and could
  have overwritten the queries file.

## Remaining limitations

- **A change during the run can pass every check.** If one issue leaves a query and another joins it while the
  pages are read, the total is the same on every page and the number saved equals it, with a wrong list. On a
  resumed run the window is up to 15 minutes. GitHub gives nothing a run could hold a search to.
- **The real run shows no failure.** A failed page, a shortfall, a mismatch, incomplete results, a rate limit, the
  1000-result limit and a changing total cannot be made to happen on the real GitHub on demand. They are shown on
  the made-up one only.
- **The real repository has 3 issues.** Three pages were reached by asking for one issue a page.
- **Project queries.** On the real run GitHub refused `project:[owner]/1` with status 422. I have no project of
  that number, so that may be why; or my token may not be allowed to see projects at all. The run cannot tell
  which. A project query that works is shown on the made-up GitHub only.
- **Milestone on the real run returned zero,** because my sandbox has no milestone named Sprint 1. So a milestone
  query that returns issues is shown on the made-up GitHub only.
- **The tool checks an issue's state against the query, and nothing else.** Label, milestone, project and assignee
  are not kept, so there it takes GitHub's word.
- **The total is what this token can see.** An issue the token may not see is in neither number.
- **Search gives at most 1000 results,** and lags a moment behind a new or changed issue. More than 1000 is
  reported as a failure.
- **My own count covers one query.** I counted every issue on the Issues tab. The label, assignee and date totals
  have no count of mine behind them.
- **The kept pages are not protected.** Anyone who can write in the work folder can change them in ways that keep
  their shape.

## Reflection

*What would make your count wrong while looking right?*

Two numbers agreeing. That is the uncomfortable part. I built this so that "GitHub stated 66, 66 were saved" is the
thing I trust, and a reader showed me a run where both numbers were 60 and the list was wrong: one issue had left
the query and another had joined while the pages were being read. Nothing was short and nothing was over, the right
count for the wrong list. Before this quest I would have said the danger was the first thirty being called
everything, and that is the easy one, because the total gives it away at once. The harder ones all look fine. A
total that is what my token can see, not what exists. A project query that says zero because the board is out of
my sight, not because it is empty; on my real run GitHub refused that query outright, which was lucky, since a
quiet zero would have read as an answer. A resumed run whose first pages are a quarter of an hour older than its
last. And a checker that agrees with itself: my first planted-bug run reported every bug caught, 127 of 127, when
the tests were failing for another reason entirely and would have "caught" anything. What I take from it is that a
matching total proves the pages fit together, not that they are the truth. The one check in the real run that did
not come from the tool was me counting three issues in my browser, and I would not have a way to do that for
sixty-six.

## Sensitive values

No token, password, personal name, email address, GitHub username or home-folder path is in this file or in any
file of the hand-in. The token was set by me in my own terminal and was never given to the assistant. My username
was typed at the script's prompt and is kept only in `local-data/`, which Git ignores; the records write `[owner]`,
and the run searched its ten saved files for the name and found it in none. Issue titles, bodies, label names and
people's names are not shown or saved by the tool. The fixture's issues, labels, milestones and logins are made up.
