#!/usr/bin/env node
// A one-off question for the playwright-api-assisted-test quest: when a request Playwright sends to
// an API fails outright, does Playwright's error text include the request's headers?
//
//   node tools/try-playwright-error.mjs
//
// It sends ONE request to a port on this computer where nothing listens, carrying a header whose
// value is the harmless marker below, not a key. It then says whether the marker is in the error.
// Nothing real is contacted and nothing is written.

import { request } from "@playwright/test";

const MARKER = "harmless-marker-not-a-key-0123456789";
const api = await request.newContext({ baseURL: "http://127.0.0.1:4899", extraHTTPHeaders: { authorization: `Bearer ${MARKER}` } });
try {
  await api.get("/api/orders", { timeout: 3000 });
  console.log("The request was answered, which was not expected: something listens on port 4899.");
} catch (error) {
  const text = String(error?.message ?? error);
  console.log(`Playwright's error has ${text.split("\n").length} lines.`);
  console.log(`Its first line: ${text.split("\n")[0]}`);
  console.log(`Does it contain the marker sent in the authorization header? ${text.includes(MARKER) ? "YES" : "no"}`);
  console.log(`Does it contain the word authorization? ${/authorization/i.test(text) ? "YES" : "no"}`);
} finally {
  await api.dispose();
}
