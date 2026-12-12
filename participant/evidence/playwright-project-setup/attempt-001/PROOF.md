# Proof: Create a Documented Playwright Project

"I" is the participant. The assistant's work is called the assistant's.

## 1. What this is

A Playwright project that a newcomer can set up by following its README. It is in
`participant/tests/playwright/`. The application it tests is a made-up customer directory that
runs on the newcomer's own computer and has no logins.

| File | What it is |
|---|---|
| `participant/tests/playwright/README.md` | The setup document |
| `participant/tests/playwright/package.json`, `package-lock.json` | The pinned versions |
| `participant/tests/playwright/playwright.config.ts` | The settings |
| `participant/tests/playwright/.env.example` | The settings a newcomer copies |
| `participant/tests/playwright/smoke.spec.ts` | The smoke test |
| `participant/tests/playwright/.gitignore` | What Git must not keep |
| `participant/tests/playwright/tools/project-setup-check.ts` | The check that produced `logs/ignore-check.txt` |
| `participant/tests/playwright/tools/clean-run.mts` | The tool that produced `logs/clean-run.txt` |
| `participant/tests/playwright/tools/setup-check.mts` | The "check my setup" command |
| `participant/tests/playwright/tools/settings-compare.mts` | The tool that produced `logs/settings-compare.txt` |
| `participant/tests/playwright/tools/evidence-copy-check.mts` | The tool that produced `logs/copy-check.txt` |
| `logs/clean-run.txt`, `logs/ignore-check.txt` | The two main records |
| `logs/settings-compare.txt` | The changed settings file compared with the earlier one |
| `logs/package-lock.json.txt`, `logs/copy-check.txt` | A copy of the lock file, and the record that copies match |

The application's numbered attempt folder holds a copy of this folder, `attempt-001`.

## 2. What broke when the document was followed from scratch

In the six steps of the quick start, nothing broke. The faults were found around them.

Before the first run, I predicted step 3, the browser download, would be the one to fail. The
assistant predicted step 6, the smoke test. Both predictions were wrong.

The first trial did not test my prediction fairly. Step 3 printed nothing and took under a
second, because the computer already had the browser from earlier work. The tool was changed to
set aside the computer's saved packages and browsers, so that steps 2 and 3 download for real.
Step 3 then downloaded about 280 MB in three parts and passed.

What was found instead:

- **The document was wrong in one place.** Its failure table said one error message means the
  settings file is missing. Breaking the setup on purpose showed the same message also appears
  when the start command is wrong. A newcomer with a typing slip there would have been sent to
  the wrong fix. The row was split in two.
- **Git would have kept run leftovers.** Before the project had an ignore file of its own, the
  check failed 9 times: reports, traces, screenshots and videos would all have been kept.
- **A probe found ten more.** Among them saved sign-in files under their usual names, and a
  trace saved by hand. These were added to the ignore file and to the check.
- **Two files could not be made the way first planned.** The lock file needed the internet,
  and the example settings file is one the assistant is not allowed to write. I ran the command
  that made each. The assistant wrote the contents of the example settings file, and npm wrote
  the lock file from the package file the assistant wrote.

## 3. The seven criteria

Each quoted line is copied word for word from the file named above it. `logs/` is this folder's.

**Criterion 1: the setup document lists every prerequisite with versions.**
From `participant/tests/playwright/README.md`:

    | Node.js | 22.18.0 or newer (written with 22.23.5) | `node --version` | Older versions cannot run the `.mts` and `.ts` tools here |
    | npm | 10 or newer (written with 10.9.9) | `npm --version` | Comes with Node |
    | Git | 2 or newer (written with 2.50.1) | `git --version` | To fetch the project in step 0 |
    | Playwright (`@playwright/test`) | exactly 1.63.0, pinned in `package.json` and `package-lock.json` | step 2 |

The list covers the quick start, step 0 included. The check run before work is handed in needs
more, and the document now says so. See part 8.

**Criterion 2: following the document on a clean checkout reaches a passing smoke test.**
From `logs/clean-run.txt`:

      Both empty before the first command: yes
        Cloning into 'golden-thread-quest'...
      The clone is at commit a07cdb9, the last commit here (same).
      Steps 1 to 6 that ended with exit code 0: 6 of 6.
      Smoke test: PASSED (the last step printed "1 passed").

The tool has no list of steps of its own. It reads the commands out of the README's quick start
and runs exactly those. Step 0 is a real `git clone` into a new folder outside the repository.

**Criterion 3: the target URL comes from configuration, not from test code.**
From `participant/tests/playwright/smoke.spec.ts`:

      const response = await page.goto("/");

From `participant/tests/playwright/playwright.config.ts`:

    const baseUrlSetting = (process.env.BASE_URL ?? "").trim();

The assistant also searched all 15 test files in the folder for an address. None contains one.

**Criterion 4: credentials come from the environment and appear nowhere in the repository.**
From `logs/ignore-check.txt`:

      ok    0 findings in 108 files
      ok    the scanner finds a made-up login planted in a throwaway file (then deleted)

From `participant/tests/playwright/README.md`:

    Today there are none to supply. The customer directory has no sign-in, so no test needs a user

This project has no logins at all. "From the environment" is shown as a rule in the README, and
"nowhere in the repository" by the scan. Nobody has supplied a real one this way here.

**Criterion 5: reports, traces and downloads are ignored by Git.**
From `logs/ignore-check.txt`:

      ok    trace: test-results/smoke-chromium/trace.zip  <- rule "test-results/" (participant/tests/playwright/.gitignore line 10)

From `logs/clean-run.txt`, after real runs in the new folder, some of them failing and leaving traces:

      Ignored by Git: .env, node_modules/, test-results/
      Of those Git sees, not among the copied ones (things the run created that Git would keep): 0

**Criterion 6: dependency versions are pinned.**
From `participant/tests/playwright/package.json`:

        "@playwright/test": "1.63.0"

The version has no "or newer" mark. `package-lock.json` records three packages, each at 1.63.0
with a fingerprint. The document's step 2 is `npm ci`, which installs only what the lock file
says. From `logs/clean-run.txt`:

        added 3 packages, and audited 4 packages in 422ms

From `logs/copy-check.txt`, which reads the lock file itself:

       The copy here: logs/package-lock.json.txt   03e4af47ea524fc9   same
       @playwright/test  version 1.63.0  integrity recorded
       playwright  version 1.63.0  integrity recorded
       playwright-core  version 1.63.0  integrity recorded

**Criterion 7: the document says what to do when the first run fails.**
From `participant/tests/playwright/README.md`:

    Start with `npm run check`. It looks at your setup without running anything and prints a line

From `logs/clean-run.txt`, with the settings file removed on purpose:

        STOP  There is no .env file, so the tests do not know which address to open.
              Fix: run: cp .env.example .env

Seven ways of breaking the setup were tried, and the real messages are in part C of that record.

## 4. The earlier quest's file that was changed

`playwright.config.ts` was written for my first Playwright quest, which was approved. This quest
names that same file and asks it to show things it did not: the address taken from the
environment, and the browser. The two pulled in opposite directions. The assistant offered two
roads, changing the file carefully or asking the program's owner first, and said it leaned
towards the first. I picked the first.

What was added: reading a `.env` file, `BASE_URL`, `APP_START`, a setting for the output folder,
the browser's name, and comments. 70 lines added, 8 removed.

What was kept: with none of those settings present, the file does what it did before. From
`logs/settings-compare.txt`:

    The other 61, compared line by line (file, line, name, tags): same
    Application started: same

The tests were listed, not run. No earlier test has been run through the changed file.

One consequence: if a `.env` file is ever placed in this folder inside the repository, my first
quest's test would be pointed at the customer directory and would fail. A newcomer's copy is a
separate folder, where this does not arise.

## 5. Who did what

In my own words: I guided the assistant in the development of it, based on my prior experience
of building Playwright setups on my own.

**Mine**

- Where the address lives. Asked where it had lived on teams I had worked with, I said it
  lived in an env file and rarely caused trouble. The project does it that way.
- The prediction that step 3, the browser download, would be the step to fail. It was wrong.
- Every command that needed the internet, a browser, or a file name the assistant may not
  write: making the lock file, making the example settings file, and each clean run.
- The wording, in part 2, about who made those two files.
- Combining my work with a review by hand, when starting this quest collided with the review of
  the one before it.

**Recommended by the assistant and agreed by me**

- Changing the earlier quest's settings file carefully, rather than asking first.
- Using the made-up customer directory for the smoke test.
- Having the test run start the application, in one step.
- A tool that reads its commands out of the README, rather than keeping its own list.
- Probing the ignore check for gaps, fixing the ones with well-known names, and stating the rest.
- Setting aside the computer's saved packages and browsers, to test the download for real.

**The assistant's**

- All of the code and text: the README, the settings, the smoke test, the ignore file, the three
  tools and the comparison tool.
- The contents of the example settings file and the package file.
- Finding the gaps in its own check, and the wrong row in its own failure table.

## 6. Limits and mistakes

**Not tested**

- One computer, one operating system: macOS on Apple silicon. Not Windows, not Linux.
- The computer that followed the document already had Node, npm and Git. Installing those is
  not in the steps and was not tested.
- The clean checkout is a clone of this repository on the same computer, with three changed
  files copied over it. It is not a clone from the address a newcomer would be given.
- A company network, a proxy, or no network. Two rows of the failure table were never seen for
  real: a network failure and a start-up timeout. Nor was a Node that is too old.
- No earlier test has been run through the changed settings file. They were listed.
- This folder also holds earlier tests that need more than this folder. A newcomer who runs
  every test at once, instead of the smoke test, would see most of them fail.

**What the checks cannot see**

- The ignore check asks Git about examples. A file with an ordinary name, such as
  `screenshot.png`, saved by hand into the folder, is not caught.
- The check fails if the scanner skips a file. That safeguard has never been seen to fail,
  because every file here is one the scanner reads.
- No login exists in this project, so criterion 4 is met by a rule and a scan, not by use.

**Not checkable from these files**

- That I ran the commands, and that the two predictions were made before the first run.
- The failing first runs of the ignore check, 9 failures and then 10. They were trials that
  wrote nothing. So was the first clean run, the one that downloaded nothing.
- That my terminal could not find Node before the repeated run. It happened outside any record.

**Sensitive values**

None. The records were searched for my name, login, computer name and home folder. The clean-run
tool replaces the new folder's path with `<fresh>` and refuses to write if a name remains.

**Mistakes made and corrected, all the assistant's**

- The ignore check first named the wrong file as the source of a rule.
- The quick start first carried two guessed figures. They were removed, and one was replaced
  by a figure seen in a run.
- One row of the failure table gave one cause for a message that has two.
- A warning in the record was blamed on the wrong setting. The first fix did nothing.
- Part 3 quoted a count of 106 that a later change made out of date.
- Git was known to be missing from the prerequisites and was written up as a limit, not fixed.
  The review asked for the fix.
- The clean-run tool misread one line from Git and reported the README as a stray file.

## 7. Reflection

*What is the first thing a new teammate would still get stuck on?*

Asked what I would tell a newcomer who had just reached "1 passed", I said: "start writing
some tests!" That is where they would get stuck. The document takes them to one passing test
and stops. It does not say how to write the next one.

## 8. After the review

The first review asked for changes. Each finding is answered here by its number.

**finding-1: prerequisites.** Git is now in the prerequisites table, with a version. The quick
start has a step 0 that fetches the project and moves into its folder. The sentence about Python
now covers the quick start only, and a new paragraph says the hand-in check needs the
repository's own Python.

The review did not ask for the clean run to be repeated. The assistant recommended it, so that
step 0 would be followed and not just written, and I ran it. The run now starts with a real
`git clone` into an empty folder. Three files had changed since the last commit; the record
names each, and they were copied over the clone.

**finding-2: the lock file.** `package-lock.json` was in the first hand-in, at
`participant/tests/playwright/package-lock.json`. A copy is now in this folder as
`logs/package-lock.json.txt`, and `logs/copy-check.txt` records that the two are the same.

**finding-3: the folder name.** `logs/copy-check.txt` lists a fingerprint for every file in
`attempt-001` and in the application's numbered folder, and records that they match.

**What repeating the run found**

- Before it could start, my terminal could not find Node. The document's failure table had no
  row for that. It has one now.
- With no settings file in a real clone, another application starts, and after about 18
  seconds the smoke test fails at a heading. The first run, in a bare folder, could not show
  this. The table has a row for it now.
- The assistant's tool misread one line from Git and reported the README as a stray file.
  Corrected; the record says 0.

One tool, `tools/evidence-copy-check.mts`, was added after the clean run. No step uses it.
