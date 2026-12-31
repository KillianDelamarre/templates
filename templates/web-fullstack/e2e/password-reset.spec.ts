import { expect, test } from "@playwright/test";
import { Client } from "pg";
import { password, signIn, signUp, assignOwnIp } from "./helpers";

/** The reset link is only sent by email, so the test reads its token from the database. */
async function resetToken(email: string) {
  const client = new Client({ connectionString: process.env.TEST_DATABASE_URL });
  await client.connect();
  const { rows } = await client.query(
    `select v.identifier from verification v join "user" u on u.id = v.value
     where u.email = $1 and v.identifier like 'reset-password:%'`,
    [email],
  );
  await client.end();
  return rows[0].identifier.replace("reset-password:", "");
}

test("a forgotten password can be reset, which signs out other devices", async ({ page, browser }) => {
  const email = await signUp(page);
  const visitor = await (await browser.newContext()).newPage();
  await assignOwnIp(visitor);

  await visitor.goto("/sign-in");
  await visitor.getByRole("link", { name: "Forgot your password?" }).click();
  await expect(visitor).toHaveURL("/forgot-password");
  await visitor.getByLabel("Email").fill(email);
  await visitor.getByRole("button", { name: "Send reset link" }).click();
  await expect(visitor.getByText("a reset link is on its way")).toBeVisible();

  const callback = encodeURIComponent("/reset-password");
  await visitor.goto(`/api/auth/reset-password/${await resetToken(email)}?callbackURL=${callback}`);
  await visitor.getByLabel("New password").fill("a-brand-new-password");
  await visitor.getByRole("button", { name: "Change password" }).click();
  await expect(visitor).toHaveURL("/sign-in");

  await signIn(visitor, email, password);
  await expect(visitor.getByText("Invalid email or password")).toBeVisible();
  await signIn(visitor, email, "a-brand-new-password");
  await expect(visitor).toHaveURL("/dashboard");

  await page.goto("/dashboard");
  await expect(page).toHaveURL("/sign-in");
});

test("an invalid reset link offers a new one", async ({ page }) => {
  await page.goto("/reset-password?error=INVALID_TOKEN");
  await expect(page.getByRole("link", { name: "Get a new one" })).toBeVisible();
});
