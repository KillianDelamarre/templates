import { betterAuth } from "better-auth";
import { drizzleAdapter } from "better-auth/adapters/drizzle";
import { nextCookies } from "better-auth/next-js";
import { after } from "next/server";
import { db } from "@/db";
import * as schema from "@/db/schema";
import { env } from "@/env";
import { sendEmail } from "./email";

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
  user: { deleteUser: { enabled: true } },
  // Stored in Postgres so limits hold across server instances.
  rateLimit: { storage: "database" },
  // Emails go out after the response, so timing doesn't reveal which addresses have accounts.
  advanced: {
    backgroundTasks: { handler: (task) => after(() => task) },
    ipAddress: { ipAddressHeaders: [env.IP_HEADER] },
  },
  // Must stay last: it lets server actions set auth cookies.
  plugins: [nextCookies()],
});
