// A copy of the made-up customer directory, for the playwright-stable-locators quest only.
//
// The original, demo-app/server.mjs, is left as it is: other quests' tests use it. This copy does
// the same things for a user, but its page is built the way a page from a modern toolkit often
// is: boxes inside boxes, and class names a build tool made up. It can show itself in two layouts.
//
//   DEMO_LAYOUT=before node demo-app/directory-for-locators.mjs     the page as first built
//   DEMO_LAYOUT=after  node demo-app/directory-for-locators.mjs     after a designer's reorder
//
// What "after" changes. None of it changes what a user can do:
//   1. The form moves above the table, into a box of its own.
//   2. A line of help is added inside the form.
//   3. The table gains an initials column on the left, and lists the newest customer first.
//   4. The page is "rebuilt": every made-up class name is different.
//
// What stays the same in both, on purpose (see participant/context/playwright/locator-promises.md):
//   the labels "Name" and "Plan", the button's name "Add customer", and data-testid="customer-plan"
//   on the cell that holds a customer's plan.
//
// It runs on this computer only (127.0.0.1), keeps its data in memory, and forgets everything when
// it stops. Every customer in it is invented. Listens on DEMO_PORT, default 4793.

import { createHash, randomUUID } from "node:crypto";
import { createServer } from "node:http";
import { fileURLToPath } from "node:url";

export const LAYOUTS = ["before", "after"];
const BUILD = { before: "build-41", after: "build-42" };
const PLANS = ["basic", "plus"];

const escapeHtml = (text) =>
  String(text).replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);

/** The class name a build tool would make up for one part of the page: different in every build. */
export const madeUpClass = (layout, part) => "css-" + createHash("sha256").update(`${BUILD[layout]}:${part}`).digest("hex").slice(0, 6);

const initials = (name) => name.split(/\s+/).map((word) => word[0] ?? "").join("").slice(0, 2).toUpperCase();

export function seedCustomers() {
  const customers = new Map();
  for (const [id, name, plan] of [
    ["seed-1", "Asha Verma", "plus"],
    ["seed-2", "Bo Lindqvist", "basic"],
    ["seed-3", "Carmen Ortiz", "basic"],
    ["seed-4", "Test Userson", "plus"],
  ]) customers.set(id, { id, name, plan });
  return customers;
}

/** The whole page, as text. It starts nothing, so a tool can read both layouts without a server. */
export function page(layout, customers, { status = "", alert = "" } = {}) {
  const c = (part) => madeUpClass(layout, part);
  const after = layout === "after";
  const list = after ? [...customers.values()].reverse() : [...customers.values()];
  const rows = list
    .map(
      (one) => `          <tr class="${c("row")}">
${after ? `            <td class="${c("initials")}" aria-hidden="true">${escapeHtml(initials(one.name))}</td>\n` : ""}            <td class="${c("cell")}">${escapeHtml(one.name)}</td>
            <td class="${c("cell")}" data-testid="customer-plan">${escapeHtml(one.plan)}</td>
            <td class="${c("cell")}">
              <form method="post" action="/customers/${encodeURIComponent(one.id)}/upgrade"><button aria-label="Upgrade ${escapeHtml(one.name)}">Upgrade</button></form>
              <form method="post" action="/customers/${encodeURIComponent(one.id)}/remove"><button aria-label="Remove ${escapeHtml(one.name)}">Remove</button></form>
            </td>
          </tr>`,
    )
    .join("\n");
  const table = `        <table class="${c("table")}">
          <caption>Customers: ${customers.size}</caption>
          <thead><tr>${after ? `<th><span class="${c("hidden")}">Initials</span></th>` : ""}<th>Name</th><th>Plan</th><th>Actions</th></tr></thead>
          <tbody>
${rows}
          </tbody>
        </table>`;
  const form = (indent) => `${indent}<form method="post" action="/customers" class="${c("form")}">
${after ? `${indent}  <p class="${c("help")}">A name must not already be in the list.</p>\n` : ""}${indent}  <div class="${c("field")}"><label>Name <input name="name" required maxlength="120" class="${c("input")}"></label></div>
${indent}  <div class="${c("field")}"><label>Plan <select name="plan" class="${c("select")}"><option>basic</option><option>plus</option></select></label></div>
${indent}  <button class="${c("button")}">Add customer</button>
${indent}</form>`;
  const notices = `${status ? `      <p role="status">${escapeHtml(status)}</p>\n` : ""}${alert ? `      <p role="alert">${escapeHtml(alert)}</p>\n` : ""}`;
  const body = after
    ? `    <div class="${c("form-box")}">
      <h2>Add a customer</h2>
${form("      ")}
    </div>
    <div class="${c("list-box")}">
${notices}      <div class="${c("scroll")}">
${table}
      </div>
    </div>`
    : `    <div class="${c("content")}">
      <div class="${c("panel")}">
${notices}${table}
        <h2>Add a customer</h2>
${form("        ")}
      </div>
    </div>`;
  return `<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Customer directory (made-up)</title>
<style>body{font:16px/1.5 system-ui,sans-serif;margin:2rem;max-width:50rem}td,th{padding:.25rem .75rem;text-align:left}td form{display:inline}.${c("field")}{margin:.25rem 0}.${c("hidden")}{position:absolute;left:-999rem}</style></head>
<body data-layout="${layout}">
    <div class="${c("header")}">
      <h1>Customer directory</h1>
      <p>A made-up application for a testing exercise. Nobody in it is real.</p>
    </div>
${body}
</body>
</html>
`;
}

function start() {
  const port = Number(process.env.DEMO_PORT ?? 4793);
  if (!Number.isInteger(port) || port < 1 || port > 65535) {
    console.error(`directory-for-locators: DEMO_PORT must be a whole number from 1 to 65535, not ${JSON.stringify(process.env.DEMO_PORT)}.`);
    process.exit(1);
  }
  const layout = process.env.DEMO_LAYOUT ?? "before";
  if (!LAYOUTS.includes(layout)) {
    console.error(`directory-for-locators: DEMO_LAYOUT must be "before" or "after", not ${JSON.stringify(layout)}.`);
    process.exit(1);
  }
  const customers = seedCustomers();

  function add(name, plan) {
    if (typeof name !== "string" || !name.trim()) return { status: 400, error: "A customer needs a name." };
    const clean = name.trim();
    if (clean.length > 120) return { status: 400, error: "A name can be at most 120 characters." };
    if (!PLANS.includes(plan)) return { status: 400, error: "The plan must be basic or plus." };
    for (const existing of customers.values()) {
      if (existing.name.toLowerCase() === clean.toLowerCase()) return { status: 409, error: `A customer called ${clean} already exists.` };
    }
    const customer = { id: randomUUID(), name: clean, plan };
    customers.set(customer.id, customer);
    return { status: 201, customer };
  }

  const readBody = (request) =>
    new Promise((resolve, reject) => {
      let text = "";
      request.on("data", (chunk) => {
        text += chunk;
        if (text.length > 10_000) reject(new Error("too large"));
      });
      request.on("end", () => resolve(text));
      request.on("error", reject);
    });

  const send = (response, status, body, type = "text/html; charset=utf-8", headers = {}) => {
    response.writeHead(status, { "content-type": type, "cache-control": "no-store", ...headers });
    response.end(body);
  };

  const server = createServer(async (request, response) => {
    try {
      const url = new URL(request.url, `http://127.0.0.1:${port}`);
      const parts = url.pathname.split("/").filter(Boolean).map(decodeURIComponent);
      const method = request.method;
      if (method === "GET" && url.pathname === "/healthz") return send(response, 200, "ok", "text/plain; charset=utf-8");
      if (method === "GET" && url.pathname === "/layout") return send(response, 200, layout, "text/plain; charset=utf-8");
      if (method === "GET" && url.pathname === "/") {
        const added = customers.get(url.searchParams.get("added") ?? "");
        return send(response, 200, page(layout, customers, added ? { status: `Added ${added.name}.` } : {}));
      }
      if (method === "POST" && url.pathname === "/customers") {
        const fields = new URLSearchParams(await readBody(request));
        const result = add(fields.get("name"), fields.get("plan") ?? "basic");
        if (result.customer) return send(response, 303, "", "text/plain", { location: `/?added=${encodeURIComponent(result.customer.id)}` });
        return send(response, result.status, page(layout, customers, { alert: result.error }));
      }
      if (method === "POST" && parts.length === 3 && parts[0] === "customers" && ["upgrade", "remove"].includes(parts[2])) {
        const customer = customers.get(parts[1]);
        if (!customer) return send(response, 404, page(layout, customers, { alert: "There is no such customer." }));
        if (parts[2] === "upgrade") customer.plan = "plus";
        else customers.delete(customer.id);
        return send(response, 303, "", "text/plain", { location: "/" });
      }
      return send(response, 404, "Not found", "text/plain; charset=utf-8");
    } catch {
      return send(response, 500, "The demo application failed.", "text/plain; charset=utf-8");
    }
  });
  server.listen(port, "127.0.0.1", () => {
    console.log(`directory-for-locators: layout "${layout}" on http://127.0.0.1:${port}/ with ${customers.size} customers. Made-up data, kept in memory.`);
  });
}

if (process.argv[1] === fileURLToPath(import.meta.url)) start();
