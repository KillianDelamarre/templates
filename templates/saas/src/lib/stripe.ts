import Stripe from "stripe";
import { env } from "@/env";

const base = env.STRIPE_API_BASE ? new URL(env.STRIPE_API_BASE) : null;

export const stripe = new Stripe(
  env.STRIPE_SECRET_KEY,
  base
    ? { host: base.hostname, port: base.port, protocol: base.protocol === "http:" ? "http" : "https" }
    : {},
);
