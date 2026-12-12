# Playwright tests for the customer directory

Browser tests, written with Playwright, for a small made-up customer directory. The directory is
part of this folder (`demo-app/server.mjs`) and runs on your own computer. It has no real data and
no logins.

This page takes you from a fresh copy of the folder to one passing test. It should take about
ten minutes, most of it waiting for two downloads.

## What you need first

| What | Version | How to check | Notes |
|---|---|---|---|
| Node.js | 22.18.0 or newer (written with 22.23.5) | `node --version` | Older versions cannot run the `.mts` and `.ts` tools here |
| npm | 10 or newer (written with 10.9.9) | `npm --version` | Comes with Node |
| Git | 2 or newer (written with 2.50.1) | `git --version` | To fetch the project in step 0 |
| An internet connection | | | Only for steps 2 and 3, which download |
| About 500 MB of free disk | | | Mostly the browser |

That is the whole list for the quick start below. For those steps you do **not** need Python, a
database, an account anywhere, or a browser of your own: step 3 downloads the one the tests use.

One thing outside the quick start needs more. The check that is run before work is handed in,
`tools/project-setup-check.ts`, uses the repository's own secret scanner, which is a Python
program. It needs the repository's Python set up as the repository's own guide describes, at
`.venv` in the top folder. A newcomer does not need it to get the tests running.

Two more things are installed for you by the steps below, at fixed versions:

| What | Version | Installed by |
|---|---|---|
| Playwright (`@playwright/test`) | exactly 1.63.0, pinned in `package.json` and `package-lock.json` | step 2 |
| Chromium | the build Playwright 1.63.0 asks for | step 3 |

Written and tried on macOS 26.6 (Apple silicon). Not tried on Windows or Linux; step 4's `cp` is
`copy` in the Windows command prompt.

## Quick start

Run these in order. Step 0 is typed wherever you keep your projects; the rest are typed in the
folder step 0 ends in.

**0. Get the project**, and move into this folder. Your team gives you the repository's address.
Put it, and the name of the folder the first command makes, where the two blanks are.

```text
git clone <the repository's address>
cd <the folder it made>/participant/tests/playwright
```

You should see "Cloning into" and the folder's name. After the second command, `ls` shows this
`README.md` and a `package.json`.

**1. Check Node is new enough.** You need 22.18 or newer.

```bash
node --version
```

You should see a version starting `v22.18` or higher.

**2. Install the packages**, exactly the versions in the lock file.

```bash
npm ci
```

You should see a line starting "added" and no line starting "npm error".

**3. Fetch the browser** the tests run in.

```bash
npx playwright install chromium
```

The first time, it downloads about 280 MB in three parts and shows a progress bar for each. If
you already have this build, it prints nothing.

**4. Make your own settings file** from the example.

```bash
cp .env.example .env
```

It prints nothing. The address of the application is now set in `.env`.

**5. Check your setup.**

```bash
npm run check
```

You should see every line start with `ok`, and the last line say "Nothing is in the way."

**6. Run the smoke test.**

```bash
npm run test:smoke
```

You should see "1 passed". That is the finish line: the browser started, the directory was
started for you, the page opened at the address in your `.env`, and the directory was stopped.

## Where the application's address is set

In one place: the line `BASE_URL=` in your `.env` file.

- No test file contains an address. A test says `page.goto("/")`.
- `playwright.config.ts` reads `BASE_URL` and puts it in front. It is the only file that does.
- `.env` is yours alone and is never kept in Git. `.env.example` is the copy that is kept.

Your `.env` has three settings:

| Setting | What it is | In the example |
|---|---|---|
| `BASE_URL` | Where the application answers | `http://127.0.0.1:4793` |
| `APP_START` | The command that starts the application. The test run starts it and stops it | `node demo-app/server.mjs` |
| `PLAYWRIGHT_OUTPUT_DIR` | Where a run leaves traces and screenshots | `test-results` |

To use another port, change the number in `BASE_URL`. The directory is told its port from that
address, so there is nowhere else to change it.

To test an application that is already running, set `BASE_URL` to its address and leave
`APP_START` empty. Nothing is started or stopped for you then.

To point one run somewhere else without editing anything, put the setting in front of the command.
A value given this way wins over the file:

```
BASE_URL=http://127.0.0.1:5000 npm run test:smoke
```

## How logins are supplied

Today there are none to supply. The customer directory has no sign-in, so no test needs a user
name, a password, a token or a cookie, and this folder holds none.

If a test ever needs one, the rule is the same as for the address:

- The value goes in your own `.env`, under a name such as `TEST_USER`. It never goes in a test, in
  `.env.example`, in `playwright.config.ts` or in any other file Git keeps.
- The test reads it with `process.env`, and stops with a clear message when it is missing.
- `.env.example` gets the name with an empty value and a line saying who to ask for a test account.
- Use an account made for testing. Never your own, and never a real customer's.
- If a test saves its signed-in state to a file, save it under `playwright/.auth/`. Git ignores that
  folder, along with `auth.json` and `storageState.json`.

Before handing work in, `node tools/project-setup-check.ts --dry` scans every file Git would keep
in this folder for anything shaped like a login, and checks that reports, traces and `.env` files
are ignored. That check is not part of the quick start. It needs Git and the repository's Python,
as "What you need first" says.

## When the first run fails

Start with `npm run check`. It looks at your setup without running anything and prints a line
starting `STOP` for each thing in the way, with the fix underneath. Fix the first one and run it
again.

If the check is clean and the test still fails, find the message below.

| What you see | What it means | What to do |
|---|---|---|
| "command not found: node" (or `npm`, or `git`) | It is not installed, or this terminal window has not loaded it | Open a new terminal window and try step 1 again. If it is still not found, install it: see "What you need first" |
| `npm error` and "can only install with an existing package-lock.json" | You are not in this folder | The second command of step 0 again, then step 2 |
| `npm error` mentioning the network or the registry | The download in step 2 could not reach npm | Check the connection, or your company's proxy settings, then step 2 again |
| "Executable doesn't exist" and "npx playwright install" | The browser is not downloaded, or is for another Playwright version | Step 3 again |
| "is already used, make sure that nothing is running on the port" | Something is already running at the address in `BASE_URL` | Stop it, or change the port in `BASE_URL`, or empty `APP_START` to test what is running |
| "Timed out waiting" and "config.webServer" | The command in `APP_START` did not bring the application up in time | Run that command yourself in this folder and read what it prints |
| "Process from config.webServer was not able to start", and the lines under it mention `serve-fixture` or `gtq` | There is no `.env`, or `BASE_URL` is empty, so the settings fell back to another application, which could not start | Step 4 again |
| A wait of many seconds, a line "[WebServer] built ... page(s)", then the smoke test fails at the heading | The same cause. Here the other application did start, and the test opened the wrong one | Step 4 again |
| "Process from config.webServer was not able to start", and the lines under it do not mention `serve-fixture` | The command in `APP_START` failed. The lines starting `[WebServer]` are what it printed | Correct `APP_START` in `.env`. The example has the working command |
| "BASE_URL must be a full address" | A typing slip in `.env` | Write it like `http://127.0.0.1:4793` |
| "net::ERR_CONNECTION_REFUSED" | `APP_START` is empty and nothing is running at `BASE_URL` | Start the application, or set `APP_START` |
| The test ran and an `expect` failed, with no "[WebServer] built" line | The setup works. The page is not what the test expects | Open the trace, below |

A failed test leaves a trace: a recording of what the browser did. The failure message ends with
the command to open it, which looks like this:

```
npx playwright show-trace test-results/<a folder named after the test>/trace.zip
```

Traces, reports and screenshots stay on your computer. Git ignores them; do not add them by hand.

If none of this helps, ask the team, and send the full output of `npm run check` and of the
command that failed. Read it through first: it should hold no password, and if it does, remove it.

## What else is in this folder

| Path | What it is |
|---|---|
| `smoke.spec.ts` | The smoke test from step 6 |
| `playwright.config.ts` | The main settings: address from the environment, the browser, no retries, the output folder |
| `.env.example` | The settings to copy in step 4 |
| `demo-app/server.mjs` | The made-up customer directory |
| `tools/setup-check.mts` | The check from step 5 |
| `tools/project-setup-check.ts` | The check that nothing generated or secret can reach Git |
| other `*.spec.ts` files | Earlier tests. Each group has its own `*.config.ts` and is run with `--config`. Some need more than this folder and are not part of the setup above |
