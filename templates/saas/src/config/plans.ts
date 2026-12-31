/**
 * Plans, prices and limits. The pricing page, billing page and limits all read from here.
 * Prices are in cents. After adding a paid plan, run "npm run stripe:setup".
 * Paid plans are found in Stripe by lookup key: "<plan>_monthly" and "<plan>_yearly".
 */
export const plans = {
  free: {
    name: "Free",
    description: "For trying things out.",
    price: null,
    limits: { notes: 5 },
    features: ["Up to 5 notes"],
  },
  pro: {
    name: "Pro",
    description: "For people who use it every day.",
    price: { monthly: 900, yearly: 9000 },
    limits: { notes: Infinity },
    features: ["Unlimited notes", "Priority support"],
  },
} as const satisfies Record<string, Plan>;

type Plan = {
  name: string;
  description: string;
  price: { monthly: number; yearly: number } | null;
  limits: { notes: number };
  features: readonly string[];
};

export type PlanId = keyof typeof plans;
export type Interval = "monthly" | "yearly";
export const currency = "usd";

export const lookupKey = (plan: string, interval: Interval) => `${plan}_${interval}`;

export const paidPlanIds = (Object.keys(plans) as PlanId[]).filter((id) => plans[id].price);

export function formatPrice(cents: number) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency,
    maximumFractionDigits: cents % 100 ? 2 : 0,
  }).format(cents / 100);
}
