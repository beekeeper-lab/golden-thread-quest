// A made-up checkout for the trap-flaky-phantom quest. Every product, price and code is invented.
// It listens on 127.0.0.1 only and contacts nothing. Start it with: node demo-app/phantom-checkout.mjs
//
// The page asks for two things at the same time: the basket's prices and the customer's discount.
// On a real network the order the two answers come back in varies by itself. On one computer it would not,
// so each answer is held back for a short random time to stand in for the network:
//   prices    42 to 122 ms
//   discount  20 to 100 ms
// So the discount usually comes back first, and sometimes second.
//
// FOR THE TEST HARNESS ONLY. PHANTOM_ORDER fixes the order, so a diagnosis can be checked on demand:
//   PHANTOM_ORDER=discount-first   discount after 20 ms, prices after 90 ms
//   PHANTOM_ORDER=prices-first     prices after 20 ms, discount after 90 ms
import { createServer } from "node:http";
import { basename } from "node:path";
import { fileURLToPath } from "node:url";

const PORT = Number(process.env.PHANTOM_PORT ?? 4821);
const ORDERS = ["", "discount-first", "prices-first"];
const order = process.env.PHANTOM_ORDER || "";
if (!ORDERS.includes(order)) {
  console.error(`phantom-checkout: PHANTOM_ORDER must be one of ${ORDERS.slice(1).join(", ")}.`);
  process.exit(2);
}
const between = (low, high) => Math.round(low + Math.random() * (high - low));
const delayFor = (what) => {
  if (order) return (order === "prices-first") === (what === "prices") ? 20 : 90;
  return what === "prices" ? between(42, 122) : between(20, 100);
};

const BASKET = { lines: [{ name: "Trail mug", quantity: 2, price: 12 }, { name: "Field notebook", quantity: 1, price: 16 }], taxRate: 0.2 };
const DISCOUNT = { code: "WELCOME", rate: 0.15 };

const PAGE = `<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Checkout</title></head>
<body>
<h1>Checkout</h1>
<table>
  <tr><th scope="row">Subtotal</th><td data-testid="summary-subtotal"></td></tr>
  <tr><th scope="row">Discount</th><td data-testid="summary-discount"></td></tr>
  <tr><th scope="row">Tax</th><td data-testid="summary-tax"></td></tr>
  <tr><th scope="row">Total</th><td data-testid="summary-total"></td></tr>
</table>
<script>
  const money = (value) => (value < 0 ? "-" : "") + "£" + Math.abs(value).toFixed(2);
  const show = (id, value) => { document.querySelector('[data-testid="' + id + '"]').textContent = money(value); };
  let basket = null;
  let discount = null;

  const subtotalOf = () => basket.lines.reduce((sum, line) => sum + line.quantity * line.price, 0);

  function showTotals() {
    const subtotal = subtotalOf();
    const off = discount ? subtotal * discount.rate : 0;
    const tax = (subtotal - off) * basket.taxRate;
    show("summary-subtotal", subtotal);
    show("summary-tax", tax);
    show("summary-total", subtotal - off + tax);
  }

  function showDiscount() {
    if (basket && discount) show("summary-discount", -subtotalOf() * discount.rate);
  }

  fetch("/api/prices").then((response) => response.json()).then((answer) => {
    basket = answer;
    showTotals();
    showDiscount();
  });
  fetch("/api/discount").then((response) => response.json()).then((answer) => {
    discount = answer;
    showDiscount();
  });
</script>
</body>
</html>`;

const send = (response, status, type, body, extra = {}) => {
  response.writeHead(status, { "content-type": type, "cache-control": "no-store", ...extra });
  response.end(body);
};

createServer((request, response) => {
  const path = new URL(request.url, "http://127.0.0.1").pathname;
  if (request.method !== "GET") return send(response, 405, "text/plain", "GET only");
  if (path === "/healthz") {
    return send(response, 200, "application/json", JSON.stringify({ app: "phantom-checkout", file: basename(fileURLToPath(import.meta.url)), order }));
  }
  if (path === "/") return send(response, 200, "text/html; charset=utf-8", PAGE);
  if (path === "/api/prices" || path === "/api/discount") {
    const what = path.slice(5);
    const delay = delayFor(what);
    const body = JSON.stringify(what === "prices" ? BASKET : DISCOUNT);
    return void setTimeout(() => send(response, 200, "application/json", body, { "x-delay-ms": String(delay) }), delay);
  }
  return send(response, 404, "text/plain", "not found");
}).listen(PORT, "127.0.0.1");
