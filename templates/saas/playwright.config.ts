import { existsSync } from "node:fs";
import { defineConfig, devices } from "@playwright/test";

if (existsSync(".env")) process.loadEnvFile(".env");

// Tests use their own database, next to the development one, and a fake Stripe.
const database = new URL(process.env.DATABASE_URL!);
if (!database.pathname.endsWith("_test")) database.pathname += "_test";
process.env.TEST_DATABASE_URL = database.href;

const baseURL = "http://localhost:3100";
const fakeStripe = "http://localhost:3101";
const webhookSecret = "whsec_test";

export default defineConfig({
  testDir: "e2e",
  fullyParallel: true,
  workers: 3,
  forbidOnly: !!process.env.CI,
  use: { baseURL, trace: "retain-on-failure" },
  projects: [{ name: "chromium", use: devices["Desktop Chrome"] }],
  webServer: [
    {
      command: "node e2e/fake-stripe.mjs",
      url: `${fakeStripe}/health`,
      env: { PORT: "3101", APP_URL: baseURL, STRIPE_WEBHOOK_SECRET: webhookSecret },
    },
    {
      command: "node scripts/setup.mjs && npm run build && npm start -- --port 3100",
      url: baseURL,
      timeout: 120_000,
      env: {
        DATABASE_URL: database.href,
        BETTER_AUTH_URL: baseURL,
        STRIPE_SECRET_KEY: "sk_test_fake",
        STRIPE_WEBHOOK_SECRET: webhookSecret,
        STRIPE_API_BASE: fakeStripe,
        EMAIL_DELIVERY: "log",
        IP_HEADER: "x-test-ip",
      },
    },
  ],
});
