import { test, expect } from "@playwright/test";

test("unauthenticated user is kept at sign-in when opening a protected route", async ({ page }) => {
  await page.goto("/students");
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Welcome, Test" })).not.toBeVisible();
});

test("backend unavailable leaves the sign-in state and reports a visible error", async ({ page }) => {
  await page.route("**/api/v1/auth/me/", (route) =>
    route.fulfill({
      status: 503,
      contentType: "application/json",
      body: JSON.stringify({ detail: "Unavailable" }),
    }),
  );
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
  await expect(page.getByRole("alert")).toHaveText(
    "We couldn't check your session. You can still try signing in.",
  );
});
