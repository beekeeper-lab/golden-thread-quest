# Fact sheet for the eighteen tests being scored

**Made up.** Both applications, the customer directory and the order desk, are invented and run on one computer.

This sheet holds what was observed about each test, taken from records saved by earlier work. It holds no
verdict: nobody's opinion of a test, of why it failed, or of its value is in it. Where nothing was observed it
says "not known". Both scorers were given this same sheet.

Each test's code is in the file and at the line named.

## The twelve tests of the customer directory

Code: `inventoried.spec.ts`. Each test names, in its code, the requirement it guards.

What was observed of all twelve:

- **A run against the application:** one run, recorded for an earlier report. Result given below.
- **A run against a copy of the application with two faults planted in it:** one run. Result given below.
  What the two faults were is not given here.
- **Repeat runs:** not known. No test of the twelve was run repeatedly with nothing changed.
- **Time taken:** not known. Each test carries a `@fast` or `@slow` tag in its code.

| Test | Line | Name | Guards | Importance | Run | Run against the faulted copy |
|---|---|---|---|---|---|---|
| DIR-T01 | 73 | the page lists a customer that was there before, with its plan | DIR-01 | must | passed | passed |
| DIR-T02 | 91 | the list of customers comes back as data, each with an id, a name and a plan | DIR-01 | must | passed | passed |
| DIR-T03 | 111 | the form for adding a customer has a labelled name, a choice of two plans and a button | DIR-07 | should | passed | passed |
| DIR-T04 | 132 | a customer created by a request is stored with the name and plan that were sent | DIR-02 | must | passed | passed |
| DIR-T05 | 150 | a second customer with a name already in use is refused and not stored | DIR-03 | must | passed | passed |
| DIR-T06 | 173 | a customer added through the form is listed | DIR-02 | must | passed | passed |
| DIR-T07 | 205 | upgrading one customer changes that customer and no other | DIR-04 | must | passed | failed |
| DIR-T08 | 227 | removing one customer through the page removes that customer and no other | DIR-05 | must | passed | passed |
| DIR-T09 | 249 | removing a customer that is not there is answered with not found | DIR-06 | should | passed | passed |
| DIR-T10 | 267 | sixty customers added one after another through the form are all listed | DIR-08 | could | passed | passed |
| DIR-T11 | 302 | each customer returned by the data interface has an id, a name and a plan, and nothing else | DIR-01 | must | passed | passed |
| DIR-T12 | 320 | a second customer whose name differs only in capitals is refused and not stored | DIR-03 | must | passed | failed |

## The six tests of the order desk

Code: `triage.spec.ts`. **No written requirement exists for the order desk.**

What was observed of all six:

- **One run,** made under conditions arranged by a script for an earlier exercise. What those conditions were
  is not given here. The settings run a failed test once more, so each test has a first attempt and a retry.
- **Repeat runs:** straight after that run each test was run 10 more times, each time once, with no retry.
- **Time taken:** the time of each attempt, in seconds. Each test waits up to 2 seconds for the total.
- **The failure message** of the first attempt: what the test expected and what it received.

| Test | Line | Name | First attempt | Retry | Ten repeats | Expected | Received |
|---|---|---|---|---|---|---|---|
| ORD-2001 | 35 | order ord-2001 shows its total | failed, 2.17 s | failed, 2.17 s | failed 10 of 10 | "Order total: 120.00" | "Order total: 100.00" |
| ORD-2002 | 42 | order ord-2002 shows its total | failed, 0.15 s | failed, 0.16 s | failed 10 of 10 | "Order total: 37.50" | "Order total: loading…" |
| ORD-2003 | 50 | order ord-2003 shows its total | failed, 2.17 s | failed, 2.17 s | failed 10 of 10 | "Order total: 67.00" | "Order total: unavailable" |
| ORD-2004 | 57 | order ord-2004 shows its total | failed, 2.16 s | failed, 2.16 s | failed 10 of 10 | "Order total: 34.60" | "Order total: unavailable" |
| ORD-2005 | 64 | order ord-2005 shows its total | failed, 2.16 s | passed, 0.33 s | failed 3 of 10 | "Order total: 119.00" | "Order total: 0.00" |
| ORD-2006 | 71 | order ord-2006 shows its total | failed, 2.16 s | passed, 0.35 s | failed 0 of 10 | "Order total: 34.00" | "Order total: loading…" |

One of the six was run again later, on another day, with nothing arranged: ORD-2001. It failed on the first
attempt and on the retry, with the same expected and received values as above.
