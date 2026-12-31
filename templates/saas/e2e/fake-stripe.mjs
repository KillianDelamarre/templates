// The few Stripe endpoints the app uses, held in memory, plus a checkout page that pays instantly.
import { randomUUID } from "node:crypto";
import { createServer } from "node:http";
import { parse } from "node:querystring";
import Stripe from "stripe";

const { PORT, APP_URL, STRIPE_WEBHOOK_SECRET } = process.env;
const stripe = new Stripe("sk_test_fake");
const customers = new Map();
const subscriptions = new Map();
const sessions = new Map();
const id = (prefix) => `${prefix}_${randomUUID().replaceAll("-", "")}`;
const list = (data) => ({ object: "list", data, has_more: false });
const now = () => Math.floor(Date.now() / 1000);

function price(key) {
  const interval = key.endsWith("_yearly") ? "year" : "month";
  return { id: `price_${key}`, object: "price", lookup_key: key, recurring: { interval, usage_type: "licensed" } };
}

function subscribe(session) {
  const days = session.priceKey.endsWith("_yearly") ? 365 : 30;
  const subscription = {
    id: id("sub"),
    object: "subscription",
    customer: session.customer,
    status: "active",
    cancel_at_period_end: false,
    metadata: session.metadata,
    items: list([
      {
        id: id("si"),
        quantity: 1,
        price: price(session.priceKey),
        current_period_start: now(),
        current_period_end: now() + days * 86400,
      },
    ]),
  };
  subscriptions.set(subscription.id, subscription);
  Object.assign(session, { subscription: subscription.id, payment_status: "paid" });
}

async function sendWebhook(type, object) {
  const payload = JSON.stringify({ id: id("evt"), object: "event", type, data: { object } });
  const signature = stripe.webhooks.generateTestHeaderString({ payload, secret: STRIPE_WEBHOOK_SECRET });
  const response = await fetch(`${APP_URL}/api/auth/stripe/webhook`, {
    method: "POST",
    headers: { "stripe-signature": signature, "content-type": "application/json" },
    body: payload,
  });
  if (!response.ok) throw new Error(`Webhook ${type} returned ${response.status}`);
}

const metadataFrom = (body) =>
  Object.fromEntries(
    Object.entries(body).flatMap(([key, value]) => {
      const match = key.match(/^metadata\[(.+)\]$/);
      return match ? [[match[1], value]] : [];
    }),
  );

async function handle(method, url, body) {
  const [, version, resource, key] = url.pathname.split("/");
  const route = `${method} ${url.pathname}`;

  // Checkout: ?via=webhook pays without returning to the app, ?via=redirect pays without a webhook.
  if (version === "checkout") {
    const session = sessions.get(resource);
    subscribe(session);
    if (url.searchParams.get("via") === "webhook") {
      await sendWebhook("checkout.session.completed", session);
      return { paid: true };
    }
    return { redirect: session.success_url.replace("{CHECKOUT_SESSION_ID}", session.id) };
  }
  // Test helpers.
  if (version === "test" && resource === "customers") return [...customers.values()];
  if (version === "test" && resource === "end-subscription") {
    const subscription = [...subscriptions.values()].find((sub) => sub.customer === key);
    Object.assign(subscription, { status: "canceled", canceled_at: now(), ended_at: now() });
    await sendWebhook("customer.subscription.deleted", subscription);
    return { ended: true };
  }

  if (route === "GET /v1/customers/search") return list([]);
  if (route === "POST /v1/customers") {
    const customer = { id: id("cus"), object: "customer", email: body.email, metadata: metadataFrom(body) };
    customers.set(customer.id, customer);
    return customer;
  }
  if (method === "DELETE" && resource === "customers") {
    customers.delete(key);
    return { id: key, object: "customer", deleted: true };
  }
  if (route === "GET /v1/prices") {
    const keys = [...url.searchParams].filter(([name]) => name.startsWith("lookup_keys")).map(([, value]) => value);
    return list(keys.map(price));
  }
  if (route === "GET /v1/subscriptions") {
    const customer = url.searchParams.get("customer");
    return list([...subscriptions.values()].filter((sub) => sub.customer === customer));
  }
  if (method === "GET" && resource === "subscriptions") return subscriptions.get(key);
  if (route === "POST /v1/checkout/sessions") {
    const session = {
      id: id("cs"),
      object: "checkout.session",
      mode: "subscription",
      payment_status: "unpaid",
      customer: body.customer,
      client_reference_id: body.client_reference_id,
      metadata: metadataFrom(body),
      success_url: body.success_url,
      priceKey: body["line_items[0][price]"].replace("price_", ""),
    };
    session.url = `http://localhost:${PORT}/pay?session=${session.id}`;
    sessions.set(session.id, session);
    return session;
  }
  if (method === "GET" && url.pathname.startsWith("/v1/checkout/sessions/")) {
    return sessions.get(url.pathname.split("/").at(-1));
  }
  if (route === "POST /v1/billing_portal/sessions") return { url: `http://localhost:${PORT}/portal` };
  if (["/pay", "/portal", "/health"].includes(url.pathname)) return { ok: true };
  return undefined;
}

createServer(async (request, response) => {
  let raw = "";
  for await (const chunk of request) raw += chunk;
  try {
    const result = await handle(request.method, new URL(request.url, "http://localhost"), { ...parse(raw) });
    if (result?.redirect) return response.writeHead(302, { location: result.redirect }).end();
    if (!result) console.error(`Fake Stripe has no ${request.method} ${request.url}`);
    response.writeHead(result ? 200 : 404, { "content-type": "application/json" });
    response.end(JSON.stringify(result ?? { error: { code: "resource_missing", message: "Not found" } }));
  } catch (error) {
    console.error(error);
    response.writeHead(500).end(JSON.stringify({ error: { message: String(error) } }));
  }
}).listen(PORT);
