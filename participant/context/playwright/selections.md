# Tag selections, and the tests each is expected to pick

This table is written by a person, before anything is listed or run. The tools read it. A selection runs only
when the tests it picks are exactly the ones written here.

## How a selection is written

Three lists of tags. A list that is not needed is left out.

- `all:` the test must have every one of these
- `any:` the test must have at least one of these
- `none:` the test must have none of these

Only tags are matched, and only whole tags. A test's name is never looked at.

## The ten tests

The tests of `participant/tests/playwright/tagged.spec.ts`, numbered in the order they are written. The numbers
are used in the table below.

| No. | Test | Tags |
|---|---|---|
| 1 | the page lists a customer that was there before, with its plan | @feature-list @risk-medium @read @layer-ui @fast |
| 2 | the list of customers comes back as data, each with an id, a name and a plan | @feature-list @risk-medium @read @layer-api @fast |
| 3 | the form for adding a customer has a labelled name, a choice of two plans and a button | @feature-add @risk-low @read @layer-ui @fast |
| 4 | a customer created by a request is stored with the name and plan that were sent | @feature-add @risk-high @write @layer-api @fast |
| 5 | a second customer with a name already in use is refused and not stored | @feature-add @risk-high @write @layer-api @fast |
| 6 | a customer added through the form is listed | @feature-add @risk-high @write @layer-ui @fast |
| 7 | upgrading one customer changes that customer and no other | @feature-upgrade @risk-high @write @layer-ui @fast |
| 8 | removing one customer through the page removes that customer and no other | @feature-remove @risk-high @write @layer-ui @fast |
| 9 | removing a customer that is not there is answered with not found | @feature-remove @risk-low @write @layer-api @fast |
| 10 | sixty customers added one after another through the form are all listed | @feature-add @risk-high @write @layer-ui @slow |

## The selections

"Shared" says whether the selection may be pointed at an environment other people use. A selection marked yes
is refused if any test it picks is tagged `@write`.

| Id | Kind | Expression | Intent | Shared | Expected tests |
|---|---|---|---|---|---|
| A | single tag | `all: @slow` | The long test on its own, for a run overnight | no | 10 |
| B | single tag | `all: @layer-api` | The checks that need no browser | no | 2, 4, 5, 9 |
| C | intersection | `all: @fast @read` | Fast, and changes nothing: what a pipeline may run anywhere | yes | 1, 2, 3 |
| D | union | `any: @feature-list @feature-upgrade` | After a change to listing or to upgrading | no | 1, 2, 7 |
| E | exclusion | `none: @slow` | Everything but the long test, on every change | no | 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| F | mixed | `any: @feature-list @feature-remove; none: @layer-api` | Listing or removing, through the page only | no | 1, 8 |
| G | matches nothing | `all: @slow @read` | Real tags that no test has together: must be an error | no | none |
| H | matches nothing | `all: @fats` | A mistyped tag: must be refused | no | none |

Row F's expected tests were worked out by the participant by hand. The others were worked out by the assistant
by hand, from the table of ten, and agreed by the participant.
