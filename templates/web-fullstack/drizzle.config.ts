import { existsSync } from "node:fs";
import { defineConfig } from "drizzle-kit";

// Variables that are already set win over .env.
if (existsSync(".env")) process.loadEnvFile(".env");

export default defineConfig({
  dialect: "postgresql",
  schema: "./src/db/schema/index.ts",
  out: "./drizzle",
  dbCredentials: { url: process.env.DATABASE_URL! },
});
