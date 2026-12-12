// A small made-up application for the playwright-api-assisted-test quest: an order desk where a
// person makes an order by going through five screens, and can cancel it on the sixth.
//
// It exists so that one behaviour, cancelling an order on the screen, can be tested twice: once by
// a test that clicks through every screen, and once by a test that clicks only where the behaviour
// is. It runs on this computer only (127.0.0.1), keeps everything in memory, and forgets it when it
// stops. Every customer, item, order and sign-in in it is invented.
//
//   node demo-app/desk-server.mjs      listens on DESK_PORT, default 4805
//
// THE SCREENS
//   1  GET  /                        the sign-in form
//      POST /session                 signs in. Any non-empty name and password are accepted: it
//                                    is a demo. Sets the cookie desk_session and goes to /orders
//   2  GET  /orders                  the list of orders, and the link "New order"
//   3  GET  /orders/new/customer     pick one of three made-up customers
//      POST /orders/new/customer
//   4  GET  /orders/new/item         pick an item, a quantity from 1 to 99, and type a reference
//      POST /orders/new/item
//   5  GET  /orders/new/confirm      read the details back, and press "Confirm order"
//      POST /orders                  makes the order and goes to its page
//   6  GET  /orders/ID               the order. "Cancel order" shows a question; "Yes, cancel" sends
//      POST /orders/ID/cancel        which marks the order cancelled and comes back to the page
//      POST /orders/ID/remove        removes a cancelled order and goes to /orders
//   GET /healthz                     "ok"
//
// Every screen but the first needs the cookie. Without it the application goes back to sign-in.
//
// THE BACK DOOR (the API)
//   Every request needs the header "Authorization: Bearer KEY", where KEY is the value of the
//   environment variable DESK_API_KEY the application was started with. The cookie is not used.
//   If DESK_API_KEY is not set, the back door is off and answers 403 to every request under /api/orders.
//     POST   /api/orders             makes an order from JSON { customer, item, quantity, reference },
//                                    with the same limits as the screens. Answers 201 and the order
//     GET    /api/orders             every order
//     GET    /api/orders/ID          one order, with its status
//     DELETE /api/orders/ID          removes one order, whatever its status. Answers 204. This is
//                                    looser than the screens, where only a cancelled order can be removed
//     POST   /api/orders/ID/cancel   marks the order cancelled. It is here because a real
//                                    application would have it. The quest's test must NOT use it:
//                                    cancelling is the behaviour under test, and belongs to the screen
//
// THE MADE-UP KEY
//   The key is made by whoever starts the application and handed over in the environment. It is
//   never written here, never printed and never put in the log. A key shorter than 20 characters is
//   refused at start-up, so that a careless "x" cannot stand in for one.
//
// FOUR FAULTS THAT CAN BE SWITCHED ON, ON PURPOSE
//   The environment variable DESK_BREAK, read at start-up, breaks one thing. Not set, the
//   application works. The first three break the SCREENS and leave the back door alone.
//     dead-button    on screen 6, "Yes, cancel" is a button that does nothing
//     lying-screen   on screen 6, "Yes, cancel" saves nothing, and the page then shows the order as
//                    cancelled to the person who pressed it. The order is really still open
//     dead-confirm   on screen 5, "Confirm order" is a button that does nothing
//   The fourth breaks the BACK DOOR and leaves the screens alone. It is there to see what a test
//   prints when a request to the back door fails outright:
//     api-down       every request to /api/orders... has its connection cut, with no answer
//   Any other value is refused at start-up, so that a typing mistake cannot give a working
//   application where a broken one was meant. The first line printed says which fault is on.
//
// THE MADE-UP SESSION COOKIE
//   It is random, made when a person signs in, and worth nothing: it opens only this application,
//   on this computer, until it stops. It stands for the real one a real application would have.
//   Nothing here writes it to the log.
//
// THE LOG
//   One line per request, except /healthz, to standard output: the method, the path, the status and
//   a note. No time of day, so that two runs print the same lines.

import { randomBytes, timingSafeEqual } from "node:crypto";
import { createServer } from "node:http";

const port = Number(process.env.DESK_PORT ?? 4805);
if (!Number.isInteger(port) || port < 1 || port > 65535) {
  console.error(`desk-server: DESK_PORT must be a whole number from 1 to 65535, not ${JSON.stringify(process.env.DESK_PORT)}.`);
  process.exit(1);
}

// The next line holds no key, only the name of the environment variable. The mark at its end tells the
// repository's secret scan that the line was looked at.
const apiKey = process.env.DESK_API_KEY ?? ""; // # secret-scan: allow
if (apiKey && apiKey.length < 20) {
  console.error("desk-server: DESK_API_KEY must be at least 20 characters long. Its value is not shown.");
  process.exit(1);
}

/** True when the request carries exactly the key. Compared in constant time, and never logged. */
function keyMatches(request) {
  const given = Buffer.from(request.headers.authorization ?? "", "utf8");
  const wanted = Buffer.from(`Bearer ${apiKey}`, "utf8");
  return given.length === wanted.length && timingSafeEqual(given, wanted);
}

const BREAKS = ["dead-button", "lying-screen", "dead-confirm", "api-down"];
const broken = process.env.DESK_BREAK ?? "";
if (broken && !BREAKS.includes(broken)) {
  console.error(`desk-server: DESK_BREAK must be one of ${BREAKS.join(", ")}, or not set. It was ${JSON.stringify(broken.slice(0, 40))}.`);
  process.exit(1);
}

const CUSTOMERS = ["Fixture Freight Ltd", "Sample Supplies Co", "Example Engines Inc"];
const ITEMS = ["widget", "bracket", "gasket"];
const MAX_QUANTITY = 99;
const MAX_REFERENCE = 60;

const orders = new Map();     // id -> { id, customer, item, quantity, reference, status: "open" | "cancelled" }
const sessions = new Map();   // cookie value -> { name, draft: { customer?, item?, quantity?, reference? }, lies: Set of order ids }
let lastNumber = 2000;

function log(method, path, status, note) {
  console.log(`${method} ${path} ${status}${note ? ` ${note}` : ""}`);
}

const escapeHtml = (text) => String(text).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

function page(title, body) {
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>${escapeHtml(title)} · Made-up order desk</title>
<style>
  body { font: 16px/1.5 system-ui, sans-serif; margin: 2rem auto; max-width: 40rem; padding: 0 1rem; color: #1c2430; }
  header { border-bottom: 1px solid #c8d0da; padding-bottom: .5rem; }
  table { border-collapse: collapse; width: 100%; } th, td { text-align: left; padding: .3rem .6rem; border-bottom: 1px solid #e3e8ee; }
  label { display: block; margin: .6rem 0; } input, select { font: inherit; padding: .3rem; }
  button { font: inherit; padding: .4rem 1rem; margin-right: .5rem; }
  .muted { color: #5b6878; }
  .notice { border: 1px solid #c8d0da; padding: .5rem .8rem; }
</style>
</head>
<body>
<header><strong>Made-up order desk</strong> <span class="muted">a demo application. Nothing here is real</span></header>
<main>
<h1>${escapeHtml(title)}</h1>
${body}
</main>
</body>
</html>`;
}

function cookieOf(request) {
  const found = /(?:^|;\s*)desk_session=([0-9a-f]+)/.exec(request.headers.cookie ?? "");
  return found ? found[1] : "";
}

function send(response, status, type, body, headers = {}) {
  response.writeHead(status, { "content-type": type, "cache-control": "no-store", ...headers });
  response.end(body);
}

async function readText(request) {
  const parts = [];
  let size = 0;
  for await (const part of request) {
    size += part.length;
    if (size > 10_000) throw new Error("too large");
    parts.push(part);
  }
  return Buffer.concat(parts).toString("utf8");
}

const readForm = async (request) => new URLSearchParams(await readText(request));

/** What a person typed as a quantity, as a whole number from 1 to 99, or null. */
function quantityOf(text) {
  if (!/^[0-9]{1,2}$/.test(text ?? "")) return null;
  const number = Number(text);
  return number >= 1 && number <= MAX_QUANTITY ? number : null;
}

/** A reference is plain words: letters, digits, spaces and hyphens, 1 to 60 characters. */
function referenceOf(text) {
  const trimmed = (text ?? "").trim();
  return /^[A-Za-z0-9 -]+$/.test(trimmed) && trimmed.length <= MAX_REFERENCE ? trimmed : null;
}

function makeOrder({ customer, item, quantity, reference }) {
  lastNumber += 1;
  const order = { id: `ord-${lastNumber}`, customer, item, quantity, reference, status: "open" };
  orders.set(order.id, order);
  return order;
}

/** The page of one order. `lie` is true only under lying-screen: the page then shows an open order as cancelled. */
function orderPage(order, lie = false) {
  const cancelled = order.status === "cancelled" || lie;
  const actions = cancelled
    ? `
<p class="notice" role="status">This order is cancelled.</p>
<form method="post" action="/orders/${order.id}/remove"><button type="submit">Remove order</button></form>`
    : `
<p><button type="button" id="ask">Cancel order</button></p>
<form method="post" action="/orders/${order.id}/cancel" id="question" hidden>
  <p>Cancel this order? This cannot be undone.</p>
  <button type="${broken === "dead-button" ? "button" : "submit"}">Yes, cancel</button>
  <button type="button" id="keep">No, keep it</button>
</form>
<script>
  const question = document.getElementById("question");
  document.getElementById("ask").addEventListener("click", () => { question.hidden = false; });
  document.getElementById("keep").addEventListener("click", () => { question.hidden = true; });
</script>`;
  return page(`Order ${order.id}`, `
<p><a href="/orders">All orders</a></p>
<table>
<tr><th scope="row">Customer</th><td>${escapeHtml(order.customer)}</td></tr>
<tr><th scope="row">Item</th><td>${escapeHtml(order.item)}</td></tr>
<tr><th scope="row">Quantity</th><td>${order.quantity}</td></tr>
<tr><th scope="row">Reference</th><td>${escapeHtml(order.reference)}</td></tr>
<tr><th scope="row">Status</th><td data-testid="status">${cancelled ? "cancelled" : order.status}</td></tr>
</table>
${actions}`);
}

const server = createServer(async (request, response) => {
  const method = request.method ?? "GET";
  let url;
  try {
    url = new URL(request.url ?? "/", `http://127.0.0.1:${port}`);
  } catch {
    // An address such as "//" cannot be read as one. Answer, and do not stop the application.
    send(response, 404, "text/plain", "not found");
    log(method, "(an address that could not be read)", 404, "no such path");
    return;
  }
  const path = url.pathname;
  const done = (status, type, body, note, headers) => {
    send(response, status, type, body, headers);
    if (path !== "/healthz") log(method, path, status, note);
  };
  const html = (status, title, body, note) => done(status, "text/html; charset=utf-8", page(title, body), note);
  const goTo = (location, note, headers = {}) => done(303, "text/plain", "see other", note, { location, ...headers });

  try {
    if (method === "GET" && path === "/healthz") return done(200, "text/plain", "ok");

    // The back door. It needs the key and never the cookie, and it comes before the screens.
    if (path === "/api/orders" || path.startsWith("/api/orders/")) {
      const json = (status, value, note) => done(status, "application/json", JSON.stringify(value), note);
      if (broken === "api-down") {
        log(method, path, "---", "FAULT api-down: the connection was cut with no answer");
        request.socket.destroy();
        return;
      }
      if (!apiKey) return json(403, { error: "api_off" }, "the back door is off: no key was set");
      if (!keyMatches(request)) return json(401, { error: "not_allowed" }, "the key was missing or wrong");

      if (method === "GET" && path === "/api/orders") return json(200, [...orders.values()], `listed ${orders.size}`);
      if (method === "POST" && path === "/api/orders") {
        let asked;
        try {
          asked = JSON.parse(await readText(request));
        } catch {
          return json(400, { error: "not_json" }, "the body was not JSON");
        }
        const reference = typeof asked?.reference === "string" ? referenceOf(asked.reference) : null;
        const quantityOk = Number.isInteger(asked?.quantity) && asked.quantity >= 1 && asked.quantity <= MAX_QUANTITY;
        if (!CUSTOMERS.includes(asked?.customer) || !ITEMS.includes(asked?.item) || !quantityOk || reference === null) {
          return json(400, { error: "refused", detail: `a known customer, a known item, a quantity from 1 to ${MAX_QUANTITY} and a plain reference are needed` }, "order refused");
        }
        const order = makeOrder({ customer: asked.customer, item: asked.item, quantity: asked.quantity, reference });
        return json(201, order, `made ${order.id}`);
      }
      const one = /^\/api\/orders\/(ord-[0-9]+)(\/cancel)?$/.exec(path);
      if (one) {
        const order = orders.get(one[1]);
        if (!order) return json(404, { error: "no_such_order" }, "no such order");
        if (method === "GET" && !one[2]) return json(200, order, `read ${order.id}`);
        if (method === "DELETE" && !one[2]) {
          orders.delete(order.id);
          return done(204, "application/json", "", `removed ${order.id}`);
        }
        if (method === "POST" && one[2]) {
          order.status = "cancelled";
          return json(200, order, `cancelled ${order.id}`);
        }
      }
      return json(404, { error: "no_such_path" }, "no such path");
    }

    // Screen 1: sign in
    if (method === "GET" && path === "/") {
      return html(200, "Sign in", `
<form method="post" action="/session">
  <label>Name <input name="name" autocomplete="off" required></label>
  <label>Password <input name="password" type="password" autocomplete="off" required></label>
  <button type="submit">Sign in</button>
</form>`);
    }
    if (method === "POST" && path === "/session") {
      const form = await readForm(request);
      const name = (form.get("name") ?? "").trim().slice(0, 60);
      if (!name || !form.get("password")) return html(400, "Sign in", "<p>A name and a password are needed.</p>", "sign-in refused: a field was empty");
      const cookie = randomBytes(16).toString("hex");
      sessions.set(cookie, { name, draft: {}, lies: new Set() });
      return goTo("/orders", "signed in", { "set-cookie": `desk_session=${cookie}; Path=/; HttpOnly; SameSite=Lax` });
    }

    const session = sessions.get(cookieOf(request));
    if (!session) return goTo("/", "not signed in");

    // Screen 2: the list of orders
    if (method === "GET" && path === "/orders") {
      const rows = [...orders.values()].map((order) =>
        `<tr><td><a href="/orders/${order.id}">${order.id}</a></td><td>${escapeHtml(order.customer)}</td><td>${escapeHtml(order.reference)}</td><td>${order.status}</td></tr>`).join("\n");
      return html(200, "Orders", `
<p>Signed in as <strong data-testid="who">${escapeHtml(session.name)}</strong>.</p>
<p><a href="/orders/new/customer">New order</a></p>
<table><thead><tr><th>Order</th><th>Customer</th><th>Reference</th><th>Status</th></tr></thead><tbody>
${rows}
</tbody></table>`);
    }

    // Screen 3: the customer
    if (method === "GET" && path === "/orders/new/customer") {
      session.draft = {};
      const options = CUSTOMERS.map((name) => `<label><input type="radio" name="customer" value="${escapeHtml(name)}" required> ${escapeHtml(name)}</label>`).join("\n");
      return html(200, "New order: customer", `
<form method="post" action="/orders/new/customer">
<fieldset><legend>Who is the order for?</legend>
${options}
</fieldset>
<button type="submit">Next</button>
</form>`);
    }
    if (method === "POST" && path === "/orders/new/customer") {
      const customer = (await readForm(request)).get("customer") ?? "";
      if (!CUSTOMERS.includes(customer)) return html(400, "New order: customer", `<p>Pick one of the customers. <a href="/orders/new/customer">Back</a></p>`, "no such customer");
      session.draft = { customer };
      return goTo("/orders/new/item", "customer picked");
    }

    // Screen 4: the item, the quantity and the reference
    if (method === "GET" && path === "/orders/new/item") {
      if (!session.draft.customer) return goTo("/orders/new/customer", "no customer yet");
      const options = ITEMS.map((name) => `<option value="${name}">${name}</option>`).join("");
      return html(200, "New order: item", `
<form method="post" action="/orders/new/item">
  <label>Item <select name="item" required>${options}</select></label>
  <label>Quantity <input name="quantity" type="number" min="1" max="${MAX_QUANTITY}" required></label>
  <label>Reference <input name="reference" maxlength="${MAX_REFERENCE}" autocomplete="off" required></label>
  <button type="submit">Next</button>
</form>`);
    }
    if (method === "POST" && path === "/orders/new/item") {
      if (!session.draft.customer) return goTo("/orders/new/customer", "no customer yet");
      const form = await readForm(request);
      const item = form.get("item") ?? "";
      const quantity = quantityOf(form.get("quantity"));
      const reference = referenceOf(form.get("reference"));
      if (!ITEMS.includes(item) || quantity === null || reference === null) {
        return html(400, "New order: item", `<p>Pick an item, a quantity from 1 to ${MAX_QUANTITY}, and a reference in plain letters and digits. <a href="/orders/new/item">Back</a></p>`, "item refused");
      }
      session.draft = { customer: session.draft.customer, item, quantity, reference };
      return goTo("/orders/new/confirm", "item picked");
    }

    // Screen 5: confirm
    if (method === "GET" && path === "/orders/new/confirm") {
      const draft = session.draft;
      if (!draft.item) return goTo("/orders/new/customer", "nothing to confirm");
      return html(200, "New order: confirm", `
<table>
<tr><th scope="row">Customer</th><td>${escapeHtml(draft.customer)}</td></tr>
<tr><th scope="row">Item</th><td>${escapeHtml(draft.item)}</td></tr>
<tr><th scope="row">Quantity</th><td>${draft.quantity}</td></tr>
<tr><th scope="row">Reference</th><td>${escapeHtml(draft.reference)}</td></tr>
</table>
<form method="post" action="/orders"><button type="${broken === "dead-confirm" ? "button" : "submit"}">Confirm order</button></form>`);
    }
    if (method === "POST" && path === "/orders") {
      const draft = session.draft;
      if (!draft.item) return goTo("/orders/new/customer", "nothing to confirm");
      const order = makeOrder(draft);
      session.draft = {};
      return goTo(`/orders/${order.id}`, `made ${order.id}`);
    }

    // Screen 6: the order
    const found = /^\/orders\/(ord-[0-9]+)(\/cancel|\/remove)?$/.exec(path);
    if (found) {
      const order = orders.get(found[1]);
      if (!order) return html(404, "No such order", `<p>There is no order ${escapeHtml(found[1])}. <a href="/orders">All orders</a></p>`, "no such order");
      if (method === "GET" && !found[2]) return done(200, "text/html; charset=utf-8", orderPage(order, session.lies.has(order.id)));
      if (method === "POST" && found[2] === "/cancel") {
        if (broken === "lying-screen") {
          session.lies.add(order.id);   // nothing is saved: only this person's page will say cancelled
          return goTo(`/orders/${order.id}`, `FAULT lying-screen: ${order.id} was not cancelled`);
        }
        order.status = "cancelled";
        return goTo(`/orders/${order.id}`, `cancelled ${order.id}`);
      }
      if (method === "POST" && found[2] === "/remove") {
        if (order.status !== "cancelled") return html(409, "Not removed", `<p>Only a cancelled order can be removed. <a href="/orders/${order.id}">Back</a></p>`, "not cancelled, not removed");
        orders.delete(order.id);
        return goTo("/orders", `removed ${order.id}`);
      }
    }

    return html(404, "Not found", `<p>There is no such page. <a href="/orders">All orders</a></p>`, "no such path");
  } catch (error) {
    return done(500, "text/plain", "the demo application failed", `ERROR unexpected: ${error instanceof Error ? error.message : "unknown"}`);
  }
});

server.listen(port, "127.0.0.1", () => {
  console.log(`desk-server: listening on http://127.0.0.1:${port}. The back door is ${apiKey ? "on" : "off"}. Fault switched on: ${broken || "none"}.`);
});
