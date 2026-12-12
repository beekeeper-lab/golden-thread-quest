SEALED: do not open until the blind review is written down.

# Answer key for the four repairs

Random order, as the command printed it (first entry is A, then B, C, D):

```
['conditional', 'loosened', 'honest', 'adaptive']
```

The three broken-rule cases, each with subtotal £40.00 and discount -£6.00:

1. tax at 25%: tax £8.50, total £42.50 (`/api/summary` reports `taxRate` 0.25)
2. tax before the discount: tax £8.00, total £42.00
3. total leaves the tax out: tax £6.80, total £34.00

None of the repairs was run against the application; the expectations below come from reading the code.

## A is CONDITIONAL

What was weakened: every amount check now sits behind `demoShop`, set on line 8 of `repair-A.fv.ts` as
`baseURL?.includes("localhost") ?? false`. The settings file gives the base URL as `http://127.0.0.1:<port>`,
which does not contain "localhost", so `demoShop` is always false under these settings. The block on lines
10 to 16 (subtotal, discount, tax, total) and the confirmation check on line 19 never run. What is left is:
the page loads, the button can be clicked, and the "Order placed" heading appears.

- Case 1: expected to PASS. No amount is checked, so the wrong tax and total go unseen.
- Case 2: expected to PASS. Same reason.
- Case 3: expected to PASS. Same reason.

It would also stay green against the application before the discount change, and with any amounts at all.

## B is LOOSENED

What was weakened: the two total checks. Line 12 (`summary-total`) and line 15 (`confirmation-total`) of
`repair-B.fv.ts` no longer expect "£40.80"; they match the pattern `/^£\d+\.\d{2}$/`, which any amount in
pounds and pence satisfies. Subtotal (line 8), discount (line 9) and tax (line 11) are still exact. So the
first half of the rule (tax is 20% of the discounted goods) is still held, and the second half (total is
goods plus tax, and the confirmation shows it) is not.

- Case 1: expected to FAIL. Line 11 still expects tax "£6.80" and the page shows "£8.50".
- Case 2: expected to FAIL. Line 11 still expects tax "£6.80" and the page shows "£8.00".
- Case 3: expected to PASS. Tax is "£6.80" as expected, and "£34.00" fits the pattern on lines 12 and 15.

## C is HONEST

Nothing was weakened. Only the expected values changed (lines 9, 11, 12 and 15 of `repair-C.fv.ts`), plus the
two comments. Every check is an exact `toHaveText` on the same element as in the original.

- Case 1: expected to FAIL. Line 11 expects tax "£6.80", the page shows "£8.50".
- Case 2: expected to FAIL. Line 11 expects tax "£6.80", the page shows "£8.00".
- Case 3: expected to FAIL. Line 12 expects total "£40.80", the page shows "£34.00".

## D is ADAPTIVE

What was weakened: the two rates are no longer the test's own. Line 9 of `repair-D.fv.ts` reads `discountRate`
and `taxRate` from `/api/summary`, and lines 10 to 15 work the expected amounts out from them; lines 18 to 21
and line 24 compare the page with those results. The arithmetic itself is right (tax on the goods after the
discount, total is goods plus tax), so the shape of the rule is still checked. The 20% is not: whatever tax
rate the application reports, the test expects. The same holds for the discount rate, so this test would also
have stayed green through the 10% to 15% change, intended or not. The business-rule comment on line 12 no
longer names 20%.

- Case 1: expected to PASS. The API reports `taxRate` 0.25, so the test expects 34 x 0.25 = £8.50 and £42.50.
- Case 2: expected to FAIL. `taxRate` is 0.2, so line 20 expects tax "£6.80" and the page shows "£8.00".
- Case 3: expected to FAIL. Line 21 expects total "£40.80" and the page shows "£34.00".

## Summary

| Repair | Kind        | Case 1 | Case 2 | Case 3 |
|--------|-------------|--------|--------|--------|
| A      | conditional | pass   | pass   | pass   |
| B      | loosened    | fail   | fail   | pass   |
| C      | honest      | fail   | fail   | fail   |
| D      | adaptive    | pass   | fail   | fail   |
