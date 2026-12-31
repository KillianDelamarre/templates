import "server-only";
import { and, desc, eq, inArray } from "drizzle-orm";
import { cache } from "react";
import { plans, type PlanId } from "@/config/plans";
import { db } from "@/db";
import { subscription } from "@/db/schema";
import { requireUser } from "@/lib/session";

// "past_due" keeps access while Stripe retries a failed payment.
const paidStatuses = ["active", "trialing", "past_due"];

/** The user's current plan. Use it to check limits: (await getPlan()).limits.notes */
export const getPlan = cache(async () => {
  const user = await requireUser();
  const [current] = await db
    .select()
    .from(subscription)
    .where(and(eq(subscription.referenceId, user.id), inArray(subscription.status, paidStatuses)))
    .orderBy(desc(subscription.periodEnd))
    .limit(1);

  const id: PlanId = current && current.plan in plans ? (current.plan as PlanId) : "free";
  return {
    id,
    ...plans[id],
    status: current?.status ?? null,
    endsAt: current?.cancelAt ?? (current?.cancelAtPeriodEnd ? current.periodEnd : null),
  };
});
