# Evidence for "Define and Consistently Apply Valuable-Test Criteria"

Start with `PROOF.md`. It says what was done, who did what, and what could not be shown.

## The five required pieces

| # | What the quest asks for | Where it is |
|---|---|---|
| 1 | The rubric: each criterion, its levels, an example of each | `participant/context/playwright/value-rubric.md` |
| 2 | First scoring of at least fifteen tests, with reasons | `participant/context/playwright/scores-a.md` |
| 3 | Independent second scoring, saying how it was kept blind | `participant/context/playwright/scores-b.md` |
| 4 | The comparison's output | `logs/agreement-run.txt` |
| 5 | The write-up | `PROOF.md` |

## Everything else

| File | What it is |
|---|---|
| `participant/context/playwright/value-rubric-v1.md` | The rubric exactly as scorers A and B were given it |
| `participant/context/playwright/value-rubric-experiment.md` | The rubric as scorers C and D were given it |
| `participant/context/playwright/value-rubric-v2-as-scored.md` | The rubric as scorers E and F were given it |
| `participant/context/playwright/value-facts.md` | The fact sheet every scorer was given |
| `participant/context/playwright/scores-c.md` to `scores-f.md` | The scorings of rounds two and three |
| `participant/context/playwright/agreement-notes-round-3.md` | The notes on the two large differences |
| `logs/agreement-run-round-2.txt` | Round two's comparison, with the ties |
| `logs/agreement-run-round-3.txt` | Round three's comparison, the large differences and the predictions |
| `logs/round-3-predictions.txt` | What the changes were expected to do, written before round three |
| `logs/scorer-instructions.txt` | The text given to every scorer |
| `logs/planted-faults.txt` | 22 faults planted in the comparison tool, 22 caught |
| `logs/independent-read.txt` | What an independent reader found and what was done about it |
| `logs/secret-scan.txt` | The scan of every file here for sensitive values |

## To run the comparison again

From `participant/tests/playwright`. Each prints the record and changes nothing with `--dry`.

```
node --test tools/agreement-check.mjs
node tools/agreement-run.mjs --round 1 --dry
node tools/agreement-run.mjs --round 2 --dry
node tools/agreement-run.mjs --round 3 --dry
```

## Things a reader should know first

- All six scorers are sessions of one AI model. No second person scored.
- The two required scorings agree on 18 of 18 tests. `PROOF.md` part 5 says why that is weaker than it looks.
- The rubric was revised in four places, and eight known problems with it are not fixed.
