import { expect, test } from "@playwright/test";

test("school administrator signs in, sees the dashboard, and opens school records", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("School ID").fill("46fbd0d5-fd9c-4457-aee0-955191aa4a1f");
  await page.getByLabel("Email").fill("admin@milestone.test");
  await page.getByLabel("Password").fill("Redwood-Q7!Asynchronous");
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page.getByRole("heading", { name: "Welcome, Test" })).toBeVisible();
  await expect(page.getByText("46fbd0d5-fd9c-4457-aee0-955191aa4a1f")).toBeVisible();
  await expect(page.getByText("School Administrator")).toBeVisible();

  await page.getByRole("button", { name: "School & branches" }).first().click();
  await expect(page.getByRole("heading", { name: "School & branches" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "School profile" })).toBeVisible();

  const schoolResponse = await page.evaluate(async () => {
    const response = await fetch("/api/v1/school/current/", { credentials: "include" });
    return { status: response.status, body: await response.json() };
  });
  expect(schoolResponse.status).toBe(200);
  expect(schoolResponse.body).toMatchObject({ name: "Milestone Test School" });

  const profilesResponse = await page.evaluate(async () => {
    const response = await fetch("/api/v1/permission-profiles/", { credentials: "include" });
    return { status: response.status, body: await response.json() };
  });
  expect(profilesResponse.status).toBe(200);
  expect(profilesResponse.body).toEqual(
    expect.arrayContaining([expect.objectContaining({ name: "School Administrator" })]),
  );
});
