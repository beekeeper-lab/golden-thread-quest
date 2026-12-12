# Proof: Combine API Setup and Verification with UI Behavior

Quest `playwright-api-assisted-test`, attempt 001.

## 1. What this is

The quest asks for one rule of an application to be tested twice: once with every step done on the screen,
and once with a faster test that uses the application's API for the steps around the one being tested.
The two are then timed, and the fast one is broken on purpose to show it still fails when it should.

The application is a made-up order desk written for this quest. It runs on this computer only, keeps
everything in memory, and all its data is invented. Its API is called "the back door" here: the way a
program asks the application to do something directly, with no clicking.

In this file, "by hand" means "without the tool": worked out by reading and reasoning, before anything
was run. "The assistant" is the AI assistant that wrote the code and this file. "I" is the participant.

The evidence is these files. All paths are inside `participant/`.

| File | What it is |
| --- | --- |
| `tests/playwright/api-assisted.spec.ts` | The fast test |
| `tests/playwright/ui-only.spec.ts` | The slow test |
| `tests/playwright/api-assisted.config.ts` | The settings both tests run with |
| `tests/playwright/demo-app/desk-server.mjs` | The made-up order desk |
| `tests/playwright/tools/api-assisted-check.mjs` | The script that runs, times, breaks and scans |
| `context/playwright/api-boundary.md` | The note on what the back door is and is not trusted for |
| `evidence/playwright-api-assisted-test/attempt-001/logs/timing-run.txt` | The record that script wrote |
| `evidence/playwright-api-assisted-test/attempt-001/logs/independent-read.txt` | What another reader found |

## 2. Approach

The rule under test is: on an order's page, pressing "Cancel order" and then "Yes, cancel" marks the
order as cancelled.

**The slow test** does seven steps, all on the screen: sign in, press "New order", choose a customer,
fill in the item, confirm the order, cancel it, and remove it.

**The fast test** does six steps. Three are through the back door and three are on the screen.

| Step | Where | What |
| --- | --- | --- |
| 1 | Back door | Make the one order the test needs |
| 2 | Screen | Sign in |
| 3 | Screen | Open the order's page |
| 4 | Screen | Cancel the order. This is the behaviour under test |
| 5 | Back door | Read the stored order and check it is really cancelled |
| 6 | Back door | Remove the order, whether the test passed or failed |

The back door is never used to cancel. The fast test's helper can make an order and read one. It has no
way to cancel one.

**The run script** then does four things and writes one record, `logs/timing-run.txt`:

1. It runs each test five times against the working application and takes the middle value of the times.
2. It counts, from the application's own log, the pages, forms and back-door requests each test used.
3. It runs each test against the application with one fault switched on, for each of four faults, and
   compares what happened with the answer agreed by hand beforehand.
4. It searches everything that was printed, and every file Playwright left behind, for credentials.
   If it finds one, it writes nothing.

The four faults are switched on when the application starts:

| Fault | What is broken |
| --- | --- |
| `dead-button` | On the order's page, "Yes, cancel" does nothing |
| `lying-screen` | The order's page says cancelled, and the order is really still open |
| `dead-confirm` | On the confirm screen, "Confirm order" does nothing. The order's page is fine |
| `api-down` | Every request to the back door has its connection cut. The screens are fine |

## 3. Choices

The assistant put each of these to me as a question with a recommendation and a small example. I agreed
to each before anything was built on it.

| # | What I chose | Why |
| --- | --- | --- |
| 1 | A new small application for this quest | The earlier ones belong to quests already reviewed |
| 2 | Cancelling an order as the rule under test | It is one clear action with one clear result |
| 3 | The back door does three jobs: make, read, remove. Never the cancel | If it cancelled, the screen would not be tested |
| 4 | A fresh made-up key for every run, kept out of every file | A key that is never written cannot be left behind |
| 5 | One marked order per test, removed at the end, with a final check for leftovers | So the test touches only its own data |
| 6 | Five runs of each test, the middle value, and no slowness added | A fair number matters more than a good one |
| 7 | Two faults on the cancel itself | To show the fast test fails when it should |
| 8 | A third fault the fast test was expected to miss | To show its blind spot with a run, not only an argument |

Later, as the work went on, I also chose:

- that the fast test signs in on the screen, with no signed-in session handed out by the back door;
- to send the files to one independent reader;
- to close the second way the key could leak, which that reader found;
- to add a fourth fault that cuts the back door, to show that fix working;
- to keep whatever the last run said about the timing, and not run again for a better number.

## 4. One bug the API-assisted approach could miss

**A "Confirm order" button that does nothing.**

With that fault, no person can make an order by clicking: the last screen of making one is dead. So no
person can reach an order's page to cancel anything. For someone using the application, cancelling is
broken along with everything else about orders.

The fast test does not notice. It makes its order through the back door, which does not go near the
confirm screen, and then finds the cancel working. It passes.

This was run, not only reasoned. The by-hand answer, agreed before the run, was that the fast test would
pass and the slow test would fail at its step 5, "confirm the order". The record says, in
`logs/timing-run.txt`:

    3. With 'Confirm order' broken (dead-confirm), the API-assisted test: passes. The UI-only test: fails at step 5

Why it happens: the fast test skips the three screens that make an order, and the "New order" link. That
is exactly where its speed comes from. Whatever a test skips, it cannot see.

What follows from it: a passing fast test does not mean "a person can cancel an order". It means "if an
order exists, it can be cancelled on its page". The screens that make an order need a test of their own.
The slow test is one such test, and it caught this fault.

The note `context/playwright/api-boundary.md`, part 5, lists three smaller things the fast test also
cannot see. Those three were found by reading and were not tried with a run.

## 5. The seven criteria

Each quoted line is copied word for word from the file named above it. Short names are used for three
files: "the fast test" is `tests/playwright/api-assisted.spec.ts`, "the record" is `logs/timing-run.txt`,
and "the note" is `context/playwright/api-boundary.md`.

**Criterion 1. Setup is performed through the API and creates only the data the test needs.** Met.
Step 1 of the fast test makes one order through the back door, and nothing else. From the fast test:

    const made = await backDoor.makeOrder(marker);

The application's own log shows three back-door requests for the whole test: one to make the order, one
to read it, one to remove it. From the record:

    API-assisted  pages loaded: 4   forms sent: 2   requests to the back door: 3

**Criterion 2. The behaviour under test is performed through the UI.** Met.
The cancel is two real clicks on the order's page. From the fast test:

    await page.getByRole("button", { name: "Yes, cancel" }).click();

The helper the test is given cannot cancel, so the back door cannot do it by mistake.

**Criterion 3. The outcome is verified through the API, not only by what the UI shows.** Met.
Step 5 reads the stored order through the back door. From the fast test:

    expect(stored.status, "what is stored should agree with what the page showed").toBe("cancelled");

That this check does real work was shown with the `lying-screen` fault, where the page says cancelled
and the order is still open. The page check in step 4 passed and this one failed. From the record:

    What happened: fails at step 5. The step: "5. BACK DOOR: the stored order is really cancelled"

**Criterion 4. The API-assisted test takes less than half the time, or the note explains why not.**
Met by the number, narrowly, and the note explains. From the record:

    1. Middle value of 5 runs: the API-assisted test 274 ms, the UI-only test 554 ms, which is 49% of it. Less than half: yes

Half would have been 277 ms, so it passed by 3 milliseconds. That is too thin to rest on alone. Part 7 of
the note says why the gap is small on this computer and what the count of pages and forms shows instead.
From the note:

    That is under half by 3 milliseconds. The fair summary is "about half, a little under", and it should not

**Criterion 5. Breaking the UI behaviour makes the API-assisted test fail.** Met, for two faults.
With "Yes, cancel" dead, the fast test failed at step 4. With the lying screen, it failed at step 5.
Both were the steps agreed by hand before the run. From the record:

    2. With the cancel broken on the screen, the API-assisted test failed at the step agreed by hand, for dead-button and for lying-screen: yes

**Criterion 6. Credentials come from the environment and appear in no output.** Met, within the limits
in part 7. The key is read from the environment and is in no file. From the fast test:

    const key = process.env.DESK_API_KEY ?? "";

The run script searched everything printed and every file Playwright left. From the record:

    The key of this run, searched for exactly: found 0 times

**Criterion 7. The note says what the API is not trusted for.** Met.
Part 3 of the note is headed "What the back door is never trusted for" and names the cancel. Part 4 names
what it is not asked to do, and part 5 what the test cannot see. From the note:

    This is not left to care. The helper the test is given can make an order and read an order. It has no way

## 6. How it was checked

**By hand first, then the run.** Before any test was run against a fault, the assistant and I agreed what
each test should do. Only then was it run. The agreed answers are written into the run script, and the
record prints each one beside what happened.

| The application | The fast test, by hand | The slow test, by hand |
| --- | --- | --- |
| Working | passes | passes |
| `dead-button` | fails at step 4 | fails at step 6 |
| `lying-screen` | fails at step 5 | fails at step 7 |
| `dead-confirm` | passes | fails at step 5 |
| `api-down` | fails at step 1 | passes |

All ten came out as agreed. For the eight runs with a fault, the record says:

    5. Runs with a fault switched on that did not come out as agreed by hand: 0 of 8

One row deserves a second look. With `lying-screen`, the slow test fails at step 7, which is its clean-up
and not its cancel step. It passed the cancel step, because the page said "cancelled". It failed later
only because "Remove order" was refused for an order that was still open. So the slow test caught that
fault by accident. A slow test with no clean-up step would have passed.

**Test first, see it fail.** Each fault is a planted fault: the application is broken on purpose so that
a test can be seen to fail. A test that has only ever passed has shown nothing.

**The scan.** After the runs, the script searches for the key itself, for anything shaped like a key or a
session cookie, and for anything shaped like the sign-in password. It searches what was printed and the
files Playwright left. If it finds anything it prints only counts and writes no record.

**An independent reader.** Another AI, started fresh, read a copy of the files and reported 32 findings.
The assistant checked each against the files before acting on it. 21 led to a fix or a correction, 8 were
left with a reason, and 3 were things the reader found correct. All 32 are in `logs/independent-read.txt`.

**What I ran myself.** The assistant cannot start the application or run Playwright from where it works.
I ran every command in my own terminal, and the assistant read the results. The saved record is the
output of the last of those runs.

## 7. Limits

**What could not be done, or was not done**

- **Nothing here was tried on a real application.** The order desk is small, made up, and answers at
  once. On it the fast test saves about a quarter of a second. The quest's safety rule allows only an
  application run on this computer.
- **The timing is one saved run on one computer.** It came out at 49%. A different computer, or the same
  one on a different day, could give a little over half.
- **Criterion 5 is shown for two faults.** Other ways of breaking the cancel were not tried: a refusal by
  the server, a cancel of the wrong order, or a dead "Cancel order" button.
- **Three blind spots of the fast test were found by reading and not tried with a run.** It reaches the
  order's page by address and not by the link in the list. It never presses "No, keep it". It checks only
  its own order, so a cancel that also cancelled others would pass.
- **One fix was never run.** A request for the address `//` used to stop the application. The code was
  changed. Nothing sends that address, so no run shows the cure.
- **The scan has edges.** It covers runs made by the run script. A run made by hand with Playwright's
  ordinary output, or with tracing switched on, is scanned by nothing. It does not find a credential
  written in code form, such as base64.
- **One clean-up case is not covered by the test itself.** If the back door makes an order and its answer
  is lost, the test has no id to remove. The run script's own check for leftovers would find that order.
- **With the back door cut, leftovers cannot be counted.** In the `api-down` runs the record says the
  count "could not be asked". The slow test passed in that run and removes its order on the screen.
- **The reader was one AI of the same kind as the assistant.** No person read the code line by line, and
  the fixed files were not read a second time.
- **The stretch goals were not attempted.**

**Not checkable from these files**

These are true as far as the assistant and I know, but no file in the evidence shows them.

- That the by-hand answers were agreed before each run. They sit in the same script that runs the tests.
- That the scan found the first key leak on a trial run. That run wrote nothing, by design.
- What the three earlier runs of the script gave (50%, 45% and 48%). Only the last run is saved.
- The output of the experiment that confirmed the second key leak, and the reader's own report.
- That I ran the commands myself, and that the saved run was not picked from several for its number.

## 8. Sensitive values

No real login, token, key or session cookie was used anywhere in this work. Every value below is made up
by a program at the moment it is needed, and is gone when that program stops.

| Value | Where it comes from | Where it goes | Why it is in no file |
| --- | --- | --- | --- |
| The back door's key | The run script makes 24 random bytes for each run | Handed to the application and the fast test in the environment | It is never written or printed |
| The sign-in password | Each test makes a random one as it types it | Typed into the sign-in screen | The application accepts any password and logs none |
| The session cookie | The application makes 16 random bytes at sign-in | Held by the test's browser until it closes | No trace, screenshot or video is kept |

The slow test is run without the key. It has no use for one.

How this was checked, and not only intended: the run script searched everything printed and every file
Playwright left, in every run. From `logs/timing-run.txt`:

    Anything shaped like a key or a session cookie (32 or more characters of 0-9 and a-f): found 0 times

Two made-up values are written out in full in the try-out scripts, on purpose. Neither opens anything.

- `tests/playwright/tools/try-desk-api.mjs` sends a deliberately wrong key, to show that it is refused.
- `tests/playwright/tools/try-playwright-error.mjs` sends a harmless marker in the key's place, to see
  whether Playwright's error would show it.

The repository's own secret scan, `tools/secret_scan.py`, was also run over the files of this quest. Its
first run reported one finding, in the made-up application: the line that reads the key's name from the
environment. That line holds no key. I chose to mark it with the scanner's own "looked at, allowed"
comment, which stays in the file for anyone to see and question. The scan then reported no finding. From
`logs/secret-scan.txt`:

    secret-scan: 13 files scanned, 0 finding(s)

That mark and two lines of comment were added to `desk-server.mjs` after `logs/timing-run.txt` was made.
Nothing that runs was changed, and the tests were not run again.

Other things kept out of the evidence: personal names, email addresses, the name of this computer, and
home-folder paths. In the record, the folder of this repository is shown as `[repo]`.

## 9. Mistakes made and corrected

All of these were the assistant's. None was hidden or quietly changed. Most cannot be checked from the
files, because a corrected mistake leaves no trace. They are listed so that the account is complete.

**Mistakes that could have let the key out**

1. **The key was named in Playwright's settings.** Playwright's JSON report prints the settings, so the
   key was printed once for every run of the fast test. The scan found it on the first trial run and
   nothing was written. The settings no longer name the key. The application inherits it instead.
2. **Playwright's error for a failed back-door request carries the key.** The assistant did not know
   this. The independent reader raised it, and an experiment with a harmless marker confirmed it. The
   test now replaces that error with a plain message, and the `api-down` fault shows the replacement.
3. **The scan did not read the files Playwright leaves.** The reader found this. The scan now reads all
   of them.

**Mistakes in what the assistant said or wrote**

4. **A wrong prediction about the timing.** The assistant said beforehand that the fast test would
   probably not get under half. It did, narrowly, in each of the four runs. The closest was the first,
   which showed as 50% and was under half by half a millisecond.
5. **"Four screens."** The assistant told me, and wrote in the note, that the fast test skips four
   screens. It skips three screens and one link. The note is corrected.
6. **Other overstatements in the note.** That the screen is used "only" for the behaviour under test,
   that signing in costs "one extra screen", and that the fast test "fails only when cancelling breaks".
   The reader found all three. The note is corrected.
7. **A sentence in the record that claimed too much.** It said nothing else in the tools' output was
   changed, when error text is shortened. The record now says exactly what is shown and what is cut.
8. **A miscount in the log of the independent read.** The first draft said 22 findings fixed and 7 left.
   Counted again against the list, it is 21 and 8. The log has the right numbers.
9. **Words put in my mouth before I saw them.** In parts 6 and 8 of this file the assistant wrote
   sentences as "I" before showing them to me, against our agreed way of working. Each time it said so,
   showed them, and I approved them afterwards.

**Mistakes in the scripts**

10. **A count that was off by one.** The run script's own requests, made to look for leftovers, were
    being counted as the test's. The record showed 4 and 1 back-door requests where 3 and 0 were right.
11. **A log cut short.** The try-out script stopped the application before its last log line arrived,
    so 12 of 13 lines were shown.
12. **An exit code that said "all well" too easily,** a summary line that said "yes" for any failure, and
    no check that the application answering was the script's own. The reader found these.
13. **Smaller faults the reader found:** a request that could stop the application, a clean-up that
    accepted any "not found", settings that would use a stray application, and no limit on a single
    click. All four are changed. The first of them was never run, as part 7 says.

## 10. Reflection

The quest asks: "Where does your shortcut stop being a faithful test of the user's experience?"

By creating the order through the backend, it removes that aspect of the user experience.
