import { expect, type Page } from "@playwright/test";

export const password = "correct-horse-battery";

/** The tests' stand-in for the header a host sets. See IP_HEADER in .env.example. */
export const ipHeader = "x-test-ip";

/** Sign-in and sign-up are rate limited per IP address, so each test visitor gets their own. */
export async function assignOwnIp(page: Page) {
  const byte = () => Math.floor(Math.random() * 256);
  await page.setExtraHTTPHeaders({ [ipHeader]: `10.${byte()}.${byte()}.${byte()}` });
}

export async function signUp(page: Page) {
  const email = `user-${crypto.randomUUID()}@example.com`;
  await assignOwnIp(page);
  await page.goto("/sign-up");
  await page.getByLabel("Name").fill("Test User");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page).toHaveURL("/dashboard");
  return email;
}

export async function signIn(page: Page, email: string, withPassword = password) {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(withPassword);
  await page.getByRole("button", { name: "Sign in" }).click();
}
