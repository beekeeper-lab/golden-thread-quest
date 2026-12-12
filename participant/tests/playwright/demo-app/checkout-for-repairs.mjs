// A small made-up checkout page for the trap-false-victory quest. This is the version in use, after the discount change.
// The version before it is checkout-for-repairs.before.mjs. One line of code differs: the welcome discount, 10% to 15%.
//
// It is a copy of checkout-server.corrected.mjs from the playwright-repair-test quest, which is left as it was approved.
// What this copy adds: a small JSON summary of the same amounts, and one more deliberate fault.
//
// It runs on this computer only (127.0.0.1), keeps nothing, and every product, price and code in it is invented.
//
//   node demo-app/checkout-for-repairs.mjs      listens on CHECKOUT_PORT (default 4811)
//
//   GET  /             the checkout page: the basket, the discount, the tax, the total and a button to place the order
//   POST /order        places the order and shows the confirmation
//   GET  /api/summary  the same amounts and the two rates, as JSON
//   GET  /healthz      "ok"
//
// BUSINESS RULE: tax is 20% of what the customer pays for the goods, after the discount.
//
// FOR THE TEST HARNESS ONLY. CHECKOUT_FAULT switches on one deliberate fault, so that a check can see whether a test
// notices it. It is not part of the application, and no test sets it.
//   tax-rate-wrong          tax is worked out at 25%
//   tax-before-discount     tax is worked out on the subtotal, before the discount is taken off
//   tax-left-out-of-total   the total leaves the tax out

import { createServer } from "node:http";

const port = Number(process.env.CHECKOUT_PORT ?? 4811);
if (!Number.isInteger(port) || port < 1 || port > 65535) {
  console.error("checkout-for-repairs: CHECKOUT_PORT must be a whole number from 1 to 65535.");
  process.exit(1);
}
const FAULTS = ["tax-rate-wrong", "tax-before-discount", "tax-left-out-of-total"];
const fault = process.env.CHECKOUT_FAULT || "";
if (fault && !FAULTS.includes(fault)) {
  console.error(`checkout-for-repairs: CHECKOUT_FAULT must be one of ${FAULTS.join(", ")}.`);
  process.exit(1);
}

const BASKET = [{ name: "Trail mug", each: 12, quantity: 2 }, { name: "Field notebook", each: 16, quantity: 1 }];
const DISCOUNT = { code: "WELCOME", rate: 0.15 };
const TAX_RATE = 0.2;

function amounts() {
  const subtotal = BASKET.reduce((sum, line) => sum + line.each * line.quantity, 0);
  const discount = subtotal * DISCOUNT.rate;
  const goods = subtotal - discount;
  const taxRate = fault === "tax-rate-wrong" ? 0.25 : TAX_RATE;
  // BUSINESS RULE: tax is 20% of what the customer pays for the goods, after the discount.
  const tax = (fault === "tax-before-discount" ? subtotal : goods) * taxRate;
  const total = fault === "tax-left-out-of-total" ? goods : goods + tax;
  return { subtotal, discountRate: DISCOUNT.rate, discount, taxRate, tax, total };
}

const money = (value) => `${value < 0 ? "-" : ""}£${Math.abs(value).toFixed(2)}`;

function page(title, body) {
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>${title}</title></head><body>${body}</body></html>`;
}

function checkoutPage() {
  const a = amounts();
  const lines = BASKET.map((line) => `<tr><td>${line.name}</td><td>${line.quantity}</td><td>${money(line.each * line.quantity)}</td></tr>`).join("");
  return page("Checkout", `<h1>Checkout</h1>
<table id="basket"><thead><tr><th>Item</th><th>Quantity</th><th>Price</th></tr></thead><tbody>${lines}</tbody></table>
<dl data-testid="order-summary">
<dt>Subtotal</dt><dd data-testid="summary-subtotal">${money(a.subtotal)}</dd>
<dt>Discount (${DISCOUNT.code})</dt><dd data-testid="summary-discount">${money(-a.discount)}</dd>
<dt>Tax</dt><dd data-testid="summary-tax">${money(a.tax)}</dd>
<dt>Total</dt><dd data-testid="summary-total">${money(a.total)}</dd>
</dl>
<form method="post" action="/order"><button type="submit">Buy now</button></form>`);
}

function confirmationPage() {
  const a = amounts();
  return page("Order placed", `<h1>Order placed</h1>
<p>Reference <span data-testid="confirmation-reference">DEMO-0001</span></p>
<p>Total charged <span data-testid="confirmation-total">${money(a.total)}</span></p>`);
}

function summaryJson() {
  const a = amounts();
  return JSON.stringify({ subtotal: money(a.subtotal), discountRate: a.discountRate, discount: money(-a.discount), taxRate: a.taxRate, tax: money(a.tax), total: money(a.total) });
}

createServer((request, response) => {
  const send = (status, body, type = "text/html; charset=utf-8") => {
    response.writeHead(status, { "content-type": type, "cache-control": "no-store" });
    response.end(body);
  };
  if (request.method === "GET" && request.url === "/healthz") return send(200, "ok", "text/plain");
  if (request.method === "GET" && request.url === "/") return send(200, checkoutPage());
  if (request.method === "GET" && request.url === "/api/summary") return send(200, summaryJson(), "application/json");
  if (request.method === "POST" && request.url === "/order") {
    request.resume();
    return send(200, confirmationPage());
  }
  return send(404, page("Not found", "<h1>Not found</h1>"));
}).listen(port, "127.0.0.1", () => console.log(`checkout-for-repairs: http://127.0.0.1:${port}${fault ? `, fault ${fault}` : ""}`));
