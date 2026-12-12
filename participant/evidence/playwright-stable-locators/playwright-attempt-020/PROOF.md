# Proof: Replace Generated IDs and Brittle DOM Paths

## 1. What this is

One test of a made-up customer directory, written twice. `brittle.spec.ts` finds five things
on the page in five fragile ways. `stable.spec.ts` is the same test, with each of the five
replaced by a sturdy way. The page's layout was then changed, and both tests were run before
and after the change.

The directory is a practice application that runs on this computer only. Nobody in it is real.
The layout was changed only in this quest's own copy of it. The original is as it was.

| File | What it is |
|---|---|
| `participant/tests/playwright/brittle.spec.ts` | The test with five fragile locators, each labelled |
| `participant/tests/playwright/stable.spec.ts` | The same test with sturdy locators, each with its reason |
| `logs/layout-change.txt` | The record: both tests, both layouts, and the search |
| `participant/tests/playwright/demo-app/directory-for-locators.mjs` | The copy of the directory, with two layouts |
| `participant/tests/playwright/locators.config.ts` | Settings for these two tests only |
| `participant/tests/playwright/tools/locator-check.mts` | The tool that produced the record |
| `participant/context/playwright/locator-promises.md` | The four things the page must keep |

## 2. The replacement I trust least

The replacement I trust least is number 3, the button found by its name, "Add customer".
A copywriter would change those words, with no idea that a test depended on them.

The assistant picked a different one: number 5, the test id, because it is invisible. A
developer could remove it and the page would look the same. I think the button is the more
likely to change; the assistant's is the one that would change most quietly.

## 3. The seven criteria

Every indented line below is copied from the file named above it.

**1. At least four brittle locators are identified and named by kind.** There are five, of five
kinds. From `participant/tests/playwright/brittle.spec.ts`:

      // BRITTLE 1, kind: generated class name. A build tool made this name up; the next build makes up another.
      // BRITTLE 2, kind: absolute XPath. It names every box from the top of the page down to the drop-down.
      // BRITTLE 3, kind: nth-child. "The third thing inside the form", whatever that happens to be.
      // BRITTLE 4, kind: position by index. "The last row", on the guess that a new customer is listed last.
      // BRITTLE 5, kind: column by index. "The second cell", on the guess that the plan is the second column.

The first two kinds are ones I have met on real test suites. The other three were the assistant's.

**2. Each is replaced by a locator based on role, label, agreed visible text, or a test id.**
From `logs/layout-change.txt`, which reads the ten locators out of the two test files:

      stable 1    page.getByLabel("Name")
      stable 2    page.getByLabel("Plan")
      stable 3    page.getByRole("button", { name: "Add customer" })
      stable 4    page.getByRole("row").filter({ hasText: name })
      stable 5    row.getByTestId("customer-plan")

Two labels, one role with a name, one role narrowed by text, one test id. The words "Name",
"Plan" and "Add customer" count only if agreed. The agreement is
`participant/context/playwright/locator-promises.md`, and the record shows each is on the page
in both layouts:

      kept    3. The button that adds a customer is named "Add customer"  (STABLE 3)   before: 1 of 1   after: 1 of 1

Number 4 leans on no agreement. The text it narrows by is the name the test itself typed.

**3. Each replacement has a stated reason it is stable.** From
`participant/tests/playwright/stable.spec.ts`, one for each of the five:

      // Why it lasts: a user finds this field by the word "Name" too. Promise 1 keeps that word.
      // Why it lasts: it does not care which boxes the drop-down sits in, only that it is labelled "Plan". Promise 2.
      // Why it lasts: it is a button called "Add customer" wherever it is put. Promise 3 keeps the name.
      // Why it lasts: the row is found by the customer's name, which this test chose and no other row can have.
      // Why it lasts: the cell is named for tests, so columns can be added or moved. Promise 4 keeps the id.

**4. The same business assertion is kept in both tests.** The tool compares the two files with
the way of finding each thing left out. From `logs/layout-change.txt`:

      Title:  same   "a customer added through the form appears in the list on the chosen plan"
        same       expect(found).toContainText(name);
        same       expect(found).toHaveText("plus");

**5. After a layout change the brittle test fails and the stable one passes.** From
`logs/layout-change.txt`:

                         before    after
      brittle.spec.ts    passed    failed
      stable.spec.ts     passed    passed

A test stops at its first failure, so that run shows only one of the five brittle locators
failing. The record also tries each of the ten alone, and checks that what it finds is the right
element and not merely an element:

      brittle 3   nth-child                                     right     WRONG: <div> "Plan basicplus"
      Right element found:   brittle  before 5 of 5, after 0 of 5
                             stable   before 5 of 5, after 5 of 5

**6. A search of the stable test finds no generated class name, nth-child or index-based
locator.** From `logs/layout-change.txt`:

      a generated class name          0               1                found
      nth-child, nth-of-type          0               3                found
      Lines of stable.spec.ts with any fragile kind: 0

The middle column is the same search of the brittle test, to show the search can find something.
The search was then tried on 26 fragile lines that are in neither test, and it missed more than
half. A stricter check was added: the stable test may not use the general-purpose `locator(`
command at all.

        Lines using locator( :   stable.spec.ts 0   brittle.spec.ts 5
      Caught by the pattern search: 12 of 26. Caught by one or the other: 25 of 26.

The one line that neither catches is in part 6.

**7. Another tester can follow the reason for each replacement.** Each replacement in
`stable.spec.ts` has three things beside it: its kind, what it replaced, and why it lasts.

      // STABLE 5, kind: dedicated test id. Was: a position in the row.
      // This one needed a change to the application, not only to the test.

Whether another tester can in fact follow them is not something these files can show. Nobody
else has read them.

## 4. What was predicted, and what happened

These were written down before either test existed.

| # | Fragile way | Predicted after the change | By | What happened |
|---|---|---|---|---|
| 1 | generated class name | finds nothing | the assistant | nothing found |
| 2 | absolute XPath | finds nothing | the assistant | nothing found |
| 3 | nth-child | finds the wrong thing: the Plan box | the assistant | the Plan box |
| 4 | last row | finds the wrong thing: the oldest customer | the assistant | the oldest customer's row |
| 5 | second cell | finds the name, so the test fails | me | the name |

The assistant also predicted that the brittle test, run whole, would stop at number 1. It did.

All six held. Nothing here was a surprise, which is worth saying plainly: this page and its
layout change were built by the same assistant that made the predictions. See part 6.

## 5. Who did what

In my own words: I guided the assistant based on my experience with brittle locators.

**Mine**

- Two of the five brittle kinds, absolute XPaths and class names that changed with every build.
  Both are from test suites I have worked on.
- The prediction for number 5: the second cell would hold the name, so the test would fail.
- The answer in part 2, and the reason for it.
- Agreeing to the four promises, in the place of the page's developer.
- Running both tests against both layouts, and running the tool that wrote the record.

**Recommended by the assistant and agreed by me**

- Making a messier copy of the page, because the original had no generated class names.
- The claim the test checks.
- The other three brittle kinds, and all five replacements.
- A test id for the plan cell.
- Trying each of the ten locators alone, and the stricter search.

**The assistant's**

- Every file: the copy of the page and its two layouts, both tests, the settings file, the
  tool and the note of promises.
- The other five predictions.
- Finding that the search missed more than half of 26 fragile lines.

## 6. Limits and mistakes

**Limits**

- The mess was made to order. The original page had no generated class names, so the assistant
  built a copy that has them, then the test was cleaned up against it. A page inherited from a
  real team would be harder: its fragile locators would not come labelled.
- The layout change was designed to break all five brittle locators. A real redesign might
  break two and spare three.
- The four promises are not a team's. They were proposed by the assistant and agreed by me.
- One replacement, the test id, needed the application changed. A tester without that access
  could not have made it.
- The search cannot catch text that changes. This line gets past both checks:
  `page.getByText("Customers: 5")`. Only someone who knows the page can say that the number
  will not stay 5.
- The quest's third example of a brittle kind, text that changes, is not among the five.
- The everyday settings file, `playwright.config.ts`, picks up every test in the folder, these
  two included. Run that way they would be pointed at a different application. They are meant
  to be run with `locators.config.ts`.
- One browser only, Chromium.

**Not checkable from these files**

- That the predictions in part 4 were made before the tests existed.
- That I have met XPaths and changing class names on real test suites.
- That another tester can follow the reasons (criterion 7). Nobody else has read them.

**Mistakes made and corrected**

- The XPath shown to me when the five kinds were agreed left out one step, `/label`. The test
  has the correct path.
- The tool's table garbled one description, and one column did not line up. Both were faults
  in printing, found on the trial run, and neither changed a result.
- The first search was written to find the style of class name this page uses, and nothing
  else. Probing it showed the gap, and the stricter check was added.

## 7. Sensitive values

None. The application is made-up and has no login. The record holds no name of a person, no
address outside this computer, and no path that names this computer or its user.

## 8. Reflection

*Which locator can you not make stable without help from developers?*

The plan cell in a customer's row. It has no role of its own, no label and no fixed words, so
there would be no reliable locator. I would ask the developer to add a `data-testid`, or some
similar attribute.

In this quest the assistant made that change to the practice application, with my agreement.
On a real team I could not have made it myself.
