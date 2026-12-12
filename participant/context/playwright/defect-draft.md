# Defect draft: The order desk leaves a line out of an order's total

**Made up.** The order desk, its orders and its prices are invented. It is the demo application in
`participant/tests/playwright/demo-app/triage-server.mjs` and runs on this computer only.

**How this is filed.** Only by the workflow, after it has searched the tracker for an existing report of the
same defect and a person has approved a preview of exactly this text.

## 1. Facts for the tracker

The workflow reads these three lines and nothing else to decide whether this defect is already filed.

```yaml
test: "order ord-2001 shows its total"
expected: "Order total: 120.00"
actual: "Order total: 100.00"
```

## 2. Summary

Order ord-2001 has two lines, of 100.00 and 20.00, and the order desk gives its total as 100.00. The second
line is left out of the sum. It happens every time.

## 3. Steps to reproduce

By hand, in a browser. From the folder `participant/tests/playwright`:

1. Start the order desk: `node demo-app/triage-server.mjs`. It listens on `http://127.0.0.1:4797`.
2. Open `http://127.0.0.1:4797/` in a browser.
3. Sign in. Type any name and any made-up password. The demo accepts any.
4. In the list of orders, choose `ord-2001`.
5. Read the line that begins "Order total:", and the table of lines under it.

Or by running the test, from the same folder:

    npx playwright test --config triage.config.ts --grep "order ord-2001 shows its total"

What is needed first: Node, and the project's packages installed from `participant/package.json`, which
include Playwright (`@playwright/test` 1.63.0) and its Chromium browser.

The order desk uses two ports: 4797 for its pages and 4798 for its price list. It does not start if either
is taken. To use others, set `TRIAGE_PORT` and `TRIAGE_PRICING_PORT` before starting it.

What to expect from the test: it fails twice, because the settings run a failed test once more. If something
already answers on port 4797, the test uses that and does not start the order desk itself.

The order is in the demo from the moment it starts. Reading it changes nothing in the order desk, so the
steps can be repeated as often as wanted. Running the test also saves a bundle of files about the failure
under the repository's `local-data` folder.

## 4. Expected and actual

**Expected:** "Order total: 120.00".
The page lists two lines for this order: 8 of widget, amount 100.00, and 1 of toolkit, amount 20.00. Those
add up to 120.00. The order desk's own answer to the page lists the same two lines with the same amounts.

**Actual:** "Order total: 100.00".
The answer that lists those two lines gives a total of 100. The page shows that total faithfully. The
order desk's log records the request as a success, "priced 2 lines", with no error.

**How often:** every time. Both attempts failed in the fresh run, and in the earlier run it failed 10 of
10 times when repeated.

**What makes it a defect of the application, not of the test:** the application's answer disagrees with
itself. Its lines add up to 120 and its total is 100. No rule from outside is needed to see that.

## 5. Environment

From the fresh run recorded in
`participant/evidence/playwright-defect-ticket/attempt-001/logs/fresh-run.txt`.

| | |
|---|---|
| Application | the made-up order desk, started on this computer |
| Browser | chromium 153.0.8010.12 |
| Node | v22.23.5 |
| Operating system | darwin arm64 |
| Commit | `e150b4d92492db01557fd59d5f0f97d05a78fc14` |

One browser on one computer. It was not tried in any other. The fresh run started the order desk on ports
4813 and 4814, not the usual two, so as not to meet anything already running.

## 6. The test and the commit

| | |
|---|---|
| Test | "order ord-2001 shows its total" |
| Declared at | `participant/tests/playwright/triage.spec.ts`, line 35 |
| Test file's fingerprint | `5131b1c4a7c99d0d` |
| Application's fingerprint | `730770d24974bfa1` |
| Commit | `e150b4d92492db01557fd59d5f0f97d05a78fc14`, with no uncommitted change to either file |

A fingerprint is the first 16 characters of a file's sha256. If one character of the file changes, so does
the fingerprint.

That commit holds the application and the test. This report, the tracker and the records named below were
made after it and are not in it.

The evidence bundle below was made earlier, on commit `f47152fbc984eeef2892bcae4850e24de780613d`, with
changes that were not yet committed. It records the same fingerprints for the test file and for the
application as the fresh run does, so it is evidence about this same test and this same application.

## 7. Evidence

The bundle, kept when the test first failed:
`participant/evidence/playwright-failure-triage/playwright-attempt-004/failures/failure-05/`

| File | What it shows |
|---|---|
| `error.txt` | The test expected "Order total: 120.00" and received "Order total: 100.00" |
| `api-responses.json` | The order desk's answer: two lines, amounts 100 and 20, and a total of 100 |
| `page-text.txt` | The page: "Order total: 100.00" above the two lines, at two moments |
| `server.log` | The order desk logging the request as a success: "priced 2 lines" |
| `attempts.json` | Both attempts failed, and how often it failed when repeated |
| `test-source.txt` | The test's code. It waits for the total and its expected value is right |
| `screenshot.png` | The page when the test gave up |
| `trace.zip` | The Playwright trace of the failed attempt |
| `READ-ME-FIRST.md` | What every file in the bundle is |

The bundle's own record gives a date after which it may be deleted, and that date has passed. The bundle was
still in place when this was written. If it has gone, the fresh run below holds what is needed to see the
defect.

The fresh run, made for this report:
`participant/evidence/playwright-defect-ticket/attempt-001/logs/fresh-run.txt`.
It shows the test failing the same way today. For five of the six orders in the demo it shows the total
beside the sum of the lines, and for the sixth, ord-2004, that the order desk refused to price it.

How it was first classed: `participant/context/playwright/triage-report.md`, under failure-05.

## 8. Suspected cause

**This section is a suspicion, not an observation. It comes from reading the application's code. No test
confirms it.**

Where: the function `totalOf` in `participant/tests/playwright/demo-app/triage-server.mjs`, lines 66 to 72.
It adds a line's amount to the total only when the line's quantity is greater than 1. A line with a quantity
of exactly 1 is skipped. The code does not look at which item the line is for. A comment above the function
says the fault is there, and that the comparison should let a quantity of 1 through.

That is from reading the code. It was not confirmed by changing the code and running the test again.

What was observed that fits: of the six orders in the demo, ord-2001 is the only one whose total is wrong,
and the only one with a line whose quantity is 1.

What the observations rule out: that the last line of an order is left out. Orders ord-2003 and ord-2006
each have two lines, and each total includes the last one.

What they do not settle: whether it is the quantity of 1 or the item. The line left out is the only line
with a quantity of 1, and also the only line for a toolkit. The demo has no way to add an order that would
tell those two apart.

## 9. What this report does not say

- How many orders would be affected in use. Only the six orders built into the demo were looked at.
- Whether anyone was ever shown or charged a wrong amount. The demo takes no payment.
- That the suspected cause is the cause.
- How serious it is. No severity or priority is given, because no rule for either has been agreed.
- Which requirement it breaks. No written requirement for the order desk exists to point to.
- That the test's helper files and settings are unchanged since the commit. Only the test file and the
  application were checked.
