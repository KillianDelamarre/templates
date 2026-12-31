import { existsSync } from "node:fs";
import { defineConfig, devices } from "@playwright/test";

if (existsSync(".env")) process.loadEnvFile(".env");

// Tests use their own database, next to the development one.
const database = new URL(process.env.DATABASE_URL!);
if (!database.pathname.endsWith("_test")) database.pathname += "_test";
process.env.TEST_DATABASE_URL = database.href;
const baseURL = "http://localhost:3200";

export default defineConfig({
  testDir: "e2e",
  fullyParallel: true,
  workers: 3,
  forbidOnly: !!process.env.CI,
  use: { baseURL, trace: "retain-on-failure" },
  projects: [{ name: "chromium", use: devices["Desktop Chrome"] }],
  webServer: {
    command: "node scripts/setup.mjs && npm run build && npm start -- --port 3200",
    url: baseURL,
    timeout: 120_000,
    env: {
      DATABASE_URL: database.href,
      BETTER_AUTH_URL: baseURL,
      EMAIL_DELIVERY: "log",
      EMAIL_FROM: "test@example.com",
      IP_HEADER: "x-test-ip",
    },
  },
});
