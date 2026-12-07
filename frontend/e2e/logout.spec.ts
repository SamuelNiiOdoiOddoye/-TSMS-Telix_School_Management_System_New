import { expect, test } from "@playwright/test";

test("signing out revokes the browser session", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("School ID").fill("46fbd0d5-fd9c-4457-aee0-955191aa4a1f");
  await page.getByLabel("Email").fill("admin@milestone.test");
  await page.getByLabel("Password").fill("Redwood-Q7!Asynchronous");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "School workspace" })).toBeVisible();

  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
  const sessionCheck = await page.request.get("/api/v1/auth/me/");
  expect(sessionCheck.status()).toBe(403);
});
