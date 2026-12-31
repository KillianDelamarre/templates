import { betterAuth } from "better-auth";
import { drizzleAdapter } from "better-auth/adapters/drizzle";
import { nextCookies } from "better-auth/next-js";
import { db } from "@/db";
import * as schema from "@/db/schema";
import { env } from "@/env";

export const auth = betterAuth({
  secret: env.BETTER_AUTH_SECRET,
  baseURL: env.BETTER_AUTH_URL,
  database: drizzleAdapter(db, { provider: "pg", schema }),
  emailAndPassword: { enabled: true },
  user: { deleteUser: { enabled: true } },
  // Stored in Postgres so limits hold across server instances.
  rateLimit: { storage: "database" },
  // Must stay last: it lets server actions set auth cookies.
  plugins: [nextCookies()],
});
