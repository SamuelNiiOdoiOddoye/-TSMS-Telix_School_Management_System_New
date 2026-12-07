import { execFileSync } from "node:child_process";
import { rmSync } from "node:fs";
import { resolve } from "node:path";

import type { FullConfig } from "@playwright/test";

export default async function globalSetup(_config: FullConfig): Promise<void> {
  const backendDirectory = resolve(process.cwd(), "../backend");
  const sqlitePath = resolve(backendDirectory, ".e2e.sqlite3");
  const testEnvironment = {
    ...process.env,
    DJANGO_DEBUG: "1",
    DJANGO_SECRET_KEY: "playwright-only-not-a-secret",
    DJANGO_CSRF_TRUSTED_ORIGINS: "http://127.0.0.1:4174",
    SQLITE_PATH: sqlitePath,
    TELIX_BOOTSTRAP_ADMIN_PASSWORD: "Redwood-Q7!Asynchronous",
  };
  const python = process.env.PYTHON ?? "python";

  rmSync(sqlitePath, { force: true });
  execFileSync(python, ["manage.py", "migrate", "--noinput"], {
    cwd: backendDirectory,
    env: testEnvironment,
    stdio: "inherit",
  });
  execFileSync(
    python,
    [
      "manage.py",
      "bootstrap_school_admin",
      "--school-id",
      "46fbd0d5-fd9c-4457-aee0-955191aa4a1f",
      "--school-name",
      "Milestone Test School",
      "--school-slug",
      "milestone-test-school",
      "--email",
      "admin@milestone.test",
      "--first-name",
      "Test",
      "--last-name",
      "Administrator",
    ],
    {
      cwd: backendDirectory,
      env: testEnvironment,
      stdio: "inherit",
    },
  );
}
