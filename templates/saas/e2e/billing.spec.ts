import { expect, test, type Page } from "@playwright/test";
import { password, signUp } from "./helpers";

const fakeStripe = "http://localhost:3101";

async function startCheckout(page: Page, button: RegExp) {
  await page.goto("/billing");
  await page.getByRole("button", { name: button }).click();
  await page.waitForURL(`${fakeStripe}/pay?**`);
  return new URL(page.url()).searchParams.get("session");
}

async function customerFor(page: Page, email: string) {
  const customers = await (await page.request.get(`${fakeStripe}/test/customers`)).json();
  return customers.find((customer: { email: string }) => customer.email === email);
}

test("free limit, monthly upgrade by webhook, then the subscription ends", async ({ page }) => {
  const email = await signUp(page);
  const add = async (text: string) => {
    await page.getByLabel("New note").fill(text);
    await page.getByRole("button", { name: "Add" }).click();
  };
  for (let i = 1; i <= 5; i++) {
    await add(`Note ${i}`);
    await expect(page.getByText(`Note ${i}`)).toBeVisible();
  }
  await add("Note 6");
  await expect(page.getByText("reached your plan's limit")).toBeVisible();

  // The customer pays and closes the tab, so only the webhook reaches the app.
  const session = await startCheckout(page, /per month/);
  await page.goto(`${fakeStripe}/checkout/${session}?via=webhook`);
  await page.goto("/billing");
  await expect(page.getByText("Current plan: Pro")).toBeVisible();

  await page.goto("/dashboard");
  await add("Note 6");
  await expect(page.getByText("Note 6")).toBeVisible();

  const customer = await customerFor(page, email);
  await page.request.get(`${fakeStripe}/test/end-subscription/${customer.id}`);
  await page.goto("/billing");
  await expect(page.getByText("Current plan: Free")).toBeVisible();
});

test("adding many notes at once can't get past the free limit", async ({ page }) => {
  await signUp(page);
  await page.getByLabel("New note").fill("Copy me");
  const sent = page.waitForRequest((request) => request.method() === "POST");
  await page.getByRole("button", { name: "Add" }).click();
  const request = await sent;
  await expect(page.getByRole("listitem")).toHaveCount(1);

  const headers = await request.allHeaders();
  delete headers["content-length"];
  const data = request.postDataBuffer()!;
  await Promise.all(Array.from({ length: 12 }, () => page.request.post("/dashboard", { headers, data })));
  await page.reload();
  await expect(page.getByRole("listitem")).toHaveCount(5);
});

test("yearly upgrade by redirect, billing portal, and deleting the account", async ({ page }) => {
  const email = await signUp(page);
  const session = await startCheckout(page, /per year/);
  await page.goto(`${fakeStripe}/checkout/${session}?via=redirect`);
  await expect(page).toHaveURL("/billing");
  await expect(page.getByText("Current plan: Pro")).toBeVisible();

  await page.getByRole("button", { name: "Manage billing" }).click();
  await expect(page).toHaveURL(`${fakeStripe}/portal`);

  // A wrong password must not touch billing. The right one removes the Stripe customer.
  await page.goto("/settings");
  await page.getByLabel("Confirm your password").fill("wrong-password");
  await page.getByRole("button", { name: "Delete account" }).click();
  await expect(page.getByText("Invalid password")).toBeVisible();
  expect(await customerFor(page, email)).toBeTruthy();

  await page.getByLabel("Confirm your password").fill(password);
  await page.getByRole("button", { name: "Delete account" }).click();
  await expect(page).toHaveURL("/");
  expect(await customerFor(page, email)).toBeUndefined();
});

test("webhooks with a bad signature are rejected", async ({ request }) => {
  const response = await request.post("/api/auth/stripe/webhook", {
    headers: { "stripe-signature": "t=1,v1=forged" },
    data: { type: "checkout.session.completed" },
  });
  expect(response.status()).toBe(400);
});
