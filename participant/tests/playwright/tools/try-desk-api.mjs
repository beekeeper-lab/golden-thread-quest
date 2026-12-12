#!/usr/bin/env node
// Try the back door of demo-app/desk-server.mjs by hand, for the playwright-api-assisted-test quest.
//
//   node tools/try-desk-api.mjs
//
// It makes a fresh made-up key, starts the application with it on port 4806 (not the usual 4805, so
// that an application already running is left alone), sends the requests below, prints what came
// back beside what was expected, and stops the application. The key is held in memory only. The last
// line says how many times the key appears in everything this script printed: it must be 0.

import { spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const port = 4806;
const base = `http://127.0.0.1:${port}`;
const key = randomBytes(24).toString("hex");
const printed = [];
const say = (line) => { printed.push(line); console.log(line); };

const app = spawn(process.execPath, [join(here, "..", "demo-app", "desk-server.mjs")], {
  env: { ...process.env, DESK_PORT: String(port), DESK_API_KEY: key },
  stdio: ["ignore", "pipe", "pipe"],
});
const appLines = [];
app.stdout.on("data", (chunk) => appLines.push(String(chunk)));
app.stderr.on("data", (chunk) => appLines.push(String(chunk)));

async function waitUntilUp() {
  for (let i = 0; i < 50; i += 1) {
    try {
      if ((await fetch(`${base}/healthz`)).ok) return;
    } catch { /* not up yet */ }
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  throw new Error("the application did not start");
}

let wrong = 0;
async function ask(what, expected, method, path, { withKey = "right", body } = {}) {
  const headers = {};
  if (withKey === "right") headers.authorization = `Bearer ${key}`;
  if (withKey === "wrong") headers.authorization = "Bearer not-the-key-not-the-key-not-the-key";
  if (body !== undefined) headers["content-type"] = "application/json";
  const answer = await fetch(`${base}${path}`, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  const text = await answer.text();
  let short = text;
  try {
    const value = JSON.parse(text);
    short = Array.isArray(value) ? `${value.length} order(s)` : value.error ?? `${value.id} ${value.status} quantity ${value.quantity}`;
  } catch { /* not JSON: shown as it is */ }
  const ok = answer.status === expected;
  if (!ok) wrong += 1;
  say(`${ok ? "as expected" : "NOT AS EXPECTED"}  ${String(answer.status)} (expected ${expected})  ${what}${short ? `: ${short}` : ""}`);
  try { return JSON.parse(text); } catch { return null; }
}

try {
  await waitUntilUp();
  const good = { customer: "Sample Supplies Co", item: "bracket", quantity: 3, reference: "t-try-api" };
  await ask("list, before anything", 200, "GET", "/api/orders");
  await ask("create with no key", 401, "POST", "/api/orders", { withKey: "none", body: good });
  await ask("create with a wrong key", 401, "POST", "/api/orders", { withKey: "wrong", body: good });
  await ask("list: nothing was made", 200, "GET", "/api/orders");
  await ask("create with quantity 100", 400, "POST", "/api/orders", { body: { ...good, quantity: 100 } });
  await ask("create with an unknown customer", 400, "POST", "/api/orders", { body: { ...good, customer: "Nobody Ltd" } });
  const made = await ask("create with the key", 201, "POST", "/api/orders", { body: good });
  const id = made?.id ?? "ord-0";
  await ask("read it", 200, "GET", `/api/orders/${id}`);
  await ask("read it with no key", 401, "GET", `/api/orders/${id}`, { withKey: "none" });
  await ask("cancel it through the back door", 200, "POST", `/api/orders/${id}/cancel`);
  await ask("remove it", 204, "DELETE", `/api/orders/${id}`);
  await ask("read it again: gone", 404, "GET", `/api/orders/${id}`);
  await ask("list, after everything", 200, "GET", "/api/orders");
} finally {
  await new Promise((resolve) => setTimeout(resolve, 200)); // let the last lines of its log arrive
  app.kill();
}

say("");
say("What the application itself printed:");
for (const line of appLines.join("").split("\n").filter(Boolean)) say(`  ${line}`);
say("");
say(`Answers not as expected: ${wrong}.`);
const everything = printed.join("\n");
say(`Times the key appears in everything printed above: ${everything.split(key).length - 1}.`);
process.exit(wrong === 0 && !everything.includes(key) ? 0 : 1);
