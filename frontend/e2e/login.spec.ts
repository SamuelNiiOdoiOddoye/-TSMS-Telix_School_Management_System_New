import { expect, test } from "@playwright/test";

test("school administrator signs in and sees their school-scoped workspace", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("School ID").fill("46fbd0d5-fd9c-4457-aee0-955191aa4a1f");
  await page.getByLabel("Email").fill("admin@milestone.test");
  await page.getByLabel("Password").fill("Redwood-Q7!Asynchronous");
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page.getByRole("heading", { name: "School workspace" })).toBeVisible();
  await expect(page.getByText("Milestone Test School")).toBeVisible();
  await expect(page.getByText("School Administrator")).toBeVisible();

  const schoolResponse = await page.evaluate(async () =>
    fetch("/api/v1/school/current/", { credentials: "include" }),
  );
  expect(schoolResponse.status).toBe(200);
  expect(await schoolResponse.json()).toMatchObject({ name: "Milestone Test School" });

  const profilesResponse = await page.evaluate(async () =>
    fetch("/api/v1/permission-profiles/", { credentials: "include" }),
  );
  expect(profilesResponse.status).toBe(200);
  expect(await profilesResponse.json()).toEqual(
    expect.arrayContaining([expect.objectContaining({ name: "School Administrator" })]),
  );
});
