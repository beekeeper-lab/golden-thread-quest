// "Check my setup": looks at this computer and this folder and says, in plain words, what a
// test run would trip over. README.md, quick start step 5:  npm run check
//
// It reads only. It starts no application and no browser, installs nothing and changes no
// file. The exit code is 0 when nothing is in the way, 1 otherwise.

import { spawnSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { connect } from "node:net";
import { dirname, join, resolve } from "node:path";

const project = resolve(import.meta.dirname, "..");
const require = createRequire(join(project, "package.json"));

let problems = 0;
const ok = (text: string) => console.log(`ok    ${text}`);
const note = (text: string) => console.log(`note  ${text}`);
const stop = (text: string, fix: string) => {
  problems += 1;
  console.log(`STOP  ${text}`);
  console.log(`      Fix: ${fix}`);
};

function atLeast(version: string, wanted: number[]) {
  const have = version.replace(/^v/, "").split(".").map(Number);
  for (let i = 0; i < wanted.length; i += 1) {
    if ((have[i] ?? 0) > wanted[i]) return true;
    if ((have[i] ?? 0) < wanted[i]) return false;
  }
  return true;
}

function answers(host: string, port: number) {
  return new Promise<boolean>((done) => {
    const socket = connect({ host, port });
    const finish = (result: boolean) => {
      socket.destroy();
      done(result);
    };
    socket.setTimeout(1500, () => finish(false));
    socket.once("connect", () => finish(true));
    socket.once("error", () => finish(false));
  });
}

console.log("Setup check for the Playwright project");
console.log();

// 1. Node
if (atLeast(process.version, [22, 18, 0])) ok(`Node ${process.version} (22.18.0 or newer is needed)`);
else stop(`Node ${process.version} is too old. 22.18.0 or newer is needed.`, "install a newer Node 22 from nodejs.org, then start again at step 1.");

// Git fetched this folder in step 0. Nothing after that step needs it, so a missing Git is
// worth saying but is not in the way of a test run.
const git = spawnSync("git", ["--version"], { encoding: "utf8" });
if (git.status === 0) ok(`${git.stdout.trim().replace(/^git version/, "Git")} (needed to fetch the project, not to run the tests)`);
else note("Git was not found. The tests run without it; you need it to fetch updates and hand work in.");

// 2. Packages, and that they are the pinned version
const pinned = JSON.parse(readFileSync(join(project, "package.json"), "utf8")).devDependencies["@playwright/test"];
let installedIn = "";
try {
  const found = require.resolve("@playwright/test/package.json");
  const installed = JSON.parse(readFileSync(found, "utf8")).version;
  installedIn = dirname(found);
  if (installed === pinned) ok(`Playwright ${installed} is installed, the version package.json pins`);
  else stop(`Playwright ${installed} is installed, but package.json pins ${pinned}.`, "run: npm ci");
} catch {
  stop("The packages are not installed.", "run: npm ci");
}

// 3. The browser
if (installedIn) {
  try {
    const { chromium } = require("@playwright/test");
    if (existsSync(chromium.executablePath())) ok("The Chromium browser this Playwright version uses is downloaded");
    else stop("The Chromium browser this Playwright version uses is not downloaded.", "run: npx playwright install chromium");
  } catch {
    stop("Playwright could not say where its browser is.", "run: npm ci   and then: npx playwright install chromium");
  }
}

// 4. The settings file
const envFile = join(project, ".env");
if (!existsSync(envFile)) {
  stop("There is no .env file, so the tests do not know which address to open.", "run: cp .env.example .env");
} else {
  ok("A .env file exists");
  // Read the same way playwright.config.ts does: a value already in the environment wins.
  process.loadEnvFile(envFile);
  const baseUrl = (process.env.BASE_URL ?? "").trim();
  const appStart = (process.env.APP_START ?? "").trim();
  let target: URL | undefined;
  try {
    target = baseUrl ? new URL(baseUrl) : undefined;
  } catch {
    target = undefined;
  }
  if (!baseUrl) {
    stop("BASE_URL is empty in .env.", "set it to the application's address, for example BASE_URL=http://127.0.0.1:4793");
  } else if (!target || (target.protocol !== "http:" && target.protocol !== "https:")) {
    stop(`BASE_URL is not a full address: ${JSON.stringify(baseUrl)}.`, "write it like http://127.0.0.1:4793");
  } else {
    ok(`BASE_URL is ${target.origin}`);
    const port = Number(target.port || (target.protocol === "https:" ? 443 : 80));
    const running = await answers(target.hostname, port);
    if (appStart && running) {
      stop(
        `Something already answers at ${target.origin}, and APP_START is set, so the test run would try to start a second one.`,
        "stop what is running there, or pick another port in BASE_URL, or empty APP_START to test what is already running.",
      );
    } else if (appStart) {
      ok(`Nothing answers at ${target.origin} yet; the test run will start the application with: ${appStart}`);
    } else if (running) {
      ok(`APP_START is empty and something answers at ${target.origin}; the tests will use it as it is`);
    } else {
      stop(
        `APP_START is empty and nothing answers at ${target.origin}.`,
        "start the application yourself, or set APP_START in .env so the test run starts it.",
      );
    }
  }
  if (!(process.env.PLAYWRIGHT_OUTPUT_DIR ?? "").trim()) {
    note("PLAYWRIGHT_OUTPUT_DIR is empty, so traces go three folders above this one. Set it to test-results.");
  }
}

console.log();
if (problems === 0) {
  console.log("Nothing is in the way. Next: npm run test:smoke");
} else {
  console.log(`${problems} thing(s) to fix first. Fix the first STOP, then run this check again.`);
  process.exit(1);
}
