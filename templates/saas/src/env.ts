import { z } from "zod";

/** Every environment variable the server needs. Add new ones here and in .env.example. */
const schema = z
  .object({
    DATABASE_URL: z.url(),
    BETTER_AUTH_SECRET: z.string().min(32),
    BETTER_AUTH_URL: z.url(),
    STRIPE_SECRET_KEY: z.string().min(1),
    STRIPE_WEBHOOK_SECRET: z.string().min(1),
    /** Only for tests: sends Stripe calls to a fake server. */
    STRIPE_API_BASE: z.url().optional(),
    /** The header holding the visitor's address, for login limits. See .env.example. */
    IP_HEADER: z.string().default("x-forwarded-for"),
    /** "log" prints emails in the terminal, "resend" sends them. */
    EMAIL_DELIVERY: z.enum(["log", "resend"]),
    EMAIL_FROM: z.string().min(1),
    RESEND_API_KEY: z.string().optional(),
  })
  .refine((env) => env.EMAIL_DELIVERY === "log" || env.RESEND_API_KEY, {
    path: ["RESEND_API_KEY"],
    message: 'Required when EMAIL_DELIVERY is "resend"',
  });

const parsed = schema.safeParse(process.env);
if (!parsed.success) {
  throw new Error(
    `Missing or invalid environment variables. Run "npm run setup" or edit .env.\n${z.prettifyError(parsed.error)}`,
  );
}

export const env = parsed.data;
