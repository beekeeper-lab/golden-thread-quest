# Promises the customer directory's page keeps for its tests

These four things on the page are relied on by `stable.spec.ts`. Changing one of them is a
change to agree first, not a detail of design.

| # | Promise | Relied on by |
|---|---|---|
| 1 | The field for a customer's name is labelled "Name" | STABLE 1 |
| 2 | The drop-down for a customer's plan is labelled "Plan" | STABLE 2 |
| 3 | The button that adds a customer is named "Add customer" | STABLE 3 |
| 4 | The cell holding a customer's plan carries the test id `customer-plan` | STABLE 5 |

Everything else may change: the order of the page, the boxes things sit in, the class names,
the columns of the table and the order of its rows.

**What this note is and is not.** There is no team here. The promises were proposed by the
assistant and agreed by the participant, who also plays the developer of this practice
application. On a real team each would need the agreement of whoever owns the page.

`tools/locator-check.mts` checks that each promised thing is on the page in both layouts.
