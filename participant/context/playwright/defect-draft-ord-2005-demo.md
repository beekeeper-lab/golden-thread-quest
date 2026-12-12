# Defect draft: Order page sometimes shows a total of 0.00

**Made up, and here to demonstrate the search only.** This short draft is never filed. It describes a failure that
the simulated tracker already holds a report of, so that the search can be shown finding an existing report. Its
title is worded differently from that report's on purpose.

## 1. Facts for the tracker

```yaml
test: "order ord-2005 shows its total"
expected: "Order total: 119.00"
actual: "Order total: 0.00"
```

## 2. Summary

Order ord-2005 has twelve lines that add up to 119.00. Some of the time, its page shows "Order total: 0.00" above
those lines. In the earlier run it failed 3 of 10 times.

## 3. Evidence

`participant/evidence/playwright-failure-triage/playwright-attempt-004/failures/failure-02/`

How it was first classed: `participant/context/playwright/triage-report.md`, under failure-02.
