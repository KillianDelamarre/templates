import { expect, test } from "@playwright/test";
import { password, signIn, signUp } from "./helpers";

test("signed-out visitors are sent to sign in", async ({ page }) => {
  for (const path of ["/dashboard", "/settings"]) {
    await page.goto(path);
    await expect(page).toHaveURL("/sign-in");
  }
});

test("account lifecycle: sign up, sign out, sign in, rename, delete", async ({ page }) => {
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

  await page.getByLabel("Confirm your password").fill(password);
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
