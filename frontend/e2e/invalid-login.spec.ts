import { expect, test } from "@playwright/test";

test("invalid credentials do not open a school workspace", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("School ID").fill("46fbd0d5-fd9c-4457-aee0-955191aa4a1f");
  await page.getByLabel("Email").fill("admin@milestone.test");
  await page.getByLabel("Password").fill("incorrect-password");
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page.getByRole("alert")).toHaveText(
    "Unable to sign in. Check your school ID and credentials.",
  );
  await expect(page.getByRole("heading", { name: "School workspace" })).toHaveCount(0);
});
