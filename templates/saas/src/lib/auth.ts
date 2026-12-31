import { stripe as stripePlugin } from "@better-auth/stripe";
import { betterAuth } from "better-auth";
import { drizzleAdapter } from "better-auth/adapters/drizzle";
import { nextCookies } from "better-auth/next-js";
import { after } from "next/server";
import { lookupKey, paidPlanIds } from "@/config/plans";
import { db } from "@/db";
import * as schema from "@/db/schema";
import { env } from "@/env";
import { deleteBillingData } from "@/features/billing/delete-billing-data";
import { sendEmail } from "./email";
import { stripe } from "./stripe";

export const auth = betterAuth({
  secret: env.BETTER_AUTH_SECRET,
  baseURL: env.BETTER_AUTH_URL,
  database: drizzleAdapter(db, { provider: "pg", schema }),
  emailAndPassword: {
    enabled: true,
    revokeSessionsOnPasswordReset: true,
    sendResetPassword: ({ user, url }) =>
      sendEmail({
        to: user.email,
        subject: "Reset your password",
        text: "Use this link to choose a new password. If you didn't ask for it, you can ignore this email.",
        action: { label: "Reset password", url },
      }),
  },
  emailVerification: {
    sendOnSignUp: true,
    sendVerificationEmail: ({ user, url }) =>
      sendEmail({
        to: user.email,
        subject: "Confirm your email",
        text: "Confirm this address so you can recover your account later. If you didn't sign up, ignore this email and don't open the link.",
        action: { label: "Confirm email", url },
      }),
  },
  user: {
    // Throws if Stripe fails, which keeps the account rather than leaving a live subscription.
    deleteUser: { enabled: true, beforeDelete: (user) => deleteBillingData(user.id) },
  },
  // Stored in Postgres so limits hold across server instances.
  rateLimit: { storage: "database" },
  // Emails go out after the response, so timing doesn't reveal which addresses have accounts.
  advanced: {
    backgroundTasks: { handler: (task) => after(() => task) },
    ipAddress: { ipAddressHeaders: [env.IP_HEADER] },
  },
  plugins: [
    stripePlugin({
      stripeClient: stripe,
      stripeWebhookSecret: env.STRIPE_WEBHOOK_SECRET,
      subscription: {
        enabled: true,
        plans: paidPlanIds.map((id) => ({
          name: id,
          lookupKey: lookupKey(id, "monthly"),
          annualDiscountLookupKey: lookupKey(id, "yearly"),
        })),
      },
    }),
    // Must stay last: it lets server actions set auth cookies.
    nextCookies(),
  ],
});
