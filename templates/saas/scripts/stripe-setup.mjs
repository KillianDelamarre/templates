// Creates the paid plans from src/config/plans.ts in Stripe. Safe to re-run: it only adds what's missing.
import Stripe from "stripe";
import { currency, lookupKey, paidPlanIds, plans } from "../src/config/plans.ts";

process.loadEnvFile(".env");
const base = process.env.STRIPE_API_BASE && new URL(process.env.STRIPE_API_BASE);
const stripe = new Stripe(
  process.env.STRIPE_SECRET_KEY,
  base ? { host: base.hostname, port: base.port, protocol: base.protocol.slice(0, -1) } : {},
);

for (const id of paidPlanIds) {
  const plan = plans[id];
  const keys = { monthly: lookupKey(id, "monthly"), yearly: lookupKey(id, "yearly") };
  const { data: existing } = await stripe.prices.list({ lookup_keys: Object.values(keys) });
  let product = existing[0]?.product;

  for (const [interval, key] of Object.entries(keys)) {
    const amount = plan.price[interval];
    const found = existing.find((price) => price.lookup_key === key);
    if (found) {
      const changed = found.unit_amount !== amount || found.currency !== currency;
      // Moving the lookup key to a new price would stop matching current subscribers.
      if (changed) console.warn(`! ${key} has a different price in Stripe. Add a new plan id instead.`);
      else console.log(`= ${key} already exists`);
      continue;
    }
    product ??= (await stripe.products.create({ name: plan.name })).id;
    await stripe.prices.create({
      product,
      currency,
      unit_amount: amount,
      lookup_key: key,
      recurring: { interval: interval === "monthly" ? "month" : "year" },
    });
    console.log(`+ ${key} created`);
  }
}
