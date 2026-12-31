import { expect, test } from "@playwright/test";
import { ipHeader, password, signIn, signUp } from "./helpers";

test("signed-out visitors are sent to sign in", async ({ page }) => {
  for (const path of ["/dashboard", "/settings"]) {
    await page.goto(path);
    await expect(page).toHaveURL("/sign-in");
  }
});

test("account lifecycle: sign up, sign out, sign in, rename, change password, delete", async ({ page }) => {
  const email = await signUp(page);

  await page.getByRole("button", { name: "Account menu" }).click();
  await page.getByRole("menuitem", { name: "Sign out" }).click();
  await expect(page).toHaveURL("/");

  await signIn(page, email, "wrong-password");
  await expect(page.getByText("Invalid email or password")).toBeVisible();
  await signIn(page, email);
  await expect(page).toHaveURL("/dashboard");

  await page.goto("/settings");
  await page.getByLabel("Name").fill("Renamed User");
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page.getByRole("button", { name: "Account menu" })).toHaveText("Renamed User");

  const newPassword = "an-even-better-password";
  await page.getByLabel("Current password").fill(password);
  await page.getByLabel("New password").fill(newPassword);
  await page.getByRole("button", { name: "Change password" }).click();
  await expect(page.getByText("Password changed")).toBeVisible();

  await page.getByLabel("Confirm your password").fill(newPassword);
  await page.getByRole("button", { name: "Delete account" }).click();
  await expect(page).toHaveURL("/");
  await page.goto("/dashboard");
  await expect(page).toHaveURL("/sign-in");
});

test("notes are saved and private to their owner", async ({ page, browser }) => {
  await signUp(page);
  await page.getByRole("button", { name: "Add" }).click();
  await expect(page.getByText("Write something first.")).toBeVisible();
  await page.getByLabel("New note").fill("My secret");
  await page.getByRole("button", { name: "Add" }).click();
  await expect(page.getByText("My secret")).toBeVisible();
  await page.reload();
  await expect(page.getByText("My secret")).toBeVisible();
  const noteId = await page.locator('input[name="id"]').getAttribute("value");

  // A second user can't see the note, or delete it by submitting its id.
  const other = await (await browser.newContext()).newPage();
  await signUp(other);
  await expect(other.getByText("No notes yet.")).toBeVisible();
  await other.getByLabel("New note").fill("Mine");
  await other.getByRole("button", { name: "Add" }).click();
  const forged = other.locator('input[name="id"]');
  await forged.evaluate((input, id) => input.setAttribute("value", id!), noteId);
  const response = other.waitForResponse((r) => r.request().method() === "POST");
  await other.getByRole("button", { name: "Delete Mine" }).click();
  expect((await response).ok()).toBe(true);
  await other.context().close();

  await page.reload();
  await page.getByRole("button", { name: "Delete My secret" }).click();
  await expect(page.getByText("No notes yet.")).toBeVisible();
});

test("faking an address doesn't get around the login limit", async ({ request }) => {
  const visitor = `10.${[1, 2, 3].map(() => Math.floor(Math.random() * 256)).join(".")}`;
  const statuses = [];
  for (let i = 1; i <= 5; i++) {
    const response = await request.post("/api/auth/sign-in/email", {
      headers: { [ipHeader]: visitor, "x-forwarded-for": `192.0.2.${i}` },
      data: { email: "nobody@example.com", password: "wrong-password" },
    });
    statuses.push(response.status());
  }
  expect(statuses).toEqual([401, 401, 401, 429, 429]);
});
