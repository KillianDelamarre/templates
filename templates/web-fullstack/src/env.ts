import { z } from "zod";

/** Every environment variable the server needs. Add new ones here and in .env.example. */
const schema = z.object({
  DATABASE_URL: z.url(),
  BETTER_AUTH_SECRET: z.string().min(32),
  BETTER_AUTH_URL: z.url(),
});

const parsed = schema.safeParse(process.env);
if (!parsed.success) {
  throw new Error(
    `Missing or invalid environment variables. Run "npm run setup" or edit .env.\n${z.prettifyError(parsed.error)}`,
  );
}

export const env = parsed.data;
