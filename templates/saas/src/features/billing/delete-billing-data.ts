import { eq } from "drizzle-orm";
import Stripe from "stripe";
import { db } from "@/db";
import { subscription, user } from "@/db/schema";
import { stripe } from "@/lib/stripe";

/** Deletes the Stripe customer, which also cancels their subscriptions immediately. */
export async function deleteBillingData(userId: string) {
  const [row] = await db
    .select({ customerId: user.stripeCustomerId })
    .from(user)
    .where(eq(user.id, userId));

  if (row?.customerId) {
    try {
      await stripe.customers.del(row.customerId);
    } catch (error) {
      const alreadyGone =
        error instanceof Stripe.errors.StripeError && error.code === "resource_missing";
      if (!alreadyGone) throw error;
    }
  }
  await db.delete(subscription).where(eq(subscription.referenceId, userId));
}
