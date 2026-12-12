# Proof: Centralize Selectors and Reusable Page Behavior

## 1. What was asked, and what was built

The quest asks for the places where tests find things on a page, and the actions they repeat, to be moved
out of the tests into one shared file, a page model. Then it asks for proof: change the interface on
purpose, and show that only the model needs editing.

The application is a made-up customer directory that runs on my own computer. For this quest it is a
separate copy, so that its interface could be changed without touching the original, which earlier
quests use. No real system or login is involved.

The four required pieces:

| Piece | Where |
|---|---|
| The page model | `participant/tests/playwright/pages/models.ts` |
| The tests that use it | `participant/tests/playwright/model-usage.spec.ts` |
| The change record | `logs/change-record.txt` |
| This write-up | `PROOF.md` |

Also here: `README.md`, which says how to repeat it, and `logs/secret-scan.txt`.

Other files this quest added, all under `participant/tests/playwright`:

| File | What it is |
|---|---|
| `demo-app/directory-for-model.mjs` | The copy of the directory whose button was relabelled |
| `support/directory.ts` | Hands the model to each test, and cleans up the customers a test made |
| `model.config.ts` | Playwright's settings for this quest |
| `tools/page-model-change.ts` | Makes the change and writes the record |
| `tools/page-model-logic.ts` | Reads the tests and the model, and says what is in the wrong place |
| `tools/page-model-logic-check.ts` | The 16 checks of that reading |

Two terms used below. "By hand" means worked out by a person, without the tool. "I" means the
participant. Work done by the AI assistant is described as the assistant's.

The app's numbered attempt folder holds a copy of this folder, `attempt-001`.

## 2. What belongs in the model, and one decision explained

**The rule.** The model holds where things are on the page and how a user does things. A test holds what
should be true afterwards. The model contains no check of any kind.

A question settles each case: if this changed, would a user care, or only the tests? The label of a
button matters only to the tests, so it goes in the model. The words of a message matter to a user, so
they stay in a test.

**The decision: the message shown after a customer is added.** A test checks that the page says
"Added" and the customer's name. That check holds two different pieces of knowledge: where the message
is on the page, and what it should say. Asked where each belongs, I said: "where in the model, what in
the test".

So the model offers the message and says nothing about its words. `pages/models.ts`:

> `return this.page.getByRole("status");`

And the test says what it should read. `model-usage.spec.ts`:

> ``await expect(directory.message).toHaveText(`Added ${name}.`);``

**Why it matters.** Two changes to the application show the difference.

- The button "Add customer" is relabelled "Add". Only the model is edited. This is the change made in
  part 3.
- The message "Added Grace." is reworded "Grace was added." A test fails, and a test is edited.

The second is not a weakness. The wording of a message is something a user reads. If it changes, a test
should fail and make someone look. A model that absorbed that change would be hiding a real difference.

**The same rule, applied to an action.** The model's `addCustomer` fills in the form and presses the
button. It does not say whether the application accepted the customer. Test 1 expects that it did. Test
4, which uses a name already taken, expects that it did not. If `addCustomer` checked for success, test 4
could not be written with it.

## 3. The change, and the one-file diff

From `logs/change-record.txt`. The tests are numbered in the order they are written.

| Step | What was done | Result |
|---|---|---|
| 1. Before | The four tests were run | 4 passed |
| 2. Change | The button "Add customer" was relabelled "Add", in the application | |
| 3. Broken | The tests were run again, with nothing else changed | Tests 1 and 4 failed. 2 and 3 passed |
| 4. Fix | One line of the model was edited | |
| 5. After | The tests were run | 4 passed |

**Why step 3 is there.** "Passed before and after" would show nothing if the tests never touched the
button. Tests 1 and 4 add a customer through the form, so they press it, and they failed. Tests 2 and 3
never press that button, and they passed. The failure follows the button that was changed.

**The fix to the model, in full.** This is the whole edit:

```
@@ -55 +55 @@ export class AddCustomerForm {
-    await this.page.getByRole("button", { name: "Add customer", exact: true }).click();
+    await this.page.getByRole("button", { name: "Add", exact: true }).click();
```

**What changed overall.** Two files, not one, and the record says so:

```
 {before => after}/demo-app/directory-for-model.mjs | 2 +-
 {before => after}/pages/models.ts                  | 2 +-
 2 files changed, 2 insertions(+), 2 deletions(-)
```

The first is the application, where the label was changed on purpose. The second is the model, where the
change was absorbed. Of the files a test author writes, one changed: the model. The record's own count:

> `Tests files changed: 0.`

The tests file has the same fingerprint before and after, `e550fbc5a4676d39`. A fingerprint is the first
16 characters of the file's sha256, so the same fingerprint means the same bytes.

**How the diff was made.** These files are new in this quest and not yet committed, so a plain
`git diff` would show nothing. Git was asked to compare a copy taken before the change with a copy taken
after it, with `git diff --no-index`.

**For contrast.** The tagged tests of an earlier quest find this button themselves. They name the label
"Add customer" in 3 places, and each would need its own edit.

## 4. The seven criteria, by number

Each quoted line is copied from the file named.

**1. No test file contains a raw selector.** The tests file was read by a check that knows the ways
Playwright finds things on a page. `logs/change-record.txt`:

> `model-usage.spec.ts: 0 place(s) where a test finds something on the page itself.`

**2. The model covers at least two screens or components.** The list of customers and the form for
adding one are two components of the page. The third holds them. `logs/change-record.txt`:

> `The model's components: 3: CustomerList, AddCustomerForm, DirectoryPage.`

**3. Assertions about business behavior stay in the tests.** The model was read for any check, and has
none. `logs/change-record.txt`:

> `pages/models.ts: 0 problem(s). Looked for: a check in the model, an action named for an element, fewer than two components.`

**4. A locator change is fixed by editing only the model.** `logs/change-record.txt`:

> `4. FIX: one line of the page model. No other file is edited`

> `Lines of the model changed: 1 added, 1 removed.`

**5. The Git diff of that change touches no test file.** The tests file is the same, byte for byte.
`logs/change-record.txt`:

> `e550fbc5a4676d39 -> e550fbc5a4676d39  the same  model-usage.spec.ts`

**6. Model methods are named for a user action.** None is named for an element or for a movement of the
hand. `logs/change-record.txt`:

> `What the model offers: row, upgrade, remove, addCustomer, open, message, refusal.`

**7. A new test can reuse the model without copying code.** Two tests add a customer, and each does it
with one line. Neither repeats the steps of the form. `model-usage.spec.ts`, tests 1 and 4:

> `await directory.form.addCustomer(name, "plus");`

> `await directory.form.addCustomer(margaret.name);`

## 5. Who did what

**Mine.**

- The decision explained in part 2. Asked where the two halves of a check on a message belong, I said:
  "where in the model, what in the test".
- Applying it. Asked which file each of two changes would touch, I said the relabelled button "would be
  the model" and the reworded message "would be the test".
- Running the tests. I ran them on my own computer: the four tests once on their own, the change twice as
  a trial that put everything back, and twice for the record, the second time after the check was
  strengthened.

**Recommended by the assistant, and agreed by me.**

- Using the made-up customer directory, as a separate copy.
- The rule that the model holds where and how, and a test holds what should be true.
- The four names: `open`, `addCustomer`, `upgrade`, `remove`.
- The five steps of the proof, with the tests seen to fail before the model was fixed.
- The four tests.
- The automatic check that tests find nothing and the model checks nothing.

**The assistant's.**

- The prediction that tests 1 and 4 would fail. The assistant gave its reasoning before asking me, so my
  answer of "1 and 4" was not worked out separately.
- The model, the tests, the copy of the application, the tools and their 16 checks.
- This write-up, drafted part by part and approved by me before each part was saved.

**Something I needed reminding of.** After the run, asked why tests 2 and 3 kept passing, I could not
remember. The assistant set out what each test presses, and I then answered: "no, they never pressed
that button".

## 6. Limits, sensitive values, and mistakes

**What this does not show.**

- One kind of change was tried: one button relabelled. A larger change, such as the list of customers
  being rebuilt as cards, should also need only the model edited, but that was not tried.
- The check that tests find nothing reads text, not meaning. It knows the ways of finding, narrowing and
  acting on a page by their names. A name put together from pieces while the test runs gets past it. The
  assistant tried exactly that, and it was not caught.
- The check reads the one tests file of this quest. A second tests file would have to be added to it.
- Ten spoiled copies were tried and all were caught. The assistant chose the ten, so this shows those ten
  are caught, not that every misuse would be.
- In the record, the spoiled copy "a test hands the model a selector written as text" is shown as caught
  for a different reason, that the test acts on the page itself. Only the first reason found is printed.
  That a selector written as text is recognised is shown by checks 5 and 11 of the 16.
- The two edits were made by the tool, each by replacing one exact line. I did not type the fix myself.
- The older tests were not run against the relabelled application. "3 places" is a count of where they
  name the label.

**Not checkable from these files.** That the expected failures were agreed before the first run, and
that I ran the commands myself. Both are stated here and cannot be proved by a file.

**Sensitive values.** None are used. The directory needs no login. `logs/secret-scan.txt` records a scan
of every file here and of the files this quest added.

**Mistakes made and corrected.** All three were the assistant's.

- The first trial run showed the check missing one of its own spoiled copies: a selector that did not
  start its piece of text. Two checks were written, one seen to fail, and the reading was fixed.
- After the first record was saved, the assistant tried six more ways a test could reach into the page,
  and the check missed five. Four were fixed, each with a check seen to fail first. The fifth is the
  limit stated above. I reset the change and ran it again. The record here is from after the fix.
- The tool reported the wrong number of lines when it saved the first record, 87 for a file of 118. The
  record itself was right. The count was corrected.

## 7. Reflection

*What stays in your tests that you were tempted to move to the model?*

The check on what the message says after a customer is added. I think I would have been tempted to put
it in the model, to save writing it in every test. But what you're actually asserting should be in the
test itself, not in the model.
