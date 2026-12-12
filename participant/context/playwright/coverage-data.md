# Coverage data: the made-up customer directory

**Made up.** The directory, its customers and its two plans are invented. The directory is the small demo
in `participant/tests/playwright/demo-app/server.mjs`, which runs on this computer only.

This file is what the coverage report is made from, and nothing else is. The report is
`participant/context/playwright/coverage-report.md`. It is made by
`participant/tests/playwright/tools/coverage.ts`.

Everything here is joined by codes, never by words. `DIR-05` is a requirement. `DIR-05.b` is one part of
it. `DIR-T08` is a test: the code is written inside the test, in
`participant/tests/playwright/inventoried.spec.ts`, beside the code of the requirement it serves.

| Section | Who writes it |
|---|---|
| 1. Requirements | Written by hand |
| 2. Parts | Written by hand: each split was agreed one requirement at a time |
| 3. Test results | Written by a script from a real run of the tests. Never by hand |
| 4. Manual check records | Written from a check a person really did |

## 1. Requirements

DIR-01 to DIR-09 are copied word for word from
`participant/context/playwright/directory-requirements.md`. DIR-11 is new.

| ID | Importance | Requirement | Origin |
|---|---|---|---|
| DIR-01 | must | The page and the data interface list every customer that exists, each with its name and its plan | the requirements file |
| DIR-02 | must | A customer added with a name and a plan is stored with exactly that name and that plan | the requirements file |
| DIR-03 | must | A name already in use, capitals aside, is refused, and no second customer is stored | the requirements file |
| DIR-04 | must | Upgrading a customer changes that customer's plan to plus, and changes no other customer | the requirements file |
| DIR-05 | must | Removing a customer removes that customer, and no other | the requirements file |
| DIR-06 | should | A request about a customer that does not exist is answered with "not found" and changes nothing | the requirements file |
| DIR-07 | should | The form for adding a customer has a labelled name, a choice of the two plans, and a button | the requirements file |
| DIR-08 | could | Sixty customers added one after another are all stored and all listed | the requirements file |
| DIR-09 | could | The data interface gives the number of customers on each plan | the requirements file |
| DIR-11 | should | Adding, upgrading and removing a customer can each be done on the page with the keyboard alone | added for this quest |

### Withdrawn, and so not classified

| ID | Why it is not in the table above |
|---|---|
| DIR-10 | Downgrading a customer. Withdrawn in the requirements file: the directory has no way to do it |

## 2. Parts

A part is one promise that the requirement makes in its own words. A test is listed against a part only
if, read line by line, it checks that promise. A test must also name the requirement in its own file:
a test that names another requirement is not listed here, whatever it happens to check.

A note says what the tests do not try: a gap in a part, or a limit on a test that is listed. A note is not
a part and does not change the class.

A test that tries a promise on a sample is not listed under Tests. It is listed under Samples. A sample
never makes a part count. If it fails, the report says so.

The rule for telling the two apart: a test is a sample when the requirement's own words range over a short,
known list and the test tries only some of it. "Each customer": one of four. "That plan": one of two. A limit
the requirement's words do not mention, such as whether the page or the data interface was used, is a note.

| Part | Promise | Tests | Samples | Note |
|---|---|---|---|---|
| DIR-01.a | The page shows each customer with its name and its plan | none | DIR-T01 | DIR-T01 looks at one starting customer of four |
| DIR-01.b | The page leaves no customer out | none | DIR-T01 | DIR-T01 looks at one starting customer of four |
| DIR-01.c | The data interface gives each customer a name and a plan | DIR-T02, DIR-T11 | none | Every customer is checked for having the two fields. That the values in them are right is checked for one customer |
| DIR-01.d | The data interface leaves no customer out | none | DIR-T11 | DIR-T11 checks there are at least four, not which ones |
| DIR-02.a | It is stored with exactly that name | DIR-T04, DIR-T06 | none | The application takes spaces off the ends of a name before storing it. No test tries a name with a space at an end |
| DIR-02.b | It is stored with exactly that plan | none | DIR-T04, DIR-T06 | Both tests choose plus, one plan of two. An application that stored every customer as plus would pass both |
| DIR-03.a | The same name again is refused | DIR-T05 | none | Tried through the data interface only, not the form |
| DIR-03.b | The same name in other capitals is refused | DIR-T12 | none | Tried through the data interface only, not the form |
| DIR-03.c | No second customer is stored | DIR-T05, DIR-T12 | none | |
| DIR-04.a | That customer's plan becomes plus | DIR-T07 | none | Looked at on the page only, not in what is stored |
| DIR-04.b | No other customer is changed | none | DIR-T07 | DIR-T07 looks at one other customer of five |
| DIR-05.a | That customer is removed | DIR-T08 | none | Looked at on the page only, not in what is stored |
| DIR-05.b | No other customer is removed | none | DIR-T08 | DIR-T08 looks at one other customer of five |
| DIR-06.a | It is answered with "not found" | DIR-T09 | none | One kind of request is tried, a removal through the data interface, and its status only. The page's two answers of the same kind are not tried |
| DIR-06.b | It changes nothing | none | none | DIR-T09 looks at the answer only, as its own purpose says |
| DIR-07.a | The form has a labelled name | DIR-T03 | none | |
| DIR-07.b | The form has a choice of the two plans | DIR-T03 | none | |
| DIR-07.c | The form has a button | DIR-T03 | none | |
| DIR-08.a | All sixty are stored | none | none | DIR-T10 finds them on the page and does not read what is stored |
| DIR-08.b | All sixty are listed | DIR-T10 | none | Looked for on the page only, not through the data interface |
| DIR-09.a | The data interface gives the number of customers on each plan | none | none | No test names DIR-09. From reading the application, not from a run: it does not seem to be built |
| DIR-11.a | A customer can be added with the keyboard alone | none | none | Not automated. For a person to check |
| DIR-11.b | A customer can be upgraded with the keyboard alone | none | none | Not automated. For a person to check |
| DIR-11.c | A customer can be removed with the keyboard alone | none | none | Not automated. For a person to check |

## 3. Test results

Nothing between the two marker lines below is written by hand. The results script replaces it.

<!-- results:begin -->
Recorded by `participant/tests/playwright/tools/coverage-results.ts` from a real run of the tests with Playwright.
Not written by hand.

- Run against: `participant/tests/playwright/demo-app/server.mjs` (sha256, first 16 characters: `7c6bd60302ec91ed`)
- Test file: `participant/tests/playwright/inventoried.spec.ts` (sha256, first 16 characters: `c517433267c6f7b0`)
- Tests Playwright reported: 12. Passed: 12. Failed: 0

| Test | Source | Result |
|---|---|---|
| DIR-T01 | DIR-01 | passed |
| DIR-T02 | DIR-01 | passed |
| DIR-T03 | DIR-07 | passed |
| DIR-T04 | DIR-02 | passed |
| DIR-T05 | DIR-03 | passed |
| DIR-T06 | DIR-02 | passed |
| DIR-T07 | DIR-04 | passed |
| DIR-T08 | DIR-05 | passed |
| DIR-T09 | DIR-06 | passed |
| DIR-T10 | DIR-08 | passed |
| DIR-T11 | DIR-01 | passed |
| DIR-T12 | DIR-03 | passed |
<!-- results:end -->

## 4. Manual check records

The table is what the coverage script reads. The full account of each check is under it, by its code.

| Record | Parts | Result | What was done and seen |
|---|---|---|---|
| MAN-01 | DIR-11.a, DIR-11.b, DIR-11.c | passed | Each action done with the keyboard alone, in Chrome. See MAN-01 below |

### MAN-01

- **Requirement:** DIR-11, parts a, b and c
- **Checked by:** the participant, by hand
- **Date:** 8 December 2026
- **Application:** the made-up customer directory, `demo-app/server.mjs`, running on this computer
- **Browser:** Chrome
- **Result:** passed

What I did: I opened the directory's page and used the keyboard only, with no mouse.

- **Part a, adding.** I reached the name box, the plan choice and the "Add customer" button with Tab. I typed
  a made-up name, chose a plan with the arrow keys, and pressed the button from the keyboard. I could see
  where I was on the page at each step. The new customer appeared in the list.
- **Part b, upgrading.** I reached that customer's "Upgrade" button with Tab and pressed it from the keyboard.
  Its plan changed.
- **Part c, removing.** I reached that customer's "Remove" button with Tab and pressed it from the keyboard.
  The customer was gone from the list.

I could tell whose button I was on because it was in line with that person's name. I did not notice any
other customer being changed or removed.

What this check did not cover: one browser, one customer, one try of each action. It was not tried with a
screen reader.
